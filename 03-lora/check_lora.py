"""Step 5: look inside the trained adapter, and compare your lora_layer() with the real library.

    uv run check_lora.py
"""

import json
from pathlib import Path

import torch
from peft import PeftModel
from transformers import AutoModelForCausalLM

from task import yours
from train import BASE, HERE, REVISION

LAYER = "base_model.model.model.layers.0.self_attn.q_proj"


def check(adapter: Path) -> float:
    """Return the largest difference between your output and PEFT's, relative to the size of the correction."""
    alpha = json.loads((adapter / "adapter_config.json").read_text())["lora_alpha"]
    model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(BASE, revision=REVISION, dtype=torch.float32), adapter)
    layer = model.get_submodule(LAYER)
    weight, a, b = layer.base_layer.weight, layer.lora_A["default"].weight, layer.lora_B["default"].weight
    print(f"\none layer: {LAYER.removeprefix('base_model.model.')}")
    print(f"  frozen weight {tuple(weight.shape)}: {weight.numel():,} numbers")
    print(f"  a {tuple(a.shape)} and b {tuple(b.shape)}: {a.numel() + b.numel():,} numbers")
    torch.manual_seed(0)
    x = torch.randn(4, weight.shape[1])
    with torch.no_grad():
        theirs, mine, plain = layer(x), yours("lora_layer")(x, weight, a, b, alpha), x @ weight.T
        change = (theirs - plain).abs().max().item()
        difference = (theirs - mine).abs().max().item() / max(change, 1e-9)
    print(f"  the adapter moves this layer's output by up to {change:.3f}")
    print(f"  your formula {'matches' if difference < 1e-3 else 'does NOT match'} the library")
    return difference


if __name__ == "__main__":
    path = HERE / "out" / "adapter"
    if not (path / "adapter_config.json").exists():
        raise SystemExit("No adapter yet. Run: uv run train.py")
    raise SystemExit(check(path) >= 1e-3)
