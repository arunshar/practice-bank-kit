"""Apply JSON transformation pipelines to a folder of images.

The module has three layers: a small PPM/PGM image library, a pipeline parser, and the
folder runners. The parallel runners send one task per image, so each worker decodes an
image once and reuses the intermediate images that several pipelines share.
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
# Pipeline parsing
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


def _parse_number(raw: dict, name: str, key: str) -> float:
    """Return a finite float parameter. Raise ValueError for anything else."""
    value = raw.get(key)
    if isinstance(value, bool) or not isinstance(value, (int, float)):
        raise ValueError(f"{name} needs a number for {key}, not {value!r}")
    try:
        number = float(value)
    except OverflowError:
        raise ValueError(f"{key} is too large") from None
    if not math.isfinite(number):
        raise ValueError(f"{key} must be finite")
    return number


def _parse_step(raw: object) -> Step:
    """Validate one raw transformation and return it as a Step."""
    if not isinstance(raw, dict) or not isinstance(raw.get("type"), str):
        raise ValueError(f"a transformation needs a text type: {raw!r}")
    name = _ALIASES.get(raw["type"], raw["type"])
    if name in _PLAIN:
        return Step(name)
    if name not in _WITH_VALUE:
        raise ValueError(f"unknown transformation type {name!r}")
    value = _parse_number(raw, name, _WITH_VALUE[name][0])
    if name == "scale" and value <= 0:
        raise ValueError("factor must be greater than 0")
    if name == "blur":
        if value < 0 or not value.is_integer():
            raise ValueError("radius must be an integer that is at least 0")
        return Step(name, int(value))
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
# Folder planning
# ---------------------------------------------------------------------------

@dataclass(frozen=True)
class _Task:
    """One unit of work: an image path, the pipelines to run on it, and their output paths."""

    image_path: str
    pipelines: tuple[Pipeline, ...]
    output_paths: tuple[str, ...]


def _visible_files(folder: str) -> list[str]:
    """Return the sorted names of the regular files in a folder, without hidden files."""
    with os.scandir(folder) as entries:
        return sorted(entry.name for entry in entries
                      if entry.is_file() and not entry.name.startswith("."))


def _list_images(folder: str) -> list[str]:
    return [name for name in _visible_files(folder)
            if os.path.splitext(name)[1].lower() in IMAGE_SUFFIXES]


def _list_pipelines(folder: str) -> list[str]:
    return [name for name in _visible_files(folder) if name.endswith(".json")]


def _load_pipeline(path: str) -> Pipeline:
    """Read and validate one JSON file. Every kind of bad content raises ValueError."""
    try:
        with open(path, encoding="utf-8") as file:
            return parse_pipeline(json.load(file))
    except (ValueError, RecursionError) as error:
        raise ValueError(f"{path}: {error}") from error


def _load_pipelines(folder: str) -> dict[str, Pipeline]:
    return {name: _load_pipeline(os.path.join(folder, name)) for name in _list_pipelines(folder)}


def _plan_outputs(image_names: Sequence[str], json_names: Sequence[str], output_dir: str,
                  get_output_path: OutputPath) -> dict[tuple[str, str], str]:
    """Return the output path of every pair, and create the folders that they need."""
    paths = {(image, name): get_output_path(image, name)
             for image in image_names for name in json_names}
    if len({os.path.abspath(path) for path in paths.values()}) != len(paths):
        raise ValueError("two pairs share one output path")
    os.makedirs(output_dir, exist_ok=True)
    for folder in {os.path.dirname(os.path.abspath(path)) for path in paths.values()}:
        os.makedirs(folder, exist_ok=True)
    return paths


def _plan_tasks(image_dir: str, image_names: Sequence[str], pipelines: dict[str, Pipeline],
                paths: dict[tuple[str, str], str], workers: int) -> list[_Task]:
    """Make one task per image, or a few per image when there are fewer images than workers."""
    if not image_names or not pipelines:
        return []
    # Sorted pipelines keep shared leading steps inside the same chunk.
    names = sorted(pipelines, key=lambda name: pipelines[name])
    pieces = min(len(names), math.ceil(workers / len(image_names)))
    size = math.ceil(len(names) / pieces)
    chunks = [names[start:start + size] for start in range(0, len(names), size)]
    return [_Task(os.path.join(image_dir, image),
                  tuple(pipelines[name] for name in chunk),
                  tuple(paths[image, name] for name in chunk))
            for image in image_names for chunk in chunks]


def _resolve_workers(workers: int | None) -> int:
    """Return the worker count, with the number of CPUs as the default."""
    if workers is None:
        return os.cpu_count() or 1
    if isinstance(workers, bool) or not isinstance(workers, int) or workers < 1:
        raise ValueError(f"workers must be an integer that is at least 1, not {workers!r}")
    return workers


def _run_task(task: _Task) -> None:
    """Decode one image and write the output of each of its pipelines."""
    image = load_image(task.image_path)
    run_pipelines(image, task.pipelines, lambda i, result: save_image(result, task.output_paths[i]))


def _process(image_dir: str, transformation_dir: str, output_dir: str, get_output_path: OutputPath,
             workers: int | None, make_pool: Callable[[int], Executor]) -> None:
    """Plan the whole folder in the parent, then run the tasks in a pool."""
    workers = _resolve_workers(workers)
    images = _list_images(image_dir)
    pipelines = _load_pipelines(transformation_dir)
    paths = _plan_outputs(images, list(pipelines), output_dir, get_output_path)
    tasks = _plan_tasks(image_dir, images, pipelines, paths, workers)
    if workers == 1 or len(tasks) <= 1:
        for task in tasks:
            _run_task(task)
        return
    # Leaving the block waits until every submitted task has finished.
    with make_pool(min(workers, len(tasks))) as pool:
        for task in tasks:
            pool.submit(_run_task, task)


# ---------------------------------------------------------------------------
# Folder runners
# ---------------------------------------------------------------------------

def process_images_sequential(image_dir: str, transformation_dir: str, output_dir: str,
                              get_output_path: OutputPath) -> None:
    """Part 1: write one output file per pair of image and pipeline, one pair at a time."""
    images = _list_images(image_dir)
    pipelines = _load_pipelines(transformation_dir)
    paths = _plan_outputs(images, list(pipelines), output_dir, get_output_path)
    for image_name in images:
        for json_name, pipeline in pipelines.items():
            image = load_image(os.path.join(image_dir, image_name))
            for step in pipeline:
                image = apply_step(image, step)
            save_image(image, paths[image_name, json_name])


def process_images(image_dir: str, transformation_dir: str, output_dir: str,
                   get_output_path: OutputPath, workers: int | None = None) -> None:
    """Part 2: write the same files as part 1 with a pool of processes."""
    _process(image_dir, transformation_dir, output_dir, get_output_path, workers,
             lambda count: ProcessPoolExecutor(max_workers=count))


def process_images_threaded(image_dir: str, transformation_dir: str, output_dir: str,
                            get_output_path: OutputPath, workers: int | None = None) -> None:
    """Variant 1: write the same files as part 1 with a pool of threads."""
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
        # A step failed in a shared group, so run each unfinished pipeline by itself.
        for i, pipeline in enumerate(task.pipelines):
            if i in settled:
                continue
            try:
                run_pipelines(image, [pipeline], lambda _, result, i=i: save(i, result))
            except Exception as error:
                failures.append((i, str(error)))
    return failures


def process_dirty_images(image_dir: str, transformation_dir: str, output_dir: str,
                         get_output_path: OutputPath,
                         workers: int | None = None) -> dict[tuple[str, str], str]:
    """Variant 3: return a reason for each (image name, JSON name) pair that has no output."""
    workers = _resolve_workers(workers)
    images = _list_images(image_dir)
    json_names = _list_pipelines(transformation_dir)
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
# Shared leading steps and worker count
# ---------------------------------------------------------------------------

def run_pipelines(
    image: Image,
    pipelines: Sequence[Pipeline],
    save: Callable[[int, Image], None],
    run_step: Callable[[Image, Step], Image] = apply_step,
) -> int:
    """Run several pipelines on one image and compute each shared leading run of steps once.

    save(i, result) receives the result of pipelines[i] exactly once. The return value is
    the number of run_step calls. The walk is depth-first with an explicit stack, so long
    pipelines do not reach the recursion limit."""
    executed = depth = 0
    members: Sequence[int] = range(len(pipelines))
    stack: list[tuple[Image, Step, int, list[int]]] = []
    while True:
        groups: dict[Step, list[int]] = {}
        for i in members:
            if len(pipelines[i]) == depth:
                save(i, image)
            else:
                groups.setdefault(pipelines[i][depth], []).append(i)
        for step, group in sorted(groups.items(), key=lambda item: len(item[1])):
            stack.append((image, step, depth, group))
        if not stack:
            return executed
        image, step, depth, members = stack.pop()
        image = run_step(image, step)
        depth += 1
        executed += 1


def choose_workers(task_count: int, cpu_count: int, free_bytes: int, bytes_per_worker: int) -> int:
    """Return how many workers to start, limited by tasks, cores and memory. At least 1."""
    if task_count < 0 or cpu_count < 1 or free_bytes < 0 or bytes_per_worker < 1:
        raise ValueError("counts and sizes must be positive")
    return max(1, min(task_count, cpu_count, free_bytes // bytes_per_worker))
