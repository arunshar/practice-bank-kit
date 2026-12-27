# Solution for c003: Merge k sorted streams

**Clarifying questions:**

- Should equal timestamps be combined into one output, or stay as separate events? The two versions differ exactly here.
- If they are combined, does that mean a sum, a list, or some other rule?
- Can one input repeat a timestamp, and do those repeats join the same group?
- Which input goes first on a tie?
- Can inputs be empty, and can values be negative?
- In the C++ version, which supplied methods advance a stream, and which only look at it?
- Are the inputs finite arrays, or live feeds that I must consume lazily?

**Brute force:** Put all elements into one list and sort by (timestamp, feed index, position). This takes $O(N \log N)$ time and $O(N)$ extra space. It ignores the order that the inputs already have, and it cannot start until every input has ended. It is the right test oracle.

A second simple method compares all $k$ heads for each output. It takes $O(Nk)$ time and $O(k)$ space, and it is a fair choice when $k$ is about 2 to 4.

**Optimal approach:** The smallest remaining element is at the front of some input, because each input is ascending. So only $k$ candidates matter at any moment. A min-heap holds one entry for each input that still has elements, and the entry is (value, input index).

1. Build the heap from the first element of every nonempty input.
2. Read the top entry. It is the next output.
3. Advance that one input. Replace the top with its next element, or remove the top when the input has ended.
4. Repeat until the heap is empty.

The input index settles ties, so the output is deterministic. There is at most one entry for each input, so two entries never tie on both fields and the payload is never compared.

**Why it is optimal:** Take $k$ inputs of $n$ elements each, so $N = nk$. Consider the cases where the $j$-th elements of all inputs fall in block $j$, and every value in block $j$ is smaller than every value in block $j+1$. Each input is ascending, whatever the order inside a block is. Each block can have any of $k!$ orders, so there are $(k!)^n$ different answers. A method that only compares elements needs at least $\log_2 (k!)^n = n \log_2 k!$ comparisons in the worst case, which is $\Omega(N \log k)$. The heap method matches this bound for inputs of equal length. The bound does not cover methods that use the bits of integer keys.

**Complexity:** Building the heap takes $O(k)$ time with heapify. Each of the $N$ outputs costs one replace or pop in Python, and at most one pop and one push in C++. Either way the total is $O(k + N \log \max(2, k))$. The heap and the list of inputs use $O(k)$ extra space. The returned list uses $O(N)$, and the lazy container does not need it. In version B, the current group also uses space equal to its size. The C++ constructor pushes heads one at a time, so its worst-case setup is $O(k \log k)$. Building a vector first and passing it to the `priority_queue` constructor brings that back to $O(k)$.

**Variants:**

- **Class design in C++:** Spend the first 5 to 10 minutes on the supplied code and on questions about its methods, because the reading is harder than the merge. `merged_stream.hpp` fills in the scaffold from `question.md`, and `solution.py` models the same design. The container is itself a `Stream`, so containers can be nested. `takeFrom(i)` already advances stream `i`, so `next()` calls it once and then uses only `peek()` on that stream. The C++ test compiled without warnings from the code, and all 516 checks passed. The command below needs no other setup.

  ```bash
  c++ -std=c++17 -Wall -Wextra test_merged_stream.cpp -o "$TMPDIR/c003" && "$TMPDIR/c003"
  ```

- **Combining equal timestamps:** `merge_by_timestamp` reads events in merged order and collects values while the timestamp stays the same. It calls the combining function when the timestamp changes, and once more at the end. A version that pops every head with the minimum timestamp and only then advances those inputs has a gap. If one input repeats the timestamp, the repeat appears as a second output row. Pushing each successor right away avoids that.
- **Running price:** `absolute_prices` uses the same event order and appends the price after every event. Here is Example 3 step by step.

  | Event | Feed | Change | Price |
  |---|---|---|---|
  | t=1 | 0 | 10 | 10 |
  | t=2 | 1 | -12 | -2 |
  | t=5 | 0 | -3 | -5 |
  | t=5 | 0 | -4 | -9 |
  | t=5 | 1 | 6 | -3 |

  After the first event at t=5, the heap receives feed 0's second event (5, 0) before the next choice. That entry sorts ahead of feed 1's (5, 1), so feed 0 goes first again. The position in the feed is not needed in the key, because each feed has only one entry in the heap.

**Follow-ups:**

1. **Time and space costs:** The time is $O(k + N \log \max(2, k))$ and the extra space is $O(k)$. The output adds $O(N)$ only when I return a list.
2. **Edge cases to settle:** I would confirm four points. Equal timestamps are either combined or kept separate, with the lower feed first. Negative changes need no special code, and the price itself may go below zero. Empty feeds never enter the heap. No feeds at all gives an empty output.
3. **Ownership with `shared_ptr`:** A copy adds an owner and raises the reference count, which is an atomic update in threaded code. A move hands over the same ownership and leaves the count alone. The moved-from `shared_ptr` is then null, so dereferencing it is undefined behavior. I take the pointer by value and move it into the member. Inside the loop I store an index in the heap, so no counts change for each element. `peek()` returns a plain value here. If it returned a raw pointer or a reference, that would be a borrow, and the stream would have to outlive it.
4. **A quiet live feed:** I can emit an event only when no feed can still deliver something that sorts before it. A quiet feed blocks the output, because its next event might be earlier. The usual fix is a heartbeat, which is a message that promises no later event from that feed will be before time T. I can then emit events with timestamps before T. The alternative is a timeout with a rule for late events, such as dropping them or sending corrections. The timeout gives lower delay and accepts some wrong order.
5. **Decimal prices:** I would convert prices to integer ticks at the input and format them at the output. A running sum of binary floats collects rounding error, and the same price could then print differently. In C++ I would use a 64-bit integer and check that the largest possible sum fits.
6. **The same object twice:** Both heap entries would describe one shared position. Popping one entry advances the stream, and the other entry becomes stale. The output would then be wrong, so the constructor rejects the duplicate. Two stream objects over one shared array are fine, because each has its own position.
7. **Lower latency:** I would first replace pop and push with one replace-top operation, as the Python code does. A loser tree is the next step, because it replays one path with about $\log_2 k$ comparisons for each output. For very small $k$, a linear scan over an array of heads can win because it has few branches and good cache use. I would also remove virtual calls and pointer chasing from the hot loop by copying heads into a flat array. I would measure each change before keeping it.

**Pitfalls:**

- Calling `takeFrom(i)` or `next()` a second time to look at the value skips elements. `peek()` is the method for looking.
- `std::priority_queue` is a max-heap by default. It needs `std::greater`, or a comparator that returns true when the left element should come out later. With `shared_ptr<Node>` entries, the comparator must compare the nodes' values, because comparing the pointers compares addresses.
- `top()` returns a const reference. Copy what you need before `pop()`, because the reference is dead afterwards.
- The abstract base class needs a virtual destructor, because deleting through a plain base pointer is undefined behavior without one. A `shared_ptr` made by `make_shared<Derived>` remembers the right deleter, but the design should not depend on that.
- The last group in version B is lost if you emit only when the timestamp changes.
- Testing `if current` or `if price` treats 0 as missing. Timestamp 0 and price 0 are both valid.
- A Python heap entry of (timestamp, payload) compares payloads on a tie. That breaks the tie rule, and it raises `TypeError` when payloads have no order.
- NaN has no place in an ascending order, and the backward-step check does not detect it. Reject it at the input if floats are allowed.

**How to say it in the interview:**

1. "Before I code, I want to settle ties. Do equal timestamps combine into one output, or stay separate with the lower feed first?"
2. "I will read the scaffold first. This base class has three methods, and I see that `takeFrom` already advances the stream, so I must call it exactly once for each output."
3. "Flatten and sort is $O(N \log N)$. The inputs are already sorted, so the next output is one of the k heads, and a min-heap finds it in $O(\log k)$."
4. "My heap entry is the value and the stream index. The index breaks ties and lets me avoid copying a `shared_ptr` for each element."
5. "Now I trace a case where feed 0 has two events at the same time as feed 1. I push feed 0's successor before I choose again, so its order holds."
6. "The time is $O(k + N \log k)$ and the extra space is $O(k)$. I would test it against flatten and sort, with empty feeds, negative changes and repeated timestamps."
