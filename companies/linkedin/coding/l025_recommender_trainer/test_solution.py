import copy
import json
import math
import random
import tempfile
import unittest
from pathlib import Path

from solution import (
    FeatureTable,
    Interaction,
    MLP,
    RecommenderTrainer,
    TrainConfig,
    binary_log_loss,
    profile_to_text,
    sigmoid,
    split_indices,
)


class StubLLM:
    """Stands in for LocalLLM. The vector depends only on the text."""

    def __init__(self, dimension=4):
        self.dimension = dimension
        self.calls = []

    def vector(self, text):
        rng = random.Random(text)
        return [rng.uniform(-1, 1) for _ in range(self.dimension)]

    def generate_embeddings(self, texts):
        self.calls.append(list(texts))
        return [self.vector(t) for t in texts]


class FixedLLM:
    """Returns whatever the test gives it."""

    def __init__(self, result):
        self.result = result

    def generate_embeddings(self, texts):
        return self.result


def profile(member_id, headline="h", **extra):
    record = {
        "memberId": member_id,
        "headline": headline,
        "title": "t",
        "positions": [],
        "educations": [],
    }
    record.update(extra)
    return record


def event(member_id, item_id, label="clicked"):
    return {"memberId": member_id, "itemId": item_id, "label": label}


PROFILES = [profile(12345, "ML engineer"), profile(777, "Chef")]
ITEMS = [{"itemId": 23456, "text": "PyTorch"}, {"itemId": 34567, "text": "Knives"}]
SOURCE_EVENTS = [event(12345, 23456, "clicked"), event(12345, 34567, "skipped")]


class PipelineCase(unittest.TestCase):
    def setUp(self):
        holder = tempfile.TemporaryDirectory()
        self.addCleanup(holder.cleanup)
        self.root = Path(holder.name)
        self.number = 0

    def load(self, trainer, profiles=PROFILES, items=ITEMS, files=None):
        """Write the JSON files into a new folder and load them."""
        self.number += 1
        base = self.root / str(self.number)
        folder = base / "labels"
        folder.mkdir(parents=True)
        (base / "profiles.json").write_text(json.dumps(profiles), encoding="utf-8")
        (base / "items.json").write_text(json.dumps(items), encoding="utf-8")
        for name, records in (files or {"a.json": SOURCE_EVENTS}).items():
            (folder / name).write_text(json.dumps(records), encoding="utf-8")
        trainer.load_data(base / "profiles.json", str(base / "items.json"), folder)


class ProfileTextTests(unittest.TestCase):
    def test_example_layout(self):
        record = {
            "memberId": 1,
            "headline": "ML engineer",
            "title": "Engineer",
            "positions": [
                {"company": "Acme", "description": "Ranking",
                 "startDate": "2024-01", "endDate": None},
                {"company": "Beta", "description": None,
                 "startDate": "2020-05", "endDate": "2023-12"},
            ],
            "educations": [
                {"school": "State U", "description": "CS",
                 "startDate": "2016-09", "endDate": "2020-05"},
            ],
        }
        self.assertEqual(
            profile_to_text(record),
            "headline: ML engineer\n"
            "title: Engineer\n"
            "position: Acme | Ranking | 2024-01 to present\n"
            "position: Beta |  | 2020-05 to 2023-12\n"
            "education: State U | CS | 2016-09 to 2020-05",
        )

    def test_missing_and_null_fields(self):
        self.assertEqual(profile_to_text({"memberId": 1}), "headline: \ntitle: ")
        self.assertEqual(
            profile_to_text(profile(1, None, positions=None)), "headline: \ntitle: t"
        )

    def test_empty_end_date_is_not_present(self):
        text = profile_to_text(profile(1, positions=[
            {"company": "A", "description": "B", "startDate": "2020", "endDate": ""}, {}]))
        self.assertEqual(
            text, "headline: h\ntitle: t\nposition: A | B | 2020 to \nposition:  |  |  to present")

    def test_wrong_types(self):
        for bad in (profile(1, 5), profile(1, positions={}), profile(1, educations=["x"])):
            with self.assertRaises(ValueError):
                profile_to_text(bad)


class LoadTests(PipelineCase):
    def test_source_example(self):
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer)
        self.assertEqual(
            trainer.interactions,
            [Interaction(12345, 23456, 1), Interaction(12345, 34567, 0)],
        )
        self.assertEqual(set(trainer.profiles), {12345, 777})
        self.assertEqual(trainer.items[34567]["text"], "Knives")

    def test_folder_files_in_name_order_and_others_ignored(self):
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer, files={
            "b.json": [event(777, 23456, "skipped")],
            "a.json": [event(12345, 34567)],
            "notes.txt": "not a data file",
        })
        self.assertEqual(
            trainer.interactions, [Interaction(12345, 34567, 1), Interaction(777, 23456, 0)]
        )

    def test_unknown_labels(self):
        for label in ("Clicked", "viewed", "", None, 1, True, ["clicked"]):
            with self.subTest(label=label), self.assertRaises(ValueError):
                self.load(RecommenderTrainer(StubLLM()),
                          files={"a.json": [event(12345, 23456, label)]})

    def test_bad_ids(self):
        for bad in (None, True, 1.0, "", [1]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    self.load(RecommenderTrainer(StubLLM()), profiles=[profile(bad)])
                with self.assertRaises(ValueError):
                    self.load(RecommenderTrainer(StubLLM()),
                              files={"a.json": [event(12345, bad)]})

    def test_repeated_ids_raise(self):
        with self.assertRaises(ValueError):
            self.load(RecommenderTrainer(StubLLM()), profiles=[profile(1), profile(1)])
        with self.assertRaises(ValueError):
            self.load(RecommenderTrainer(StubLLM()), items=[ITEMS[0], ITEMS[0]])

    def test_integer_and_string_ids_differ(self):
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer, profiles=[profile(1, "int"), profile("1", "str")],
                  files={"a.json": [event("1", 23456)]})
        self.assertEqual(trainer.profiles["1"]["headline"], "str")
        self.assertEqual(trainer.interactions[0].member_id, "1")

    def test_bad_shapes(self):
        with self.assertRaises(ValueError):
            self.load(RecommenderTrainer(StubLLM()), profiles={"memberId": 1})
        with self.assertRaises(ValueError):
            self.load(RecommenderTrainer(StubLLM()), items=[{"itemId": 1, "text": None}])
        with self.assertRaises(ValueError):
            self.load(RecommenderTrainer(StubLLM()), files={"a.json": ["row"]})

    def test_failed_load_keeps_earlier_data(self):
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer)
        with self.assertRaises(ValueError):
            self.load(trainer, profiles=[profile(9)], files={"a.json": [event(9, 1, "?")]})
        self.assertEqual(set(trainer.profiles), {12345, 777})
        self.assertEqual(len(trainer.interactions), 2)

    def test_bad_profile_field_fails_at_load(self):
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer)
        for bad in (profile(777, 5), profile(777, positions={}), profile(777, educations=[3])):
            with self.assertRaises(ValueError):
                self.load(trainer, profiles=[PROFILES[0], bad])
        self.assertEqual(trainer.profiles[777]["headline"], "Chef")

    def test_subfolder_named_like_a_file_is_ignored(self):
        base = self.root / "sub"
        (base / "labels" / "old.json").mkdir(parents=True)
        (base / "p.json").write_text(json.dumps(PROFILES), encoding="utf-8")
        (base / "i.json").write_text(json.dumps(ITEMS), encoding="utf-8")
        (base / "labels" / "a.json").write_text(json.dumps(SOURCE_EVENTS), encoding="utf-8")
        trainer = RecommenderTrainer(StubLLM())
        trainer.load_data(base / "p.json", base / "i.json", base / "labels")
        self.assertEqual(len(trainer.interactions), 2)

    def test_labels_path_must_be_a_folder(self):
        file = self.root / "x.json"
        file.write_text("[]", encoding="utf-8")
        for path in (file, self.root / "absent"):
            with self.assertRaises(ValueError):
                RecommenderTrainer(StubLLM()).load_data(file, file, path)


class FeatureTests(PipelineCase):
    def test_member_vector_then_item_vector(self):
        llm = StubLLM()
        trainer = RecommenderTrainer(llm)
        self.load(trainer)
        table = trainer.prepare_features()
        member = llm.vector(profile_to_text(PROFILES[0]))
        self.assertEqual(
            table.rows, [member + llm.vector("PyTorch"), member + llm.vector("Knives")]
        )
        self.assertEqual(table.labels, [1, 0])
        self.assertEqual(table.pairs, [(12345, 23456), (12345, 34567)])
        self.assertEqual(table.skipped, 0)

    def test_each_needed_text_is_embedded_once(self):
        llm = StubLLM()
        trainer = RecommenderTrainer(llm, TrainConfig(embed_batch_size=2))
        # Items 1 and 2 share a text, and member 777 is in no interaction.
        items = [{"itemId": 1, "text": "same"}, {"itemId": 2, "text": "same"},
                 {"itemId": 3, "text": "other"}]
        self.load(trainer, items=items, files={
            "a.json": [event(12345, 1), event(12345, 2), event(12345, 3), event(12345, 1)]})
        trainer.prepare_features()
        trainer.prepare_features()
        sent = [t for call in llm.calls for t in call]
        self.assertEqual(
            sorted(sent), sorted([profile_to_text(PROFILES[0]), "same", "other"])
        )
        self.assertTrue(all(1 <= len(call) <= 2 for call in llm.calls))

    def test_reload_with_changed_text_uses_new_text(self):
        llm = StubLLM()
        trainer = RecommenderTrainer(llm)
        self.load(trainer)
        trainer.prepare_features()
        self.load(trainer, items=[{"itemId": 23456, "text": "NEW"}, ITEMS[1]])
        self.assertEqual(trainer.prepare_features().rows[0][4:], llm.vector("NEW"))

    def test_missing_ids_raise_or_skip(self):
        files = {"a.json": [event(5, 23456), event(12345, 34567, "skipped"), event(12345, 6)]}
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer, files=files)
        with self.assertRaises(ValueError):
            trainer.prepare_features()
        llm = StubLLM()
        trainer = RecommenderTrainer(llm, TrainConfig(on_missing="skip"))
        self.load(trainer, files=files)
        table = trainer.prepare_features()
        self.assertEqual(table.skipped, 2)
        self.assertEqual(table.labels, [0])
        self.assertEqual(table.pairs, [(12345, 34567)])
        self.assertEqual(table.rows[0][4:], llm.vector("Knives"))

    def test_bad_label_in_given_interactions(self):
        trainer = RecommenderTrainer(StubLLM())
        self.load(trainer)
        for label in (-1, 2, True, 0.0):
            with self.assertRaises(ValueError):
                trainer.prepare_features([Interaction(12345, 23456, label)])

    def test_ids_that_only_equal_a_known_id(self):
        # True == 1 == 1.0, so a plain dictionary lookup finds member 1.
        for mode in ("raise", "skip"):
            trainer = RecommenderTrainer(
                StubLLM(), TrainConfig(on_missing=mode, epochs=1, validation_fraction=0.0))
            self.load(trainer, profiles=[profile(1), profile(0)],
                      items=[{"itemId": 1, "text": "a"}],
                      files={"a.json": [event(1, 1), event(0, 1, "skipped")]})
            trainer.train(trainer.prepare_features())
            for bad in (True, False, 1.0, None, "", [1]):
                with self.subTest(mode=mode, bad=bad):
                    for pair in ((bad, 1), (1, bad)):
                        with self.assertRaises(ValueError):
                            trainer.prepare_features([Interaction(*pair, 1)])
                        with self.assertRaises(ValueError):
                            trainer.predict([pair])

    def test_failed_batch_is_not_stored(self):
        llm = FixedLLM([[1.0], [1.0, 2.0], [1.0, 2.0]])
        trainer = RecommenderTrainer(llm)
        self.load(trainer)
        with self.assertRaises(ValueError):
            trainer.prepare_features()
        llm.result = [[1.0, 2.0], [3.0, 4.0], [5.0, 6.0]]
        self.assertEqual(
            trainer.prepare_features().rows, [[1.0, 2.0, 3.0, 4.0], [1.0, 2.0, 5.0, 6.0]])

    def test_empty_input(self):
        llm = StubLLM()
        trainer = RecommenderTrainer(llm)
        self.load(trainer)
        self.assertEqual(trainer.prepare_features([]).rows, [])
        self.assertEqual(llm.calls, [])

    def test_bad_embedder_output(self):
        good = [0.0, 1.0]
        for result in ([good], [good, [1.0], good], [good, [math.nan, 0.0], good], [[], [], []],
                       [good, None, good], [good, [None, 1.0], good]):
            trainer = RecommenderTrainer(FixedLLM(result))
            self.load(trainer)
            with self.subTest(result=result), self.assertRaises(ValueError):
                trainer.prepare_features()

    def test_random_against_brute_force(self):
        rng = random.Random(25)
        for _ in range(60):
            profiles = [profile(m, rng.choice("abc")) for m in rng.sample(range(8), rng.randint(1, 6))]
            items = [{"itemId": i, "text": rng.choice("xyz")}
                     for i in rng.sample(range(8), rng.randint(1, 6))]
            events = [event(rng.randrange(8), rng.randrange(8), rng.choice(["clicked", "skipped"]))
                      for _ in range(rng.randint(0, 25))]
            llm = StubLLM(3)
            trainer = RecommenderTrainer(
                llm, TrainConfig(on_missing="skip", embed_batch_size=rng.randint(1, 4)))
            cut = rng.randint(0, len(events))
            self.load(trainer, profiles, items, {"0.json": events[:cut], "1.json": events[cut:]})
            table = trainer.prepare_features()

            # Brute force: scan both lists for every event, embed every time.
            rows, labels, pairs, skipped = [], [], [], 0
            for e in events:
                p = [x for x in profiles if x["memberId"] == e["memberId"]]
                i = [x for x in items if x["itemId"] == e["itemId"]]
                if not p or not i:
                    skipped += 1
                    continue
                rows.append(llm.vector(profile_to_text(p[0])) + llm.vector(i[0]["text"]))
                labels.append(1 if e["label"] == "clicked" else 0)
                pairs.append((e["memberId"], e["itemId"]))
            self.assertEqual(
                (table.rows, table.labels, table.pairs, table.skipped),
                (rows, labels, pairs, skipped))


class SplitTests(unittest.TestCase):
    def test_equal_pairs_stay_together(self):
        rng = random.Random(1)
        for seed in range(50):
            pairs = [(rng.randrange(5), rng.randrange(5)) for _ in range(rng.randint(2, 40))]
            train, valid = split_indices(pairs, 0.3, seed)
            self.assertEqual(sorted(train + valid), list(range(len(pairs))))
            self.assertEqual((train, valid), (sorted(train), sorted(valid)))
            self.assertFalse({pairs[i] for i in train} & {pairs[i] for i in valid})
            groups = len(set(pairs))
            expected = max(1, int(0.3 * groups)) if groups >= 2 else 0
            self.assertEqual(len({pairs[i] for i in valid}), expected)

    def test_sizes_at_the_edges(self):
        ten = [(i, i) for i in range(10)]
        self.assertEqual(len(split_indices(ten, 0.25, 0)[1]), 2)
        self.assertEqual(split_indices(ten, 0.0, 0), (list(range(10)), []))
        self.assertEqual(len(split_indices(ten, 0.01, 0)[1]), 1)
        self.assertEqual(len(split_indices(ten, 0.99, 0)[0]), 1)
        self.assertEqual(split_indices([(1, 1)] * 3, 0.5, 0), ([0, 1, 2], []))
        self.assertEqual(split_indices([], 0.5, 0), ([], []))

    def test_seed_and_bad_fraction(self):
        pairs = [(i, 0) for i in range(30)]
        self.assertEqual(split_indices(pairs, 0.5, 3), split_indices(pairs, 0.5, 3))
        self.assertGreater(len({tuple(split_indices(pairs, 0.5, s)[1]) for s in range(5)}), 1)
        for bad in (-0.1, 1.0, math.nan):
            with self.assertRaises(ValueError):
                split_indices(pairs, bad, 0)


def slow_logit(model, row):
    """The formula from question.md with explicit loops."""
    total = model.b2
    for j in range(len(model.w2)):
        a = model.b1[j]
        for k in range(len(row)):
            a += model.w1[j][k] * row[k]
        total += model.w2[j] * math.tanh(a)
    return total


class NetworkTests(unittest.TestCase):
    def test_loss_values(self):
        self.assertAlmostEqual(binary_log_loss([0.0], [1]), math.log(2))
        # p = 0.75 with label 1, and p = 0.25 with label 0
        self.assertAlmostEqual(
            binary_log_loss([math.log(3), -math.log(3)], [1, 0]), -math.log(0.75))
        self.assertAlmostEqual(
            binary_log_loss([math.log(3), 0.0], [0, 1]), (math.log(4) + math.log(2)) / 2)

    def test_extreme_logits(self):
        self.assertEqual(binary_log_loss([1000.0], [0]), 1000.0)
        self.assertEqual(binary_log_loss([-1000.0], [1]), 1000.0)
        self.assertEqual(binary_log_loss([1000.0, -1000.0], [1, 0]), 0.0)
        self.assertEqual((sigmoid(1000.0), sigmoid(-1000.0), sigmoid(0.0)), (1.0, 0.0, 0.5))

    def test_forward_matches_formula(self):
        rng = random.Random(4)
        model = MLP(3, 5, seed=2)
        model.b1 = [rng.uniform(-1, 1) for _ in range(5)]
        model.b2 = 0.7
        rows = [[rng.uniform(-2, 2) for _ in range(3)] for _ in range(6)]
        for got, row in zip(model.forward(rows), rows):
            self.assertAlmostEqual(got, slow_logit(model, row), places=12)

    def test_start_values(self):
        first, same, other = MLP(3, 4, 1), MLP(3, 4, 1), MLP(3, 4, 2)
        self.assertEqual((first.w1, first.w2), (same.w1, same.w2))
        self.assertNotEqual(first.w1, other.w1)
        self.assertEqual(len({tuple(row) for row in first.w1}), 4)

    def test_gradients_against_finite_differences(self):
        rng = random.Random(9)
        for trial in range(15):
            d, h, n = rng.randint(1, 4), rng.randint(1, 4), rng.randint(1, 5)
            model = MLP(d, h, trial)
            model.b1 = [rng.uniform(-1, 1) for _ in range(h)]
            model.b2 = rng.uniform(-1, 1)
            rows = [[rng.uniform(-2, 2) for _ in range(d)] for _ in range(n)]
            labels = [rng.randint(0, 1) for _ in range(n)]
            before = copy.deepcopy((model.w1, model.b1, model.w2, model.b2))
            loss, grad = model.loss_and_gradients(rows, labels)
            self.assertEqual((model.w1, model.b1, model.w2, model.b2), before)

            def slow_loss():
                total = 0.0
                for row, y in zip(rows, labels):
                    p = 1 / (1 + math.exp(-slow_logit(model, row)))
                    total -= math.log(p if y == 1 else 1 - p)
                return total / n

            self.assertAlmostEqual(loss, slow_loss(), places=10)
            eps = 1e-5
            places = [(model.b1, grad.b1, j) for j in range(h)]
            places += [(model.w2, grad.w2, j) for j in range(h)]
            places += [(model.w1[j], grad.w1[j], k) for j in range(h) for k in range(d)]
            for values, slopes, at in places:
                old = values[at]
                values[at] = old + eps
                up = slow_loss()
                values[at] = old - eps
                down = slow_loss()
                values[at] = old
                self.assertAlmostEqual(slopes[at], (up - down) / (2 * eps), places=7)
            old = model.b2
            model.b2 = old + eps
            up = slow_loss()
            model.b2 = old - eps
            down = slow_loss()
            model.b2 = old
            self.assertAlmostEqual(grad.b2, (up - down) / (2 * eps), places=7)

    def test_update_rule_and_small_step_lowers_loss(self):
        rows, labels = [[1.0, -0.5], [-1.0, 2.0], [0.3, 0.3]], [1, 0, 1]
        model = MLP(2, 3, 0)
        old = copy.deepcopy(model)
        loss, grad = model.loss_and_gradients(rows, labels)
        model.apply_gradients(grad, 0.01)
        for j in range(3):
            self.assertAlmostEqual(model.b1[j], old.b1[j] - 0.01 * grad.b1[j], places=14)
            self.assertAlmostEqual(model.w2[j], old.w2[j] - 0.01 * grad.w2[j], places=14)
            for k in range(2):
                self.assertAlmostEqual(
                    model.w1[j][k], old.w1[j][k] - 0.01 * grad.w1[j][k], places=14)
        self.assertAlmostEqual(model.b2, old.b2 - 0.01 * grad.b2, places=14)
        self.assertLess(model.loss_and_gradients(rows, labels)[0], loss)

    def test_bad_input(self):
        model = MLP(2, 2)
        for rows, labels in (([[1.0]], [1]), ([[1.0, 2.0]], [-1]), ([[1.0, 2.0]], [2]),
                             ([[1.0, 2.0]], [True]), ([[1.0, 2.0]], [1, 0]), ([], [])):
            with self.subTest(rows=rows, labels=labels), self.assertRaises(ValueError):
                model.loss_and_gradients(rows, labels)
        for sizes in ((0, 1), (1, 0)):
            with self.assertRaises(ValueError):
                MLP(*sizes)
        with self.assertRaises(ValueError):
            binary_log_loss([], [])


def xor_table(copies=1):
    """A target that a model without a hidden layer cannot fit."""
    rows = [[0.0, 0.0], [0.0, 1.0], [1.0, 0.0], [1.0, 1.0]]
    return FeatureTable(rows * copies, [0, 1, 1, 0] * copies,
                        [(int(a), int(b)) for a, b in rows] * copies)


class TrainTests(PipelineCase):
    def test_overfits_a_small_nonlinear_batch(self):
        trainer = RecommenderTrainer(StubLLM(), TrainConfig(
            epochs=1500, validation_fraction=0.0, learning_rate=0.3, batch_size=4))
        history = trainer.train(xor_table())
        self.assertEqual(len(history.train_loss), 1500)
        self.assertEqual(history.validation_loss, [])
        self.assertLess(history.train_loss[-1], 0.05)

    def test_same_seed_same_result(self):
        table = xor_table(3)
        config = TrainConfig(epochs=5, batch_size=2)
        one = RecommenderTrainer(StubLLM(), config).train(table)
        two = RecommenderTrainer(StubLLM(), config).train(table)
        self.assertEqual(one, two)
        self.assertEqual(len(one.validation_loss), 5)

    def test_validation_rows_do_not_affect_the_model(self):
        rng = random.Random(3)
        pairs = [(i, 0) for i in range(20)]
        rows = [[rng.gauss(5, 2), rng.gauss(0, 1)] for _ in pairs]
        labels = [rng.randint(0, 1) for _ in pairs]
        config = TrainConfig(epochs=4, batch_size=3)
        held_out = split_indices(pairs, config.validation_fraction, config.seed)[1]
        changed_rows, changed_labels = copy.deepcopy(rows), list(labels)
        for i in held_out:
            changed_rows[i] = [100.0, -100.0]
            changed_labels[i] = 1 - labels[i]
        a, b = RecommenderTrainer(StubLLM(), config), RecommenderTrainer(StubLLM(), config)
        first = a.train(FeatureTable(rows, labels, pairs))
        second = b.train(FeatureTable(changed_rows, changed_labels, pairs))
        self.assertEqual(first.train_loss, second.train_loss)
        self.assertEqual((a.model.w1, a.model.b2), (b.model.w1, b.model.b2))
        self.assertNotEqual(first.validation_loss, second.validation_loss)

    def test_last_short_batch_is_used(self):
        table = xor_table()

        def run(size):
            config = TrainConfig(epochs=1, batch_size=size, validation_fraction=0.0)
            trainer = RecommenderTrainer(StubLLM(), config)
            trainer.train(table)
            return trainer.model.w1
        self.assertNotEqual(run(3), run(4))
        self.assertEqual(run(4), run(99))
        # The only batch is shorter than batch_size, so dropping it trains nothing.
        one = FeatureTable([[1.0, 2.0]], [1], [(1, 1)])
        trainer = RecommenderTrainer(
            StubLLM(), TrainConfig(epochs=30, batch_size=16))
        losses = trainer.train(one).train_loss
        self.assertLess(losses[-1], losses[0])

    def test_input_table_is_not_changed(self):
        table = xor_table(2)
        saved = copy.deepcopy(table)
        RecommenderTrainer(StubLLM(), TrainConfig(epochs=2)).train(table)
        self.assertEqual(table, saved)

    def test_scaling_works_at_very_small_and_very_large_values(self):
        for size in (1e-12, 1.0, 1e200):
            with self.subTest(size=size):
                trainer = RecommenderTrainer(StubLLM(), TrainConfig(
                    epochs=200, validation_fraction=0.0, learning_rate=0.3))
                table = FeatureTable([[size, 0.1], [-size, 0.1]], [1, 0], [(1, 1), (1, 2)])
                self.assertLess(trainer.train(table).train_loss[-1], 0.05)

    def test_bad_tables(self):
        for table in (
            FeatureTable([], [], []),
            FeatureTable([[1.0]], [1, 0], [(1, 1)]),
            FeatureTable([[1.0]], [1], []),
            FeatureTable([[1.0]], [-1], [(1, 1)]),
            FeatureTable([[math.nan]], [1], [(1, 1)]),
            FeatureTable([[math.inf]], [1], [(1, 1)]),
            FeatureTable([[1.0], [1.0, 2.0]], [1, 0], [(1, 1), (1, 2)]),
        ):
            with self.subTest(table=table), self.assertRaises(ValueError):
                RecommenderTrainer(StubLLM()).train(table)

    def test_end_to_end_ranks_clicked_above_skipped(self):
        trainer = RecommenderTrainer(StubLLM(), TrainConfig(
            epochs=300, validation_fraction=0.0, learning_rate=0.3))
        self.load(trainer, files={"a.json": SOURCE_EVENTS + [
            event(777, 23456, "skipped"), event(777, 34567, "clicked")]})
        with self.assertRaises(RuntimeError):
            trainer.predict([(12345, 23456)])
        trainer.train(trainer.prepare_features())
        p = trainer.predict([(12345, 23456), (12345, 34567), (777, 23456), (777, 34567)])
        self.assertGreater(min(p[0], p[3]), 0.8)
        self.assertLess(max(p[1], p[2]), 0.2)
        self.assertEqual(trainer.predict([]), [])
        with self.assertRaises(ValueError):
            trainer.predict([(12345, -1)])

    def test_prediction_agrees_with_reported_loss(self):
        trainer = RecommenderTrainer(StubLLM(), TrainConfig(epochs=3, validation_fraction=0.0))
        self.load(trainer)
        history = trainer.train(trainer.prepare_features())
        p = trainer.predict([(12345, 23456), (12345, 34567)])
        self.assertAlmostEqual(
            history.train_loss[-1], -(math.log(p[0]) + math.log(1 - p[1])) / 2, places=9)


class ConfigTests(unittest.TestCase):
    def test_bad_settings(self):
        for bad in ({"hidden_size": 0}, {"epochs": 0}, {"batch_size": -1},
                    {"embed_batch_size": 0}, {"batch_size": 2.0}, {"learning_rate": 0.0},
                    {"learning_rate": math.nan}, {"validation_fraction": 1.0},
                    {"validation_fraction": -0.1}, {"on_missing": "ignore"},
                    {"learning_rate": None}, {"learning_rate": True},
                    {"learning_rate": math.inf}, {"validation_fraction": "0.2"},
                    {"validation_fraction": False}, {"seed": 1.5}, {"seed": None}):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                TrainConfig(**bad)


if __name__ == "__main__":
    unittest.main()
