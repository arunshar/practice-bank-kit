"""The oracle keeps the full list of training pairs and answers every query by counting followers over that list from scratch."""
from __future__ import annotations

import random
import string
import unittest

SEED = 20261211

LEX = "lexicographic"
KEEP = "keep_leader"

# Mixed case and shared prefixes make Python string order matter in ties.
VOCAB = ["a", "b", "c", "B", "ab", "ba", "Zed"]
QUERY_WORDS = VOCAB + ["", "zz", "A"]
# The practice format allows any token without whitespace, including the command words.
COMMAND_VOCAB = ["i", "love", "I", "music", "process", "predict", "3"]


def pairs_of(calls, join):
    """Return every adjacent pair, in training order, for a list of process() calls."""
    if join:
        stream = [w for call in calls for w in call]
        return list(zip(stream, stream[1:]))
    out = []
    for call in calls:
        out.extend(zip(call, call[1:]))
    return out


def follower_counts(pairs, word):
    counts = {}
    for a, b in pairs:
        if a == word:
            counts[b] = counts.get(b, 0) + 1
    return counts


def oracle_predict(pairs, word, tie_rule=LEX):
    counts = follower_counts(pairs, word)
    if not counts:
        return ""
    top = max(counts.values())
    if tie_rule == LEX:
        return min(w for w, c in counts.items() if c == top)
    # Under the keep-leader rule, replay the pairs and return the first follower to reach the top count.
    running = {}
    for a, b in pairs:
        if a == word:
            running[b] = running.get(b, 0) + 1
            if running[b] == top:
                return b
    raise AssertionError("unreachable")


def oracle_top_k(pairs, word, k):
    counts = follower_counts(pairs, word)
    ranked = sorted(counts.items(), key=lambda wc: (-wc[1], wc[0]))
    return [w for w, _ in ranked[:k]]


def oracle_remove(active, seq):
    """Remove one copy of each pair of seq from the list active. Return None if a pair is missing."""
    left = list(active)
    for pair in zip(seq, seq[1:]):
        if pair not in left:
            return None
        left.remove(pair)
    return left


def oracle_tokenize(text):
    sentences, current, word = [], [], []
    for ch in text.lower():
        if ch in ".!?":
            if word:
                current.append("".join(word))
                word = []
            if current:
                sentences.append(current)
                current = []
        elif ch in string.ascii_lowercase or ch == "'":
            word.append(ch)
        else:
            if word:
                current.append("".join(word))
                word = []
    if word:
        current.append("".join(word))
    if current:
        sentences.append(current)
    return sentences


def oracle_run_commands(text, tie_rule=LEX):
    lines = text.strip("\n").split("\n")
    q = int(lines[0])
    calls, out = [], []
    for line in lines[1:1 + q]:
        parts = line.split()
        if parts[0] == "process":
            calls.append(parts[2:2 + int(parts[1])])
        else:
            out.append(oracle_predict(pairs_of(calls, False), parts[1], tie_rule))
    return out


def random_text(rng):
    pieces = [rng.choice(["", " ", "\n", "...", ", "])]
    for _ in range(rng.randint(0, 8)):
        letters = "".join(rng.choice("abcxyzABCXYZ") for _ in range(rng.randint(1, 4)))
        if len(letters) >= 2 and rng.random() < 0.25:
            cut = rng.randint(1, len(letters) - 1)
            letters = letters[:cut] + "'" + letters[cut:]
        pieces.append(letters)
        pieces.append(rng.choice([" ", " ", "  ", ", ", ",", "\t", "\n", ". ", "!", "?", "?!", "...", " . "]))
    return "".join(pieces)


class NextWordDifferential(unittest.TestCase):
    def check_predictor(self, solution, calls, tie_rule, join, use_default):
        """Replay calls on a fresh WordPredictor and compare after every call."""
        if use_default:
            model = solution.WordPredictor()
        else:
            rule = solution.TIE_KEEP_LEADER if tie_rule == KEEP else solution.TIE_LEXICOGRAPHIC
            model = solution.WordPredictor(tie_rule=rule, join_sequences=join)
        checked = 0
        for i, call in enumerate(calls):
            model.process(tuple(call) if i % 3 == 2 else list(call))
            pairs = pairs_of(calls[:i + 1], join)
            for w in QUERY_WORDS:
                got = model.predict(w)
                want = oracle_predict(pairs, w, tie_rule)
                if got != want:
                    self.fail(f"predict({w!r}) got {got!r} want {want!r} seed {SEED} "
                              f"{(calls[:i + 1], tie_rule, join)!r}")
                checked += 1
        pairs = pairs_of(calls, join)
        for w in QUERY_WORDS:
            for k in (0, 1, 2, 4, 9):
                got = model.top_k(w, k)
                want = oracle_top_k(pairs, w, k)
                if got != want:
                    self.fail(f"top_k({w!r}, {k}) got {got!r} want {want!r} seed {SEED} "
                              f"{(calls, tie_rule, join)!r}")
                checked += 1
        return checked

    def check_removable(self, solution, ops):
        """Replay (kind, seq) operations on a fresh RemovableWordPredictor."""
        model = solution.RemovableWordPredictor()
        active = []
        checked = 0
        for i, (kind, seq) in enumerate(ops):
            if kind == "process":
                model.process(seq)
                active.extend(zip(seq, seq[1:]))
            else:
                left = oracle_remove(active, seq)
                if left is None:
                    # The state after a failed removal is not specified, so the replay stops here.
                    with self.assertRaises(ValueError, msg=f"remove seed {SEED} {ops[:i + 1]!r}"):
                        model.remove(seq)
                    return checked + 1
                model.remove(seq)
                active = left
            for w in VOCAB + ["zz"]:
                got = model.predict(w)
                want = oracle_predict(active, w, LEX)
                if got != want:
                    self.fail(f"removable predict({w!r}) got {got!r} want {want!r} seed {SEED} "
                              f"{ops[:i + 1]!r}")
                checked += 1
        return checked

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0

        # The hand-picked samples run first.
        reference = [["i", "love", "coding", "daily"], ["i", "love", "music"]]
        edge_calls = [
            [],
            [[]],
            [["solo"]],
            [[], ["solo"]],
            reference,
            [["ha", "ha", "ha"]],
            [["x", "zeta"], ["x", "alpha"]],
            [["x", "zeta"], ["x", "alpha"], ["x", "zeta"], ["x", "alpha"]],
            [["a", "b"], [], ["c", "d"], ["e"], [], ["f"]],
            [["B", "a"], ["B", "b"], ["B", "ab"], ["B", "Zed"]],
            [["hub", "w2"], ["hub", "w1"], ["hub", "w2"], ["hub", "w1"], ["hub", "w0"]],
            [["a", "b"] * 150],
        ]
        for calls in edge_calls:
            for tie_rule in (LEX, KEEP):
                for join in (False, True):
                    checked += self.check_predictor(solution, calls, tie_rule, join, False)
            checked += self.check_predictor(solution, calls, LEX, False, True)

        with self.assertRaises(ValueError):
            solution.WordPredictor(tie_rule="nope")
        checked += 1

        removable_edges = [
            [("process", ["a", "b"]), ("process", ["a", "c"]), ("process", ["a", "c"]),
             ("remove", ["a", "c"]), ("remove", ["a", "c"]), ("remove", ["a", "b"])],
            [("remove", [])],
            [("remove", ["solo"]), ("process", ["solo"])],
            [("remove", ["a", "b"])],
            [("process", ["a", "b"]), ("remove", ["a", "b", "a", "b"])],
            [("process", ["a", "b", "a", "b"]), ("remove", ["a", "b"]), ("remove", ["a", "b"])],
            [("process", ["ha", "ha", "ha"]), ("remove", ["ha", "ha"]), ("remove", ["ha", "ha"])],
        ]
        for ops in removable_edges:
            checked += self.check_removable(solution, ops)

        text_edges = [
            "",
            "   ",
            "...!?",
            "I love coding. I love music!",
            "Don't STOP, believing?! no",
            "one\ntwo\tthree",
            ", , .",
            "a.b!c?d",
        ]
        for text in text_edges:
            got = solution.tokenize(text)
            if got != oracle_tokenize(text):
                self.fail(f"tokenize seed {SEED} {text!r}")
            checked += 1

        command_edges = [
            "6\nprocess 4 i love coding daily\nprocess 3 i love music\n"
            "predict i\npredict love\npredict coding\npredict unknown\n",
            "4\nprocess 2 A b\npredict a\npredict A\npredict b\n",
            "1\npredict nothing",
            "3\nprocess 1 lonely\npredict lonely\npredict process",
            "5\nprocess 2 predict process\nprocess 2 process predict\npredict predict\n"
            "predict process\npredict 2",
            "4\nprocess 2 x zeta\nprocess 2 x alpha\npredict x\npredict zeta",
        ]
        for text in command_edges:
            for tie_rule in (LEX, KEEP):
                rule = solution.TIE_KEEP_LEADER if tie_rule == KEEP else solution.TIE_LEXICOGRAPHIC
                got = solution.run_commands(text, tie_rule=rule)
                if got != oracle_run_commands(text, tie_rule):
                    self.fail(f"run_commands seed {SEED} {(text, tie_rule)!r}")
                checked += 1
            if solution.run_commands(text) != oracle_run_commands(text, LEX):
                self.fail(f"run_commands default seed {SEED} {text!r}")
            checked += 1

        # The random small cases run until at least 500 comparisons and 300 rounds are done.
        rounds = 0
        while checked < 500 or rounds < 300:
            rounds += 1
            vocab = VOCAB[:rng.randint(2, len(VOCAB))]

            calls = [[rng.choice(vocab) for _ in range(rng.randint(0, 6))]
                     for _ in range(rng.randint(0, 7))]
            tie_rule = rng.choice((LEX, KEEP))
            join = rng.random() < 0.5
            use_default = tie_rule == LEX and not join and rng.random() < 0.3
            checked += self.check_predictor(solution, calls, tie_rule, join, use_default)

            ops, added = [], []
            for _ in range(rng.randint(1, 9)):
                roll = rng.random()
                if added and roll < 0.35:
                    ops.append(("remove", added.pop(rng.randrange(len(added)))))
                elif roll < 0.45:
                    ops.append(("remove", [rng.choice(vocab) for _ in range(rng.randint(0, 3))]))
                else:
                    seq = [rng.choice(vocab) for _ in range(rng.randint(0, 5))]
                    ops.append(("process", seq))
                    added.append(seq)
            checked += self.check_removable(solution, ops)

            text = random_text(rng)
            if solution.tokenize(text) != oracle_tokenize(text):
                self.fail(f"tokenize seed {SEED} {text!r}")
            checked += 1

            lines = []
            for _ in range(rng.randint(1, 8)):
                if rng.random() < 0.5:
                    k = rng.randint(1, 5)
                    lines.append(f"process {k} " + " ".join(rng.choice(COMMAND_VOCAB) for _ in range(k)))
                else:
                    lines.append("predict " + rng.choice(COMMAND_VOCAB + ["zz"]))
            script = f"{len(lines)}\n" + "\n".join(lines) + ("\n" if rng.random() < 0.5 else "")
            tie_rule = rng.choice((LEX, KEEP))
            rule = solution.TIE_KEEP_LEADER if tie_rule == KEEP else solution.TIE_LEXICOGRAPHIC
            if solution.run_commands(script, tie_rule=rule) != oracle_run_commands(script, tie_rule):
                self.fail(f"run_commands seed {SEED} {(script, tie_rule)!r}")
            checked += 1

        self.assertGreaterEqual(checked, 500)


if __name__ == "__main__":
    unittest.main()
