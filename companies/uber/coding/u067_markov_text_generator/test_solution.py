import math
import random
import unittest
from collections import Counter

from solution import FallbackMarkovModel, MarkovModel

WORDS = "the cat sat on the mat the cat ran".split()


def trained(order, *sequences, cls=MarkovModel):
    model = cls(order)
    for sequence in sequences:
        model.train(sequence)
    return model


def scan_counts(sequences, state):
    """Brute force: look at every position of every sequence."""
    state, k, found = tuple(state), len(state), Counter()
    for seq in sequences:
        for i in range(k, len(seq)):
            if tuple(seq[i - k : i]) == state:
                found[seq[i]] += 1
    return dict(found)


def scan_fallback(sequences, order, context):
    context = tuple(context)
    for size in range(min(order, len(context)), -1, -1):
        found = scan_counts(sequences, context[len(context) - size :])
        if found:
            return found
    return {}


class CountTests(unittest.TestCase):
    def test_example_1_counts(self):
        model = trained(1, WORDS)
        self.assertEqual(model.next_counts(["the"]), {"cat": 2, "mat": 1})
        self.assertEqual(model.next_counts(["cat"]), {"sat": 1, "ran": 1})
        self.assertEqual(model.next_counts(["ran"]), {})

    def test_example_2_tickets(self):
        model = trained(1, WORDS)
        got = [model.token_for_ticket(["the"], t) for t in range(3)]
        self.assertEqual(got, ["cat", "cat", "mat"])

    def test_example_3_order_two_characters(self):
        model = trained(2, "abcabd")
        self.assertEqual(model.next_counts("ab"), {"c": 1, "d": 1})
        self.assertEqual(model.next_counts(("c", "a")), {"b": 1})
        self.assertEqual(model.next_counts("bd"), {})

    def test_unknown_state_is_empty_and_is_not_stored(self):
        model = trained(1, "ab")
        self.assertEqual(model.next_counts("z"), {})
        self.assertEqual(model.generate("z", 5, random.Random(1)), ["z"])

    def test_no_state_spans_two_sequences(self):
        model = trained(1, "ab", "cd")
        self.assertEqual(model.next_counts("b"), {})
        self.assertEqual(trained(2, "ab", "cd").next_counts("bc"), {})

    def test_training_adds_up_after_a_draw(self):
        model = trained(1, "ab")
        self.assertEqual(model.token_for_ticket("a", 0), "b")
        model.train("acac")
        self.assertEqual(model.next_counts("a"), {"b": 1, "c": 2})
        self.assertEqual(
            [model.token_for_ticket("a", t) for t in range(3)], ["b", "c", "c"]
        )
        model.train("ab")
        self.assertEqual(
            [model.token_for_ticket("a", t) for t in range(4)], ["b", "b", "c", "c"]
        )

    def test_one_pass_iterable(self):
        self.assertEqual(
            trained(1, (w for w in WORDS)).next_counts(["the"]), {"cat": 2, "mat": 1}
        )

    def test_short_sequences_add_no_follower(self):
        model = trained(2, "", "a", "ab")
        self.assertEqual(model.next_counts("ab"), {})
        self.assertEqual(trained(2, "abc").next_counts("ab"), {"c": 1})

    def test_result_is_a_copy(self):
        model = trained(1, "ab")
        model.next_counts("a")["b"] = 99
        self.assertEqual(model.next_counts("a"), {"b": 1})

    def test_multi_character_words_do_not_merge(self):
        model = trained(2, ["ab", "c", "x"], ["a", "bc", "y"])
        self.assertEqual(model.next_counts(["ab", "c"]), {"x": 1})
        self.assertEqual(model.next_counts(["a", "bc"]), {"y": 1})

    def test_tokens_are_compared_by_equality(self):
        # An Arabic digit one, the text "1" and the number 1 are three tokens.
        # The numbers 1 and 1.0 are equal, so they are one token.
        model = trained(1, ["\u0661", "a", "1", "b", 1, None, 1.0, None])
        self.assertEqual(model.next_counts(["\u0661"]), {"a": 1})
        self.assertEqual(model.next_counts(["1"]), {"b": 1})
        self.assertEqual(model.next_counts([1]), {None: 2})
        self.assertEqual(model.generate([1.0], 1), [1, None])

    def test_random_against_scan(self):
        rng = random.Random(67)
        for _ in range(300):
            order = rng.randint(1, 3)
            seqs = [
                [rng.choice("abc") for _ in range(rng.randint(0, 25))]
                for _ in range(rng.randint(1, 3))
            ]
            model = trained(order, *seqs)
            for _ in range(5):
                state = [rng.choice("abc") for _ in range(order)]
                want = scan_counts(seqs, state)
                self.assertEqual(model.next_counts(state), want)
                total = sum(want.values())
                owners = Counter(
                    model.token_for_ticket(state, t) for t in range(total)
                )
                self.assertEqual(dict(owners), want)
                with self.assertRaises(ValueError):
                    model.token_for_ticket(state, total)


class GenerateTests(unittest.TestCase):
    def test_example_4_dead_end_and_limit(self):
        model = trained(1, "abcd")
        self.assertEqual(model.generate("a", 10), list("abcd"))
        self.assertEqual(model.generate("a", 2), list("abc"))
        self.assertEqual(model.generate("a", 0), ["a"])

    def test_long_seed_uses_only_its_end(self):
        model = trained(2, "abcd")
        self.assertEqual(model.generate("zzab", 9), list("zzabcd"))

    def test_output_follows_training_and_repeats_with_the_seed(self):
        rng = random.Random(5)
        for order in (1, 2, 3):
            corpus = [rng.choice("abcd") for _ in range(120)]
            model = trained(order, corpus)
            out = model.generate(corpus[:order], 200, random.Random(9))
            self.assertEqual(out[:order], corpus[:order])
            for i in range(order, len(out)):
                self.assertIn(out[i], scan_counts([corpus], out[i - order : i]))
            if len(out) < order + 200:
                self.assertEqual(scan_counts([corpus], out[-order:]), {})
            again = model.generate(corpus[:order], 200, random.Random(9))
            self.assertEqual(out, again)

    def test_draws_follow_the_counts(self):
        # After x: a 6 times, b 3 times, c once. Each returns to x.
        model = trained(1, "xaxaxaxaxaxaxbxbxbxcx")
        out = model.generate("x", 40000, random.Random(3))
        share = Counter(out[1::2])
        for token, p in (("a", 0.6), ("b", 0.3), ("c", 0.1)):
            spread = math.sqrt(20000 * p * (1 - p))
            self.assertLess(abs(share[token] - 20000 * p), 6 * spread)

    def test_long_output_is_not_recursive(self):
        self.assertEqual(len(trained(1, "aba").generate("a", 50000)), 50001)

    def test_the_seed_is_not_changed(self):
        seed = ["a"]
        trained(1, "abc").generate(seed, 5)
        self.assertEqual(seed, ["a"])

    def test_untrained(self):
        self.assertEqual(MarkovModel(1).generate("a", 5), ["a"])


class TemperatureTests(unittest.TestCase):
    def test_example_5(self):
        model = trained(1, WORDS)
        for temperature, want in ((1, 2 / 3), (0.5, 0.8)):
            got = model.next_probabilities(["the"], temperature)
            self.assertAlmostEqual(got["cat"], want)
            self.assertAlmostEqual(got["mat"], 1 - want)
        self.assertEqual(model.next_probabilities(["ran"], 0.5), {})

    def test_extremes(self):
        model = trained(1, WORDS)
        cold = model.next_probabilities(["the"], 1e-300)
        self.assertEqual(cold, {"cat": 1.0, "mat": 0.0})
        hot = model.next_probabilities(["the"], 1e9)
        self.assertAlmostEqual(hot["cat"], 0.5)

    def test_cold_generation_takes_the_largest_count(self):
        model = trained(1, "xaxaxbx")
        out = model.generate("x", 100, random.Random(2), temperature=0.001)
        self.assertEqual(set(out), {"x", "a"})

    def test_tempered_draws(self):
        model = trained(1, "xaxaxbx")  # counts 2 and 1 become 4 and 1
        out = model.generate("x", 40000, random.Random(4), temperature=0.5)
        spread = math.sqrt(20000 * 0.8 * 0.2)
        self.assertLess(abs(out.count("a") - 16000), 6 * spread)


class PerplexityTests(unittest.TestCase):
    def test_example_6(self):
        model = trained(1, "abab")
        self.assertAlmostEqual(model.perplexity("aba"), 1 / math.sqrt(0.3))
        self.assertAlmostEqual(model.perplexity("aba", 0), 1.0)

    def test_unseen(self):
        model = trained(1, "abab")
        self.assertEqual(model.perplexity("aa", 0), math.inf)
        self.assertEqual(model.perplexity("za", 0), math.inf)
        # Unseen token after a: 1 / (2 + 3). Unseen state: 1 / 3.
        self.assertAlmostEqual(model.perplexity("az"), 5.0)
        self.assertAlmostEqual(model.perplexity("za"), 3.0)

    def test_long_input_does_not_underflow(self):
        rng = random.Random(8)
        text = [rng.choice("abcdefgh") for _ in range(20000)]
        value = trained(1, text).perplexity(text)
        self.assertTrue(7.5 < value < 8.5)


class FallbackTests(unittest.TestCase):
    def test_example_7(self):
        model = trained(2, "abc", cls=FallbackMarkovModel)
        self.assertEqual(model.next_counts("ab"), {"c": 1})
        self.assertEqual(model.next_counts("zb"), {"c": 1})
        self.assertEqual(model.next_counts("bc"), {"a": 1, "b": 1, "c": 1})
        self.assertEqual(model.next_counts(""), {"a": 1, "b": 1, "c": 1})

    def test_never_stops_early_once_trained(self):
        model = trained(2, "abc", cls=FallbackMarkovModel)
        out = model.generate("", 500, random.Random(1))
        self.assertEqual(len(out), 500)
        self.assertEqual(set(out), set("abc"))
        for i in range(2, 500):
            if out[i - 2 : i] == ["a", "b"]:
                self.assertEqual(out[i], "c")

    def test_training_after_a_draw_changes_later_draws(self):
        model = trained(1, "aa", cls=FallbackMarkovModel)
        self.assertEqual(model.generate("a", 3, random.Random(0)), list("aaaa"))
        model.train("ab" * 500)
        self.assertIn("b", model.generate("a", 30, random.Random(0)))

    def test_untrained(self):
        model = FallbackMarkovModel(2)
        self.assertEqual(model.next_counts("ab"), {})
        self.assertEqual(model.generate("ab", 5), ["a", "b"])

    def test_random_against_scan(self):
        rng = random.Random(76)
        for _ in range(300):
            order = rng.randint(1, 3)
            seqs = [
                [rng.choice("abcd") for _ in range(rng.randint(0, 12))]
                for _ in range(2)
            ]
            model = trained(order, *seqs, cls=FallbackMarkovModel)
            context = [rng.choice("abcd") for _ in range(rng.randint(0, 5))]
            self.assertEqual(
                model.next_counts(context), scan_fallback(seqs, order, context)
            )


class ValidationTests(unittest.TestCase):
    def test_bad_order(self):
        for cls in (MarkovModel, FallbackMarkovModel):
            for bad in (0, -1, 1.0, True, "1", None):
                with self.assertRaises(ValueError):
                    cls(bad)

    def test_bad_state_and_ticket(self):
        model = trained(2, "abc")
        for state in ("", "a", "abc"):
            with self.assertRaises(ValueError):
                model.next_counts(state)
            with self.assertRaises(ValueError):
                model.next_probabilities(state)
            with self.assertRaises(ValueError):
                model.token_for_ticket(state, 0)
        for ticket in (-1, 1, 0.0, True):
            with self.assertRaises(ValueError):
                model.token_for_ticket("ab", ticket)
        with self.assertRaises(ValueError):
            model.token_for_ticket("bc", 0)

    def test_bad_generate_arguments(self):
        model = trained(2, "abc")
        with self.assertRaises(ValueError):
            model.generate("a", 3)
        for bad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                model.generate("ab", bad)
            with self.assertRaises(ValueError):
                FallbackMarkovModel(1).generate("ab", bad)
        for bad in (0, -1, math.inf, math.nan, True, "1", 10**400):
            with self.assertRaises(ValueError):
                model.generate("ab", 1, temperature=bad)
            with self.assertRaises(ValueError):
                model.next_probabilities("ab", bad)

    def test_bad_perplexity_arguments(self):
        model = trained(2, "abc")
        for tokens in ("", "ab"):
            with self.assertRaises(ValueError):
                model.perplexity(tokens)
        for bad in (-0.1, math.inf, math.nan, True, 10**400):
            with self.assertRaises(ValueError):
                model.perplexity("abc", bad)


if __name__ == "__main__":
    unittest.main()
