# f067 solution: Min stack

**Clarifying questions:**

- What should `pop`, `top` and `getMin` do on an empty stack? This solution raises `IndexError`.
- Does `pop` return the removed value? This solution returns it.
- Can values repeat? They can here, and every copy counts separately.
- Must all four methods be $O(1)$, or only `getMin`? All four are here.
- Will you need to remove the minimum itself? That request changes the data structure, so ask it early.
- Does one thread do all the work?

**Brute force:** Keep one list and call `min` on it in `getMin`. The other three methods take $O(1)$ time, but `getMin` takes $O(n)$ for $n$ stored values. Keeping only one variable with the current minimum does not fix this. When the minimum is popped, the variable gives no hint about the next smallest value, so the code must scan again.

**Optimal approach:** A stack changes only at its top. Everything below an entry stays the same for as long as that entry is present. The minimum of an entry and everything below it is therefore fixed at the moment of the push, so we can store it next to the value.

1. `push(value)` stores the pair `(value, min(value, old minimum))`. The old minimum is in the top pair.
2. `pop()` removes the top pair. The pair under it already holds the older minimum, so nothing needs repair.
3. `top()` reads the first part of the top pair, and `getMin()` reads the second part.

Here is the first example, with the top on the right:

| Step | Pairs in the stack | `getMin` |
|---|---|---|
| push 5 | (5,5) | 5 |
| push 3 | (5,5) (3,3) | 3 |
| push 7 | (5,5) (3,3) (7,3) | 3 |
| push 3 | (5,5) (3,3) (7,3) (3,3) | 3 |
| pop | (5,5) (3,3) (7,3) | 3 |
| pop, pop | (5,5) | 5 |

**Why it is optimal:** Each method does a constant amount of work, and no method can do less than that up to a constant factor. The stack must be able to return all $n$ values through later pops, so it has to store all of them. The pairs double this space, which is still $O(n)$.

**Complexity:**

| Structure | Update | Read | Space |
|---|---|---|---|
| `MinStack` | $O(1)$ | $O(1)$ | $2n$ integers |
| `LeanMinStack` with $r$ records | $O(1)$ | $O(1)$ | $n + 2r$ integers |
| `SingleSlotMinStack` | $O(1)$ | $O(1)$ | $n + 1$ integers |
| `PopMinStack` | $O(\log n)$ amortized | $O(1)$ | $O(n)$ |
| `MinQueue` | $O(1)$ amortized | `getMin` $O(1)$, `front` $O(1)$ amortized | $O(n)$ |
| `window_minimums` on $n$ values | $O(n)$ in total | | $O(k)$ besides the output |

The $O(1)$ push is amortized, because a Python list sometimes grows by copying itself.

**Variants:**

1. **Fewer extra records:** `LeanMinStack` keeps the values in one list and the changes of the minimum in a second list. It writes a record only when the new value is strictly smaller than the current minimum. The record holds the new minimum and the index of the entry that set it. A pop deletes the record when it removes the entry at that index. The more common form stores the minimum without an index. That form must also write a record for an equal value, so a million equal values need a million records. In the worst case the values strictly decrease, and `LeanMinStack` then uses $3n$ integers, which is more than the pairs use.
2. **One integer per entry:** `SingleSlotMinStack` stores the difference between the value and the minimum before the push. A negative difference marks an entry that set a new minimum. For such an entry the value is the current minimum itself, and subtracting the difference restores the older minimum. For any other entry the value is the minimum plus the difference. Python integers do not overflow. In Java or C++ the difference of two 32-bit values can need 33 bits, so the slots must be 64-bit, and the saving over a pair of 32-bit values is then gone.
3. **Remove the minimum:** The pairs stop working, because removing a value from the middle can change the stored minimum of the entries above it. `PopMinStack` keeps the stack order in a doubly linked list and the values in a min-heap. The heap finds the minimum, and the list removes its node in $O(1)$. A plain `pop` can leave a dead entry in the heap, which is deleted when it reaches the top. The heap is rebuilt when it holds more than $2 \cdot \text{live} + 16$ entries, so memory stays proportional to the live values. Pushing $n$ values and calling `popMin` $n$ times sorts them. A comparison sort needs $\Omega(n \log n)$ comparisons in the worst case, so `push` and `popMin` cannot both be $O(1)$ in the comparison model.

**Follow-ups:**

1. **Queue with a minimum:** I build the queue from two stacks. New values go into an inbox, and one variable holds the inbox minimum. The outbox is a `MinStack` with the oldest value on top. When the outbox is empty and a caller needs the oldest value, I move the whole inbox over, which reverses its order. The minimum is the smaller of the two parts. Each value moves at most once, so the amortized cost is $O(1)$, but one `dequeue` can take $O(n)$. One variable is enough for the inbox, because values leave it only all at once.
2. **Window minimums:** I add each value to the queue, remove the oldest one when the window is too long, and read the minimum. This takes $O(n)$ for all windows together. A deque that keeps only increasing candidates has the same cost with less code. I would write the deque if the interviewer asked only for windows.
3. **Maximum or custom order:** For the maximum I add a third field to each entry and fill it with `max`. The same idea works for any summary that can be computed from the old summary and the new value, such as a sum or a greatest common divisor. For objects I store the object with the smallest key and compare keys. The order must be a consistent total order. A floating-point NaN breaks this, because every ordering comparison with NaN is false, so I would reject it on push.
4. **Threads:** One lock around each method keeps the structure correct. A push reads the old minimum and then appends, and two threads that interleave there can store a wrong minimum. Separate `top()` and `pop()` calls are still a race for the caller, because another thread can pop between them. The fix is one method that does both steps under the lock, and this is why `pop` returns the value here. An empty stack needs the same care, so I would offer a `try_pop` that reports emptiness in its result.
5. **Old versions:** I store the stack as a linked list of nodes that never change. Each node holds the value, the minimum so far and a link to the node below. A push creates one node, and a pop moves the head to the node below. A snapshot is just a copy of the head reference, so it takes $O(1)$ time. All versions share their common nodes. This works because the stored minimum depends only on what lies below the node.

**Pitfalls:**

- One variable for the minimum fails as soon as the minimum is popped.
- In the common two-stack form without indices, pushing onto the second stack with `<` in place of `<=` loses the minimum when one of two equal copies is popped.
- In Java, comparing two `Integer` objects with `==` compares references. It can work for small cached values and fail for larger ones, so use `equals` or unbox them.
- `SingleSlotMinStack` must read the value before it changes the minimum in `pop`.
- After the stack becomes empty, the next push must not compare with an old minimum. The tests cover this case.
- In `PopMinStack`, a removed node that keeps its links can hold many other removed nodes in memory. Cut the links when the node leaves the list.

**How to say it in the interview:**

1. "First I will settle the contract. `pop` returns the value, and an empty stack raises an error. Is that fine?"
2. "A plain scan makes `getMin` linear, and one variable breaks when the minimum is popped."
3. "Everything below an entry is frozen while the entry is there. So I store each value with the minimum up to that point."
4. "I will trace 5, 3, 7, 3. The minimum is 3 until the second 3 pops, and the older 3 then still gives 3."
5. "All four methods are constant time, and the space is two integers per value. If new minimums are rare, I can store only the changes."
6. "If you also want to remove the minimum, I switch to a linked list plus a heap, and that removal becomes $O(\log n)$ amortized."
