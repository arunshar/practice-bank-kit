import random
import unittest

from solution import (
    expand_nested,
    prepare_template,
    replace_in_chunks,
    replace_placeholders,
    replace_placeholders_by_hand,
)


def brute(template, replacements):
    """At each position, try every key as a marker that starts there."""
    out, i = [], 0
    while i < len(template):
        for key, value in replacements.items():
            if not key or "{" in key or "}" in key:
                continue
            marker = "{" + key + "}"
            if template.startswith(marker, i):
                out.append(str(value))
                i += len(marker)
                break
        else:
            out.append(template[i])
            i += 1
    return "".join(out)


def brute_nested(text, replacements, path=()):
    """Plain recursion over the values. Good only for tiny inputs."""
    out, i = [], 0
    while i < len(text):
        for key in replacements:
            marker = "{" + key + "}"
            if key and text.startswith(marker, i):
                if key in path:
                    raise ValueError("cycle")
                out.append(
                    brute_nested(str(replacements[key]), replacements, path + (key,))
                )
                i += len(marker)
                break
        else:
            out.append(text[i])
            i += 1
    return "".join(out)


def all_answers(template, replacements):
    """Every way of solving the base problem, which must all agree."""
    return [
        replace_placeholders(template, replacements),
        replace_placeholders_by_hand(template, replacements),
        prepare_template(template).fill(replacements),
        "".join(replace_in_chunks([template], replacements)),
        "".join(replace_in_chunks(list(template), replacements)),
    ]


CASES = [
    (
        "application is now connecting to {db_host}:{db_port}",
        {"db_host": "example.com", "db_port": 5001},
        "application is now connecting to example.com:5001",
    ),
    (
        "Hello {name}, welcome to {location}",
        {"name": "Alice", "location": "Wonderland"},
        "Hello Alice, welcome to Wonderland",
    ),
    ("{a} and {a}", {"a": 0}, "0 and 0"),
    ("{a}", {"a": "{b}", "b": "x"}, "{b}"),
    ("{b}", {"a": "x", "b": "{a}"}, "{a}"),
    ("set {} and {{a}} and {zz} and {a", {"a": "1"}, "set {} and {1} and {zz} and {a"),
    ("", {}, ""),
    ("plain text", {"a": 1}, "plain text"),
    ("{a}", {}, "{a}"),
    ("{}", {"": "no"}, "{}"),
    ("{a}{b}", {"a": "", "b": None}, "None"),
    ("}a{", {"a": 1}, "}a{"),
    ("x}{a}}y{", {"a": 1}, "x}1}y{"),
    ("{a{b}", {"a{b": "no", "b": "yes"}, "{ayes"),
    ("{A} {a} { a }", {"a": 1, " a ": 2}, "{A} 1 2"),
    ("{a}", {"a": r"\1\g<0>"}, r"\1\g<0>"),
    ("{a}b}", {"a": "{", "b": "no"}, "{b}"),
    ("{cl\u00e9}-{a.b}-{0}", {"cl\u00e9": 1, "a.b": 2, "0": 3}, "1-2-3"),
]


class BaseTests(unittest.TestCase):
    def test_cases(self):
        for template, replacements, expected in CASES:
            with self.subTest(template=template, replacements=replacements):
                for answer in all_answers(template, replacements):
                    self.assertEqual(answer, expected)

    def test_random_against_brute_force(self):
        rng = random.Random(3)
        keys = ["a", "b", "ab", "abc", " ", ""]
        values = ["", "x", "{a}", "{", "}", 7]
        for _ in range(3000):
            template = "".join(rng.choice("{}ab c") for _ in range(rng.randrange(14)))
            chosen = rng.sample(keys, rng.randrange(len(keys) + 1))
            replacements = {key: rng.choice(values) for key in chosen}
            expected = brute(template, replacements)
            for answer in all_answers(template, replacements):
                self.assertEqual(answer, expected, (template, replacements))

    def test_long_runs_of_open_braces(self):
        template = "{" * 200_000 + "a}"
        expected = "{" * 199_999 + "1"
        for answer in all_answers(template, {"a": 1}):
            self.assertEqual(answer, expected)


class PreparedTests(unittest.TestCase):
    def test_one_template_many_dictionaries(self):
        prepared = prepare_template("{x}+{y}")
        self.assertEqual(prepared.fill({"x": 1, "y": 2}), "1+2")
        self.assertEqual(prepared.fill({"y": 3}), "{x}+3")
        self.assertEqual(prepared.fill({"x": 4, "y": 5}), "4+5")


class ChunkTests(unittest.TestCase):
    def test_every_two_way_and_three_way_split(self):
        template = "a{key}{{ke}y}{toolong}{k"
        replacements = {"key": "V", "ke": 2}
        expected = "aV{2y}{toolong}{k"
        size = len(template)
        for i in range(size + 1):
            for j in range(i, size + 1):
                chunks = [template[:i], template[i:j], template[j:]]
                joined = "".join(replace_in_chunks(chunks, replacements))
                self.assertEqual(joined, expected, chunks)

    def test_output_starts_before_input_ends(self):
        read = []

        def source():
            for chunk in ["head {a} ", "middle", "tail"]:
                read.append(chunk)
                yield chunk

        stream = replace_in_chunks(source(), {"a": 1})
        self.assertEqual(next(stream), "head 1 ")
        self.assertEqual(len(read), 1)

    def test_an_overlong_candidate_is_released(self):
        def source():
            yield "{"
            yield "xxxx"
            raise AssertionError("the held text should already be out")

        self.assertEqual(next(replace_in_chunks(source(), {"abc": 1})), "{xxxx")

    def test_no_chunks_and_empty_chunks(self):
        self.assertEqual(list(replace_in_chunks([], {"a": 1})), [])
        self.assertEqual(list(replace_in_chunks(["", ""], {"a": 1})), [])


class NestedTests(unittest.TestCase):
    def test_nested_values(self):
        values = {"url": "{host}:{port}", "host": "{name}.com", "name": "ex", "port": 80}
        self.assertEqual(expand_nested("go {url}", values), "go ex.com:80")

    def test_shared_dependency_is_not_a_cycle(self):
        values = {"a": "{b}{c}", "b": "{c}", "c": "z"}
        self.assertEqual(expand_nested("{a}{b}{a}", values), "zzzzz")

    def test_unknown_marker_and_joined_braces_stay(self):
        self.assertEqual(expand_nested("{a}", {"a": "{nope}"}), "{nope}")
        self.assertEqual(expand_nested("{o}b}", {"o": "{", "b": "no"}), "{b}")

    def test_cycles(self):
        for values in ({"a": "{a}"}, {"a": "{b}", "b": "x{c}", "c": "{a}"}):
            with self.subTest(values=values):
                with self.assertRaises(ValueError):
                    expand_nested("{a}", values)

    def test_cycle_that_is_never_reached(self):
        self.assertEqual(expand_nested("{c}", {"a": "{a}", "c": 1}), "1")

    def test_long_chain(self):
        values = {f"k{i}": "{k%d}" % (i + 1) for i in range(20_000)}
        values["k20000"] = "end"
        self.assertEqual(expand_nested("{k0}", values), "end")

    def test_length_limit_is_inclusive(self):
        self.assertEqual(expand_nested("ab{c}", {"c": "de"}, max_length=4), "abde")
        with self.assertRaises(ValueError):
            expand_nested("ab{c}", {"c": "de"}, max_length=3)
        with self.assertRaises(ValueError):
            expand_nested("{c}", {"c": "abcd"}, max_length=3)
        self.assertEqual(expand_nested("{nope}", {}, max_length=6), "{nope}")
        with self.assertRaises(ValueError):
            expand_nested("{nope}", {}, max_length=5)

    def test_doubling_values_are_stopped(self):
        values = {f"k{i}": "{k%d}{k%d}" % (i + 1, i + 1) for i in range(60)}
        values["k60"] = "x"
        with self.assertRaises(ValueError):
            expand_nested("{k0}", values)

    def test_random_against_recursion(self):
        rng = random.Random(11)
        keys = ["a", "b", "c", "d"]
        parts = ["x", "{a}", "{b}", "{c}", "{d}", "{e}"]

        def text():
            return "".join(rng.choice(parts) for _ in range(rng.randrange(3)))

        for _ in range(1500):
            values = {k: text() for k in rng.sample(keys, rng.randrange(5))}
            template = text()
            try:
                expected = brute_nested(template, values)
            except ValueError:
                with self.assertRaises(ValueError):
                    expand_nested(template, values)
            else:
                self.assertEqual(expand_nested(template, values), expected)


class AdversarialTests(unittest.TestCase):
    def test_unusual_keys_and_look_alike_braces(self):
        replacements = {"\u0665": "five", "a\nb": "line", "a": "no"}
        template = "{\u0665}{5}{a\nb}\uff5ba\uff5d"
        for answer in all_answers(template, replacements):
            self.assertEqual(answer, "five{5}line\uff5ba\uff5d")

    def test_longest_key_survives_one_character_chunks(self):
        for key in ("k", "key", "k" * 50):
            template = "{" + key + "}{" + key + "x}"
            joined = "".join(replace_in_chunks(iter(template), {key: 1}))
            self.assertEqual(joined, "1{" + key + "x}")

    def test_repeated_dependency_and_late_cycle(self):
        self.assertEqual(expand_nested("{a}", {"a": "{b}{b}{c}{b}", "b": "{c}", "c": "z"}), "zzzz")
        with self.assertRaises(ValueError):
            expand_nested("{a}", {"a": "{b}{c}", "b": "{c}", "c": "{b}"})


if __name__ == "__main__":
    unittest.main()
