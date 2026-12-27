import itertools
import math
import random
import unittest

from solution import (
    beam_search,
    beam_search_batched,
    beam_search_normalized,
    beam_search_top_n,
)

INF = math.inf


def logs(*probs):
    return [math.log(p) if p > 0 else -INF for p in probs]


def model(table, default):
    """Turn {prefix: row} into a scorer, with a default row."""
    return lambda prefix: table.get(tuple(prefix), default)


# Token 0 is the end token in every example.
TRAP = model(
    {(): logs(0, 0.6, 0.4), (1,): logs(0.4, 0.3, 0.3), (2,): logs(0.9, 0.05, 0.05)},
    logs(1, 0, 0),
)
SHORT = model({(): logs(0.5, 0.5), (1,): logs(0.9, 0.1)}, logs(1, 0))


def random_model(rng, vocab):
    """Rows use exact binary fractions from a small set, so ties are common."""
    memo = {}

    def score(prefix):
        prefix = tuple(prefix)
        if prefix not in memo:
            memo[prefix] = [
                rng.choice([0.0, -0.5, -0.5, -1.0, -2.0, -INF]) for _ in range(vocab)
            ]
        return memo[prefix]

    return score


def order(item):
    return (-item[1], item[0])


def reference_beam(score, end, width, max_length, alpha=0.0, prompt=()):
    """Full sort at every step and no early stop. Returns both ranked lists."""
    live, done = [((), 0.0)], []
    for _ in range(max_length):
        grown = []
        for tokens, total in live:
            for token, value in enumerate(score(tuple(prompt) + tokens)):
                if value != -INF:
                    grown.append((tokens + (token,), total + value))
        grown.sort(key=order)
        grown = grown[:width]
        done += [g for g in grown if g[0][-1] == end]
        live = [g for g in grown if g[0][-1] != end]

    def ranked(items):
        return sorted(((t, s / len(t) ** alpha) for t, s in items), key=order)

    return ranked(done), ranked(live)


def exhaustive(score, end, vocab, max_length):
    """Best finished sequence over every possible sequence, or None."""
    others = [t for t in range(vocab) if t != end]
    found = []
    for length in range(max_length):
        for body in itertools.product(others, repeat=length):
            tokens, total = body + (end,), 0.0
            for i, token in enumerate(tokens):
                total += score(tokens[:i])[token]
            if total != -INF:
                found.append((tokens, total))
    return min(found, key=order) if found else None


def pair(hyp):
    return None if hyp is None else (hyp.tokens, hyp.score)


class Examples(unittest.TestCase):
    def test_width_one_takes_the_trap(self):
        got = beam_search(TRAP, 0, 1, 2)
        self.assertEqual((got.tokens, got.finished), ((1, 0), True))
        self.assertAlmostEqual(math.exp(got.log_prob), 0.24)
        self.assertEqual(got.score, got.log_prob)

    def test_width_two_avoids_the_trap(self):
        got = beam_search(TRAP, 0, 2, 2)
        self.assertEqual((got.tokens, got.finished), ((2, 0), True))
        self.assertAlmostEqual(math.exp(got.log_prob), 0.36)

    def test_length_limit_returns_unfinished(self):
        got = beam_search(TRAP, 0, 2, 1)
        self.assertEqual((got.tokens, got.finished), ((1,), False))
        self.assertAlmostEqual(math.exp(got.log_prob), 0.6)

    def test_normalized(self):
        self.assertEqual(beam_search(SHORT, 0, 2, 3).tokens, (0,))
        got = beam_search_normalized(SHORT, 0, 2, 3, 1.0)
        self.assertEqual(got.tokens, (1, 0))
        self.assertAlmostEqual(got.log_prob, math.log(0.45))
        self.assertAlmostEqual(got.score, math.log(0.45) / 2)

    def test_top_n(self):
        self.assertEqual(
            [h.tokens for h in beam_search_top_n(TRAP, 0, 2, 2, 2)], [(2, 0), (1, 0)]
        )
        self.assertEqual(len(beam_search_top_n(TRAP, 0, 2, 2, 5)), 2)
        self.assertEqual(beam_search_top_n(TRAP, 0, 2, 1, 3), [])


class EdgeCases(unittest.TestCase):
    def test_dead_end_returns_none(self):
        dead = lambda prefix: [-INF, -INF]
        self.assertIsNone(beam_search(dead, 0, 3, 4))
        self.assertIsNone(beam_search_batched(lambda ps: [[-INF, -INF]] * len(ps), 0, 3, 4))
        self.assertEqual(beam_search_top_n(dead, 0, 3, 4, 2), [])
        late = model({(): [-INF, 0.0]}, [-INF, -INF])
        self.assertIsNone(beam_search(late, 0, 3, 4))

    def test_end_token_on_last_allowed_position(self):
        chain = model({(1, 1): [0.0, -INF]}, [-INF, 0.0])
        self.assertEqual(beam_search(chain, 0, 1, 3).tokens, (1, 1, 0))
        self.assertFalse(beam_search(chain, 0, 1, 2).finished)

    def test_finished_wins_over_better_unfinished(self):
        m = lambda prefix: [-3.0, -0.5]
        got = beam_search(m, 0, 2, 1)
        self.assertEqual((got.tokens, got.finished), ((0,), True))

    def test_finished_entry_uses_a_slot(self):
        # Width 2 keeps (0,) and (1,), so (2,) is dropped although (2, 0) has
        # the best normalized score, -1.5 / 2.
        m = model({(): [-1.0, -1.0, -1.5], (1,): [-9.0, -9.0, -9.0]}, [0.0, -INF, -INF])
        self.assertEqual(beam_search_normalized(m, 0, 2, 2, 1.0).tokens, (0,))
        self.assertEqual(beam_search_normalized(m, 0, 3, 2, 1.0).tokens, (2, 0))

    def test_ties_prefer_smaller_ids(self):
        # The end token is 2, and all three sequences below have score -1.
        m = model({(): [-1.0, -1.0, -1.0], (0,): [-INF, -INF, 0.0], (1,): [-INF, -INF, 0.0]}, [-INF] * 3)
        self.assertEqual(beam_search(m, 2, 3, 2).tokens, (0, 2))
        # The cut keeps the smaller id when only one slot is free.
        self.assertEqual(beam_search(lambda p: [-1.0, -1.0, -1.0], 2, 1, 1).tokens, (0,))

    def test_prompt_is_passed_but_not_returned(self):
        seen = []

        def m(prefix):
            seen.append(prefix)
            return [0.0, -INF, -INF] if prefix == (2, 0, 1) else [-INF, 0.0, -INF]

        got = beam_search(m, 0, 2, 5, prompt=[2, 0])
        self.assertEqual(got.tokens, (1, 0))
        self.assertEqual(seen, [(2, 0), (2, 0, 1)])

    def test_stops_early(self):
        calls = []

        def m(prefix):
            calls.append(prefix)
            return [-0.5, -1.0]

        self.assertEqual(beam_search(m, 0, 2, 10**6).tokens, (0,))
        self.assertEqual(len(calls), 1)

    def test_equal_bound_does_not_stop_the_search(self):
        # The end token is 1. (1,) finishes with total -1, and the live (0,)
        # also has total -1. Its child (0, 1) ties and has the smaller tuple.
        m = model({(): [-1.0, -1.0]}, [-INF, 0.0])
        self.assertEqual(beam_search(m, 1, 2, 3).tokens, (0, 1))

    def test_normalized_bound_uses_the_full_length(self):
        # (0,) has score -1. The live total -2 looks worse, but four free
        # tokens later its score is -2 / 5.
        m = model({(): [-1.0, -2.0], (1, 1, 1, 1): [0.0, -INF]}, [-INF, 0.0])
        self.assertEqual(beam_search(m, 0, 2, 5).tokens, (0,))
        got = beam_search_normalized(m, 0, 2, 5, 1)
        self.assertEqual((got.tokens, got.score), ((1, 1, 1, 1, 0), -0.4))

    def test_long_sequence(self):
        m = lambda prefix: [0.0, -INF] if len(prefix) == 2999 else [-INF, 0.0]
        self.assertEqual(len(beam_search(m, 0, 2, 5000).tokens), 3000)

    def test_many_small_probabilities_do_not_underflow(self):
        got = beam_search(lambda p: [-20.0, -10.0], 0, 1, 200)
        self.assertEqual((got.log_prob, got.finished), (-2000.0, False))

    def test_batched_calls(self):
        sizes = []

        def batch(prefixes):
            self.assertIsInstance(prefixes, list)
            sizes.append(len(prefixes))
            return [TRAP(p) for p in prefixes]

        self.assertEqual(beam_search_batched(batch, 0, 2, 2), beam_search(TRAP, 0, 2, 2))
        self.assertEqual(sizes, [1, 2])


class Validation(unittest.TestCase):
    def bad(self, *args, scorer=TRAP, **kwargs):
        with self.assertRaises(ValueError):
            beam_search(scorer, *args, **kwargs)

    def test_parameters(self):
        for value in (0, -1, 1.5, True, None):
            self.bad(0, value, 2)
            self.bad(0, 2, value)
            with self.assertRaises(ValueError):
                beam_search_top_n(TRAP, 0, 2, 2, value)
        for end in (-1, 3, True, 0.0):
            self.bad(end, 2, 2)
        for prompt in ([-1], [3], [True], [1.0]):
            self.bad(0, 2, 2, prompt=prompt)
        for alpha in (-0.1, 1.1, math.nan, "1", None, True):
            with self.assertRaises(ValueError):
                beam_search_normalized(TRAP, 0, 2, 2, alpha)

    def test_rows(self):
        self.bad(0, 2, 2, scorer=lambda p: [])
        self.bad(0, 2, 2, scorer=lambda p: [0.1, -1.0])
        self.bad(0, 2, 2, scorer=lambda p: [math.nan, -1.0])
        self.bad(0, 2, 2, scorer=model({(): [-2.0, -1.0]}, [-1.0]))
        with self.assertRaises(ValueError):
            beam_search_batched(lambda ps: [], 0, 2, 2)


class Randomized(unittest.TestCase):
    def test_against_reference_beam(self):
        rng = random.Random(79)
        for _ in range(3000):
            vocab, width = rng.randint(1, 4), rng.randint(1, 5)
            length, end = rng.randint(1, 5), rng.randrange(vocab)
            alpha = rng.choice([0.0, 0.5, 1.0])
            prompt = [rng.randrange(vocab) for _ in range(rng.randint(0, 2))]
            m = random_model(rng, vocab)

            done, live = reference_beam(m, end, width, length, 0.0, prompt)
            want = (done or live or [None])[0]
            got = beam_search(m, end, width, length, prompt)
            self.assertEqual(pair(got), want)
            if got is not None:
                self.assertEqual(got.finished, bool(done))
            batch = lambda prefixes: [m(p) for p in prefixes]
            self.assertEqual(beam_search_batched(batch, end, width, length, prompt), got)
            n = rng.randint(1, 4)
            top = beam_search_top_n(m, end, width, length, n, prompt)
            self.assertEqual([pair(h) for h in top], done[:n])

            done, live = reference_beam(m, end, width, length, alpha, prompt)
            got = beam_search_normalized(m, end, width, length, alpha, prompt)
            self.assertEqual(pair(got), (done or live or [None])[0])

    def test_against_every_sequence(self):
        rng = random.Random(80)
        for _ in range(400):
            vocab, length = rng.randint(1, 3), rng.randint(1, 5)
            end = rng.randrange(vocab)
            m = random_model(rng, vocab)
            best = exhaustive(m, end, vocab, length)
            wide = beam_search(m, end, vocab ** length, length)
            if best is None:
                self.assertTrue(wide is None or not wide.finished)
            else:
                self.assertEqual(pair(wide), best)
                narrow = beam_search(m, end, 1, length)
                if narrow is not None and narrow.finished:
                    self.assertLessEqual(narrow.log_prob, best[1])


if __name__ == "__main__":
    unittest.main()
