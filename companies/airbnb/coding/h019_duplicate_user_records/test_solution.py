import copy
import random
import unittest

from solution import (
    UserDirectory,
    first_collisions,
    group_records,
    label_records,
    label_records_final,
    label_records_registered_only,
    merge_records,
    normalize_value,
)

N, D = "new", "duplicate"


def rec(email=None, phone=None, **extra):
    return {"email": email, "phone": phone, **extra}


EXAMPLE_1 = [
    rec("a@x.com", "100", name="Ana"),
    rec("b@x.com", "200", name="Ben"),
    rec("a@x.com", "300", name="Ana Lee"),
    rec("c@x.com", "300", name="Cy"),
    rec("d@x.com", "400", name="Ben"),
]
EXAMPLE_2 = [rec("a@x.com", "100"), rec("b@x.com", "200"), rec("a@x.com", "200")]


# Brute force: compare pairs directly and search outward from each record.
def collide(a, b, names):
    return any(a.get(n) and a.get(n) == b.get(n) for n in names)


def brute_first(records, names):
    return [
        next((j for j in range(i) if collide(records[i], records[j], names)), None)
        for i in range(len(records))
    ]


def brute_registered(records, names):
    labels = []
    for i, record in enumerate(records):
        hit = any(
            labels[j] == N and collide(record, records[j], names) for j in range(i)
        )
        labels.append(D if hit else N)
    return labels


def brute_groups(records, names):
    left, groups = list(range(len(records))), []
    while left:
        group = [left.pop(0)]
        for i in group:
            linked = [j for j in left if collide(records[i], records[j], names)]
            group.extend(linked)
            left = [j for j in left if j not in linked]
        groups.append(sorted(group))
    return groups


class ExampleTests(unittest.TestCase):
    def test_example_1(self):
        self.assertEqual(label_records(EXAMPLE_1), [N, N, D, D, N])

    def test_example_2(self):
        self.assertEqual(label_records(EXAMPLE_2), [N, N, D])

    def test_example_3_missing_phone(self):
        self.assertEqual(label_records([rec("a@x.com"), rec("b@x.com")]), [N, N])

    def test_example_4_extra_identifier(self):
        records = [
            {"email": "a@x.com", "passport": "P1"},
            {"email": "b@x.com", "passport": "P1"},
        ]
        names = ("email", "phone", "passport")
        self.assertEqual(label_records(records, names), [N, D])
        self.assertEqual(label_records(records), [N, N])

    def test_variants_on_example_1(self):
        self.assertEqual(label_records_registered_only(EXAMPLE_1), [N, N, D, N, N])
        self.assertEqual(first_collisions(EXAMPLE_1), [None, None, 0, 2, None])
        self.assertEqual(group_records(EXAMPLE_1), [[0, 2, 3], [1], [4]])

    def test_final_labels_on_example_2(self):
        self.assertEqual(label_records_final(EXAMPLE_2), [N, D, D])


class RuleTests(unittest.TestCase):
    def test_empty_list(self):
        for function in (
            label_records,
            label_records_registered_only,
            label_records_final,
            first_collisions,
            group_records,
            merge_records,
        ):
            self.assertEqual(function([]), [])

    def test_all_forms_of_missing(self):
        records = [{}, {}, rec(), rec(), rec("", ""), rec("", "")]
        self.assertEqual(label_records(records), [N] * 6)
        self.assertEqual(label_records_registered_only(records), [N] * 6)
        self.assertEqual(group_records(records), [[i] for i in range(6)])

    def test_different_attributes_never_collide(self):
        records = [rec("77", None), rec(None, "77")]
        self.assertEqual(label_records(records), [N, N])
        self.assertEqual(label_records_registered_only(records), [N, N])
        self.assertEqual(group_records(records), [[0], [1]])

    def test_equal_values_inside_one_record(self):
        self.assertEqual(label_records([rec("77", "77")]), [N])

    def test_name_counts_only_when_asked(self):
        records = [{"name": "Ana"}, {"name": "Ana"}]
        self.assertEqual(label_records(records), [N, N])
        self.assertEqual(label_records(records, ["name"]), [N, D])

    def test_comparison_is_exact(self):
        records = [rec("a@x.com"), rec("A@x.com"), rec("a@x.com ")]
        self.assertEqual(label_records(records), [N, N, N])

    def test_values_that_only_look_empty_or_equal(self):
        # "0" and a space are real values.
        self.assertEqual(label_records([rec("0"), rec("0")]), [N, D])
        self.assertEqual(label_records([rec(" "), rec(" ")]), [N, D])
        # One accented letter has two spellings in Unicode. The comparison is exact.
        self.assertEqual(label_records([rec("\u00e9"), rec("e\u0301")]), [N, N])

    def test_one_record_links_three_groups(self):
        names = ("email", "phone", "passport")
        records = [{"passport": "p"}, {"phone": "1"}, {"email": "a"}, {"email": "z"},
                   {"email": "a", "phone": "1", "passport": "p"}, {"phone": "1"}]
        self.assertEqual(label_records(records, names), [N, N, N, N, D, D])
        self.assertEqual(first_collisions(records, names), [None] * 4 + [0, 1])
        self.assertEqual(group_records(records, names), [[0, 1, 2, 4, 5], [3]])
        self.assertEqual(label_records_final(records, names), [N, D, D, N, D, D])

    def test_first_collision_is_earliest_over_all_identifiers(self):
        self.assertEqual(first_collisions(EXAMPLE_2), [None, None, 0])
        swapped = [rec("a", "1"), rec("b", "2"), rec("b", "1")]
        self.assertEqual(first_collisions(swapped), [None, None, 0])

    def test_first_collision_keeps_first_holder(self):
        self.assertEqual(first_collisions([rec("a")] * 3), [None, 0, 0])

    def test_input_is_unchanged(self):
        records = copy.deepcopy(EXAMPLE_1)
        label_records(records)
        merge_records(records)
        self.assertEqual(records, EXAMPLE_1)

    def test_bad_identifiers(self):
        for bad in ("email", [], ["email", "email"], [""], [1]):
            for function in (
                label_records,
                label_records_registered_only,
                label_records_final,
                first_collisions,
                group_records,
                merge_records,
            ):
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([], bad)
            with self.assertRaises(ValueError):
                UserDirectory(bad)

    def test_non_string_value(self):
        for bad in (100, 0, False, ["1"]):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    label_records([rec("a", bad)])
                with self.assertRaises(ValueError):
                    label_records_registered_only([rec("a", bad)])
        # A non-identifier is checked only when profiles are built.
        self.assertEqual(label_records([rec("a", age=5)]), [N])
        with self.assertRaises(ValueError):
            merge_records([rec("a", age=5)])


class MergeTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(
            merge_records(EXAMPLE_1),
            [
                {
                    "email": ["a@x.com", "c@x.com"],
                    "phone": ["100", "300"],
                    "name": ["Ana", "Ana Lee", "Cy"],
                },
                {"email": ["b@x.com"], "phone": ["200"], "name": ["Ben"]},
                {"email": ["d@x.com"], "phone": ["400"], "name": ["Ben"]},
            ],
        )

    def test_missing_attributes_and_order(self):
        records = [rec(None, "1", name=""), {"city": "Oslo", "phone": "1"}, {}]
        merged = merge_records(records)
        self.assertEqual(merged, [{"phone": ["1"], "city": ["Oslo"]}, {}])
        self.assertEqual(list(merged[0]), ["phone", "city"])


class DirectoryTests(unittest.TestCase):
    def test_groups_join_later(self):
        directory = UserDirectory()
        self.assertEqual(directory.register(EXAMPLE_2[0]), N)
        self.assertEqual(directory.register(EXAMPLE_2[1]), N)
        self.assertEqual(directory.group_of(1), 1)
        self.assertEqual(directory.register(EXAMPLE_2[2]), D)
        self.assertEqual([directory.group_of(i) for i in range(3)], [0, 0, 0])

    def test_smallest_index_when_larger_group_is_later(self):
        directory = UserDirectory()
        for record in (rec("a"), rec("b"), rec("b"), rec("b"), rec("b", "1")):
            directory.register(record)
        self.assertEqual(directory.group_of(4), 1)
        directory.register(rec("a", "1"))
        self.assertEqual([directory.group_of(i) for i in range(6)], [0] * 6)

    def test_bad_index(self):
        directory = UserDirectory()
        with self.assertRaises(ValueError):
            directory.group_of(0)
        directory.register(rec("a"))
        for bad in (-1, 1, True, 0.0, "0", None):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                directory.group_of(bad)

    def test_rejected_record_leaves_no_trace(self):
        directory = UserDirectory()
        with self.assertRaises(ValueError):
            directory.register(rec("a", 5))
        with self.assertRaises(ValueError):
            directory.group_of(0)
        self.assertEqual(directory.register(rec("a")), N)
        self.assertEqual(directory.group_of(0), 0)


class NormalizeTests(unittest.TestCase):
    def test_standard_forms(self):
        self.assertEqual(normalize_value("email", "  Ana@X.com "), "ana@x.com")
        self.assertEqual(normalize_value("phone", "+1 (555) 010-9.9"), "155501099")
        self.assertEqual(normalize_value("phone", " - "), "")
        self.assertEqual(normalize_value("name", " Ana Lee "), "Ana Lee")

    def test_bad_phone(self):
        # The last three hold an Arabic-Indic digit, a superscript two and a
        # full-width five.
        for bad in ("555 x12", "555\u0665", "555\u00b2", "55\uff15"):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                normalize_value("phone", bad)

    def test_value_that_is_not_a_string(self):
        for attribute in ("email", "phone", "name"):
            for bad in (None, 555, ["5", "5"]):
                with self.subTest(attribute=attribute, bad=bad):
                    with self.assertRaises(ValueError):
                        normalize_value(attribute, bad)


class RandomAndScaleTests(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(19)
        names = ("email", "phone", "passport")
        for _ in range(1500):
            pool = rng.randint(1, 14)
            values = [None, ""] + [str(v) for v in range(pool)]
            records = [
                {n: rng.choice(values) for n in names if rng.random() < 0.8}
                for _ in range(rng.randint(0, 14))
            ]
            first = brute_first(records, names)
            groups = brute_groups(records, names)
            base = [N if hit is None else D for hit in first]
            strict = brute_registered(records, names)
            heads = {group[0] for group in groups}
            final = [N if i in heads else D for i in range(len(records))]
            self.assertEqual(first_collisions(records, names), first)
            self.assertEqual(label_records(records, names), base)
            self.assertEqual(label_records_registered_only(records, names), strict)
            self.assertEqual(group_records(records, names), groups)
            self.assertEqual(label_records_final(records, names), final)
            directory = UserDirectory(names)
            self.assertEqual([directory.register(r) for r in records], base)
            # Each rule marks at least the duplicates of the one before it.
            for s, b, f in zip(strict, base, final):
                self.assertTrue((s == N or b == D) and (b == N or f == D))

    def test_long_chain(self):
        # Record i shares a phone or an email with record i + 1 only.
        n = 50_000
        records = [rec(str((i + 1) // 2), str(i // 2)) for i in range(n)]
        self.assertEqual(label_records(records), [N] + [D] * (n - 1))
        self.assertEqual(group_records(records), [list(range(n))])
        self.assertEqual(group_records(records[::-1]), [list(range(n))])


if __name__ == "__main__":
    unittest.main()
