import random
import unittest
from collections import defaultdict

from solution import (
    TIE_KEEP_LEADER,
    RemovableWordPredictor,
    WordPredictor,
    run_commands,
    tokenize,
)


def brute_predict(pairs, word, tie_rule="lexicographic"):
    """Full scan over the history of pairs added so far."""
    counts = defaultdict(int)
    first_reach = {}  # (follower, count) -> time when follower reached that count
    for t, (a, b) in enumerate(pairs):
        if a == word:
            counts[b] += 1
            first_reach[(b, counts[b])] = t
    if not counts:
        return ""
    m = max(counts.values())
    tops = [w for w, c in counts.items() if c == m]
    if tie_rule == "lexicographic":
        return min(tops)
    return min(tops, key=lambda w: first_reach[(w, m)])


class TestExamples(unittest.TestCase):
    def test_reference_example(self):
        text = (
            "6\nprocess 4 i love coding daily\nprocess 3 i love music\n"
            "predict i\npredict love\npredict coding\npredict unknown\n"
        )
        self.assertEqual(run_commands(text), ["love", "coding", "daily", ""])

    def test_reference_example_api(self):
        p = WordPredictor()
        p.process("i love coding daily".split())
        p.process("i love music".split())
        self.assertEqual(p.predict("i"), "love")
        self.assertEqual(p.predict("love"), "coding")
        self.assertEqual(p.predict("coding"), "daily")
        self.assertEqual(p.predict("unknown"), "")
        self.assertEqual(p.predict("music"), "")  # last word only


class TestEdges(unittest.TestCase):
    def test_empty_and_single(self):
        p = WordPredictor()
        p.process([])
        p.process(["solo"])
        self.assertEqual(p.predict("solo"), "")
        self.assertEqual(p.predict(""), "")

    def test_new_leader(self):
        p = WordPredictor()
        p.process("a b".split())
        p.process("a c".split())
        p.process("a c".split())
        self.assertEqual(p.predict("a"), "c")

    def test_tie_rules(self):
        lex = WordPredictor()
        keep = WordPredictor(tie_rule=TIE_KEEP_LEADER)
        for m in (lex, keep):
            m.process("x zeta".split())
            m.process("x alpha".split())
        self.assertEqual(lex.predict("x"), "alpha")
        self.assertEqual(keep.predict("x"), "zeta")

    def test_self_pair(self):
        p = WordPredictor()
        p.process("ha ha ha".split())
        self.assertEqual(p.predict("ha"), "ha")

    def test_boundaries(self):
        sep = WordPredictor()
        joined = WordPredictor(join_sequences=True)
        for m in (sep, joined):
            m.process("a b".split())
            m.process("c d".split())
        self.assertEqual(sep.predict("b"), "")
        self.assertEqual(joined.predict("b"), "c")

    def test_large_counts(self):
        p = WordPredictor()
        p.process(["a", "b"] * 50000)
        self.assertEqual(p.predict("a"), "b")
        self.assertEqual(p.predict("b"), "a")
        self.assertEqual(p.best["a"][1], 50000)

    def test_bad_tie_rule(self):
        with self.assertRaises(ValueError):
            WordPredictor(tie_rule="nope")

    def test_top_k(self):
        p = WordPredictor()
        p.process("w b w a w a w c w c".split())
        self.assertEqual(p.top_k("w", 2), ["a", "c"])
        self.assertEqual(p.top_k("zzz", 3), [])

    def test_tokenize(self):
        self.assertEqual(
            tokenize("I love coding. I love music!"),
            [["i", "love", "coding"], ["i", "love", "music"]],
        )
        self.assertEqual(tokenize(""), [])

    def test_removable(self):
        r = RemovableWordPredictor()
        r.process("a b".split())
        r.process("a c".split())
        r.process("a c".split())
        self.assertEqual(r.predict("a"), "c")
        r.remove("a c".split())
        self.assertEqual(r.predict("a"), "b")
        r.remove("a c".split())
        r.remove("a b".split())
        self.assertEqual(r.predict("a"), "")
        with self.assertRaises(ValueError):
            r.remove("a b".split())


class TestRandomized(unittest.TestCase):
    def test_against_brute(self):
        rng = random.Random(57)
        vocab = ["a", "b", "c", "d", "e"]
        for tie in ("lexicographic", TIE_KEEP_LEADER):
            for _ in range(60):
                p = WordPredictor(tie_rule=tie)
                pairs = []
                for _ in range(rng.randint(0, 15)):
                    seq = [rng.choice(vocab) for _ in range(rng.randint(0, 6))]
                    p.process(seq)
                    pairs.extend(zip(seq, seq[1:]))
                    for w in vocab + ["zz"]:
                        self.assertEqual(p.predict(w), brute_predict(pairs, w, tie))

    def test_removable_against_brute(self):
        rng = random.Random(7)
        vocab = ["a", "b", "c", "d"]
        for _ in range(60):
            r = RemovableWordPredictor()
            added = []
            for _ in range(30):
                if added and rng.random() < 0.4:
                    seq = added.pop(rng.randrange(len(added)))
                    r.remove(seq)
                else:
                    seq = [rng.choice(vocab) for _ in range(rng.randint(1, 5))]
                    r.process(seq)
                    added.append(seq)
                pairs = [pr for s in added for pr in zip(s, s[1:])]
                for w in vocab:
                    self.assertEqual(r.predict(w), brute_predict(pairs, w))


class TestAdversarialReview(unittest.TestCase):
    def test_tie_then_strict_overtake(self):
        # zeta leads, alpha ties (lex rule switches), then zeta pulls ahead again.
        lex = WordPredictor()
        keep = WordPredictor(tie_rule=TIE_KEEP_LEADER)
        for m in (lex, keep):
            m.process("x zeta".split())
            m.process("x alpha".split())
        self.assertEqual((lex.predict("x"), keep.predict("x")), ("alpha", "zeta"))
        for m in (lex, keep):
            m.process("x zeta".split())
        self.assertEqual((lex.predict("x"), keep.predict("x")), ("zeta", "zeta"))
        for m in (lex, keep):
            m.process("x alpha".split())
        self.assertEqual((lex.predict("x"), keep.predict("x")), ("alpha", "zeta"))

    def test_last_word_only_and_empty_sequence(self):
        p = WordPredictor(join_sequences=True)
        p.process([])
        p.process(["solo"])
        self.assertEqual(p.predict("solo"), "")
        p.process([])  # an empty call must not erase the remembered last word
        p.process(["next"])
        self.assertEqual(p.predict("solo"), "next")

    def test_run_commands_unseen_and_case(self):
        text = "4\nprocess 2 A b\npredict a\npredict A\npredict b\n"
        self.assertEqual(run_commands(text), ["", "b", ""])

    def test_many_followers_large_vocab(self):
        p = WordPredictor()
        n = 100_000
        for i in range(n):
            p.process(["hub", f"w{i:06d}"])
        self.assertEqual(p.predict("hub"), "w000000")  # all tie at 1, smallest wins
        p.process(["hub", "w099999"])
        self.assertEqual(p.predict("hub"), "w099999")


if __name__ == "__main__":
    unittest.main()
