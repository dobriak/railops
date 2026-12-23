# Synthetic repair records

Real shops could not share their records, so these are invented. The same command always produces the same data.

```bash
python3 generate.py          # writes ./out, takes about a second, needs Python 3.10+
python3 -m unittest          # optional: check the generator
```

Useful options: `--seed`, `--weeks`, `--volume`, `--out`. Running it again replaces the files in the output folder.

> **For training only.** Defect limits follow 49 CFR Part 215 and § 232.103(f). Everything else, including how often
> defects happen, repair hours, shops and wording, is made up. Never use this data or a model trained on it to decide
> whether a car is safe.

## `work_orders.csv`: one row per reported problem

| Column | Meaning |
|---|---|
| `work_order_id` | Order number |
| `opened_date` | Day the report was entered |
| `shop_id` | One of six fictional shops |
| `car_id`, `car_type` | Fictional car. Reporting marks contain a digit, so they cannot match a real owner |
| `report_text` | What the inspector or crew wrote |
| `component` | Component group chosen by the shop clerk |
| `measurement_name`, `measurement_value` | Gage reading in inches, if someone filled it in |
| `closed_date` | Day the work finished. Empty if still open |
| `disposition` | `bad_order` (held for repair) or `return_to_service` |
| `repair_text`, `labor_hours` | What was done and how long it took |

In `report_text`, `A-end`/`B-end` are the ends of the car, and `L1`–`R4` are wheel positions by side and axle.

## `weekly_volume.csv`: one row per shop per week

`shop_id`, `week_start` (a Monday), `work_orders` (number opened that week). Use this for forecasting.

Treat it as you would any real extract: look before you model, and don't assume every label is right.
`out/instructor/` holds the answer key, so leave it closed until your exercise tells you to use it.
