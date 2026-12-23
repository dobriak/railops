"""Steps 3 and 6: turn one report into structured data, and let code apply the limit.

    uv run extract.py "flange worn thin at L2, gaged 7/8 in"
    uv run extract.py "flange worn thin at L2, gaged 7/8 in" --model base
"""

import argparse
import json
import os
import sys
import time
import urllib.error
import urllib.request

from task import COMPONENTS, MEASUREMENTS, messages, yours

EXTRACT_URL = os.environ.get("EXTRACT_URL", "http://127.0.0.1:8083")
CHAT_URL = os.environ.get("CHAT_URL", "http://127.0.0.1:8080")

# The server can only write JSON that fits this, so a broken reply is impossible. A wrong one is not.
SCHEMA = {"type": "object", "additionalProperties": False,
          "required": ["component", "location", "measurement", "value"],
          "properties": {
              "component": {"enum": list(COMPONENTS)},
              "location": {"anyOf": [{"type": "string", "maxLength": 12}, {"type": "null"}]},
              "measurement": {"enum": [*MEASUREMENTS, None]},
              "value": {"anyOf": [{"type": "string", "maxLength": 12}, {"type": "null"}]}}}

# 49 CFR 215.103-215.121 and 232.103(f): defective if the value is ... the limit.
# Piston travel: for the 12-inch stroke cylinders in our data.
LIMITS = {"flange_thickness_in": ("<=", 7 / 8, "215.103(a)"), "flange_height_in": (">=", 1.5, "215.103(b)"),
          "rim_thickness_in": ("<=", 11 / 16, "215.103(c)"), "flat_length_in": (">", 2.5, "215.103(f)(1)"),
          "axle_gouge_depth_in": (">", 1 / 8, "215.105(b)"), "frame_crack_in": (">=", 1 / 4, "215.119(a)(2)"),
          "side_bearing_clearance_in": (">", 3 / 4, "215.119(c)(3)"), "piston_travel_in": (">", 10.5, "232.103(f)(1)"),
          "center_sill_crack_in": (">", 6, "215.121(b)(2)"), "rail_clearance_in": ("<", 2.5, "215.121(a)")}
COMPARE = {"<=": lambda v, l: v <= l, "<": lambda v, l: v < l, ">=": lambda v, l: v >= l, ">": lambda v, l: v > l}


def post(url: str, body: dict) -> dict:
    request = urllib.request.Request(f"{url}/v1/chat/completions", json.dumps(body).encode(),
                                     {"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(request, timeout=300) as response:
            return json.load(response)
    except urllib.error.HTTPError as e:
        sys.exit(f"\n{url} answered {e.code}: {e.read().decode(errors='replace')[:300]}")
    except (urllib.error.URLError, ConnectionError):
        name = "chat" if url == CHAT_URL else "extract"
        sys.exit(f"\nNo answer from {url}. Start it with: ../00-setup/servers.sh start {name}")


def has_adapter() -> bool:
    try:
        with urllib.request.urlopen(f"{EXTRACT_URL}/lora-adapters", timeout=10) as response:
            return bool(json.load(response))
    except (urllib.error.URLError, ConnectionError):
        sys.exit(f"\nNo answer from {EXTRACT_URL}. Start it with: ../00-setup/servers.sh start extract")


def extract(report: str, model: str) -> dict:
    """model: "tuned" (small model + adapter), "base" (the same without it), or "chat" (the 4B model from 01)."""
    body = {"messages": messages(report, detailed=model != "tuned"), "temperature": 0, "max_tokens": 120,
            "response_format": {"type": "json_schema", "json_schema": {"name": "report", "schema": SCHEMA}}}
    if model == "chat":
        body["chat_template_kwargs"] = {"enable_thinking": False}
    else:
        # The adapter is a separate layer of small corrections. Scale 0 switches it off.
        if has_adapter():
            body["lora"] = [{"id": 0, "scale": 1.0 if model == "tuned" else 0.0}]
        elif model == "tuned":
            sys.exit("\nThe server has no adapter. Run train.py and convert.py, then restart it:\n"
                     "../00-setup/servers.sh stop extract && ../00-setup/servers.sh start extract")
    text = post(CHAT_URL if model == "chat" else EXTRACT_URL, body)["choices"][0]["message"]["content"]
    try:
        return json.loads(text)
    except json.JSONDecodeError:  # cut off at max_tokens
        return {"component": None, "location": None, "measurement": None, "value": None}


def verdict(found: dict) -> str:
    """Apply the federal limit in code. No model is involved."""
    if not found["measurement"]:
        return "no measurement, so a person decides"
    value = yours("parse_inches")(found["value"] or "")
    if value is None:
        return f"cannot read the value {found['value']!r}, so a person decides"
    sign, limit, rule = LIMITS[found["measurement"]]
    state = "DEFECTIVE" if COMPARE[sign](value, limit) else "within the limit"
    return f"{state}: {value:g} in, defective if {sign} {limit:g} in (49 CFR {rule})"


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("report")
    p.add_argument("--model", choices=("tuned", "base", "chat"), default="tuned")
    a = p.parse_args()
    started = time.time()
    found = extract(a.report, a.model)
    print(f"\n{json.dumps(found, indent=2)}\n\n{(time.time() - started) * 1000:.0f} ms\n{verdict(found)}")


if __name__ == "__main__":
    main()
