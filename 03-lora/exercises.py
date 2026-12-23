"""Your part: three short functions. Check each one with: uv run test_exercises.py

Stuck? solutions.py has ours. Try for ten minutes before you look.
"""


def parse_inches(text: str) -> float | None:
    """Turn a measurement as people write it into inches (step 2).

    Handle whole numbers, decimals, fractions, and both together. Return None if
    the text is not a number.

        parse_inches("7/8")  ->  0.875        parse_inches("2-1/2")  ->  2.5
        parse_inches("10.5") ->  10.5         parse_inches("n/a")    ->  None
    """
    raise NotImplementedError


def mask_prompt(prompt: list[int], answer: list[int]) -> tuple[list[int], list[int]]:
    """Build one training example from two lists of token numbers (step 4).

    Return (inputs, labels), both as long as prompt and answer together. The inputs are
    simply both parts in order. The labels say which token the model should learn to
    produce at each position. Use -100, which means "don't score this", for the
    prompt: we want the model to learn to write answers, not to write reports.

        mask_prompt([5, 6, 7], [8, 9])  ->  ([5, 6, 7, 8, 9], [-100, -100, -100, 8, 9])
    """
    raise NotImplementedError


def lora_layer(x, weight, a, b, alpha):
    """Compute what one layer returns once LoRA is added (step 4).

    A normal layer returns x @ weight.T. LoRA leaves `weight` frozen and adds a small
    correction: x goes through `a`, then `b`, and the result is scaled by
    alpha / rank. All arguments except alpha are PyTorch tensors with these shapes:

        x (..., inputs)   weight (outputs, inputs)   a (rank, inputs)   b (outputs, rank)
    """
    raise NotImplementedError
