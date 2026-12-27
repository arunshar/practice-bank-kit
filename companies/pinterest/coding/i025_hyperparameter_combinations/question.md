# i025: Generate all hyperparameter combinations

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** SWE and MLE, asked by the ML Platform team | **Level:** untagged, difficulty tag Easy | **Round:** phone screen, 60 minutes | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Pinterest interview (Aug 2026). The full question page was available. It fixes the task and one example, and it leaves the function names open. The names below are mine.

## Problem

A training job has several hyperparameters. You receive a dictionary that maps each hyperparameter name to the list of values worth trying.

Build every possible configuration. One configuration is a dictionary that holds every name exactly once, and each name gets one value from its own list.

Write these functions:

- `generate_combinations(parameters)` returns a list with every configuration.
- `count_combinations(parameters)` returns how many configurations exist, without building them. This helper is my addition.

The order matters for the tests. Names keep the order of the input dictionary. The first configuration uses the first value of every list. The value of the last name changes from one configuration to the next, and earlier names change less often.

## Examples

Example 1 comes from the source. The source shows the first, second and last lines and the count.

```
parameters = {
  "learning_rate": [0.1, 0.2, 0.3],
  "feature": ["A", "B", "C"],
  "batch": [10, 20, 30],
  "depth": [100, 200, 300],
}

first   {"learning_rate": 0.1, "feature": "A", "batch": 10, "depth": 100}
second  {"learning_rate": 0.1, "feature": "A", "batch": 10, "depth": 200}
last    {"learning_rate": 0.3, "feature": "C", "batch": 30, "depth": 300}
count   3 * 3 * 3 * 3 = 81
```

Example 2 is mine. It shows a full output with lists of different lengths.

```
{"optimizer": ["sgd", "adam"], "layers": [2, 4, 8]}

{"optimizer": "sgd",  "layers": 2}
{"optimizer": "sgd",  "layers": 4}
{"optimizer": "sgd",  "layers": 8}
{"optimizer": "adam", "layers": 2}
{"optimizer": "adam", "layers": 4}
{"optimizer": "adam", "layers": 8}
```

Example 3 is mine. It uses the edge cases that the source names.

```
{}                            -> [{}]     one empty configuration (my choice, see Assumptions)
{"a": [1, 2], "b": []}        -> []       "b" has nothing to pick
{"a": [7]}                    -> [{"a": 7}]
```

## Constraints

- The source gives no limits on the number of names or values.
- The source notes that a grid with 6 names and 5 values each already has 15,625 configurations.
- My tests use up to 3,000 names when each list holds one value.
- My tests also count and partly read grids that are far too large to store.

## Variants

1. **Fill a list that the caller owns:** The source suggests practicing a Java answer that collects into a `List<Map<String, Object>>` and settles the name order in one pass first. The Python form is `append_combinations(parameters, name_order, results)`. It adds every configuration to the end of `results` and returns nothing. `name_order` lists every name once, and it replaces the dictionary order. The signature is mine.

## Follow-ups

1. **Test inputs (source):** List the inputs that you would test this function on, and say what each one checks. The source says that this follow-up is graded. It suggests naming five cases in about 60 seconds.
2. **Streaming (source):** Return an iterator, so the caller reads one configuration at a time and the full list is never stored. The function is `iter_combinations(parameters)`. Does memory stay flat on a huge grid?
3. **Read one position (mine):** Return the configuration at a given position without producing the earlier ones. The function is `combination_at(parameters, index)`. How would you use it to share a grid among several workers, or to resume a search that stopped?

## Assumptions

- **Empty dictionary:** The source leaves this open. I return one empty configuration, so the count is 1. There is exactly one way to choose nothing, and the count stays equal to the product of the list lengths.
- **Empty value list:** The result has zero configurations, whatever the other lists hold. The source states this rule.
- **Order:** Names follow the dictionary insertion order, and the last name changes fastest. The source example shows this order but does not state it as a rule.
- **Repeated values:** Values are told apart by their place in the list. `{"a": [1, 1]}` gives two equal configurations.
- **Input types:** `parameters` is a dictionary, each name is a string, and each value collection is a list or a tuple. Anything else raises `ValueError`. A bare string such as `"adam"` is refused, because it would be read letter by letter.
- **When errors appear:** `iter_combinations` raises at the call, before the first read. `append_combinations` leaves `results` unchanged when it raises.
- **Independence:** Every configuration is a new dictionary, so changing one does not change another. The values themselves are shared and are not copied.
- **Changes during a read:** `iter_combinations` uses the names and lists as they were at the call. Later edits to the input have no effect.
- **Name order in Variant 1:** `name_order` is a list or a tuple that holds each name exactly once. A set has no fixed order, so it raises `ValueError`, and so does any other type. A missing, unknown or repeated name raises `ValueError`.
- **Size limit in Variant 1:** `append_combinations` accepts at most `MAX_APPEND_NAMES` names, which is 500, and raises `ValueError` above that. The other functions have no such limit.
- **Position rule:** Positions start at 0. A negative position, a position at or past the count, and a value that is not a plain integer raise `ValueError`. `True` and `False` are refused too.
