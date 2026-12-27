# a055: Maximum frequency stack, solution

**Clarifying questions:**

- Does a tie go to the value whose latest remaining copy is nearest the top? The source says yes.
- Does `pop()` remove one copy or every copy? It removes one copy.
- Can `pop()` be called on an empty container? The standard contract says no. I raise `IndexError` as a safe default.
- Are the values plain integers, and can they be negative? The code only needs values that can be hashed, so the range does not matter.
- How many calls should I plan for? The public limit is $2 \cdot 10^4$ calls, which already makes a full recount on each pop slow.

**Brute force:** Keep one plain list in push order. On each pop, count every value, find the highest count, and scan from the end for the first value with that count. Delete that copy. A push costs $O(1)$ amortized. A pop costs $O(n)$ time with a hash map of counts, and the space is $O(n)$. The model in the test file is even simpler and recounts for each item, so its pop costs $O(n^2)$.

**A middle step with a heap:** Give each push an entry `(-frequency, -sequence number, value)`, where the frequency is the count of the value right after that push. The heap returns the highest frequency first and the latest push next. Push and pop cost $O(\log n)$. No entry goes stale, because the value with the highest count gives up its newest entry first. This version is short and correct, so it is a good fallback when time is short:

```python
import heapq

class HeapVersion:
    def __init__(self):
        self.count, self.heap, self.seq = {}, [], 0

    def push(self, val):
        self.count[val] = self.count.get(val, 0) + 1
        self.seq += 1
        heapq.heappush(self.heap, (-self.count[val], -self.seq, val))

    def pop(self):
        val = heapq.heappop(self.heap)[2]
        self.count[val] -= 1
        return val
```

The reported candidate got stuck while revising an $O(\log n)$ approach and did not finish. Finish a working version first, and improve it only after that.

**Optimal approach:** Label each pushed copy with its frequency at the time of the push. The first live copy of 5 gets label 1, the second gets label 2, and so on. Keep one ordinary stack for each label.

The key insight is that a value with three copies sits in the stacks for labels 1, 2 and 3 at the same time. When its third copy is popped, its older copies are already waiting in stacks 1 and 2, in the correct push order. Nothing has to move.

- **Push:** Raise the count of `val` to `f`, and append `val` to stack `f`. Create that stack if `f` is a new highest frequency.
- **Pop:** Take the last value from the highest stack and lower its count. If that stack is now empty, remove it, so the highest frequency falls by one.

The highest frequency falls by exactly one because the popped value still has a copy one level down. No search is needed. When level 1 empties, the container is empty.

The code stores the stacks in a list called `_levels`, so the length of the list is the highest frequency. A dict of stacks plus a `max_freq` variable is the same idea.

Here is Example 1 after its six pushes:

| Label | Stack, bottom to top |
|---|---|
| 3 | 5 |
| 2 | 5, 7 |
| 1 | 5, 7, 4 |

The pops return 5 from label 3, then 7 and 5 from label 2, and then 4 from label 1.

**Why it is correct:** Three facts hold after every call.

1. A value with $c$ live copies appears once in each of the levels $1$ to $c$, and nowhere else. So the top level holds exactly the values with the highest count.
2. Each level is in push order, because a push only appends and a pop only removes the last item.
3. For a value in the top level, its entry there is its latest live copy. So the last item of the top level is the tied value that was pushed most recently.

**Why it is optimal:** Every call must do at least constant work, so expected amortized $O(1)$ time per call cannot be improved by more than a constant factor. The space is also tight. If $n$ distinct values are pushed, then $n$ pops must return all of them in reverse order. The container must therefore remember the whole sequence, and that takes space for $n$ values.

**Complexity:** Push and pop take expected amortized $O(1)$ time, and `peek` takes worst-case $O(1)$ time. Each live copy has one entry in one level, so $n$ live copies need $O(n)$ entries. Python does not shrink a dict when keys are deleted. The memory of this code is therefore $O(m)$, where $m$ is the largest number of live copies at any one time.

**Variants:**

1. **Look without removing:** `peek()` returns the last item of the top level.
2. **Smallest value wins a tie:** Recency no longer matters, so the plain stacks do not help. `SmallestTieFrequencyStack` uses a heap with entries `(-frequency, value)`. Push and pop take $O(\log n)$ time. If the order of values is learned only by comparing them, this bound is tight. Pushing $n$ distinct values and popping them all sorts them, and a comparison sort needs $\Omega(n \log n)$ comparisons.
3. **Remove a chosen value:** The latest copy of `val` is in level `count[val]`, but it may be in the middle of that level. Each value appears at most once per level, so `DiscardFrequencyStack` stores each level as an insertion-ordered dict. Deleting a key and taking the newest key are both expected amortized $O(1)$. In Java, a `LinkedHashSet` or a doubly linked list plus a map of nodes does this job.

**Follow-ups:**

1. **Empty container:** I raise a clear error, because a sentinel such as `-1` could be mistaken for a real value. In a service, I would return an optional value if the caller expects empty containers often.
2. **Testing:** I compare the class with a plain list that recounts on every pop, using random calls over only five values. The small range creates many ties. I drain both at the end, because errors in the older copies show up late.
3. **Kind of bound:** The bound is expected because of hashing, and it is amortized because a list or a hash table sometimes resizes. A single push can cost $O(n)$ during a resize. To avoid both, keep the counts in a balanced tree, where a lookup takes $O(\log n)$ in the worst case. Store the levels as linked lists, and let each tree entry point to the current level of its value.
4. **Many threads:** One lock around each whole operation is the right start. A push changes the count and a level together, and a pop also changes the highest frequency, so all of them must change as one step. Every pop uses the top level, so finer locks would help little.
5. **Too large for one machine:** I would partition by value, so that one shard owns every copy of a value. Each push gets a sequence number, and the level entry stores it next to the value. Each shard reports its top entry as `(frequency, sequence number, value)`, and a coordinator picks the largest. The exact rule needs one global order for the sequence numbers and one pop at a time. If the product can accept an approximate order, shards can pop more independently. I would ask about that before building the exact version.

**Pitfalls:**

- Moving a value from one level to the next on a push loses its older copies. The value must stay in the lower levels.
- The highest frequency falls only when the top level becomes empty. Lowering it on every pop breaks ties such as `[5, 7, 5, 7]`.
- A pop must lower the count. Otherwise the next push of that value goes to the wrong level.
- The first copy does not decide a tie. For `[1, 2, 2, 1]`, the first pop returns 1.
- Counts of zero should be deleted. Otherwise the memory grows with every value ever seen. The short heap version above skips this step.
- Example 3 is a useful check. After `[9, 9, 8]`, the pops return 9, 8, 9, because the older 9 lies below the 8.

**How to say it in the interview:**

1. "I will restate the rule. Pop removes one copy of the most frequent value, and a tie goes to the most recent push. I assume pop on an empty container raises an error."
2. "The simple version recounts a list on each pop, which is $O(n)$. A heap keyed by frequency and push order gets $O(\log n)$."
3. "I can do better. I label each copy with its frequency when it is pushed, and I keep one stack per label."
4. "The older copies stay in the lower stacks, so a pop never has to rebuild anything. When the top stack empties, the maximum drops by exactly one."
5. Write `push` and `pop`, which take about ten lines. Then trace 5, 7, 5, 7, 4, 5 by hand and show the pops 5, 7, 5, 4.
6. "Both operations are expected amortized $O(1)$, and the space is $O(n)$. I would test it against the simple list with random calls over a few values."
