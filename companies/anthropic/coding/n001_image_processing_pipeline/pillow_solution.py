"""n001 with the real Pillow library, close to what you would type in the round.

This file is extra. It needs `pip install pillow`, so the bank's tests do not import it.
Check it with:      python3 check_pillow_solution.py
Time it with:       python3 check_pillow_solution.py --benchmark
"""
from __future__ import annotations

import json
import os
from collections.abc import Callable
from concurrent.futures import Executor, ProcessPoolExecutor
from pathlib import Path

from PIL import Image, ImageFilter

IMAGE_SUFFIXES = {".png", ".jpg", ".jpeg", ".bmp", ".webp", ".tif", ".tiff"}
Step = tuple[str, float | None]


def parse(path: Path) -> tuple[Step, ...]:
    """Turn one JSON file into steps that can be compared and used as dictionary keys."""
    parameter = {"scale": "factor", "blur": "radius", "rotate": "angle"}
    alias = {"flip_horizontally": "flip_horizontal", "flip_vertically": "flip_vertical"}
    steps = json.loads(path.read_text(encoding="utf-8"))["transformations"]
    return tuple((alias.get(s["type"], s["type"]), s[parameter[s["type"]]] if s["type"] in parameter else None)
                 for s in steps)


def apply_step(image: Image.Image, step: Step) -> Image.Image:
    """Each Pillow call returns a new image, so the caller must keep the result."""
    name, value = step
    if name == "grayscale":
        return image.convert("L")
    if name == "flip_horizontal":
        return image.transpose(Image.Transpose.FLIP_LEFT_RIGHT)
    if name == "flip_vertical":
        return image.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    if name == "scale":
        return image.resize((max(1, int(image.width * value)), max(1, int(image.height * value))))
    if name == "blur":
        return image.filter(ImageFilter.GaussianBlur(value))
    if name == "rotate":
        return image.rotate(value)  # counterclockwise, same canvas; ask about expand=True
    raise ValueError(f"unknown transformation {name!r}")


def run_task(image_path: str, jobs: list[tuple[tuple[Step, ...], str]], share: bool = True) -> None:
    """Decode one image and write all its outputs. Leading steps that match run once."""
    with Image.open(image_path) as file:
        file.load()  # open() is lazy, so decode here
        source = file.copy()
    if not share:
        for steps, out in jobs:
            image = source
            for step in steps:
                image = apply_step(image, step)
            image.save(out)
        return
    pending = [(source, None, 0, jobs)]
    while pending:
        image, step, depth, members = pending.pop()
        if step is not None:
            image = apply_step(image, step)
        groups: dict[Step, list] = {}
        for steps, out in members:
            if len(steps) == depth:
                image.save(out)
            else:
                groups.setdefault(steps[depth], []).append((steps, out))
        for next_step, group in sorted(groups.items(), key=lambda item: -len(item[1])):
            pending.append((image, next_step, depth + 1, group))


def process_images(image_dir: str, transformation_dir: str, output_dir: str,
                   get_output_path: Callable[[str, str], str], *, workers: int | None = None,
                   pool_type: type[Executor] = ProcessPoolExecutor, share: bool = True) -> None:
    os.makedirs(output_dir, exist_ok=True)
    pipelines = {p.name: parse(p) for p in sorted(Path(transformation_dir).glob("*.json"))}
    images = sorted(p for p in Path(image_dir).iterdir() if p.suffix.lower() in IMAGE_SUFFIXES)
    # Paths are built here, in the parent. Workers get paths and small tuples, never decoded images.
    tasks = [(str(p), [(steps, get_output_path(p.name, name)) for name, steps in pipelines.items()])
             for p in images]
    if workers == 1:
        for path, jobs in tasks:
            run_task(path, jobs, share)
        return
    with pool_type(max_workers=workers or os.cpu_count()) as pool:
        for future in [pool.submit(run_task, path, jobs, share) for path, jobs in tasks]:
            future.result()  # raises the worker's error here
