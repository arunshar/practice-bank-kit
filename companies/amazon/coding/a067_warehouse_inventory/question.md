# a067: Warehouse inventory with growing requirements

- **Kind:** coding, in the form of an object-oriented design exercise
- **Topic:** arrays, hashing and prefix sums
- **Difficulty:** medium
- **Roles:** SWE
- **Level:** SDE II
- **Round:** phone screen
- **Reported month:** Oct 2026
- **Mentions:** 1 (a single report)
- **Source:** a reported Amazon interview (Oct 2026)

**What the source holds:** The page gives a short problem statement, the follow-ups, the pitfalls and some preparation advice. Its approach section was not available. It gives no method signatures, no examples and no size limits, so those parts are mine.

## Problem

Build an inventory system in memory for a set of Amazon warehouses. Each warehouse belongs to a region. For every warehouse, the system must know the unit count of each item type.

The interviewer starts with a very small request and asks for two classes only. After that, new requirements arrive one at a time, and you add each one to the code you already have.

**Stage 1, from the source:** Support adding items, removing items and looking items up.

**The interface for stage 1 (mine):** Write `Item(item_id, item_type)` and `Warehouse(warehouse_id, region)`. An item is a product, and several products can share one item type.

| Call on `Warehouse` | Result |
|---|---|
| `add(item, quantity=1)` | adds units |
| `remove(item_id, quantity=1)` | removes units, or raises `InsufficientStockError` |
| `lookup(item_id)` | the units of that item |
| `count_type(item_type)` | the units of that type |
| `type_counts()` | a new dict with every type in stock and its units |

Write stage 1 first. Then open the follow-ups one at a time, as the interviewer would.

## Examples

The source shows no examples. All five examples below are mine. Examples 2 to 5 belong to the later stages, so skip them until you reach those stages.

**Example 1, stage 1:** One warehouse W1 starts empty.

| Call | Result |
|---|---|
| `add(Item("novel", "book"), 5)` | |
| `add(Item("atlas", "book"), 2)` | |
| `lookup("novel")` | 5 |
| `count_type("book")` | 7 |
| `remove("novel", 3)` | |
| `count_type("book")` | 4 |
| `remove("novel", 3)` | `InsufficientStockError`, and the counts stay 2 and 4 |

Each example from 2 to 5 starts again from this stock:

| Warehouse | Region | Stock |
|---|---|---|
| W1 | west | novel (book) 5, atlas (book) 2, robot (toy) 4 |
| W2 | west | robot (toy) 1 |
| E1 | east | novel (book) 1 |

**Example 2, follow-up 1:**

| Call | Result |
|---|---|
| `count("book", "W1", "west")` | 7 |
| `count("book", "W2", "west")` | 0 |
| `count("book", "W1", "east")` | `ValueError`, because W1 is in the west |

**Example 3, follow-up 2:**

| Call | Result |
|---|---|
| `lowest_stock_type("west", ["book", "toy"])` | "toy", because 5 is less than 7 |
| `lowest_stock_type("west", ["book", "garden", "toy"])` | "garden", because its count is 0 |
| `remove("W1", "novel", 3)`, then `lowest_stock_type("west", ["toy", "book"])` | "book", because 4 is less than 5 |

**Example 4, transfer:** `transfer("novel", "W1", "E1", 4)` leaves 3 books in the west and 5 books in the east.

**Example 5, region change:** `reassign_region("W1", "east")` leaves 0 books and 1 toy in the west. The east then has 8 books and 4 toys.

## Constraints

- The source gives no limits on warehouses, regions, item types or calls.
- All data stays in memory, and one thread makes all the calls.
- Every count must be correct after every add and remove. The source names this as the main thing the round checks.
- Later requirements should not force you to rewrite the methods from earlier stages.
- The same round has a Dive Deep behavioral question, so the coding part gets only part of the round.

## Variants

The source reports one version only. Its wording for follow-up 1 allows a second reading, in which the interviewer wants separate totals for a warehouse and for a whole region. `count_in_region(item_type, region)` covers that reading.

## Follow-ups

The first three come from the source. The signatures are mine. Put the new calls in a class `Inventory`, which also has `add_warehouse(warehouse_id, region)`, `add(warehouse_id, item, quantity=1)`, `remove(warehouse_id, item_id, quantity=1)` and `lookup(warehouse_id, item_id)`.

1. Report how many units of one item type a given warehouse in a given region holds: `count(item_type, warehouse_id, region)`.
2. Take a region and a list of candidate item types. Report the candidate with the lowest stock in that region: `lowest_stock_type(region, candidates)`.
3. More requirements keep arriving, so expect at least one beyond these two. The source does not say what it is.

I chose two likely extensions for follow-up 3:

- Move units between warehouses: `transfer(item_id, source_id, target_id, quantity=1)`.
- Move a warehouse to another region: `reassign_region(warehouse_id, new_region)`.

I also added these discussion questions:

4. What changes when many threads add and remove at the same time?
5. What changes when the stock must survive a restart or no longer fits on one machine?
6. What changes when the dashboard asks for the lowest type in a region over all types, many times per second?

## Assumptions

The source leaves these points open. Each line states the choice that the tests use.

- **Item and item type:** An item is a product with one fixed type. The system counts units and does not track serial numbers.
- **Fixed type:** An `item_id` keeps its first type forever, across all warehouses and after its stock reaches 0. Another type raises `ValueError`.
- **Removing too much:** The call raises `InsufficientStockError`, which is a `ValueError`, and changes nothing. There is no partial removal. Removing exactly the held amount is allowed.
- **Quantity:** It must be a positive integer. Zero, negative numbers, booleans and other types raise `ValueError`.
- **Names:** Item ids, item types, warehouse ids and regions must be non-empty strings when they are registered. They are case-sensitive.
- **Unknown names in questions:** An unknown item or item type has 0 units. An unknown warehouse or region raises `ValueError`.
- **Warehouse ids:** They are unique across all regions. A repeated id raises `ValueError`.
- **Wrong region in follow-up 1:** The call raises `ValueError`, because an answer of 0 would hide a mistake by the caller.
- **Known regions:** A region becomes known with its first warehouse, and it stays known when its last warehouse leaves.
- **Zero stock in follow-up 2:** A candidate with no units counts as 0, so it can win. It wins even if the system has never seen that type.
- **Ties in follow-up 2:** The earliest type in the candidate list wins. Repeated candidates are harmless.
- **Bad candidate list:** An empty list raises `ValueError`. A single string in place of the list also raises it, because Python would read the string as a list of letters.
- **Transfer:** The two warehouses must differ, and the move happens completely or not at all.
- **Same region in a region change:** The call is allowed and changes nothing.
- **Failed calls:** Any call that raises leaves all counts as they were.
