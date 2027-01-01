import copy
import random
import unittest

from solution import (
    UserDirectory,
    find_duplicates,
    find_owners,
    first_collisions,
    group_records,
    label_records,
    label_records_final,
    merge_records,
    normalize_value,
)

N, D = "new", "duplicate"
ID = ("email", "phone")
ALL_FUNCTIONS = (
    find_duplicates,
    find_owners,
    first_collisions,
    label_records,
    group_records,
    label_records_final,
    merge_records,
)


def rec(email=None, phone=None, **extra):
    return {"email": email, "phone": phone, **extra}


REPORTED = [
    {"name": "john", "email": "john@e.com", "phone": "800 800 8800"},
    {"name": "amy", "email": "amy@e.com", "phone": "800 800 8800"},
    {"name": "johnny", "email": "john@e.com", "phone": "800 800 8888"},
]
EXAMPLE_2 = [
    rec("a@x.com", "100", name="Ana"),
    rec("b@x.com", "200", name="Ben"),
    rec("a@x.com", "300", name="Ana Lee"),
    rec("c@x.com", "300", name="Cy"),
    rec("d@x.com", "400", name="Ben"),
]
EXAMPLE_3 = [
    {"name": "Ana", "region": "MN", "ssn": "1"},
    {"name": "Ben", "region": "MN", "ssn": "2"},
    {"name": "Ana", "region": "WI", "ssn": "1"},
]
LATE_LINK = [rec("a@x.com", "100"), rec("b@x.com", "200"), rec("a@x.com", "200")]


# Brute force: compare pairs directly and search outward from each record.
def collide(a, b, names):
    keys = a if names is None else names
    return any(a.get(n) and a.get(n) == b.get(n) for n in keys)


def brute_first(records, names):
    return [
        next((j for j in range(i) if collide(records[i], records[j], names)), None)
        for i in range(len(records))
    ]


def brute_owners(records, names):
    owners = []
    for i, record in enumerate(records):
        hits = [
            j for j in range(i) if owners[j] is None and collide(record, records[j], names)
        ]
        owners.append(hits[0] if hits else None)
    return owners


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


class ReportedTests(unittest.TestCase):
    def test_reported_example(self):
        self.assertEqual(find_duplicates(REPORTED), [1, 2])
        self.assertEqual(find_duplicates(REPORTED, ID), [1, 2])

    def test_a_duplicate_registers_nothing(self):
        # Record 3 shares a phone only with record 2, which is a duplicate.
        self.assertEqual(find_duplicates(EXAMPLE_2, ID), [2])

    def test_every_attribute_counts_by_default(self):
        # Record 4 repeats the name of record 1.
        self.assertEqual(find_duplicates(EXAMPLE_2), [2, 4])

    def test_more_attributes(self):
        self.assertEqual(find_duplicates(EXAMPLE_3), [1, 2])
        self.assertEqual(find_duplicates(EXAMPLE_3, ("email", "phone", "ssn")), [2])
        self.assertEqual(find_duplicates(EXAMPLE_3, ("email", "phone")), [])

    def test_records_may_have_different_attributes(self):
        records = [{"email": "a"}, {"ssn": "1"}, {"phone": "5", "ssn": "1"}, {"phone": "5"}]
        self.assertEqual(find_duplicates(records), [2])
        self.assertEqual(label_records(records), [N, N, D, D])

    def test_merge_through_a_chain(self):
        self.assertEqual(group_records(REPORTED, ID), [[0, 1, 2]])
        self.assertEqual(group_records(EXAMPLE_2, ID), [[0, 2, 3], [1], [4]])


class PracticeVariantTests(unittest.TestCase):
    def test_owners(self):
        self.assertEqual(find_owners(REPORTED), [None, 0, 0])
        self.assertEqual(find_owners(EXAMPLE_2, ID), [None, None, 0, None, None])
        self.assertEqual(find_owners(LATE_LINK), [None, None, 0])

    def test_owner_is_smallest_over_all_attributes(self):
        swapped = [rec("a", "1"), rec("b", "2"), rec("b", "1")]
        self.assertEqual(find_owners(swapped), [None, None, 0])

    def test_duplicates_also_count(self):
        self.assertEqual(label_records(EXAMPLE_2, ID), [N, N, D, D, N])
        self.assertEqual(first_collisions(EXAMPLE_2, ID), [None, None, 0, 2, None])
        self.assertEqual(label_records(LATE_LINK), [N, N, D])

    def test_final_labels(self):
        self.assertEqual(label_records_final(LATE_LINK), [N, D, D])


class RuleTests(unittest.TestCase):
    def test_empty_list(self):
        for function in ALL_FUNCTIONS:
            self.assertEqual(function([]), [])

    def test_all_forms_of_missing(self):
        records = [{}, {}, rec(), rec(), rec("", ""), rec("", "")]
        for names in (None, ID):
            self.assertEqual(find_duplicates(records, names), [])
            self.assertEqual(label_records(records, names), [N] * 6)
            self.assertEqual(group_records(records, names), [[i] for i in range(6)])

    def test_missing_phone(self):
        self.assertEqual(find_duplicates([rec("a@x.com"), rec("b@x.com")]), [])

    def test_different_attributes_never_collide(self):
        records = [rec("77", None), rec(None, "77")]
        self.assertEqual(find_duplicates(records), [])
        self.assertEqual(label_records(records), [N, N])
        self.assertEqual(group_records(records), [[0], [1]])

    def test_equal_values_inside_one_record(self):
        self.assertEqual(find_duplicates([rec("77", "77")]), [])
        self.assertEqual(label_records([rec("77", "77")]), [N])

    def test_name_counts_only_when_asked(self):
        records = [{"name": "Ana"}, {"name": "Ana"}]
        self.assertEqual(find_duplicates(records, ID), [])
        self.assertEqual(find_duplicates(records, ["name"]), [1])
        self.assertEqual(find_duplicates(records), [1])

    def test_comparison_is_exact(self):
        records = [rec("a@x.com"), rec("A@x.com"), rec("a@x.com ")]
        self.assertEqual(find_duplicates(records), [])

    def test_values_that_only_look_empty_or_equal(self):
        # "0" and a space are real values.
        self.assertEqual(find_duplicates([rec("0"), rec("0")]), [1])
        self.assertEqual(find_duplicates([rec(" "), rec(" ")]), [1])
        # One accented letter has two spellings in Unicode. The comparison is exact.
        self.assertEqual(find_duplicates([rec("\u00e9"), rec("e\u0301")]), [])

    def test_one_record_links_three_groups(self):
        names = ("email", "phone", "passport")
        records = [{"passport": "p"}, {"phone": "1"}, {"email": "a"}, {"email": "z"},
                   {"email": "a", "phone": "1", "passport": "p"}, {"phone": "1"}]
        self.assertEqual(find_duplicates(records, names), [4, 5])
        self.assertEqual(find_owners(records, names), [None] * 4 + [0, 1])
        self.assertEqual(label_records(records, names), [N, N, N, N, D, D])
        self.assertEqual(group_records(records, names), [[0, 1, 2, 4, 5], [3]])
        self.assertEqual(label_records_final(records, names), [N, D, D, N, D, D])

    def test_a_value_of_a_duplicate_is_still_free(self):
        # Record 1 is a duplicate, so record 2 may register phone 9 and then owns it.
        records = [rec("a", "1"), rec("a", "9"), rec("b", "9"), rec("c", "9")]
        self.assertEqual(find_duplicates(records), [1, 3])
        self.assertEqual(find_owners(records), [None, 0, None, 2])
        self.assertEqual(first_collisions(records), [None, 0, 1, 1])

    def test_attribute_and_value_are_not_glued_together(self):
        # "ab" + "c" and "a" + "bc" spell the same text, but they are different values.
        records = [{"ab": "c"}, {"a": "bc"}, {"ab": "c|a"}, {"ab": "c", "a": "bc"}]
        self.assertEqual(find_duplicates(records), [3])
        self.assertEqual(find_owners(records), [None, None, None, 0])
        self.assertEqual(group_records(records), [[0, 1, 3], [2]])

    def test_first_holder_is_kept(self):
        self.assertEqual(first_collisions([rec("a")] * 3), [None, 0, 0])
        self.assertEqual(find_owners([rec("a")] * 3), [None, 0, 0])

    def test_input_is_unchanged(self):
        records = copy.deepcopy(EXAMPLE_2)
        find_duplicates(records)
        merge_records(records, ID)
        self.assertEqual(records, EXAMPLE_2)

    def test_bad_identifiers(self):
        for bad in ("email", [], ["email", "email"], [""], [1]):
            for function in ALL_FUNCTIONS:
                with self.subTest(bad=bad, function=function.__name__):
                    with self.assertRaises(ValueError):
                        function([], bad)
            with self.assertRaises(ValueError):
                UserDirectory(bad)

    def test_bad_attribute_name(self):
        for bad in ("", 5, None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    find_duplicates([{bad: "x"}])
                # An attribute that does not count is not read.
                self.assertEqual(find_duplicates([{bad: "x"}], ID), [])

    def test_non_string_value(self):
        for bad in (100, 0, False, ["1"]):
            with self.subTest(bad=bad):
                for function in ALL_FUNCTIONS:
                    with self.assertRaises(ValueError):
                        function([rec("a", bad)], ID)
        # An attribute that does not count is checked only when profiles are built.
        self.assertEqual(find_duplicates([rec("a", age=5)], ID), [])
        with self.assertRaises(ValueError):
            find_duplicates([rec("a", age=5)])
        with self.assertRaises(ValueError):
            merge_records([rec("a", age=5)], ID)


class MergeTests(unittest.TestCase):
    def test_profiles(self):
        self.assertEqual(
            merge_records(EXAMPLE_2, ID),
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
        merged = merge_records(records, ID)
        self.assertEqual(merged, [{"phone": ["1"], "city": ["Oslo"]}, {}])
        self.assertEqual(list(merged[0]), ["phone", "city"])


class DirectoryTests(unittest.TestCase):
    def test_groups_join_later(self):
        directory = UserDirectory()
        self.assertEqual(directory.register(LATE_LINK[0]), N)
        self.assertEqual(directory.register(LATE_LINK[1]), N)
        self.assertEqual(directory.group_of(1), 1)
        self.assertEqual(directory.register(LATE_LINK[2]), D)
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

    def test_cleaning_before_the_comparison(self):
        records = [rec("John@e.com", "800 800 8800"), rec("john@e.com ", "800-800-8800")]
        self.assertEqual(find_duplicates(records), [])
        cleaned = [{k: normalize_value(k, v) for k, v in r.items()} for r in records]
        self.assertEqual(find_duplicates(cleaned), [1])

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
        attributes = ("email", "phone", "passport")
        for _ in range(1200):
            names = rng.choice([None, attributes, ID])
            pool = rng.randint(1, 14)
            values = [None, ""] + [str(v) for v in range(pool)]
            records = [
                {n: rng.choice(values) for n in attributes if rng.random() < 0.8}
                for _ in range(rng.randint(0, 14))
            ]
            size = len(records)
            owners = brute_owners(records, names)
            base = [i for i, owner in enumerate(owners) if owner is not None]
            first = brute_first(records, names)
            any_earlier = [N if hit is None else D for hit in first]
            groups = brute_groups(records, names)
            heads = {group[0] for group in groups}
            final = [N if i in heads else D for i in range(size)]
            self.assertEqual(find_duplicates(records, names), base)
            self.assertEqual(find_owners(records, names), owners)
            self.assertEqual(first_collisions(records, names), first)
            self.assertEqual(label_records(records, names), any_earlier)
            self.assertEqual(group_records(records, names), groups)
            self.assertEqual(label_records_final(records, names), final)
            directory = UserDirectory(names)
            self.assertEqual([directory.register(r) for r in records], any_earlier)
            # Each rule marks at least the duplicates of the one before it.
            marked = [{i for i in range(size) if x[i] == D} for x in (any_earlier, final)]
            self.assertTrue(set(base) <= marked[0] <= marked[1])

    def test_long_chain(self):
        # Record i shares a phone or an email with record i + 1 only.
        n = 50_000
        records = [rec(str((i + 1) // 2), str(i // 2)) for i in range(n)]
        # Only every second record is a duplicate, because a duplicate owns nothing.
        # assertTrue keeps a wrong answer from starting a slow comparison report.
        self.assertTrue(find_duplicates(records) == list(range(1, n, 2)))
        self.assertTrue(label_records(records) == [N] + [D] * (n - 1))
        self.assertTrue(group_records(records) == [list(range(n))])
        self.assertTrue(group_records(records[::-1]) == [list(range(n))])


if __name__ == "__main__":
    unittest.main()
