"""Scan every substring length from the top down and count each window directly, then compare."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def starts_of(s, t):
    """Every start index where t occurs in s, overlap allowed."""
    return [i for i in range(len(s) - len(t) + 1) if s[i:i + len(t)] == t]


def oracle_at_least_k(s, k):
    """Largest L such that some window of length L occurs at least k times."""
    n = len(s)
    for length in range(n, 0, -1):
        counts = {}
        for i in range(n - length + 1):
            w = s[i:i + length]
            counts[w] = counts.get(w, 0) + 1
            if counts[w] >= k:
                return length
    return 0


def oracle_dup_len(s):
    return oracle_at_least_k(s, 2)


def oracle_non_overlap(s):
    """Largest L with two copies whose start positions differ by at least L."""
    n = len(s)
    for length in range(n // 2, 0, -1):
        first = {}
        for i in range(n - length + 1):
            w = s[i:i + length]
            if w not in first:
                first[w] = i
            elif i - first[w] >= length:
                return length
    return 0


def oracle_suffix_array(s):
    return sorted(range(len(s)), key=lambda i: s[i:])


def oracle_lcp(s, sa):
    out = []
    for r, i in enumerate(sa):
        if r == 0:
            out.append(0)
            continue
        a, b = s[sa[r - 1]:], s[i:]
        m = 0
        while m < len(a) and m < len(b) and a[m] == b[m]:
            m += 1
        out.append(m)
    return out


def valid_repeat(s, t, k):
    """A non-empty answer must occur in s at least k times, and always at least once."""
    return isinstance(t, str) and len(starts_of(s, t)) >= max(k, 1)


def right_length(t, want):
    """The answer must be a str of the expected length. An empty answer is then exactly ""."""
    return isinstance(t, str) and len(t) == want


def valid_disjoint(s, t):
    if not isinstance(t, str):
        return False
    st = starts_of(s, t)
    return len(st) >= 2 and st[-1] - st[0] >= len(t)


class DuplicateSubstringDifferential(unittest.TestCase):
    def check(self, s, k, full=True):
        """Compare every public function on s. Returns the number of comparisons."""
        import solution

        checked = 0
        want = oracle_dup_len(s)

        got = solution.longest_dup_substring(s)
        if not right_length(got, want) or (want and not valid_repeat(s, got, 2)):
            self.fail(f"longest_dup_substring got {got!r} want length {want} seed {SEED} {s!r}")
        checked += 1

        got_len = solution.longest_dup_length(s)
        if not isinstance(got_len, int) or got_len != want:
            self.fail(f"longest_dup_length got {got_len} want {want} seed {SEED} {s!r}")
        checked += 1

        if not full:
            return checked

        got = solution.longest_dup_suffix_array(s)
        if not right_length(got, want) or (want and not valid_repeat(s, got, 2)):
            self.fail(f"longest_dup_suffix_array got {got!r} want length {want} seed {SEED} {s!r}")
        checked += 1

        want_k = oracle_at_least_k(s, k)
        got = solution.longest_substring_at_least_k(s, k)
        if not right_length(got, want_k) or (want_k and not valid_repeat(s, got, k)):
            self.fail(f"at_least_k got {got!r} want length {want_k} seed {SEED} {(s, k)!r}")
        checked += 1

        want_n = oracle_non_overlap(s)
        got = solution.longest_non_overlapping_dup(s)
        if not right_length(got, want_n) or (want_n and not valid_disjoint(s, got)):
            self.fail(f"non_overlapping got {got!r} want length {want_n} seed {SEED} {s!r}")
        checked += 1

        sa = oracle_suffix_array(s)
        got_sa = solution.suffix_array(s)
        if not isinstance(got_sa, (list, tuple)) or list(got_sa) != sa:
            self.fail(f"suffix_array got {got_sa} want {sa} seed {SEED} {s!r}")
        checked += 1

        got_lcp = solution.lcp_array(s, list(sa))
        if not isinstance(got_lcp, (list, tuple)) or list(got_lcp) != oracle_lcp(s, sa):
            self.fail(f"lcp_array got {got_lcp} want {oracle_lcp(s, sa)} seed {SEED} {s!r}")
        checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        samples = [
            "",
            "z",
            "aa",
            "ab",
            "aaa",
            "aaaa",
            "aaaaa",
            "banana",
            "abcd",
            "abab",
            "abxcdyabzcd",
            "abcXabcY",
            "mississippi",
            "\U0001F600中\U0001F600中!",
            "\x00",
            "\x00\x00",
            "a\x00a\x00",
            "\x00a\x00",
        ]
        for s in samples:
            for k in (-1, 0, 1, 2, 3, len(s) + 2):
                checked += self.check(s, k)

        # The whole string is the answer when k <= 1, so compare it exactly.
        for s in ("", "z", "banana", "\U0001F600ab"):
            for k in (-2, 0, 1):
                got = solution.longest_substring_at_least_k(s, k)
                if got != s:
                    self.fail(f"at_least_k small k got {got!r} seed {SEED} {(s, k)!r}")
                checked += 1

        # Inputs at the stated maximum length of about 3 * 10**4. The top-down
        # oracle stops after a few lengths on these, so it stays fast.
        big = 30000
        for s in ("a" * big, "ab" * (big // 2), "abc" * (big // 3), "x" + "a" * (big - 1)):
            checked += self.check(s, 2, full=False)

        alphabets = ["a", "ab", "ab", "abc", "abcd", "ab\x00", "a中\U0001F600", "01"]
        # The edge samples above give about 800 comparisons. The random loop adds
        # about 2,200 more, so the whole test makes at least 3,000.
        while checked < 3000:
            alpha = rng.choice(alphabets)
            mode = rng.random()
            if mode < 0.6:
                s = "".join(rng.choice(alpha) for _ in range(rng.randint(0, 14)))
            elif mode < 0.85:
                # A short block repeated with a few random edits gives long repeats.
                block = "".join(rng.choice(alpha) for _ in range(rng.randint(1, 4)))
                s = list(block * rng.randint(1, 6))
                for _ in range(rng.randint(0, 2)):
                    if s:
                        s[rng.randrange(len(s))] = rng.choice(alpha + "xyz")
                s = "".join(s)
            else:
                s = "".join(rng.choice(alpha) for _ in range(rng.randint(15, 40)))
            k = rng.randint(-1, 5)
            checked += self.check(s, k)


if __name__ == "__main__":
    unittest.main()
