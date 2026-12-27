"""Scan every integer length, and test every board length over 1..k for the exact real answer, on small inputs."""
from __future__ import annotations

import math
import random
import unittest
from fractions import Fraction

SEED = 20261211


def pieces_by_cutting(boards, length):
    """Cut whole pieces of `length` off each board one at a time and count them."""
    pieces = 0
    for w in boards:
        left = w
        while left >= length:
            left -= length
            pieces += 1
    return pieces


def pieces_exact(boards, length):
    """Sum the floor of each board over the length, in rational arithmetic so nothing rounds."""
    step = Fraction(length)
    return sum(math.floor(Fraction(w) / step) for w in boards)


def oracle_int(boards, k):
    """Try every integer length from 1 to the longest board and keep the largest one with k pieces."""
    feasible = [length for length in range(1, max(boards, default=0) + 1)
                if pieces_by_cutting(boards, length) >= k]
    return max(feasible, default=0)


def oracle_exact(boards, k):
    """Largest real length with k pieces, found by testing every board length divided by 1..k.

    The best real length equals some board length w divided by a whole number j. The number j
    is at most k, because a board that gives more than k pieces at that length would also give
    k pieces at the longer length w / k. So the oracle counts pieces at every such candidate and
    keeps the largest one that reaches k. It returns 0 when no board has a positive length.
    """
    best = Fraction(0)
    for w in boards:
        for j in range(1, k + 1):
            cand = Fraction(w) / j
            if cand > best and pieces_exact(boards, cand) >= k:
                best = cand
    return best


def int_certificate_holds(boards, k, ans):
    """Check a large-value integer answer without scanning every length.

    The count never grows as the length grows, so ans is the largest feasible length exactly
    when ans gives at least k pieces and ans + 1 gives fewer. The answer 0 is right exactly
    when length 1 already gives fewer than k pieces.
    """
    if not isinstance(ans, int) or isinstance(ans, bool) or ans < 0:
        return False
    if ans == 0:
        return pieces_exact(boards, 1) < k
    return pieces_exact(boards, ans) >= k and pieces_exact(boards, ans + 1) < k


BIG = 10**9
BIG_K = 10**12

BIG_CASES = [
    ([BIG], 1),
    ([BIG], 3),
    ([BIG], BIG),
    ([BIG], BIG + 1),
    ([BIG] * 5, 5),
    ([BIG] * 5, 6),
    ([BIG] * 5, 5 * BIG),
    ([BIG] * 5, 5 * BIG + 1),
    ([BIG] * 5, BIG_K),
    ([BIG, BIG - 1, 1, 0], 7),
    ([BIG, BIG - 1, 1, 0], 2 * BIG),
    ([BIG, BIG - 1, 1, 0], BIG_K),
    # The exact answer 1 / (2 * 10**9) is smaller than the default eps of 1e-9, but the total
    # length is positive, so question.md assumption 5 still needs a positive result.
    ([1], 2 * BIG),
    ([1, 1, 1], BIG_K),
    ([999_999_937, 2, 3], 41),
]

EDGE_CASES = [
    ([9, 7, 5], 3),
    ([9, 7, 5], 4),
    ([7, 5, 9], 22),
    ([5, 7, 9], 21),
    ([100], 1),
    ([1, 2, 3, 4, 9], 5),
    ([], 1),
    ([], 5),
    ([1], 1),
    ([1], 2),
    ([7], 2),
    ([10], 3),
    ([0], 1),
    ([0, 0], 3),
    ([0, 0, 6], 2),
    ([4, 4, 4, 4], 4),
    ([4, 4, 4, 4], 5),
    ([4, 4, 4, 4], 16),
    ([4, 4, 4, 4], 17),
    ([60, 60, 1], 30),
    ([3, 3, 3], 1),
]


class RibbonLengthsDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def same_int(label, args, got, want):
            nonlocal checked
            checked += 1
            if not isinstance(got, int) or isinstance(got, bool) or got != want:
                self.fail(f"{label} seed {SEED} {args!r} got {got!r} want {want!r}")

        def same_fraction(label, args, got, want):
            nonlocal checked
            checked += 1
            if not isinstance(got, (int, Fraction)) or isinstance(got, bool) or Fraction(got) != want:
                self.fail(f"{label} seed {SEED} {args!r} got {got!r} want {want!r}")

        def near_below(label, args, got, exact, tol, allow_zero=False):
            """The real answer must be a float in [exact - tol, exact], so it never overshoots.

            question.md assumption 5 says the real variant returns 0.0 only when the total board
            length is 0. A positive exact answer therefore needs a positive result, even when the
            tolerance is wider than the answer. Only an explicitly tiny iteration count may stop
            at 0.0, and the caller marks that case with allow_zero.
            """
            nonlocal checked
            checked += 1
            if not isinstance(got, float) or not math.isfinite(got):
                self.fail(f"{label} seed {SEED} {args!r} got {got!r}, which is not a finite float")
            g = Fraction(got)
            if g < 0 or g > exact or exact - g > tol:
                self.fail(f"{label} seed {SEED} {args!r} got {got!r} want within "
                          f"{float(tol)!r} below {exact} ({float(exact)!r})")
            if exact > 0 and g == 0 and not allow_zero:
                self.fail(f"{label} seed {SEED} {args!r} got 0.0, but the total length is positive "
                          f"and the exact answer is {exact} ({float(exact)!r})")

        def raises_value_error(label, fn, args, **kw):
            nonlocal checked
            checked += 1
            try:
                fn(*args, **kw)
            except ValueError:
                return
            self.fail(f"{label} seed {SEED} {(args, kw)!r} did not raise ValueError")

        def check_real_variants(boards, k, eps):
            exact = oracle_exact(boards, k)
            args = (boards, k)
            near_below("max_piece_length_real", args,
                       solution.max_piece_length_real(list(boards), k), exact, exact / 10**12)
            slack = 2 * Fraction(math.ulp(float(exact)))
            if eps is None:
                got = solution.max_piece_length_real_eps(list(boards), k)
                eps = 1e-9
            else:
                got = solution.max_piece_length_real_eps(list(boards), k, eps=eps)
            near_below("max_piece_length_real_eps", (boards, k, eps), got, exact,
                       Fraction(eps) + slack)
            return exact

        def check_small(boards, k, lengths, eps, few_steps):
            args = (boards, k)
            same_int("max_piece_length", args,
                     solution.max_piece_length(list(boards), k), oracle_int(boards, k))
            for length in lengths:
                same_int("count_pieces", (boards, length),
                         solution.count_pieces(list(boards), length),
                         pieces_by_cutting(boards, length))
            exact = check_real_variants(boards, k, eps)
            same_fraction("max_piece_length_exact", args,
                          solution.max_piece_length_exact(list(boards), k), exact)
            # A caller that asks for 0 to 20 steps accepts a wide interval, so the result may stop
            # anywhere in [0, exact]. It must still never overshoot the exact answer.
            near_below("max_piece_length_real few steps", (boards, k, few_steps),
                       solution.max_piece_length_real(list(boards), k, iterations=few_steps),
                       exact, exact, allow_zero=True)

        # Invalid targets and tolerances: every variant raises ValueError for k < 1.
        for boards in ([], [3, 4], [0], [BIG]):
            for k in (0, -1, -7):
                raises_value_error("max_piece_length k", solution.max_piece_length, (boards, k))
                raises_value_error("max_piece_length_real k", solution.max_piece_length_real,
                                   (boards, k))
                raises_value_error("max_piece_length_real_eps k",
                                   solution.max_piece_length_real_eps, (boards, k))
                raises_value_error("max_piece_length_exact k",
                                   solution.max_piece_length_exact, (boards, k))
        for eps in (0.0, -1e-9, -1.0):
            raises_value_error("max_piece_length_real_eps eps",
                               solution.max_piece_length_real_eps, ([3], 1), eps=eps)
            raises_value_error("max_piece_length_real_eps eps",
                               solution.max_piece_length_real_eps, ([9, 7, 5], 4), eps=eps)

        # Hand-picked small cases: the worked examples, empty input, one board, zeros and ties.
        for boards, k in EDGE_CASES:
            lengths = range(1, max(boards, default=0) + 3)
            check_small(boards, k, lengths, None, 0)
            check_small(boards, k, (), 1e-6, 3)

        # Dyadic float boards for the real variants, so the exact answer stays a clean Fraction.
        for boards, k in (([4.5], 1), ([2.25, 0.5], 3), ([0.75, 0.75, 0.0], 4), ([7.5, 1.25], 9)):
            check_real_variants(boards, k, 1e-9)

        # The maximum sizes from question.md: lengths near 10**9 and k up to 10**12.
        for boards, k in BIG_CASES:
            args = (boards, k)
            ans = solution.max_piece_length(list(boards), k)
            checked += 1
            if not int_certificate_holds(boards, k, ans):
                self.fail(f"max_piece_length big seed {SEED} {args!r} got {ans!r}")
            for length in (1, 2, 3, BIG - 1, BIG, BIG + 1):
                same_int("count_pieces big", (boards, length),
                         solution.count_pieces(list(boards), length), pieces_exact(boards, length))
            r = solution.max_piece_length_real(list(boards), k)
            checked += 1
            if not (isinstance(r, float) and r > 0
                    and pieces_exact(boards, r) >= k
                    and pieces_exact(boards, Fraction(r) * (1 + Fraction(1, 10**12))) < k):
                self.fail(f"max_piece_length_real big seed {SEED} {args!r} got {r!r}")
            e = solution.max_piece_length_real_eps(list(boards), k)
            above = Fraction(e) + Fraction(1e-9) * Fraction(1_000_000_001, 10**9) \
                + 2 * Fraction(math.ulp(e))
            checked += 1
            # Every big case has a positive total length, so assumption 5 rules out 0.0 here.
            if not (isinstance(e, float) and e > 0
                    and pieces_exact(boards, e) >= k
                    and pieces_exact(boards, above) < k):
                self.fail(f"max_piece_length_real_eps big seed {SEED} {args!r} got {e!r}, want a "
                          f"positive feasible length within eps below the exact answer")
            if k <= 50:
                same_fraction("max_piece_length_exact big", args,
                              solution.max_piece_length_exact(list(boards), k),
                              oracle_exact(boards, k))

        # Random small inputs. Half the boards come from a small pool, so duplicates and zeros
        # are common, and k sometimes passes the total length so the integer answer is 0.
        # The edge cases above already pass 500 comparisons, so the loop also runs a fixed
        # number of random rounds.
        pool = [0, 1, 2, 3, 4, 5, 6, 7, 9, 12, 16, 25, 40, 60]
        rounds = 0
        while checked < 500 or rounds < 1000:
            rounds += 1
            n = rng.randint(0, 7)
            if rng.random() < 0.5:
                boards = [rng.choice(pool) for _ in range(n)]
            else:
                boards = [rng.randint(0, 60) for _ in range(n)]
            total = sum(boards)
            if rng.random() < 0.3 and total <= 27:
                k = rng.randint(max(1, total - 3), total + 3)
            else:
                k = rng.randint(1, 30)
            top = max(boards, default=0)
            lengths = [rng.randint(1, top + 2) for _ in range(2)]
            eps = rng.choice([None, 1e-3, 1e-6, 1e-9])
            few_steps = rng.choice([0, 1, 2, 5, 20])
            check_small(boards, k, lengths, eps, few_steps)
            if rng.random() < 0.3 and total > 0:
                quarters = [b + rng.choice([0.0, 0.25, 0.5, 0.75]) for b in boards]
                check_real_variants(quarters, k, rng.choice([None, 1e-6]))


if __name__ == "__main__":
    unittest.main()
