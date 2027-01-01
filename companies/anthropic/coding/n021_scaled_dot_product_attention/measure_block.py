"""Measure what each planted bug of broken_block.py does to the loss. Run `python3 measure_block.py`.

It shows the three repairs, so do the drill first.
"""
from __future__ import annotations

import math
import pathlib
import sys
import types

import numpy as np

SOURCE = pathlib.Path(__file__).with_name("broken_block.py").read_text(encoding="utf-8")
REPAIRS = {
    "update": [("value = value - learning_rate", "params[name] = value - learning_rate", 1)],
    "axis": [("axis=-2", "axis=-1", 2)],
    "mask": [("np.triu(", "np.tril(", 1)],
}
SEQUENCE = np.array([[1, 1, 1, 2, 2, 2, 3, 3, 3]])


def build(still_broken: tuple[str, ...]) -> types.ModuleType:
    text = SOURCE
    for bug, edits in REPAIRS.items():
        for old, new, count in edits if bug not in still_broken else []:
            if text.count(old) != count:
                raise RuntimeError(f"{old!r} must appear {count} time(s) in broken_block.py")
            text = text.replace(old, new)
    module = types.ModuleType("block")
    sys.modules["block"] = module
    exec(compile(text, "block", "exec"), module.__dict__)
    return module


def main() -> None:
    print("loss at steps 0, 50, 100 and 199 on one sequence, learning rate 0.1, seed 0")
    for bugs in ((), ("update",), ("axis",), ("mask",), ("update", "axis", "mask")):
        block = build(bugs)
        params = block.init_block(4, 8, 16, 2, seed=0)
        curve = block.train_block(params, SEQUENCE, 200, 0.1)
        print(f"{' + '.join(bugs) or 'repaired':<22}", *(f"{curve[i]:.4f}" for i in (0, 50, 100, 199)))
    print(f"\nmean loss of the last 100 of 1500 steps on fresh random tokens, where ln 4 = {math.log(4):.3f}")
    for bugs in ((), ("axis",), ("mask",)):
        block, results = build(bugs), []
        for seed in range(3):
            rng = np.random.default_rng(seed)
            params = block.init_block(4, 8, 16, 2, seed=seed)
            losses = [block.train_block(params, rng.integers(0, 4, (16, 9)), 1, 0.3)[0] for _ in range(1500)]
            results.append(float(np.mean(losses[-100:])))
        print(f"{' + '.join(bugs) or 'repaired':<22}", *(f"{x:.3f}" for x in results))


if __name__ == "__main__":
    main()
