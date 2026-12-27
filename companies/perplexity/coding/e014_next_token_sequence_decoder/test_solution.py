import itertools
import math
import random
import unittest

from solution import (
    beam_search,
    beam_search_normalized,
    beam_search_separate_finished,
    from_logits,
    from_probabilities,
)

INF = math.inf


def table_model(table):
    """Turn {prefix tuple: {token: value}} into a scorer that returns pairs."""
    return lambda sequence: list(table.get(tuple(sequence), {}).items())


def log_model(table):
    return table_model(
        {
            key: {t: math.log(p) if p > 0 else -INF for t, p in row.items()}
            for key, row in table.items()
        }
    )


# Token 0 is the stop token in the example tables of question.md.
TABLE_A = {
    (): {1: 0.6, 2: 0.4},
    (1,): {0: 0.4, 1: 0.3, 2: 0.3},
    (2,): {0: 0.9, 1: 0.05, 2: 0.05},
}
TABLE_B = {(): {0: 0.3, 1: 0.7}, (1,): {0: 0.1, 1: 0.45, 2: 0.45}}
TABLE_C = {(): {0: 0.5, 1: 0.5}, (1,): {0: 0.9, 1: 0.1}}
A, B, C = log_model(TABLE_A), log_model(TABLE_B), log_model(TABLE_C)


def random_model(rng, vocab):
    """Values are exact binary fractions from a small set, so ties are common.

    Pairs come in a random order, and some tokens are missing.
    """
    memo = {}

    def score(sequence):
        key = tuple(sequence)
        if key not in memo:
            tokens = [t for t in range(vocab) if rng.random() < 0.9]
            rng.shuffle(tokens)
            memo[key] = [
                (t, rng.choice([0.0, -0.5, -0.5, -1.0, -2.0, -INF])) for t in tokens
            ]
        return list(memo[key])

    return score


def order(item):
    return (-item[1], item[0])


def extensions(model, start, tokens, total):
    for token, value in model(list(start) + list(tokens)):
        if value != -INF:
            yield tokens + (token,), total + value


def reference_beam(model, start, width, limit, stop, alpha=0.0):
    """Full sort of full token tuples. Entries are (tokens, score, total)."""
    pool = [((), 0.0, 0.0)]
    for _ in range(limit):
        grown = []
        for tokens, score, total in pool:
            if tokens and tokens[-1] == stop:
                grown.append((tokens, score, total))
                continue
            for longer, new in extensions(model, start, tokens, total):
                grown.append((longer, new / len(longer) ** alpha, new))
        pool = sorted(grown, key=order)[:width]
    return pool


def reference_separate(model, start, width, limit, stop, count):
    """The same idea with a finished list and without an early stop."""
    live, done = [((), 0.0)], []
    for _ in range(limit):
        grown = [e for tokens, total in live for e in extensions(model, start, tokens, total)]
        kept = sorted(grown, key=order)[:width]
        done += [e for e in kept if e[0][-1] == stop]
        live = [e for e in kept if e[0][-1] != stop]
    return sorted(done or live, key=order)[:count]


def every_sequence(model, stop, vocab, limit):
    """All possible results of an uncut search, ranked."""
    others = [t for t in range(vocab) if t != stop]
    bodies = [
        body + (stop,)
        for length in range(limit)
        for body in itertools.product(others, repeat=length)
    ]
    bodies += list(itertools.product(others, repeat=limit))
    found = []
    for tokens in bodies:
        total = 0.0
        for i, token in enumerate(tokens):
            total += dict(model(list(tokens[:i]))).get(token, -INF)
        if total != -INF:
            found.append((tokens, total))
    return sorted(found, key=order)


def rows(result):
    return [(h.tokens, h.score, h.log_prob) for h in result]


def pairs(result):
    return [(h.tokens, h.log_prob) for h in result]


class Examples(unittest.TestCase):
    def check(self, result, expected):
        self.assertEqual(
            [(h.tokens, h.finished) for h in result], [(t, f) for t, _, f in expected]
        )
        for h, (_, probability, _) in zip(result, expected):
            self.assertAlmostEqual(math.exp(h.log_prob), probability)
            self.assertEqual(h.score, h.log_prob)

    def test_table_a(self):
        self.check(beam_search(A, [], 1, 2, 0), [((1, 0), 0.24, True)])
        self.check(
            beam_search(A, [], 2, 2, 0), [((2, 0), 0.36, True), ((1, 0), 0.24, True)]
        )
        self.check(beam_search(A, [], 2, 1, 0), [((1,), 0.6, False), ((2,), 0.4, False)])

    def test_table_b_finished_sequence_loses_its_place(self):
        self.check(beam_search(B, [], 2, 1, 0), [((1,), 0.7, False), ((0,), 0.3, True)])
        self.check(
            beam_search(B, [], 2, 2, 0),
            [((1, 1), 0.315, False), ((1, 2), 0.315, False)],
        )

    def test_separate_finished(self):
        self.check(
            beam_search_separate_finished(B, [], 2, 2, 0, 1), [((0,), 0.3, True)]
        )
        self.check(
            beam_search_separate_finished(A, [], 2, 2, 0, 5),
            [((2, 0), 0.36, True), ((1, 0), 0.24, True)],
        )
        self.check(
            beam_search_separate_finished(A, [], 2, 1, 0, 1), [((1,), 0.6, False)]
        )

    def test_normalized(self):
        plain = beam_search(C, [], 2, 2, 0)
        self.assertEqual([h.tokens for h in plain], [(0,), (1, 0)])
        got = beam_search_normalized(C, [], 2, 2, 0, 1.0)
        self.assertEqual([h.tokens for h in got], [(1, 0), (0,)])
        self.assertAlmostEqual(got[0].score, math.log(0.45) / 2)
        self.assertAlmostEqual(got[0].log_prob, math.log(0.45))


class Adapters(unittest.TestCase):
    def test_probabilities(self):
        model = from_probabilities(table_model(TABLE_A))
        self.assertEqual(
            pairs(beam_search(model, [], 2, 2, 0)), pairs(beam_search(A, [], 2, 2, 0))
        )
        self.assertEqual(from_probabilities(lambda s: [(4, 0.0), (7, 1.0)])([]), [(4, -INF), (7, 0.0)])

    def test_bad_probabilities(self):
        for p in (-0.1, 1.1, math.nan):
            with self.assertRaises(ValueError):
                from_probabilities(lambda s: [(0, p)])([])

    def test_logits(self):
        got = from_logits(lambda s: [0.0, math.log(3.0), -INF])([])
        self.assertEqual([t for t, _ in got], [0, 1, 2])
        self.assertAlmostEqual(got[0][1], math.log(0.25))
        self.assertAlmostEqual(got[1][1], math.log(0.75))
        self.assertEqual(got[2][1], -INF)

    def test_large_logits_do_not_overflow(self):
        for shift in (5000.0, -5000.0):
            got = from_logits(lambda s: [shift, shift])([])
            for _, value in got:
                self.assertAlmostEqual(value, math.log(0.5))

    def test_logits_with_no_possible_token(self):
        for row in ([], [-INF, -INF]):
            self.assertEqual(beam_search(from_logits(lambda s: row), [], 2, 3, 0), [])

    def test_bad_logits(self):
        for value in (INF, math.nan):
            with self.assertRaises(ValueError):
                from_logits(lambda s: [0.0, value])([])


class Edges(unittest.TestCase):
    def test_start_tokens_reach_the_model_and_stay_out_of_the_result(self):
        # The stop token 0 inside the start tokens is ordinary context.
        model = table_model({(5, 0): {1: -1.0}, (5, 0, 1): {0: -1.0}})
        self.assertEqual(pairs(beam_search(model, [5, 0], 2, 4, 0)), [((1, 0), -2.0)])
        self.assertEqual(
            pairs(beam_search_separate_finished(model, [5, 0], 2, 4, 0, 1)),
            [((1, 0), -2.0)],
        )

    def test_start_tokens_are_not_changed(self):
        start = [5]

        def model(sequence):
            sequence.append(9)  # a careless model edits its argument
            return [(1, -1.0)]

        self.assertEqual(beam_search(model, start, 1, 3, 0)[0].tokens, (1, 1, 1))
        self.assertEqual(start, [5])

    def test_stop_token_as_the_last_allowed_token(self):
        model = table_model({(): {1: 0.0}, (1,): {0: 0.0}})
        for got in (
            beam_search(model, [], 1, 2, 0),
            beam_search_separate_finished(model, [], 1, 2, 0, 1),
        ):
            self.assertEqual([(h.tokens, h.finished) for h in got], [((1, 0), True)])

    def test_dead_ends(self):
        dead = table_model({(): {1: -1.0, 2: -3.0}, (1,): {1: -INF}, (2,): {0: -1.0}})
        self.assertEqual(pairs(beam_search(dead, [], 2, 3, 0)), [((2, 0), -4.0)])
        for model in (lambda s: [], lambda s: [(1, -INF)]):
            self.assertEqual(beam_search(model, [], 3, 3, 0), [])
            self.assertEqual(beam_search_separate_finished(model, [], 3, 3, 0, 2), [])

    def test_ties_take_the_smaller_tuple(self):
        model = lambda s: [(3, -1.0), (1, -1.0), (2, -1.0)]
        self.assertEqual(
            [h.tokens for h in beam_search(model, [], 2, 2, 0)], [(1, 1), (1, 2)]
        )

    def test_finished_sequence_in_a_tie_at_the_cut(self):
        # Stop is 1. Finished (1,) and live (0, 0) both score -1.0.
        model = table_model({(): {0: -1.0, 1: -1.0}, (0,): {0: 0.0}})
        got = beam_search(model, [], 1, 2, 1)
        self.assertEqual([(h.tokens, h.finished) for h in got], [((0, 0), False)])
        # With stop 0 the finished (0,) is the smaller tuple, so it stays.
        model = table_model({(): {0: -1.0, 1: -1.0}, (1,): {1: 0.0}})
        got = beam_search(model, [], 1, 2, 0)
        self.assertEqual([(h.tokens, h.finished) for h in got], [((0,), True)])

    def test_separate_version_keeps_searching_on_a_tie(self):
        # Stop is 1. (1,) finishes at -1.0, and (0, 1) reaches -1.0 later.
        model = table_model({(): {0: -1.0, 1: -1.0}, (0,): {1: 0.0}})
        got = beam_search_separate_finished(model, [], 2, 3, 1, 1)
        self.assertEqual(pairs(got), [((0, 1), -1.0)])

    def test_both_stop_as_soon_as_the_answer_is_certain(self):
        calls = []

        def model(sequence):
            calls.append(tuple(sequence))
            return [(0, -1.0), (1, -2.0)]

        beam_search(model, [], 1, 1000, 0)
        self.assertEqual(calls, [()])
        calls.clear()
        beam_search_separate_finished(model, [], 2, 1000, 0, 1)
        self.assertEqual(calls, [()])

    def test_one_call_per_prefix(self):
        calls = []

        def model(sequence):
            calls.append(tuple(sequence))
            return [(0, -3.0), (1, -1.0), (2, -1.0)]

        beam_search(model, [], 3, 5, 0)
        self.assertEqual(len(calls), len(set(calls)))
        self.assertLessEqual(len(calls), 1 + 3 * 4)

    def test_pairs_may_come_from_a_generator(self):
        model = lambda s: ((t, -float(t)) for t in (2, 1))
        self.assertEqual(pairs(beam_search(model, [], 1, 2, 0)), [((1, 1), -2.0)])

    def test_long_output(self):
        got = beam_search(lambda s: [(1, -1.0), (2, -2.0)], [], 2, 1500, 0)
        self.assertEqual(got[0].tokens, (1,) * 1500)
        self.assertEqual(got[0].log_prob, -1500.0)


class Validation(unittest.TestCase):
    def bad(self, function, *args):
        with self.assertRaises(ValueError):
            function(*args)

    def test_parameters(self):
        for value in (0, -1, 1.5, True, None):
            self.bad(beam_search, A, [], value, 2, 0)
            self.bad(beam_search, A, [], 2, value, 0)
            self.bad(beam_search_separate_finished, A, [], value, 2, 0, 1)
            self.bad(beam_search_separate_finished, A, [], 2, value, 0, 1)
            self.bad(beam_search_separate_finished, A, [], 2, 2, 0, value)
        for token in (-1, True, 0.0, None):
            self.bad(beam_search, A, [], 2, 2, token)
            self.bad(beam_search, A, [token], 2, 2, 0)
            self.bad(beam_search_separate_finished, A, [token], 2, 2, 0, 1)
        for alpha in (-0.1, 1.1, math.nan, "1", None, True):
            self.bad(beam_search_normalized, A, [], 2, 2, 0, alpha)

    def test_model_output(self):
        for row in (
            [(-1, -1.0)],
            [(True, -1.0)],
            [(1.0, -1.0)],
            [(1, 0.1)],
            [(1, math.nan)],
            [(1, -1.0), (1, -2.0)],
        ):
            self.bad(beam_search, lambda s: row, [], 2, 2, 0)
            self.bad(beam_search_separate_finished, lambda s: row, [], 2, 2, 0, 1)


class Randomized(unittest.TestCase):
    def test_against_reference(self):
        rng = random.Random(14)
        for _ in range(3000):
            vocab, width = rng.randint(1, 4), rng.randint(1, 5)
            limit, stop = rng.randint(1, 5), rng.randrange(vocab)
            alpha, count = rng.choice([0.5, 0.7, 1.0]), rng.randint(1, 4)
            start = [rng.randrange(vocab) for _ in range(rng.randint(0, 2))]
            model = random_model(rng, vocab)
            args = (model, start, width, limit, stop)
            got = beam_search(*args)
            self.assertEqual(rows(got), reference_beam(*args))
            for h in got:
                self.assertEqual(h.finished, h.tokens[-1] == stop)
            self.assertEqual(
                rows(beam_search_normalized(*args, alpha)), reference_beam(*args, alpha)
            )
            got = beam_search_separate_finished(*args, count)
            self.assertEqual(pairs(got), reference_separate(*args, count))
            for h in got:
                self.assertEqual(h.finished, h.tokens[-1] == stop)

    def test_uncut_search_finds_every_sequence(self):
        rng = random.Random(15)
        for _ in range(300):
            vocab, limit = rng.randint(1, 3), rng.randint(1, 5)
            stop = rng.randrange(vocab)
            model = random_model(rng, vocab)
            got = beam_search(model, [], vocab ** limit, limit, stop)
            self.assertEqual(pairs(got), every_sequence(model, stop, vocab, limit))


class Adversarial(unittest.TestCase):
    def test_one_parent_may_fill_the_whole_beam(self):
        model = table_model(
            {(): {1: -1.0, 2: -9.0}, (1,): {1: -1.0, 2: -1.5, 3: -2.0}, (2,): {1: 0.0}}
        )
        got = beam_search(model, [], 3, 2, 0)
        self.assertEqual([h.tokens for h in got], [(1, 1), (1, 2), (1, 3)])

    def test_raw_total_survives_several_normalized_steps(self):
        model = lambda s: [(1, -1.0)] if len(s) < 4 else [(0, -1.0)]
        got = beam_search_normalized(model, [], 1, 9, 0, 1)
        self.assertEqual(rows(got), [((1, 1, 1, 1, 0), -1.0, -5.0)])

    def test_finished_score_keeps_its_own_length(self):
        # (0,) scores -3 / 1. If it were divided again, it would rank first.
        model = table_model({(): {0: -3.0, 1: -1.0}, (1,): {1: -1.0}, (1, 1): {1: -4.0}})
        got = beam_search_normalized(model, [], 2, 3, 0, 1.0)
        self.assertEqual(rows(got), [((1, 1, 1), -2.0, -6.0), ((0,), -3.0, -3.0)])

    def test_large_token_ids_and_an_absent_stop_token(self):
        big = 10**30
        got = beam_search(lambda s: [(big, 0.0), (0, 0.0)], [], 2, 2, 7)
        self.assertEqual([h.tokens for h in got], [(0, 0), (0, big)])
        self.assertFalse(any(h.finished for h in got))


if __name__ == "__main__":
    unittest.main()
