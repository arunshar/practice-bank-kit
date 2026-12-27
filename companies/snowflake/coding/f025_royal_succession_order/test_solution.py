import random
import unittest

from solution import ReadHeavyThroneInheritance, ThroneInheritance

CLASSES = (ThroneInheritance, ReadHeavyThroneInheritance)


def example_family(cls):
    family = cls("rex")
    for parent, child in [("rex", "ana"), ("rex", "ben"), ("ana", "cal"),
                          ("ben", "dee"), ("ana", "eva")]:
        family.birth(parent, child)
    return family


def brute_full_order(king, births):
    """Apply the successor rule one person at a time, dead people included.

    From the current person, take the oldest child who is not placed yet. If
    there is none, ask the parent the same question. Stop above the king.
    """
    order = [king]
    current = king
    while current is not None:
        waiting = [c for p, c in births if p == current and c not in order]
        if waiting:
            current = waiting[0]
            order.append(current)
        else:
            current = next((p for p, c in births if c == current), None)
    return order


class ExampleTests(unittest.TestCase):
    def test_examples_one_to_three(self):
        for cls in CLASSES:
            with self.subTest(cls=cls.__name__):
                family = example_family(cls)
                self.assertEqual(family.getInheritanceOrder(),
                                 ["rex", "ana", "cal", "eva", "ben", "dee"])
                family.death("ana")
                self.assertEqual(family.getInheritanceOrder(),
                                 ["rex", "cal", "eva", "ben", "dee"])
                family.death("rex")
                self.assertEqual(family.getInheritanceOrder(),
                                 ["cal", "eva", "ben", "dee"])

    def test_example_four_king_alone(self):
        for cls in CLASSES:
            with self.subTest(cls=cls.__name__):
                family = cls("rex")
                self.assertEqual(family.getInheritanceOrder(), ["rex"])
                family.death("rex")
                self.assertEqual(family.getInheritanceOrder(), [])
                self.assertEqual(family.firstHeirs(3), [])
                self.assertIsNone(family.nextAfter("rex"))


class EdgeTests(unittest.TestCase):
    def test_birth_after_an_order_request(self):
        for cls in CLASSES:
            with self.subTest(cls=cls.__name__):
                family = example_family(cls)
                family.getInheritanceOrder()
                family.birth("cal", "fay")
                self.assertEqual(
                    family.getInheritanceOrder(),
                    ["rex", "ana", "cal", "fay", "eva", "ben", "dee"])

    def test_returned_list_belongs_to_the_caller(self):
        for cls in CLASSES:
            with self.subTest(cls=cls.__name__):
                family = example_family(cls)
                for _ in range(2):
                    order = family.getInheritanceOrder()
                    self.assertEqual(len(order), 6)
                    order.clear()
                self.assertEqual(len(family.getInheritanceOrder()), 6)

    def test_two_families_do_not_share_state(self):
        first, second = ThroneInheritance("rex"), ThroneInheritance("rex")
        first.birth("rex", "ana")
        first.death("rex")
        self.assertEqual(second.getInheritanceOrder(), ["rex"])

    def test_names_are_case_sensitive(self):
        family = ThroneInheritance("Rex")
        family.birth("Rex", "rex")
        self.assertEqual(family.getInheritanceOrder(), ["Rex", "rex"])

    def test_deep_chain(self):
        size = 100_000
        family = ThroneInheritance("p0")
        for i in range(1, size):
            family.birth(f"p{i - 1}", f"p{i}")
        names = [f"p{i}" for i in range(size)]
        self.assertEqual(family.getInheritanceOrder(), names)
        self.assertEqual(family.firstHeirs(size), names)
        self.assertIsNone(family.nextAfter(names[-1]))

    def test_wide_family(self):
        size = 50_000
        family = ThroneInheritance("p0")
        for i in range(1, size):
            family.birth("p0", f"p{i}")
        names = [f"p{i}" for i in range(size)]
        self.assertEqual(family.getInheritanceOrder(), names)
        self.assertEqual(family.firstHeirs(size), names)


class InvalidCallTests(unittest.TestCase):
    def test_bad_calls_raise_and_change_nothing(self):
        for cls in CLASSES:
            family = example_family(cls)
            family.death("ana")
            before = family.getInheritanceOrder()
            bad_calls = {
                "unknown parent": lambda: family.birth("zed", "new"),
                "dead parent": lambda: family.birth("ana", "new"),
                "living name reused": lambda: family.birth("rex", "ben"),
                "dead name reused": lambda: family.birth("rex", "ana"),
                "own name": lambda: family.birth("rex", "rex"),
                "empty child": lambda: family.birth("rex", ""),
                "non-string child": lambda: family.birth("rex", 7),
                "unknown death": lambda: family.death("zed"),
                "second death": lambda: family.death("ana"),
                "unknown next": lambda: family.nextAfter("zed"),
                "negative limit": lambda: family.firstHeirs(-1),
                "float limit": lambda: family.firstHeirs(1.0),
                "bool limit": lambda: family.firstHeirs(True),
            }
            for label, call in bad_calls.items():
                with self.subTest(cls=cls.__name__, case=label):
                    with self.assertRaises(ValueError):
                        call()
                    self.assertEqual(family.getInheritanceOrder(), before)
            # A rejected name is still free.
            family.birth("rex", "new")
            self.assertEqual(family.getInheritanceOrder(), before + ["new"])

    def test_bad_king(self):
        for cls in CLASSES:
            for name in ("", None, 5):
                with self.subTest(cls=cls.__name__, name=name):
                    with self.assertRaises(ValueError):
                        cls(name)


class FollowUpTests(unittest.TestCase):
    def test_first_heirs(self):
        family = example_family(ThroneInheritance)
        family.death("ana")
        self.assertEqual(family.firstHeirs(0), [])
        self.assertEqual(family.firstHeirs(1), ["rex"])
        self.assertEqual(family.firstHeirs(3), ["rex", "cal", "eva"])
        self.assertEqual(family.firstHeirs(5), family.getInheritanceOrder())
        self.assertEqual(family.firstHeirs(99), family.getInheritanceOrder())

    def test_next_after(self):
        family = example_family(ThroneInheritance)
        self.assertEqual(family.nextAfter("rex"), "ana")
        self.assertEqual(family.nextAfter("cal"), "eva")
        self.assertEqual(family.nextAfter("eva"), "ben")
        self.assertIsNone(family.nextAfter("dee"))
        family.death("ana")
        self.assertEqual(family.nextAfter("rex"), "cal")
        self.assertEqual(family.nextAfter("ana"), "cal")
        family.death("dee")
        self.assertIsNone(family.nextAfter("ben"))


class RandomTests(unittest.TestCase):
    def test_against_successor_rule(self):
        rng = random.Random(25)
        for trial in range(300):
            families = [cls("n0") for cls in CLASSES]
            births, living, dead = [], ["n0"], set()
            # A low death rate grows large trees and a high one empties them.
            death_rate = rng.choice([0.1, 0.3, 0.6])
            for _ in range(rng.randint(0, 25)):
                if not living:
                    break
                person = rng.choice(living)
                if rng.random() < death_rate:
                    living.remove(person)
                    dead.add(person)
                    for family in families:
                        family.death(person)
                else:
                    child = f"n{len(births) + 1}"
                    births.append((person, child))
                    living.append(child)
                    for family in families:
                        family.birth(person, child)
                if rng.random() < 0.3:
                    self.check(families, births, dead, trial)
            self.check(families, births, dead, trial)

    def check(self, families, births, dead, trial):
        full = brute_full_order("n0", births)
        expected = [p for p in full if p not in dead]
        for family in families:
            with self.subTest(trial=trial, cls=type(family).__name__):
                self.assertEqual(family.getInheritanceOrder(), expected)
                for limit in range(len(expected) + 2):
                    self.assertEqual(family.firstHeirs(limit), expected[:limit])
                for i, person in enumerate(full):
                    later = [p for p in full[i + 1:] if p not in dead]
                    self.assertEqual(family.nextAfter(person),
                                     later[0] if later else None)


class AdversarialTests(unittest.TestCase):
    def test_long_dead_chain_before_one_living_person(self):
        size = 20_000
        family = ThroneInheritance("p0")
        for i in range(1, size):
            family.birth(f"p{i - 1}", f"p{i}")
        family.birth("p0", "late")
        for i in range(size):
            family.death(f"p{i}")
        self.assertEqual(family.getInheritanceOrder(), ["late"])
        self.assertEqual(family.firstHeirs(1), ["late"])
        self.assertEqual(family.nextAfter("p0"), "late")
        self.assertEqual(family.nextAfter(f"p{size - 1}"), "late")

    def test_unusual_names_stay_distinct(self):
        # A space, a digit and a digit from another script are three names.
        for cls in CLASSES:
            family = cls("0")
            for name in (" ", "1", "\u0661"):
                family.birth("0", name)
            family.death("1")
            self.assertEqual(family.getInheritanceOrder(), ["0", " ", "\u0661"])

    def test_changes_after_a_saved_order(self):
        family = ReadHeavyThroneInheritance("rex")
        family.birth("rex", "ana")
        self.assertEqual(family.getInheritanceOrder(), ["rex", "ana"])
        family.death("rex")
        self.assertEqual(family.firstHeirs(5), ["ana"])
        self.assertEqual(family.getInheritanceOrder(), ["ana"])
        family.birth("ana", "ben")
        self.assertEqual(family.getInheritanceOrder(), ["ana", "ben"])


if __name__ == "__main__":
    unittest.main()
