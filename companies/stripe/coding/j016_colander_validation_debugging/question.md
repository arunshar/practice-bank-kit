# j016: Colander validation library debugging (BugSquash)

**Kind:** coding. **Topic:** backtracking and recursion. **Roles:** SWE. **Level:** not tagged, with one report from an SDE-2 candidate. **Round:** onsite debugging round, length not shown. **Reported month:** Nov 2026 (last asked 13 Nov 2026). **Mentions:** 4 related discussions, marked as medium frequency. **Difficulty:** hard.

**Source:** a reported Stripe interview (Nov 2026). The page gives only a short summary. It names the library, the three bugs and their fixes, but it shows no code, no test and no expected output. The practice library, its names, the tests and every example below are mine.

## Problem

You get a checkout of Colander, an open-source Python validation library that you may not know. The prompt names the failing tests and gives the command that runs them. Find the root cause of each failure and repair the library.

A schema in this library is a tree of nodes. `deserialize` turns outside data into Python values and validates them. `serialize` goes the other way and fills in defaults. Several validators can run on one node. When validation fails, the library raises one `Invalid` error that holds a tree of child errors, and `asdict()` turns that tree into a dictionary.

There are three reports:

1. **Combined errors crash:** Some validators reject a value without giving a message, so the message is empty or `None`. When such a validator runs together with others, `asdict()` crashes.
2. **Layered validators lose or garble messages:** A combined validator can hold another combined validator. The inner errors do not reach the dictionary in a consistent way.
3. **Sequence defaults are uneven:** During serialization, an empty list and a list of null values should lead to the same defaults, but they do not.

**How to drill:** The real checkout is not in this bank, so this folder holds a small library in the same style.

1. Copy `starter_buggy.py` over `exercise.py`. It holds all three reported bugs, and one report may have more than one cause.
2. Run `practicebank test j016`. Start with these three tests, in this order:
   - `test_report_1_validator_without_message`
   - `test_report_2_layered_validators`
   - `test_report_3_empty_list_defaults`
3. For each one, find the cause with a debugger, say it out loud, repair it and run the tests again.
4. When the three tests pass, use the remaining failures to look for causes that you missed.

The generated blank `exercise.py` asks for the whole library. Use it only when you want to write one from memory.

**The practice API:**

| Name | Meaning |
|---|---|
| `null` | the marker for "no value" |
| `Node(kind, *children, name="", default=null, missing=required, validator=None)` | one schema node |
| `String()`, `Integer()`, `Mapping()`, `Sequence()`, `Tuple()` | the kinds of node. A `Sequence` has one child that describes every item. A `Tuple` has one child for each position |
| `node.serialize(value)` | the outside form of a Python value. `default` replaces a value that holds no data |
| `node.deserialize(value)` | the validated Python value. `missing` replaces an absent value, and without it the error is `Required` |
| `All(*validators)` | runs every validator and raises one combined `Invalid` |
| `Range(min, max)`, `Length(min, max)` | ready-made validators |
| `Invalid(node, msg=None, value=None)` | an error. `add(child, pos)` attaches a child error |
| `exc.asdict(translate=None, separator="; ")` | a dictionary from the field path to the joined messages |

**Rules for `asdict()`:**

- The dictionary has one entry for each error that has no child errors. The key is the path of names from the root, joined by dots. Items of a `Sequence` or a `Tuple` use their position, as in `lines.0.qty`. An empty name is left out of the path.
- The value joins the messages of every error on that path, from the root down.
- Empty and `None` messages never appear in the value, at any level of nesting.

## Examples

All examples are mine, because the source shows none. `silent` is a validator that raises `Invalid(node, None)`, and `odd` raises `Invalid(node, "not even")`.

**Example 1 (report 1):**

```text
node:   Node(Integer(), name="age", validator=All(silent, Range(max=120)))
call:   node.deserialize("130")
asdict: {"age": "130 is greater than 120"}
buggy:  TypeError inside asdict()
```

**Example 2 (report 2):**

```text
node:   Node(Integer(), name="qty", validator=All(All(silent, odd), Range(min=10)))
call:   node.deserialize("7")
asdict: {"qty": "not even; 7 is less than 10"}
buggy:  TypeError inside asdict()
```

**Example 3 (report 3):**

```text
node = Node(Sequence(), Node(String()), default=["card"])
node.serialize([null, null])  -> ["card"]
node.serialize([])            -> ["card"]      buggy: []

pair = Node(Tuple(), Node(Integer(), default=0), Node(String()))
pair.serialize([null, null])  -> ["0", null]
pair.serialize([])            -> ["0", null]   buggy: Invalid, wrong length
```

**Example 4 (nested paths):** An order has an integer `id` and a sequence `lines`. Each line has a string `sku` and an integer `qty` with the validator `All(silent, Range(min=1))`.

```text
input:  {"id": "x", "lines": [{"sku": "A", "qty": "0"}, {"qty": "zz"}]}
asdict: {"id": "Not a number",
         "lines.0.qty": "0 is less than 1",
         "lines.1.sku": "Required",
         "lines.1.qty": "Not a number"}
```

## Constraints

- The source states no numeric limits.
- Each repair should be small and should leave the public names and correct outputs unchanged.
- An error tree and a message list may be nested more than 1,000 levels deep. A schema is written by hand, so it is shallow.
- You do not have to repair everything. One candidate finished only the first bug in time, and the source does not state the outcome. An SDE-2 candidate who finished roughly 2.5 of the 3 was rated Hire.
- The interviewer helps when you are stuck.

## Variants

The source reports none. These three are mine.

1. **Lists of messages:** `asdict(separator=None)` returns a list of messages for each key. Example 2 gives `{"qty": ["not even", "7 is less than 10"]}`.
2. **Translation:** `asdict(translate=f)` calls `f` on each message that will appear, and on nothing else. `f` must return a string, and that string is used as it is.
3. **Alternatives:** `AnyOf(*validators)` accepts a value when at least one validator accepts it. When all of them reject it, it raises one combined error, as `All` does.

## Follow-ups

The source reports none. These are mine.

1. Where should the repair for `None` messages go: in each validator, in `All`, or in the code that reads messages?
2. A field failed, but no validator gave a message. Should its key stay in the dictionary?
3. What could break for existing users when an empty list starts to receive the default?
4. How would you show that no fourth bug of the same kind remains?
5. Ten minutes are left and the third test still fails. What do you do?
6. How would you return these errors from a payments API?

## Assumptions

- **Real code:** The source does not show the planted lines. The starter plants causes that match the three reports, and the real checkout may differ in names and details.
- **Causes and reports:** One report can have more than one cause in the starter. The source describes one fix for each report.
- **Null-like values:** Only `null` and `None` count. The values `""`, `0`, `False` and `{}` are data when the library serializes. When the library deserializes, an empty string counts as an absent value. In that case `missing` applies, and a node without `missing` raises `Required`.
- **Empty and null-only lists:** For a `Sequence`, `[]` and a list that holds only null-like items both mean "no data". The node's `default` then applies. Without a node default, `[]` stays `[]`, and each null item gets the default of the item node.
- **Fixed-length lists:** For a `Tuple`, `[]` means one null for each position. The node's `default` applies first, and otherwise each child applies its own. A non-empty list of the wrong length is still an error, even when it holds only nulls.
- **Nesting:** `[[]]` is not a null-only list, because its item is a list. The inner node handles the inner list by itself.
- **Deserialization:** A `Sequence` keeps an empty list as an empty list, because report 3 covers only serialization. A `Tuple` rejects `[]` there because the length is wrong.
- **Failed field without a message:** The key stays, and its value is `""`, or `[]` with `separator=None`.
- **Equal messages:** Two validators that give the same text both appear. One error object gives its messages only once to a key, even when several paths with that key pass through it.
- **Whitespace and other types:** A message of spaces is kept. A message that is not a string is shown with `str`.
- **Bounds:** `Range` and `Length` include both ends. A minimum above the maximum raises `ValueError`.
- **Positions:** A negative position in `add` raises `ValueError`.
- **Numbers:** `Integer` accepts an optional sign and the ten ASCII digits. It rejects booleans.
- **Unknown keys:** A `Mapping` ignores input keys that the schema does not name.
