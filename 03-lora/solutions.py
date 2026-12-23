"""Our versions of the functions in exercises.py."""

import re


def parse_inches(text):
    match = re.fullmatch(r"\s*(?:(\d+)[-\s]+)?(\d+)/(\d+)\s*", text)
    if match:
        whole, top, bottom = match.groups()
        return int(whole or 0) + int(top) / int(bottom) if int(bottom) else None
    match = re.fullmatch(r"\s*(\d+\.?\d*|\.\d+)\s*", text)
    return float(match[1]) if match else None


def mask_prompt(prompt, answer):
    return prompt + answer, [-100] * len(prompt) + answer


def lora_layer(x, weight, a, b, alpha):
    rank = a.shape[0]
    return x @ weight.T + (x @ a.T @ b.T) * alpha / rank
