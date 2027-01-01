import itertools
import math
import random
import unittest

from solution import (
    annotator_scores,
    attention_cost,
    auroc,
    cohen_kappa,
    compare_pipelines,
    confusion_counts,
    conv2d_cost,
    f1_score,
    filter_bad_annotators,
    find_bad_annotators,
    group_annotations,
    label_confidences,
    majority_vote,
    matmul_cost,
    pairwise_agreement,
    predict_scores,
    resample_balanced,
    select_examples,
    train_classifier,
    weighted_targets,
)

# Example 1 of question.md.
SMALL = [{"a": 1, "b": 1, "c": 0}, {"a": 0, "b": 0, "c": 0},
         {"a": 1, "b": 1, "c": 1}, {"a": 0, "b": 0, "c": 1}]

# Example 3 of question.md. At a cut of 0.6, all three scores are too low at first.
CONTAMINATED = [{"a": 1, "b": 1, "c": 0}, {"a": 1, "b": 1, "c": 0}, {"a": 0, "b": 0, "c": 1},
                {"a": 0, "b": 0, "c": 1}, {"a": 1, "b": 0, "c": 0}, {"a": 0, "b": 0, "c": 0},
                {"a": 0, "b": 1, "c": 0}]


def random_matrix(rng, names="abcde", size=12, present=0.8):
    return [{name: rng.randint(0, 1) for name in names if rng.random() < present}
            for _ in range(rng.randint(0, size))]


def reference_scores(matrix, min_support=1):
    """Recount the other votes from scratch for every annotator and every example."""
    names = []
    for votes in matrix:
        names += [name for name in votes if name not in names]
    result = {}
    for name in names:
        hits = {0: [], 1: []}
        for votes in matrix:
            if name in votes:
                others = [label for other, label in votes.items() if other != name]
                ones, zeros = others.count(1), others.count(0)
                if ones != zeros:
                    truth = 1 if ones > zeros else 0
                    hits[truth].append(votes[name] == truth)
        rates = [sum(h) / len(h) for h in hits.values() if h]
        enough = len(hits[0]) + len(hits[1]) >= min_support
        result[name] = sum(rates) / len(rates) if enough else None
    return result


def make_data(seed, annotators, n=200, d=20, n_test=500):
    """annotators maps a name to (chance of 1 when the truth is 1, chance of 1 when it is 0)."""
    rng = random.Random(seed)
    direction = [rng.gauss(0, 1) for _ in range(d)]

    def draw(count):
        rows = [[rng.gauss(0, 1) for _ in range(d)] for _ in range(count)]
        return rows, [int(sum(w * x for w, x in zip(direction, row)) > 0) for row in rows]

    rows, truth = draw(n)
    test_rows, test_labels = draw(n_test)
    matrix = [{name: int(rng.random() < rates[1 - label]) for name, rates in annotators.items()}
              for label in truth]
    return rows, matrix, test_rows, test_labels


class GroupingAndVotes(unittest.TestCase):
    def test_groups_records_and_keeps_order(self):
        records = [("x2", "a", 1), ("x1", "a", 0), ("x2", "b", 0)]
        grouped = group_annotations(records)
        self.assertEqual(grouped, {"x2": {"a": 1, "b": 0}, "x1": {"a": 0}})
        self.assertEqual(list(grouped), ["x2", "x1"])
        self.assertEqual(group_annotations([]), {})

    def test_duplicate_record_is_an_error(self):
        for second in (0, 1):
            with self.assertRaises(ValueError):
                group_annotations([("x", "a", 1), ("x", "a", second)])

    def test_bad_labels_are_errors(self):
        for label in (-1, 2, True, 1.0, "1", None):
            with self.subTest(label=label):
                with self.assertRaises(ValueError):
                    group_annotations([("x", "a", label)])
                with self.assertRaises(ValueError):
                    majority_vote({"a": label})
                with self.assertRaises(ValueError):
                    annotator_scores([{"a": label, "b": 1}])

    def test_majority_vote(self):
        self.assertEqual(majority_vote({"a": 1, "b": 1, "c": 0}), 1)
        self.assertEqual(majority_vote({"a": 0, "b": 1, "c": 0}), 0)
        self.assertIsNone(majority_vote({"a": 0, "b": 1}))
        self.assertIsNone(majority_vote({}))


class Scores(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(annotator_scores(SMALL), {"a": 1.0, "b": 1.0, "c": 0.5})
        self.assertEqual(find_bad_annotators(SMALL), ["c"])
        cleaned = filter_bad_annotators(SMALL, ["c"])
        self.assertEqual([majority_vote(votes) for votes in cleaned], [1, 0, 1, 0])

    def test_constant_annotator_gets_no_credit_for_the_common_class(self):
        matrix = [{"a": 0, "b": 0, "c": 0}] * 9 + [{"a": 1, "b": 1, "c": 0}]
        self.assertEqual(annotator_scores(matrix)["c"], 0.5)

    def test_support_boundary(self):
        self.assertEqual(annotator_scores(SMALL, min_support=2)["a"], 1.0)  # two examples count
        self.assertIsNone(annotator_scores(SMALL, min_support=3)["a"])
        self.assertEqual(annotator_scores(SMALL, min_support=4)["c"], 0.5)
        self.assertIsNone(annotator_scores([{"a": 1}])["a"])
        self.assertEqual(annotator_scores([]), {})
        with self.assertRaises(ValueError):
            annotator_scores(SMALL, min_support=0)

    def test_random_against_recount(self):
        rng = random.Random(4)
        for _ in range(400):
            matrix = random_matrix(rng)
            support = rng.randint(1, 4)
            got, want = annotator_scores(matrix, support), reference_scores(matrix, support)
            self.assertEqual(list(got), list(want))
            for name in want:
                if want[name] is None:
                    self.assertIsNone(got[name])
                else:
                    self.assertAlmostEqual(got[name], want[name])


class Finding(unittest.TestCase):
    def test_example_3_scores_again_after_each_removal(self):
        scores = annotator_scores(CONTAMINATED)
        self.assertAlmostEqual(scores["a"], 0.5)
        self.assertAlmostEqual(scores["b"], 0.5)
        self.assertAlmostEqual(scores["c"], 1 / 6)
        self.assertEqual(find_bad_annotators(CONTAMINATED, 0.6), ["c"])

    def test_score_equal_to_the_cut_stays(self):
        self.assertEqual(find_bad_annotators(SMALL, 0.5), [])
        self.assertEqual(find_bad_annotators(SMALL, 0.51), ["c"])

    def test_exact_mean_at_the_cut_stays(self):
        # c matches 3 of 5 zeros and 7 of 10 ones, so the score is exactly 0.65.
        matrix = [{"a": 0, "b": 0, "c": int(i >= 3)} for i in range(5)]
        matrix += [{"a": 1, "b": 1, "c": int(i < 7)} for i in range(10)]
        self.assertEqual(annotator_scores(matrix), {"a": 1.0, "b": 1.0, "c": 0.65})
        self.assertEqual(find_bad_annotators(matrix, 0.65), [])
        self.assertEqual(find_bad_annotators(matrix, 0.651), ["c"])

    def test_exact_tie_from_different_fractions(self):
        # a and c both score exactly 5/12, from different pairs of shares.
        rows = ["1011", "1101", "1101", "1011", "1000", "1100", "1111", "0011", "1010"]
        matrix = [dict(zip("abcd", map(int, row))) for row in rows]
        scores = annotator_scores(matrix)
        self.assertEqual(scores["a"], scores["c"])
        self.assertEqual(find_bad_annotators(matrix, 0.65), ["a", "b"])

    def test_two_annotators_are_never_judged(self):
        self.assertEqual(find_bad_annotators([{"a": 0, "b": 1}] * 5, 1.0), [])

    def test_tie_removes_the_first_annotator(self):
        flips = {"g1": 1, "g2": 1, "g3": 1, "z": 0, "y": 0}
        matrix = [flips, {name: 1 - label for name, label in flips.items()}]
        self.assertEqual(find_bad_annotators(matrix), ["z", "y"])

    def test_min_keep(self):
        flips = {"g1": 1, "g2": 1, "g3": 1, "z": 0, "y": 0}
        self.assertEqual(find_bad_annotators([flips], min_keep=4), ["z"])
        self.assertEqual(find_bad_annotators([flips], min_keep=5), [])

    def test_none_never_removes(self):
        matrix = SMALL + [{"d": 1}]
        self.assertEqual(find_bad_annotators(matrix), ["c"])
        self.assertEqual(find_bad_annotators(SMALL, min_support=5), [])
        self.assertEqual(find_bad_annotators([]), [])

    def test_a_bad_majority_blames_the_good_annotator(self):
        # b and c copy each other and are always wrong, so the reference itself is wrong.
        truth = [1, 0, 1, 0]
        matrix = [{"a": label, "b": 1 - label, "c": 1 - label} for label in truth]
        self.assertEqual(annotator_scores(matrix), {"a": 0.0, "b": None, "c": None})
        self.assertEqual(find_bad_annotators(matrix), ["a"])

    def test_bad_arguments(self):
        for kwargs in ({"min_score": -0.1}, {"min_score": 1.1}, {"min_score": math.nan},
                       {"min_keep": 1}, {"min_support": 0}):
            with self.subTest(kwargs=kwargs), self.assertRaises(ValueError):
                find_bad_annotators(SMALL, **kwargs)

    def test_random_against_reference_loop(self):
        rng = random.Random(9)
        for _ in range(300):
            matrix = random_matrix(rng)
            cut, keep = rng.choice([0.3, 0.5, 0.6, 0.8]), rng.randint(2, 4)
            want, left = [], [dict(votes) for votes in matrix]
            while True:
                scores = reference_scores(left)
                low = [(round(s, 12), i, name) for i, (name, s) in enumerate(scores.items())
                       if s is not None]
                if len(scores) <= keep or not low or min(low)[0] >= cut:
                    break
                want.append(min(low)[2])
                left = [{k: v for k, v in votes.items() if k != want[-1]} for votes in left]
            self.assertEqual(find_bad_annotators(matrix, cut, min_keep=keep), want)

    def test_filter_keeps_length_and_input(self):
        matrix = [{"a": 1, "b": 0}, {"b": 1}]
        self.assertEqual(filter_bad_annotators(matrix, ["b", "nobody"]), [{"a": 1}, {}])
        self.assertEqual(matrix, [{"a": 1, "b": 0}, {"b": 1}])


class Agreement(unittest.TestCase):
    def test_pairwise(self):
        table = pairwise_agreement(SMALL + [{"d": 1}])
        self.assertEqual(table, {("a", "b"): 1.0, ("b", "a"): 1.0, ("a", "c"): 0.5,
                                 ("c", "a"): 0.5, ("b", "c"): 0.5, ("c", "b"): 0.5})

    def test_kappa(self):
        matrix = [{"a": 1, "b": 1}, {"a": 1, "b": 0}, {"a": 0, "b": 0}, {"a": 0, "b": 0}, {"a": 1}]
        self.assertAlmostEqual(cohen_kappa(matrix, "a", "b"), 0.5)
        self.assertAlmostEqual(cohen_kappa([{"a": 1, "b": 0}, {"a": 0, "b": 1}], "a", "b"), -1.0)
        self.assertIsNone(cohen_kappa([{"a": 1, "b": 1}], "a", "b"))
        self.assertIsNone(cohen_kappa([{"a": 1}, {"b": 1}], "a", "b"))
        # High raw agreement with a constant annotator is worth nothing.
        constant = [{"a": 0, "b": 0}] * 9 + [{"a": 1, "b": 0}]
        self.assertAlmostEqual(cohen_kappa(constant, "a", "b"), 0.0)


class KeepingMoreData(unittest.TestCase):
    def test_weighted_targets(self):
        targets = weighted_targets(
            [{"a": 1, "c": 0}, {"a": 1, "b": 1}, {"a": 1, "b": 0}, {"f": 0}, {"unknown": 1}, {}],
            {"a": 0.9, "b": 0.9, "c": 0.5, "f": 0.1, "unknown": None})
        for got, want in zip(targets, [0.9, 81 / 82, 0.5, 0.9, 0.5]):
            self.assertAlmostEqual(got, want)
        self.assertIsNone(targets[5])

    def test_weighted_targets_clip(self):
        self.assertAlmostEqual(weighted_targets([{"a": 1}], {"a": 1.0})[0], 0.99)
        self.assertAlmostEqual(weighted_targets([{"a": 1}], {"a": 0.0}, clip=0.2)[0], 0.2)
        for clip in (0.0, 0.5):
            with self.assertRaises(ValueError):
                weighted_targets([{"a": 1}], {"a": 1.0}, clip=clip)
        with self.assertRaises(ValueError):
            weighted_targets([{"a": 1}], {"a": 1.5})

    def test_weighted_targets_against_bayes_rule(self):
        rng = random.Random(2)
        for _ in range(200):
            scores = {name: rng.uniform(0.05, 0.95) for name in "abcd"}
            votes = {name: rng.randint(0, 1) for name in "abcd"}
            like = [math.prod(scores[k] if v == truth else 1 - scores[k] for k, v in votes.items())
                    for truth in (0, 1)]
            self.assertAlmostEqual(weighted_targets([votes], scores)[0], like[1] / sum(like))

    def test_select_examples(self):
        confidences = [0.9, 0.2, None, 0.5, 0.2]
        self.assertEqual(select_examples(confidences, 0.5), [0, 3])
        self.assertEqual(select_examples(confidences, 0.5, 0.4), [0, 3, 4])
        self.assertEqual(select_examples(confidences, 0.5, 0.39), [0, 1, 3, 4])
        self.assertEqual(select_examples(confidences, 0.5, 0.0), [0, 1, 2, 3, 4])
        self.assertEqual(select_examples([], 0.5), [])
        for args in (([0.5], 2.0), ([0.5], 0.5, 1.5), ([-0.1], 0.5)):
            with self.assertRaises(ValueError):
                select_examples(*args)

    def test_budget_survives_float_error(self):
        self.assertEqual(len(select_examples([0.0] * 100, 0.5, 0.29)), 71)

    def test_label_confidences_finds_a_flipped_label(self):
        rows = [[float(x)] for x in (-3, 3, -2, 2, -4, 4, -3, 3, -2, 2)]
        labels = [0, 1, 0, 1, 0, 0, 0, 1, 0, 1]  # index 5 is wrong
        confidences = label_confidences(rows, labels, folds=5)
        self.assertEqual(min(range(10), key=confidences.__getitem__), 5)
        self.assertLess(confidences[5], 0.5)
        self.assertEqual(select_examples(confidences, 0.5), [0, 1, 2, 3, 4, 6, 7, 8, 9])

    def test_label_confidences_never_trains_on_the_judged_example(self):
        rows, labels = [[1.0], [2.0], [-1.0], [4.0]], [1, 0, 0, 1]
        want = []
        for i in range(4):
            others = [j for j in range(4) if j != i]
            model = train_classifier([rows[j] for j in others], [labels[j] for j in others], steps=7)
            p = predict_scores(model, [rows[i]])[0]
            want.append(p if labels[i] else 1 - p)
        for got, value in zip(label_confidences(rows, labels, folds=4, steps=7), want):
            self.assertAlmostEqual(got, value)
        for folds in (1, 5):
            with self.assertRaises(ValueError):
                label_confidences(rows, labels, folds=folds)


class Classifier(unittest.TestCase):
    def test_one_step_by_hand(self):
        weights, bias = train_classifier([[0.0], [2.0]], [0, 1], lr=1.0, steps=1)
        self.assertAlmostEqual(weights[0], 0.5)
        self.assertAlmostEqual(bias, 0.0)

    def test_soft_target_is_reached(self):
        model = train_classifier([[0.0]], [0.25], lr=1.0, steps=500)
        self.assertAlmostEqual(predict_scores(model, [[0.0]])[0], 0.25, places=6)

    def test_penalty_shrinks_weights_and_spares_the_bias(self):
        free = train_classifier([[1.0], [-1.0]], [1, 0])[0][0]
        held = train_classifier([[1.0], [-1.0]], [1, 0], l2=1.0)[0][0]
        self.assertLess(0, held)
        self.assertLess(held, free)
        bias = train_classifier([[0.0]], [0.9], lr=1.0, steps=500, l2=5.0)[1]
        self.assertAlmostEqual(bias, math.log(9), places=5)

    def test_extreme_scores_do_not_overflow(self):
        self.assertEqual(predict_scores(([1.0], 0.0), [[1e4], [-1e4]]), [1.0, 0.0])

    def test_bad_input(self):
        for args in (([], []), ([[1.0]], []), ([[1.0], [1.0, 2.0]], [0, 1]),
                     ([[math.nan]], [1]), ([[1.0]], [1.5])):
            with self.subTest(args=args), self.assertRaises(ValueError):
                train_classifier(*args)
        with self.assertRaises(ValueError):
            train_classifier([[1.0]], [1], lr=0)
        with self.assertRaises(ValueError):
            predict_scores(([1.0], 0.0), [[1.0, 2.0]])

    def test_resample(self):
        rows, targets = [[1], [2], [3], [4]], [0.1, 0.9, 0.2, 0.0]
        new_rows, new_targets = resample_balanced(rows, targets, seed=3)
        self.assertEqual(new_rows, rows + [[2], [2]])
        self.assertEqual(new_targets, targets + [0.9, 0.9])
        self.assertEqual(resample_balanced([[1], [2]], [0.5, 0.0]), ([[1], [2]], [0.5, 0.0]))
        self.assertEqual(resample_balanced([[1], [2]], [1, 1]), ([[1], [2]], [1, 1]))
        self.assertEqual(resample_balanced([[1], [2], [3]], [0.5, 0.5, 0.0])[0], [[1], [2], [3], [3]])
        self.assertEqual(resample_balanced([], []), ([], []))


class Metrics(unittest.TestCase):
    labels, scores = [1, 0, 1, 0], [0.9, 0.9, 0.4, 0.1]

    def test_example_2(self):
        self.assertEqual(confusion_counts(self.labels, self.scores, 0.5), (1, 1, 1, 1))
        self.assertAlmostEqual(f1_score(self.labels, self.scores, 0.5), 0.5)
        self.assertEqual(confusion_counts(self.labels, self.scores, 0.4), (2, 1, 0, 1))
        self.assertAlmostEqual(f1_score(self.labels, self.scores, 0.4), 0.8)
        self.assertAlmostEqual(auroc(self.labels, self.scores), 0.625)

    def test_edges(self):
        self.assertEqual(f1_score([1, 0], [0.1, 0.1]), 0.0)  # no positive prediction
        self.assertEqual(f1_score([0, 0], [0.1, 0.1]), 0.0)  # no positive anywhere
        self.assertIsNone(auroc([1, 1], [0.1, 0.2]))
        self.assertIsNone(auroc([0], [0.1]))
        self.assertIsNone(auroc([], []))
        self.assertEqual(auroc([0, 1, 1], [0.3, 0.3, 0.3]), 0.5)
        for function in (f1_score, auroc):
            for args in (([1], []), ([2, 0], [0.1, 0.2]), ([-1, 1], [0.1, 0.2]), ([1, 0], [math.nan, 0.1])):
                with self.assertRaises(ValueError):
                    function(*args)

    def test_auroc_against_all_pairs(self):
        rng = random.Random(7)
        for _ in range(400):
            n = rng.randint(2, 15)
            labels = [rng.randint(0, 1) for _ in range(n)]
            scores = [rng.randint(0, 5) / 5 for _ in range(n)]  # many ties
            pairs = [(p, q) for p, x in zip(scores, labels) if x for q, y in zip(scores, labels) if not y]
            if not pairs:
                self.assertIsNone(auroc(labels, scores))
                continue
            wins = sum(1.0 if p > q else 0.5 if p == q else 0.0 for p, q in pairs)
            self.assertAlmostEqual(auroc(labels, scores), wins / len(pairs))


class Pipeline(unittest.TestCase):
    def test_filtering_beats_the_baseline_on_average(self):
        # The chances of the label 1 are given for true class 1 and for true class 0.
        good = {"a": (0.9, 0.1), "b": (0.9, 0.1)}
        for kind, rates in {"flips": (0.1, 0.9), "mostly ones": (1.0, 0.95), "coin": (0.5, 0.5)}.items():
            with self.subTest(kind=kind):
                gain_f1 = gain_auroc = 0.0
                for seed in range(8):
                    data = make_data(seed, {**good, "c": rates})
                    report = compare_pipelines(*data, steps=40)
                    self.assertEqual(report["bad"], ["c"])
                    gain_f1 += report["filtered"]["f1"] - report["baseline"]["f1"]
                    gain_auroc += report["filtered"]["auroc"] - report["baseline"]["auroc"]
                self.assertGreater(gain_f1 / 8, 0.01)
                self.assertGreater(gain_auroc / 8, 0.005)

    def test_counts(self):
        matrix = SMALL + [{"a": 1, "b": 0, "c": 1}]
        rows = [[1.0], [-1.0], [2.0], [-2.0], [0.0]]
        report = compare_pipelines(rows, matrix, [[1.0], [-1.0]], [1, 0], min_score=0.6, steps=20)
        self.assertEqual(report["bad"], ["c"])
        self.assertEqual(report["baseline"]["labels_kept"], 15)
        self.assertEqual(report["baseline"]["rows_used"], 5)
        self.assertEqual(report["filtered"]["labels_kept"], 10)
        self.assertEqual(report["filtered"]["rows_used"], 4)  # the last example is now a tie
        self.assertEqual(report["weighted"]["rows_used"], 5)
        self.assertEqual(report["filtered"]["auroc"], 1.0)

    def test_no_bad_annotator_means_no_change(self):
        rows, matrix, test_rows, test_labels = make_data(1, {k: (1.0, 0.0) for k in "abc"}, n=40, d=3)
        report = compare_pipelines(rows, matrix, test_rows, test_labels, resample=True, seed=5)
        self.assertEqual(report["bad"], [])
        self.assertEqual(report["baseline"], report["filtered"])

    def test_resampling_changes_training_but_not_the_counts(self):
        rows = [[1.0], [2.0], [-1.0], [0.5], [1.5]]
        matrix = [{k: label for k in "abc"} for label in (1, 1, 0, 1, 1)]
        plain = compare_pipelines(rows, matrix, [[0.1], [-0.1]], [1, 0], steps=1)
        even = compare_pipelines(rows, matrix, [[0.1], [-0.1]], [1, 0], steps=1, resample=True)
        self.assertEqual(plain["baseline"]["rows_used"], even["baseline"]["rows_used"])
        self.assertAlmostEqual(plain["baseline"]["f1"], 2 / 3)  # the bias calls both rows positive
        self.assertAlmostEqual(even["baseline"]["f1"], 1.0)

    def test_length_mismatch(self):
        with self.assertRaises(ValueError):
            compare_pipelines([[1.0]], SMALL, [[1.0]], [1])


def count_matmul(a_shape, b_shape):
    """Run the plain loops of a batched product and count the multiplications."""
    *batch_a, n, inner = a_shape
    *batch_b, _, p = b_shape
    length = max(len(batch_a), len(batch_b))
    batch_a = [1] * (length - len(batch_a)) + batch_a
    batch_b = [1] * (length - len(batch_b)) + batch_b
    batch = [max(x, y) for x, y in zip(batch_a, batch_b)]
    count, cells = 0, set()
    for index in itertools.product(*map(range, batch), range(n), range(p)):
        cells.add(index)
        for _ in range(inner):
            count += 1
    return (*batch, n, p), count, len(cells)


def count_conv(batch, cin, cout, height, width, kernel, stride, padding, groups):
    """Slide the kernel over the padded input and count the multiplications."""
    tops = [y for y in range(-padding, height + padding, stride) if y + kernel <= height + padding]
    lefts = [x for x in range(-padding, width + padding, stride) if x + kernel <= width + padding]
    count = 0
    for _ in itertools.product(range(batch), range(cout), tops, lefts):
        for _ in itertools.product(range(cin // groups), range(kernel), range(kernel)):
            count += 1
    return (batch, cout, len(tops), len(lefts)), count


class TensorCosts(unittest.TestCase):
    def test_question_examples(self):
        self.assertEqual(matmul_cost((2, 3), (3, 4)), ((2, 4), 24))
        self.assertEqual(matmul_cost((8, 2, 3), (3, 4)), ((8, 2, 4), 192))
        self.assertEqual(attention_cost(1, 10, 8, 2), (4160, 200))
        self.assertEqual(conv2d_cost(1, 3, 16, 32, 32, 3, padding=1), ((1, 16, 32, 32), 442368))

    def test_matmul_against_counting(self):
        rng = random.Random(50)
        for _ in range(150):
            batch = [rng.randint(1, 3) for _ in range(rng.randint(0, 3))]
            n, inner, p = (rng.randint(1, 4) for _ in range(3))
            left = [size if rng.random() < 0.6 else 1 for size in batch]
            right = [size if rng.random() < 0.6 else 1 for size in batch][rng.randint(0, len(batch)):]
            shape, count, cells = count_matmul((*left, n, inner), (*right, inner, p))
            self.assertEqual(matmul_cost((*left, n, inner), (*right, inner, p)), (shape, count))
            self.assertEqual(math.prod(shape), cells)

    def test_order_of_a_product_chain_changes_the_cost(self):
        def chain(first, second, third, left_to_right):
            if left_to_right:
                shape, cost = matmul_cost(first, second)
                return cost + matmul_cost(shape, third)[1]
            shape, cost = matmul_cost(second, third)
            return cost + matmul_cost(first, shape)[1]

        n, m, p = 50, 40, 30
        self.assertEqual(chain((n, m), (m, p), (p, 1), True), n * m * p + n * p)
        self.assertEqual(chain((n, m), (m, p), (p, 1), False), m * p + n * m)

    def test_matmul_shapes_that_do_not_fit(self):
        for a, b in [((2, 3), (4, 2)), ((3,), (3, 2)), ((2, 3), (3,)), ((2, 2, 3), (3, 3, 2)),
                     ((0, 3), (3, 2)), ((2, 3.0), (3, 2)), ((2, True), (1, 2))]:
            with self.subTest(a=a, b=b), self.assertRaises(ValueError):
                matmul_cost(a, b)

    def test_attention_is_the_sum_of_its_products(self):
        for batch, tokens, heads, channels in itertools.product((1, 2), (1, 3, 8), (1, 2, 4), (1, 3)):
            width = heads * channels
            per_head = (batch, heads, tokens, channels)
            products = 4 * [((batch, tokens, width), (width, width))]
            products.append((per_head, (batch, heads, channels, tokens)))  # queries and keys
            products.append(((batch, heads, tokens, tokens), per_head))  # scores and values
            total = sum(matmul_cost(a, b)[1] for a, b in products)
            score_shape = matmul_cost(*products[4])[0]
            self.assertEqual(attention_cost(batch, tokens, width, heads), (total, math.prod(score_shape)))

    def test_attention_bad_sizes(self):
        for sizes in [(1, 4, 6, 4), (0, 4, 4, 2), (1, 0, 4, 2), (1, 4, 0, 1), (1, 4, 4, 0), (1, 4.0, 4, 2)]:
            with self.subTest(sizes=sizes), self.assertRaises(ValueError):
                attention_cost(*sizes)

    def test_conv_against_counting(self):
        rng = random.Random(51)
        for _ in range(150):
            groups = rng.choice([1, 1, 2, 3])
            cin, cout = groups * rng.randint(1, 2), groups * rng.randint(1, 2)
            height, width, padding = rng.randint(1, 7), rng.randint(1, 7), rng.randint(0, 2)
            kernel = rng.randint(1, min(4, min(height, width) + 2 * padding))
            args = (rng.randint(1, 2), cin, cout, height, width, kernel, rng.randint(1, 3), padding, groups)
            self.assertEqual(conv2d_cost(*args), count_conv(*args), args)

    def test_conv_bad_sizes(self):
        self.assertEqual(conv2d_cost(1, 1, 1, 3, 3, 3)[0], (1, 1, 1, 1))  # the kernel just fits
        for args in [(1, 1, 1, 3, 3, 4), (1, 1, 1, 3, 5, 4), (1, 3, 4, 5, 5, 3, 1, 0, 2),
                     (1, 4, 3, 5, 5, 3, 1, 0, 2), (1, 1, 1, 5, 5, 3, 0), (1, 1, 1, 5, 5, 3, 1, -1),
                     (1, 1, 1, 5, 5, 3, 1, 1.0), (1, 1, 1, 5, 5, 3, 1, 0, 0)]:
            with self.subTest(args=args), self.assertRaises(ValueError):
                conv2d_cost(*args)


if __name__ == "__main__":
    unittest.main()
