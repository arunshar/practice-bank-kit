# t011: Lazy array with recorded transformations (solution)

**Clarifying questions:**

- Which reads must work: one position, iteration, `indexOf`, or all of them? We support all three.
- May a function run twice for the same position? We assume no, because the related title says "cached".
- Do two arrays derived from the same mapped array share its values? We assume yes.
- What does `indexOf` return when nothing matches? We return -1.
- Are the functions deterministic, and can they raise? We assume that they are deterministic, and we do not store a failure.
- Is the source finite, and do we need `filter`? The base has a known length and only `map`. The stream variant adds both extensions.

**Brute force:** Run `fn` over the whole array inside `map`. This costs $O(n)$ calls per `map`, even when nobody reads the result. The output is right, but the array is not lazy. A second simple version stores the function list and replays all $k$ functions on every read. It is lazy, but $r$ reads of one position cost $r \cdot k$ calls.

**Optimal approach:** A mapped array stores three things: a link to its parent, one function, and a dict from position to finished value. `map` only creates this small object, so it runs in $O(1)$ time.

A read of position $i$ has two steps. It first walks back through the parents until some array already knows position $i$. The original array knows every position, so the walk ends. It then comes forward again, applies one function per array, and stores each result.

The key insight is that the values depend on each other only within one position. Position $i$ of a child needs position $i$ of its parent and nothing else. The cache can therefore work per position, and an early exit in `index_of` leaves later positions untouched. Storing the value at every array also means that two branches share the work of their common part.

**Why it is optimal:** Treat each function as a black box.

- A read of $f_k(\dots f_1(x_i))$ must obtain the output of each function that has not run for this position. Skipping one would mean guessing the output of an unknown function. We make exactly one call for each missing step.
- Suppose that the first match is at position $p$. A correct search must know elements $0$ to $p$. If it skipped an element before $p$, that element could equal the target and the answer would be wrong. We evaluate exactly these elements and no later one.

The argument covers function calls. It does not claim that the memory use is the smallest possible.

**Complexity:** Let $n$ be the length, $k$ the chain length and $p$ the match position.

| Operation | Function calls | Other time |
|---|---|---|
| constructor | 0 | $O(n)$ |
| `map`, `len` | 0 | $O(1)$ |
| `get`, first read | at most $k$ | $O(k)$ |
| `get`, later read | 0 | $O(1)$ expected |
| `index_of` | at most $(p+1)k$, or $nk$ with no match | $O((p+1)k)$ or $O(nk)$ |
| repeated `index_of` | 0 | $O(p+1)$ or $O(n)$ comparisons |

Memory is $O(n + \text{map calls} + \text{values computed})$, because each `map` call creates one small object. This reaches $O(nk)$ when every array in a chain is read in full.

**Variants:**

1. **`SearchableLazyArray`:** It adds a dict from value to first position, and a counter of how many positions the dict covers. A search looks in the dict first. On a miss it continues from the counter and stops at the match. Each position enters the dict once, so all searches together add $O(n)$ insertions, and a search inside the covered part takes $O(1)$ expected time. Two details need care. An unhashable value such as a list switches the array to the plain scan. A NaN target also uses the plain scan, because a Python dict matches the same NaN object by identity and `==` does not.
2. **`LazyStream`:** `filter` breaks the rule that position $i$ depends only on position $i$ of the parent. Element 3 of a filtered stream could come from any later source item. The stream therefore works forward only. It keeps the outputs produced so far and the position of the next source item. Each stream holds the full list of steps and runs them in one loop, which is called fusion. Branches share the pulled source items, but each branch runs its own steps. Copying the step tuple makes a chain of $k$ steps cost $O(k^2)$ to build, which is fine for short pipelines.

**Follow-ups:**

1. **Testing laziness:** Output cannot tell a lazy array from an eager one, so I observe the function calls.
   - A recording function logs its name and argument. The log must be empty after `map`, `len` and `iter`.
   - After `get(i)`, the log must hold exactly the calls for position $i$, in chain order. After `index_of`, it must stop at the match. A second read must add nothing.
   - A function that raises gives a strict check. If I map `explode` and nothing fails before a read, nothing ran early.
   - For iteration, I log the loop body in the same list as the function. The two kinds of events must alternate. This catches a version that builds the full list first.
   - For streams, a generator logs each item that was pulled from it.
   - I also test the tests. The test file holds an eager class and a class that evaluates everything on the first read. Both pass the output check, and the laziness checks reject both.
   - Timing with `sleep` is a poor test, because it is slow and can fail at random.
2. **Which arrays keep values:** Keeping them lets branches share work and makes debugging easy, but it can hold $k$ values per position. Keeping only the values of the array that was read costs one value per position, but another branch repeats the shared functions. A good middle way is an explicit `cache()` call at the branch point.
3. **Functions that raise:** The exception reaches the reader, which may be far from the `map` call. We store nothing for that step, so a later read tries again. Earlier steps keep their results. For easier debugging, `map` could also record a name or the call site and add it to the error.
4. **Adding `filter`:** The length is unknown until everything has run, and `get(i)` has to process the items before it. The `LazyStream` variant shows this design.
5. **Thread safety:** Two threads can both see a missing value and both run `fn`. One lock for the whole chain gives at most one call, but it also stops parallel work. It must be reentrant if a function may read other positions. A finer design stores one future per array and position. The first thread creates it under a short lock and computes outside the lock, and the others wait for the result. If repeated calls are harmless, we can skip the lock and let the last write win.
6. **Bounding the memory:** Use a least-recently-used cache with a size limit. An evicted value has to be computed again, so the rule of one call per position no longer holds. The recorded functions make this safe when they are deterministic. `LazyStream` needs the same care, because it keeps every source item and every output. On an endless source its memory grows with the furthest position read.
7. **Relation to Spark:** Spark transformations such as `map` and `filter` are lazy, and actions such as `collect` and `count` start the work. Spark records the lineage and does not cache results unless the user asks with `cache` or `persist`. Lineage also lets it recompute a lost partition. Our parent links play the same role on one machine.

**Pitfalls:**

- Using `None` to mark a missing value makes a function that returns `None` run again. We test for the key in the dict.
- A Python list accepts negative positions, so `get(-1)` would silently return the last element. We raise `ValueError`.
- A recursive read fails on a long chain, because Python's default recursion limit is 1000. We use a loop, and a test reads through 5,000 maps.
- Implementing `index_of` as `self.to_list().index(target)` gives the right answer but evaluates every position.
- A bare `except TypeError` around both the function call and the dict insert would hide errors from the user's function. The code keeps the call outside the `try`.
- Lambdas created in a loop share the loop variable. Laziness makes this common Python bug more visible, so tests bind the value with a default argument.
- A function that raises `StopIteration` could end a hand-written iterator early and silently drop elements. A generator turns that error into `RuntimeError`, so the loop fails loudly.
- If the source list were not copied, a change between `map` and the read would change the result.

**How to say it in the interview:**

1. "I want `map` to record a function and return at once. Reads do the work. Let me confirm the reads you need and whether a function may run twice for one position."
2. "The simple version maps the whole list immediately. The output is correct, but unread elements still cost calls."
3. "Each mapped array will hold its parent, its function and a dict of finished values. A read walks back to the nearest known value and comes forward, and it stores each step."
4. "This makes at most one call per function and position. `index_of` goes from the left and stops at the first match, so later positions stay untouched."
5. "For tests, I use a recording function and compare the exact call log. I also run the same checks on an eager version to show that they fail there."
6. "If you want repeated searches to be fast, I add a dict from value to first position. If you want `filter` or endless input, I switch to a forward-only stream."

**Source check:** The source shows only a short summary and a related title, with no examples. The examples in `question.md` are ours, and the tests cover all of them.
