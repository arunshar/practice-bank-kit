import math
import os
import random
import subprocess
import sys
import unittest

import solution as target
from solution import (MultiTagClassifier, OnlineTextClassifier,
                      OpenLabelClassifier, PerWeightRateClassifier,
                      RareWordWeightedClassifier, WordPairClassifier,
                      train_stream)

BIG = 2**20  # large enough that the few test tokens do not share a vector
TOPICS = [["goal", "match", "team", "coach"],
          ["stock", "bond", "market", "bank"],
          ["cpu", "kernel", "compiler", "cache"]]


def make_stream(n, seed):
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        label = rng.randrange(3)
        words = [rng.choice(TOPICS[label]) for _ in range(4)]
        words += [rng.choice(["the", "a", "of"]) for _ in range(2)]
        rng.shuffle(words)
        out.append((" ".join(words), label))
    return out


def mean(vectors, weights=None):
    weights = weights or [1.0] * len(vectors)
    total = sum(weights)
    return [sum(w * v[d] for v, w in zip(vectors, weights)) / total
            for d in range(len(vectors[0]))]


def logits_of(x, w, b):
    return [b[c] + sum(x[d] * w[d][c] for d in range(len(x)))
            for c in range(len(b))]


def softmax_loss(z, label):
    return math.log(sum(math.exp(v - z[label]) for v in z))


def sigmoid_loss(z, present):
    total = 0.0
    for c, v in enumerate(z):
        p = 1 / (1 + math.exp(-v))
        total -= math.log(p if c in present else 1 - p)
    return total


def numeric_gradients(tokens, rows, w, b, loss_of_logits, weights):
    """Brute force: central differences over every parameter."""
    def loss():
        if tokens:
            x = mean([rows[t] for t in tokens], weights)
        else:
            x = [0.0] * len(w)
        return loss_of_logits(logits_of(x, w, b))

    def diff(vector, i, h=1e-5):
        old = vector[i]
        vector[i] = old + h
        up = loss()
        vector[i] = old - h
        down = loss()
        vector[i] = old
        return (up - down) / (2 * h)

    return (loss(),
            {t: [diff(v, i) for i in range(len(v))] for t, v in rows.items()},
            [[diff(r, i) for i in range(len(r))] for r in w],
            [diff(b, i) for i in range(len(b))])


class Checks(unittest.TestCase):
    def assertClose(self, got, want, tol=1e-7):
        self.assertEqual(len(got), len(want))
        for g, e in zip(got, want):
            self.assertAlmostEqual(g, e, delta=tol)


class TestExamples(Checks):
    def test_untrained(self):
        model = OnlineTextClassifier(3)
        self.assertEqual(model.predict("red apple"), 0)
        self.assertClose(model.predict_proba("red apple"), [1 / 3] * 3)
        self.assertAlmostEqual(model.observe("red apple", 1), math.log(3))
        self.assertEqual(model.predict("red apple"), 1)
        self.assertEqual(model.predict("unseen words"), 1)

    def test_defaults(self):
        model = OnlineTextClassifier(2)
        self.assertEqual((model.vocab_size, model.embed_dim, model.lr),
                         (32768, 32, 0.1))
        self.assertEqual(len(model.embed_token("x")), 32)

    def test_empty_text(self):
        model = OnlineTextClassifier(2)
        self.assertEqual(model.embed_document(" ?! _ "), [0.0] * 32)
        self.assertAlmostEqual(model.observe("", 1), math.log(2))
        w, b = model.head_parameters()
        self.assertClose(b, [-0.05, 0.05])
        self.assertTrue(all(v == 0.0 for row in w for v in row))
        self.assertAlmostEqual(model.observe("", 1),
                               math.log1p(math.exp(-0.1)))

    def test_driver_reports(self):
        lines = []
        model = train_stream([("", 0)] * 5, 2, report_every=2,
                             report=lines.append, lr=1e-12)
        self.assertIsInstance(model, OnlineTextClassifier)
        self.assertEqual(lines, ["step 2: avg loss 0.6931",
                                 "step 4: avg loss 0.6931"])
        with self.assertRaises(ValueError):
            train_stream([], 2, report_every=0)

    def test_driver_averages_over_all_steps(self):
        stream = make_stream(20, 3)
        shadow = OnlineTextClassifier(3)
        losses = [shadow.observe(t, y) for t, y in stream]
        lines = []
        train_stream(stream, 3, report_every=10, report=lines.append)
        self.assertEqual(lines, [
            f"step {n}: avg loss {sum(losses[:n]) / n:.4f}" for n in (10, 20)])


class TestEdges(Checks):
    def test_bad_labels_leave_model_unchanged(self):
        model = OnlineTextClassifier(3)
        model.observe("a b", 2)
        before = (model.head_parameters(), model.embed_document("a c"))
        for bad in (-1, -3, 3, 1.0, True, "1", None):
            with self.assertRaises(ValueError, msg=repr(bad)):
                model.observe("a c", bad)
        self.assertEqual(
            before, (model.head_parameters(), model.embed_document("a c")))

    def test_bad_arguments(self):
        for kwargs in ({"num_classes": 1}, {"num_classes": 0},
                       {"num_classes": 2, "vocab_size": 0},
                       {"num_classes": 2, "embed_dim": 0},
                       {"num_classes": 2, "lr": 0},
                       {"num_classes": 2, "lr": -0.1},
                       {"num_classes": 2, "lr": float("nan")},
                       {"num_classes": 2, "lr": float("inf")}):
            with self.assertRaises(ValueError, msg=str(kwargs)):
                OnlineTextClassifier(**kwargs)

    def test_tokens(self):
        model = OnlineTextClassifier(2, vocab_size=BIG, embed_dim=4)
        pairs = [("Hello, WORLD!", ["hello", "world"]),
                 ("snake_case v2.0", ["snake", "case", "v2", "0"]),
                 ("Caf\u00e9 \u00fcber", ["caf\u00e9", "\u00fcber"])]
        for text, tokens in pairs:
            self.assertClose(model.embed_document(text),
                             mean([model.embed_token(t) for t in tokens]))
        self.assertEqual(model.embed_token("ABC"), model.embed_token("abc"))
        for bad in ("", "two words", "a_b", "hi!"):
            with self.assertRaises(ValueError):
                model.embed_token(bad)

    def test_reads_do_not_change_state_or_leak_it(self):
        model = OnlineTextClassifier(2, embed_dim=3)
        model.observe("a", 1)
        vector = model.embed_token("a")
        w, b = model.head_parameters()
        saved = (model.embed_token("a"), model.head_parameters())
        vector[0] += 5
        w[0][0] += 5
        b[0] += 5
        model.predict("a new words")
        model.predict_proba("a new words")
        self.assertEqual(saved,
                         (model.embed_token("a"), model.head_parameters()))

    def test_one_bucket_means_full_collision(self):
        model = OnlineTextClassifier(2, vocab_size=1, embed_dim=3)
        model.observe("apple", 0)
        self.assertEqual(model.embed_token("apple"), model.embed_token("zebra"))

    def test_tie_goes_to_smallest_id(self):
        model = OnlineTextClassifier(3)
        model.observe("", 2)
        # Classes 0 and 1 now have equal, lower scores than class 2.
        self.assertEqual(model.predict(""), 2)
        self.assertEqual(model.predict_proba("")[0],
                         model.predict_proba("")[1])
        self.assertEqual(OnlineTextClassifier(5).predict("q"), 0)

    def test_large_step_does_not_overflow(self):
        model = OnlineTextClassifier(2, lr=1e6)
        model.observe("", 0)
        self.assertAlmostEqual(model.observe("", 1), 1e6, delta=1)
        self.assertAlmostEqual(sum(model.predict_proba("")), 1.0)

    def test_same_result_in_another_process(self):
        # Load the file under test by path, which may not be solution.py.
        code = ("import importlib.util, sys\n"
                "s = importlib.util.spec_from_file_location('solution', sys.argv[1])\n"
                "mod = importlib.util.module_from_spec(s)\n"
                "s.loader.exec_module(mod)\n"
                "m = mod.OnlineTextClassifier(3, vocab_size=64)\n"
                "print([m.observe('red green blue red', i % 3) "
                "for i in range(6)])\n")
        outputs = {
            subprocess.run(
                [sys.executable, "-c", code, target.__file__], check=True,
                capture_output=True, text=True,
                env={**os.environ, "PYTHONHASHSEED": seed,
                     "PYTHONDONTWRITEBYTECODE": "1"}).stdout
            for seed in ("1", "2")}
        self.assertEqual(len(outputs), 1)


class TestAgainstBruteForce(Checks):
    """One step must equal parameter - step size * numeric gradient."""

    VOCAB = ["ant", "bee", "cat", "dog", "eel"]

    def check(self, model, tokens, label, loss_of_logits, lr, weights=None,
              squares=None):
        rows = {t: model.embed_token(t) for t in self.VOCAB}
        w, b = model.head_parameters()
        loss, d_rows, d_w, d_b = numeric_gradients(
            tokens, rows, w, b, loss_of_logits, weights)
        got = model.observe(" ".join(tokens), label)
        self.assertAlmostEqual(got, loss, delta=1e-9)

        def step(key, old, grad):
            if squares is None:
                return [o - lr * g for o, g in zip(old, grad)]
            total = squares.setdefault(key, [0.0] * len(old))
            out = []
            for i, (o, g) in enumerate(zip(old, grad)):
                if abs(g) < 1e-9:  # numeric noise on an unused parameter
                    g = 0.0
                total[i] += g * g
                out.append(o - lr * g / (math.sqrt(total[i]) + 1e-8))
            return out

        new_w, new_b = model.head_parameters()
        for t in self.VOCAB:
            self.assertClose(model.embed_token(t), step(t, rows[t], d_rows[t]),
                             1e-6)
        for d in range(len(w)):
            self.assertClose(new_w[d], step(d, w[d], d_w[d]), 1e-6)
        self.assertClose(new_b, step("b", b, d_b), 1e-6)

    def draw(self, rng):
        return [rng.choice(self.VOCAB) for _ in range(rng.randrange(0, 6))]

    def test_base_steps(self):
        rng = random.Random(1)
        model = OnlineTextClassifier(3, vocab_size=BIG, embed_dim=3, lr=0.7)
        for _ in range(60):
            label = rng.randrange(3)
            self.check(model, self.draw(rng), label,
                       lambda z: softmax_loss(z, label), 0.7)

    def test_per_weight_rate_steps(self):
        rng = random.Random(2)
        model = PerWeightRateClassifier(3, vocab_size=BIG, embed_dim=3, lr=0.2)
        squares = {}
        draws = [["ant", "ant", "bee"], ["cat", "dog", "eel"]]
        draws += [self.draw(rng) or ["ant"] for _ in range(15)]
        for i, tokens in enumerate(draws):
            label = i % 3
            self.check(model, tokens, label,
                       lambda z: softmax_loss(z, label), 0.2, squares=squares)

    def test_rare_word_steps(self):
        rng = random.Random(3)
        model = RareWordWeightedClassifier(3, vocab_size=BIG, embed_dim=3,
                                           lr=0.7)
        seen = []
        for _ in range(40):
            tokens, label = self.draw(rng), rng.randrange(3)
            weights = [math.log((1 + len(seen))
                                / (1 + sum(t in doc for doc in seen))) + 1
                       for t in tokens]
            if tokens:
                self.assertClose(
                    model.embed_document(" ".join(tokens)),
                    mean([model.embed_token(t) for t in tokens], weights))
            self.check(model, tokens, label,
                       lambda z: softmax_loss(z, label), 0.7, weights)
            seen.append(set(tokens))

    def test_multi_tag_steps(self):
        rng = random.Random(4)
        model = MultiTagClassifier(3, vocab_size=BIG, embed_dim=3, lr=0.5)
        for _ in range(40):
            labels = rng.sample(range(3), rng.randrange(0, 4))
            self.check(model, self.draw(rng), labels,
                       lambda z: sigmoid_loss(z, set(labels)), 0.5)


class TestLearning(Checks):
    def accuracy(self, model, data):
        return sum(model.predict(t) == y for t, y in data) / len(data)

    def test_loss_goes_down_and_generalizes(self):
        for cls in (OnlineTextClassifier, PerWeightRateClassifier,
                    RareWordWeightedClassifier, WordPairClassifier):
            model = cls(3, embed_dim=8, lr=0.5)
            losses = [model.observe(t, y) for t, y in make_stream(600, 7)]
            self.assertLess(sum(losses[-100:]) / 100, 0.2, cls.__name__)
            self.assertGreater(self.accuracy(model, make_stream(100, 8)),
                               0.95, cls.__name__)

    def test_overfits_one_batch(self):
        batch = [("alpha beta", 0), ("gamma delta", 1), ("alpha gamma", 2)]
        model = OnlineTextClassifier(3, lr=0.5)
        for _ in range(400):
            for text, label in batch:
                model.observe(text, label)
        self.assertEqual([model.predict(t) for t, _ in batch], [0, 1, 2])

    def test_seed(self):
        a, b, c = (OnlineTextClassifier(2, seed=s) for s in (5, 5, 6))
        self.assertEqual(a.embed_token("x"), b.embed_token("x"))
        self.assertNotEqual(a.embed_token("x"), c.embed_token("x"))


class TestVariants(Checks):
    def test_first_per_weight_step_has_size_lr(self):
        model = PerWeightRateClassifier(2, lr=0.3)
        model.observe("", 1)
        self.assertClose(model.head_parameters()[1], [-0.3, 0.3], 1e-6)

    def test_rare_word_counts_once_per_record(self):
        model = RareWordWeightedClassifier(2, vocab_size=BIG, embed_dim=3)
        model.observe("the the the", 0)
        model.observe("", 1)
        weights = [math.log(3 / 2) + 1, math.log(3 / 1) + 1]
        self.assertClose(
            model.embed_document("the zebra"),
            mean([model.embed_token("the"), model.embed_token("zebra")],
                 weights))

    def test_word_pairs_see_order(self):
        model = WordPairClassifier(2, vocab_size=BIG, embed_dim=8, lr=1.0)
        plain = OnlineTextClassifier(2, vocab_size=BIG, embed_dim=8)
        self.assertClose(plain.embed_document("dog bites man"),
                         plain.embed_document("man bites dog"))
        self.assertNotEqual(model.embed_document("dog bites man"),
                            model.embed_document("man bites dog"))
        self.assertClose(model.embed_document("solo"),
                         plain.embed_document("solo"))
        for _ in range(100):
            model.observe("dog bites man", 0)
            model.observe("man bites dog", 1)
        self.assertEqual(model.predict("dog bites man"), 0)
        self.assertEqual(model.predict("man bites dog"), 1)

    def test_word_pairs_exact_average(self):
        model = WordPairClassifier(2, vocab_size=BIG, embed_dim=4)
        a, b, c = (model.embed_token(t) for t in "abc")

        def pair_vector(text, left, right):
            # A two word text averages two tokens and one pair.
            return [3 * x - l - r for x, l, r in
                    zip(model.embed_document(text), left, right)]

        ab = pair_vector("a b", a, b)
        bc = pair_vector("b c", b, c)
        self.assertNotAlmostEqual(ab[0], (a[0] + b[0]) / 2, delta=1e-6)
        self.assertClose(model.embed_document("a b c"),
                         mean([a, b, c, ab, bc]))

    def test_multi_tag(self):
        model = MultiTagClassifier(3, lr=0.5)
        self.assertEqual(model.predict("x"), [])
        self.assertAlmostEqual(model.observe("x", [0, 2, 2]), 3 * math.log(2))
        self.assertEqual(model.predict("x"), [0, 2])
        for bad in ([-1], [3], [0, True]):
            with self.assertRaises(ValueError):
                model.observe("x", bad)
        big = MultiTagClassifier(2, lr=1e6)
        big.observe("", [0])
        self.assertTrue(math.isfinite(big.observe("", [1])))
        self.assertEqual(big.predict_proba(""), [0.0, 1.0])

    def test_open_labels(self):
        model = OpenLabelClassifier(lr=0.5)
        self.assertIsNone(model.predict("x"))
        self.assertEqual(model.predict_proba("x"), [])
        self.assertAlmostEqual(model.observe("goal", "sport"), 0.0)
        self.assertEqual(model.predict("anything"), "sport")
        self.assertEqual(model.predict_proba("bond"), [1.0])
        loss = model.observe("bond", "money")
        self.assertAlmostEqual(loss, math.log(2), delta=0.01)
        self.assertEqual(model.labels, ["sport", "money"])
        for _ in range(30):
            model.observe("goal", "sport")
            model.observe("bond", "money")
        self.assertEqual(model.predict("goal"), "sport")
        self.assertEqual(model.predict("bond"), "money")
        with self.assertRaises(ValueError):
            model.observe("x", -1)
        tie = OpenLabelClassifier()
        tie.observe("", "only")
        self.assertEqual(tie.predict(""), "only")


class TestAdversarial(Checks):
    def test_non_ascii_digits_are_tokens(self):
        model = OnlineTextClassifier(2, vocab_size=BIG, embed_dim=4)
        self.assertClose(
            model.embed_document("\u0661\u0662 \uff17"),
            mean([model.embed_token("\u0661\u0662"), model.embed_token("\uff17")]))

    def test_very_long_record(self):
        model = OnlineTextClassifier(2, vocab_size=8, embed_dim=2)
        self.assertAlmostEqual(model.observe("a " * 50_000, 1), math.log(2))
        self.assertClose(model.embed_document("a " * 50_000),
                         model.embed_token("a"), 1e-9)

    def test_bad_text_adds_no_label(self):
        model = OpenLabelClassifier()
        with self.assertRaises((AttributeError, TypeError)):
            model.observe(None, "ghost")
        self.assertIsNone(model.predict("x"))
        self.assertEqual(model.predict_proba("x"), [])


if __name__ == "__main__":
    unittest.main()
