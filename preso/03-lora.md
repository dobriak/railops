---
marp: true
theme: txi
title: "03 Teach a small model one trick"
header: TXI
paginate: true
class: violet
---

<!-- _class: dark violet -->
<!-- _paginate: false -->

<span class="pill">RailOps AI · Lesson 03 · LoRA</span>

# Teach a small model<br>*one good trick*

Fine-tuning, without a data center.

---

## Three shops, *three spellings*

<div class="report">SIDE BRG CLR AT B-END TOT 1-3/16 IN</div>
<div class="report">excess side bearing clearance at B-end, total 1.1875"</div>
<div class="report">side brg clr 1-3/16 in tot at B-end</div>

Your database wants one tidy row. You could write rules for every spelling. **Good luck with the next shop.**

<!--
1-3/16 and 1.1875 are the same number. Ask who has written a regular expression like this, and how it ended.
-->

---

## Three ways to get *what you want*

<div class="cards">
<div class="card red"><span class="pill red">Ask nicely</span><h3>Prompt</h3>Explain the job every single time. Always start here.</div>
<div class="card"><span class="pill purple">Hand it the page</span><h3>RAG</h3>For facts it doesn't know, or facts that change.</div>
<div class="card blue"><span class="pill blue">Practice</span><h3>Fine-tune</h3>For a skill: a format, a style, a habit. Show it examples until it sticks.</div>
</div>

<br>

Facts go in the book. **Skills come from practice.**

<!--
The common mistake is to fine-tune in order to teach facts. Facts change, and then you train again.
-->

---

<!-- _class: mist violet -->

## Don't rewrite the textbook.<br>*Add sticky notes.*

A model has hundreds of millions of numbers. Changing them all is slow, and it takes a serious machine.

**LoRA** leaves the book alone and trains a thin layer of notes on top. In our case, about **1 number for every 80** in the model.

Peel them off and you have the original back. Swap them, and the same book does another job.

<!--
LoRA stands for low-rank adaptation. The file with the notes is about 9 MB, the model is a few hundred.
4.3 million trained numbers out of 366 million.
-->

---

## Training is *just practice*

<div class="flow">
<div><b>Guess</b>the next word</div>
<div><b>Compare</b>with the right one</div>
<div><b>Nudge</b>the notes a little</div>
<div><b>Repeat</b>until it's boring</div>
</div>

That's really it. There's a loop, and you can read every line of it.

What makes it work isn't the loop. It's **a few hundred good examples**.

<!--
The code is short. In real projects most of the effort goes into the examples, and into checking them.
-->

---

<!-- _class: dark violet -->

###### Split the work

# Models read.<br>*Code decides.*

The model finds “7/8” in a messy sentence. Whether 7/8 is too thin is **one line of code**, and it's right every time.

---

## Place *your bets*

1. A tiny model trains for a few minutes. Can it beat one **ten times its size**?
2. What if you only have 100 examples?
3. The answer is perfect JSON, every time. How often is it still wrong?

<!--
Laptop without a GPU: training takes about 15 minutes. Recent Mac: one or two. There's also a Google Colab notebook.
-->

---

<!-- _class: dark violet -->
<!-- _paginate: false -->

<div class="line at-4"><span>Setup</span><span>RAG</span><span>System 1</span><span>LoRA</span><span>Forecasting</span><span>Capstone</span></div>

# Go train *something small*

Open `03-lora/README.md`. Plan a coffee for the training step.
