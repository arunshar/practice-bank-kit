# d012: Evaluate a refund decision tree for many requests

**Metadata:** kind coding | topic trees, tries and linked lists | roles SWE (ML track) | level untagged | round onsite, fourth round (AI coding) | reported month Jul 2026 | mentions 1

**Source:** a reported DoorDash interview (Jul 2026). The candidate's own report says only that the AI coding round was about a refund decision tree. The input format, the limits and the first example come from the source's own write-up of that round.

## Problem

An automatic refund service settles each refund request with a binary decision tree. An internal node checks one field of the request. A leaf holds the final result, such as `NO_REFUND`, `PARTIAL_REFUND`, `FULL_REFUND` or `ESCALATE`. You get one tree and many requests, and you print the result for each request.

**Input:**

- The first line has `N` and `Q`, the number of nodes and the number of requests.
- The next `N` lines describe nodes 1 to `N` in id order. Node 1 is the root.
  - `I field op value left right` is an internal node. If `field op value` is true for the request, move to node `left`. If it is false, move to node `right`.
  - `L result` is a leaf.
- The next `Q` lines describe requests. Each line is `K key1=value1 key2=value2 ... keyK=valueK`, where `K` is the number of fields.

**Values and operators:**

- A value is a boolean (`true` or `false`), an integer, or a string such as `US` or `VIP`.
- `op` is one of `==`, `!=`, `<`, `<=`, `>` and `>=`.
- `==` and `!=` work on all three types. The other four operators are used only with integers.

**Output:** Print `Q` lines. Line `i` is the result for request `i`.

**Guarantees:** Every request has every field that the tree checks. The tree has no cycles, and every child id is valid.

**Interface for this bank:**

- `parse_value(text)`, `parse_node(line)` and `parse_request(line)` turn text into values, `Check` or `Leaf` nodes, and a dictionary.
- `compare(actual, op, expected)` returns whether one comparison is true.
- `RefundRules(nodes)` takes the nodes in id order. It has `decide(request)`, `explain(request)` and `decide_all(requests)`.
- `solve(text)` takes the whole input and returns the output lines joined by newlines.

## Examples

**Example 1 (from the source):**

```
5 3
I is_late == true 2 3
L FULL_REFUND
I missing_items >= 2 4 5
L PARTIAL_REFUND
L NO_REFUND
2 is_late=true missing_items=0
2 is_late=false missing_items=3
2 is_late=false missing_items=1
```

Output:

```
FULL_REFUND
PARTIAL_REFUND
NO_REFUND
```

**Example 2 (mine, using the source's sample check `order_value > 50`):**

```
5 4
I country == US 3 2
L ESCALATE
I order_value > 50 5 4
L NO_REFUND
L FULL_REFUND
2 country=US order_value=50
2 country=US order_value=51
2 order_value=99 country=CA
2 country=US order_value=-5
```

Output:

```
NO_REFUND
FULL_REFUND
ESCALATE
NO_REFUND
```

**Example 3 (mine):** The tree is one leaf, so every request gets its result.

```
1 2
L ESCALATE
1 a=1
1 b=2
```

Output:

```
ESCALATE
ESCALATE
```

## Constraints

- $1 \le N \le 10^5$ and $1 \le Q \le 10^5$.
- $1 \le K \le 50$ for each request.
- The height of the tree is at most $10^4$.
- Every input string has at most 50 characters.

## Variants

The source gives no confirmed variant. Two people in the discussion described rounds that may or may not be this one:

- One asked whether the round was a refund workflow for timeouts, with starter code to finish using AI.
- One was asked to write a workflow engine with no starter code.

Both sound like d003, so practice them there. The variant below is mine, and it follows from the stated limits.

- **Variant 1 (mine):** The tree has height $10^4$, and all $10^5$ requests go close to the bottom. Implement `decide_all(requests)` so that this input finishes in seconds.

## Follow-ups

The source shows no follow-ups. These are mine, and they match the production questions that DoorDash rounds are reported to ask.

1. Support asks why a customer got a result. Return the path of checks as well (`explain`).
2. In production a field is sometimes missing or has the wrong type. What should the service do?
3. The operations team edits the tree every week. How do you release a new tree safely while requests keep arriving?
4. Requests arrive as a stream that does not fit in memory. What changes?
5. How would you test this service, and how would you check code that an AI assistant wrote for it?

## Assumptions

- **Integers:** An integer is an optional `-` followed by one or more ASCII digits. So `-7`, `007` and `-0` are integers, and `+5`, `1.5` and `1_0` are strings.
- **Booleans:** Only lowercase `true` and `false` are booleans. `True` is a string.
- **Mixed types:** Values of different types are never equal. `true == 1` is false, and `true != 1` is true.
- **Touching values:** `<=` and `>=` include the threshold itself, and `<` and `>` exclude it.
- **Ordering with a non-integer:** This raises `ValueError`. The tree is checked when it loads, and a request value is checked when the comparison runs.
- **Missing field:** This raises `ValueError`, but only when the request reaches a node that needs the field.
- **Request line:** The first `=` separates key and value, so `note=x=y` has the value `x=y`. A value may be empty, and a key may not. A repeated key or a wrong `K` raises `ValueError`.
- **Tree checks:** A bad child id, a shared child, a loop or an unreachable node raises `ValueError`, although the source promises a valid tree.
- **Whitespace:** Tokens contain no whitespace, and this includes Unicode whitespace such as a no-break space. Blank lines are skipped.
- **Limits:** The code does not enforce the upper limits on `N`, `Q`, `K`, height or string length. It accepts `Q = 0` and `K = 0`.
