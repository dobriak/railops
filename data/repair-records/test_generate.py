"""Run with: python3 -m unittest -v   (from this directory)"""

import re
import unittest
from collections import Counter
from datetime import date

import generate as g

ARGS = (3, date(2021, 1, 4), 104, 1.0)


def read_inches(text):
    """Independent parser for the measurement written in a report."""
    text = re.sub(r"12 in(ch)? [a-z]+ cyl", "", text, flags=re.I)  # cylinder size, not a reading
    m = re.search(r'(?:(\d+)-)?(\d+)/(\d+)(?: in|")', text, re.I)
    if m:
        return int(m[1] or 0) + int(m[2]) / int(m[3])
    m = re.search(r'(?<![A-Z\d.])(\d+(?:\.\d+)?)(?: i[a-z]+|")', text, re.I)
    return float(m[1]) if m else None


class GeneratorTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.orders, cls.truth, cls.weekly = g.generate(*ARGS)

    def test_same_seed_same_data_other_seed_differs(self):
        self.assertEqual((self.orders, self.truth, self.weekly), g.generate(*ARGS))
        self.assertNotEqual(self.orders, g.generate(4, *ARGS[1:])[0])

    def test_answer_key_lines_up_and_weekly_counts_match(self):
        self.assertEqual([o["work_order_id"] for o in self.orders], [t["work_order_id"] for t in self.truth])
        self.assertEqual(sum(w["work_orders"] for w in self.weekly), len(self.orders))
        counts = Counter()
        for o in self.orders:
            d = date.fromisoformat(o["opened_date"])
            counts[o["shop_id"], date.fromordinal(d.toordinal() - d.weekday()).isoformat()] += 1
        for w in self.weekly:
            self.assertEqual(counts[w["shop_id"], w["week_start"]], w["work_orders"])

    def test_printed_measurement_agrees_with_label(self):
        rules = {d.cfr: d.measure for d in g.DEFECTS if d.measure}
        checked = Counter()
        for o, t in zip(self.orders, self.truth):
            rule = rules.get(t["cfr_reference"])
            if not rule or t["is_vague"]:
                continue
            value = read_inches(o["report_text"])
            self.assertEqual(value, t["true_measurement"], o["report_text"])
            self.assertEqual(rule.is_bad(value), bool(t["true_out_of_service"]), o["report_text"])
            self.assertEqual(value, t["text_measurement_value"])
            checked[t["cfr_reference"]] += 1
        self.assertEqual(set(checked), set(rules))

    def test_location_is_in_the_text(self):
        for o, t in zip(self.orders, self.truth):
            code = t["text_location"].split(" ")[0]  # the word "corner" may have a typo
            self.assertIn(code.lower(), o["report_text"].lower())
            if not t["text_location"]:
                self.assertIsNone(re.search(r"\b[AB]-end\b|\b[LR][1-4]\b", o["report_text"], re.I))

    def test_limits_at_the_boundary(self):
        # Exactly on the limit, from the text of 49 CFR 215 and 232.103(f)(1).
        on_limit = {"flange_thickness_in": (0.875, True), "flange_height_in": (1.5, True),
                    "rim_thickness_in": (0.6875, True), "flat_length_in": (2.5, False),
                    "axle_gouge_depth_in": (0.125, False), "frame_crack_in": (0.25, True),
                    "side_bearing_clearance_in": (0.75, False), "piston_travel_in": (10.5, False),
                    "center_sill_crack_in": (6, False), "rail_clearance_in": (2.5, False)}
        measures = {d.measure.name: d.measure for d in g.DEFECTS if d.measure}
        self.assertEqual(set(measures), set(on_limit))
        for name, (value, bad) in on_limit.items():
            self.assertEqual(measures[name].is_bad(value), bad, name)

    def test_miscoding_dates_and_open_orders(self):
        for o, t in zip(self.orders, self.truth):
            self.assertEqual(o["component"] != t["true_component"], bool(t["is_miscoded"]))
            if o["closed_date"]:
                self.assertGreaterEqual(o["closed_date"], o["opened_date"])
            else:
                self.assertEqual((o["disposition"], o["repair_text"], o["labor_hours"]), ("", "", ""))


if __name__ == "__main__":
    unittest.main()
