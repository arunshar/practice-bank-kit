import itertools
import math
import random
import unittest

from solution import (
    beam_search,
    beam_search_normalized,
    beam_search_with_probability,
    call_once_per_prefix,
    greedy_decode,
    greedy_decode_with_probability,
)

INF = math.inf


def logs(*probs):
    return [math.log(p) if p > 0 else -INF for p in probs]


def model(table, default):
    """Turn {prefix tuple: row} into a scorer, with a default row."""
    return lambda prefix: list(table.get(tuple(prefix), default))


def log_model(table, default):
    return model({key: logs(*row) for key, row in table.items()}, logs(*default))


# Token 0 is the end token in the three example tables of question.md.
TRAP_PROBS = {(): (0, 0.6, 0.4), (1,): (0.4, 0.3, 0.3), (2,): (0.9, 0.05, 0.05)}
TRAP = log_model(TRAP_PROBS, (1, 0, 0))
DROP = log_model({(): (0.3, 0.7, 0), (1,): (0.1, 0.45, 0.45)}, (1, 0, 0))
SHORT = log_model({(): (0.5, 0.5), (1,): (0.9, 0.1)}, (1, 0))


def random_model(rng, vocab):
    """Rows use exact binary fractions from a small set, so ties are common."""
    memo = {}

    def score(prefix):
        key = tuple(prefix)
        if key not in memo:
            memo[key] = [
                rng.choice([0.0, -0.5, -0.5, -1.0, -2.0, -INF]) for _ in range(vocab)
            ]
        return memo[key]

    return score


def order(item):
    return (-item[1], item[0])


def reference_beam(score, end, width, max_length, alpha=0.0, prompt=()):
    """Full sort of full token tuples. Entries are (tokens, score, total)."""
    pool = [((), 0.0, 0.0)]
    for _ in range(max_length):
        grown = []
        for tokens, old_score, total in pool:
            if tokens and tokens[-1] == end:
                grown.append((tokens, old_score, total))
                continue
            for token, value in enumerate(score(list(prompt) + list(tokens))):
                if value != -INF:
                    longer = tokens + (token,)
                    new = total + value
                    grown.append((longer, new / len(longer) ** alpha, new))
        pool = sorted(grown, key=order)[:width]
    return pool


def every_sequence(score, end, vocab, max_length):
    """All possible results of an uncut search, ranked."""
    others = [t for t in range(vocab) if t != end]
    bodies = [
        body + (end,)
        for length in range(max_length)
        for body in itertools.product(others, repeat=length)
    ]
    bodies += list(itertools.product(others, repeat=max_length))
    found = []
    for tokens in bodies:
        total = sum(score(tokens[:i])[t] for i, t in enumerate(tokens))
        if total != -INF:
            found.append((tokens, total))
    return sorted(found, key=order)


def rows(beams):
    return [(b.tokens, b.score, b.log_prob) for b in beams]


class Examples(unittest.TestCase):
    def test_greedy(self):
        self.assertEqual(greedy_decode(TRAP, 0, 2), [1, 0])
        self.assertEqual(greedy_decode(TRAP, 0, 1), [1])

    def check(self, beams, expected):
        self.assertEqual(
            [(b.tokens, b.finished) for b in beams], [(t, f) for t, _, f in expected]
        )
        for beam, (_, probability, _) in zip(beams, expected):
            self.assertAlmostEqual(math.exp(beam.log_prob), probability)
            self.assertEqual(beam.score, beam.log_prob)

    def test_beam_widths(self):
        self.check(beam_search(TRAP, 0, 1, 2), [((1, 0), 0.24, True)])
        self.check(
            beam_search(TRAP, 0, 2, 2), [((2, 0), 0.36, True), ((1, 0), 0.24, True)]
        )
        self.check(
            beam_search(TRAP, 0, 2, 1), [((1,), 0.6, False), ((2,), 0.4, False)]
        )

    def test_finished_beam_can_lose_its_place(self):
        self.check(
            beam_search(DROP, 0, 2, 1), [((1,), 0.7, False), ((0,), 0.3, True)]
        )
        self.check(
            beam_search(DROP, 0, 2, 2),
            [((1, 1), 0.315, False), ((1, 2), 0.315, False)],
        )

    def test_normalized(self):
        self.assertEqual([b.tokens for b in beam_search(SHORT, 0, 2, 2)], [(0,), (1, 0)])
        got = beam_search_normalized(SHORT, 0, 2, 2, 1.0)
        self.assertEqual([b.tokens for b in got], [(1, 0), (0,)])
        self.assertAlmostEqual(got[0].log_prob, math.log(0.45))
        self.assertAlmostEqual(got[0].score, math.log(0.45) / 2)
        default = beam_search_normalized(SHORT, 0, 2, 2)
        self.assertEqual(default, beam_search_normalized(SHORT, 0, 2, 2, 0.7))

    def test_with_probability(self):
        probs = model(TRAP_PROBS, (1, 0, 0))
        got = greedy_decode_with_probability(probs, 0, 2)
        self.assertEqual((got.tokens, got.finished), ((1, 0), True))
        self.assertAlmostEqual(got.probability, 0.24)
        self.assertAlmostEqual(got.log_prob, math.log(0.24))
        got = beam_search_with_probability(probs, 0, 2, 2)
        self.assertEqual([s.tokens for s in got], [(2, 0), (1, 0)])
        self.assertAlmostEqual(got[0].probability, 0.36)
        self.assertAlmostEqual(got[1].probability, 0.24)


class EdgeCases(unittest.TestCase):
    def test_dead_ends(self):
        dead = lambda prefix: [-INF, -INF]
        self.assertEqual(greedy_decode(dead, 0, 4), [])
        self.assertEqual(beam_search(dead, 0, 3, 4), [])
        late = model({(): [-INF, -1.0]}, [-INF, -INF])
        self.assertEqual(greedy_decode(late, 0, 4), [1])
        self.assertEqual(beam_search(late, 0, 3, 4), [])
        # Only the finished beam survives when the live one dies.
        half = model({(): [-2.0, -1.0]}, [-INF, -INF])
        self.assertEqual([b.tokens for b in beam_search(half, 0, 3, 4)], [(0,)])

    def test_end_token_on_last_allowed_position(self):
        chain = model({(1, 1): [0.0, -INF]}, [-INF, 0.0])
        self.assertEqual(greedy_decode(chain, 0, 3), [1, 1, 0])
        self.assertTrue(beam_search(chain, 0, 1, 3)[0].finished)
        self.assertEqual(greedy_decode(chain, 0, 2), [1, 1])
        self.assertFalse(beam_search(chain, 0, 1, 2)[0].finished)

    def test_ties_prefer_smaller_ids(self):
        flat = lambda prefix: [-1.0, -1.0, -1.0]
        self.assertEqual(greedy_decode(flat, 2, 1), [0])
        self.assertEqual([b.tokens for b in beam_search(flat, 2, 2, 1)], [(0,), (1,)])
        # The end token is 1. The finished (1,) ties with (0, 0), (0, 1), (2, 0).
        m = model({(): [-1.0, -1.0, -1.0]}, [0.0, 0.0, -INF])
        self.assertEqual(
            [b.tokens for b in beam_search(m, 1, 3, 2)], [(0, 0), (0, 1), (1,)]
        )

    def test_width_above_number_of_candidates(self):
        got = beam_search(lambda p: [-1.0, -1.0], 0, 100, 2)
        self.assertEqual([b.tokens for b in got], [(0,), (1, 0), (1, 1)])

    def test_one_token_vocabulary(self):
        self.assertEqual(greedy_decode(lambda p: [0.0], 0, 5), [0])
        self.assertEqual(rows(beam_search(lambda p: [0.0], 0, 5, 5)), [((0,), 0.0, 0.0)])

    def test_prompt_is_passed_but_not_returned(self):
        seen = []

        def m(prefix):
            self.assertIsInstance(prefix, list)
            seen.append(tuple(prefix))
            return [0.0, -INF, -INF] if prefix == [2, 0, 1] else [-INF, 0.0, -INF]

        prompt = [2, 0]  # it even ends in the end token
        self.assertEqual(greedy_decode(m, 0, 5, prompt), [1, 0])
        self.assertEqual(beam_search(m, 0, 2, 5, prompt)[0].tokens, (1, 0))
        self.assertEqual(seen, [(2, 0), (2, 0, 1)] * 2)
        self.assertEqual(prompt, [2, 0])

    def test_scorer_may_change_the_list_it_receives(self):
        def m(prefix):
            row = [0.0, -INF] if len(prefix) == 2 else [-INF, 0.0]
            prefix.append(99)
            return row

        self.assertEqual(greedy_decode(m, 0, 5), [1, 1, 0])
        self.assertEqual(beam_search(m, 0, 2, 5)[0].tokens, (1, 1, 0))

    def test_stops_when_every_beam_has_finished(self):
        calls = []

        def m(prefix):
            calls.append(tuple(prefix))
            return [-0.5, -1.0]

        got = beam_search(m, 0, 2, 10**9)
        self.assertEqual([b.tokens for b in got], [(0,), (1, 0)])
        self.assertEqual(calls, [(), (1,)])

    def test_no_prefix_is_scored_twice(self):
        rng = random.Random(3)
        m, calls = random_model(rng, 4), []

        def counted(prefix):
            calls.append(tuple(prefix))
            return m(prefix)

        beam_search(counted, 0, 5, 6)
        self.assertEqual(len(calls), len(set(calls)))
        self.assertLessEqual(len(calls), 1 + 5 * 5)

    def test_long_sequence(self):
        m = lambda prefix: [0.0, -INF] if len(prefix) == 2999 else [-INF, 0.0]
        self.assertEqual(len(beam_search(m, 0, 2, 5000)[0].tokens), 3000)
        self.assertEqual(len(greedy_decode(m, 0, 5000)), 3000)

    def test_many_small_probabilities_do_not_underflow(self):
        got = beam_search(lambda p: [-20.0, -10.0], 0, 1, 200)
        self.assertEqual((got[0].log_prob, got[0].finished), (-2000.0, False))
        # Raw products of both beams would be 0.0, but the order is still right.
        probs = lambda p: [0.0, 2e-10, 1e-10]
        got = beam_search_with_probability(probs, 0, 2, 100)
        self.assertEqual([s.probability for s in got], [0.0, 0.0])
        self.assertEqual(got[0].tokens, (1,) * 100)
        self.assertGreater(got[0].log_prob, got[1].log_prob)

    def test_call_once_per_prefix(self):
        calls = []

        def m(prefix):
            calls.append(tuple(prefix))
            return TRAP(prefix)

        once = call_once_per_prefix(m)
        self.assertEqual(greedy_decode(once, 0, 2), [1, 0])
        self.assertEqual(beam_search(once, 0, 2, 2), beam_search(TRAP, 0, 2, 2))
        self.assertEqual(sorted(calls), [(), (1,), (2,)])
        once([])[0] = 5.0
        self.assertEqual(list(once([])), TRAP([]))


class Validation(unittest.TestCase):
    def bad(self, function, *args):
        with self.assertRaises(ValueError):
            function(*args)

    def test_parameters(self):
        for value in (0, -1, 1.5, True, None):
            self.bad(greedy_decode, TRAP, 0, value)
            self.bad(beam_search, TRAP, 0, value, 2)
            self.bad(beam_search, TRAP, 0, 2, value)
        for end in (-1, 3, True, 0.0, None):
            self.bad(greedy_decode, TRAP, end, 2)
            self.bad(beam_search, TRAP, end, 2, 2)
        for prompt in ([-1], [3], [True], [1.0]):
            self.bad(greedy_decode, TRAP, 0, 2, prompt)
            self.bad(beam_search, TRAP, 0, 2, 2, prompt)
        for alpha in (-0.1, 1.1, math.nan, "1", None, True):
            self.bad(beam_search_normalized, TRAP, 0, 2, 2, alpha)

    def test_rows(self):
        scorers = [
            lambda p: [],
            lambda p: [0.1, -1.0],
            lambda p: [math.nan, -1.0],
            model({(): [-2.0, -1.0]}, [-1.0]),
        ]
        for scorer in scorers:
            self.bad(greedy_decode, scorer, 0, 2)
            self.bad(beam_search, scorer, 0, 2, 2)

    def test_probabilities(self):
        for row in ([-0.1, 1.0], [1.1, 0.0], [math.nan, 0.5]):
            self.bad(greedy_decode_with_probability, lambda p: row, 0, 2)
            self.bad(beam_search_with_probability, lambda p: row, 0, 2, 2)


class Randomized(unittest.TestCase):
    def test_against_reference_beam(self):
        rng = random.Random(8)
        for _ in range(3000):
            vocab, width = rng.randint(1, 4), rng.randint(1, 5)
            length, end = rng.randint(1, 5), rng.randrange(vocab)
            alpha = rng.choice([0.5, 0.7, 1.0])
            prompt = [rng.randrange(vocab) for _ in range(rng.randint(0, 2))]
            m = random_model(rng, vocab)
            got = beam_search(m, end, width, length, prompt)
            self.assertEqual(rows(got), reference_beam(m, end, width, length, 0.0, prompt))
            for beam in got:
                self.assertEqual(beam.finished, beam.tokens[-1] == end)
            got = beam_search_normalized(m, end, width, length, alpha, prompt)
            self.assertEqual(rows(got), reference_beam(m, end, width, length, alpha, prompt))

            one = beam_search(m, end, 1, length, prompt)
            if one:  # width 1 is greedy decoding, apart from dead ends
                self.assertEqual(list(one[0].tokens), greedy_decode(m, end, length, prompt))

    def test_uncut_search_finds_every_sequence(self):
        rng = random.Random(9)
        for _ in range(400):
            vocab, length = rng.randint(1, 3), rng.randint(1, 5)
            end = rng.randrange(vocab)
            m = random_model(rng, vocab)
            got = beam_search(m, end, vocab ** length, length)
            want = every_sequence(m, end, vocab, length)
            self.assertEqual([(b.tokens, b.score) for b in got], want)


class Adversarial(unittest.TestCase):
    def test_finished_beam_loses_a_tie_at_the_cut(self):
        # The end token is 1. Finished (1,) and live (0, 0) both score -1.0.
        m = model({(): [-1.0, -1.0]}, [0.0, -INF])
        got = beam_search(m, 1, 1, 2)
        self.assertEqual(rows(got), [((0, 0), -1.0, -1.0)])
        self.assertFalse(got[0].finished)

    def test_order_changes_after_the_pool_is_cut(self):
        # The second beam overtakes the first one, and children must keep
        # the right parent when the parents are not stored in score order.
        m = model(
            {(): [-INF, -3.0, -1.0], (1,): [0.0, -INF, -INF], (2,): [-4.0, -INF, -5.0]},
            [-INF, -INF, -INF],
        )
        self.assertEqual(
            rows(beam_search(m, 0, 2, 2)), [((1, 0), -3.0, -3.0), ((2, 0), -5.0, -5.0)]
        )

    def test_normalized_order_can_reverse_the_raw_order(self):
        # Raw totals are -1.0 for (0,) and -1.5 for (1, 0). The means are
        # -1.0 and -0.75, so the two rankings disagree.
        m = model({(): [-1.0, -1.0], (1,): [-0.5, -INF]}, [-INF, -INF])
        self.assertEqual(beam_search(m, 0, 2, 2)[0].tokens, (0,))
        got = beam_search_normalized(m, 0, 2, 2, 1.0)
        self.assertEqual(rows(got), [((1, 0), -0.75, -1.5), ((0,), -1.0, -1.0)])


if __name__ == "__main__":
    unittest.main()
