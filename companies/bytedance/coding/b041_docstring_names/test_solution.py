"""Tests for b041. Run with: practicebank test b041 --target solution"""

import itertools
import random
import time
import tracemalloc
import unittest

from solution import (
    find_collisions,
    rename_in_docstring,
    rename_stream,
    restore_in_docstring,
)


def brute_force(text):
    """Decide each output character from its position alone, in O(n^2) time."""
    out = []
    for i, ch in enumerate(text):
        in_span = text[:i].count("`") % 2 == 1 and "`" in text[i + 1:]
        if ch in "` " or not in_span:
            out.append(ch)
            continue
        left = i
        while text[left - 1] not in "` ":
            left -= 1
        right = i
        while text[right + 1] not in "` ":
            right += 1
        name = text[left:right + 1]
        has_lower = any(c.islower() for c in name)
        has_upper = any(c.isupper() for c in name)
        if has_upper or not has_lower:
            out.append(ch)
            continue
        before, after = text[left:i], text[i + 1:right + 1]
        if ch == "_":
            if not before.strip("_") or not after.strip("_"):
                out.append(ch)  # an underscore at one end of the name
        elif before.endswith("_") and before.strip("_"):
            out.append(ch.upper())
        else:
            out.append(ch)
    return "".join(out)


def random_word(rng, letters):
    return "".join(rng.choice(letters) for _ in range(rng.randint(1, 4)))


def random_name(rng):
    letters = rng.choice(["abcxyz", "ABCXYZ"])
    return "_".join(random_word(rng, letters) for _ in range(rng.randint(1, 4)))


def random_docstring(rng):
    """Build a line that follows every promise of the statement."""
    parts = []
    for i in range(2 * rng.randint(0, 4) + 1):
        names = [random_name(rng) for _ in range(rng.randint(0, 4))]
        text = "".join(name + " " * rng.randint(1, 3) for name in names)
        if i % 2 == 0:
            text += rng.choice(["", ".", ", see ", "Snake_Case (ok) "])
        elif rng.random() < 0.7:
            text = text.strip(" ")
        parts.append(text)
    return "`".join(parts)


class BaseExamples(unittest.TestCase):
    def check(self, text, expected):
        self.assertEqual(rename_in_docstring(text), expected)
        self.assertEqual(brute_force(text), expected)

    def test_example_1_from_the_source(self):
        # The source cuts the input off. The end is rebuilt from the output.
        self.check(
            "Function `some_function` has two arguments "
            "`short_arg very_long_argument`. The `very_long_argument` has a",
            "Function `someFunction` has two arguments "
            "`shortArg veryLongArgument`. The `veryLongArgument` has a",
        )

    def test_example_2_constant(self):
        self.check(
            "Call `open_file` with `MAX_RETRY_COUNT time_out`.",
            "Call `openFile` with `MAX_RETRY_COUNT timeOut`.",
        )

    def test_example_3_outside_text(self):
        self.check("snake_case and `snake_case`", "snake_case and `snakeCase`")

    def test_example_4_spaces(self):
        self.check("`  a_b   c_d `", "`  aB   cD `")

    def test_example_5_no_partner(self):
        self.check("`a_b` then `c_d", "`aB` then `c_d")


class BaseEdgeCases(unittest.TestCase):
    def check(self, text, expected):
        self.assertEqual(rename_in_docstring(text), expected)
        self.assertEqual(brute_force(text), expected)

    def test_text_without_names(self):
        for text in ("", "x", " ", "a_b", "`", "``", "` `", "```", "````"):
            self.check(text, text)

    def test_single_words_do_not_change(self):
        self.check("`word` `WORD` `x` `N`", "`word` `WORD` `x` `N`")

    def test_one_letter_words(self):
        self.check("`a_b_c` `A_B_C`", "`aBC` `A_B_C`")

    def test_whole_string_is_one_span(self):
        self.check("`first_name`", "`firstName`")

    def test_adjacent_spans(self):
        self.check("`a_b``c_d`", "`aB``cD`")
        self.check("`a_b`c_d`e_f`", "`aB`c_d`eF`")

    def test_double_backticks_are_two_empty_spans(self):
        self.check("``a_b``", "``a_b``")

    def test_lone_backtick_with_nothing_else(self):
        self.check("say `a_b c_d", "say `a_b c_d")

    def test_backtick_at_the_very_end(self):
        self.check("`a_b` c_d`", "`aB` c_d`")

    def test_digits(self):
        self.check(
            "`max_v2 top_10_items v_2 api_v2beta MAX_2`",
            "`maxV2 top10Items v2 apiV2beta MAX_2`",
        )

    def test_mixed_case_name_is_kept(self):
        self.check("`My_name my_Name alreadyDone`",
                   "`My_name my_Name alreadyDone`")

    def test_outer_underscores_are_kept(self):
        self.check("`_my_value __init__ my_value_ __a_b__`",
                   "`_myValue __init__ myValue_ __aB__`")

    def test_repeated_inner_underscores_count_once(self):
        self.check("`a__b a___b_c`", "`aB aBC`")

    def test_only_underscores_or_digits(self):
        self.check("`_ ___ 1_2`", "`_ ___ 1_2`")

    def test_punctuation_stays_with_its_name(self):
        self.check("`open_file() my_obj.my_field`",
                   "`openFile() myObj.myField`")

    def test_letters_outside_ascii(self):
        self.check("`caf\u00e9_\u00e9t\u00e9 \u00c9T\u00c9_X`",
                   "`caf\u00e9\u00c9t\u00e9 \u00c9T\u00c9_X`")

    def test_tab_is_not_a_separator(self):
        # The tab belongs to one name, so the capital in B_C keeps all of it.
        self.check("`a_b\tc_d` `a_b\tB_C`", "`aB\tcD` `a_b\tB_C`")

    def test_letters_without_case_are_kept(self):
        self.check("`\u4e2d_\u6587`", "`\u4e2d_\u6587`")


class BaseRandomized(unittest.TestCase):
    def test_valid_docstrings(self):
        rng = random.Random(41)
        for _ in range(3000):
            text = random_docstring(rng)
            with self.subTest(text=text):
                self.assertEqual(rename_in_docstring(text), brute_force(text))

    def test_arbitrary_characters(self):
        rng = random.Random(410)
        for _ in range(12000):
            size = rng.randint(0, 14)
            text = "".join(rng.choice("``  __abB2") for _ in range(size))
            with self.subTest(text=text):
                self.assertEqual(rename_in_docstring(text), brute_force(text))

    def test_every_short_string(self):
        # All strings of up to 6 characters over the alphabet that matters.
        for size in range(7):
            for chars in itertools.product("`_ aB", repeat=size):
                text = "".join(chars)
                self.assertEqual(rename_in_docstring(text), brute_force(text), text)

    def test_longest_allowed_line(self):
        text = "`" + "a_" * 998 + "bc" + "`"
        self.assertEqual(len(text), 2000)
        self.assertEqual(rename_in_docstring(text),
                         "`a" + "A" * 997 + "Bc`")

    def test_long_line_runs_in_linear_time(self):
        text = "see `some_name OTHER_NAME` " * 40000
        start = time.perf_counter()
        result = rename_in_docstring(text)
        self.assertLess(time.perf_counter() - start, 3.0)
        self.assertEqual(result, "see `someName OTHER_NAME` " * 40000)


class RestoreVariant(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            restore_in_docstring("Use `someFunction MAX_SIZE` on someText."),
            "Use `some_function MAX_SIZE` on someText.",
        )

    def test_names_that_stay(self):
        text = "`word WORD N HttpClient _ __init__`  `openSpan"
        self.assertEqual(restore_in_docstring(text), text)

    def test_every_capital_starts_a_word(self):
        self.assertEqual(restore_in_docstring("`aBC _myValue parseURL`"),
                         "`a_b_c _my_value parse_u_r_l`")

    def test_digit_word_is_lost(self):
        renamed = rename_in_docstring("`top_10_items`")
        self.assertEqual(restore_in_docstring(renamed), "`top10_items`")

    def test_round_trip_on_valid_docstrings(self):
        rng = random.Random(411)
        for _ in range(2000):
            text = random_docstring(rng)
            with self.subTest(text=text):
                self.assertEqual(
                    restore_in_docstring(rename_in_docstring(text)), text)


class CollisionVariant(unittest.TestCase):
    def test_example(self):
        self.assertEqual(
            find_collisions("`v_2 v2` and `my_name` and `other v2`"),
            {"v2": ["v2", "v_2"]},
        )

    def test_same_name_twice_is_no_collision(self):
        self.assertEqual(find_collisions("`a_b a_b` `a_b`"), {})

    def test_existing_camel_case_name(self):
        self.assertEqual(find_collisions("`a_b` `aB  a__b`"),
                         {"aB": ["aB", "a__b", "a_b"]})

    def test_only_closed_spans_count(self):
        self.assertEqual(find_collisions("`v_2` v2 `v2"), {})
        self.assertEqual(find_collisions("  ``  `  `"), {})

    def test_valid_docstrings_have_none(self):
        rng = random.Random(412)
        for _ in range(1000):
            self.assertEqual(find_collisions(random_docstring(rng)), {})


class StreamVariant(unittest.TestCase):
    def test_example(self):
        chunks = ["Call `open_", "file` no", "w"]
        self.assertEqual(list(rename_stream(chunks)),
                         ["Call ", "`openFile`", " no", "w"])

    def test_unclosed_span_is_released_unchanged(self):
        self.assertEqual("".join(rename_stream(["`a_b` `c", "_d"])),
                         "`aB` `c_d")
        self.assertEqual("".join(rename_stream(["a_b`"])), "a_b`")

    def test_no_text(self):
        self.assertEqual(list(rename_stream([])), [])
        self.assertEqual(list(rename_stream(["", ""])), [])

    def test_outside_text_is_not_delayed(self):
        read = []

        def source():
            for chunk in ("plain ", "`a_b", "` end"):
                read.append(chunk)
                yield chunk

        stream = rename_stream(source())
        self.assertEqual(next(stream), "plain ")
        self.assertEqual(read, ["plain "])
        self.assertEqual(next(stream), "`aB`")

    def test_empty_pieces_use_no_memory(self):
        chunks = itertools.chain(["`a_"], itertools.repeat("", 200000), ["b`"])
        tracemalloc.start()
        try:
            result = "".join(rename_stream(chunks))
            peak = tracemalloc.get_traced_memory()[1]
        finally:
            tracemalloc.stop()
        self.assertEqual(result, "`aB`")
        self.assertLess(peak, 200000)

    def test_any_cut_gives_the_base_answer(self):
        rng = random.Random(413)
        for _ in range(3000):
            size = rng.randint(0, 20)
            text = "".join(rng.choice("``  __abB2") for _ in range(size))
            chunks, start = [], 0
            while start < len(text):
                end = start + rng.randint(0, 5)
                chunks.append(text[start:end])
                start = end
            with self.subTest(chunks=chunks):
                self.assertEqual("".join(rename_stream(chunks)),
                                 brute_force(text))


if __name__ == "__main__":
    unittest.main()
