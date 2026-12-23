"""Step 5: fine-tune the small model with LoRA.

    uv run train.py                       # on a laptop CPU this is the coffee break
    uv run train.py --limit 100 --epochs 1 --out out/tiny
    python train.py                       # on Google Colab

Runs unchanged on an NVIDIA GPU, a Mac GPU or a plain CPU. The loop is written out, not hidden in a library.
"""

import argparse
import json
import math
import random
import time
from pathlib import Path

import torch
from peft import LoraConfig, get_peft_model
from transformers import AutoModelForCausalLM, AutoTokenizer

from task import messages, yours

HERE = Path(__file__).resolve().parent
BASE, REVISION = "HuggingFaceTB/SmolLM2-360M-Instruct", "a10cc1512eabd3dde888204e902eca88bddb4951"


def pick_device() -> str:
    if torch.cuda.is_available():
        return "cuda"
    return "mps" if torch.backends.mps.is_available() else "cpu"


def tokens(tokenizer, row: dict) -> tuple[list[int], list[int]]:
    """One example as token numbers. The answer ends with the token that means "stop"."""
    prompt = tokenizer.apply_chat_template(messages(row["report"]), add_generation_prompt=True, tokenize=False)
    answer = json.dumps(row["answer"]) + tokenizer.eos_token
    return yours("mask_prompt")(*(tokenizer(t, add_special_tokens=False)["input_ids"] for t in (prompt, answer)))


def batches(examples: list, size: int, rng: random.Random | None = None) -> list[list]:
    """Group examples of similar length, so little work is wasted on padding."""
    order = sorted(examples, key=lambda e: len(e[0]))
    groups = [order[i:i + size] for i in range(0, len(order), size)]
    if rng:
        rng.shuffle(groups)
    return groups


def loss_of(model, batch: list, pad: int, device: str) -> tuple[torch.Tensor, int]:
    """Average surprise at each answer token. Padding is masked like the prompt."""
    longest = max(len(inputs) for inputs, _ in batch)
    inputs = torch.tensor([i + [pad] * (longest - len(i)) for i, _ in batch], device=device)
    labels = torch.tensor([l + [-100] * (longest - len(l)) for _, l in batch], device=device)
    attention = torch.tensor([[1] * len(i) + [0] * (longest - len(i)) for i, _ in batch], device=device)
    return model(input_ids=inputs, attention_mask=attention, labels=labels).loss, int((labels != -100).sum())


@torch.no_grad()
def dev_loss(model, examples: list, size: int, pad: int, device: str) -> float:
    model.eval()
    parts = [(loss.item(), n) for loss, n in (loss_of(model, b, pad, device) for b in batches(examples, size))]
    model.train()
    return sum(loss * n for loss, n in parts) / sum(n for _, n in parts)


def main() -> None:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--rank", type=int, default=8, help="size of the adapter")
    p.add_argument("--epochs", type=int, default=3, help="times to go through the examples")
    p.add_argument("--lr", type=float, default=5e-4, help="learning rate: how big each correction is")
    p.add_argument("--batch", type=int, default=8)
    p.add_argument("--limit", type=int, help="use only the first N training examples")
    p.add_argument("--data", type=Path, default=HERE / "out", help="folder with train.jsonl and dev.jsonl")
    p.add_argument("--out", type=Path, default=HERE / "out" / "adapter")
    a = p.parse_args()

    torch.manual_seed(0)
    rng, device = random.Random(0), pick_device()
    if not (a.data / "train.jsonl").exists():
        raise SystemExit("No training data yet. Run: uv run data.py")
    tokenizer = AutoTokenizer.from_pretrained(BASE, revision=REVISION)
    sets = {name: [tokens(tokenizer, json.loads(line)) for line in (a.data / f"{name}.jsonl").open(encoding="utf-8")]
            for name in ("train", "dev")}
    train = sets["train"][:a.limit]

    model = AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, dtype=torch.float32)
    model = get_peft_model(model, LoraConfig(r=a.rank, lora_alpha=2 * a.rank, target_modules="all-linear",
                                             task_type="CAUSAL_LM")).to(device)
    learned = [w for w in model.parameters() if w.requires_grad]
    total, trainable = sum(w.numel() for w in model.parameters()), sum(w.numel() for w in learned)
    print(f"\n{device}: training {trainable:,} of {total:,} weights ({trainable / total:.1%}) on {len(train)} examples")

    optimizer = torch.optim.AdamW(learned, lr=a.lr, weight_decay=0.0)
    steps = a.epochs * math.ceil(len(train) / a.batch)
    warmup = max(1, steps // 20)  # start gently, then slow down towards the end
    schedule = torch.optim.lr_scheduler.LambdaLR(
        optimizer, lambda s: min((s + 1) / warmup, 0.05 + 0.95 * (1 - s / steps)))
    pad = tokenizer.eos_token_id
    best = dev_loss(model, sets["dev"], a.batch, pad, device)
    print(f"before training: dev loss {best:.3f}\n", flush=True)

    started, step = time.time(), 0
    for epoch in range(1, a.epochs + 1):
        seen = []
        for batch in batches(train, a.batch, rng):
            loss, _ = loss_of(model, batch, pad, device)
            loss.backward()  # work out how each weight should change
            torch.nn.utils.clip_grad_norm_(learned, 1.0)
            optimizer.step()  # change it
            optimizer.zero_grad()
            schedule.step()
            step += 1
            seen.append(loss.item())
            if step % 5 == 0 or step == steps:
                left = (time.time() - started) / step * (steps - step)
                print(f"\r  step {step}/{steps}  train loss {sum(seen[-5:]) / len(seen[-5:]):.3f}  "
                      f"{left / 60:.0f} min left   ", end="", flush=True)
        now = dev_loss(model, sets["dev"], a.batch, pad, device)
        kept = now < best
        if kept:
            best = now
            model.save_pretrained(a.out)
        print(f"\repoch {epoch}: train loss {sum(seen) / len(seen):.3f}, dev loss {now:.3f}"
              f"{' (saved)' if kept else ' (worse, not saved)'}{' ' * 20}", flush=True)
    print(f"\n{(time.time() - started) / 60:.1f} minutes. Adapter in {a.out}")


if __name__ == "__main__":
    main()
