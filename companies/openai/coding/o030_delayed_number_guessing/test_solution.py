import random
import unittest
from functools import lru_cache

from solution import (
    DelayedChecker,
    calls_needed,
    find_all_secrets,
    find_all_secrets_fewest_guesses,
    find_secret,
    find_secret_with_repeats,
    solve,
)


def compare(guess, secret):
    return (guess < secret) - (guess > secret)


class OneGame:
    """Independent delayed checker, so the solver is not tested against itself."""

    def __init__(self, n, secret):
        self.n, self.secret, self.guesses = n, secret, []

    def check(self, x):
        assert type(x) is int and 1 <= x <= self.n, x
        self.guesses.append(x)
        return compare(self.guesses[-2], self.secret) if len(self.guesses) > 1 else None


class ManyGames:
    def __init__(self, limits, secrets):
        self.limits, self.secrets = limits, secrets
        self.batches = []

    def check(self, batch):
        for name, x in batch.items():
            assert type(x) is int and 1 <= x <= self.limits[name], (name, x)
        self.batches.append(dict(batch))
        if len(self.batches) == 1:
            return None
        return {k: compare(x, self.secrets[k]) for k, x in self.batches[-2].items()}

    def guesses_for(self, name):
        return [b[name] for b in self.batches if name in b]


@lru_cache(maxsize=None)
def brute_waiting(m, p):
    """Fewest worst-case calls for m candidates while guess p has no reply yet."""
    if m <= 1:
        return 0
    left, right = p - 1, m - p
    best = m * 3
    # q == p stands for any guess that splits neither side.
    for q in range(1, m + 1):
        cost_left = brute_waiting(left, q) if q < p else brute_fresh(left)
        cost_right = brute_waiting(right, q - p) if q > p else brute_fresh(right)
        best = min(best, 1 + max(cost_left, cost_right))
    return best


@lru_cache(maxsize=None)
def brute_fresh(m):
    """Fewest worst-case calls for m candidates with nothing useful submitted."""
    return 0 if m <= 1 else 1 + min(brute_waiting(m, p) for p in range(1, m + 1))


class CheckerTests(unittest.TestCase):
    def test_reply_describes_the_previous_guess(self):
        game = DelayedChecker(10, 6)
        self.assertEqual([game.check(x) for x in (8, 3, 6, 1)], [None, -1, 1, 0])
        self.assertEqual(game.history, [8, 3, 6, 1])

    def test_rejects_values_outside_the_range(self):
        for n, secret in ((0, 0), (-1, 1), (5, 0), (5, 6), (5, -1), (True, 1), (5, True)):
            with self.assertRaises(ValueError):
                DelayedChecker(n, secret)
        for x in (0, 6, -1, 2.0, True):
            with self.assertRaises(ValueError):
                DelayedChecker(5, 3).check(x)


class SingleGameTests(unittest.TestCase):
    def test_source_examples(self):
        self.assertEqual(solve("10 6"), "6")
        self.assertEqual(solve("1 1"), "1")

    def test_offline_input_is_validated(self):
        self.assertEqual(solve(" 1000000000\n1000000000\n"), "1000000000")
        for text in ("", "5", "5 0", "5 6", "0 0", "1000000001 1", "5 -1", "5 \u0663", "5 3 1", "a b"):
            with self.assertRaises(ValueError):
                solve(text)

    def test_calls_needed_small_values(self):
        got = [calls_needed(n) for n in (1, 2, 3, 4, 5, 6, 9, 10, 15, 16, 25, 26)]
        self.assertEqual(got, [0, 2, 2, 3, 3, 4, 4, 5, 5, 6, 6, 7])
        self.assertEqual(calls_needed(10**9), 43)

    def test_calls_needed_matches_exhaustive_search(self):
        for n in range(1, 71):
            self.assertEqual(calls_needed(n), brute_fresh(n), n)

    def test_every_secret_without_repeats_and_with_exact_worst_case(self):
        for n in range(1, 260):
            worst = 0
            for secret in range(1, n + 1):
                game = OneGame(n, secret)
                self.assertEqual(find_secret(n, game.check), secret)
                self.assertEqual(len(set(game.guesses)), len(game.guesses), (n, secret))
                worst = max(worst, len(game.guesses))
            self.assertEqual(worst, calls_needed(n), n)

    def test_random_large_games(self):
        rng = random.Random(30)
        for _ in range(3000):
            n = rng.randint(1, 10 ** rng.randint(1, 18))
            secret = rng.choice((1, n, rng.randint(1, n)))
            game = OneGame(n, secret)
            self.assertEqual(find_secret(n, game.check), secret)
            self.assertLessEqual(len(game.guesses), calls_needed(n))
            self.assertEqual(len(set(game.guesses)), len(game.guesses))

    def test_largest_range_for_each_number_of_calls(self):
        # Sizes 1, 1, 3, 5, 9, 15, ... are the last ones that k calls can solve.
        rng = random.Random(300)
        size, following = 3, 5
        for calls in range(2, 60):
            self.assertEqual(calls_needed(size), calls)
            self.assertEqual(calls_needed(size + 1), calls + 1)
            for secret in (1, 2, size - 1, size, *(rng.randint(1, size) for _ in range(40))):
                game = OneGame(size, secret)
                self.assertEqual(find_secret(size, game.check), secret)
                self.assertLessEqual(len(game.guesses), calls)
            size, following = following, size + following + 1

    def test_checker_that_was_used_before_is_rejected(self):
        game = OneGame(50, 20)
        game.check(9)
        with self.assertRaises(ValueError):
            find_secret(50, game.check)

    def test_neighboring_guesses_are_rare(self):
        for secret in range(1, 1001):
            game = OneGame(1000, secret)
            find_secret(1000, game.check)
            pairs = zip(game.guesses, game.guesses[1:])
            self.assertLessEqual(sum(abs(a - b) == 1 for a, b in pairs), 2)

    def test_with_repeats(self):
        for n in range(1, 130):
            worst = 0
            for secret in range(1, n + 1):
                game = OneGame(n, secret)
                self.assertEqual(find_secret_with_repeats(n, game.check), secret)
                worst = max(worst, len(game.guesses))
            self.assertLessEqual(worst, 2 * (n.bit_length() - 1))

    def test_bad_limits(self):
        for n in (0, -3, 2.0, True, "5"):
            for call in (
                lambda: calls_needed(n),
                lambda: find_secret(n, lambda x: None),
                lambda: find_secret_with_repeats(n, lambda x: None),
                lambda: find_all_secrets({"a": n}, lambda b: None),
            ):
                with self.assertRaises(ValueError):
                    call()

    def test_bad_replies(self):
        with self.assertRaises(ValueError):
            find_secret(10, lambda x: 1)  # the first reply must be None
        with self.assertRaises(ValueError):
            find_secret(10, lambda x: None)  # later replies must be numbers
        with self.assertRaises(ValueError):
            find_secret_with_repeats(10, lambda x: None)
        # With n = 2, both orders of guessing get one reply that leaves no candidate.
        for solver in (find_secret, find_secret_with_repeats):
            seen = []

            def liar(x):
                seen.append(x)
                if len(seen) == 1:
                    return None
                return -1 if seen[-2] == 1 else 1

            with self.assertRaises(ValueError):
                solver(2, liar)


class BatchTests(unittest.TestCase):
    def play(self, solver, limits, secrets):
        games = ManyGames(limits, secrets)
        self.assertEqual(solver(limits, games.check), secrets)
        for name in limits:
            guesses = games.guesses_for(name)
            self.assertEqual(len(set(guesses)), len(guesses))
        return games

    def test_nothing_to_ask(self):
        for solver in (find_all_secrets, find_all_secrets_fewest_guesses):
            games = self.play(solver, {}, {})
            self.assertEqual(games.batches, [])
            games = self.play(solver, {"a": 1, "b": 1}, {"a": 1, "b": 1})
            self.assertEqual(games.batches, [])

    def test_one_game_all_secrets(self):
        for n in range(1, 120):
            calls = guesses = calls_f = guesses_f = 0
            for secret in range(1, n + 1):
                games = self.play(find_all_secrets, {"g": n}, {"g": secret})
                calls = max(calls, len(games.batches))
                guesses = max(guesses, len(games.guesses_for("g")))
                games = self.play(find_all_secrets_fewest_guesses, {"g": n}, {"g": secret})
                calls_f = max(calls_f, len(games.batches))
                guesses_f = max(guesses_f, len(games.guesses_for("g")))
            self.assertEqual(calls, calls_needed(n))
            self.assertLessEqual(guesses, max(0, calls_needed(n) - 1))
            self.assertEqual(guesses_f, n.bit_length() - 1)
            self.assertLessEqual(calls_f, 2 * (n.bit_length() - 1))

    def test_two_games_all_pairs_of_secrets(self):
        limits = {"a": 6, "b": 15}
        for a in range(1, 7):
            for b in range(1, 16):
                games = self.play(find_all_secrets, limits, {"a": a, "b": b})
                self.assertLessEqual(len(games.batches), calls_needed(15))
                self.play(find_all_secrets_fewest_guesses, limits, {"a": a, "b": b})

    def test_random_batches(self):
        rng = random.Random(31)
        for _ in range(400):
            limits = {i: rng.randint(1, 10 ** rng.randint(0, 9)) for i in range(rng.randint(1, 8))}
            secrets = {i: rng.randint(1, n) for i, n in limits.items()}
            games = self.play(find_all_secrets, limits, secrets)
            self.assertLessEqual(len(games.batches), max(map(calls_needed, limits.values())))
            games = self.play(find_all_secrets_fewest_guesses, limits, secrets)
            for name, n in limits.items():
                self.assertLessEqual(len(games.guesses_for(name)), n.bit_length() - 1)

    def test_limits_are_not_changed(self):
        limits = {"a": 9, "b": 4}
        self.play(find_all_secrets, limits, {"a": 9, "b": 1})
        self.assertEqual(limits, {"a": 9, "b": 4})

    def test_bad_batch_replies(self):
        with self.assertRaises(ValueError):
            find_all_secrets({"a": 9}, lambda batch: {})
        with self.assertRaises(ValueError):
            find_all_secrets({"a": 9}, lambda batch: None)


if __name__ == "__main__":
    unittest.main()
