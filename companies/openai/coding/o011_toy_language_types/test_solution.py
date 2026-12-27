import itertools
import random
import unittest

from solution import (
    MAX_DEPTH,
    PRIMITIVES,
    FunctionType,
    Generic,
    InferenceError,
    Primitive,
    TupleType,
    format_type,
    infer_return,
    infer_return_open,
    infer_return_text,
    parse_type,
)

INT, STR, BOOL, FLOAT = (Primitive(n) for n in ("int", "str", "bool", "float"))
T1, T2, T3 = Generic("T1"), Generic("T2"), Generic("T3")


def tup(*items):
    return TupleType(items)


def fn(*parts):
    """The last part is the return type."""
    return FunctionType(parts[:-1], parts[-1])


def nested(leaf, depth):
    for _ in range(depth - 1):
        leaf = TupleType((leaf,))
    return leaf


# ----- helpers for the brute-force checks, independent of the solution -----

def children(t):
    if isinstance(t, TupleType):
        return t.items
    if isinstance(t, FunctionType):
        return (*t.params, t.returns)
    return ()


def rebuild(t, kids):
    kids = tuple(kids)
    return TupleType(kids) if isinstance(t, TupleType) else FunctionType(kids[:-1], kids[-1])


def replace(t, mapping):
    if isinstance(t, Generic):
        return mapping.get(t.name, t)
    return rebuild(t, [replace(c, mapping) for c in children(t)]) if children(t) else t


def subterms(t):
    yield t
    for c in children(t):
        yield from subterms(c)


def names_in(t):
    return [s.name for s in subterms(t) if isinstance(s, Generic)]


def random_type(rng, depth, generics):
    roll = rng.random()
    if depth == 0 or roll < 0.5:
        if generics and rng.random() < 0.6:
            return Generic(rng.choice(generics))
        return Primitive(rng.choice(("int", "str")))
    if roll < 0.85:
        return TupleType(tuple(random_type(rng, depth - 1, generics)
                               for _ in range(rng.randint(0, 2))))
    return FunctionType(tuple(random_type(rng, depth - 1, generics)
                              for _ in range(rng.randint(0, 2))),
                        random_type(rng, depth - 1, generics))


def brute_force_return(function, args):
    """Try every assignment of argument pieces to generics. Return None when the call fails."""
    if len(args) != len(function.params):
        return None
    names = sorted({n for p in function.params for n in names_in(p)})
    pieces = list({s for a in args for s in subterms(a)})
    for choice in itertools.product(pieces, repeat=len(names)):
        mapping = dict(zip(names, choice))
        if all(replace(p, mapping) == a for p, a in zip(function.params, args)):
            result = replace(function.returns, mapping)
            return None if names_in(result) else result
    return None


def slow_open_return(function, args):
    """Solve equations by rewriting every equation after each step. None when the call fails."""
    far = {f"T{i}": Generic(f"T{100 + i}") for i in range(1, 10)}
    if len(args) != len(function.params):
        return None
    equations = [(p, replace(a, far)) for p, a in zip(function.params, args)]
    result = function.returns
    while equations:
        a, b = equations.pop(0)
        if a == b:
            continue
        if isinstance(b, Generic):
            a, b = b, a
        if isinstance(a, Generic):
            if a.name in names_in(b):
                return None
            step = {a.name: b}
            equations = [(replace(x, step), replace(y, step)) for x, y in equations]
            result = replace(result, step)
        elif (type(a) is not type(b) or isinstance(a, Primitive)
              or len(children(a)) != len(children(b))):
            return None
        else:
            equations = list(zip(children(a), children(b))) + equations
    order = {}
    for name in names_in(result):
        order.setdefault(name, Generic(f"T{len(order) + 1}"))
    return replace(result, order)


class TestTypes(unittest.TestCase):
    def test_equality_is_structural(self):
        self.assertEqual(tup(INT, tup(T1)), tup(Primitive("int"), tup(Generic("T1"))))
        self.assertNotEqual(tup(INT), INT)
        self.assertNotEqual(tup(INT, STR), tup(STR, INT))
        self.assertNotEqual(fn(INT, STR), tup(INT, STR))

    def test_bad_names(self):
        for name in ("", "Int", "T1", "integer"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                Primitive(name)
        for name in ("", "T", "T0", "T01", "T-1", "t1", "int", "T1 ", "T1\n", "T\u0661", "T\u00b2"):
            with self.subTest(name=name), self.assertRaises(ValueError):
                Generic(name)

    def test_bad_parts(self):
        for make in (lambda: TupleType(("int",)), lambda: FunctionType((INT, None), INT),
                     lambda: FunctionType((INT,), "int")):
            with self.assertRaises(ValueError):
                make()

    def test_depth_limit(self):
        self.assertEqual(nested(INT, MAX_DEPTH).depth, MAX_DEPTH)
        with self.assertRaises(ValueError):
            nested(INT, MAX_DEPTH + 1)
        with self.assertRaises(ValueError):
            fn(nested(INT, MAX_DEPTH), INT)


class TestInferReturn(unittest.TestCase):
    def fails(self, function, *args):
        with self.assertRaises(InferenceError):
            infer_return(function, args)

    def test_example_1_no_generics(self):
        self.assertEqual(infer_return(fn(INT, tup(INT, STR), BOOL), [INT, tup(INT, STR)]), BOOL)

    def test_example_2_nested_tuple(self):
        f = fn(T1, tup(T2, tup(INT, T1)), tup(T2, T1))
        self.assertEqual(infer_return(f, [STR, tup(BOOL, tup(INT, STR))]), tup(BOOL, STR))

    def test_example_3_generic_becomes_a_tuple(self):
        self.assertEqual(infer_return(fn(T1, tup(T1, T1)), [tup(INT, STR)]),
                         tup(tup(INT, STR), tup(INT, STR)))

    def test_example_4_conflict(self):
        self.fails(fn(T1, T1, T1), INT, STR)
        self.assertEqual(infer_return(fn(T1, T1, T1), [INT, INT]), INT)

    def test_example_5_other_failures(self):
        self.fails(fn(T1, STR, T1), INT)                 # too few arguments
        self.fails(fn(T1, T1), INT, INT)                 # too many arguments
        self.fails(fn(INT, INT), STR)                    # wrong primitive
        self.fails(fn(tup(T1, T2), T1), tup(INT))        # wrong tuple length
        self.fails(fn(tup(T1), T1), tup(INT, INT))
        self.fails(fn(tup(T1), T1), INT)                 # tuple against primitive
        self.fails(fn(INT, INT), tup(INT))
        self.fails(fn(T1, T2), INT)                      # T2 is never determined

    def test_conflict_inside_nested_types(self):
        self.fails(fn(tup(T1, tup(T1)), T1), tup(INT, tup(STR)))
        self.fails(fn(T1, tup(T1), T1), tup(INT), tup(tup(STR)))

    def test_no_conversion_between_primitives(self):
        self.fails(fn(T1, T1, T1), INT, FLOAT)
        self.fails(fn(FLOAT, FLOAT), INT)
        self.fails(fn(INT, INT), BOOL)

    def test_empty_cases(self):
        self.assertEqual(infer_return(fn(INT), []), INT)
        self.fails(fn(T1), )
        self.assertEqual(infer_return(fn(tup(), T1, T1), [tup(), tup()]), tup())
        self.fails(fn(tup(), INT), tup(INT))

    def test_unused_generic_is_fine(self):
        self.assertEqual(infer_return(fn(T1, T2, T2), [INT, STR]), STR)

    def test_concrete_arguments_required(self):
        for arg in (T1, tup(INT, T2), fn(T1, INT), fn(INT, T1)):
            with self.assertRaises(ValueError) as caught:
                infer_return(fn(T3, INT), [arg])
            self.assertNotIsInstance(caught.exception, InferenceError)

    def test_only_functions_can_be_called(self):
        for run in (infer_return, infer_return_open):
            with self.assertRaises(ValueError):
                run(tup(INT), [INT])
            with self.assertRaises(ValueError):
                run(fn(T1, T1), ["int"])

    def test_calls_do_not_share_state(self):
        f = fn(T1, T1)
        self.assertEqual(infer_return(f, [INT]), INT)
        self.assertEqual(infer_return(f, [STR]), STR)

    def test_deep_types(self):
        deep = nested(INT, MAX_DEPTH)
        self.assertEqual(infer_return(fn(T1, T1, T1), [deep, nested(INT, MAX_DEPTH)]), deep)
        with self.assertRaises(ValueError):
            infer_return(fn(T1, tup(T1)), [deep])

    def test_function_types(self):
        apply = fn(fn(T1, T2), T1, T2)
        self.assertEqual(infer_return(apply, [fn(INT, STR), INT]), STR)
        self.fails(apply, fn(INT, STR), STR)
        self.fails(apply, fn(INT, INT, STR), INT)
        self.fails(apply, tup(INT, STR), INT)
        compose = fn(fn(T1, T2), fn(T2, T3), fn(T1, T3))
        self.assertEqual(infer_return(compose, [fn(INT, STR), fn(STR, BOOL)]), fn(INT, BOOL))
        self.fails(compose, fn(INT, STR), fn(INT, BOOL))

    def test_third_sighting_must_agree_too(self):
        three = fn(T1, T1, T1, T1)
        self.assertEqual(infer_return(three, [INT, INT, INT]), INT)
        self.fails(three, INT, INT, STR)
        self.fails(three, INT, STR, INT)

    def test_conflict_that_only_the_return_part_shows(self):
        same = fn(fn(T1, T1), T1)
        self.assertEqual(infer_return(same, [fn(INT, INT)]), INT)
        self.fails(same, fn(INT, STR))
        self.fails(fn(fn(T1), T1), tup(INT))   # () -> int is not a tuple
        self.fails(fn(tup(), INT), fn(INT))    # an empty tuple is not a function

    def test_random_against_brute_force(self):
        rng = random.Random(11)
        good = bad = 0
        for _ in range(3000):
            names = ["T1", "T2", "T3"][:rng.randint(1, 3)]
            params = [random_type(rng, 2, names) for _ in range(rng.randint(0, 3))]
            f = FunctionType(tuple(params), random_type(rng, 2, names))
            ground = {n: random_type(rng, 1, []) for n in names}
            args = [replace(p, ground) for p in params]
            if args and rng.random() < 0.4:
                args[rng.randrange(len(args))] = random_type(rng, 2, [])
            want = brute_force_return(f, args)
            if want is None:
                bad += 1
                self.fails(f, *args)
            else:
                good += 1
                self.assertEqual(infer_return(f, args), want)
        self.assertGreater(min(good, bad), 500)


class TestText(unittest.TestCase):
    def test_format(self):
        self.assertEqual(format_type(tup(INT, tup(T1, STR))), "[int, [T1, str]]")
        self.assertEqual(format_type(fn(T1, tup(T2), T2)), "(T1, [T2]) -> T2")
        self.assertEqual(format_type(fn(fn(T1, T2), T1, T2)), "((T1) -> T2, T1) -> T2")
        self.assertEqual(format_type(fn(tup())), "() -> []")

    def test_parse(self):
        self.assertEqual(parse_type(" [int,[ T12 ,str] ] "), tup(INT, tup(Generic("T12"), STR)))
        self.assertEqual(parse_type("(int)->(str)->bool"), fn(INT, fn(STR, BOOL)))
        self.assertEqual(parse_type("((int)->str)->bool"), fn(fn(INT, STR), BOOL))
        for name in PRIMITIVES:
            self.assertEqual(parse_type(name), Primitive(name))

    def test_malformed_text(self):
        for text in ("", " ", "[", "]", "[int", "[int,]", "[,int]", "[int str]", "int int", "(int)",
                     "(int) ->", "(int -> str", "int -> str", "-> int", "[int)", "T0", "T01", "T",
                     "T1int", "int1", "Int", "foo", "- > int", "() - > int", "in t", "[int]]",
                     "int\t", "T\u0661", ","):
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse_type(text)

    def test_parse_depth(self):
        text = "[" * (MAX_DEPTH - 1) + "int" + "]" * (MAX_DEPTH - 1)
        self.assertEqual(parse_type(text), nested(INT, MAX_DEPTH))
        self.assertEqual(format_type(parse_type(text)), text)
        for bad in ("[" + text + "]", "[" * 50000, "()->" * 50000 + "int"):
            with self.assertRaises(ValueError):
                parse_type(bad)

    def test_round_trip(self):
        rng = random.Random(5)
        for _ in range(500):
            t = random_type(rng, 4, ["T1", "T2", "T30"])
            self.assertEqual(parse_type(format_type(t)), t)

    def test_infer_text(self):
        self.assertEqual(infer_return_text("(T1, [T2, [int, T1]]) -> [T2, T1]",
                                           ["str", "[bool, [int, str]]"]), "[bool, str]")
        with self.assertRaises(InferenceError):
            infer_return_text("(T1, T1) -> T1", ["int", "str"])


class TestOpen(unittest.TestCase):
    def check(self, function, args, want):
        got = infer_return_open(parse_type(function), [parse_type(a) for a in args])
        self.assertEqual(format_type(got), want)

    def fails(self, function, args):
        with self.assertRaises(InferenceError):
            infer_return_open(parse_type(function), [parse_type(a) for a in args])

    def test_example_6(self):
        self.check("(T1, [T1, T2]) -> T2", ["int", "[T1, [T1, T5]]"], "[int, T1]")

    def test_same_name_on_both_sides_is_two_unknowns(self):
        self.check("(T1) -> T1", ["[T1, int]"], "[T1, int]")
        self.check("(T1, T2) -> [T1, T2]", ["T2", "T1"], "[T1, T2]")

    def test_free_generics_of_both_sides_stay_apart(self):
        # The signature's T2 is free, and the caller's T2 is a different unknown.
        self.check("(T1) -> [T2, T1]", ["T2"], "[T1, T2]")
        self.check("(T1) -> [T1, T2, T1]", ["[T2, T1]"], "[[T1, T2], T3, [T1, T2]]")

    def test_caller_generic_gets_narrowed(self):
        self.check("(int, T1) -> T1", ["T7", "[T7, T7]"], "[int, int]")
        self.check("(T1, T1) -> T1", ["[T4, int]", "[str, T5]"], "[str, int]")

    def test_undetermined_return_stays_generic(self):
        self.check("(int) -> [T9, T3, T9]", ["int"], "[T1, T2, T1]")

    def test_self_containing_type_is_rejected(self):
        self.fails("(T1, T1) -> T1", ["T5", "[T5]"])
        self.fails("(T1, [T1]) -> int", ["T5", "T5"])
        self.fails("(T1, T2, T1, T2) -> int", ["T5", "T6", "[T6]", "[T5]"])
        self.check("(T1, T1) -> T1", ["T5", "T5"], "T1")
        self.check("(T1, T1, T1) -> T1", ["T5", "T6", "T5"], "T1")

    def test_mismatches(self):
        self.fails("(T1, T1) -> T1", ["[T5, int]", "[T5, str]"])
        self.fails("([T1]) -> T1", ["[T5, T6]"])
        self.fails("([T1]) -> T1", ["(T5) -> T6"])
        self.fails("((T1) -> T1) -> T1", ["(T5, T5) -> T5"])
        self.fails("(int) -> int", ["int", "int"])

    def test_shared_structure_stays_small(self):
        # The written result doubles at each step, so it would have 2**60 leaves.
        n, params, args = 60, [Generic("T1")], [Generic("T1")]
        for i in range(1, n + 1):
            params += [TupleType((Generic(f"T{i}"),) * 2), Generic(f"T{i + 1}")]
            args += [Generic(f"T{i + 1}")] * 2
        t = infer_return_open(FunctionType(tuple(params), Generic(f"T{n + 1}")), args)
        self.assertEqual(t.depth, n + 1)
        for _ in range(n):
            self.assertIs(t.items[0], t.items[1])
            t = t.items[0]
        self.assertEqual(t, T1)

    def test_long_chain_is_a_clean_error(self):
        # T1 = [T2], T2 = [T3], ... passes the depth limit only when the result is written out.
        for n, ok in ((MAX_DEPTH - 1, True), (MAX_DEPTH, False), (3000, False)):
            params, args = [], []
            for i in range(1, n + 1):
                params += [Generic(f"T{i}"), Generic(f"T{i}")]
                args += [Generic(f"T{i}"), TupleType((Generic(f"T{i + 1}"),))]
            f = FunctionType(tuple(params), T1)
            if ok:
                self.assertEqual(infer_return_open(f, args), nested(T1, n + 1))
            else:
                with self.assertRaises(ValueError):
                    infer_return_open(f, args)

    def test_random_against_rewriting(self):
        rng = random.Random(23)
        good = bad = 0
        for _ in range(5000):
            names = ["T1", "T2", "T3"]
            params = [random_type(rng, 2, names) for _ in range(rng.randint(0, 3))]
            f = FunctionType(tuple(params), random_type(rng, 2, names))
            ground = {n: random_type(rng, 1, names) for n in names}
            args = [replace(p, ground) if rng.random() < 0.6 else random_type(rng, 2, names)
                    for p in params]
            want = slow_open_return(f, args)
            if want is None:
                bad += 1
                with self.assertRaises(InferenceError):
                    infer_return_open(f, args)
            else:
                good += 1
                self.assertEqual(infer_return_open(f, args), want)
        self.assertGreater(min(good, bad), 500)

    def test_agrees_with_base_on_concrete_arguments(self):
        rng = random.Random(31)
        for _ in range(1000):
            params = [random_type(rng, 2, ["T1", "T2"]) for _ in range(2)]
            args = [random_type(rng, 1, []) if rng.random() < 0.3 else
                    replace(p, {"T1": INT, "T2": tup(STR)}) for p in params]
            f = FunctionType(tuple(params), random_type(rng, 1, names_in(TupleType(tuple(params)))))
            try:
                want = infer_return(f, args)
            except InferenceError:
                with self.assertRaises(InferenceError):
                    infer_return_open(f, args)
            else:
                self.assertEqual(infer_return_open(f, args), want)


if __name__ == "__main__":
    unittest.main()
