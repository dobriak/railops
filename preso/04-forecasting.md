---
marp: true
theme: txi
title: "04 Predict next quarter, then prove it"
header: TXI
paginate: true
class: ocean
---

<!-- _class: dark ocean -->
<!-- _paginate: false -->

<span class="pill">RailOps AI · Lesson 04 · Forecasting</span>

# Predict next quarter.<br>*Then prove it.*

Looking ahead without a crystal ball.

---

###### It's Monday. The shop manager asks:

> How many people do I need in March?

Too few, and cars pile up in the yard. Too many, and you pay people to wait.

**“It depends” is true, but it won't fill in the schedule.**

---

<!-- _class: mist ocean -->

## First, beat *the lazy answer*

<div class="cards">
<div class="card blue"><h3>“Same as last week”</h3>Free. Instant. Annoyingly hard to beat.</div>
<div class="card teal"><h3>“Like the last few months”</h3>Also free, and usually better.</div>
</div>

<br>

If your clever model can't beat these, you don't have a forecast. **You have a hobby.**

<!--
Baselines are the most skipped step in real forecasting projects. Ask: has anyone seen a forecast at work that was compared with one?
-->

---

<style scoped>
.replay { display: grid; grid-template-columns: 1fr; gap: 14px; margin: 26px 0 30px; }
.replay div { display: flex; height: 44px; font-size: 20px; line-height: 44px; font-weight: 700; color: #fff; text-align: center; }
.replay b { background: var(--from); border-radius: 8px 0 0 8px; }
.replay i { background: repeating-linear-gradient(45deg, #333, #333 9px, #4b4b4b 9px, #4b4b4b 18px); width: 24%; border-radius: 0 8px 8px 0; font-style: normal; }
.replay .r1 b { width: 34%; } .replay .r2 b { width: 50%; } .replay .r3 b { width: 66%; }
</style>

## Time travel, *with a blindfold*

You can't wait three months to find out if you were right. So go back in time:

<div class="replay">
<div class="r1"><b>what we knew</b><i>hidden</i></div>
<div class="r2"><b>what we knew</b><i>hidden</i></div>
<div class="r3"><b>what we knew</b><i>hidden</i></div>
</div>

Predict, lift the blindfold, count the misses. Then do it again from another week. **The hard part is not peeking.**

<!--
This is called back-testing. Peeking happens by accident, in ways that look completely innocent. The lesson has one planted.
-->

---

<!-- _class: mist ocean -->

## Some models have seen *a lot of charts*

A language model read a mountain of text, so it can continue your sentence.

A **time-series model** studied a mountain of charts, so it can continue yours. It has never seen your shop, and it needs no training.

Does that sound too good? Great. **That's what the time travel is for.**

---

<!-- _class: dark ocean -->

###### A better question than “how many?”

# How many,<br>*give or take?*

“About 20” isn't a plan. “Most likely 20, and hardly ever more than 27” is one.

<!--
Made-up numbers. A range lets the manager choose how careful to be. That choice is worth real money.
-->

---

## Umbrella *thinking*

There's a 30% chance of rain. Do you take the umbrella?

Of course you do. Carrying it is a small pain, and getting soaked is a big one.

Staffing works the same way. **When one mistake hurts more than the other, the middle of the range is the wrong answer.**

---

<!-- _class: mist ocean -->

## Place *your bets*

1. Our shops: how much better than the lazy answer is the AI model?
2. Same question, for **real numbers from big railroads**. Better or worse than for our shops?
3. What saves more money: a better model, or a better decision with the same model?

---

<!-- _class: dark ocean -->
<!-- _paginate: false -->

<div class="line at-5"><span>Setup</span><span>RAG</span><span>System 1</span><span>LoRA</span><span>Forecasting</span><span>Capstone</span></div>

# Go visit *the past*

Open `04-forecasting/README.md`.
