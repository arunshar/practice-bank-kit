"""n001: apply JSON transformation pipelines to a folder of images.

The first half is a tiny image library that stands in for Pillow, so the bank needs no
install. The second half is the interview answer. pillow_solution.py holds the same
answer written against the real Pillow API.
"""
from __future__ import annotations

import json
import math
import os
import re
from collections.abc import Callable, Sequence
from concurrent.futures import Executor, ProcessPoolExecutor, ThreadPoolExecutor
from dataclasses import dataclass
from itertools import accumulate
from typing import NamedTuple

MAX_PIXELS = 200_000_000
IMAGE_SUFFIXES = (".ppm", ".pgm")


# ---------------------------------------------------------------------------
# The supplied image library
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class Image:
    """An image with 1 channel (gray) or 3 channels (RGB), stored row by row from the top."""

    width: int
    height: int
    channels: int
    pixels: bytes

    def __post_init__(self) -> None:
        if self.channels not in (1, 3):
            raise ValueError(f"channels must be 1 or 3, not {self.channels}")
        if self.width < 1 or self.height < 1:
            raise ValueError("an image needs at least one row and one column")
        if len(self.pixels) != self.width * self.height * self.channels:
            raise ValueError("the pixel data does not match the image size")


_SEPARATOR = rb"(?:\s|#[^\n]*\n)+"
_HEADER = re.compile(rb"P([56])" + (_SEPARATOR + rb"([0-9]+)") * 3 + rb"\s")


def load_image(path: str) -> Image:
    """Return the image stored in a binary PPM or PGM file. Raise ValueError if it is damaged."""
    with open(path, "rb") as file:
        data = file.read()
    header = _HEADER.match(data)
    if header is None:
        raise ValueError(f"{path} is not a binary PPM or PGM file")
    kind, width, height, top = (int(group) for group in header.groups())
    if top != 255:
        raise ValueError(f"{path} does not use 8 bits per channel")
    return Image(width, height, 3 if kind == 6 else 1, data[header.end():])


def save_image(image: Image, path: str) -> None:
    """Write the image to a file as PPM (3 channels) or PGM (1 channel)."""
    kind = 6 if image.channels == 3 else 5
    with open(path, "wb") as file:
        file.write(f"P{kind}\n{image.width} {image.height}\n255\n".encode("ascii"))
        file.write(image.pixels)


def grayscale(image: Image) -> Image:
    """Return a 1-channel copy, with the usual luma weights for red, green and blue."""
    if image.channels == 1:
        return image
    px = image.pixels
    gray = bytes((19595 * r + 38470 * g + 7471 * b + 32768) >> 16
                 for r, g, b in zip(px[0::3], px[1::3], px[2::3]))
    return Image(image.width, image.height, 1, gray)


def flip_horizontal(image: Image) -> Image:
    """Return the image with left and right swapped."""
    stride, c, px = image.width * image.channels, image.channels, image.pixels
    out = bytearray(len(px))
    for start in range(0, len(px), stride):
        row = px[start:start + stride]
        for channel in range(c):
            out[start + channel:start + stride:c] = row[channel::c][::-1]
    return Image(image.width, image.height, c, bytes(out))


def flip_vertical(image: Image) -> Image:
    """Return the image with top and bottom swapped."""
    stride, px = image.width * image.channels, image.pixels
    rows = [px[start:start + stride] for start in range(0, len(px), stride)]
    return Image(image.width, image.height, image.channels, b"".join(reversed(rows)))


def scale(image: Image, factor: float) -> Image:
    """Return the image resized by factor. Each new side is cut to an integer and is at least 1."""
    if not (math.isfinite(factor) and factor > 0):
        raise ValueError(f"factor must be a positive number, not {factor}")
    if max(image.width * factor, 1) * max(image.height * factor, 1) > MAX_PIXELS:
        raise ValueError("the scaled image would be too large")
    width, height = max(1, int(image.width * factor)), max(1, int(image.height * factor))
    c, stride, px = image.channels, image.width * image.channels, image.pixels
    # The center of each new pixel picks the old pixel that contains it.
    columns = [(2 * x + 1) * image.width // (2 * width) * c for x in range(width)]
    out = bytearray()
    for y in range(height):
        start = (2 * y + 1) * image.height // (2 * height) * stride
        row = px[start:start + stride]
        out += b"".join([row[x:x + c] for x in columns])
    return Image(width, height, c, bytes(out))


def _window_sums(values: Sequence[int], radius: int) -> list[int]:
    """Sum the 2 * radius + 1 values around each index, repeating the end values outside."""
    n, before = len(values), [0, *accumulate(values)]
    sums = []
    for i in range(n):
        low, high = i - radius, i + radius
        total = before[min(high, n - 1) + 1] - before[max(low, 0)]
        if low < 0:
            total += -low * values[0]
        if high >= n:
            total += (high - n + 1) * values[-1]
        sums.append(total)
    return sums


def blur(image: Image, radius: int) -> Image:
    """Return the image with each value replaced by the mean of the square around it."""
    if isinstance(radius, bool) or not isinstance(radius, int) or radius < 0:
        raise ValueError(f"radius must be an integer that is at least 0, not {radius}")
    c, stride, area = image.channels, image.width * image.channels, (2 * radius + 1) ** 2
    out = bytearray(len(image.pixels))
    for channel in range(c):
        rows = [_window_sums(image.pixels[start + channel:start + stride:c], radius)
                for start in range(0, len(image.pixels), stride)]
        for x, column in enumerate(zip(*rows)):
            sums = _window_sums(column, radius)
            out[x * c + channel::stride] = bytes((2 * s + area) // (2 * area) for s in sums)
    return Image(image.width, image.height, c, bytes(out))


def rotate(image: Image, angle: float) -> Image:
    """Return the image turned counterclockwise by angle degrees on a canvas of the same size.

    Uncovered pixels are black."""
    if not math.isfinite(angle):
        raise ValueError(f"angle must be a finite number, not {angle}")
    angle %= 360
    right_angles = {0: (1, 0), 90: (0, 1), 180: (-1, 0), 270: (0, -1)}
    cos, sin = right_angles.get(angle) or (math.cos(math.radians(angle)), math.sin(math.radians(angle)))
    w, h, c, px = image.width, image.height, image.channels, image.pixels
    out = bytearray(len(px))
    at = 0
    for y in range(h):
        dy = y + 0.5 - h / 2
        for x in range(w):
            dx = x + 0.5 - w / 2
            # Turn the new position backward to find the old pixel that lands here.
            old_x = math.floor(cos * dx - sin * dy + w / 2)
            old_y = math.floor(sin * dx + cos * dy + h / 2)
            if 0 <= old_x < w and 0 <= old_y < h:
                start = (old_y * w + old_x) * c
                out[at:at + c] = px[start:start + c]
            at += c
    return Image(w, h, c, bytes(out))


# ---------------------------------------------------------------------------
# Reading a pipeline
# ---------------------------------------------------------------------------

class Step(NamedTuple):
    """One transformation: its main name, and its parameter or None."""

    name: str
    value: float | None = None


Pipeline = tuple[Step, ...]
OutputPath = Callable[[str, str], str]

_ALIASES = {"flip_horizontally": "flip_horizontal", "flip_vertically": "flip_vertical"}
_PLAIN = {"grayscale": grayscale, "flip_horizontal": flip_horizontal, "flip_vertical": flip_vertical}
_WITH_VALUE = {"scale": ("factor", scale), "blur": ("radius", blur), "rotate": ("angle", rotate)}


def _parse_step(raw: object) -> Step:
    if not isinstance(raw, dict) or not isinstance(raw.get("type"), str):
        raise ValueError(f"a transformation needs a text type: {raw!r}")
    name = _ALIASES.get(raw["type"], raw["type"])
    if name in _PLAIN:
        return Step(name)
    if name not in _WITH_VALUE:
        raise ValueError(f"unknown transformation type {name!r}")
    key = _WITH_VALUE[name][0]
    value = raw.get(key)
    # bool is a subclass of int in Python, so it needs its own check.
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} needs a number for {key}, not {value!r}")
    try:
        value = float(value)
    except OverflowError:
        raise ValueError(f"{key} is too large") from None
    if not math.isfinite(value):
        raise ValueError(f"{key} must be finite")
    if name == "scale" and value <= 0:
        raise ValueError("factor must be greater than 0")
    if name == "blur":
        if value < 0 or not value.is_integer():
            raise ValueError("radius must be an integer that is at least 0")
        value = int(value)
    return Step(name, value)


def parse_pipeline(document: object) -> Pipeline:
    """Return the steps of one decoded JSON document. Raise ValueError if a step is not valid."""
    steps = document.get("transformations") if isinstance(document, dict) else None
    if not isinstance(steps, list):
        raise ValueError('a pipeline file needs a "transformations" list')
    return tuple(_parse_step(raw) for raw in steps)


def apply_step(image: Image, step: Step) -> Image:
    """Return the image after one step. Raise ValueError for an unknown step name."""
    if step.name in _PLAIN:
        return _PLAIN[step.name](image)
    if step.name in _WITH_VALUE:
        return _WITH_VALUE[step.name][1](image, step.value)
    raise ValueError(f"unknown step {step.name!r}")


# ---------------------------------------------------------------------------
# Planning the work for a folder
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class _Task:
    """Work for one worker. It holds paths and small tuples, so it is cheap to pickle."""

    image_path: str
    pipelines: tuple[Pipeline, ...]
    output_paths: tuple[str, ...]


def _list_files(folder: str, suffixes: tuple[str, ...]) -> list[str]:
    return sorted(entry.name for entry in os.scandir(folder)
                  if entry.is_file() and not entry.name.startswith(".")
                  and entry.name.lower().endswith(suffixes))


def _load_pipeline(path: str) -> Pipeline:
    try:
        with open(path, encoding="utf-8") as file:
            return parse_pipeline(json.load(file))
    except (ValueError, RecursionError) as error:
        # ValueError covers bad JSON and bad UTF-8. Very deep nesting gives a RecursionError.
        raise ValueError(f"{path}: {error}") from error


def _plan_outputs(image_names: list[str], json_names: list[str], output_dir: str,
                  get_output_path: OutputPath) -> dict[tuple[str, str], str]:
    """Ask for every output path in the parent, because a lambda cannot go to another process."""
    paths = {(i, j): get_output_path(i, j) for i in image_names for j in json_names}
    if len({os.path.abspath(p) for p in paths.values()}) != len(paths):
        raise ValueError("two pairs share one output path")
    os.makedirs(output_dir, exist_ok=True)
    for folder in {os.path.dirname(os.path.abspath(p)) for p in paths.values()}:
        os.makedirs(folder, exist_ok=True)
    return paths


def _plan_tasks(image_dir: str, image_names: list[str], pipelines: dict[str, Pipeline],
                paths: dict[tuple[str, str], str], workers: int) -> list[_Task]:
    """Make one task per image, or a few per image when there are fewer images than workers."""
    if not image_names or not pipelines:
        return []
    names = sorted(pipelines, key=lambda name: pipelines[name])  # neighbors share leading steps
    pieces = min(len(names), -(-workers // len(image_names)))
    size = -(-len(names) // pieces)
    return [_Task(os.path.join(image_dir, image),
                  tuple(pipelines[name] for name in chunk),
                  tuple(paths[image, name] for name in chunk))
            for image in image_names
            for chunk in (names[k:k + size] for k in range(0, len(names), size))]


def _run_task(task: _Task) -> None:
    """Decode one image once and write all its outputs. This is a top-level function,
    because a process pool sends functions by name."""
    image = load_image(task.image_path)
    run_pipelines(image, task.pipelines, lambda i, result: save_image(result, task.output_paths[i]))


def _resolve_workers(workers: int | None) -> int:
    if workers is None:
        count = getattr(os, "process_cpu_count", os.cpu_count)
        return count() or 1
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError(f"workers must be an integer that is at least 1, not {workers!r}")
    return workers


def _process(image_dir: str, transformation_dir: str, output_dir: str, get_output_path: OutputPath,
             workers: int | None, make_pool: Callable[[int], Executor]) -> None:
    workers = _resolve_workers(workers)
    images = _list_files(image_dir, IMAGE_SUFFIXES)
    # Every JSON file is checked before any image work starts, and each is read once.
    pipelines = {name: _load_pipeline(os.path.join(transformation_dir, name))
                 for name in _list_files(transformation_dir, (".json",))}
    paths = _plan_outputs(images, list(pipelines), output_dir, get_output_path)
    tasks = _plan_tasks(image_dir, images, pipelines, paths, workers)
    if workers == 1 or len(tasks) <= 1:
        for task in tasks:
            _run_task(task)
        return
    with make_pool(min(workers, len(tasks))) as pool:
        futures = [pool.submit(_run_task, task) for task in tasks]
        try:
            for future in futures:
                future.result()  # an error in a worker shows up only here
        except BaseException:
            pool.shutdown(wait=False, cancel_futures=True)
            raise


# ---------------------------------------------------------------------------
# The interview functions
# ---------------------------------------------------------------------------

def process_images_sequential(image_dir: str, transformation_dir: str, output_dir: str,
                              get_output_path: OutputPath) -> None:
    """Part 1: write one output file per pair of image and pipeline, one pair at a time."""
    json_names = _list_files(transformation_dir, (".json",))
    pipelines = {name: _load_pipeline(os.path.join(transformation_dir, name)) for name in json_names}
    images = _list_files(image_dir, IMAGE_SUFFIXES)
    paths = _plan_outputs(images, json_names, output_dir, get_output_path)
    for image_name in images:
        for json_name, pipeline in pipelines.items():
            image = load_image(os.path.join(image_dir, image_name))
            for step in pipeline:
                image = apply_step(image, step)  # each step returns a new image
            save_image(image, paths[image_name, json_name])


def process_images(image_dir: str, transformation_dir: str, output_dir: str,
                   get_output_path: OutputPath, workers: int | None = None) -> None:
    """Part 2: write the same files as part 1, fast enough for the big images."""
    _process(image_dir, transformation_dir, output_dir, get_output_path, workers,
             lambda count: ProcessPoolExecutor(max_workers=count))


def process_images_threaded(image_dir: str, transformation_dir: str, output_dir: str,
                            get_output_path: OutputPath, workers: int | None = None) -> None:
    """Variant 1: write the same files as part 1, with threads."""
    _process(image_dir, transformation_dir, output_dir, get_output_path, workers,
             lambda count: ThreadPoolExecutor(max_workers=count))


def _run_dirty_task(task: _Task) -> list[tuple[int, str]]:
    """Return (index, reason) for each output of the task that could not be written."""
    try:
        image = load_image(task.image_path)
    except Exception as error:
        return [(i, str(error)) for i in range(len(task.pipelines))]
    settled: set[int] = set()
    failures: list[tuple[int, str]] = []

    def save(i: int, result: Image) -> None:
        settled.add(i)
        try:
            save_image(result, task.output_paths[i])
        except OSError as error:
            failures.append((i, str(error)))

    try:
        run_pipelines(image, task.pipelines, save)
    except Exception:
        # One step failed. Run the unsettled pipelines alone, so that only the bad ones fail.
        for i in range(len(task.pipelines)):
            if i not in settled:
                try:
                    run_pipelines(image, [task.pipelines[i]], lambda _, result, i=i: save(i, result))
                except Exception as error:
                    failures.append((i, str(error)))
    return failures


def process_dirty_images(image_dir: str, transformation_dir: str, output_dir: str,
                         get_output_path: OutputPath,
                         workers: int | None = None) -> dict[tuple[str, str], str]:
    """Variant 3: Return a reason for each (image name, JSON name) pair that has no output."""
    workers = _resolve_workers(workers)
    images = _list_files(image_dir, IMAGE_SUFFIXES)
    json_names = _list_files(transformation_dir, (".json",))
    paths = _plan_outputs(images, json_names, output_dir, get_output_path)
    failures: dict[tuple[str, str], str] = {}
    pipelines: dict[str, Pipeline] = {}
    for name in json_names:
        try:
            pipelines[name] = _load_pipeline(os.path.join(transformation_dir, name))
        except Exception as error:
            failures.update({(image, name): str(error) for image in images})
    tasks = _plan_tasks(image_dir, images, pipelines, paths, workers)
    pair_of = {path: pair for pair, path in paths.items()}
    if tasks:
        with ProcessPoolExecutor(max_workers=min(workers, len(tasks))) as pool:
            for task, failed in zip(tasks, pool.map(_run_dirty_task, tasks)):
                failures.update({pair_of[task.output_paths[i]]: reason for i, reason in failed})
    return failures


# ---------------------------------------------------------------------------
# Follow-up: several pipelines on one image, with shared leading steps
# ---------------------------------------------------------------------------

def run_pipelines(
    image: Image,
    pipelines: Sequence[Pipeline],
    save: Callable[[int, Image], None],
    run_step: Callable[[Image, Step], Image] = apply_step,
) -> int:
    """Follow-up: Return how many times run_step was called.

    save(i, result) receives the result of pipelines[i] exactly once."""
    executed = depth = 0
    members: Sequence[int] = range(len(pipelines))
    # Each entry is a step that still has to run, with the image that it runs on.
    pending: list[tuple[Image, Step, int, list[int]]] = []
    while True:
        # Every pipeline in `members` has the same first `depth` steps, and `image` is their result.
        groups: dict[Step, list[int]] = {}
        for i in members:
            if len(pipelines[i]) == depth:
                save(i, image)
            else:
                groups.setdefault(pipelines[i][depth], []).append(i)
        # The largest group goes in first, so it runs last. That order keeps few images waiting.
        for step, group in sorted(groups.items(), key=lambda item: -len(item[1])):
            pending.append((image, step, depth, group))
        if not pending:
            return executed
        # These assignments drop the last reference to any image that no entry needs.
        image, step, depth, members = pending.pop()
        image = run_step(image, step)
        depth += 1
        executed += 1


def choose_workers(task_count: int, cpu_count: int, free_bytes: int, bytes_per_worker: int) -> int:
    """Follow-up: Return how many workers to start. The answer is at least 1."""
    if task_count < 0 or cpu_count < 1 or free_bytes < 0 or bytes_per_worker < 1:
        raise ValueError("counts and sizes must be positive")
    return max(1, min(task_count, cpu_count, free_bytes // bytes_per_worker))
