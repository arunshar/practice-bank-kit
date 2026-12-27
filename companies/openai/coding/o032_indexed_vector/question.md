# o032: Dynamic array with indexed insert on a linked structure

- **Kind:** coding
- **Topic:** trees, tries and linked lists
- **Roles:** SWE
- **Level:** untagged
- **Round:** onsite coding
- **Reported month:** Oct 2026
- **Mentions:** 1 (single report), difficulty "medium"
- **Source:** a reported OpenAI interview (Oct 2026)

A question page was available, but its approach panel was closed. The page gives the two operations, the direction the interviewer pushes in, and one follow-up. It gives no example, no size limit and no rule for a bad index. The Assumptions section marks each choice made here.

## Problem

Build a small version of the growable array that most languages ship, such as `std::vector` in C++ or `ArrayList` in Java. It holds strings in a fixed sequence, and callers address them by position, starting at `0`. The word "vector" here has nothing to do with embeddings or a vector database.

Write a class `Vector(k=32)` with these operations:

| Call | Meaning |
|---|---|
| `add(index, val)` | Put the string `val` at position `index`. The string that was there, and every string after it, moves one position to the right. |
| `get(index)` | Return the string at position `index`. |
| `len(v)` | Return the number of strings held. |
| `last_read_steps` | A read-only property. Return how many moves between neighbouring elements the latest `get` made. |

The number `k` is a limit on read work. A `get` must make fewer than `k` moves between neighbouring elements, whatever the length is. One `add` in a long sequence should also avoid touching every element.

Start with a plain version, `SimpleVector()`, that has `add`, `get` and `len` and no limit on read work. The interviewer will call it too slow, and `Vector` is the improvement.

## Examples

The source shows no example. All three examples below were written for this bank.

**Example 1:** Inserts at the head, at the end and in the middle.

| Call | Sequence afterwards |
|---|---|
| `add(0, "b")` | `b` |
| `add(0, "a")` | `a b` |
| `add(2, "d")` | `a b d` |
| `add(2, "c")` | `a b c d` |

**Example 2:** The sequence is `p q r s t`, and `get(2)` returns `"r"`. After `add(0, "new")`, the sequence is `new p q r s t`, and `get(2)` returns `"q"`.

**Example 3:** On an empty sequence, `get(0)` raises `ValueError`. After `add(0, "x")`, the calls `get(-1)`, `get(1)`, `add(-1, "y")` and `add(2, "y")` each raise `ValueError`, and the sequence is still `x`.

## Constraints

- The source gives no limits. This bank assumes up to about $10^5$ strings.
- `add` accepts `0 <= index <= len(v)`, and `get` accepts `0 <= index < len(v)`.
- `k` is an integer of at least `1`.
- Do not store the strings in the language's own growable array, because that type is what you are building. This bank added the rule, and the source only shows the interviewer's preference for a linked structure.

## Variants

The source reports no separate variants. The first one comes from a warning on the question page, and the second one comes from its follow-up about `k`.

1. **One-way links:** Each element knows only the next element, and it does not know the previous one. Write `OneWayVector(k=32)` with the same operations. A `get` may exceed the limit right after an insert. A repeated `get` with no insert in between must respect it.
2. **No fixed k:** Write `GrowingVector()`, which takes no argument and chooses `k` itself as the sequence grows. It has a read-only property `k`. Keep `k` within a factor of two of $\sqrt{n}$ for a sequence of length $n$.

## Follow-ups

Follow-up 1 contains the interviewer's own hint, so try `Vector` before you read on.

1. The interviewer turns down the first version for speed and steers toward a linked list that also saves a pointer to every `k`-th node. How does a read use those pointers?
2. What must happen to the saved pointers after an insert at the head or in the middle? When does a new pointer become due?
3. How do you make `get` faster than $O(n)$ without making `add` cost $O(n)$ in the common case?
4. How does the choice of `k` trade the cost of a read against the upkeep on an insert? Why is a value near $\sqrt{n}$ a sensible choice?
5. How would you test this? The source suggests that you copy every operation onto a Python list and compare the reads after each insert.
6. Extra follow-up, written for this bank: how would you add `remove(index)`?
7. Extra follow-up, written for this bank: could both operations be faster than $\sqrt{n}$?

## Assumptions

1. **Meaning of the name:** This is a growable sequence, and it is not an embedding store.
2. **Bad index:** Both methods raise `ValueError` and change nothing. A negative index is never counted from the end. The source does not state a rule.
3. **Append:** `add(len(v), val)` is legal and places `val` at the end.
4. **Index type:** An index must be an `int`. `True`, `1.0` and `"1"` raise `ValueError`.
5. **Values:** Only strings are accepted, because the source says that the sequence holds strings. The empty string and repeated strings are legal.
6. **Fixed or changing k:** `Vector` keeps `k` fixed for its whole life. `GrowingVector` changes it. The source leaves this open.
7. **Exact read limit:** The source allows at most `k` steps. This bank asks for fewer than `k`, so `k = 1` means that a read makes no moves.
8. **Exact boundary:** The rule in `GrowingVector` is $\sqrt{n} \le k < 2\sqrt{n}$ for $n \ge 1$. An empty `GrowingVector` has `k = 1`.
9. **Step counter:** `last_read_steps` is `0` before any `get`. It was added for this bank so that a test can check the read limit.
10. **Threads:** Only one thread uses the object.
