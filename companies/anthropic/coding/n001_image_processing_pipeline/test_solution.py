"""Tests for n001. Every expected image comes from plain loops written in this file."""
import json
import math
import multiprocessing
import os
import random
import tempfile
import unittest
import weakref

from solution import (
    Image, Step, apply_step, blur, choose_workers, flip_horizontal, flip_vertical, grayscale,
    load_image, parse_pipeline, process_dirty_images, process_images, process_images_sequential,
    process_images_threaded, rotate, run_pipelines, save_image, scale,
)

# The image library is given to you, so it is exercised once when this file loads.
GRID = Image(3, 2, 1, bytes([1, 2, 3, 4, 5, 6]))
with tempfile.TemporaryDirectory() as _folder:
    save_image(GRID, os.path.join(_folder, "grid.pgm"))
    GRID_AGAIN = load_image(os.path.join(_folder, "grid.pgm"))
LIBRARY_RESULTS = {
    "grayscale": grayscale(Image(2, 1, 3, bytes([255, 0, 0, 255, 255, 255]))),
    "flip_horizontal": flip_horizontal(GRID),
    "flip_vertical": flip_vertical(GRID),
    "scale": scale(GRID, 2.0),
    "blur": blur(GRID, 1),
    "rotate": rotate(Image(2, 2, 1, bytes([1, 2, 3, 4])), 90),
}

_saved_start_method = None


def setUpModule():
    # A forked worker keeps the module that is under test. A spawned one would import
    # solution.py again, even while you test exercise.py.
    global _saved_start_method
    if "fork" in multiprocessing.get_all_start_methods():
        _saved_start_method = multiprocessing.get_start_method(allow_none=True)
        multiprocessing.set_start_method("fork", force=True)


def tearDownModule():
    if "fork" in multiprocessing.get_all_start_methods():
        multiprocessing.set_start_method(_saved_start_method, force=True)


# --- a slow reference: images are lists of rows of pixel tuples -------------------------

def to_rows(image):
    c, w = image.channels, image.width
    return [[tuple(image.pixels[(y * w + x) * c:(y * w + x + 1) * c]) for x in range(w)]
            for y in range(image.height)]


def from_rows(rows):
    return Image(len(rows[0]), len(rows), len(rows[0][0]),
                 bytes(v for row in rows for pixel in row for v in pixel))


def slow_step(rows, raw):
    kind, h, w = raw["type"], len(rows), len(rows[0])
    if kind == "grayscale":
        if len(rows[0][0]) == 1:
            return rows
        return [[((19595 * r + 38470 * g + 7471 * b + 32768) >> 16,) for r, g, b in row] for row in rows]
    if kind in ("flip_horizontal", "flip_horizontally"):
        return [[row[w - 1 - x] for x in range(w)] for row in rows]
    if kind in ("flip_vertical", "flip_vertically"):
        return [rows[h - 1 - y] for y in range(h)]
    if kind == "scale":
        nw, nh = max(1, int(w * raw["factor"])), max(1, int(h * raw["factor"]))
        return [[rows[(2 * y + 1) * h // (2 * nh)][(2 * x + 1) * w // (2 * nw)] for x in range(nw)]
                for y in range(nh)]
    if kind == "blur":
        r = raw["radius"]
        area = (2 * r + 1) ** 2

        def mean(y, x, c):
            total = sum(rows[min(max(y + j, 0), h - 1)][min(max(x + i, 0), w - 1)][c]
                        for j in range(-r, r + 1) for i in range(-r, r + 1))
            return (2 * total + area) // (2 * area)
        return [[tuple(mean(y, x, c) for c in range(len(rows[0][0]))) for x in range(w)] for y in range(h)]
    if kind == "rotate":
        turns, rest = divmod(raw["angle"] % 360, 90)
        if rest == 0:
            cos, sin = [(1, 0), (0, 1), (-1, 0), (0, -1)][int(turns)]
        else:
            cos, sin = math.cos(math.radians(raw["angle"] % 360)), math.sin(math.radians(raw["angle"] % 360))
        black = (0,) * len(rows[0][0])
        out = [[black] * w for _ in range(h)]
        for y in range(h):
            for x in range(w):
                dx, dy = x + 0.5 - w / 2, y + 0.5 - h / 2
                ox = math.floor(cos * dx - sin * dy + w / 2)
                oy = math.floor(sin * dx + cos * dy + h / 2)
                if 0 <= ox < w and 0 <= oy < h:
                    out[y][x] = rows[oy][ox]
        return out
    raise AssertionError(kind)


def slow_run(image, raw_steps):
    rows = to_rows(image)
    for raw in raw_steps:
        rows = slow_step(rows, raw)
    return from_rows(rows)


def random_image(rng, limit=7):
    w, h, c = rng.randint(1, limit), rng.randint(1, limit), rng.choice([1, 3])
    return Image(w, h, c, bytes(rng.randrange(256) for _ in range(w * h * c)))


def random_raw_step(rng):
    kind = rng.choice(["grayscale", "flip_horizontally", "flip_horizontal", "flip_vertically",
                       "flip_vertical", "scale", "blur", "rotate"])
    if kind == "scale":
        return {"type": kind, "factor": rng.choice([0.1, 0.5, 0.75, 1, 1.3, 2.0])}
    if kind == "blur":
        return {"type": kind, "radius": rng.choice([0, 1, 2, 9])}
    if kind == "rotate":
        return {"type": kind, "angle": rng.choice([0, 90, 180, 270, -90, 450, 30, 45.5, -10.25])}
    return {"type": kind}


class Folders:
    """A temporary image folder, pipeline folder and output folder."""

    def __init__(self, test, images, pipelines):
        holder = tempfile.TemporaryDirectory()
        test.addCleanup(holder.cleanup)
        self.root = holder.name
        self.images, self.pipelines, self.out = (
            os.path.join(self.root, name) for name in ("small_images", "transformations", "out"))
        os.mkdir(self.images)
        os.mkdir(self.pipelines)
        for name, image in images.items():
            if isinstance(image, bytes):
                self.write(self.images, name, image)
            else:
                kind = 6 if image.channels == 3 else 5
                self.write(self.images, name,
                           b"P%d\n%d %d\n255\n" % (kind, image.width, image.height) + image.pixels)
        for name, steps in pipelines.items():
            data = steps if isinstance(steps, bytes) else json.dumps({"transformations": steps}).encode()
            self.write(self.pipelines, name, data)

    @staticmethod
    def write(folder, name, data):
        with open(os.path.join(folder, name), "wb") as file:
            file.write(data)

    def args(self):
        # The lambda is on purpose: it cannot be sent to another process.
        return (self.images, self.pipelines, self.out,
                lambda image, pipeline: os.path.join(self.out, f"{image}__{pipeline}.img"))

    def results(self):
        found = {}
        for name in os.listdir(self.out):
            image, pipeline = name[:-len(".img")].split("__")
            found[image, pipeline] = load_image(os.path.join(self.out, name))
        return found


RUNNERS = {
    "sequential": process_images_sequential,
    "default": process_images,
    "one worker": lambda *a: process_images(*a, workers=1),
    "three workers": lambda *a: process_images(*a, workers=3),
    "more workers than images": lambda *a: process_images(*a, workers=8),
    "threads": lambda *a: process_images_threaded(*a, workers=3),
}

BRANCHES = {
    "a.json": [{"type": "grayscale"}, {"type": "blur", "radius": 1}, {"type": "flip_vertical"}],
    "b.json": [{"type": "grayscale"}, {"type": "blur", "radius": 1}, {"type": "rotate", "angle": 90}],
    "c.json": [{"type": "grayscale"}, {"type": "blur", "radius": 2}],
    "d.json": [{"type": "grayscale"}, {"type": "blur", "radius": 1}],
    "e.json": [{"type": "grayscale"}, {"type": "blur", "radius": 1}, {"type": "flip_vertically"}],
    "f.json": [],
}


class LibraryTests(unittest.TestCase):
    def test_file_round_trip(self):
        self.assertEqual(GRID_AGAIN, GRID)

    def test_small_results(self):
        self.assertEqual(LIBRARY_RESULTS["grayscale"], Image(2, 1, 1, bytes([76, 255])))
        self.assertEqual(LIBRARY_RESULTS["flip_horizontal"].pixels, bytes([3, 2, 1, 6, 5, 4]))
        self.assertEqual(LIBRARY_RESULTS["flip_vertical"].pixels, bytes([4, 5, 6, 1, 2, 3]))
        doubled = [1, 1, 2, 2, 3, 3] * 2 + [4, 4, 5, 5, 6, 6] * 2
        self.assertEqual(LIBRARY_RESULTS["scale"], Image(6, 4, 1, bytes(doubled)))
        self.assertEqual(LIBRARY_RESULTS["blur"].pixels, bytes([2, 3, 4, 3, 4, 5]))
        self.assertEqual(LIBRARY_RESULTS["rotate"].pixels, bytes([2, 4, 1, 3]))

    def test_scale_cuts_down_and_keeps_one_pixel(self):
        self.assertEqual((scale(GRID, 0.9).width, scale(GRID, 0.9).height), (2, 1))
        self.assertEqual((scale(GRID, 0.01).width, scale(GRID, 0.01).height), (1, 1))

    def test_library_rejects_bad_values(self):
        for call in (lambda: scale(GRID, 0), lambda: scale(GRID, -1), lambda: scale(GRID, math.nan),
                     lambda: scale(GRID, 1e300), lambda: blur(GRID, -1), lambda: blur(GRID, True),
                     lambda: rotate(GRID, math.inf), lambda: Image(2, 2, 1, b"abc"),
                     lambda: Image(0, 1, 1, b""), lambda: Image(1, 1, 2, b"ab")):
            with self.assertRaises(ValueError):
                call()

    def test_angles_next_to_a_full_turn(self):
        # -1e-20 % 360 is exactly 360.0 in floating point.
        for angle in (0, -0.0, 360, -720, -1e-20, 1e-20):
            self.assertEqual(rotate(GRID, angle), GRID)

    def test_huge_radius_is_fast(self):
        self.assertEqual(blur(Image(1, 1, 1, b"\x07"), 10 ** 9).pixels, b"\x07")


class ParseTests(unittest.TestCase):
    def test_every_type_and_alias(self):
        raw = [{"type": "grayscale"}, {"type": "flip_horizontally"}, {"type": "flip_horizontal"},
               {"type": "flip_vertically"}, {"type": "flip_vertical"}, {"type": "scale", "factor": 0.5},
               {"type": "blur", "radius": 2}, {"type": "rotate", "angle": -45}]
        self.assertEqual(parse_pipeline({"transformations": raw}), (
            Step("grayscale"), Step("flip_horizontal"), Step("flip_horizontal"), Step("flip_vertical"),
            Step("flip_vertical"), Step("scale", 0.5), Step("blur", 2), Step("rotate", -45.0)))

    def test_document_from_the_question(self):
        text = ('{"transformations": [{"type": "grayscale"}, {"type": "flip_vertically"}, '
                '{"type": "blur", "radius": 2}]}')
        self.assertEqual(parse_pipeline(json.loads(text)),
                         (Step("grayscale"), Step("flip_vertical"), Step("blur", 2)))

    def test_empty_list_and_extra_fields(self):
        self.assertEqual(parse_pipeline({"transformations": []}), ())
        raw = {"transformations": [{"type": "blur", "radius": 3.0, "note": "x"}], "version": 1}
        self.assertEqual(parse_pipeline(raw), (Step("blur", 3),))

    def test_bad_documents(self):
        for document in ([], None, {}, {"transformations": {}}, {"transformations": "blur"}):
            with self.subTest(document=document), self.assertRaises(ValueError):
                parse_pipeline(document)

    def test_bad_steps(self):
        for raw in ("grayscale", {}, {"type": 3}, {"type": "sharpen"}, {"type": "Blur", "radius": 1},
                    {"type": "scale"}, {"type": "scale", "factor": 0}, {"type": "scale", "factor": -2},
                    {"type": "scale", "factor": "2"}, {"type": "scale", "factor": True},
                    {"type": "scale", "factor": math.nan}, {"type": "scale", "factor": 10 ** 400},
                    {"type": "blur", "radius": -1}, {"type": "blur", "radius": 1.5},
                    {"type": "blur", "radius": True}, {"type": "blur"},
                    {"type": "rotate", "angle": math.inf}, {"type": "rotate", "angle": None}):
            with self.subTest(raw=raw), self.assertRaises(ValueError):
                parse_pipeline({"transformations": [raw]})

    def test_apply_step(self):
        self.assertEqual(apply_step(GRID, Step("flip_horizontal")).pixels, bytes([3, 2, 1, 6, 5, 4]))
        self.assertEqual(apply_step(GRID, Step("blur", 1)).pixels, bytes([2, 3, 4, 3, 4, 5]))
        with self.assertRaises(ValueError):
            apply_step(GRID, Step("sharpen"))


class FolderTests(unittest.TestCase):
    def check(self, images, pipelines):
        expected = {(i, p): slow_run(image, steps)
                    for i, image in images.items() for p, steps in pipelines.items()}
        for label, run in RUNNERS.items():
            with self.subTest(runner=label):
                folders = Folders(self, images, pipelines)
                self.assertIsNone(run(*folders.args()))
                self.assertEqual(folders.results(), expected)

    def test_order_of_steps_matters(self):
        flip, turn = {"type": "flip_horizontal"}, {"type": "rotate", "angle": 90}
        image = Image(2, 2, 1, bytes([1, 2, 3, 4]))
        self.assertNotEqual(slow_run(image, [flip, turn]), slow_run(image, [turn, flip]))
        self.check({"x.pgm": image}, {"ab.json": [flip, turn], "ba.json": [turn, flip]})

    def test_branching_pipelines_on_two_images(self):
        rng = random.Random(1)
        self.check({"one.ppm": random_image(rng), "two.pgm": random_image(rng)}, BRANCHES)

    def test_two_images_and_three_pipelines_give_six_files(self):
        pipelines = {name: BRANCHES[name] for name in ("a.json", "b.json", "c.json")}
        for label, run in RUNNERS.items():
            with self.subTest(runner=label):
                folders = Folders(self, {"one.ppm": Image(1, 1, 3, b"abc"), "two.pgm": GRID}, pipelines)
                run(*folders.args())
                self.assertEqual(len(os.listdir(folders.out)), 6)

    def test_random_folders(self):
        rng = random.Random(20261014)
        for _ in range(12):
            images = {f"i{k}.ppm": random_image(rng) for k in range(rng.randint(1, 4))}
            shared = [random_raw_step(rng) for _ in range(2)]
            pipelines = {f"p{k}.json": shared[:rng.randint(0, 2)]
                         + [random_raw_step(rng) for _ in range(rng.randint(0, 3))]
                         for k in range(rng.randint(1, 6))}
            self.check(images, pipelines)

    def test_empty_folders(self):
        for images, pipelines in (({}, BRANCHES), ({"x.pgm": GRID}, {}), ({}, {})):
            self.check(images, pipelines)

    def test_other_files_are_ignored(self):
        for label, run in RUNNERS.items():
            with self.subTest(runner=label):
                folders = Folders(self, {"x.PGM": GRID, "notes.txt": b"hello", ".hidden.pgm": b"junk"},
                                  {"a.json": [], "readme.md": b"# hi"})
                os.mkdir(os.path.join(folders.images, "folder.ppm"))
                run(*folders.args())
                self.assertEqual(folders.results(), {("x.PGM", "a.json"): GRID})

    def test_inputs_are_unchanged(self):
        folders = Folders(self, {"x.pgm": GRID}, BRANCHES)
        process_images(*folders.args(), workers=2)
        self.assertEqual(load_image(os.path.join(folders.images, "x.pgm")), GRID)

    def test_errors_reach_the_caller(self):
        for label, run in RUNNERS.items():
            with self.subTest(runner=label, bad="json"):
                folders = Folders(self, {"x.pgm": GRID}, {"a.json": [], "b.json": b"{oops"})
                with self.assertRaises(ValueError):
                    run(*folders.args())
                self.assertFalse(os.path.exists(folders.out) and os.listdir(folders.out))
            with self.subTest(runner=label, bad="image"):
                folders = Folders(self, {"x.pgm": GRID, "y.pgm": b"P5\n3 3\n255\nab", "z.pgm": GRID},
                                  {"a.json": [], "b.json": []})
                with self.assertRaises(ValueError):
                    run(*folders.args())

    def test_json_nested_too_deeply_is_a_value_error(self):
        deep = b"[" * 200_000 + b"]" * 200_000
        for run in (process_images_sequential, process_images_threaded):
            folders = Folders(self, {"x.pgm": GRID}, {"a.json": [], "b.json": deep})
            with self.assertRaises(ValueError):
                run(*folders.args())

    def test_pixels_that_look_like_header_text(self):
        # The first pixel bytes are a line feed and "#", right after a header with a comment.
        folders = Folders(self, {"x.pgm": b"P5 # note\n2 1\n255\n\n#"}, {"a.json": []})
        process_images_sequential(*folders.args())
        self.assertEqual(folders.results(), {("x.pgm", "a.json"): Image(2, 1, 1, b"\n#")})

    def test_shared_output_path_is_rejected(self):
        for label, run in RUNNERS.items():
            with self.subTest(runner=label):
                folders = Folders(self, {"x.pgm": GRID}, {"a.json": [], "b.json": []})
                with self.assertRaises(ValueError):
                    run(*folders.args()[:3], lambda image, pipeline: os.path.join(folders.out, image))

    def test_bad_worker_counts(self):
        folders = Folders(self, {"x.pgm": GRID}, {"a.json": []})
        for run in (process_images, process_images_threaded, process_dirty_images):
            for workers in (0, -1, 1.5, True):
                with self.subTest(run=run, workers=workers), self.assertRaises(ValueError):
                    run(*folders.args(), workers=workers)


def parse(raw_steps):
    return tuple(Step({"flip_vertically": "flip_vertical", "flip_horizontally": "flip_horizontal"}
                      .get(raw["type"], raw["type"]),
                      raw.get("factor", raw.get("radius", raw.get("angle")))) for raw in raw_steps)


class SharedStepTests(unittest.TestCase):
    def run_all(self, image, raw_pipelines):
        """Return the results and the calls, and check each result against a separate run."""
        saved, calls = {}, []

        def save(i, result):
            self.assertNotIn(i, saved)
            saved[i] = result

        def step(current, one):
            calls.append((current, one))
            return apply_step(current, one)

        count = run_pipelines(image, [parse(raw) for raw in raw_pipelines], save, step)
        self.assertEqual(count, len(calls))
        self.assertEqual(saved, {i: slow_run(image, raw) for i, raw in enumerate(raw_pipelines)})
        return count

    def test_branch_example(self):
        # The six pipelines have 13 steps in total, but only 5 different leading runs of steps.
        self.assertEqual(sum(len(steps) for steps in BRANCHES.values()), 13)
        self.assertEqual(self.run_all(random_image(random.Random(3)), list(BRANCHES.values())), 5)

    def test_edge_cases(self):
        self.assertEqual(self.run_all(GRID, []), 0)
        self.assertEqual(self.run_all(GRID, [[], []]), 0)
        # The same step after a different start is not shared.
        gray, flip = {"type": "grayscale"}, {"type": "flip_vertical"}
        self.assertEqual(self.run_all(GRID, [[gray, flip], [flip]]), 3)
        self.assertEqual(self.run_all(GRID, [[flip, flip], [flip, flip]]), 2)
        # A different parameter is a different step.
        self.assertEqual(self.run_all(GRID, [[{"type": "blur", "radius": r}] for r in (0, 1, 2, 1)]), 3)

    def test_random_against_separate_runs(self):
        rng = random.Random(7)
        for _ in range(60):
            choices = [random_raw_step(rng) for _ in range(3)]
            raw = [[rng.choice(choices) for _ in range(rng.randint(0, 4))] for _ in range(rng.randint(0, 7))]
            different = {parse(steps)[:k] for steps in raw for k in range(1, len(steps) + 1)}
            self.assertEqual(self.run_all(random_image(rng, 5), raw), len(different))

    def test_long_pipeline(self):
        steps = [Step("flip_vertical")] * 5000
        saved = []
        self.assertEqual(run_pipelines(GRID, [tuple(steps)], lambda i, r: saved.append(r)), 5000)
        self.assertEqual(saved, [GRID])

    def test_images_are_released(self):
        # Pipeline k shares its first k steps with all later ones, then takes its own last step.
        count = 64
        for order in (1, -1):
            pipelines = [tuple([Step("flip_vertical")] * k + [Step("rotate", float(k + 1))])
                         for k in range(count)][::order]
            live, peak = weakref.WeakSet(), 0

            def step(current, one):
                nonlocal peak
                # Rotation is skipped, because only the lifetime of the images matters here.
                result = Token()
                live.add(result)
                peak = max(peak, len(live))
                return result

            run_pipelines(Token(), pipelines, lambda i, r: None, step)
            self.assertLessEqual(peak, 3)


class Token:
    """Stands in for an image in the lifetime test."""


class DirtyTests(unittest.TestCase):
    def test_bad_inputs_are_reported_and_the_rest_is_written(self):
        big = [{"type": "flip_vertical"}, {"type": "scale", "factor": 1e6}]
        images = {"ok.pgm": GRID, "cut.pgm": b"P5\n9 9\n255\nabc", "empty.ppm": b"", "png.ppm": b"\x89PNG"}
        pipelines = {"flip.json": [{"type": "flip_vertical"}], "same.json": [], "big.json": big,
                     "turn.json": [{"type": "flip_vertical"}, {"type": "rotate", "angle": 180}],
                     "syntax.json": b"{", "unknown.json": [{"type": "sharpen"}], "bytes.json": b"\xff\xfe\x00"}
        good = ("flip.json", "same.json", "turn.json")
        for workers in (None, 1, 2, 9):
            with self.subTest(workers=workers):
                folders = Folders(self, images, pipelines)
                failures = process_dirty_images(*folders.args(), workers=workers)
                self.assertEqual(folders.results(),
                                 {("ok.pgm", p): slow_run(GRID, pipelines[p]) for p in good})
                self.assertEqual(set(failures), {(i, p) for i in images for p in pipelines}
                                 - {("ok.pgm", p) for p in good})
                self.assertTrue(all(isinstance(r, str) and r for r in failures.values()))

    def test_clean_folder_has_no_failures(self):
        folders = Folders(self, {"x.pgm": GRID}, BRANCHES)
        self.assertEqual(process_dirty_images(*folders.args(), workers=2), {})
        self.assertEqual(len(folders.results()), len(BRANCHES))

    def test_output_that_cannot_be_written(self):
        folders = Folders(self, {"x.pgm": GRID}, {"a.json": [], "b.json": []})
        blocked = folders.args()[3]("x.pgm", "a.json")
        os.makedirs(blocked)  # a folder sits where the file should go
        self.assertEqual(set(process_dirty_images(*folders.args(), workers=2)), {("x.pgm", "a.json")})
        self.assertEqual(load_image(folders.args()[3]("x.pgm", "b.json")), GRID)


class WorkerCountTests(unittest.TestCase):
    def test_each_limit(self):
        self.assertEqual(choose_workers(100, 8, 16_000, 1_000), 8)
        self.assertEqual(choose_workers(3, 8, 16_000, 1_000), 3)
        self.assertEqual(choose_workers(100, 8, 4_999, 1_000), 4)
        self.assertEqual(choose_workers(100, 8, 5_000, 1_000), 5)
        self.assertEqual(choose_workers(100, 8, 10, 1_000), 1)
        self.assertEqual(choose_workers(0, 8, 16_000, 1_000), 1)

    def test_bad_values(self):
        for args in ((-1, 8, 10, 1), (1, 0, 10, 1), (1, 8, -1, 1), (1, 8, 10, 0)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                choose_workers(*args)


if __name__ == "__main__":
    unittest.main()
