# Instructor notes: what is hidden in the data

Spoilers. `out/instructor/answer_key.csv` joins to `work_orders.csv` on `work_order_id`.

## Planted problems

| Problem | How it appears | Answer key column | What it teaches |
|---|---|---|---|
| Wrong labels | About 6% of `component` codes, 15% at SHOP-D, usually a neighbouring group | `is_miscoded`, `true_component` | Accuracy against bad labels has a ceiling |
| Label in the text | About 5% of reports start with a code such as `[BRK]` | `code_in_text` | Leakage; strip it before training |
| Information from the future | `repair_text`, `labor_hours`, `closed_date` are written after the outcome | none | Only use what is known at prediction time |
| Vague reports | About 7%, such as "crew says car rides rough" | `is_vague` | Calibration, and when to send a case to a person |
| Duplicates | About 3% are entered twice with a small typo | `duplicate_of` | Remove them before splitting |
| New vocabulary | SHOP-F opens 70% of the way through and uses its own jargon | none | Split by time, not at random |
| Numbers decide | Neutral wording is used on both sides of a limit | `true_out_of_service`, `text_measurement_value` | Extract the number, then apply a rule in code |
| Overruled decisions | About 3% of dispositions contradict the finding | `disposition_overruled` | People disagree too |
| Unfinished work | The newest orders have no outcome | none | Don't read "missing" as "negative" |

For forecasting: winter peaks that vary by shop, holiday dips, growth or decline, busy spells lasting a few weeks, a
three-week storm surge at two shops, more bearing reports from 60% of the way through, and SHOP-F's short history.

`cfr_reference` gives the governing paragraph, for the capstone. Safety appliances say only `231`, because the section
depends on car type. For a vague report it is the hidden cause, which nobody could infer from the text.

The `text_*` columns hold what a perfect reader could extract from the report. Use them as targets for structured extraction.

## Reference results (seed 49, default settings)

Trained on 2021–2024 and tested on 2025, using TF-IDF with logistic regression:

| Task | Result |
|---|---|
| Component, always guessing the most common | 19.1% |
| Component, scored against shop codes / true component | 90.2% / 95.2% |
| Component, vague reports only | 35.3% |
| Component on SHOP-F, trained only on data from before it opened | 93.7% (95.3% on other shops) |
| Disposition from `report_text`: measured / unmeasured defects | 74.2% / 92.7% |
| Disposition with `repair_text` leaked in | 97.0% |

Forecasting baselines, mean absolute error in work orders per shop per week (SHOP-F excluded):

| Weeks ahead | Last value | Four-week average | Smoothed last year |
|---|---|---|---|
| 1 | 5.17 | 4.37 | – |
| 4 | 5.78 | 4.65 | 4.66 |
| 12 | 5.88 | 4.95 | 4.66 |

## Exercise 02 talking points

- Lowercasing helps on dev and test. Rewording from dev mistakes helps only on dev. Ask everyone for both scores.
- `limits.py`: the model gives about the same answer for every reading, so it never uses the number.
- `verify.py` measures `test` again. Anyone who tunes until it passes has turned `test` into a second `dev`.

## Exercise 03 talking points

- The dangerous mistakes are the silent ones: a wrong measurement name with a right number flips the verdict.
- The untrained small model repeats numbers from the examples in its prompt. Ask who noticed.
- Colab: have someone run the notebook the day before. Free GPU access and library versions change.

## Exercise 04 talking points

- Shops: 13-week average 4.29, Chronos 4.11. Let people argue about whether 4% is worth it.
- The storm surge and the detector change are in the data. Nobody should call them forecast failures.
- The baseline table above was measured separately, so its numbers differ slightly from the exercise.

## Exercise 05 talking points

- `dev` shows a perfect gate, `test` doesn't. Ask for a prediction before anyone runs `test`.
- "brg ... detector trend alert" fools both models at once. Agreement is evidence only when mistakes are independent.
- Let people read `--always-write` output aloud. The bad sentences sound as confident as the good ones.
- People who used our solutions in 01 to 03 can still do this one with `CAP_SOLUTIONS=1`. Results depend on each person's adapter.
- Everyone needs about 6 GB of free memory. Check this before class.

## Limits

Reports come from a fixed set of templates, so every score here is higher than real shop text would give. Component
classification is nearly solved by TF-IDF: use it to show that a simple baseline can be enough, not to justify LoRA.
