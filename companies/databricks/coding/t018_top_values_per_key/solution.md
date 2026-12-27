# t018: Solution

**Clarifying questions:**

- Do equal values count separately or once? I assume separately, and variant 1 covers the other choice.
- Do you want only the values, or the whole records? For whole records I need a tie rule.
- In what order do I return the values? I assume largest first.
- What do I return for a key with fewer than $K$ values? I return all of them.
- How large are $K$, the number of keys and the largest key? The answers decide whether $K$ values per key fit in memory.
- May I write only the map and reduce functions, or should I also simulate the shuffle? I write all of it so that I can run tests.

Let $n$ be the number of records, $S$ the number of splits, $D$ the number of different keys and $n_s$ the number of records in split $s$.

**Brute force:** Each map task sends every record on. The reducer collects all values of a key, sorts them and keeps $K$. All $n$ records cross the network. A key with $m$ values costs $O(m \log m)$ time and $O(m)$ memory in one reduce call, so one large key can exhaust a machine.

**Optimal approach:** A value that is not among the $K$ largest of its key in its own split has at least $K$ values ahead of it already. Other splits can only add more, so this value can be dropped before the shuffle. In MapReduce, this local step is called a combiner.

1. **Map:** Keep one min-heap of at most $K$ values per key. The smallest kept value is at the top. A new value enters only when the heap has room or when the value beats the top.
2. **Shuffle:** Send the heap contents. Pick the reducer with a hash of the key that is the same on every machine.
3. **Reduce:** Run the same bounded heap over the short lists that arrive, then sort the $K$ survivors from largest to smallest.

The map code here merges the map step and the combiner in one function. This is often called in-mapper combining. A separate combiner is also fine, but Hadoop may run it zero, one or many times. The reducer must therefore be correct for raw input too, and this one is.

This trace uses the example splits with $K = 2$.

| Split | Reads | Sends |
|---|---|---|
| 0 | a5, b2, a9, a1 | a9, a5, b2 |
| 1 | a7, b8, c4 | a7, b8, c4 |
| 2 | a9, b2 | a9, b2 |

The reducer for `a` gets 9, 5, 7 and 9, and returns 9 and 9. Eight of the nine records cross the network here, because the splits are tiny. The saving grows with the number of records per key and split.

**Why it is correct:** Let $T$ be the $K$ largest values of one key over all splits, with some fixed order among equal values. Take any value in $T$. Fewer than $K$ values are ahead of it overall, so fewer than $K$ are ahead of it in its own split. Its map task therefore keeps it. The reducer sees every value of $T$ and nothing that was not in the input, so its $K$ largest are $T$.

**Why it is optimal:** The claims below cover the network and the time separately.

- **Network:** Consider a job with one shuffle, where map tasks send plain records and know nothing about other splits. Suppose a task leaves out one of its local $K$ largest records. If no other split holds that key, the answer needs that record and is wrong. So each task must send $\min(K, \text{count})$ records per key, and this solution sends exactly that many. A job with an extra round can send less, as follow-up 1 shows.
- **Time:** Every value must be read, because an unread value could be the largest. This gives $\Omega(n)$ time. The heap takes $O(n \log K)$ in the worst case, so it is within a $\log K$ factor of that bound.
- **A tighter method:** Keep a buffer of $2K$ values per key, and cut it to the best $K$ with quickselect when it is full. The expected time is $O(n)$, plus $O(K \log K)$ per key for the final sort. The heap is simpler and is usually fast enough.

**Complexity:**

| Stage | Time | Memory | Records sent |
|---|---|---|---|
| Map, split $s$ | $O(n_s \log K)$ | $O(\min(n_s, K D_s))$ for $D_s$ keys in the split | at most $\min(n_s, K D_s)$ |
| Reduce, one key | $O(K S \log K)$ | $O(K)$ if values are streamed | none |
| All tasks together | $O(n \log K)$ | | at most $\min(n, K D S)$ |

The simulation keeps the whole shuffle in memory, so it uses $O(\min(n, K D S))$ space. A real system spills it to disk.

**Variants:**

1. **Different values:** The map task removes repeats while it keeps the $K$ largest different values. A set next to the heap shows which values are already kept. A value that was pushed out can never return, because the lowest kept value only goes up. The reducer does the same, since two splits can send the same value.
2. **Whole records:** Compare by score first and then by item, with the smaller string ranked higher. Strings cannot be negated, so a small wrapper class reverses their order. The tie rule must be the same in the map and reduce stages. With a fixed rule, a rerun gives the same answer.
3. **Too many splits:** Merge the partial answers in a tree. Each merge task reads at most `fan_in` lists of at most $K$ values per key and writes one such list. The number of rounds is $\lceil \log_f S \rceil$ for fan-in $f$. This works because taking the top $K$ is associative and commutative, so the grouping does not matter.
4. **SQL:** Number the rows of each key from the largest value down with `ROW_NUMBER()`, then keep the numbers up to $K$. A window function cannot appear in `WHERE` at the same query level, so the query needs a subquery. `ROW_NUMBER` matches the base problem. `RANK` can return more than $K$ rows on ties. `DENSE_RANK` with `SELECT DISTINCT` gives variant 1.

**PostgreSQL differences for variant 4:** The query itself runs unchanged, except that the parameter marker depends on the driver (`%s` or `$1` in place of `?`). The value column needs a declared type. With `ORDER BY v DESC`, PostgreSQL puts NULL first and SQLite puts it last, so add `NULLS LAST` when the column allows NULL. PostgreSQL treats NaN as larger than every other number, and SQLite stores NaN as NULL. An index on `(k, v DESC)` helps when each key has many rows. I ran the query only in SQLite.

**Follow-ups:**

1. **Records on the network:** At most $K$ records cross per key and split, and never more than the split holds. For one key with $10^9$ records in 1,000 splits and $K = 100$, the shuffle carries at most $10^5$ records. When most keys have fewer than $K$ records per split, the local step removes almost nothing. An extra round can help a key when at least one split holds $K$ or more of its values. Each such split first reports its local $K$-th largest value. The maximum of those reports is a lower limit for the final $K$-th largest, so every split drops everything below it. If no split holds $K$ values of the key, there is no report and this round saves nothing.
2. **A key with half of the records:** Without the local step, one reducer gets all $n/2$ records. With it, that reducer gets at most $K S$ values, which is often enough. If $K S$ is still too large, I merge in rounds as in variant 3. Another form of the same idea adds a random number to the key, takes the top $K$ for each (key, number) pair, and then merges the pairs. More reducers alone do not help, because one key still goes to one reducer.
3. **A very large K:** I let the shuffle sort the data. The map task sends the pair (key, value) as the sort key, with values in descending order, and the partition uses only the key. The reducer then reads the values of a key in order, writes the first $K$ and skips the rest. It needs $O(1)$ memory. This pattern is called secondary sort. The cost is a sort of all the shuffled records.
4. **Too many keys in a map task:** When memory is nearly full, the task sends out its current heaps and starts again with empty ones. The answer stays right, because the reducer accepts any set of partial lists that covers the needed values. The only cost is some extra records on the network.
5. **Reruns:** The functions depend only on their input, so a rerun computes the same values. The system must also use the output of exactly one attempt per task. MapReduce does this by committing one attempt and ignoring the others. If two outputs were both read, the base problem would count values twice. Variant 1 would still be right, because repeats do not change it.
6. **Largest totals:** The local cut to $K$ is wrong for totals. Take $K = 1$, with split 0 holding x = 5 and y = 4, and split 1 holding z = 5 and y = 4. Each split drops y, but y has the largest total, which is 8. The right plan has two jobs. The first one adds up the totals per (key, item) and may combine partial sums locally. The second one runs this top $K$ job on the totals.
7. **Arriving records:** Without deletes, I keep one heap of $K$ values per key and update it in $O(\log K)$ per record. With deletes, the heap is not enough, because the next value in line was thrown away. I would keep all values of a key in an ordered structure, or keep a longer list than $K$ and rebuild it from storage when it gets too short.
8. **Spark:** I would use `aggregateByKey`, which merges inside each partition before the shuffle, and avoid `groupByKey`, which sends every value. In SQL or DataFrames, I would use the `ROW_NUMBER` query from variant 4. I would read the query plan to see whether rows are cut before the shuffle, because this depends on the Spark version. The code below was not run, because Spark is not installed here.

   ```python
   import heapq

   def add(heap, value):
       if len(heap) < k:
           heapq.heappush(heap, value)
       else:
           heapq.heappushpop(heap, value)
       return heap

   def merge(left, right):
       for value in right:
           left = add(left, value)
       return left

   answer = (pairs.aggregateByKey([], add, merge)
                  .mapValues(lambda heap: sorted(heap, reverse=True)))
   ```

9. **Tests:** I compare the job with a version that sorts everything, on many small random inputs with repeats. I also check that the number of reducers and the way records are split do not change the answer. I check `map_split` alone, because a job that sends every record still gives the right answer. I run the partition function in two processes to see that it agrees.

**Pitfalls:**

- Python's built-in `hash` of a string changes between processes by default. Two map tasks could then send one key to two reducers, and the key would get two partial answers.
- For different values, the repeats must go before the cut to $K$. With the values 9, 9, 9, 1 and $K = 2$, cutting first keeps 9 and 9, and the 1 is lost.
- A max-heap of all values gives the right answer but uses $O(m)$ memory per key. The bounded min-heap keeps only $K$.
- A key with fewer than $K$ values still needs an answer.
- NaN compares as false with every number, so it can silently break the heap. I reject it.
- The reducer must not assume that a combiner ran.

**How to say it in the interview:**

1. "I will first check how repeats, ties and short keys work, and how large $K$ is."
2. "The simple job sends every record and sorts in the reducer. It is correct, but the network cost is $n$ records and one hot key can fill a reducer."
3. "A value outside the local top $K$ already has $K$ values ahead of it. So each map task can cut to $K$ per key before the shuffle."
4. "I will write one bounded min-heap helper and use it in both stages. Then I will simulate the shuffle with a stable hash."
5. "I will trace the small example, then test repeats, a short key, empty splits and several reducer counts against a full sort."
6. "The shuffle is at most $K$ records per key and split. For skew or many splits I would merge in rounds, and for a huge $K$ I would use secondary sort."
