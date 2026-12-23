---
marp: true
theme: txi
title: "01 Answers with receipts"
header: TXI
paginate: true
---

<!-- _class: dark -->
<!-- _paginate: false -->

<span class="pill">RailOps AI · Lesson 01 · RAG</span>

# Answers *with receipts*

Teaching a model to look things up before it speaks.

---

###### A fair question from the shop floor

> How thin can a wheel flange get before the car has to stop?

Ask a chat model and you get an answer right away. It sounds great.

**Would you sign a work order based on it?**

<!--
Let people react. Someone will ask "where did it get that from?" That is exactly the question of this lesson.
-->

---

<!-- _class: mist -->

## Closed book, *open book*

<div class="cards">
<div class="card red"><h3>Closed book</h3>The model answers from memory. It read a lot once, forgot some of it, and won't tell you which part.</div>
<div class="card blue"><h3>Open book</h3>You hand it the right page first. Now it has to read, not remember. And you can check the page.</div>
</div>

<br>

That's the whole idea of **retrieval-augmented generation**. RAG for short.

---

## Three moves

<div class="flow">
<div><b>Find</b>the few passages that could answer this</div>
<div><b>Read</b>only those, nothing else</div>
<div><b>Cite</b>where every fact came from</div>
</div>

The writing is the easy part. **If you find the wrong page, a brilliant model gives you a brilliant wrong answer.**

<!--
Most RAG problems in real products are search problems. That is why most of this lesson is about finding.
-->

---

<style scoped>
.map { position: relative; height: 330px; border-radius: 14px; background: #fff; margin-top: 8px; }
.map span { position: absolute; font-size: 23px; white-space: nowrap; }
.map span::before { content: ""; display: inline-block; width: 20px; height: 20px; margin-right: 12px; border-radius: 50%; background: #8a8a92; vertical-align: -2px; }
.map .you { left: 60px; top: 62px; font-weight: 700; } .map .you::before { background: var(--from); }
.map .hit { left: 130px; top: 128px; font-weight: 700; } .map .hit::before { background: var(--to); }
.map .a { left: 700px; top: 60px; } .map .b { left: 760px; top: 122px; } .map .c { left: 420px; top: 262px; }
</style>

<!-- _class: mist -->

###### How do you search when nobody uses the same words?

## Put meaning *on a map*

<div class="map">
<span class="you">Shop: “grease dripping from the axle end”</span>
<span class="hit">Rule: “permits leakage of lubricant”</span>
<span class="a">ladder rung missing</span>
<span class="b">handhold broken</span>
<span class="c">piston travel too long</span>
</div>

<!--
No word in common, but close in meaning. That is what the mapmaker from last time, the embedding model, gives us.
The real map has 768 directions, not two. The idea is the same.
-->

---

## Meaning is great. *Words* are great too.

<div class="two">
<div>

**Search by meaning** gets “grease dripping” to “leakage of lubricant”.

</div>
<div>

**Search by word** nails the odd term, like “yoke” or a part number.

</div>
</div>

<br>

One is a colleague who gets what you mean. The other is a colleague who remembers exactly where it says so. **Ask both.**

---

<!-- _class: dark -->

###### The best answer in the whole lesson

# “It's *not in here*.”

A system that knows when to say that is worth more than one that always has something to say.

<!--
Ask: how often does software in your product admit that it doesn't know?
-->

---

## Place *your bets*

1. Search by meaning, search by word, or both: which one wins, and by how much?
2. You leave **last decade's manual** in the pile. What happens?
3. The answer has a citation. Does that make it right?

Write down your guesses. Compare on the way out.

<!--
Don't give answers. Question 2 is the one people remember.
-->

---

<!-- _class: dark -->
<!-- _paginate: false -->

<div class="line at-2"><span>Setup</span><span>RAG</span><span>System 1</span><span>LoRA</span><span>Forecasting</span><span>Capstone</span></div>

# Go find *some rules*

Open `01-rag/README.md`.
