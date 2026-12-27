"""Check every pair of positions, every pair of values and a plain list model of the word class."""
from __future__ import annotations

import random
import unittest

SEED = 20261211


def oracle_distance(words, word1, word2):
    """Smallest |i - j| over all pairs of different positions holding word1 and word2, else -1."""
    left = [i for i, w in enumerate(words) if w == word1]
    right = [j for j, w in enumerate(words) if w == word2]
    best = -1
    for i in left:
        for j in right:
            if i != j and (best == -1 or abs(i - j) < best):
                best = abs(i - j)
    return best


def oracle_gap(a, b):
    """Smallest |x - y| over every value pair, or -1 when a list is empty."""
    if not a or not b:
        return -1
    return min(abs(x - y) for x in a for y in b)


def oracle_anagram(a, b):
    return sorted(a) == sorted(b)


def oracle_groups(words):
    """Distinct words in first-appearance order, put into the first group whose first word matches."""
    groups = []
    for w in words:
        if any(w in g for g in groups):
            continue
        for g in groups:
            if oracle_anagram(g[0], w):
                g.append(w)
                break
        else:
            groups.append([w])
    return groups


class WordDistanceDifferential(unittest.TestCase):
    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        def check_pair(words, w1, w2):
            nonlocal checked
            exp = oracle_distance(words, w1, w2)
            got = solution.shortest_distance(list(words), w1, w2)
            if got != exp:
                self.fail(f"shortest_distance seed {SEED} {(words, w1, w2)!r} got {got} want {exp}")
            wd = solution.WordDistance(list(words))
            got = wd.shortest(w1, w2)
            if got != exp:
                self.fail(f"WordDistance.shortest seed {SEED} {(words, w1, w2)!r} got {got} want {exp}")
            checked += 2

        # Hand-picked edge samples: empty, one word, missing words, equal targets,
        # duplicates, ties, case sensitivity and the empty-string word.
        doc = ["practice", "makes", "perfect", "coding", "makes"]
        edge_pairs = [
            (doc, "coding", "practice"),
            (doc, "makes", "coding"),
            (doc, "makes", "makes"),
            (doc, "makes", "zebra"),
            ([], "a", "b"),
            ([], "a", "a"),
            (["a"], "a", "b"),
            (["a"], "a", "a"),
            (["a", "b"], "a", "b"),
            (["a", "b"], "b", "a"),
            (["a", "c", "b", "a"], "a", "b"),
            (["a", "a", "b", "a"], "a", "a"),
            (["a", "b", "c"], "a", "a"),
            (["a", "b", "a", "b", "a"], "a", "b"),
            (["Makes", "makes"], "makes", "Makes"),
            (["Makes", "x", "Makes"], "makes", "makes"),
            (["", "a", ""], "", ""),
            (["", "a", ""], "a", ""),
        ]
        for words, w1, w2 in edge_pairs:
            check_pair(words, w1, w2)

        # A long list with two far-apart targets, sized so the pair oracle stays cheap.
        far = ["x"] * 20000
        far[0] = "a"
        far[-1] = "b"
        check_pair(far, "a", "b")
        check_pair(far, "b", "a")

        gap_samples = [
            ([], []),
            ([], [1]),
            ([1], []),
            ([5], [5]),
            ([1, 1, 2], [2, 2]),
            ([-5, -3, 0], [-4, 10]),
            ([0, 10, 20], [5, 15, 25]),
            (list(range(0, 2000, 2)), [999]),
        ]
        for a, b in gap_samples:
            exp = oracle_gap(a, b)
            got = solution.merge_min_gap(list(a), list(b))
            if got != exp:
                self.fail(f"merge_min_gap seed {SEED} {(a, b)!r} got {got} want {exp}")
            checked += 1

        anagram_samples = [
            ("", ""),
            ("", "a"),
            ("listen", "silent"),
            ("rat", "car"),
            ("aab", "abb"),
            ("Ab", "ab"),
            ("Ab", "bA"),
            ("evil", "vile"),
        ]
        for a, b in anagram_samples:
            exp = oracle_anagram(a, b)
            if solution.is_anagram(a, b) != exp:
                self.fail(f"is_anagram seed {SEED} {(a, b)!r}")
            if solution.WordUtility.is_anagram(a, b) != exp:
                self.fail(f"WordUtility.is_anagram seed {SEED} {(a, b)!r}")
            checked += 2

        group_samples = [
            [],
            ["a"],
            ["eat", "tea", "tan", "ate", "nat", "bat", "eat"],
            ["ab", "Ab", "ba", "bA", "ab"],
            ["", "", "a"],
        ]
        for words in group_samples:
            u = solution.WordUtility(list(words))
            got = u.anagram_groups()
            exp = oracle_groups(words)
            if got != exp:
                self.fail(f"anagram_groups seed {SEED} {words!r} got {got} want {exp}")
            for w in set(words) | {"zzz"}:
                if u.frequency(w) != words.count(w):
                    self.fail(f"frequency seed {SEED} {(words, w)!r}")
                checked += 1
            checked += 1

        # Hand-picked class sequences: a query is cached, then add must change the answer.
        class_samples = [
            (["x", "q", "q", "q", "y"], [("x", "y"), "x", ("y", "x"), ("x", "x"), "y", ("x", "y")]),
            (["a", "x", "x", "b"], [("a", "b"), ("b", "a"), "a", ("a", "b"), ("a", "a")]),
            ([], [("a", "b"), "a", ("a", "a"), "a", ("a", "a"), "b", ("b", "a")]),
        ]
        for start, script in class_samples:
            model = list(start)
            u = solution.WordUtility(list(start))
            for step in script:
                if isinstance(step, str):
                    u.add(step)
                    model.append(step)
                    continue
                x, y = step
                exp = oracle_distance(model, x, y)
                got = u.shortest_distance(x, y)
                if got != exp:
                    self.fail(f"class script seed {SEED} {(start, script, step)!r} got {got} want {exp}")
                if u.frequency(x) != model.count(x):
                    self.fail(f"class script frequency seed {SEED} {(start, script, step)!r}")
                checked += 2
            if u.anagram_groups() != oracle_groups(model):
                self.fail(f"class script anagram_groups seed {SEED} {(start, script)!r}")
            checked += 1

        # Random small lists for the one-shot function and the class.
        vocab = ["a", "b", "c", "ab", "ba", "Ab"]
        while checked < 500:
            words = [rng.choice(vocab) for _ in range(rng.randint(0, 12))]
            w1 = rng.choice(vocab)
            w2 = rng.choice(vocab + ["z"])
            check_pair(words, w1, w2)

            a = sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 6)))
            b = sorted(rng.randint(-6, 6) for _ in range(rng.randint(0, 6)))
            exp = oracle_gap(a, b)
            got = solution.merge_min_gap(list(a), list(b))
            if got != exp:
                self.fail(f"merge_min_gap seed {SEED} {(a, b)!r} got {got} want {exp}")
            checked += 1

            s = "".join(rng.choice("abA") for _ in range(rng.randint(0, 5)))
            t = "".join(rng.choice("abA") for _ in range(rng.randint(0, 5)))
            if rng.random() < 0.4:
                t = "".join(rng.sample(s, len(s)))
            if solution.is_anagram(s, t) != oracle_anagram(s, t):
                self.fail(f"is_anagram seed {SEED} {(s, t)!r}")
            checked += 1

            # A random sequence of class operations against a plain list model.
            # Earlier pairs are asked again after an add, so a stale cached answer shows up.
            small = ["a", "b", "ab", "ba", "Ab"]
            model = [rng.choice(small) for _ in range(rng.randint(0, 8))]
            start = list(model)
            ops = []
            asked = []
            u = solution.WordUtility(list(model))
            for _ in range(rng.randint(2, 10)):
                kind = rng.randrange(4)
                if kind == 0:
                    w = rng.choice(small)
                    ops.append(("add", w))
                    u.add(w)
                    model.append(w)
                    continue
                if kind == 1:
                    if asked and rng.random() < 0.6:
                        x, y = rng.choice(asked)
                    else:
                        x, y = rng.choice(small), rng.choice(small + ["z"])
                        asked.append((x, y))
                    ops.append(("shortest", x, y))
                    for got in (u.shortest_distance(x, y), u.shortest(y, x)):
                        exp = oracle_distance(model, x, y)
                        if got != exp:
                            self.fail(f"class shortest seed {SEED} {(start, ops)!r} got {got} want {exp}")
                        checked += 1
                elif kind == 2:
                    w = rng.choice(small + ["z"])
                    ops.append(("frequency", w))
                    got = u.frequency(w)
                    if got != model.count(w):
                        self.fail(f"class frequency seed {SEED} {(start, ops)!r} got {got}")
                    checked += 1
                else:
                    ops.append(("anagram_groups",))
                    got = u.anagram_groups()
                    exp = oracle_groups(model)
                    if got != exp:
                        self.fail(f"class anagram_groups seed {SEED} {(start, ops)!r} got {got} want {exp}")
                    checked += 1


if __name__ == "__main__":
    unittest.main()
