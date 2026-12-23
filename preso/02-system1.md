---
marp: true
theme: txi
title: "02 Trust your gut, know its limits"
header: TXI
paginate: true
class: violet
---

<!-- _class: dark violet -->
<!-- _paginate: false -->

<span class="pill">RailOps AI · Lesson 02 · System 1</span>

# Fast gut,<br>*honest doubt*

Models that decide in a blink, and know when not to.

---

## Quick, don't think

<div class="cards">
<div class="card"><span class="pill purple">System 1</span><h3>2 + 2</h3>You didn't calculate. The answer was just there.</div>
<div class="card blue"><span class="pill blue">System 2</span><h3>17 × 24</h3>You could do it, but you'd have to stop and work.</div>
</div>

<br>

For an expert, sorting a repair report is the first kind. **So why give that job to a slow thinker?**

<!--
The names come from psychology, made popular by Daniel Kahneman's book "Thinking, Fast and Slow". 17 x 24 is 408, someone will ask.
-->

---

<!-- _class: mist violet -->

## An essay, or *a tick in a box?*

Forty reports are waiting. Each one has to go to the right crew.

- A **chat model** writes you a sentence about each. You then have to read the sentence.
- A **decision model** gets your list of crews and ticks one. Done.

And it does something the essay writer doesn't: it tells you **how sure** it is.

---

## Sure looks different *from unsure*

<div class="two">
<div>

**“broken knuckle at B-end”**

<div class="bars"><span>coupler</span><i class="w90"></i><span>car body</span><i class="w5"></i><span>truck</span><i class="w5"></i></div>

</div>
<div>

**“crew says car rides rough”**

<div class="bars"><span>wheels</span><i class="w35"></i><span>truck</span><i class="w30"></i><span>bearings</span><i class="w20"></i></div>

</div>
</div>

<br>

The one on the right isn't a failure. It's the model saying **“somebody should look at this.”**

<p class="small">Sketch to show the idea. You'll see the real numbers in the lesson.</p>

<!--
A knuckle is part of the coupler. "Rides rough" could honestly be several things: even an expert would go and look.
-->

---

<!-- _class: dark violet -->

###### But is it telling the truth?

# When it says 70%,<br>*does it rain 7 days in 10?*

Good weather forecasters pass that test. Models often don't. The word for it is **calibration**, and you can measure it.

<!--
A model that says 95% and is right 60% of the time is worse than one that admits 60%. You would build the wrong process around it.
-->

---

<!-- _class: mist violet -->

## Where do you *draw the line?*

<div class="flow">
<div><b>A report</b>comes in</div>
<div><b>How sure?</b>one number</div>
<div><b>Above the line?</b>yes: straight to the crew<br>no: a person decides</div>
</div>

Draw it high and people do all the work. Draw it low and wrong jobs reach the crews.

**No model can pick that line for you.** It depends on what a mistake costs.

---

## Place *your bets*

1. We describe each option in shop language instead of just naming it. How much does that help?
2. A plain old classic model learns from past reports. How many does it need to win?
3. We show the model a wheel measurement and tell it the limit. Can it judge?

<!--
All three surprise people. Question 2 tends to humble anyone who came for the fancy model.
-->

---

<!-- _class: dark violet -->
<!-- _paginate: false -->

<div class="line at-3"><span>Setup</span><span>RAG</span><span>System 1</span><span>LoRA</span><span>Forecasting</span><span>Capstone</span></div>

# Go sort *some reports*

Open `02-system1/README.md`.
