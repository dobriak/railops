# 04: Forecast next quarter's repair work (time series)

How many cars will need repair next week, and twelve weeks from now? The answer decides staffing and parts orders. You will
forecast it with a model that has never seen your data, and find out whether it deserves the job.

**Time:** about a day. **You need:** [00-setup](../00-setup/) steps 1 and 2 (the tools). No model server runs in this exercise.

## What you will learn

- How to **back-test**: replay the past honestly, without letting the model see the answers.
- Why every forecast must beat a **simple baseline**, and which baselines to use.
- What a **time-series foundation model** is, and when it earns its place.
- How to forecast a **range** instead of one number, and check that the range is honest.
- How to turn a range into a staffing decision.

```
weekly counts ──cut──▶ past ──models.py──▶ range for 12 weeks ──plan.py──▶ slots to staff
                  └──▶ hidden future ──backtest.py──▶ how wrong were we?
```

| File | Role |
|---|---|
| `exercises.py` | **Yours to write:** three short functions |
| `data.py`, `models.py`, `backtest.py`, `plan.py`, `plot.py` | The pipeline |
| `solutions.py`, `verify.py` | Our versions of your functions, and the final check |

## Set up

```bash
python3 data/repair-records/generate.py       # from the top folder, if you skipped 02 and 03
cd 04-forecasting && uv sync                  # about 1 GB; run everything below from this folder
uv run data.py                                # 8 MB of real railroad data, for step 4
```

The model is Chronos-2-small (110 MB, downloaded on first use). It was trained on a large mix of other time series, much as a language
model is trained on text. You give it a history, and it continues the series. There is no training step.

## Steps

### 1. Look before you model

```bash
uv run plot.py            # then open out/forecast.png
uv run plot.py --series SHOP-F
```

Write down what you see: is there a season, a trend, odd weeks, a short history? Look at the last week of SHOP-A. What
happened, and could the model have known?

### 2. Replay the past honestly

You can't wait twelve weeks to learn whether a forecast was good. So stand at a point in the past, hide everything after it,
forecast, and compare. Do that at many points, because one could be luck. Write `cut_points()`, then:

```bash
uv run test_exercises.py
```

### 3. Beat something simple

Write `same_week_last_year()`, then:

```bash
uv run backtest.py
```

Our results on five shops, at 24 cut points each. "Average miss" is in work orders per week:

| Model | Average miss | vs 13-week average |
|---|---|---|
| last value | 5.84 | +37% |
| average of 4 weeks | 4.58 | +7% |
| average of 13 weeks | 4.29 | – |
| same week last year | 5.41 | +28% |
| Chronos | 4.11 | -4% |
| Chronos + holidays | 4.08 | -5% |

- **"Same week last year" sounds sensible and does badly**, even though our data has a real winter peak. One noisy week is a poor
  guide to another noisy week.
- **The foundation model wins by 4%.** Is that worth 1 GB of libraries? If you had only compared it with "last value",
  you would have reported a 30% improvement. Always say what you compared with.
- **Holidays** are known in advance, so the model may use them. That is allowed. Next winter's actual weather is not.
- SHOP-F is missing: it has too little history. Step 7 comes back to that.

### 4. Try real data

These are public weekly reports that the largest US railroads file with the Surface Transportation Board (EP 724):

```bash
uv run backtest.py --data cars            # cars on line
uv run backtest.py --data dwell           # hours a car waits in a terminal
uv run backtest.py --data chemicals       # carloads of chemicals
```

Change against the 13-week average, with data up to December 16, 2026. Yours will differ a little, because the file grows
every week:

| Model | cars | dwell | chemicals |
|---|---|---|---|
| last value | -7% | +4% | +8% |
| average of 4 weeks | -7% | -9% | 0% |
| same week last year | +88% | +72% | +15% |
| Chronos | -15% | -10% | -11% |
| Chronos + holidays | -20% | -13% | -12% |

The best simple method changes with the data, so try several. On `dwell`, a four-week average does as well as plain
Chronos. Also read the "1 week" and "12 weeks" columns: for next week's dwell time, repeating the last value is as good as anything.

One caution: we don't know every series Chronos was trained on, so it may have seen public data like this. It can't have seen
our synthetic shops, and it wins there too, though by less.

### 5. Forecast a range

A single number is always wrong. The model gives nine **quantiles**, from a low guess (0.1) to a high one (0.9). Between those
two lies the 80% range. Write `quantile_loss()`, then:

```bash
uv run backtest.py --spread
```

Two questions matter. Is the range *honest*: does it hold the real value 80% of the time? Ours held it 78% of the time. Is it
*useful*: narrow enough to act on? Quantile loss rewards both at once, and Chronos scores best (1.59, against 1.67 for the
13-week average).

The simple methods get a range too. `spread()` in `models.py` looks at how wrong they were earlier, using only the past.

### 6. Make the decision

Suppose that a repair with nobody to do it costs four times as much as an idle slot. How many slots should a shop staff?

```bash
uv run plan.py
uv run plan.py --short 1 --idle 1
```

| Staff for | Weekly cost with a 13-week average | With Chronos |
|---|---|---|
| the middle forecast (0.5) | 10.6 | 11.3 |
| the 0.8 quantile | 7.9 | 7.4 |

Choosing the right quantile saves a quarter to a third. Choosing the better model saves another 6%. The theory is one line: staff for
the quantile `short / (short + idle)`, here 4 / 5. So ask the shop manager what an idle hour and a late car cost *before* you tune
a model.

### 7. Break it

**Leak the future.** "Let's smooth out the noise first" is a common and natural idea:

```bash
uv run backtest.py --leak
```

"Last value" goes from 37% worse than the 13-week average to level with it, and its one-week miss falls from 5.38 to 3.19. Nothing got
better. Find the line in `backtest.py`: each smoothed point includes the two weeks *after* it. On the real day you wouldn't
have them. When a weak method suddenly looks strong, look for a leak first.

**Take away the history.** SHOP-F opened recently. What if you have half a year of data?

```bash
uv run backtest.py --history 26 --spread
```

With 26 weeks, the plain 13-week average has a slightly smaller miss than Chronos. But Chronos still gives a usable range (84%
instead of 80%), while the simple methods have too little past to measure their own errors.

## Verification

```bash
uv run verify.py          # about 15 seconds
```

It checks your functions, both data sets, the result against the baseline, the range, the staffing decision and the leak. It
should end with `Exercise complete.`

Can you explain these to a colleague?

1. A vendor says their forecast is "95% accurate". What do you ask?
2. Why is it allowed to give the model future holidays, but not future temperatures?
3. Your 80% range holds the real value 95% of the time. Is that good news?

## Try next

- Forecast all shops added together. Is the total easier to forecast than each shop? Why?
- Two shops had a storm surge lasting a few weeks. Find it with `plot.py --back`. What should a forecast do there, and who should
  overrule it?
- Forecast work orders for `bearings_axles` only, from `work_orders.csv`. New detectors changed the level partway. How fast does each
  model notice?
- Use the full `amazon/chronos-2` model. Change `CHRONOS` and `REVISION` in `models.py`. Is it worth the wait?

## What else can you do with time-series models?

- Plan parts stock: wheel sets and bearings by week, using the quantile that matches the cost of running out.
- Spot trouble early: raise a flag when dwell time leaves its expected range.
- Fill gaps in sensor data, or estimate what would have happened without a change.
- Combine with exercise 02: triage the reports, then forecast each component's volume.

It fits poorly when the future depends on a decision that the history doesn't show, such as a new contract or a shop closing.

## Troubleshooting

| Problem | Fix |
|---|---|
| `Could not find the workbook` | The STB page changed. Save the file by hand, as the message explains |
| `No repair records yet` | `python3 ../data/repair-records/generate.py` |
| `This needs cut_points() in exercises.py` | Write it, or put `TS_SOLUTIONS=1` before the command to use ours |
| The first run is slow | It downloads the model once |

## Teardown

```bash
rm -rf out .venv
hf cache rm model/autogluon/chronos-2-small
```

Your code stays in `exercises.py`.
