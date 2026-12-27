import itertools
import random
import unittest

from solution import (
    ShapeError,
    UNetConfig,
    center_crop,
    conv2d_shape,
    find_bugs,
    input_size_for_output,
    macs_by_stage,
    max_pool2d_shape,
    parameters_by_stage,
    repair,
    trace_unet,
)

TARGET = (1, 2, 388, 388)
GOOD_INPUT = (1, 1, 572, 572)
BUGGY_INPUT = (1, 1, 512, 512)


def buggy_config():
    return UNetConfig(num_classes=3, bilinear=True, final_kernel=3)


def slide(size, kernel, step=1):
    """Brute force: count the window positions that fit."""
    return sum(1 for start in range(0, size, step) if start + kernel <= size)


def brute_side(size, depth, padding=0, final_kernel=1):
    """Brute force: output side of the network, or None when a layer fails.

    It lists the layers one by one and slides every window.
    """
    ops = ["conv", "conv"] + ["pool", "conv", "conv"] * depth
    ops += ["up", "conv", "conv"] * depth + ["final"]
    for op in ops:
        if op == "up":
            size *= 2
        elif op == "pool":
            size = slide(size, 2, 2)
        elif op == "conv":
            size = slide(size + 2 * padding, 3)
        else:
            size = slide(size, final_kernel)
        if size == 0:
            return None
    return size


def loses_no_row(size, depth):
    size -= 4
    for _ in range(depth):
        if size % 2:
            return False
        size = size // 2 - 4
    return True


class LayerTests(unittest.TestCase):
    def test_conv_shapes(self):
        self.assertEqual(conv2d_shape((2, 1, 572, 570), 1, 64, 3), (2, 64, 570, 568))
        self.assertEqual(conv2d_shape((1, 8, 5, 7), 8, 4, 3, padding=1), (1, 4, 5, 7))
        self.assertEqual(conv2d_shape((1, 64, 388, 388), 64, 2, 1), (1, 2, 388, 388))

    def test_conv_smallest_map(self):
        self.assertEqual(conv2d_shape((1, 1, 3, 3), 1, 1, 3), (1, 1, 1, 1))
        for shape in ((1, 1, 2, 3), (1, 1, 3, 2)):
            with self.assertRaises(ShapeError):
                conv2d_shape(shape, 1, 1, 3)

    def test_conv_wrong_channels(self):
        with self.assertRaises(ShapeError):
            conv2d_shape((1, 1536, 56, 56), 1024, 512, 3)

    def test_pool(self):
        self.assertEqual(max_pool2d_shape((1, 64, 568, 125)), (1, 64, 284, 62))
        self.assertEqual(max_pool2d_shape((1, 1, 2, 3)), (1, 1, 1, 1))
        for shape in ((1, 1, 1, 4), (1, 1, 4, 1)):
            with self.assertRaises(ShapeError):
                max_pool2d_shape(shape)

    def test_bad_numbers(self):
        for shape in ((1, 1, 0, 5), (1, -1, 5, 5), (0, 1, 5, 5), (1, 1, 5, 5.0),
                      (1, 1, 5, True), (1, 5, 5), (1, 1, 1, 5, 5)):
            with self.subTest(shape=shape):
                with self.assertRaises(ValueError):
                    max_pool2d_shape(shape)
                with self.assertRaises(ValueError):
                    trace_unet(shape, UNetConfig())
        for args in ((0, 1, 3), (1, 0, 3), (1, 1, 0), (1, 1, -1), (1, 1, 3, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                conv2d_shape((1, 1, 9, 9), *args)


class CropTests(unittest.TestCase):
    GRID = [[1, 2, 3, 4], [5, 6, 7, 8], [9, 10, 11, 12]]

    def test_example(self):
        self.assertEqual(center_crop(self.GRID, 1, 2), [[6, 7]])

    def test_odd_spare_goes_from_bottom_and_right(self):
        self.assertEqual(center_crop(self.GRID, 2, 3), [[1, 2, 3], [5, 6, 7]])
        self.assertEqual(center_crop([[1, 2, 3, 4]], 1, 1), [[2]])

    def test_full_size_is_a_copy(self):
        grid = [[1, 2], [3, 4]]
        out = center_crop(grid, 2, 2)
        self.assertEqual(out, [[1, 2], [3, 4]])
        out[0][0] = 99
        self.assertEqual(grid, [[1, 2], [3, 4]])

    def test_bad_targets(self):
        for height, width in ((4, 2), (2, 5), (0, 1), (1, 0), (-1, 2), (2, True)):
            with self.subTest(height=height, width=width), self.assertRaises(ValueError):
                center_crop(self.GRID, height, width)
        with self.assertRaises(ValueError):
            center_crop([[1, 2], [3]], 1, 1)
        with self.assertRaises(ValueError):
            center_crop([], 1, 1)

    def test_random_against_peeling(self):
        rng = random.Random(56)
        for _ in range(300):
            rows, cols = rng.randint(1, 8), rng.randint(1, 8)
            height, width = rng.randint(1, rows), rng.randint(1, cols)
            grid = [[rng.randint(0, 99) for _ in range(cols)] for _ in range(rows)]
            want = [row[:] for row in grid]
            from_end = True  # peel one line at a time, the end side first
            while len(want) > height:
                want.pop(-1 if from_end else 0)
                from_end = not from_end
            from_end = True
            while len(want[0]) > width:
                for row in want:
                    row.pop(-1 if from_end else 0)
                from_end = not from_end
            self.assertEqual(center_crop(grid, height, width), want)


class TraceTests(unittest.TestCase):
    def test_paper_trace(self):
        self.assertEqual(trace_unet(GOOD_INPUT, UNetConfig()), [
            ("in_conv", (1, 64, 568, 568)),
            ("down1", (1, 128, 280, 280)),
            ("down2", (1, 256, 136, 136)),
            ("down3", (1, 512, 64, 64)),
            ("down4", (1, 1024, 28, 28)),
            ("up1", (1, 512, 52, 52)),
            ("up2", (1, 256, 100, 100)),
            ("up3", (1, 128, 196, 196)),
            ("up4", (1, 64, 388, 388)),
            ("final", (1, 2, 388, 388)),
        ])

    def test_symptom_after_each_fix(self):
        with self.assertRaises(ShapeError) as caught:
            trace_unet(BUGGY_INPUT, buggy_config())
        self.assertEqual(caught.exception.stage, "up1")
        self.assertIn("1024", str(caught.exception))
        self.assertIn("1536", str(caught.exception))
        steps = [
            (512, UNetConfig(num_classes=3, final_kernel=3), (1, 3, 322, 322)),
            (512, UNetConfig(num_classes=3), (1, 3, 324, 324)),
            (572, UNetConfig(num_classes=3, final_kernel=3), (1, 3, 386, 386)),
            (572, UNetConfig(num_classes=3), (1, 3, 388, 388)),
            (572, UNetConfig(), TARGET),
        ]
        for size, config, want in steps:
            with self.subTest(size=size, want=want):
                self.assertEqual(trace_unet((1, 1, size, size), config)[-1], ("final", want))

    def test_missing_skip(self):
        with self.assertRaises(ShapeError) as caught:
            trace_unet(GOOD_INPUT, UNetConfig(use_skip=False))
        self.assertEqual(caught.exception.stage, "up1")
        self.assertIn("512", str(caught.exception))

    def test_two_wrong_flags_still_give_the_target_shape(self):
        config = UNetConfig(bilinear=True, use_skip=False)
        self.assertEqual(trace_unet(GOOD_INPUT, config)[-1][1], TARGET)
        self.assertEqual(find_bugs(GOOD_INPUT, config, TARGET), ["bilinear", "use_skip"])

    def test_padded_variant(self):
        config = UNetConfig(conv_padding=1)
        self.assertEqual(trace_unet((1, 1, 512, 512), config)[-1][1], (1, 2, 512, 512))
        self.assertEqual(trace_unet((1, 1, 572, 572), config)[-1][1], (1, 2, 560, 560))

    def test_wrong_input_channels(self):
        with self.assertRaises(ShapeError) as caught:
            trace_unet((1, 3, 572, 572), UNetConfig())
        self.assertEqual(caught.exception.stage, "in_conv")

    def test_smallest_input(self):
        self.assertEqual(trace_unet((1, 1, 188, 188), UNetConfig())[-1][1], (1, 2, 4, 4))
        with self.assertRaises(ShapeError) as caught:
            trace_unet((1, 1, 187, 187), UNetConfig())
        self.assertEqual(caught.exception.stage, "up2")
        with self.assertRaises(ShapeError) as caught:
            trace_unet((1, 1, 4, 4), UNetConfig())
        self.assertEqual(caught.exception.stage, "in_conv")

    def test_height_and_width_and_batch_stay_apart(self):
        shape = trace_unet((5, 1, 572, 188), UNetConfig())[-1][1]
        self.assertEqual(shape, (5, 2, 388, 4))

    def test_random_against_sliding_windows(self):
        rng = random.Random(2015)
        failures = 0
        for _ in range(400):
            depth = rng.randint(1, 4)
            size = rng.randint(1, 260)
            padding, kernel = rng.randint(0, 2), rng.randint(1, 5)
            config = UNetConfig(depth=depth, base_channels=2, conv_padding=padding,
                                final_kernel=kernel)
            want = brute_side(size, depth, padding, kernel)
            if want is not None and padding == 2:
                continue  # an up map can outgrow its skip map here, see the next test
            with self.subTest(size=size, config=config):
                if want is None:
                    failures += 1
                    with self.assertRaises(ShapeError):
                        trace_unet((1, 1, size, size), config)
                else:
                    self.assertEqual(trace_unet((1, 1, size, size), config)[-1][1],
                                     (1, 2, want, want))
        self.assertGreater(failures, 20)

    def test_up_map_larger_than_skip(self):
        # in_conv 14, down1 11, and up1 would be 22 against a skip map of 14.
        with self.assertRaises(ShapeError) as caught:
            trace_unet((1, 1, 10, 10), UNetConfig(depth=1, conv_padding=2))
        self.assertEqual(caught.exception.stage, "up1")


class AdversarialTests(unittest.TestCase):
    def test_only_the_width_fails(self):
        # The height is fine, so a check of one side alone would miss this.
        with self.assertRaises(ShapeError) as caught:
            trace_unet((1, 1, 572, 187), UNetConfig())
        self.assertEqual(caught.exception.stage, "up2")

    def test_up_map_may_equal_the_skip_map(self):
        # in_conv 8, pool 4, down1 4, up 8: the crop keeps the full 8 x 8 map.
        self.assertEqual(trace_unet((1, 1, 8, 8), UNetConfig(depth=1, conv_padding=1)), [
            ("in_conv", (1, 64, 8, 8)), ("down1", (1, 128, 4, 4)),
            ("up1", (1, 64, 8, 8)), ("final", (1, 2, 8, 8))])

    def test_repair_keeps_height_and_width_apart(self):
        shape, fixed = repair((9, 1, 512, 512), buggy_config(), (3, 5, 388, 4))
        self.assertEqual(shape, (3, 1, 572, 188))
        self.assertEqual(fixed, UNetConfig(num_classes=5))

    def test_wrong_batch_is_an_input_fault(self):
        self.assertEqual(find_bugs((2, 1, 572, 572), UNetConfig(), TARGET), ["input_shape"])

    def test_very_deep_network(self):
        # Large enough to break a recursive version.
        size = input_size_for_output(4, 3000)
        self.assertEqual(size, 12 * 2 ** 3000 - 4)


class InputSizeTests(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(input_size_for_output(388), 572)
        self.assertEqual(input_size_for_output(4), 188)
        with self.assertRaises(ValueError):
            input_size_for_output(390)

    def test_all_sizes_against_search(self):
        for depth in range(1, 5):
            found = {}
            for size in range(1, 700):
                if loses_no_row(size, depth):
                    out = brute_side(size, depth)
                    if out is not None:
                        self.assertNotIn(out, found)
                        found[out] = size
            for out in range(1, 400):
                with self.subTest(depth=depth, out=out):
                    if out in found:
                        self.assertEqual(input_size_for_output(out, depth), found[out])
                    else:
                        with self.assertRaises(ValueError):
                            input_size_for_output(out, depth)

    def test_sixteen_sizes_share_one_output(self):
        same = [s for s in range(500, 650)
                if trace_unet((1, 1, s, s), UNetConfig())[-1][1] == TARGET]
        self.assertEqual(same, list(range(572, 588)))

    def test_bad_values(self):
        for args in ((0,), (-4,), (4.0,), (True,), (4, 0), (4, -1)):
            with self.subTest(args=args), self.assertRaises(ValueError):
                input_size_for_output(*args)


class RepairTests(unittest.TestCase):
    def test_reported_bugs(self):
        self.assertEqual(find_bugs(BUGGY_INPUT, buggy_config(), TARGET),
                         ["input_shape", "bilinear", "final_kernel", "num_classes"])
        self.assertEqual(repair(BUGGY_INPUT, buggy_config(), TARGET), (GOOD_INPUT, UNetConfig()))

    def test_nothing_wrong(self):
        self.assertEqual(find_bugs(GOOD_INPUT, UNetConfig(), TARGET), [])

    def test_input_that_only_looks_right(self):
        self.assertEqual(find_bugs((1, 1, 580, 580), UNetConfig(), TARGET), ["input_shape"])

    def test_every_subset_of_bugs(self):
        wrong = {"input_shape": BUGGY_INPUT, "conv_padding": 1, "bilinear": True,
                 "use_skip": False, "final_kernel": 3, "num_classes": 3}
        for flags in itertools.product((False, True), repeat=len(wrong)):
            names = [name for name, on in zip(wrong, flags) if on]
            settings = {name: wrong[name] for name in names if name != "input_shape"}
            shape = BUGGY_INPUT if "input_shape" in names else GOOD_INPUT
            config = UNetConfig(**settings)
            with self.subTest(names=names):
                self.assertEqual(find_bugs(shape, config, TARGET), names)
                self.assertEqual(repair(shape, config, TARGET), (GOOD_INPUT, UNetConfig()))

    def test_random_targets_are_reached(self):
        rng = random.Random(388)
        for _ in range(100):
            depth = rng.randint(1, 4)
            start = [rng.choice([s for s in range(1, 500) if loses_no_row(s, depth)
                                 and brute_side(s, depth)]) for _ in range(2)]
            target = (rng.randint(1, 4), rng.randint(1, 9),
                      brute_side(start[0], depth), brute_side(start[1], depth))
            config = UNetConfig(in_channels=rng.randint(1, 4), base_channels=rng.randint(1, 8),
                                depth=depth, bias=rng.random() < 0.5, bilinear=True)
            shape, fixed = repair((1, 1, 9, 9), config, target)
            self.assertEqual(shape, (target[0], config.in_channels, *start))
            self.assertEqual(trace_unet(shape, fixed)[-1][1], target)
            self.assertEqual((fixed.base_channels, fixed.depth, fixed.bias),
                             (config.base_channels, config.depth, config.bias))

    def test_target_out_of_reach(self):
        for target in ((1, 2, 390, 388), (1, 2, 388, 390)):
            with self.subTest(target=target), self.assertRaises(ValueError):
                find_bugs(GOOD_INPUT, UNetConfig(), target)

    def test_bad_config(self):
        for settings in ({"num_classes": 0}, {"in_channels": -1}, {"depth": 0},
                         {"base_channels": 0}, {"final_kernel": 0}, {"conv_padding": -1},
                         {"num_classes": True}, {"depth": 4.0}, {"bilinear": 1}, {"use_skip": 0},
                         {"bias": None}):
            with self.subTest(settings=settings), self.assertRaises(ValueError):
                UNetConfig(**settings)


class CostTests(unittest.TestCase):
    STAGES = ["in_conv", "down1", "down2", "down3", "down4", "up1", "up2", "up3", "up4", "final"]

    def test_paper_weights(self):
        counts = parameters_by_stage(UNetConfig())
        self.assertEqual(list(counts), self.STAGES)
        self.assertEqual(sum(counts.values()), 31_030_658)
        self.assertEqual(counts["down4"], 14_157_824)
        self.assertEqual(counts["up1"], 9_176_576)
        self.assertEqual(counts["final"], 130)

    def test_small_network_by_hand(self):
        # Channels 1 -> 1 -> 2 -> 1 -> 1, one down stage and one up stage.
        config = UNetConfig(num_classes=1, base_channels=1, depth=1)
        self.assertEqual(parameters_by_stage(config), {
            "in_conv": 10 + 10, "down1": 20 + 38, "up1": 9 + 19 + 10, "final": 2})
        # Input 20: maps 18, 16, pool 8, 6, 4, up 8, 6, 4, final 4.
        self.assertEqual(macs_by_stage((1, 1, 20, 20), config), {
            "in_conv": 9 * (18 * 18 + 16 * 16),
            "down1": 9 * (2 * 6 * 6 + 4 * 4 * 4),
            "up1": 4 * 2 * 4 * 4 + 9 * (2 * 6 * 6 + 4 * 4),
            "final": 16})

    def test_flags_that_change_weights(self):
        with_bias = parameters_by_stage(UNetConfig())
        without = parameters_by_stage(UNetConfig(bias=False))
        # One bias per output channel of every convolution.
        self.assertEqual(with_bias["down4"] - without["down4"], 2048)
        self.assertEqual(with_bias["up1"] - without["up1"], 3 * 512)
        self.assertEqual(with_bias["final"] - without["final"], 2)
        bilinear = parameters_by_stage(UNetConfig(bilinear=True))
        self.assertEqual(with_bias["up1"] - bilinear["up1"], 1024 * 512 * 4 + 512)
        self.assertEqual(parameters_by_stage(UNetConfig(final_kernel=3))["final"], 64 * 2 * 9 + 2)

    def test_bias_never_changes_a_shape(self):
        self.assertEqual(trace_unet(GOOD_INPUT, UNetConfig(bias=False)),
                         trace_unet(GOOD_INPUT, UNetConfig()))

    def test_paper_compute(self):
        macs = macs_by_stage(GOOD_INPUT, UNetConfig())
        self.assertEqual(list(macs), self.STAGES)
        self.assertEqual(sum(macs.values()), 150_428_424_448)
        self.assertEqual(macs["final"], 388 * 388 * 64 * 2)
        wide = macs_by_stage(GOOD_INPUT, UNetConfig(final_kernel=3))
        self.assertEqual(wide["final"], 386 * 386 * 64 * 2 * 9)

    def test_compute_scales_with_batch(self):
        one = macs_by_stage((1, 1, 188, 188), UNetConfig())
        three = macs_by_stage((3, 1, 188, 188), UNetConfig())
        self.assertEqual(three, {stage: 3 * n for stage, n in one.items()})

    def test_compute_needs_a_network_that_runs(self):
        with self.assertRaises(ShapeError):
            macs_by_stage(BUGGY_INPUT, buggy_config())


if __name__ == "__main__":
    unittest.main()
