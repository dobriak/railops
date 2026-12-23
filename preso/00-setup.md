---
marp: true
theme: txi
title: "00 Welcome aboard"
header: TXI
paginate: true
---

<!-- _class: dark -->
<!-- _paginate: false -->

<span class="pill">RailOps AI · Lesson 00</span>

# AI that fits<br>*on your laptop*

Welcome aboard. No machine learning background needed.

<!--
Set the mood: this course is for people who ship software. Nobody needs to know what a gradient is today.
Ask: who has used a chat model this week? Who has run one on their own machine?
-->

---

###### A normal morning in a repair shop

## Somebody types this

<div class="report">grease slung on R4 wheel plate, seal loose</div>

A person with twenty years on the job reads it and knows **which part** it is, **which rule** applies, and **what to do next**.

Everybody else has to look it up.

<!--
R4 is a wheel position. Grease on the wheel plate means that the bearing seal is leaking.
The point: seven words, and an expert sees a whole story. The course is about giving that kind of help to everyone.
-->

---

<!-- _class: mist -->

## A model is less mysterious *than it sounds*

<div class="flow">
<div><b>A big file</b>full of numbers</div>
<div><b>A program</b>that loads it</div>
<div><b>A web address</b>you send text to</div>
<div><b>An answer</b>comes back</div>
</div>

Download, start, call. You have done this with databases for years.

<!--
Demystify. The file is about 3 GB. The program is llama.cpp. The interface is plain HTTP and JSON.
-->

---

## Meet the crew

<div class="cards">
<div class="card red"><span class="pill red">The writer</span><h3>Chat model</h3>Reads, then writes one word at a time. Fluent, slow, and sometimes sure of things that aren't so.</div>
<div class="card"><span class="pill purple">The mapmaker</span><h3>Embedding model</h3>Turns text into a place on a map. Things that mean the same land close together.</div>
<div class="card blue"><span class="pill blue">The judge</span><h3>Decision model</h3>Gets a list of options, picks one, and tells you how sure it is.</div>
</div>

<!--
Most people have only met the writer. Much of this course is learning when to call one of the other two.
-->

---

###### Why small, and why here?

## Because you can *open the hood*

- What you type **stays on your machine**. Shops care about that.
- No account, no key, no bill. Break it and start again.
- Small models make mistakes you can **see**, and that is how you learn.

The big hosted models are smarter. Everything you learn here works with them too.

<!--
Be honest about the trade: we chose small models because they teach well, not because they are always the right choice.
-->

---

## Six stops on *the line*

<div class="line at-1"><span>Setup</span><span>RAG</span><span>System 1</span><span>LoRA</span><span>Forecasting</span><span>Capstone</span></div>

By the last stop, that one-line report turns into a draft work order, with the rule attached. And **a person still signs it**.

<!--
RAG finds the rule. System 1 sorts the report. LoRA pulls out the measurement. Forecasting looks at next quarter.
The capstone joins the first three.
-->

---

<!-- _class: mist -->

## How to enjoy the ride

1. **Guess first.** Write down what you expect, then run it. Surprises are the best part.
2. **Measure, don't admire.** One great answer proves nothing.
3. **Stuck for ten minutes?** Look at our solution. That isn't cheating.

<!--
The code to write is short: three small functions per lesson. The thinking is the exercise.
-->

---

<!-- _class: dark -->
<!-- _paginate: false -->

# Let's get you *set up*

Open `00-setup/README.md`. Most of it is waiting for downloads, so grab a coffee.

<!--
Practical: 16 GB of memory, about 15 GB of disk, Docker running. The two PDF manuals have to be saved by hand from the browser.
-->
