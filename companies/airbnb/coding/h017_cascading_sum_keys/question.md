# h017: Key store with cascading sum keys

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level untagged | round tech screen and phone screen, 45 minutes | reported May 2026 | mentions 2 | difficulty medium | frequency low

**Source:** This is a reported Airbnb interview (May 2026). The full page was available. It gives the three operations, one example, one stated follow-up and a list of edge cases. It states no limits, and it does not say what happens for a missing key.

## Problem

Build a store that maps string keys to integers. A key can hold a plain number, or it can be defined as the sum of other keys. Three operations are required.

- `set_value(key, value)` stores an integer under `key`.
- `set_sum(key, refs)` makes `key` a live total of the numbers that the keys in `refs` hold now. A key that is listed several times counts that many times, so `["C", "C", "A"]` means two times C plus A.
- `get_value(key)` returns the integer for `key`. For a sum key it returns the sum as it stands now.

A sum may refer to other sums. When a number changes, every key that depends on it must show the change, whether the link is direct or runs through other sums.

Implement the class `KeyStore`. The error `CycleError` is a kind of `ValueError`. The interviewer is likely to interrupt and ask questions while you code, so explain each step as you go.

## Examples

**Example 1 (from the source):**

```text
set_value("A", 5)
set_value("B", 10)
set_sum("C", ["A", "B"])        # C = 15
set_sum("D", ["C", "C", "A"])   # D = 2 * 15 + 5 = 35
get_value("C")  -> 15
get_value("D")  -> 35
set_value("A", 100)             # C = 110 and D = 320
get_value("D")  -> 320
```

The next three examples are this bank's. Each one starts from the four writes of Example 1.

**Example 2:** A number replaces a sum.

```text
set_value("C", 1)
get_value("D")  -> 7            # 2 * 1 + 5
set_value("B", 999)
get_value("C")  -> 1            # C no longer follows A and B
```

**Example 3:** A key may not depend on itself.

```text
set_sum("A", ["B", "D"])  -> raises CycleError, because D already uses A
get_value("A")  -> 5            # nothing changed
get_value("D")  -> 35
```

**Example 4:** This one uses the deletion variant.

```text
delete_key("C")  -> raises ValueError, because D still lists C
delete_key("D")
delete_key("C")
get_value("C")   -> raises KeyError
```

## Constraints

The source states no limits. These are this bank's choices.

- Values are integers of any size and may be negative.
- A chain of sums can be 20,000 keys long.
- The number of different routes between two keys can be far too large to walk one by one.
- Use only the Python standard library.

## Variants

1. **Many writes, few reads:** Implement `FastWriteKeyStore` with the same methods and the same results. Calls to `set_value` are frequent and calls to `get_value` are rare, so `set_value` must be fast. This is the follow-up that the source states.
2. **Deletion:** Add `delete_key(key)` to both classes. The source names deletion as an edge case and gives no rule for it. The rule here is in Assumption 6.

## Follow-ups

The first five come from the source page, except for the second question in item 5. That question and the last two items are this bank's.

1. Reads are rare and `set_value` is frequent. How do you make `set_value` fast, and what does a read cost then?
2. How do you detect a cycle when `set_sum` is called? The source calls this the most common follow-up.
3. What happens when `set_value` is called on a key that was a sum? Is the old definition removed?
4. What happens when `set_sum` names an unknown key, or when a key is deleted?
5. Can `set_value` skip the update when the key already holds that number? Can the update also stop early further along?
6. How would you apply a batch of many `set_value` calls at once?
7. How would you make the store safe for several threads?

## Assumptions

1. A key is a non-empty string, and case matters. Any other key raises `ValueError`.
2. A value is an `int`. A `bool`, a `float` or a string raises `ValueError`.
3. `get_value` and `delete_key` raise `KeyError` for a key that does not exist.
4. Every key in `refs` must already exist. An unknown one raises `KeyError`. An unknown key does not count as 0.
5. `set_value` on a sum key removes the sum, and the key stops following its old refs. `set_sum` on any existing key replaces what it held. Keys that use the changed key keep using it.
6. `delete_key` raises `ValueError` when a sum still lists the key. Otherwise the key disappears.
7. A sum that would make a key depend on itself raises `CycleError`. A key that lists itself is a cycle, even when the key is new.
8. When a call has both an unknown ref and a cycle, the unknown ref is reported.
9. A call that raises an error leaves the store unchanged.
10. `refs` is a list or a tuple. An empty one is allowed and gives 0. A bare string raises `ValueError`. Later changes to the caller's list have no effect.
11. The store is used by one thread.
