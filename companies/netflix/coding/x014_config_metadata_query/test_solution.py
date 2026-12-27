"""Tests for x014. Run with: practicebank test x014 --target solution"""

import copy
import json
import random
import time
import unittest

from solution import MAX_DEPTH, ConfigIndex, build_index, execute_by_scan


def sample():
    return {
        "basic": {"tier": "basic", "price": 8, "devices": ["phone"],
                  "playback": {"quality": "sd", "ads": True}},
        "standard": {"tier": "standard", "price": 15, "devices": ["phone", "tv"],
                     "playback": {"audio": ["stereo"]}},
        "premium": {"tier": "premium", "price": 23, "devices": ["phone", "tv", "laptop"],
                    "playback": {"quality": "uhd", "audio": ["stereo", "spatial"]},
                    "regions": [{"code": "US", "streams": 4}, {"code": "BR", "streams": 2}]},
        "game_pack": {"tier": "addon", "devices": ["phone"], "playback": None,
                      "regions": [{"code": "US", "streams": 2}]},
        "trial": {"tier": "basic"},
    }


def sample_defaults():
    return {"price": 0, "playback": {"quality": "hd", "ads": False}}


EVERYONE = ["basic", "game_pack", "premium", "standard", "trial"]

# Every row of the table in question.md.
EXAMPLES = [
    ({"tier": "basic"}, ["basic", "trial"]),
    ({"devices": "tv"}, ["premium", "standard"]),
    ({"playback": {"quality": "hd"}}, ["standard", "trial"]),
    ({"playback": {"ads": False}}, ["premium", "standard", "trial"]),
    ({"price": {"$lt": 10}}, ["basic", "game_pack", "trial"]),
    ({"tier": "basic", "price": {"$gt": 0}}, ["basic"]),
    ({"$or": [{"playback": {"quality": "uhd"}}, {"price": 0}]},
     ["game_pack", "premium", "trial"]),
    ({"playback": {"$not": {"ads": True}}}, ["game_pack", "premium", "standard", "trial"]),
    ({"devices": {"$exists": False}}, ["trial"]),
    ({"playback": {"audio": {"$all": ["stereo", "spatial"]}}}, ["premium"]),
    ({"tier": {"$in": ["addon", "premium"]}}, ["game_pack", "premium"]),
    ({"regions": {"code": "US", "streams": 2}}, ["game_pack", "premium"]),
    ({"regions": {"$elem": {"code": "US", "streams": 2}}}, ["game_pack"]),
    ({"regions": {"$elem": {"$not": {"code": "US"}}}}, ["premium"]),
    ({"price": True}, []),
    ({}, EVERYONE),
]


# ------------------------------------------------------- slow reference answer


def with_defaults(defaults, config):
    """Copy config, then add each missing field from defaults."""
    full = copy.deepcopy(config)
    for key, value in defaults.items():
        if key not in full:
            full[key] = copy.deepcopy(value)
        elif isinstance(full[key], dict) and isinstance(value, dict):
            full[key] = with_defaults(value, full[key])
    return full


def unpack(value):
    """All non-array values inside value, when value is an array, else value."""
    if not isinstance(value, list):
        return [value]
    return [inner for item in value for inner in unpack(item)]


def reach(root, path):
    """All values at path. The path is walked again from the root each time."""
    here = [root]
    for key in path:
        here = [item[key] for value in here for item in unpack(value)
                if isinstance(item, dict) and key in item]
    return here


def same(left, right):
    """JSON equality for scalars. The texts "1" and "true" differ."""
    if isinstance(left, float) and left.is_integer():
        left = int(left)
    if isinstance(right, float) and right.is_integer():
        right = int(right)
    return json.dumps(left) == json.dumps(right)


def compare(operator, stored, bound):
    text = isinstance(stored, str) and isinstance(bound, str)
    number = type(stored) in (int, float) and type(bound) in (int, float)
    if not text and not number:
        return False
    return {"$gt": stored > bound, "$gte": stored >= bound,
            "$lt": stored < bound, "$lte": stored <= bound}[operator]


def holds(root, path, condition):
    here = reach(root, path)
    scalars = [v for value in here for v in unpack(value) if not isinstance(v, dict)]
    if not isinstance(condition, dict):
        return any(same(v, condition) for v in scalars)
    answers = []
    for key, argument in condition.items():
        if key == "$and":
            answers.append(all([holds(root, path, part) for part in argument]))
        elif key == "$or":
            answers.append(any([holds(root, path, part) for part in argument]))
        elif key == "$not":
            answers.append(not holds(root, path, argument))
        elif key == "$exists":
            answers.append((len(here) > 0) is argument)
        elif key == "$in":
            answers.append(any([same(v, w) for v in scalars for w in argument]))
        elif key == "$all":
            answers.append(all([any(same(v, w) for v in scalars) for w in argument]))
        elif key == "$elem":
            items = [item for value in here if isinstance(value, list) for item in value]
            answers.append(any([holds(item, (), argument) for item in items]))
        elif key.startswith("$"):
            answers.append(any([compare(key, v, argument) for v in scalars]))
        else:
            answers.append(holds(root, path + (key,), argument))
    return all(answers)


def slow_answer(configs, defaults, query):
    return sorted(name for name, config in configs.items()
                  if holds(with_defaults(defaults, config), (), query))


# ----------------------------------------------------------------- generators

SCALARS = [None, True, False, 0, 1, 1.0, 2, 2.5, "a", "b", "1", ""]


def random_value(rng, depth):
    roll = rng.random()
    if depth == 0 or roll < 0.45:
        return rng.choice(SCALARS)
    if roll < 0.7:
        return [random_value(rng, depth - 1) for _ in range(rng.randint(0, 3))]
    return random_config(rng, depth - 1)


def random_config(rng, depth=3):
    return {key: random_value(rng, depth) for key in "xyz" if rng.random() < 0.6}


def random_condition(rng, depth, on_field):
    """A random legal condition. Outside a field only some operators are legal."""
    if on_field and (depth == 0 or rng.random() < 0.3):
        kind = rng.randrange(5)
        if kind == 0:
            return {"$exists": rng.random() < 0.5}
        if kind == 1:
            return {rng.choice(["$in", "$all"]): rng.sample(SCALARS, rng.randint(1, 2))}
        if kind == 2:
            return {rng.choice(["$gt", "$gte", "$lt", "$lte"]): rng.choice([0, 1, 2.5, "a", "b"])}
        return rng.choice(SCALARS)
    depth = max(depth - 1, 0)
    kind = rng.randrange(8 if on_field else 6)
    if kind == 0:
        return {rng.choice(["$and", "$or"]):
                [random_condition(rng, depth, on_field) for _ in range(rng.randint(1, 3))]}
    if kind == 1:
        return {"$not": random_condition(rng, depth, on_field)}
    if kind >= 6:
        return {"$elem": random_condition(rng, depth, True)}
    keys = rng.sample("xyz", rng.randint(1, 2))
    return {key: random_condition(rng, depth, True) for key in keys}


def nested_config(levels):
    """A config with exactly this many objects inside each other."""
    config = {}
    for _ in range(levels - 1):
        config = {"k": config}
    return config


# ---------------------------------------------------------------------- tests


class ExampleTests(unittest.TestCase):
    def test_question_table(self):
        index = build_index(sample(), sample_defaults())
        for query, expected in EXAMPLES:
            with self.subTest(query=query):
                self.assertEqual(index.execute(query), expected)

    def test_question_table_by_scan(self):
        for query, expected in EXAMPLES:
            with self.subTest(query=query):
                self.assertEqual(execute_by_scan(sample(), query, sample_defaults()), expected)

    def test_question_table_against_the_slow_answer(self):
        for query, expected in EXAMPLES:
            with self.subTest(query=query):
                self.assertEqual(slow_answer(sample(), sample_defaults(), query), expected)

    def test_matching_configs_come_back_without_defaults(self):
        index = build_index(sample(), sample_defaults())
        result = index.execute_with_configs({"tier": "basic"})
        self.assertEqual(result, {"basic": sample()["basic"], "trial": {"tier": "basic"}})
        self.assertEqual(list(result), ["basic", "trial"])


class DefaultTests(unittest.TestCase):
    def test_no_defaults_means_a_missing_field_stays_missing(self):
        index = build_index({"a": {}, "b": {"f": None}})
        self.assertEqual(index.execute({"f": None}), ["b"])
        self.assertEqual(index.execute({"f": {"$exists": True}}), ["b"])
        self.assertEqual(index.execute({"f": {"$exists": False}}), ["a"])
        self.assertEqual(index.execute({"f": {"$not": 1}}), ["a", "b"])

    def test_explicit_null_blocks_the_default(self):
        index = build_index({"a": {}, "b": {"f": None}}, {"f": 1})
        self.assertEqual(index.execute({"f": 1}), ["a"])
        self.assertEqual(index.execute({"f": None}), ["b"])

    def test_scalar_or_array_replaces_a_whole_default_object(self):
        configs = {"empty": {"p": {}}, "none": {}, "scalar": {"p": 5},
                   "array": {"p": [{"other": 1}]}, "own": {"p": {"q": 2}}}
        index = build_index(configs, {"p": {"q": 1, "r": 1}})
        self.assertEqual(index.execute({"p": {"q": 1}}), ["empty", "none"])
        self.assertEqual(index.execute({"p": {"r": 1}}), ["empty", "none", "own"])
        self.assertEqual(index.execute({"p": {"r": {"$exists": False}}}), ["array", "scalar"])

    def test_object_replaces_a_scalar_default(self):
        index = build_index({"a": {"f": {"g": 1}}, "b": {}}, {"f": 1})
        self.assertEqual(index.execute({"f": 1}), ["b"])
        self.assertEqual(index.execute({"f": {"g": 1}}), ["a"])

    def test_default_arrays_are_replaced_and_not_joined(self):
        defaults = {"tags": ["x", {"code": "US"}]}
        index = build_index({"a": {}, "b": {"tags": ["y"]}, "c": {"tags": []}}, defaults)
        self.assertEqual(index.execute({"tags": "x"}), ["a"])
        self.assertEqual(index.execute({"tags": {"code": "US"}}), ["a"])
        self.assertEqual(index.execute({"tags": {"$elem": {"code": "US"}}}), ["a"])
        self.assertEqual(index.execute({"tags": {"$exists": True}}), ["a", "b", "c"])

    def test_defaults_do_not_reach_inside_arrays(self):
        index = build_index({"a": {"p": [{}]}}, {"p": {"q": 1}})
        self.assertEqual(index.execute({"p": {"q": 1}}), [])

    def test_restating_the_default_changes_no_answer(self):
        index = build_index({"a": {"f": 1}, "b": {}}, {"f": 1})
        self.assertEqual(index.execute({"f": 1}), ["a", "b"])
        self.assertEqual(index.execute({"f": {"$gte": 1}}), ["a", "b"])


class MatchingTests(unittest.TestCase):
    def test_types_stay_apart(self):
        index = build_index({"bool": {"f": True}, "int": {"f": 1},
                             "float": {"f": 1.0}, "text": {"f": "1"}, "null": {"f": None}})
        self.assertEqual(index.execute({"f": True}), ["bool"])
        self.assertEqual(index.execute({"f": 1}), ["float", "int"])
        self.assertEqual(index.execute({"f": "1"}), ["text"])
        self.assertEqual(index.execute({"f": None}), ["null"])

    def test_range_touching_and_types(self):
        index = build_index({"four": {"f": 4}, "five": {"f": 5}, "six": {"f": 6},
                             "text": {"f": "5"}, "bool": {"f": True}, "null": {"f": None}})
        self.assertEqual(index.execute({"f": {"$gt": 5}}), ["six"])
        self.assertEqual(index.execute({"f": {"$gte": 5}}), ["five", "six"])
        self.assertEqual(index.execute({"f": {"$lt": 5}}), ["four"])
        self.assertEqual(index.execute({"f": {"$lte": 5}}), ["five", "four"])
        self.assertEqual(index.execute({"f": {"$gte": "5"}}), ["text"])
        self.assertEqual(index.execute({"f": {"$gte": 5, "$lt": 6}}), ["five"])

    def test_two_bounds_may_use_two_array_items(self):
        index = build_index({"apart": {"f": [0, 9]}, "inside": {"f": [3]}})
        bounds = {"$gte": 1, "$lt": 5}
        self.assertEqual(index.execute({"f": bounds}), ["apart", "inside"])
        self.assertEqual(index.execute({"f": {"$elem": bounds}}), ["inside"])

    def test_nested_and_empty_arrays(self):
        index = build_index({"deep": {"f": [[1, [2]], 3]}, "empty": {"f": []}, "gone": {}})
        self.assertEqual(index.execute({"f": 2}), ["deep"])
        self.assertEqual(index.execute({"f": {"$exists": True}}), ["deep", "empty"])
        self.assertEqual(index.execute({"f": {"$elem": {"$all": [1, 2]}}}), ["deep"])
        self.assertEqual(index.execute({"f": {"$elem": {"$all": [1, 3]}}}), [])

    def test_elem_needs_an_array(self):
        index = build_index({"array": {"f": [1]}, "scalar": {"f": 1}, "object": {"f": {"g": 1}}})
        self.assertEqual(index.execute({"f": {"$elem": 1}}), ["array"])
        self.assertEqual(index.execute({"f": {"$elem": {"g": 1}}}), [])

    def test_not_around_elem(self):
        configs = {"split": {"f": [{"a": 1, "b": 2}, {"a": 2, "b": 1}]},
                   "joined": {"f": [{"a": 1, "b": 1}]}, "none": {}}
        index = build_index(configs)
        query = {"f": {"$not": {"$elem": {"a": 1, "b": 1}}}}
        self.assertEqual(index.execute(query), ["none", "split"])

    def test_operators_and_fields_mix_with_and(self):
        index = build_index({"a": {"f": {"g": 1}}, "b": {"f": {"g": 1, "h": 1}}})
        query = {"f": {"g": 1, "$not": {"h": 1}, "$exists": True}}
        self.assertEqual(index.execute(query), ["a"])

    def test_dots_and_empty_keys_are_plain_text(self):
        index = build_index({"dot": {"a.b": 1}, "nest": {"a": {"b": 1}}, "blank": {"": 1}})
        self.assertEqual(index.execute({"a.b": 1}), ["dot"])
        self.assertEqual(index.execute({"a": {"b": 1}}), ["nest"])
        self.assertEqual(index.execute({"": 1}), ["blank"])

    def test_unknown_field_and_empty_collection(self):
        self.assertEqual(build_index(sample()).execute({"nope": 1}), [])
        self.assertEqual(build_index({}).execute({}), [])
        self.assertEqual(build_index({}, {"f": 1}).execute({"f": 1}), [])


class AdversarialTests(unittest.TestCase):
    def check(self, configs, defaults, query, expected):
        self.assertEqual(build_index(configs, defaults).execute(query), expected)
        self.assertEqual(execute_by_scan(configs, query, defaults), expected)
        self.assertEqual(slow_answer(configs, defaults, query), expected)

    def test_default_three_levels_down_is_blocked_at_each_level(self):
        defaults = {"a": {"b": {"c": 0}}}
        configs = {"top": {"a": 1}, "mid": {"a": {"b": []}}, "low": {"a": {"b": {"c": 5}}},
                   "side": {"a": {"b": {"d": 1}}}, "bare": {}}
        self.check(configs, defaults, {"a": {"b": {"c": 0}}}, ["bare", "side"])
        self.check(configs, defaults, {"a": {"b": {"c": {"$lte": 0}}}}, ["bare", "side"])
        self.check(configs, defaults, {"a": {"b": {"c": {"$exists": False}}}}, ["mid", "top"])

    def test_negation_twice_around_an_inexact_condition(self):
        configs = {"split": {"f": [{"a": 1}, {"b": 1}]}, "one": {"f": [{"a": 1, "b": 1}]},
                   "none": {}}
        both = {"f": {"$elem": {"a": 1, "b": 1}}}
        self.check(configs, {}, {"$not": {"$not": both}}, ["one"])
        self.check(configs, {}, {"$or": [{"$not": both}, {"f": {"a": 7}}]}, ["none", "split"])

    def test_zero_negative_and_large_numbers(self):
        configs = {"minus": {"f": -1}, "zero": {"f": 0}, "negzero": {"f": -0.0},
                   "false": {"f": False}, "big": {"f": 2**53 + 1}}
        self.check(configs, {}, {"f": 0}, ["negzero", "zero"])
        self.check(configs, {}, {"f": {"$lt": 0}}, ["minus"])
        self.check(configs, {}, {"f": {"$gt": 2**53}}, ["big"])

    def test_elem_with_a_missing_field_and_an_empty_array(self):
        configs = {"empty": {"f": []}, "null": {"f": [None]}, "obj": {"f": [{}]}, "gone": {}}
        self.check(configs, {}, {"f": {"$elem": {"a": {"$exists": False}}}}, ["null", "obj"])
        self.check(configs, {}, {"f": {"$elem": {"$exists": True}}}, ["null", "obj"])


class UpdateTests(unittest.TestCase):
    def test_put_replaces_the_whole_config(self):
        index = build_index({"a": {"f": 1, "g": 1}}, {"g": 0})
        index.put("a", {"f": 2})
        self.assertEqual(index.execute({"f": 1}), [])
        self.assertEqual(index.execute({"f": 2}), ["a"])
        self.assertEqual(index.execute({"g": 0}), ["a"])
        self.assertEqual(index.execute({"g": 1}), [])

    def test_remove(self):
        index = build_index({"a": {"f": [1, 1]}, "b": {"f": 1}}, {"f": 1})
        index.remove("a")
        self.assertEqual(index.execute({"f": 1}), ["b"])
        self.assertEqual(index.execute({}), ["b"])
        with self.assertRaises(KeyError):
            index.remove("a")

    def test_failed_put_changes_nothing(self):
        index = build_index({"a": {"f": 1}})
        with self.assertRaises(ValueError):
            index.put("a", {"f": float("nan")})
        self.assertEqual(index.execute({"f": 1}), ["a"])

    def test_no_shared_state_with_the_caller(self):
        configs, defaults = {"a": {"f": [1]}, "b": {}}, {"g": [{"h": 1}]}
        index = build_index(configs, defaults)
        configs["a"]["f"].append(2)
        defaults["g"].append({"h": 2})
        index.execute_with_configs({})["a"]["f"].append(3)
        self.assertEqual(index.execute_with_configs({"f": 1}), {"a": {"f": [1]}})
        self.assertEqual(index.execute({"g": {"$elem": {"h": 2}}}), [])
        index.remove("a")
        self.assertEqual(index.execute({"f": {"$exists": True}}), [])

    def test_queries_do_not_change_later_answers(self):
        index = build_index(sample(), sample_defaults())
        for _ in range(3):
            for query, expected in EXAMPLES:
                self.assertEqual(index.execute(query), expected)


class ValidationTests(unittest.TestCase):
    def test_bad_queries(self):
        bad = [None, 1, [], {"f": {}}, {"f": [1]}, {"$and": []}, {"$or": {}}, {"$or": [1]},
               {"$in": [1]}, {"$exists": True}, {"$elem": {"f": 1}}, {"$gt": 1}, {"$nope": 1},
               {"f": {"$nope": 1}}, {"f": {"$in": []}}, {"f": {"$in": 1}}, {"f": {"$all": []}},
               {"f": {"$in": [[1]]}}, {"f": {"$exists": 1}}, {"f": {"$gt": True}},
               {"f": {"$gt": None}}, {"f": {"$lt": [1]}}, {"f": {"$elem": {}}}, {"f": {"$not": {}}},
               {"f": float("nan")}, {1: 1}, {"$not": 1}]
        index = build_index(sample())
        for query in bad:
            with self.subTest(query=query):
                with self.assertRaises(ValueError):
                    index.execute(query)
                with self.assertRaises(ValueError):
                    execute_by_scan(sample(), query)

    def test_bad_configs(self):
        bad = [None, [], 1, {"$f": 1}, {"f": {"$g": 1}}, {1: 1}, {"f": (1,)},
               {"f": float("inf")}, {"f": [{"g": {1, 2}}]}]
        for config in bad:
            with self.subTest(config=config):
                with self.assertRaises(ValueError):
                    build_index({"a": config})
                with self.assertRaises(ValueError):
                    execute_by_scan({"a": config}, {})
                if config is not None:
                    with self.assertRaises(ValueError):
                        ConfigIndex(config)

    def test_bad_name(self):
        with self.assertRaises(ValueError):
            build_index({1: {}})
        with self.assertRaises(ValueError):
            execute_by_scan({1: {}}, {})

    def test_config_depth_limit(self):
        index = build_index({"a": nested_config(MAX_DEPTH)}, nested_config(MAX_DEPTH))
        self.assertEqual(index.execute({"k": {"$exists": True}}), ["a"])
        index.remove("a")
        for levels in (MAX_DEPTH + 1, 5000):
            with self.assertRaises(ValueError):
                build_index({"a": nested_config(levels)})
        arrays = []
        for _ in range(5000):
            arrays = [arrays]
        with self.assertRaises(ValueError):
            build_index({"a": {"f": arrays}})

    def test_query_depth_limit(self):
        def nested_query(conditions):
            query = 1  # A plain value is one condition.
            for _ in range(conditions - 1):
                query = {"k": query}
            return query

        index = build_index({"a": nested_query(MAX_DEPTH)})
        self.assertEqual(index.execute(nested_query(MAX_DEPTH)), ["a"])
        for conditions in (MAX_DEPTH + 1, 5000):
            with self.assertRaises(ValueError):
                index.execute(nested_query(conditions))


class RandomTests(unittest.TestCase):
    def test_against_the_slow_answer_with_updates(self):
        rng = random.Random(14)
        matched = 0
        for _ in range(1_500):
            defaults = random_config(rng) if rng.random() < 0.7 else {}
            configs = {f"n{i}": random_config(rng) for i in range(rng.randint(0, 7))}
            index = build_index(configs, defaults)
            for _ in range(12):
                name = f"n{rng.randrange(8)}"
                if name in configs and rng.random() < 0.4:
                    del configs[name]
                    index.remove(name)
                else:
                    configs[name] = random_config(rng)
                    index.put(name, configs[name])
                query = random_condition(rng, 3, False)
                expected = slow_answer(configs, defaults, query)
                matched += 0 < len(expected) < len(configs)
                self.assertEqual(index.execute(query), expected, (configs, defaults, query))
                self.assertEqual(execute_by_scan(configs, query, defaults), expected)
        self.assertGreater(matched, 1_000)  # Many queries split the names.

    def test_many_selective_queries_are_fast(self):
        count = 10_000
        index = build_index({f"n{i}": {"id": i, "group": {"half": i % 2}} for i in range(count)})
        start = time.perf_counter()
        for i in range(3_000):
            query = {"id": i, "group": {"half": 0}}
            self.assertEqual(index.execute(query), [f"n{i}"] if i % 2 == 0 else [])
        self.assertLess(time.perf_counter() - start, 4.0)


if __name__ == "__main__":
    unittest.main()
