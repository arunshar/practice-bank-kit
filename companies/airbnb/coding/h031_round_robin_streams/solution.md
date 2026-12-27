# h031: Round-robin iterator over several streams, solution

**Clarifying questions:**

1. How does a given stream report its end? It could be `has_next()`, an exception or a special value. This is the most useful question, because the answer decides the code around each read.
2. What are the exact names, parameters and return types in the base class? May I add public methods?
3. What is one element: a byte as an integer, a one-character string, or any object? Can an element look like the end value?
4. What should `next()` do after the last element?
5. Can a finished stream get new data later? I assume that it cannot.
6. Can a stream be endless or slow? That rules out reading everything first.

**Brute force:** Keep all $k$ streams in a list with an index. On each call, move the index forward past finished streams until a live one appears. This gives the right order. When $k - 1$ streams finish early and one goes on, every call walks past all the finished ones. With $N$ elements in total, the cost is $O(Nk)$ in the worst case. Reading all streams into lists first is also simple, but it needs $O(N)$ memory and never ends on an endless stream.

**Optimal approach:** Keep only the streams that may still have data, in a queue. The front of the queue is the stream whose turn it is.

- `has_next()` looks at the front stream. While the front stream is finished, it is removed for good. The answer is `True` if a stream remains.
- `next()` calls `has_next()` first, so the front stream is known to have an element. It reads that element and then moves the stream to the back of the queue.

The key insight is that a finished stream never matters again, so we pay for its end only once. The queue also keeps the turn order without index arithmetic. Removing the front stream makes the following stream the new front, and that is exactly the next one in turn.

Neither method reads an element before the caller asks for it. `RoundRobinIterator` is itself a `Stream`, so it fits wherever the interviewer's class fits, including as an input to another `RoundRobinIterator`.

**Why it is optimal:** To return $N$ elements, any solution must read each of them, which takes $N$ calls to `next()` on the inputs. Before it can say that nothing is left, it must also learn that each of the $k$ streams has ended. If it had not checked one stream, that stream could still hold an element and the answer would be wrong. So a full pass needs at least $N + k$ steps, and this solution uses $O(N + k)$.

**Complexity:**

- **Time:** A full pass costs $O(N + k)$ when each stream call takes $O(1)$. A single call can remove up to $k$ finished streams, but each stream is removed only once. The amortized cost is therefore $O(1)$ per call, after the $O(k)$ setup.
- **Space:** The queue holds $O(k)$ references. The combined iterator stores no elements. Each `IteratorStream` holds at most one element that was read ahead.

**Variants:**

1. **The end is an exception (`IteratorStream`):** A plain iterator can only show that it has ended when we try to read from it. So `has_next()` reads one element and keeps it, and `next()` hands that element out. The kept element lives in a list of length 0 or 1. If we used `None` to mean "nothing kept", a real `None` element would be lost.
2. **The end is a special value (`SentinelStream`):** Python's `iter(read, sentinel)` turns such a function into a normal iterator. It stops at the end value and does not call `read` again. The class then wraps that iterator in the `IteratorStream` of variant 1. The interviewer may prefer a hand-written version, which has the same one-element buffer.
3. **Unequal shares (`WeightedRoundRobinIterator`):** The queue holds pairs of stream and weight, and a counter tracks how many elements the front stream gave in this turn. The stream moves to the back when the counter reaches its weight. When a stream ends inside its turn, the counter must go back to 0, or the next stream gets a short turn. The cost stays $O(N + k)$ and does not depend on the weights.

**Follow-ups:**

1. **A different base class:** The turn logic stays the same, and only the edge changes. If the class has one method `read()` that returns -1 at the end, my class must offer `read()` with that same rule too. In the body, I read from the front stream. If the result is -1, I remove the stream and try the next one. Otherwise I move the stream to the back and return the result. This version needs no read-ahead, because the read itself reports the end.
2. **A slow stream:** Strict turn order means that the iterator waits for the stream whose turn it is, so one slow stream holds up all the others. The iterator calls only the front stream, so a slow stream does no harm before its turn comes. If the order may bend, a reader thread per stream can fill a small bounded buffer, and the iterator can skip streams with nothing ready. The output order then depends on timing, so I would ask before making that change.
3. **An error in the middle:** The error should reach the caller, because treating it as the end would silently lose data. My `next()` reads first and moves the stream afterwards, so after an error the same stream still has the turn. The caller can try again if the stream supports it. A Python generator does not support it. After an error it looks finished, so a second call would skip the rest of that stream without a warning. A stricter adapter would store the error and raise it again on each later call.
4. **Reading in bulk:** `read(n)` calls `next()` until it has $n$ elements or `has_next()` is `False`. This takes $O(n)$ amortized time. It must return a short result at the end and must not raise an error. If each call crosses a network, I would buffer a block per stream and take turns over the buffers.
5. **New streams while running:** Adding a stream to the back of the queue takes $O(1)$. It then gets its first turn after every stream that is in the queue now. I would agree on that position with the interviewer. The meaning of `has_next()` also changes, because `False` could later become `True`.
6. **Several threads:** Two threads can both see `has_next()` as `True` when only one element is left, and then one of them fails in `next()`. A lock inside each method does not fix this, because the gap is between the two calls. I would offer one locked operation that returns an element or reports the end.
7. **Sorted order:** This is a different problem, the merge of $k$ sorted streams. The next element then depends on values and not on turns. A heap with the front element of each stream gives $O(\log k)$ per element.

**Pitfalls:**

- Inventing names such as `hasNext` or `get_next` when the given class says `has_next` and `next`. The report says that matching the given class was the hard part.
- Moving an index forward after deleting a stream from a list. The next stream slides into the deleted position, so it loses its turn.
- Checking only one stream in `has_next()`. Several streams in a row can be finished.
- Letting `has_next()` consume an element, so that two calls in a row lose data.
- Relying on the caller to call `has_next()` before `next()`.
- Testing an element for truth. The byte 0 and the empty string are valid elements.
- Calling the built-in `next(stream)` on an object that has only a method named `next()`. Python looks for `__next__`, so this raises `TypeError`.
- Raising `StopIteration` from `next()` inside a generator function. Python turns it into `RuntimeError`, so a generator that uses this class should loop on `has_next()`.
- Nesting thousands of these iterators inside each other. Each level adds a call, and Python's default recursion limit is 1000. One flat list of streams has no such limit.

**How to say it in the interview:**

1. "Let me read the base class first. I will subclass it and keep `has_next` and `next` exactly as they are written."
2. "I have three questions: how does a stream signal its end, what is the element type, and what should `next` do when nothing is left?"
3. "I keep the live streams in a queue. The front stream has the turn. After a read it goes to the back, and a finished stream is removed for good."
4. "`has_next` removes finished streams from the front and never reads an element, so calling it twice is safe. `next` calls it first, so the caller does not have to."
5. "Each stream is removed at most once, so a full pass takes $O(N + k)$ time and $O(k)$ space."
6. "I will test unequal lengths, streams that are empty from the start, a single stream, no streams, and a call to `next` after the end."
