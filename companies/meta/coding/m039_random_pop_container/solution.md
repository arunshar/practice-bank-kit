# m039 solution: Container with insert and uniform random removal

**Clarifying questions:**

- Can the same value be stored twice? If so, does each copy count separately in the draw?
- What should `popRandom()` do on an empty container: return `None` or raise an error?
- Are elements hashable, and can `None` be an element?
- Will you also need to remove a given element later? The answer decides how much bookkeeping I keep.
- Is amortized or expected $O(1)$ acceptable? The source accepts expected time.

**Brute force:** Keep a plain list, scan it on `insert` to reject a repeat, and delete from the middle on `popRandom`. The scan costs $O(n)$. The middle deletion also costs $O(n)$, because every later element shifts left by one place. A hash set alone fixes `insert`, but it cannot jump to a random member. Walking to a random member of the set takes $O(n)$ time.

**Optimal approach:** A uniform draw is easy when the elements sit in an array with no gaps, because a random index gives a random element. The order inside the array does not matter, and this is the key insight. After a removal, the last element can move into the empty slot, so nothing shifts.

1. Keep `values`, an array without gaps, and `position`, a map from each element to its index.
2. For `insert`, return early if the element is in `position`. Otherwise append it and record its index.
3. For `popRandom`, draw a uniform index $i$ in $[0, n)$ and save `values[i]`.
4. Copy the last element into slot $i$ and set its entry in `position` to $i$.
5. Pop the end of the array, delete the saved element from `position`, and return it.

The source example works like this with Python's generator seeded with 0:

| Step | Drawn index | Returned | Array after |
|---|---|---|---|
| three inserts | none | none | `[10, 20, 30]` |
| first `popRandom` | 1 of 3 | 20 | `[10, 30]` |
| second `popRandom` | 1 of 2 | 30 | `[10]` |

The code prints `20` and `30`, which matches the source. Another way of calling the generator can print a different order and still be correct.

**Why it is optimal:** Every operation takes at least constant time, so expected $O(1)$ has the best possible order of growth. The space is also the best possible order when each element takes constant space. Any stored element can still be returned later, so all $n$ of them must be kept.

**Complexity:**

| Operation | Time | Reason |
|---|---|---|
| `insert` | expected amortized $O(1)$ | one hash lookup and one append |
| `pop_random` | expected amortized $O(1)$ | one draw, one move, two map updates |
| `discard` | expected amortized $O(1)$ | one hash lookup, then the same move |

The space is $O(n)$. The word "expected" comes from hashing, and "amortized" comes from array and map resizing. One single `insert` can take $O(n)$ time when a resize happens. The text form takes expected $O(q)$ time in total for tokens of bounded length.

**Variants:**

1. **Repeated values:** Append every element without a check, and keep only the array. Each copy owns one slot, so each copy has probability $1/n$. A value with $c$ copies has probability $c/n$. No hashing is needed, so elements can be unhashable and the time is amortized $O(1)$. This is `RepeatingRandomContainer`.
2. **Unspecified cases:** Say your choice aloud before you code. I return `None` for an empty container and reject `None` as an element, so the result has one meaning. Raising an error on an empty container is also reasonable.

**Follow-ups:**

1. **Proof of uniformity:** The invariant says that slots $0$ to $n-1$ hold each stored element exactly once.
   - The empty container satisfies it. An `insert` fills slot $n$ with a new element, so it still holds.
   - A removal overwrites the chosen slot with the last element and drops the last slot. The other elements keep one slot each, so it still holds. When the chosen slot is the last one, the copy changes nothing and the pop removes it.
   - Now fix any history of operations and results. The array is then some fixed arrangement of the $n$ elements. The new index is uniform and independent of that history, so each element is returned with probability $1/n$.

   The arrangement does depend on past draws, but the argument holds for every arrangement. It follows that $k$ pops in a row, with no insert between them, return any given ordered list of $k$ distinct stored elements with probability $\frac{1}{n(n-1)\cdots(n-k+1)}$.

2. **State to drop when repeats are allowed:** The whole map can go. `popRandom` already knows the index that it drew, so it never looks one up. In the unique version without `discard`, a plain hash set would be enough, because the map is used only to detect repeats. The stored positions matter once you must remove a given element. The candidate's report used a map and an array, and saying which operation needs the map shows that you understand the design.

3. **Remove a given element:** Look up its slot in `position`, then run the same move from the end. This is `discard`, and it shares one helper with `pop_random`.

4. **Remove a given element when repeats are allowed:** Map each value to the set of slots that hold a copy. Take any slot from that set and fill it from the end. Remove the old last slot from the moved value's set, and add the new slot unless the two slots are the same. Delete the value's entry when its set is empty. Every step is expected $O(1)$. I did not code this version.

5. **Several threads:** The array and the map must change together, so I put one lock around each whole operation. The draw belongs inside the lock too, because $n$ can change between the draw and the removal. Splitting the data into shards lowers contention. To stay uniform, a pop must then choose a shard with probability proportional to its size, and it needs a consistent view of those sizes.

**Pitfalls:**

- **Order of map updates:** Write the moved element's new index first, and delete the returned element second. When the drawn slot is the last one, both are the same element. The opposite order puts a removed element back into the map, and a later `insert` of it is wrongly ignored.
- **Deleting from the middle:** `values.pop(i)` in Python shifts elements and costs $O(n)$. `values.remove(x)` also scans.
- **Range of the draw:** `random.randint(0, n)` includes $n$, so it can run past the end. Use `randrange(n)`.
- **Biased draws:** In C or C++, `rand() % n` favors small indices when $n$ does not divide the generator's range. Use `std::uniform_int_distribution`.
- **Popping from a set:** Python's `set.pop()` returns an arbitrary element, and it is not a uniform draw.
- **Falsy elements:** `0` and the empty string are valid elements. Test for `None` with `is None`, and test for emptiness on the array.

**How to say it in the interview:**

1. "I want to settle two cases first. Should repeated values be stored, and what should an empty pop return?"
2. "A uniform draw is easy on an array without gaps, because I can pick a random index. The hard part is removing from the middle."
3. "Order does not matter here, so I move the last element into the empty slot and shrink the array by one."
4. "I keep a map from element to index. It rejects repeats, and it would also let me remove a given element. If repeats are allowed and I only pop at random, I can drop it."
5. "The invariant is that each stored element sits in exactly one slot from 0 to n minus 1. The draw is independent of the past, so each element has probability one over n."
6. "I will trace one element, a pop of the last slot, a pop until empty, and a second insert of a popped value. Both operations are expected O(1), and array growth is amortized."
