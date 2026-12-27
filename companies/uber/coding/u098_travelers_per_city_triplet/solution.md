# u098: Distinct travelers per three-city run

**Clarifying questions:**

- How do we order two trips of one traveler with the same timestamp? I assume by city name.
- May a triplet repeat a city, such as `A A B`? I assume yes.
- Are identical lines separate trips, or log duplicates to remove? I assume separate trips.
- Are timestamps integers, or strings that need parsing? I assume non-negative integers.
- Does the whole log fit in memory? The base answer assumes it does.

**Brute force:** First collect the distinct triplets. Then, for each triplet, rescan every traveler's sorted history to see whether it appears. With $T$ distinct triplets this costs $O(n \log n + nT)$, which is $O(n^2)$ in the worst case.

**Optimal approach:** The key insight is that travelers are independent, so each history can be handled alone.

1. Group the trips by traveler in a hash map.
2. Sort each group by (timestamp, city).
3. Slide a window of three cities over the sorted history, and put the triplets in a set for that traveler.
4. Add 1 to a global counter for each triplet in the set.
5. Sort the counter's keys and print them.

The set in step 3 gives the "count once per traveler" rule. It also avoids storing a set of names for every triplet.

**Why it is optimal:** Every line must be read, so $\Omega(n)$ time is needed. The sorted output adds a second bound for comparison-based sorting. Take one traveler whose timestamps follow the line order and whose city names are all different. The output lists $n - 2$ triplets in order of cityA, so it sorts $n - 2$ arbitrary names. That needs $\Omega(n \log n)$ comparisons in the worst case, and the method meets this bound. Radix sorting is outside this argument.

**Complexity:** Let $m$ be the most trips of one traveler and $T$ the number of distinct triplets. The expected time is $O(n \log m + T \log T)$, which is at most $O(n \log n)$. The space is $O(n)$. These bounds treat a name as constant length.

**Variants:** The source shows no variant.

**Follow-ups:**

*The log does not fit in memory. How do you shard it?* Shard by a hash of the traveler name. All trips of one traveler then land in one shard, so each shard can run the base method by itself. The shards hold disjoint sets of travelers, so their counts for one triplet simply add. `count_city_triplets_large` does this with temporary files. It assumes that each shard and the final counter fit in memory.

*Can you shard by destination city instead?* This does not work for the first step. A triplet covers three trips to cities that can differ, so a shard for one city lacks the neighboring trips. City becomes a useful key only in the second step. After the triplets exist, you can partition them by the whole triplet, or by cityA when you want range partitions.

*How does this look in MapReduce?* It takes two jobs.

1. Job 1 maps each line to the key (name, timestamp, city). It partitions and groups by name only, and it sorts by the full key. This pattern is called a secondary sort.
2. The Job 1 reducer reads one traveler's cities in order and keeps only the last two. It collects that traveler's distinct triplets and emits (triplet, 1) for each.
3. Job 2 partitions by triplet and sums the ones. A combiner can sum partial counts before the shuffle, because addition can be grouped in any way.

*How is the sorting handled?* The framework's shuffle sorts the keys and spills to disk when needed, so the reducer does not sort in memory. Without a framework, run an external merge sort on (name, timestamp, city). Write sorted chunks to disk and then merge them. For a final sorted output across reducers, use range partitioning on the triplet, or merge the sorted part files.

*What if one traveler has a huge number of trips?* Hashing by name cannot split that traveler. The secondary sort streams the history, so memory holds two cities and the set of that traveler's distinct triplets. If the set is too large, emit (triplet, name) pairs, sort them on disk and drop adjacent duplicates. Another choice is to split the history by time range. Each range then needs the last two trips of the range before it.

*What if the distinct triplets do not fit in memory either?* Do not keep one global counter. Partition the (triplet, count) records by triplet and sum one partition at a time. The temporary-file code in this folder does not do this.

**Pitfalls:**

- Forgetting that the log is unsorted.
- Comparing timestamps as strings, which puts `10` before `9`.
- Counting every occurrence instead of each traveler once.
- Letting a window run from one traveler into the next.
- Joining city names without a separator, so that different triplets share one key.
- Printing an empty line when there is no triplet.
- Sharding by city before the histories are built.

**How to say it in the interview:**

1. Restate the task, and stress that each traveler counts once per triplet.
2. Ask about equal timestamps, repeated cities and whether the log fits in memory.
3. Describe the method: group by name, sort by time, slide a window of three, and deduplicate per traveler.
4. Give the cost, $O(n \log n)$ time and $O(n)$ space, and then write the code.
5. Test with the two examples, a repeated triplet and a traveler with two trips.
6. For the large log, shard by name, add the counts, and then describe the two MapReduce jobs.
