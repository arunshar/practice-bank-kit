import itertools
import random
import unittest

from solution import (
    MAX_DEPTH,
    PRIMITIVES,
    ConflictError,
    Function,
    FunctionType,
    Generic,
    InferenceError,
    Node,
    Primitive,
    TupleType,
    bind_generics,
    format_type,
    get_return_type,
    infer_return,
    infer_return_open,
    infer_return_text,
    is_generic_type,
    parse_type,
    substitute_generics,
)

# ===== The main problem: Node, Function and get_return_type =====
# A plain spec is a name or a list of specs, for example ["T1", ["int", "str"]].


def node(spec):
    return Node(spec) if isinstance(spec, str) else Node([node(item) for item in spec])


def signature(*specs):
    """The last spec is the output type."""
    return Function([node(spec) for spec in specs[:-1]], node(specs[-1]))


def spec_text(spec):
    return spec if isinstance(spec, str) else "[" + ",".join(map(spec_text, spec)) + "]"


def spec_parts(spec):
    """Yield the spec and every spec inside it."""
    yield spec
    if not isinstance(spec, str):
        for item in spec:
            yield from spec_parts(item)


def spec_generics(spec):
    return {s for s in spec_parts(spec) if isinstance(s, str) and s not in PRIMITIVES}


def spec_replace(spec, mapping):
    if isinstance(spec, str):
        return mapping.get(spec, spec)
    return [spec_replace(item, mapping) for item in spec]


def spec_brute_force(params, output, actual):
    """Try every piece of the actual types for every generic. Return None when the call fails."""
    if len(params) != len(actual):
        return None
    names = sorted(set().union(*(spec_generics(p) for p in params)))
    pieces = list({spec_text(s): s for a in actual for s in spec_parts(a)}.values())
    for choice in itertools.product(pieces, repeat=len(names)):
        mapping = dict(zip(names, choice))
        if [spec_replace(p, mapping) for p in params] == actual:
            result = spec_replace(output, mapping)
            return None if spec_generics(result) else result
    return None


def random_spec(rng, depth, generics):
    if depth == 0 or rng.random() < 0.5:
        if generics and rng.random() < 0.6:
            return rng.choice(generics)
        return rng.choice(("int", "str"))
    return [random_spec(rng, depth - 1, generics) for _ in range(rng.randint(0, 3))]


def all_nodes(root):
    found = [root]
    for child in root.children or ():
        found.extend(all_nodes(child))
    return found


class TestNodeText(unittest.TestCase):
    def test_text_of_nodes(self):
        self.assertEqual(str(node("int")), "int")
        self.assertEqual(str(node("T1")), "T1")
        self.assertEqual(str(node(["int", ["T1", "str"]])), "[int,[T1,str]]")
        self.assertEqual(str(node([])), "[]")
        self.assertEqual(str(node(["int"])), "[int]")

    def test_text_of_functions(self):
        f = signature("T1", ["T2", "float"], ["T2", "T1"])
        self.assertEqual(str(f), "(T1,[T2,float]) -> [T2,T1]")
        self.assertEqual(str(signature("int")), "() -> int")

    def test_text_with_spaces(self):
        f = signature("T1", ["T2", ["int", "float"]], ["T2", "T1"])
        self.assertEqual(f.to_str(", "), "(T1, [T2, [int, float]]) -> [T2, T1]")
        self.assertEqual(f.parameters[1].to_str(", "), "[T2, [int, float]]")
        self.assertEqual(f.to_str(), str(f))

    def test_equality(self):
        self.assertEqual(node(["int", ["T1"]]), node(["int", ["T1"]]))
        self.assertNotEqual(node(["int"]), node("int"))
        self.assertNotEqual(node(["int", "str"]), node(["str", "int"]))
        self.assertNotEqual(node([["int"], "str"]), node([["int", "str"]]))
        self.assertNotEqual(node("int"), "int")

    def test_clone_shares_no_node(self):
        first = node(["int", ["T1", "str"], []])
        second = first.clone()
        self.assertEqual(first, second)
        self.assertFalse({id(n) for n in all_nodes(first)} & {id(n) for n in all_nodes(second)})
        second.children.append(node("int"))
        self.assertEqual(str(first), "[int,[T1,str],[]]")

    def test_list_is_copied(self):
        items = [node("int")]
        pair = Node(items)
        f = Function(items, node("int"))
        items.append(node("str"))
        self.assertEqual((str(pair), str(f)), ("[int]", "(int) -> int"))

    def test_bad_nodes(self):
        for bad in ("", "[int]", "int,str", "T1 ", None, 3, ["int"], [node("int"), None]):
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                Node(bad)
        for params, output in ((["int"], node("int")), ([node("int")], "int")):
            with self.assertRaises(ValueError):
                Function(params, output)


class TestGetReturnType(unittest.TestCase):
    def gives(self, specs, actual, want):
        self.assertEqual(str(get_return_type([node(a) for a in actual], signature(*specs))), want)

    def fails(self, specs, actual, error, text=""):
        with self.assertRaises(TypeError) as caught:
            get_return_type([node(a) for a in actual], signature(*specs))
        self.assertIs(type(caught.exception), error)
        self.assertIn(text, str(caught.exception))

    def test_source_example_1(self):
        self.gives(("T1", "T2", "int", "T1", ["T1", "T2"]), ("int", "str", "int", "int"), "[int,str]")

    def test_source_example_2(self):
        self.gives((["T1", "float"], "T2", "T3", ["T3", "T1"]),
                   (["str", "float"], ["int", "str"], "int"), "[int,str]")

    def test_source_example_3(self):
        self.fails(("T1", "T1", "T1"), ("int", "str"), ConflictError, "T1 cannot be both int and str")

    def test_source_example_4(self):
        self.fails(("T1", "T2", "int", "T1", ["T1", "T2"]), ("int", "str", "float", "int"),
                   TypeError, "parameter 3: expected int but received float")

    def test_source_example_5(self):
        self.gives((["T1", "float"], "T1", ["T1", ["T1", "float"]]),
                   (["str", "float"], "str"), "[str,[str,float]]")

    def test_source_example_6(self):
        self.gives(([["T", "float"], "T"], "S", ["S", "T"]),
                   ([["str", "float"], "str"], ["float", "int"]), "[[float,int],str]")

    def test_no_generics(self):
        self.gives(("int", ["int", "str"], "bool"), ("int", ["int", "str"]), "bool")
        self.gives(("char",), (), "char")

    def test_wrong_number_of_parameters(self):
        self.fails(("T1", "str", "T1"), ("int",), TypeError, "expected 2 parameters, got 1")
        self.fails(("T1", "T1"), ("int", "int"), TypeError, "expected 1 parameters, got 2")
        self.fails(("int",), ("int",), TypeError)

    def test_shape_mismatch(self):
        self.fails((["T1", "T2"], "T1"), (["int"],), TypeError)
        self.fails((["T1"], "T1"), (["int", "int"],), TypeError)
        self.fails((["T1"], "T1"), ("int",), TypeError)
        self.fails(("int", "int"), (["int"],), TypeError)
        self.fails(([], "int"), (["int"],), TypeError)
        self.gives(([], "T1", "T1"), ([], []), "[]")

    def test_conflict_between_whole_tuples(self):
        self.fails(("T1", ["T1"], "T1"), (["int"], [["str"]]), ConflictError)
        self.fails(("T1", "T1", "T1"), ("int", ["int"]), ConflictError)
        self.fails(("T1", "T1", "T1", "T1"), ("int", "int", "str"), ConflictError, "parameter 3")
        self.gives(("T1", ["T1"], "T1"), (["int"], [["int"]]), "[int]")

    def test_no_conversion(self):
        self.fails(("float", "float"), ("int",), TypeError)
        self.fails(("int", "int"), ("bool",), TypeError)

    def test_undetermined_output(self):
        self.fails(("T1", "T2"), ("int",), TypeError, "T2")
        self.gives(("T1", "T2", "T2"), ("int", "str"), "str")

    def test_a_name_that_only_looks_like_a_primitive_is_a_generic(self):
        function = signature("Int", ["Int", "float"], ["float", "Int"])
        result = get_return_type([node(["str"]), node([["str"], "float"])], function)
        self.assertEqual(str(result), "[float,[str]]")
        with self.assertRaises(ConflictError):
            get_return_type([node("int"), node(["str", "float"])], function)

    def test_actual_parameters_must_be_concrete(self):
        for actual in ("T1", ["int", ["S"]]):
            with self.assertRaises(ValueError):
                get_return_type([node(actual)], signature("T1", "T1"))

    def test_result_shares_no_node(self):
        actual = [node(["int", ["str"]])]
        f = signature("T1", ["T1", "T1", ["int"]])
        result = get_return_type(actual, f)
        self.assertEqual(str(result), "[[int,[str]],[int,[str]],[int]]")
        nodes = all_nodes(result)
        self.assertEqual(len({id(n) for n in nodes}), len(nodes))
        inputs = all_nodes(actual[0]) + all_nodes(f.output_type) + all_nodes(f.parameters[0])
        self.assertFalse({id(n) for n in nodes} & {id(n) for n in inputs})

    def test_calls_do_not_share_state(self):
        f = signature("T1", "T1")
        self.assertEqual(str(get_return_type([node("int")], f)), "int")
        self.assertEqual(str(get_return_type([node("str")], f)), "str")
        self.assertEqual(str(f), "(T1) -> T1")

    def test_helpers(self):
        for spec, want in (("int", False), ("T1", True), ("S", True), ("Int", True), ([], False),
                           (["int", ["str"]], False), (["int", ["T"]], True)):
            self.assertIs(is_generic_type(node(spec)), want)
        found = {}
        bind_generics(node(["T1", ["S"]]), node(["int", [["str"]]]), found)
        self.assertEqual({name: str(bound) for name, bound in found.items()}, {"T1": "int", "S": "[str]"})
        self.assertEqual(str(substitute_generics(node(["S", "bool"]), {"S": node(["str"])})), "[[str],bool]")

    def test_200_levels(self):
        deep = "int"
        for _ in range(199):
            deep = [deep]
        self.gives(("T1", "T1", deep, "T1"), (deep, deep, deep), "[" * 199 + "int" + "]" * 199)

    def test_random_against_brute_force(self):
        rng = random.Random(1101)
        good = bad = 0
        for _ in range(1500):
            names = ["T1", "S", "T"][:rng.randint(1, 3)]
            params = [random_spec(rng, 2, names) for _ in range(rng.randint(0, 3))]
            output = random_spec(rng, 2, names)
            ground = {name: random_spec(rng, 1, []) for name in names}
            actual = [spec_replace(p, ground) for p in params]
            if actual and rng.random() < 0.4:
                actual[rng.randrange(len(actual))] = random_spec(rng, 2, [])
            want = spec_brute_force(params, output, actual)
            if want is None:
                bad += 1
                with self.assertRaises(TypeError):
                    get_return_type([node(a) for a in actual], signature(*params, output))
            else:
                good += 1
                self.gives((*params, output), actual, spec_text(want))
        self.assertGreater(min(good, bad), 300)


# ===== The bank's own practice version =====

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


class TestDepthAndParts(unittest.TestCase):
    def test_functions_count_toward_the_depth_limit_of_200(self):
        self.assertEqual(MAX_DEPTH, 200)
        in_return = in_parameter = Primitive("int")
        for _ in range(199):
            in_return = FunctionType((), in_return)
            in_parameter = FunctionType((in_parameter,), Primitive("int"))
        for deepest in (in_return, in_parameter):
            self.assertEqual(parse_type(format_type(deepest)), deepest)
            for too_deep in ((lambda t=deepest: FunctionType((), t)),
                             (lambda t=deepest: FunctionType((t,), Primitive("int"))),
                             (lambda t=deepest: TupleType((t,))),
                             (lambda t=deepest: parse_type("() -> " + format_type(t))),
                             (lambda t=deepest: parse_type("[" + format_type(t) + "]"))):
                with self.assertRaises(ValueError):
                    too_deep()

    def test_a_list_of_parts_makes_the_same_type(self):
        number = Primitive("int")
        self.assertEqual(TupleType([number, number]), TupleType((number, number)))
        self.assertEqual(FunctionType([number], number), FunctionType((number,), number))


class TestInferReturn(unittest.TestCase):
    def fails(self, function, *args):
        with self.assertRaises(InferenceError):
            infer_return(function, args)

    def test_practice_1_no_generics(self):
        self.assertEqual(infer_return(fn(INT, tup(INT, STR), BOOL), [INT, tup(INT, STR)]), BOOL)

    def test_practice_2_nested_tuple(self):
        f = fn(T1, tup(T2, tup(INT, T1)), tup(T2, T1))
        self.assertEqual(infer_return(f, [STR, tup(BOOL, tup(INT, STR))]), tup(BOOL, STR))

    def test_practice_3_generic_becomes_a_tuple(self):
        self.assertEqual(infer_return(fn(T1, tup(T1, T1)), [tup(INT, STR)]),
                         tup(tup(INT, STR), tup(INT, STR)))

    def test_practice_4_conflict(self):
        self.fails(fn(T1, T1, T1), INT, STR)
        self.assertEqual(infer_return(fn(T1, T1, T1), [INT, INT]), INT)

    def test_practice_5_other_failures(self):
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

    def test_practice_6(self):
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
        for n, ok in ((MAX_DEPTH - 1, True), (MAX_DEPTH, False), (1050, False)):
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
        for _ in range(3000):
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
        self.assertGreater(min(good, bad), 300)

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
