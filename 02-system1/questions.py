"""The question we ask about every report. Editing this file is part of the exercise (step 3)."""

ASK = "Which part of the freight car is this repair report about?"

# Names only. The model has to guess what a shop means by "truck".
BARE = {"type": "choice", "instructions": ASK, "criteria": {
    "wheels": None, "bearings_axles": None, "truck": None, "brakes": None,
    "coupler_draft": None, "car_body": None, "safety_appliances": None}}

# The same options, each with the words a shop would use.
DESCRIBED = {"type": "choice", "instructions": ASK, "criteria": {
    "wheels": "wheel flange, tread, rim or plate; slid flat or shelled wheel",
    "bearings_axles": "roller bearing, bearing seal, end cap, cap screw, adapter, axle, hot box",
    "truck": "side frame, bolster, springs, side bearing, friction wedge, snubber",
    "brakes": "air brake, brake cylinder, piston travel, control valve, air hose",
    "coupler_draft": "coupler, knuckle, lock lift, draft gear, yoke, cushion unit",
    "car_body": "center sill, side sill, center plate, underframe, crossbearer, door",
    "safety_appliances": "ladder, handhold, grab iron, sill step, hand brake"}}

# Yours: start from DESCRIBED and improve it. Copy the dictionary here to change its text.
MINE = DESCRIBED


def prepare(report: str) -> str:
    """Yours too: change how a report is written before the model reads it. Used with MINE only."""
    return report


QUESTIONS = {"bare": BARE, "described": DESCRIBED, "mine": MINE}
