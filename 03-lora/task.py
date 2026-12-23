"""The task: what goes in, and what must come out. Shared by training, serving and scoring."""

import json
import os
import sys

COMPONENTS = ("wheels", "bearings_axles", "truck", "brakes", "coupler_draft", "car_body", "safety_appliances", "unclear")
MEASUREMENTS = ("flange_thickness_in", "flange_height_in", "rim_thickness_in", "flat_length_in", "axle_gouge_depth_in",
                "frame_crack_in", "side_bearing_clearance_in", "piston_travel_in", "center_sill_crack_in",
                "rail_clearance_in")
FIELDS = ("component", "location", "measurement", "value")

# The fine-tuned model learned the task from examples, so one line is enough.
SHORT_PROMPT = "Turn the freight car repair report into JSON."

# A model that was not trained on the task needs everything spelled out.
LONG_PROMPT = f"""Turn the freight car repair report into JSON with these fields:
- component: one of {", ".join(COMPONENTS)}. Use unclear if the report gives only a symptom and names no part.
  Trucks include side frames, bolsters, springs, side bearings and friction wedges. Safety appliances include ladders,
  handholds, sill steps and hand brakes. Coupler_draft includes knuckles, yokes, draft gear and cushion units. Car_body
  includes sills, center plates, doors and anything hanging too low.
- location: a wheel position such as L1 or R4, an end written as A-end or B-end, a corner written as AL corner, or null.
- measurement: what was measured, one of {", ".join(MEASUREMENTS)}, or null.
- value: the measured number exactly as written, without the unit, or null. A cylinder's stroke is not a measurement."""

EXAMPLES = (
    ("flange worn thin at L2, gaged 7/8 in",
     {"component": "wheels", "location": "L2", "measurement": "flange_thickness_in", "value": "7/8"}),
    ("LONG PISTON TRAVEL, 11-1/4\", 12 IN STROKE CYL",
     {"component": "brakes", "location": None, "measurement": "piston_travel_in", "value": "11-1/4"}),
    ("excess side brg clr at A-end, tot 1.125 in",
     {"component": "truck", "location": "A-end", "measurement": "side_bearing_clearance_in", "value": "1.125"}),
    ("Reported by the yard. Handhold broken B-end. Rest of car looked normal.",
     {"component": "safety_appliances", "location": "B-end", "measurement": None, "value": None}),
    ("crew says car rides rough", {"component": "unclear", "location": None, "measurement": None, "value": None}),
)


def messages(report: str, detailed: bool = False) -> list[dict]:
    if not detailed:
        return [{"role": "system", "content": SHORT_PROMPT}, {"role": "user", "content": report}]
    turns = [{"role": "system", "content": LONG_PROMPT}]
    for example, answer in EXAMPLES:
        turns += [{"role": "user", "content": example}, {"role": "assistant", "content": json.dumps(answer)}]
    return turns + [{"role": "user", "content": report}]


def yours(name: str):
    """Fetch a function from exercises.py, or from solutions.py if LORA_SOLUTIONS=1."""
    if os.environ.get("LORA_SOLUTIONS") == "1":
        import solutions as module
    else:
        import exercises as module
    function = getattr(module, name)

    def call(*args, **kwargs):
        try:
            return function(*args, **kwargs)
        except NotImplementedError:
            sys.exit(f"\nThis needs {name}() in exercises.py. Write it, or use ours: put LORA_SOLUTIONS=1 before the command.")
    return call
