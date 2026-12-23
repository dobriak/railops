#!/usr/bin/env python3
"""Generate synthetic freight car repair records for the RailOps ML exercises.

Every record is invented. Defect limits follow 49 CFR 215.103-215.129 and
232.103(f), but frequencies, costs, shops and wording are made up: use the data
to learn ML technique, never to make a maintenance decision.

Standard library only. The same arguments always give the same records.

    python3 generate.py                      # 5 years, 6 shops, into ./out
    python3 generate.py --seed 7 --weeks 104 --volume 0.5
"""

from __future__ import annotations

import argparse
import csv
import json
import math
import random
from collections import Counter
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path

VERSION = "1.0"

# --- Defect catalogue --------------------------------------------------------


@dataclass(frozen=True)
class Measure:
    """A gaged dimension. Values are whole sixteenths of an inch, so the number
    printed in a report always falls on the same side of the limit as its label."""

    name: str
    limit: float  # inches
    bad_when: str  # one of: <=  <  >=  >
    low: float  # range of plausible readings, inches
    high: float

    def is_bad(self, value: float) -> bool:
        return {
            "<=": value <= self.limit,
            "<": value < self.limit,
            ">=": value >= self.limit,
            ">": value > self.limit,
        }[self.bad_when]

    def sample(self, rng: random.Random, bad: bool) -> float:
        steps = range(round(self.low * 16), round(self.high * 16) + 1)
        values = [s / 16 for s in steps if self.is_bad(s / 16) == bad]
        # Readings cluster near the limit: that is where the hard calls are.
        weights = [1 / (1 + 4 * abs(v - self.limit)) for v in values]
        return rng.choices(values, weights)[0]


@dataclass(frozen=True)
class Defect:
    component: str
    cfr: str  # paragraph that makes the bad version a defect
    weight: float
    winter: float  # demand multiplier at the coldest week (1.0 = no season)
    bad: tuple[str, ...]
    # Without a measure: worth reporting, but within limits. With one: neutral
    # wording used on both sides of the limit, so only the number decides.
    ok: tuple[str, ...]
    measure: Measure | None = None
    car_types: tuple[str, ...] = ()  # empty = any


DEFECTS = (
    # Wheels
    Defect("wheels", "215.103(a)", 7, 1.3,
           ("flange worn thin at {pos}, gaged {m}", "{pos} wheel thin flange {m}"),
           ("flange wear at {pos}, gaged {m}", "{pos} wheel flange checked {m}, some wear"),
           Measure("flange_thickness_in", 7 / 8, "<=", 0.625, 1.25)),
    Defect("wheels", "215.103(b)", 3, 1.2,
           ("high flange at {pos}, height {m}", "tread worn hollow at {pos}, flange height reads {m}"),
           ("flange height at {pos} reads {m}", "tread wear at {pos}, flange height {m}"),
           Measure("flange_height_in", 1.5, ">=", 1.0, 1.75)),
    Defect("wheels", "215.103(c)", 4, 1.2,
           ("thin rim at {pos}, {m} left", "{pos} rim thickness down to {m}"),
           ("rim at {pos} measured {m}", "{pos} rim thickness {m}, getting low"),
           Measure("rim_thickness_in", 11 / 16, "<=", 0.5, 1.25)),
    Defect("wheels", "215.103(f)(1)", 9, 1.9,
           ("slid flat at {pos}, {m} long", "shelled spot on tread at {pos} measuring {m}",
            "wheel pounding on approach, found flat at {pos} {m}"),
           ("slid flat at {pos}, {m} long", "shelling on tread at {pos}, {m}"),
           Measure("flat_length_in", 2.5, ">", 0.75, 4.5)),
    Defect("wheels", "215.103(d)", 2, 1.5,
           ("crack found in plate at {pos}", "rim broken out at {pos}", "crack running from tread into rim at {pos}"),
           ("suspected crack in plate at {pos}, cleaned and checked, scale only no crack",
            "mark on rim at {pos} looked like a crack, no crack found")),
    # Bearings and axles
    Defect("bearings_axles", "215.115(a)(1)", 6, 1.0,
           ("roller bearing at {pos} discolored from heat", "overheated bearing at {pos}, seal distorted",
            "hot box detector alarm, {pos} bearing blued"),
           ("hot box detector alert at {pos}, bearing cool on arrival, no discoloration",
            "bearing at {pos} checked after detector trend alert, normal temp no damage")),
    Defect("bearings_axles", "215.115(a)(3)", 6, 0.9,
           ("bearing seal at {pos} leaking grease, droplets formed", "grease slung on {pos} wheel plate, seal loose",
            "seal damaged at {pos}, losing lube"),
           ("old grease film around seal at {pos}, dry, seal tight", "light grease stain near {pos} bearing, not leaking")),
    Defect("bearings_axles", "215.115(a)(2)", 4, 1.0,
           ("cap screw missing at {pos} end cap", "loose cap screw on {pos} bearing", "locking plate broken at {pos} end cap"),
           ("cap screws at {pos} checked tight, lock tabs in place", "end cap at {pos} dirty, all cap screws present and tight")),
    Defect("bearings_axles", "215.117", 3, 1.0,
           ("adapter cracked at {pos}", "bearing adapter at {pos} out of position", "adapter crown worn at {pos}, frame riding on relief"),
           ("adapter at {pos} shows light crown wear, seated ok", "adapter at {pos} inspected, seated and not cracked")),
    Defect("bearings_axles", "215.105(b)", 1, 1.0,
           ("axle gouged between wheel seats, {m} deep", "gouge in axle body {m} deep near {pos}"),
           ("scuff on axle body between wheel seats, {m} deep", "gouge in axle {m} deep near {pos}"),
           Measure("axle_gouge_depth_in", 1 / 8, ">", 0.0625, 0.375)),
    # Trucks
    Defect("truck", "215.119(a)(2)", 2, 1.2,
           ("side frame cracked at {end} truck, {m} transverse on tension member",
            "transverse crack in bolster tension side {end}, {m}"),
           ("transverse crack on side frame tension member at {end}, {m}",
            "casting crack on bolster tension side {end}, {m} transverse"),
           Measure("frame_crack_in", 1 / 4, ">=", 0.0625, 2.0)),
    Defect("truck", "215.119(c)(3)", 5, 1.0,
           ("side bearing clearance {m} total at {end}", "excess side bearing clearance at {end}, total {m}"),
           ("side bearing clearance at {end} total {m}", "checked side bearings {end}, {m} total clearance"),
           Measure("side_bearing_clearance_in", 3 / 4, ">", 0.25, 1.5)),
    Defect("truck", "215.119(d)(3)", 5, 1.4,
           ("two outer springs broken in {end} spring nest", "{end} truck spring cluster has 3 broken outers",
            "outer springs missing in {end} nest, two gone"),
           ("one outer spring broken in {end} nest, rest good", "single cracked outer coil at {end} truck")),
    Defect("truck", "215.119(b)", 6, 1.0,
           ("friction wedge worn past indicator at {end} truck", "snubber wear plate missing {end}",
            "snubber spring broken at {end} truck, car hunting"),
           ("friction wedge wear at {end} truck, not to indicator yet", "snubber plate at {end} worn but tight and in place")),
    # Brakes
    Defect("brakes", "232.103(f)(1)", 8, 1.5,
           ("piston travel {m} on 12 inch stroke cylinder", "long piston travel, {m}, 12 in stroke cyl"),
           ("piston travel {m} on 12 inch stroke cylinder", "12 in stroke cyl, travel measured {m}"),
           Measure("piston_travel_in", 10.5, ">", 7.0, 12.5)),
    Defect("brakes", "232.103(f)", 9, 2.1,
           ("air brake cut out, will not apply", "brakes will not set on test", "brake cylinder leaking off, will not hold",
            "control valve stuck, no application on this car"),
           ("brakes slow to set on first test, retest good", "reported dead brakes, tested ok, applies and holds",
            "small air leak at hose gasket, replaced, brakes set and hold")),
    # Couplers and draft
    Defect("coupler_draft", "215.123(c)", 7, 1.5,
           ("knuckle cracked on pulling face, {end}", "broken knuckle {end}", "train separated, knuckle broke at {end}"),
           ("knuckle at {end} worn, no crack on pulling face", "rust line on {end} knuckle, checked not cracked")),
    Defect("coupler_draft", "215.123(f)", 5, 1.4,
           ("lock lift inoperative at {end}", "coupler lock bent at {end}, will not stay locked",
            "no anticreep protection on {end} coupler, lock walking up"),
           ("lock lift stiff at {end}, freed up and working", "coupler at {end} slow to lock, cleaned, locks and tests ok")),
    Defect("coupler_draft", "215.127", 5, 1.1,
           ("draft gear inoperative at {end}, excess slack", "yoke broken {end}", "follower plate broken at {end}",
            "draft key retainer missing {end}"),
           ("some slack in draft gear at {end}, working", "draft key at {end} worn, retainer in place")),
    Defect("coupler_draft", "215.129", 3, 1.2,
           ("cushion unit at {end} leaking, droplets forming, no indicator fitted", "end of car cushioning broken {end}"),
           ("cushion unit at {end} has old oil film, dry, no droplets", "cushioning at {end} checked, strokes normal")),
    # Car body
    Defect("car_body", "215.121(b)(2)", 2, 1.1,
           ("center sill cracked {m} near {end}", "found {m} crack in center sill"),
           ("center sill crack {m} near {end}", "crack in center sill, {m} long"),
           Measure("center_sill_crack_in", 6, ">", 1.0, 14.0)),
    Defect("car_body", "215.121(a)", 3, 1.0,
           ("underframe part hanging {m} above rail", "low clearance {m} over top of rail at {end}"),
           ("clearance over top of rail {m} at {end}", "hanging bracket reported, {m} above rail"),
           Measure("rail_clearance_in", 2.5, "<", 0.75, 5.0)),
    Defect("car_body", "215.121(e)", 3, 1.1,
           ("center plate broken at {end}", "piece of center plate missing {end}", "center plate loose at {end}, not secured"),
           ("center plate at {end} dry and noisy, secure, greased", "center plate {end} shows wear, no cracks, secure")),
    Defect("car_body", "215.121(f)", 3, 1.0,
           ("side sill broken by {end}", "crossbearer broken", "body bolster broken at {end}"),
           ("side sill dented near {end}, not broken", "side sheet dent and scrape, sill straight")),
    Defect("car_body", "215.121(d)", 5, 1.0,
           ("side door off hanger, could come loose", "door hanger broken, door hanging out"),
           ("side door hard to open, hangers good", "door track dirty, cleaned, hangers ok"),
           car_types=("box",)),
    # Safety appliances. The governing section of Part 231 depends on car type.
    Defect("safety_appliances", "231", 5, 1.0,
           ("ladder rung missing at {end}", "handhold broken {end}", "sill step torn off at {corner}", "grab iron loose at {corner}"),
           ("handhold at {end} bent slightly, tight, clearance ok", "paint worn off sill step at {corner}, secure")),
    Defect("safety_appliances", "231", 4, 1.7,
           ("hand brake will not hold", "hand brake wheel broken", "hand brake chain broken at {end}"),
           ("hand brake stiff, lubed, holds ok", "hand brake reported weak, tested and holds")),
)
COMPONENTS = tuple(dict.fromkeys(d.component for d in DEFECTS))

# Reports that name a symptom and leave the cause open. No classifier can be
# right every time on these, so a good one should be unsure.
VAGUE = (
    ("crew says car rides rough", ("wheels", "truck", "bearings_axles")),
    ("smoke reported near {end}", ("brakes", "bearings_axles")),
    ("loud banging noise at {end} when moving", ("wheels", "truck", "coupler_draft")),
    ("wayside detector flagged hot wheel {pos}", ("brakes", "bearings_axles", "wheels")),
    ("something dragging under car", ("brakes", "car_body", "safety_appliances")),
    ("car set out by crew, see inspector", COMPONENTS),
)

CODES = {"wheels": "WHL", "bearings_axles": "BRG", "truck": "TRK", "brakes": "BRK",
         "coupler_draft": "CPL", "car_body": "BDY", "safety_appliances": "SAF"}
# What a clerk picks when picking wrong: mistakes go to neighbours, not at random.
CONFUSED_WITH = {"wheels": ("bearings_axles", "truck", "brakes"), "bearings_axles": ("wheels", "truck"),
                 "truck": ("bearings_axles", "wheels", "car_body"), "brakes": ("safety_appliances", "wheels"),
                 "coupler_draft": ("car_body",), "car_body": ("truck", "safety_appliances"),
                 "safety_appliances": ("car_body", "brakes")}
REPAIRS = {"wheels": "replaced wheel set", "bearings_axles": "replaced roller bearing",
           "truck": "renewed truck parts", "brakes": "repaired air brake and tested",
           "coupler_draft": "replaced coupler parts", "car_body": "welded and straightened body",
           "safety_appliances": "replaced safety appliance"}
HOURS = {"wheels": 6.0, "bearings_axles": 7.0, "truck": 8.0, "brakes": 3.0,
         "coupler_draft": 3.5, "car_body": 10.0, "safety_appliances": 1.5}

# --- Shops, wording and time -------------------------------------------------


@dataclass(frozen=True)
class Shop:
    id: str
    weekly: float  # average work orders per week at the start
    growth: float  # yearly growth rate
    cold: float  # strength of the winter effect
    style: str
    miscoded: float  # share of component codes entered wrong
    opens: float = 0.0  # position in the timeline, 0..1


SHOPS = (
    Shop("SHOP-A", 22, 0.03, 1.0, "plain", 0.04),
    Shop("SHOP-B", 16, 0.00, 0.3, "terse", 0.05),
    Shop("SHOP-C", 14, 0.06, 1.3, "caps", 0.05),
    Shop("SHOP-D", 10, -0.04, 0.8, "plain", 0.15),
    Shop("SHOP-E", 8, 0.02, 0.5, "wordy", 0.04),
    Shop("SHOP-F", 15, 0.10, 0.9, "jargon", 0.05, opens=0.7),
)
CAR_TYPES = {"covered_hopper": 30, "tank": 25, "box": 15, "gondola": 15, "flat": 15}

TERSE = (("bearing", "brg"), ("coupler", "cplr"), ("cracked", "crkd"), ("broken", "brkn"), ("missing", "msg"),
         ("inoperative", "inop"), ("measured", "meas"), ("clearance", "clr"), ("spring", "spg"), ("brakes", "brks"),
         ("brake", "brk"), ("wheel", "whl"), ("center", "ctr"), ("replaced", "repl"), ("checked", "chkd"), ("total", "tot"))
# SHOP-F opens late and brings its own words: vocabulary absent from earlier years.
JARGON = (("slid flat", "skidded tread"), ("wheel", "roller"), ("knuckle", "claw"), ("roller bearing", "cartridge"),
          ("bearing seal", "cartridge seal"), ("handhold", "grab"), ("side frame", "truck side"), ("piston travel", "stick-out"),
          ("friction wedge", "shoe wedge"), ("broken", "busted"), ("hand brake", "winder"), ("coupler", "drawhead"))
WORDY = (("During inbound inspection the inspector noted: ", " Please advise."),
         ("Car arrived on the morning transfer. ", " Car held on track 4 pending review."),
         ("Reported by the yard. ", " Rest of car looked normal."))


def inches(value: float, rng: random.Random) -> str:
    """Write a measurement the way different people do: 1-1/2 in, 1.5", 1.5 inches."""
    if rng.random() < 0.5:
        return f"{value:.4f}".rstrip("0").rstrip(".") + rng.choice((" in", '"', " inches"))
    whole, sixteenths = divmod(round(value * 16), 16)
    if not sixteenths:
        return f"{whole} in"
    div = math.gcd(sixteenths, 16)
    frac = f"{sixteenths // div}/{16 // div}"
    return (f"{whole}-{frac}" if whole else frac) + rng.choice((" in", '"'))


def typo(text: str, rng: random.Random) -> str:
    """Swap two neighbouring letters in one longer word. Numbers stay intact."""
    words = text.split(" ")
    spots = [i for i, w in enumerate(words) if len(w) > 4 and w.isalpha()]
    if not spots:
        return text
    i = rng.choice(spots)
    k = rng.randrange(1, len(words[i]) - 2)
    w = words[i]
    words[i] = w[:k] + w[k + 1] + w[k] + w[k + 2:]
    return " ".join(words)


def fill(template: str, rng: random.Random, measurement: str = "") -> tuple[str, str]:
    """Return the report text and the location it names ("" if it names none)."""
    end = rng.choice(("A", "B"))
    side = rng.choice("LR")
    places = {"pos": f"{side}{rng.randint(1, 4)}", "end": f"{end}-end", "corner": f"{end}{side} corner"}
    location = next((v for k, v in places.items() if f"{{{k}}}" in template), "")
    return template.format(**places, m=measurement), location


def restyle(text: str, style: str, rng: random.Random) -> str:
    if style in ("terse", "jargon"):
        for old, new in TERSE if style == "terse" else JARGON:
            if rng.random() < 0.8:
                text = text.replace(old, new)
    if style == "wordy":
        before, after = rng.choice(WORDY)
        text = before + text[0].upper() + text[1:] + "." + after
    if rng.random() < 0.12:
        text = typo(text, rng)
    return text.upper() if style == "caps" else text


def poisson(mean: float, rng: random.Random) -> int:
    limit, product, count = math.exp(-mean), rng.random(), 0
    while product > limit:
        product *= rng.random()
        count += 1
    return count


def coldness(day: date) -> float:
    """1.0 in late January, 0.0 in late July."""
    return 0.5 + 0.5 * math.cos(2 * math.pi * (day.timetuple().tm_yday - 25) / 365.25)


def holiday_factor(monday: date) -> float:
    for offset in range(7):
        d = monday + timedelta(days=offset)
        if (d.month, d.day) in ((12, 25), (7, 4)):
            return 0.6
        if d.month == 11 and d.weekday() == 3 and 22 <= d.day <= 28:  # Thanksgiving
            return 0.7
    return 1.0


# --- Generation --------------------------------------------------------------


def generate(seed: int, start: date, weeks: int, volume: float):
    rng = random.Random(seed)
    end = start + timedelta(weeks=weeks)
    types = rng.choices(list(CAR_TYPES), list(CAR_TYPES.values()), k=4000)
    # Real reporting marks contain only letters, so "ZZ1" cannot name a real owner.
    cars = [(f"ZZ{rng.randint(1, 5)} {100000 + i}", t) for i, t in enumerate(types)]

    detector_week = round(weeks * 0.6)  # new wayside detectors: more bearing reports from here on
    storms = {(s.id, w) for s in rng.sample(SHOPS[:5], 2)
              for w0 in [rng.randrange(weeks // 4, max(weeks // 4 + 1, weeks - 8))] for w in (w0, w0 + 1, w0 + 2)}

    orders, truth, weekly = [], [], []
    busy = {s.id: 0.0 for s in SHOPS}
    for week in range(weeks):
        monday = start + timedelta(weeks=week)
        cold = coldness(monday)
        for shop in SHOPS:
            if week < round(shop.opens * weeks):
                continue
            weights = [d.weight * (1 + (d.winter - 1) * cold * shop.cold)
                       * (1.8 if d.component == "bearings_axles" and week >= detector_week else 1.0) for d in DEFECTS]
            season = sum(weights) / sum(d.weight for d in DEFECTS)
            # Busy and slow spells last a few weeks, so last week carries information.
            busy[shop.id] = 0.7 * busy[shop.id] + rng.gauss(0, 0.08)
            mean = (shop.weekly * volume * (1 + shop.growth) ** (week / 52) * season * holiday_factor(monday)
                    * math.exp(busy[shop.id]) * (2.2 if (shop.id, week) in storms else 1.0))
            count = poisson(mean, rng)
            weekly.append({"shop_id": shop.id, "week_start": monday.isoformat(), "work_orders": count})
            for _ in range(count):
                opened = monday + timedelta(days=rng.choices(range(7), (6, 6, 6, 6, 6, 2, 1))[0])
                order, key = make_order(rng, shop, opened, weights, cars, end)
                recent = orders[-1] if orders and orders[-1]["shop_id"] == shop.id else None
                if recent and rng.random() < 0.03:
                    # The same report keyed in twice under a new number.
                    source = truth[-1]
                    order = {**recent, "opened_date": max(recent["opened_date"], order["opened_date"]),
                             "report_text": typo(recent["report_text"], rng)}
                    if order["closed_date"]:
                        order["closed_date"] = max(order["closed_date"], order["opened_date"])
                    key = {**source, "duplicate_of": source["duplicate_of"] or source["work_order_id"]}
                number = f"WO-{len(orders) + 1:06d}"
                orders.append({**order, "work_order_id": number})
                truth.append({**key, "work_order_id": number})
    return orders, truth, weekly


def make_order(rng, shop, opened, weights, cars, end):
    car_id, car_type = rng.choice(cars)
    usable = [w if not d.car_types or car_type in d.car_types else 0 for d, w in zip(DEFECTS, weights)]
    defect = rng.choices(DEFECTS, usable)[0]
    bad = rng.random() < 0.55
    value = defect.measure.sample(rng, bad) if defect.measure else None

    vague = [t for t, parts in VAGUE if defect.component in parts]
    is_vague = rng.random() < 0.07
    if is_vague:
        text, location = fill(rng.choice(vague), rng)
    else:
        alarmed = bad and not (defect.measure and rng.random() < 0.7)
        written = inches(value, rng) if defect.measure else ""
        text, location = fill(rng.choice(defect.bad if alarmed else defect.ok), rng, written)
    text = restyle(text, shop.style, rng)

    miscoded = rng.random() < shop.miscoded
    coded = rng.choice(CONFUSED_WITH[defect.component]) if miscoded else defect.component
    code_in_text = rng.random() < 0.05
    if code_in_text:
        text = f"[{CODES[coded]}] {text}"

    hours = round(max(0.3, HOURS[defect.component] * (1 if bad else 0.2) * math.exp(rng.gauss(0, 0.35))), 1)
    closed = opened + timedelta(days=(1 if bad else 0) + int(rng.expovariate(1 / (hours * 0.6))))
    done = closed < end  # work still open when the extract was taken has no outcome yet
    overruled = rng.random() < 0.03
    order = {
        "work_order_id": "", "opened_date": opened.isoformat(), "shop_id": shop.id, "car_id": car_id,
        "car_type": car_type, "report_text": text, "component": coded,
        # Gage readings often never reach the structured field, even when the text has them.
        "measurement_name": "", "measurement_value": "",
        "closed_date": closed.isoformat() if done else "",
        "disposition": ("bad_order" if bad != overruled else "return_to_service") if done else "",
        "repair_text": (REPAIRS[defect.component] if bad else "inspected, no repair needed") if done else "",
        "labor_hours": hours if done else "",
    }
    if defect.measure and rng.random() < 0.6:
        order |= {"measurement_name": defect.measure.name, "measurement_value": value}
    key = {
        "work_order_id": "", "true_component": defect.component, "true_out_of_service": int(bad),
        "cfr_reference": defect.cfr, "true_measurement": "" if value is None else value,
        # What a perfect reader could extract from report_text alone.
        "text_location": location,
        "text_measurement_name": "" if value is None or is_vague else defect.measure.name,
        "text_measurement_value": "" if value is None or is_vague else value,
        "is_vague": int(is_vague), "is_miscoded": int(miscoded), "code_in_text": int(code_in_text),
        "disposition_overruled": int(overruled), "duplicate_of": "",
    }
    return order, key


def write_csv(path: Path, rows: list[dict]) -> None:
    with path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0]), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main() -> None:
    p = argparse.ArgumentParser(description="Generate synthetic freight car repair records.")
    p.add_argument("--seed", type=int, default=49)
    p.add_argument("--start", type=date.fromisoformat, default=date(2021, 1, 4), help="first week, a Monday")
    p.add_argument("--weeks", type=int, default=260)
    p.add_argument("--volume", type=float, default=1.0, help="scale the number of work orders")
    p.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "out")
    a = p.parse_args()
    if a.start.weekday() != 0:
        p.error("--start must be a Monday")
    if a.weeks < 20:
        p.error("--weeks must be at least 20")
    if not 0.1 <= a.volume <= 10:
        p.error("--volume must be between 0.1 and 10")

    orders, truth, weekly = generate(a.seed, a.start, a.weeks, a.volume)
    (a.out / "instructor").mkdir(parents=True, exist_ok=True)
    write_csv(a.out / "work_orders.csv", orders)
    write_csv(a.out / "weekly_volume.csv", weekly)
    write_csv(a.out / "instructor" / "answer_key.csv", truth)
    (a.out / "manifest.json").write_text(json.dumps({
        "synthetic": True, "generator_version": VERSION, "seed": a.seed, "start": a.start.isoformat(),
        "weeks": a.weeks, "volume": a.volume, "work_orders": len(orders)}, indent=2) + "\n")

    print(f"{len(orders):,} synthetic work orders, {a.weeks} weeks, seed {a.seed} -> {a.out}")
    for name, n in Counter(o["component"] for o in orders).most_common():
        print(f"  {name:<18}{n:>7,}")


if __name__ == "__main__":
    main()
