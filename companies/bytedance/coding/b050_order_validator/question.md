# b050: Order validator with dependent rules, AI assistant allowed

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level untagged, round AI-assisted phone screen (first round), reported Aug 2026, difficulty medium, mentions 1.

**Source:** a reported ByteDance interview (Aug 2026). The question page was available, but it leaves the method signatures, the order schema, the error behavior and the graph edge cases thin on purpose. The second source was only a short summary. The method names, the schema and every example below are therefore ours.

**Round rules:** You use your own AI assistant and share your screen. Test coverage is part of the grade, so save time to write and run cases.

**Preparation advice from the source:** Practice from an empty repository. Build a small validator with pluggable rules, dependency-aware add and remove operations, and focused unit tests. Use an AI assistant while you explain the data model, review the code that it writes, and keep a test checklist on the screen.

## Problem

Build a class `OrderValidator` that checks an order against a set of rules that can change while the program runs.

- Two rules come built in. An order fails when it contains a prohibited item, and it fails when an item price is outside the allowed range.
- Callers can add their own rules, and they can remove rules.
- A rule can have prerequisite rules, which must run before it. The prerequisites form a directed acyclic graph, and validation must follow that graph.

An order is a mapping such as `{"id": "o1", "items": [{"name": "pen", "price": 250}]}`, and prices are whole cents. A rule check is a function that takes the order. It returns `None` when the order passes, or a non-empty message when it fails.

Write these parts:

| Part | Behavior |
|---|---|
| `add_rule(name, check, prerequisites=())` | Adds a rule. The prerequisites must already exist. |
| `add_dependency(rule, prerequisite)` | Adds one edge later. It rejects an edge that would close a cycle. |
| `remove_rule(name)` | Removes a rule. Ask what must happen to its neighbors in the graph. |
| `prerequisites_of(name)` | Returns the set of direct prerequisites. |
| `execution_order()` | Returns the list of rule names in the order in which they run. |
| `validate(order)` | Returns a result with `ok`, `passed`, `failures` and `skipped`. |
| `prohibited_items_rule(names)` | Returns the check for prohibited items. |
| `price_range_rule(low=None, high=None)` | Returns the check for prices. |
| `default_validator(prohibited, low=None, high=None)` | Returns a validator with the rules `prohibited_items` and `price_range`, added in that order. |

In the result, `passed` and `skipped` are lists of rule names, and `failures` is a list of `(rule name, message)` pairs. The message of a built-in rule must name each offending item.

## Examples

The source gives no example. All five are our own, and the tests check each one.

**Example 1:** The validator is `default_validator(["knife"], 100, 5000)`.

| Items | `ok` | Failed rules |
|---|---|---|
| pen at 250, book at 1800 | True | none |
| knife at 900 | False | `prohibited_items` |
| knife at 9900, gum at 99 | False | `prohibited_items` and `price_range` |

**Example 2:** The validator is `default_validator([], 100, 5000)`. Prices 100 and 5000 pass, and prices 99 and 5001 fail.

**Example 3:** The rules are `stock`, `address`, `shipping` (needs `stock` and `address`) and `eta` (needs `shipping`). The check of `stock` fails and every other check would pass. The result has failure `stock`, passed `address`, and skipped `shipping` and `eta`.

**Example 4:** Rule `m` needs `a` and `b`, and rules `x` and `y` both need `m`. After `remove_rule("m")`, rules `x` and `y` each need `a` and `b`. The execution order is `a, b, x, y`.

**Example 5:** The rules are added in the order `a`, `b` (needs `a`), `c`. After `add_dependency("a", "c")`, the execution order is `c, a, b`. Then `add_dependency("c", "b")` raises `ValueError`, and nothing changes.

## Constraints

- The source gives no size limits.
- The prerequisite graph has no cycle at any time.

## Variants

The source lists no variant. These two are ours, and each one settles a point that the source leaves open. Both are keyword options of `validate`.

1. **Stop at the first failure:** `validate(order, stop_at_first=True)` runs no rule after the first failure. The remaining rules go into `skipped`.
2. **Order only:** `validate(order, skip_blocked=False)` treats prerequisites as an ordering rule and nothing more. A rule still runs after one of its prerequisites failed.

## Follow-ups

The first follow-up comes from the source, and the others are ours.

1. When a rule is removed, every prerequisite of that rule must become a prerequisite of every rule that depended on it. Implement this. What does it cost, and can it create a cycle?
2. A rule with many prerequisites and many dependents is removed. How do you avoid writing a very large number of new edges?
3. How do you load many rules from a configuration file in which a rule can name a prerequisite that appears later?
4. Many threads validate orders while an operator changes the rules. What do you change?
5. Some checks call slow remote services. How do you run them in parallel?
6. How do you work with the AI assistant in this round, and what do you check in the code that it writes?
7. What do you deliver if only 15 minutes remain?

## Assumptions

- **Blocked rules:** By default a rule runs only when all its prerequisites passed. Otherwise it is skipped, and so are the rules that depend on it. The source says only that validation follows the graph.
- **All failures:** By default validation collects every failure. Each rule appears in exactly one of the three lists, and each list follows the execution order.
- **Meaning of `ok`:** `ok` is true when `failures` is empty. A validator with no rules accepts every well-formed order.
- **Ties:** When several rules are ready, the one that was added earliest runs first. A name that is removed and added again counts as a new rule with no old edges.
- **Price limits:** Both limits are inclusive, so a price equal to a limit passes. The two limits may be equal. `None` leaves a side open, and a low limit above the high one raises `ValueError`.
- **Price meaning:** The range applies to the price of each item, and it does not apply to the order total. Prices are integers in cents. A negative integer is legal input, and the range rule decides whether it passes.
- **Item names:** A prohibited name must match exactly, including case and spaces.
- **Empty order:** An order with no items passes both built-in rules.
- **Malformed order:** A missing `items` list, an empty or non-string name, or a price that is not an integer raises `ValueError` before any rule runs. `True` and `5.0` are not integers here. Extra keys are allowed so that custom rules can use them.
- **Rule errors:** A duplicate name, an empty name, an unknown rule, an unknown prerequisite, a self-dependency and a cycle all raise `ValueError`. A rejected call leaves the validator unchanged.
- **Repeated edge:** Adding an edge that already exists does nothing.
- **Bad collections:** The prerequisites and the prohibited names must be collections of non-empty strings. A single string, `None`, or a collection that holds anything else raises `ValueError`.
- **Check results:** A check that returns anything except `None` or a non-empty string raises `TypeError`. An exception inside a check reaches the caller unchanged.
- **Changes during a run:** One validation uses the rules that existed when it started. Checks must not modify the order.
- **Built-in rules:** They are ordinary rules, so callers can remove them.
