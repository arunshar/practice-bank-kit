# p083 answer bank: Diagnose and speed up a slow Spark job

The advice follows the source's suggested solution where that solution is sound. The math, the numbers, the code and the follow-ups were added for this bank. The code was not run, because PySpark is not installed here. Default values are for open-source Spark 3.x from memory, so check them against your version and vendor.

## The two-minute answer

"I measure before I change anything. I open the Spark UI, find the slowest stage, and ask whether all of its tasks are slow or only a few. If a few are slow, I suspect skew. If all are slow, I suspect too much data, bad partition sizes or a poor plan. I match that stage to an operator in the physical plan.

Then I fix things in a fixed order. I read less data, I shuffle less data, I choose the right join, I spread the hot keys, and I size the partitions. I change memory settings last, because more memory does not repair a bad plan.

For two large tables, I first filter and aggregate each side. If one side becomes small, I broadcast it. If both stay large, I use a sort-merge join with adaptive execution, and I salt the few keys that still dominate. If this join runs every day, I bucket both tables on the key.

I change one thing at a time. I then run the old and new jobs on the same frozen input and compare the outputs before rollout."

## From symptom to cause

| What you see | Likely cause | First fix |
|---|---|---|
| Max task time and shuffle read are far above the median | Skewed key | Adaptive skew join, then salting |
| One task has a high run time but a normal input size | Slow node, or a row that is costly to process | Check the host, then consider speculation |
| Every task spills to disk | Partitions are too large | More shuffle partitions |
| Thousands of tasks finish in milliseconds | Partitions or files are too small | Coalesce or compact |
| Scan reads far more bytes than the query needs | Pruning or pushdown is missing | Fix the filter and the column list |
| Exchange appears on both sides of a join with a small table | Broadcast was missed, often from bad statistics | Collect statistics or add a hint |
| Join output rows are far above both inputs | Many-to-many keys | Fix the key or aggregate first |
| FetchFailed errors after a lost executor | The executor that held shuffle files died | Find why it died |

## Concept 1: Which UI pages, plans and logs come first

**One-breath answer:** I go from job to stage to task, then I match the slow stage to an operator in the plan, and I read the logs of the first executor that failed.

1. **Jobs and Stages tabs:** I sort the stages by duration and pick the one that dominates.
2. **Stage page:** I compare the minimum, median, 75th percentile and maximum for duration, shuffle read, spill and GC time.
3. **SQL tab:** I read the real row counts on each operator. I look for a missed filter, an extra Exchange and the join that ran.
4. **Plan:** I call `df.explain("formatted")`. With adaptive execution, the SQL tab shows the final plan, and it can differ from the first one.
5. **Executors tab and logs:** I look for lost executors, high GC time and the first error. Later errors are often side effects.

**Math:** Let a stage have task times $t_1, \dots, t_n$ on $C$ slots. Its run time obeys

$$
T_{\text{stage}} \ge \max\left(\frac{1}{C}\sum_{i=1}^{n} t_i,\ \max_i t_i\right)
$$

The first term is total work, and the second term is the longest task. The larger term tells you which problem you have.

**Intuition:** A stage ends only when its last task ends. Average numbers hide that task, so I read the spread.

**Next follow-up:** "What if you fix the slowest stage and the job barely improves?"

**Answer:** That stage may not have been on the critical path, because stages can run in parallel. If a stage takes a fraction $f$ of the serial run time and I make it $s$ times faster, the overall speedup is $1/((1-f)+f/s)$. I also check for gaps between jobs, which point to slow driver work such as file listing or a large `collect`.

## Concept 2: Data skew

**One-breath answer:** Skew means a few keys hold most of the rows, so a few tasks do most of the work while the other slots sit idle.

**How to spot it:** The maximum shuffle read in the stage is many times the median. A count by join key confirms it and names the keys.

**Math:** I track the ratio of the largest partition to the median partition:

$$
\text{skew} = \frac{\max_i p_i}{\operatorname{median}_i p_i}
$$

Suppose 999 tasks take 60 seconds each, one task takes 3600 seconds, and there are 200 slots. The total work is 63,540 seconds, so an even spread would take about 318 seconds. The real stage takes at least 3600 seconds.

**Intuition:** Hash partitioning sends every row of one key to one partition. More partitions separate different keys, but they never split a single key.

**Next follow-up:** "Can null keys cause skew?"

**Answer:** Yes. All null keys hash to the same partition. An inner join drops them, and Spark normally adds a not-null filter by itself. A left join must keep null rows from the left side. I join only the non-null rows, then add the null rows back with empty right columns through `unionByName`.

## Concept 3: Shuffle cost

**One-breath answer:** A shuffle writes data to local disk, sends it over the network and usually sorts it, so I remove shuffles first and shrink the rest.

**How to spot it:** Each `Exchange` in the plan is a data movement. The stage page shows shuffle read, shuffle write and fetch wait time.

**What I remove:**

- I drop a `distinct` that only hides duplicates from a bad join.
- I drop a global `orderBy` that no reader needs. I use `sortWithinPartitions` if only local order matters.
- I drop repeated `repartition` calls, especially one just before a join that shuffles again on another key.

**Math:** With $M$ map tasks and $R$ reduce tasks, a shuffle has up to $M \times R$ blocks. The mean block size is

$$
b = \frac{D}{M R}
$$

For $D = 1$ TiB and $M = R = 8192$, there are about 67 million blocks of 16 KiB each. That many tiny fetches is slow and can cause fetch failures.

**Intuition:** Every map task leaves a small parcel for every reduce task. Doubling both sides makes four times as many parcels.

**Next follow-up:** "What does a FetchFailed error mean?"

**Answer:** A reduce task could not read a map output. Often the executor that held the file was killed for memory, or it was overloaded. Spark then reruns the lost map tasks and retries the stage. I look up why the executor died before I raise network timeouts. An external shuffle service helps, because its files outlive the executor.

## Concept 4: Partition count and size

**One-breath answer:** I size partitions from the data, aiming for roughly 100 to 200 MB of shuffle data each, and I let adaptive execution merge the small ones.

**Math:** For shuffle size $D$ and target size $p$,

$$
R = \left\lceil \frac{D}{p} \right\rceil
$$

With $D = 1$ TiB and $p = 128$ MiB, $R = 8192$. The default of 200 would give about 5.1 GiB per partition, and each task would spill heavily.

**Intuition:** Large partitions spill and fail. Tiny partitions waste time on scheduling. The good range is wide, so an exact number does not matter.

**The two calls:**

- `repartition(n)` does a full shuffle and can raise or lower the count. It gives even sizes when no column is passed.
- `coalesce(n)` merges partitions without a shuffle, so it can only lower the count. The sizes can be uneven.

**Next follow-up:** "What is the danger of `coalesce(1)` before a write?"

**Answer:** Without a shuffle boundary, the whole upstream stage shrinks to one task. The heavy work then runs on one core. `repartition(1)` costs a shuffle but keeps the upstream work parallel. One output file is rarely needed for large data.

**Second follow-up:** "How do you set the count if adaptive execution is on?"

**Answer:** I start high, because adaptive execution merges small partitions. The target is `spark.sql.adaptive.advisoryPartitionSizeInBytes`, but by default `spark.sql.adaptive.coalescePartitions.parallelismFirst` is true. Spark then favors parallelism and may stop at much smaller partitions, with a floor of 1 MB. I set that flag to false when I want the advisory size respected. It cannot generally undo a starting count that is too low, apart from splitting skewed join partitions.

## Concept 5: Small files

**One-breath answer:** Many tiny files make listing, opening and scheduling cost more than reading, so I compact them and fix the job that writes them.

**How to spot it:** The scan node shows a huge file count with a low mean size, and the driver pauses before the first stage.

**Math:** Spark charges each file an extra open cost $o$, which is 4 MiB by default, when it packs files into a read partition of size $p$. A file of size $s$ then lets about

$$
k \approx \frac{p}{s + o}
$$

files share one partition. For 1 TiB stored in 1 MiB files with $p = 128$ MiB, about 26 files fit per task. That gives about 40,000 read tasks. Files of 128 MiB would need about 8,200 tasks.

**Intuition:** Carrying a million envelopes is slower than carrying a few thousand boxes with the same paper.

**Next follow-up:** "Where do the small files come from?"

**Answer:** They often come from a partitioned write. If each of $T$ tasks holds rows for $P$ output partitions, the write can make up to $T \times P$ files. I repartition by the output partition column before the write. If one date is very large, I add a bounded salt so that it becomes several files.

## Concept 6: Choosing the join

**One-breath answer:** I broadcast a side that is truly small after filtering, I use sort-merge when both sides are large, and I add skew handling when a few keys dominate.

| Join | When it fits | Main risk |
|---|---|---|
| Broadcast hash | One side fits easily in the memory of the driver and every executor | Out of memory if the estimate is wrong |
| Sort-merge | Both sides are large, on an equality key | Two shuffles, two sorts, and pain from skew |
| Shuffled hash | One side is much smaller per partition, but too big to broadcast | The hash table for a partition must fit in memory |
| Broadcast nested loop | No equality condition exists | Work grows with the product of row counts |

**Math:** Let the sides have sizes $|A|$ and $|B|$ with $|B|$ small, and let there be $E$ executors. The network costs are roughly

$$
\text{broadcast} \approx E\,|B|, \qquad \text{shuffle} \approx |A| + |B|
$$

For $|A| = 1$ TiB, $|B| = 100$ MiB and $E = 50$, broadcast moves about 5 GiB in place of about 1 TiB. It also avoids sorting $A$.

**Intuition:** It is cheaper to hand everyone a copy of the short list than to regroup the long list.

**Weak joins to look for:**

- A join key with different types on each side forces a cast. The cast can block pushdown and can even match wrong values, so I store both sides in one type.
- A join on an expression such as `lower(trim(id))` can stop Spark from reusing a layout. I compute a clean key column once, upstream.
- A many-to-many key multiplies rows. For key counts $a_k$ and $b_k$, the inner join returns $\sum_k a_k b_k$ rows.

**Next follow-up:** "Can you broadcast either side of an outer join?"

**Answer:** No. A left outer join can broadcast only the right side, and a right outer join can broadcast only the left side. The executors each hold a full copy of the broadcast side, so no single one could know that a broadcast row had no match anywhere.

**Second follow-up:** "Spark did not broadcast a table that is small. Why?"

**Answer:** The default limit is 10 MB, by estimated size. The estimate can be far too high after filters or without statistics. I run `ANALYZE TABLE`, or I use a `broadcast` hint after I check the real size. In-memory size can be several times the Parquet size.

## Concept 7: Joining two large tables

**One-breath answer:** I shrink both sides before the join, I check that the key is not many-to-many by mistake, I use sort-merge with skew handling, and I bucket the tables if the join repeats.

1. **Filter first:** I apply date filters to both sides and keep only the needed columns.
2. **Aggregate first:** I group a side down to the join key if the final result allows it.
3. **Prune by key:** I can broadcast the small set of keys that survive on one side, or a Bloom filter of them, and drop unmatched rows on the other side.
4. **Join:** I use sort-merge with a partition count that comes from the data.
5. **Reuse the layout:** I bucket both tables on the key with the same bucket count, so later joins can skip the shuffle.

**Math:** Suppose filters keep a fraction $f_A$ of $A$ and $f_B$ of $B$. The shuffle falls from $|A| + |B|$ to $f_A|A| + f_B|B|$. For $f_A = 0.1$ and $f_B = 0.3$ on two 1 TiB tables, it falls from 2 TiB to 0.4 TiB.

**Intuition:** The best row to shuffle is one that you already removed.

**Next follow-up:** "When is it wrong to aggregate before the join?"

**Answer:** It is wrong when the join or a later step needs a column that the aggregation removed, or when the final result cannot be built from partial results. A join that repeats rows needs care. Take $\sum v$ from $A$ after an inner join on $k$. Each $A$ row repeats $n_B(k)$ times, so the right total is $\sum_k n_B(k) \sum_{i \in A_k} v_i$. Aggregating $A$ by $k$ first gives the same total, because the grouped row repeats the same number of times. A row count breaks, though, unless I carry the count as a column and sum it. An average needs its sum and count carried in the same way.

## Concept 8: Skew-join handling and salting

**One-breath answer:** Adaptive execution splits oversized join partitions for me, and if that does not apply, I salt only the hot keys and copy the matching rows from the other side.

**Adaptive rule:** With default settings, a partition counts as skewed only if

$$
p_i > 5 \cdot \operatorname{median}(p) \quad \text{and} \quad p_i > 256\ \text{MB}
$$

Spark splits that partition and pairs each piece with a copy of the matching partition from the other side. For a left outer join it can split only the left side. For a full outer join it can split neither side. Spark also skips the split by default if it would force an extra shuffle later in the plan.

**Salting math:** A hot key has $a$ rows in the big table and $b$ rows in the other table. With $S$ salts, each task gets about $a/S$ big-side rows. The other side grows by $(S-1)\,b$ rows. I choose $S$ near the hot key size divided by the target partition size.

**Intuition:** I split one long checkout line into $S$ lines, and I give every line its own copy of the price list.

```python
from pyspark.sql import functions as F

S = 32
# hot: a small DataFrame with one unique, non-null column "k".
# big and other share only the join column k. big.row_id is a stable row id.
hot_flag = F.broadcast(hot.withColumn("is_hot", F.lit(True)))

# Cold keys always get salt 0. Hot keys get a repeatable salt in [0, S).
big_s = (
    big.join(hot_flag, "k", "left")
       .withColumn(
           "salt",
           F.when(F.col("is_hot"), F.expr(f"pmod(xxhash64(row_id), {S})"))
            .otherwise(F.lit(0)).cast("int"))
       .drop("is_hot")
)

# Hot rows are copied S times. Cold rows are kept once, with salt 0.
other_s = (
    other.join(hot_flag, "k", "left")
         .withColumn(
             "salt",
             F.explode(F.when(F.col("is_hot"), F.sequence(F.lit(0), F.lit(S - 1)))
                        .otherwise(F.array(F.lit(0)))))
         .drop("is_hot")
)

joined = big_s.join(other_s, ["k", "salt"], "inner").drop("salt")
```

**Why it is correct:** Each big row has exactly one salt. Each matching row on the other side exists exactly once for that salt. Every original pair therefore appears once.

**Next follow-up:** "Why use a hash of a row id and not `rand()`?"

**Answer:** Spark may rerun a lost task. A salt from a stable column is the same on every retry, so rows cannot move between partitions. A random value can change if the input order changes on the retry, which risks lost or repeated rows.

**Second follow-up:** "When does salting not help?"

**Answer:** It helps less if the hot key is hot on both sides. Salting spreads the work over more tasks, but the output still has $a \times b$ rows for that key, and the other side's hot rows are copied $S$ times. I ask whether the key is a placeholder value, whether duplicates should be removed, or whether one side should be aggregated first. Outer joins add one limit. I must never copy rows from the preserved side, because a copy that finds no match in its salt would appear as a false unmatched row.

## Concept 9: Faster reads

**One-breath answer:** I read only the partitions, columns and row groups that the query needs, and I confirm it in the scan node.

- **Partition pruning:** I filter on the raw partition column. The plan should list it under `PartitionFilters`.
- **Column pruning:** I select named columns. `ReadSchema` should show only those.
- **Pushdown:** Filters under `PushedFilters` let Parquet skip row groups by their minimum and maximum values. Sorting the data by the filter column makes these ranges tight.
- **Built-in functions:** A Python UDF is opaque to the optimizer, and rows must travel to a Python process and back. I use built-in functions, or a pandas UDF if I must write Python.

**Math:** The bytes read are about

$$
\text{scan} \approx |T| \cdot f_{\text{partitions}} \cdot f_{\text{columns}} \cdot f_{\text{row groups}}
$$

Reading 7 of 365 daily partitions and one fifth of the column bytes touches about $0.0192 \times 0.2 \approx 0.4\%$ of the table.

**Intuition:** Three small savings multiply, and they all happen before any shuffle.

**Next follow-up:** "The filter is on the date, but Spark scans every partition. Why?"

**Answer:** The filter probably wraps the partition column in a function or UDF, or it compares different types. I rewrite it as a plain range on the raw column. If the filter comes from a joined dimension table, dynamic partition pruning may handle it, and the plan shows whether it did.

## Concept 10: Aggregation

**One-breath answer:** Spark aggregates on the map side before the shuffle, so sums and counts are cheap, while exact distinct counts and collected lists are costly.

**Math:** If each map task sees $g$ distinct groups in $n$ rows, partial aggregation sends about $g$ rows in place of $n$. The saving is $1 - g/n$. It is near zero when nearly every row has its own group.

**Intuition:** Each clerk adds up a local pile first and sends only the subtotal.

**Better choices:**

- I use `reduceByKey` over `groupByKey` on RDDs, because `groupByKey` ships every row.
- I use `approx_count_distinct` if a small error is acceptable. Its default relative standard deviation is 5%.
- I limit `collect_list`, because one large group must fit in one task.
- For a hot group, I aggregate by key and salt first, then by key.

**Next follow-up:** "Does two-step salting work for every aggregate?"

**Answer:** It works for a function that can merge partial results, such as sum, count, minimum and maximum. An average works if I carry the sum and the count. An exact median does not merge this way. An exact distinct count works only if the salt comes from a hash of the counted value, so that equal values share a salt.

## Concept 11: Caching

**One-breath answer:** I cache a dataset only if several actions reuse it and it costs more to rebuild than to store, and I unpersist it when I finish.

**Math:** Let a dataset cost $c$ to compute, $w$ to store and $r$ to read back, with $m$ uses. Caching helps when

$$
c + w + (m-1)\,r < m\,c
$$

With $m = 1$ this can never hold, because $w > 0$.

**Intuition:** Saving leftovers helps only if somebody eats them later.

**Details to know:** The cache is lazy, so an action must fill it. DataFrames use memory and disk by default, while `RDD.cache()` uses memory only. Cached blocks share the memory pool that joins and sorts use, so a large cache can cause spills elsewhere.

**Next follow-up:** "How does a checkpoint differ from a cache?"

**Answer:** A cache keeps the lineage, so Spark can rebuild a lost block. A reliable checkpoint writes to durable storage and cuts the lineage. I use a checkpoint for long iterative jobs, or when recomputing after an executor loss would be very costly.

## Concept 12: Memory errors

**One-breath answer:** I first find out which memory ran out, because heap, overhead and driver failures have different fixes, and only then do I consider adding memory.

**Math:** With heap $H$, the pool shared by execution and storage is about

$$
M = 0.6\,(H - 300\ \text{MB})
$$

For a 16 GiB heap, $M \approx 9650$ MB. With 4 tasks at once, each task gets about 2400 MB if the cache is empty. A 5.1 GiB compressed partition does not fit, and it grows further when it is decompressed.

| Error | What ran out | First moves |
|---|---|---|
| Java heap space in an executor | Execution or user memory | Smaller partitions, fix skew, fewer cores per executor |
| Container killed, often exit code 137 | Total process memory, including Python and network buffers | Raise `memoryOverhead`, shrink Python batches |
| Error on the driver | Driver heap | Remove `collect` and shrink the broadcast |
| GC overhead limit | Too many live objects | Fewer cached objects, fewer UDFs, smaller partitions |

**Intuition:** Tasks in one executor share one table. I can use a larger table, seat fewer people or serve smaller plates. Smaller plates usually cost least.

**Next follow-up:** "Spark can spill to disk, so why does it still run out of memory?"

**Answer:** Sorts and hash aggregates can spill. Some structures cannot, such as a broadcast table, the hash table of one shuffled hash partition, a single huge row, or a buffer inside user code. One giant collected list is a common example.

## Concept 13: Faster writes

**One-breath answer:** I write a modest number of well-sized files, partitioned by a low-cardinality column that readers filter on.

**Math:** If a write partitions by columns with $c_1, \dots, c_j$ distinct values, there can be up to $\prod_i c_i$ directories. Partitioning 1 TiB by a user id with 10 million values gives about 0.1 MB per directory, which recreates the small file problem.

**Intuition:** A filing cabinet needs a drawer for each month. It does not need a drawer for each customer.

**What I do:** I partition by date, sort inside files by the next most common filter, and use `maxRecordsPerFile` to cap file size. I write to a staging path or use a table format with atomic commits, so that a failed run never leaves a half-written result.

**Next follow-up:** "How do you make a daily rerun safe?"

**Answer:** I overwrite only that day's partition. In Spark this needs dynamic partition overwrite mode, because the default static mode can delete the table's other partitions too.

## Concept 14: Which settings matter

**One-breath answer:** I tune a handful of settings after the plan is right, and I write down the metric that each change should move.

| Setting | Open-source default | When I change it |
|---|---|---|
| `spark.sql.adaptive.enabled` | true since 3.2 | I turn it on if someone turned it off |
| `spark.sql.shuffle.partitions` | 200 | Shuffles are large and tasks spill |
| `spark.sql.adaptive.advisoryPartitionSizeInBytes` | 64 MB | Merged partitions are too large, or too small with `parallelismFirst` set to false |
| `spark.sql.adaptive.skewJoin.skewedPartitionThresholdInBytes` | 256 MB | Real skew sits below the limit |
| `spark.sql.autoBroadcastJoinThreshold` | 10 MB | Executors can hold a larger table safely |
| `spark.sql.files.maxPartitionBytes` | 128 MB | Read tasks are too large or too many |
| `spark.executor.memory` and `spark.executor.memoryOverhead` | 1 GB, and the larger of 10% or 384 MB | The plan is sound and memory is still short |
| `spark.executor.cores` | Depends on the cluster manager | Tasks need more memory each |

**Settings cannot fix these problems:**

- A single key can hold too many rows on both sides.
- An accidental many-to-many join can multiply rows.
- A filter or UDF can block pruning.
- A table can have a bad layout or millions of tiny files.
- The driver can collect more than it can hold.

**Math:** Doubling the slots halves only the work term. If the longest task takes 3600 seconds, then $T_{\text{stage}} \ge 3600$ for every value of $C$.

**Intuition:** Settings change how fast the plan runs. They do not change what the plan does.

**Next follow-up:** "Would you just add more machines?"

**Answer:** I would if tasks are even, slots are always busy and the deadline is close, because that job is limited by total work. I would not if one task holds up the stage. As a short-term rescue I may raise memory to get today's data out, and I record the real fix as open work.

## Concept 15: Proving that the result is unchanged

**One-breath answer:** I freeze one input snapshot, run both versions, and compare schema, counts, totals and full row contents before I switch.

1. I compare the schema, the row count and the distinct key count.
2. I compare null rates and per-group totals.
3. I compare full rows in both directions with `exceptAll`, which respects duplicates.
4. I sample keys, and I always include the hot keys and null keys that I treated in a special way.
5. I run both versions side by side for several days, and I keep the old one ready for rollback.

```python
missing = old.exceptAll(new).limit(20).collect()
extra = new.exceptAll(old).limit(20).collect()
assert not missing and not extra
```

**Math:** Floating-point addition depends on order, and a new shuffle changes the order. I accept a total if

$$
|x_{\text{old}} - x_{\text{new}}| \le \varepsilon_{\text{abs}} + \varepsilon_{\text{rel}}\,|x_{\text{old}}|
$$

I leave such columns out of `exceptAll` and compare them by key with this tolerance. Rounding alone is not safe, because two close values can round apart. Money should use a decimal type, which avoids the issue unless a sum overflows.

**Intuition:** Equal row counts are weak proof. One lost row and one repeated row cancel out.

**Next follow-up:** "The full comparison costs too much. What then?"

**Answer:** I hash each row and compare the count and the sum of hashes per partition or key group. I compare full rows only in groups that differ. The hash sum should use a decimal type to avoid overflow. A match is very strong evidence, though a collision is possible in theory.

**Second follow-up:** "Which queries give different results even with no bug?"

**Answer:** Some queries have no fixed answer. Examples are `first` without an order, `limit` without a sort, and `row_number` with ties. I add a unique tie-breaker to both versions before I compare them.

## Rapid fire

1. **What starts a new stage?** A wide dependency starts one, because rows must move between partitions.
2. **Is `filter` narrow or wide?** It is narrow, because each output partition depends on one input partition.
3. **Why is Spark lazy?** It can see the whole query before it runs, so it can push filters down and join operators together.
4. **What does `Exchange` mean in a plan?** It marks a shuffle or a broadcast.
5. **What does spill mean?** A task ran short of memory and wrote part of its data to disk.
6. **Why are there two spill numbers?** Memory spill is the size in memory, and disk spill is the smaller serialized size on disk.
7. **How do you spot skew in ten seconds?** I compare the maximum and median shuffle read on the stage page.
8. **Do more partitions fix one hot key?** No, because all rows with that key still hash to one partition.
9. **What three things does adaptive execution do?** It merges small shuffle partitions, changes join types at run time and splits skewed join partitions.
10. **What does adaptive execution use that the first plan lacks?** It uses real sizes from finished shuffle stages.
11. **Which join does Spark prefer for two large tables?** It prefers sort-merge by default for sortable equality keys.
12. **What is the default broadcast limit?** It is 10 MB of estimated size.
13. **Why does a broadcast also need driver memory?** The driver collects the table before it sends out copies.
14. **What does `coalesce` avoid?** It avoids a full shuffle.
15. **What does speculation fix?** It fixes slow machines by running a second copy of a task. It does not fix skew, because the copy gets the same data.
16. **When does bucketing pay off?** It pays off when many jobs join or group large tables on the same key.
17. **Why is `count()` a poor way to time a job?** Spark can skip columns and work that the real write needs. The `noop` output format is a better test.
18. **How many times does Spark try a failed task?** It allows 4 failures of one task by default before it fails the job.
19. **Why do five cores per executor often appear as advice?** It is a rule of thumb that balances I/O throughput against GC and shared memory. I would measure it.
20. **What does a high GC time suggest?** It suggests too many objects or too little heap per task. I start to worry at about 10% of task time.
21. **What happens to a DataFrame that is used twice without a cache?** Spark normally recomputes it for each action, although it can reuse shuffle files or identical exchanges.
22. **What is the first thing you do with a slow job?** I find the slowest stage and look at the spread of its tasks.
