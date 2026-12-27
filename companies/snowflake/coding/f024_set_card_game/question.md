# f024: Set card game: validate three cards and find all sets

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round phone screen, 60 minutes shared with a second problem | difficulty medium | reported month Oct 2026 | mentions 1

**Source:** a reported Snowflake interview (Oct 2026). The page gave the rule, the pitfalls, the follow-ups and preparation notes. It gave no function signature, no input limits and no worked example.

## Problem

A card is described by four attributes: its color, its shape, its number and its shading. Three cards form a **set** when each attribute, looked at alone, passes one of two checks:

- All three cards share the same value.
- All three cards have different values.

If any attribute has one value on exactly two of the cards, the three cards are not a set.

Write a function that receives three cards and says whether they form a set.

`is_set(first, second, third) -> bool`

A card is a tuple with one value per attribute, for example `("red", "oval", 1, "solid")`.

## Examples

The source shows no examples. All of these are written for this bank.

| Card 1 | Card 2 | Card 3 | Answer | Reason |
|---|---|---|---|---|
| `("red", "oval", 1, "solid")` | `("red", "oval", 2, "solid")` | `("red", "oval", 3, "solid")` | `True` | Number differs on all three, and the rest match. |
| `("red", "oval", 1, "solid")` | `("green", "diamond", 2, "striped")` | `("purple", "squiggle", 3, "open")` | `True` | Every attribute differs on all three. |
| `("red", "oval", 1, "solid")` | `("red", "oval", 2, "solid")` | `("green", "oval", 3, "solid")` | `False` | Exactly two cards are red. |

## Constraints

The source states no limits. This bank uses these:

- Every card in one call has the same number of attributes, and that number is at least 1. The real game has 4.
- Attribute values are hashable and are compared with `==`.
- Malformed input raises `ValueError`.

## Variants

The source lists no variants. Its preparation notes suggest one extension:

- **Any number of attributes:** The validator should work for cards with any attribute count, and four should not be hard-coded.

## Follow-ups

Both follow-ups come from the source.

1. **Find every set:** Given any collection of $N$ cards, return every group of three that forms a set. A first version may take $O(N^3)$ time.
   `find_sets_basic(cards) -> list[tuple[int, int, int]]`
2. **Make it faster:** Improve the search from $O(N^3)$ to $O(N^2)$.
   `find_sets(cards) -> list[tuple[int, int, int]]`

This example for the follow-ups is written for this bank:

```
cards = [
    ("red", "oval", 1, "solid"),       # 0
    ("red", "oval", 2, "solid"),       # 1
    ("green", "oval", 1, "solid"),     # 2
    ("red", "oval", 3, "solid"),       # 3
    ("purple", "oval", 1, "solid"),    # 4
]
answer = [(0, 1, 3), (0, 2, 4)]
```

## Assumptions

- **Output form:** Each group is a tuple of positions `(i, j, k)` with `i < j < k`. The source leaves the form open, and positions stay clear when two cards look the same.
- **Output order:** The list is in increasing lexicographic order, and each group appears once.
- **Duplicate cards:** The collection may hold equal cards, and each position counts as its own card. Three equal cards form a set, because every attribute is the same on all three. Two equal cards and one different card do not form a set.
- **Small collections:** Fewer than three cards give an empty list. The cards are still checked.
- **Values per attribute:** `find_sets` accepts at most three distinct values per attribute across the collection, as in the real game. A fourth value raises `ValueError`. `is_set` and `find_sets_basic` have no such limit.
- **Unknown values:** The caller does not declare the possible values. An attribute may show only one or two values in a given collection.
- **Malformed input:** Cards of different lengths and cards with no attributes raise `ValueError`.
