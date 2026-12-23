"""Borrow the code you wrote in exercises 01 to 03. Nothing to learn here, but it is worth a look.

In a real product each of these would be a service with its own address. Here they are folders, and
each has its own common.py and exercises.py. So we give each folder its own private set of modules.
"""

import importlib
import os
import sys
from contextlib import contextmanager
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"

if os.environ.get("CAP_SOLUTIONS") == "1":  # our versions of everything, earlier exercises included
    for name in ("RAG_SOLUTIONS", "S1_SOLUTIONS", "LORA_SOLUTIONS"):
        os.environ.setdefault(name, "1")


class Exercise:
    def __init__(self, folder: str):
        self.folder = HERE.parent / folder
        self.names = {p.stem for p in self.folder.glob("*.py")}
        self.modules = {}

    @contextmanager
    def active(self):
        """Inside this block, `import common` means this exercise's common.py."""
        ours = {n: sys.modules.pop(n) for n in self.names if n in sys.modules}
        sys.modules.update(self.modules)
        sys.path.insert(0, str(self.folder))
        try:
            yield
        finally:
            self.modules = {n: sys.modules.pop(n) for n in self.names if n in sys.modules}
            sys.path.remove(str(self.folder))
            sys.modules.update(ours)

    def call(self, module: str, function: str, *args, **kwargs):
        with self.active():
            return getattr(importlib.import_module(module), function)(*args, **kwargs)

    def value(self, module: str, name: str):
        with self.active():
            return getattr(importlib.import_module(module), name)


rag, system1, lora = Exercise("01-rag"), Exercise("02-system1"), Exercise("03-lora")
