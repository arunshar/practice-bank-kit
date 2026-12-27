"""Checks and a timing table for pillow_solution.py. This file needs Pillow."""
from __future__ import annotations

import json
import os
import random
import sys
import tempfile
import time
import unittest
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

from PIL import Image

from pillow_solution import apply_step, process_images

BLUR = {"type": "blur", "radius": 6}
PIPELINES = {
    "a.json": [{"type": "grayscale"}, BLUR, {"type": "flip_vertically"}],
    "b.json": [{"type": "grayscale"}, BLUR, {"type": "rotate", "angle": 30}],
    "c.json": [{"type": "grayscale"}, BLUR, {"type": "scale", "factor": 0.5}],
    "d.json": [{"type": "flip_horizontal"}, {"type": "scale", "factor": 0.5}],
}
MODES = {
    "sequential, no sharing": dict(workers=1, share=False),
    "sequential, shared steps": dict(workers=1, share=True),
    "threads, no sharing": dict(pool_type=ThreadPoolExecutor, share=False),
    "processes, no sharing": dict(pool_type=ProcessPoolExecutor, share=False),
    "processes, shared steps": dict(pool_type=ProcessPoolExecutor, share=True),
}


def build(root: str, count: int, side: int) -> tuple[str, str]:
    images, pipelines = os.path.join(root, "images"), os.path.join(root, "transformations")
    os.makedirs(images)
    os.makedirs(pipelines)
    rng = random.Random(5)
    for k in range(count):
        small = Image.frombytes("RGB", (32, 24), rng.randbytes(32 * 24 * 3))
        small.resize((side, side * 3 // 4)).save(os.path.join(images, f"img{k}.jpg"), quality=90)
    for name, steps in PIPELINES.items():
        with open(os.path.join(pipelines, name), "w", encoding="utf-8") as file:
            json.dump({"transformations": steps}, file)
    return images, pipelines


def run(root: str, images: str, pipelines: str, label: str) -> str:
    out = os.path.join(root, label.replace(" ", "_").replace(",", ""))
    process_images(images, pipelines, out, lambda i, j: os.path.join(out, f"{i}__{j}.jpg"), **MODES[label])
    return out


class PillowTests(unittest.TestCase):
    def test_every_mode_writes_the_same_files(self):
        with tempfile.TemporaryDirectory() as root:
            images, pipelines = build(root, 3, 160)
            seen = []
            for label in MODES:
                out = run(root, images, pipelines, label)
                seen.append({file.name: file.read_bytes() for file in Path(out).iterdir()})
            self.assertEqual(len(seen[0]), 12)
            for other in seen[1:]:
                self.assertEqual(other, seen[0])

    def test_steps(self):
        image = Image.frombytes("L", (2, 2), bytes([1, 2, 3, 4]))
        self.assertEqual(apply_step(image, ("rotate", 90)).tobytes(), bytes([2, 4, 1, 3]))
        self.assertEqual(apply_step(image, ("flip_horizontal", None)).tobytes(), bytes([2, 1, 4, 3]))
        self.assertEqual(apply_step(image, ("flip_vertical", None)).tobytes(), bytes([3, 4, 1, 2]))
        self.assertEqual(apply_step(image, ("scale", 0.1)).size, (1, 1))
        with self.assertRaises(ValueError):
            apply_step(image, ("sharpen", None))


def benchmark() -> None:
    with tempfile.TemporaryDirectory() as root:
        images, pipelines = build(root, 28, 3000)
        for label in MODES:
            start = time.perf_counter()
            run(root, images, pipelines, label)
            print(f"{label:28s} {time.perf_counter() - start:6.2f} s")


if __name__ == "__main__":
    if "--benchmark" in sys.argv:
        benchmark()
    else:
        unittest.main()
