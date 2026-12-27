import itertools
import operator
import random
import time
import unittest
from collections import OrderedDict, deque, namedtuple
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal
from enum import Enum
from functools import partial
from types import SimpleNamespace
from typing import Any, Generic, TypeVar

from solution import (deep_equal, deep_equal_with, first_difference, same_structure,
                      shallow_equal)

NAN = float("nan")
OTHER_NAN = float("inf") - float("inf")
T = TypeVar("T")


@dataclass
class Point:
    x: Any
    y: Any


@dataclass
class Trip:
    rider: Any
    stops: list = field(default_factory=list)
    fare: Any = None


class Bag:
    """A plain class without __eq__. Fields are set in the given order."""

    def __init__(self, **fields):
        for name, value in fields.items():
            setattr(self, name, value)


class BagChild(Bag):
    pass


class Slotted:
    __slots__ = ("a", "__secret")

    def __init__(self, a, secret):
        self.a = a
        self.__secret = secret


class SlottedChild(Slotted):
    __slots__ = "b"

    def __getattr__(self, name):
        raise RuntimeError("the comparison must not call __getattr__")


class TaggedList(list):
    pass


class HashableList(list):
    __hash__ = object.__hash__


class Box(Generic[T]):
    def __init__(self, item):
        self.item = item


class AlwaysEqual:
    def __init__(self, v):
        self.v = v

    def __eq__(self, other):
        return True


class Meters(int):
    def __eq__(self, other):
        return True

    __hash__ = int.__hash__


class Day(date):
    pass


class Reading(float):
    pass


class FreshInner(list):
    def __iter__(self):
        return ([[item]] for item in list.__iter__(self))


class FreshOuter(list):
    """Its parts are new objects on every read, so their ids can repeat."""

    def __iter__(self):
        return (FreshInner([item]) for item in list.__iter__(self))


class Color(Enum):
    RED = 1
    BLUE = 2


def ring(values):
    nodes = [Bag(value=v) for v in values]
    for node, following in zip(nodes, nodes[1:] + nodes[:1]):
        node.next = following
    return nodes[0]


class Base(unittest.TestCase):
    def check(self, left, right, expected):
        self.assertIs(deep_equal(left, right), expected)
        self.assertIs(deep_equal(right, left), expected)
        self.assertEqual(first_difference(left, right) is None, expected)
        self.assertIs(deep_equal_with(left, right), expected)

    def test_question_examples(self):
        a = Trip("Ana", [Point(1, 2), Point(3, 4)], 12.5)
        self.check(a, Trip("Ana", [Point(1, 2), Point(3, 4)], 12.5), True)
        self.check(a, Trip("Ana", [Point(1, 2), Point(3, 5)], 12.5), False)
        self.check(Bag(a=1, b=2), Bag(b=2, a=1), True)
        self.check(Bag(a=1, b=None), Bag(a=1), False)
        p = Point(0, 0)
        self.check(Bag(u=p, v=p), Bag(u=Point(0, 0), v=Point(0, 0)), True)
        self.check(ring([7]), ring([7]), True)

    def test_types_are_exact(self):
        for left, right in [(1, 1.0), (1, True), (0, False), ("a", b"a"), ([1], (1,)),
                            ({1}, frozenset({1})), (Bag(a=1), BagChild(a=1)),
                            (Bag(a=1), {"a": 1}), (None, 0), (None, False),
                            ({}, OrderedDict()), ([], None)]:
            self.check(left, right, False)
            self.check([left], [right], False)

    def test_scalars_and_floats(self):
        self.check(None, None, True)
        self.check(NAN, OTHER_NAN, True)
        self.check(Point(NAN, 1), Point(OTHER_NAN, 1), True)
        self.check(NAN, 0.0, False)
        self.check(0.0, NAN, False)
        self.check(0.0, -0.0, True)
        self.check(0.1 + 0.2, 0.3, False)
        self.check(float("inf"), float("inf"), True)
        self.check(float("inf"), float("-inf"), False)

    def test_containers(self):
        self.check([], [], True)
        self.check([1, 2], [2, 1], False)
        self.check([1, 2], [1, 2, 3], False)
        self.check(deque([1, [2]]), deque([1, [2]]), True)
        self.check(deque([1, [2]]), deque([1, [3]]), False)
        self.check({"a": [1], "b": None}, {"b": None, "a": [1]}, True)
        self.check({"a": None}, {"b": None}, False)
        self.check({"a": 1}, {"a": 1, "b": 2}, False)
        self.check({1, 2}, {2, 1}, True)
        self.check({1, 2}, {1, 3}, False)
        self.check(OrderedDict([(1, 2), (3, 4)]), OrderedDict([(3, 4), (1, 2)]), True)

    def test_key_types_count(self):
        self.check({1: "x"}, {1.0: "x"}, False)
        self.check({True}, {1}, False)
        self.check({(1, 2): "x"}, {(1, 2): "x"}, True)
        self.check({(1, 2)}, {(1, 2.0)}, False)
        self.check({((1,), 2)}, {((1, 2),)}, False)
        self.check({date(2026, 1, 1): 1}, {date(2026, 1, 1): 1}, True)

    def test_bad_keys(self):
        for bad in ({Bag(a=1)}, {frozenset({1})}, {NAN}, {(1, NAN)}, {Bag(): 1}, {NAN: 1},
                    {HashableList([1])}):
            with self.assertRaises(ValueError):
                deep_equal(bad, type(bad)(bad))

    def test_slots(self):
        self.check(Slotted(1, 2), Slotted(1, 2), True)
        self.check(Slotted(1, 2), Slotted(1, 3), False)
        a, b = SlottedChild(1, [2]), SlottedChild(1, [2])
        self.check(a, b, True)
        a.b = None
        self.check(a, b, False)
        b.b = None
        self.check(a, b, True)

    def test_container_subclasses(self):
        a, b = TaggedList([1]), TaggedList([1])
        self.check(a, b, True)
        a.tag, b.tag = "x", "y"
        self.check(a, b, False)
        Pair = namedtuple("Pair", "p q")
        self.check(Pair(1, [2]), Pair(1, [2]), True)
        self.check(Pair(1, 2), (1, 2), False)

    def test_types_with_hidden_state(self):
        self.check(date(2026, 1, 1), date(2026, 1, 1), True)
        self.check(date(2026, 1, 1), date(2026, 1, 2), False)
        self.check(partial(len, 1), partial(max, 1), False)
        self.check(ValueError("a"), ValueError("b"), False)
        self.check(len, max, False)
        self.check(lambda: 1, lambda: 2, False)
        self.check(int, str, False)
        self.check(object(), object(), False)
        self.check(Bag(), Bag(), True)
        self.check(Color.RED, Color.RED, True)
        self.check(Color.RED, Color.BLUE, False)
        self.check(Box([1]), Box([1]), True)
        self.check(Box([1]), Box([2]), False)

    def test_simple_namespace_is_a_plain_object(self):
        self.check(SimpleNamespace(a=1, b=2), SimpleNamespace(b=2, a=1), True)
        self.check(SimpleNamespace(a=1), SimpleNamespace(a=1.0), False)
        self.check(SimpleNamespace(a=Bag(v=1)), SimpleNamespace(a=Bag(v=1)), True)
        a, b = SimpleNamespace(), SimpleNamespace()
        a.me, b.me = a, b
        self.check(a, b, True)

    def test_subclasses_of_hidden_state_types(self):
        for make in (lambda: Meters(5), lambda: Day(2026, 1, 1)):
            a, b = make(), make()
            self.check(a, b, True)
            self.check({a: 1}, {b: 1}, True)
            a.tag = 1
            self.check(a, b, False)
            b.tag = 2
            self.check(a, b, False)
            b.tag = 1
            self.check(a, b, True)
        # The class says that everything is equal, but its own rule is ignored.
        self.check(Meters(5), Meters(6), False)
        self.check(Day(2026, 1, 1), Day(2026, 1, 2), False)
        self.assertFalse(deep_equal_with(Reading(1.0), Reading(1.5)))
        self.assertTrue(deep_equal_with(Reading(1.0), Reading(1.5), float_tolerance=0.5))

    def test_other_kinds_of_nan(self):
        self.check(complex(NAN, 1), complex(OTHER_NAN, 1), True)
        self.check(complex(NAN, 1), complex(NAN, 2), False)
        self.check(Decimal("NaN"), Decimal("NaN"), True)
        self.check(Decimal("NaN"), Decimal(1), False)
        self.check(Reading(NAN), Reading(OTHER_NAN), True)
        for bad in (Decimal("NaN"), complex(NAN, 1), Reading(NAN)):
            with self.assertRaises(ValueError):
                deep_equal({bad}, {bad, 1} - {1})

    def test_parts_built_on_each_read(self):
        for changed in range(30):
            other = list(range(30))
            other[changed] = 99
            self.check(FreshOuter(range(30)), FreshOuter(other), False)

    def test_own_eq_is_not_used(self):
        self.check(AlwaysEqual(1), AlwaysEqual(2), False)

    def test_cycles(self):
        self.check(ring([1, 2]), ring([1, 2]), True)
        self.check(ring([1, 2]), ring([1, 3]), False)
        self.check(ring([1]), ring([1, 1, 1]), True)
        self.check(ring([1, 1]), ring([1, 1, 2]), False)
        a, b = [], []
        a.append(a)
        b.append(b)
        self.check(a, b, True)
        self.check(a, [b], True)
        self.check(a, [[]], False)
        c, d = [1], [1]
        c.append(d)
        d.append(c)
        self.check(c, d, True)

    def test_deep_and_shared_inputs(self):
        def chain(depth, end):
            value = [end]
            for _ in range(depth):
                value = [value]
            return value

        def doubled(levels):
            value = [0]
            for _ in range(levels):
                value = [value, value]
            return value

        self.check(chain(50_000, 1), chain(50_000, 1), True)
        self.assertFalse(deep_equal(chain(50_000, 1), chain(50_000, 2)))
        self.check(doubled(200), doubled(200), True)
        self.assertTrue(same_structure(doubled(200), doubled(200)))

    def test_rings_of_different_length_are_fast(self):
        left, right = ring([1] * 9_999), ring([1] * 10_000)
        start = time.perf_counter()
        self.assertTrue(deep_equal(left, right))
        self.assertLess(time.perf_counter() - start, 3)

    def test_inputs_are_not_changed(self):
        a = Bag(k={"z": [1, 2]}, s={3})
        before = repr(vars(a))
        deep_equal(a, Bag(k={"z": [1, 2]}, s={3}))
        self.assertEqual(repr(vars(a)), before)


class Difference(unittest.TestCase):
    def test_paths(self):
        a = Trip("Ana", [Point(1, 2), Point(3, 4)], 12.5)
        b = Trip("Ana", [Point(1, 2), Point(3, 5)], 12.5)
        self.assertEqual(first_difference(a, b), "root.stops[1].y")
        self.assertEqual(first_difference({"k": [1]}, {"k": [2]}), "root['k'][0]")
        self.assertEqual(first_difference(1, 2), "root")
        self.assertEqual(first_difference([[1]], [[1, 2]]), "root[0]")
        self.assertEqual(first_difference(Bag(p=Bag(a=1)), Bag(p=Bag(b=1))), "root.p")
        self.assertIsNone(first_difference(a, a))


class Shallow(unittest.TestCase):
    def test_shallow(self):
        p = Point(1, 2)
        self.assertTrue(shallow_equal(Bag(a=1, p=p), Bag(p=p, a=1)))
        self.assertFalse(shallow_equal(Bag(p=p), Bag(p=Point(1, 2))))
        self.assertFalse(shallow_equal(Bag(a=1), Bag(a=1.0)))
        self.assertFalse(shallow_equal(Bag(a=1), Bag(a=1, b=1)))
        self.assertFalse(shallow_equal(Bag(a=1), BagChild(a=1)))
        self.assertTrue(shallow_equal([1, NAN], [1, OTHER_NAN]))
        self.assertFalse(shallow_equal([[]], [[]]))
        self.assertTrue(shallow_equal(5, 5))
        self.assertFalse(shallow_equal(5, 6))
        self.assertTrue(shallow_equal(p, p))


class Options(unittest.TestCase):
    def test_ignored_fields(self):
        a, b = Bag(v=1, at=5, sub=Bag(at=1)), Bag(v=1, sub=Bag(at=2))
        self.assertTrue(deep_equal_with(a, b, ignored_fields=["at"]))
        self.assertFalse(deep_equal_with(a, b, ignored_fields=["v"]))
        self.assertFalse(deep_equal_with({"at": 1}, {"at": 2}, ignored_fields=["at"]))

    def test_tolerance_edge(self):
        self.assertTrue(deep_equal_with([1.0], [1.5], float_tolerance=0.5))
        self.assertFalse(deep_equal_with([1.0], [1.5], float_tolerance=0.49))
        self.assertFalse(deep_equal_with(1, 2, float_tolerance=5))
        self.assertFalse(deep_equal_with({1.0}, {1.5}, float_tolerance=5))
        inf = float("inf")
        self.assertTrue(deep_equal_with(inf, inf, float_tolerance=1))
        self.assertFalse(deep_equal_with(inf, 1.0, float_tolerance=1))
        self.assertTrue(deep_equal_with(NAN, OTHER_NAN, float_tolerance=1))
        self.assertFalse(deep_equal_with(NAN, 1.0, float_tolerance=1))

    def test_tolerance_does_not_chain(self):
        # a is close to b, and b is close to c, but a is not close to c.
        a, b, c = [0.0], [1.0], [2.0]
        self.assertTrue(deep_equal_with([a, c], [b, b], float_tolerance=1))
        self.assertFalse(deep_equal_with([a, c, a], [b, b, c], float_tolerance=1))

    def test_rules(self):
        self.assertTrue(deep_equal_with([AlwaysEqual(1)], [AlwaysEqual(2)],
                                        rules={AlwaysEqual: operator.eq}))
        folded = {str: lambda s, t: s.lower() == t.lower()}
        self.assertTrue(deep_equal_with(Bag(n="Ana"), Bag(n="ANA"), rules=folded))
        self.assertFalse(deep_equal_with(Bag(n="Ana"), Bag(n="Bob"), rules=folded))
        self.assertFalse(deep_equal_with(Bag(a=1), BagChild(a=1),
                                         rules={Bag: lambda s, t: True}))

    def test_bad_options(self):
        for options in ({"ignored_fields": "at"}, {"ignored_fields": [1]},
                        {"float_tolerance": -0.1}, {"float_tolerance": NAN},
                        {"float_tolerance": float("inf")}, {"float_tolerance": True},
                        {"float_tolerance": "1"}, {"rules": {"int": operator.eq}},
                        {"rules": {int: 5}}):
            with self.subTest(options), self.assertRaises(ValueError):
                deep_equal_with(1, 1, **options)


class Structure(unittest.TestCase):
    def test_sharing(self):
        p, q = [0], [0]
        self.assertTrue(same_structure([p, p], [q, q]))
        self.assertFalse(same_structure([p, p], [[0], [0]]))
        self.assertFalse(same_structure([[0], [0]], [p, p]))
        self.assertFalse(same_structure([p, p], [p, q]))
        self.assertTrue(same_structure([p, q], [q, p]))
        self.assertFalse(same_structure([p], [[1]]))
        self.assertFalse(same_structure(ring([1]), ring([1, 1])))
        self.assertTrue(same_structure(ring([1, 1]), ring([1, 1])))
        t = (1, 2)
        self.assertTrue(same_structure([t, t], [(1, 2), tuple([1, 2])]))
        # The child of a shared object must be matched too.
        shared = [[1]]
        self.assertFalse(same_structure([shared, shared[0]], [shared, [1]]))


# ---------- Brute force oracles ----------

def slow_equal(a, b):
    """Plain recursion for the literal types that random_value builds."""
    if type(a) is not type(b):
        return False
    if isinstance(a, (list, tuple)):
        return len(a) == len(b) and all(slow_equal(x, y) for x, y in zip(a, b))
    if isinstance(a, dict):
        return (sorted(map(repr, a)) == sorted(map(repr, b))
                and all(slow_equal(a[k], b[k]) for k in a))
    if isinstance(a, set):
        return sorted(map(repr, a)) == sorted(map(repr, b))
    if isinstance(a, Bag):
        return slow_equal(vars(a), vars(b))
    return a == b


SMALL = (0, 1, 1.0, True, None, "a")


def random_value(rng, depth):
    kind = rng.randrange(6) if depth else 0
    if kind == 0:
        return rng.choice(SMALL)
    size = rng.randrange(3)
    parts = [random_value(rng, depth - 1) for _ in range(size)]
    if kind == 1:
        return parts
    if kind == 2:
        return tuple(parts)
    if kind == 3:
        return {rng.choice(SMALL): part for part in parts}
    if kind == 4:
        return {rng.choice(SMALL) for _ in range(size)}
    return Bag(**{rng.choice("xy"): part for part in parts})


def random_graph(rng, size, width):
    labels = [rng.randrange(3) == 0 for _ in range(size)]
    links = [[rng.randrange(size) for _ in range(width)] for _ in range(size)]
    nodes = [Bag(label=label) for label in labels]
    for node, targets in zip(nodes, links):
        node.out = [nodes[t] for t in targets]
    return nodes, labels, links


class Randomized(unittest.TestCase):
    def test_trees(self):
        rng = random.Random(26)
        equal = 0
        for _ in range(6000):
            a, b = random_value(rng, 2), random_value(rng, 2)
            expected = slow_equal(a, b)
            equal += expected
            self.assertIs(deep_equal(a, b), expected, (a, b))
            path = first_difference(a, b)
            self.assertEqual(path is None, expected)
            if path:
                self.assertFalse(slow_equal(eval(path, {"root": a}), eval(path, {"root": b})))
        self.assertGreater(equal, 100)

    def test_graphs(self):
        rng = random.Random(27)
        seen = {True: 0, False: 0}
        shapes = {True: 0, False: 0}
        for _ in range(1500):
            width = rng.randint(1, 2)
            n, m = rng.randint(1, 4), rng.randint(1, 4)
            left, la, ea = random_graph(rng, n, width)
            right, lb, eb = random_graph(rng, m, width)
            # Greatest fixpoint: drop pairs until nothing changes.
            same = {(i, j) for i in range(n) for j in range(m) if la[i] == lb[j]}
            while True:
                keep = {(i, j) for i, j in same
                        if all(pair in same for pair in zip(ea[i], eb[j]))}
                if keep == same:
                    break
                same = keep
            expected = (0, 0) in same
            seen[expected] += 1
            self.assertIs(deep_equal(left[0], right[0]), expected)
            self.assertIs(deep_equal_with(left[0], right[0], float_tolerance=1), expected)

            # Shared alike: some one-to-one match of the reachable nodes fits.
            def reach(links):
                found = [0]
                for i in found:
                    found.extend(t for t in dict.fromkeys(links[i]) if t not in found)
                return found
            ra, rb = reach(ea), reach(eb)
            shape = len(ra) == len(rb) and any(
                order[0] == 0 and all(
                    la[i] == lb[j] and [dict(zip(ra, order))[t] for t in ea[i]] == eb[j]
                    for i, j in zip(ra, order))
                for order in itertools.permutations(rb))
            shapes[shape] += 1
            self.assertIs(same_structure(left[0], right[0]), shape)
        self.assertGreater(min(*seen.values(), *shapes.values()), 50)


if __name__ == "__main__":
    unittest.main()
