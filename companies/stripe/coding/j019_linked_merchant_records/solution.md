# j019 solution: Linked merchant records by shared fields and weights

**Clarifying questions:**

1. Does a similarity equal to the threshold count? The statement says yes.
2. Does Part 2 mean "up to one record in between" or "exactly one"? The statement says that it also includes those records, so direct links stay in.
3. Does the result hold the target itself? I leave it out in Parts 1 and 2 and include it in the component of Part 3.
4. Do two missing emails match? I assume no.
5. Are the weights decimals? If so, sums such as 0.1 + 0.7 need care at the threshold.
6. Is there one query or many, and how many records are there? The answer decides which version of Part 3 is worth writing.
7. In the account version, does one matching field suffice, or must all listed fields match? I assume that one is enough.

One candidate in Aug 2026 had a third part that stopped at two hops, and that candidate learned this only halfway through a longer search. So ask how far the links go before you write Part 3.

**Brute force:** Let $n$ be the number of records and $F$ the number of fields. Write one helper that scores two rows, and use it everywhere. This is the version to write first for Parts 1 and 2.

```python
def similarity(a, b):
    return sum(w for f, w in weights.items() if a.get(f) and a.get(f) == b.get(f))

direct = [r for r in rows if r is not target and similarity(target, r) >= threshold]
```

Part 1 costs $O(nF)$. Part 2 repeats the scan for each of the $k$ direct links and costs $O((k+1)nF)$, which is $O(n^2F)$ when most records are direct links. Collect the ids in a set, so that a record reached through two middle records appears once.

Part 3 can keep repeating the scan from every record that it reaches. That is a breadth-first search (BFS) that computes similarities inside its loop. For a component of $c$ records it costs $O(cnF)$. It compares a pair inside the component twice, and it starts from zero for the next target.

**Optimal approach:** I would improve Part 3 in three steps and say aloud what each one buys.

*Step 1, adjacency list:* Treat each record as a node and each link as an edge. Compare every pair once and store the links. Then run a plain BFS over the lists.

```python
links = {r["id"]: [] for r in rows}
for i, a in enumerate(rows):
    for b in rows[i + 1:]:
        if similarity(a, b) >= threshold:
            links[a["id"]].append(b["id"])
            links[b["id"]].append(a["id"])

seen, queue = {target_user_id}, deque([target_user_id])
while queue:
    for other in links[queue.popleft()]:
        if other not in seen:
            seen.add(other)
            queue.append(other)
```

The build costs $O(n^2F)$. Every later query costs only the size of its component and its links. This is the version that interviewers in the report look for: a correct graph, and no similarity inside the search. For one single target its worst case is the same as the simple search, so say that the gain comes from many targets.

*Step 2, union-find with buckets:* Most pairs share nothing, so do not compare them. Put records into buckets by (field, value). Add the field's weight to every pair inside a bucket, and join the two records when the pair's total reaches the threshold. Union-find with union by rank and path compression keeps the groups.

```python
score = defaultdict(Fraction)
for (field, _), ids in buckets.items():
    for i, a in enumerate(ids):
        for b in ids[i + 1:]:
            score[a, b] += weights[field]
for (a, b), total in score.items():
    if total >= threshold:
        sets.union(a, b)
```

This is fast when buckets are small. One company name that is shared by all records brings back $O(n^2)$ pairs. The test file holds this version in full and compares it with the solution on random data.

*Step 3, sets of fields:* This is what `solution.py` does. The key insight is that a link means "the two records agree on some set of fields whose total weight meets the threshold". There are at most $2^F$ such sets, and $F$ is small.

1. List the smallest sets of fields that are strong enough. A set is smallest when it fails after dropping any one field. Every strong set contains one of them, so they find the same links.
2. For each set, put the records into buckets by their values on those fields. Two records in one bucket are linked, so no pair needs a comparison.
3. Run a BFS. When a record reaches a bucket, all records in the bucket are found, so empty it. Every bucket is read once.

With the sample weights and the threshold 0.5, the smallest sets are {email} and {name, company}. Part 2 stops the same search after two hops.

*Exact numbers:* In Python, `0.1 + 0.7 >= 0.8` is false. The code reads each decimal as an exact fraction and scales all of them to whole numbers, so a tie is a tie. Weights such as 1/3 have no exact decimal form, and three of them add up to a little less than 1. The code first scales such a set up to a sum of 1, because two equal records must reach a threshold of 1.

**Why it is optimal:** Any algorithm that is correct on every input must look at each record. A record that it skips could share the target's email or not, and the two cases need different answers. So $\Omega(n)$ time is needed for each part. For a fixed number of fields and short strings, all three parts run in expected $O(n)$ time, which matches that bound. I do not claim that the factor $2^F$ is the best possible.

**Complexity:** String operations on one short value count as $O(1)$.

| Function | Time | Extra space beyond the parsed rows |
|---|---|---|
| `directly_linked`, `linked_by_any_field`, `linked_by_score`, `linked_by_all_fields` | $O(nF)$ | $O(k)$ |
| `linked_through_one`, `connected_records`, `linked_transitively` | $O(nF2^F)$ expected | $O(nF2^F)$ |
| `linked_within_two_hops` and its two variants | $O(nF2^F)$ expected | $O((k+1)F2^F)$ plus the answer |
| `link_groups` | $O(nF2^F + n \log n)$ expected | $O(nF2^F)$ |
| `same_person_pairs` | $O(n^2F)$ | the answer, up to $O(n^2)$ pairs |
| `same_person_groups` | $O(nF \, \alpha(n))$ expected | $O(nF)$ |

Here $\alpha$ is the inverse Ackermann function, which is below 5 for any input that fits in a computer. The parsed rows use $O(nF)$ space. Three fields give at most 7 sets, and the limit of 8 fields gives at most 255. With many more fields, use the adjacency list or the buckets of Step 2.

The factor $2^F$ matters in practice. I ran the merchant searches on 100,000 random records, and the times changed with the load of the machine. With 3 fields, each search took between 0.3 and 1.4 seconds. With 8 equal weights and a threshold of 4 fields, each took between 5 and 28 seconds. The search over any number of hops then used about 1.7 GB of memory.

**Variants:**

1. **Merchants in another order:** The first two parts are single scans. The third part also needs scores, so the smallest sets are not enough. The code keeps every set $S$ of fields whose weight $w(S)$ meets the threshold. For each direct link and each set, it stores the best first-link score under the link's values on that set. Each other record looks up its own values. A hit gives a path with score $\min(\text{best}, w(S))$, and the largest one wins. This gives the right score. Suppose the middle record and the other record agree exactly on the set $E$. A smaller set $S \subset E$ gives a value that is no larger, because weights are positive and $\min$ never falls when an argument grows. The set $E$ itself is on the list when the link is valid. In the interview, write the plain loop over the direct links first. The recruiter told one candidate that finishing the third part is a required bar.
2. **Accounts of the same person:** For the pairs, two loops over the list are enough, because the output itself can hold $O(n^2)$ pairs. For the groups, one matching field is enough, so no weights are needed. Keep a dictionary from (field, value) to the first account that held it, and join each later account with that first one. This is the usual accounts-merge pattern with union-find, and it never lists the pairs of a bucket. A BFS over the pairs also works. The strict reading `linked_by_all_fields` is the scan of Part 1 with weight 1 per field and a threshold of $F$.
3. **Hop counts:** A BFS visits records in order of hops, so the first visit gives the smallest count. Union-find cannot answer this, because it forgets the paths.
4. **All groups:** I start the same search from every record that has no group yet.
5. **Exactly two hops:** I drop the direct links from the two-hop answer.
6. **Product confidence:** The product also never falls when one score grows, so the same method works with a different join function. The best middle record can change. In one test, the paths have scores (9, 2) and (3, 3). The minimum prefers the second path, and the product prefers the first.
7. **Records arrive over time:** The directory maps each (field, value) pair to the records that hold it. A query adds weights over the target's own values. It costs the total size of those lists plus a sort of the kept results, so it does not touch unrelated records.

**Follow-ups:**

1. **Repeated work:** The simple search computes the similarity of a pair again when it reaches the second record of that pair, and again for every new target. I keep it for Parts 1 and 2, because each of them asks about one target. I move to an adjacency list when Part 3 arrives, and I say that the build costs $O(n^2F)$ once. If $n$ is large, comparing all pairs is the problem, and I move to buckets of equal values.
2. **Structure for Part 3:**

| Structure | Good | Bad |
|---|---|---|
| Adjacency list and BFS | It gives hop counts, and one build serves every target. | The build compares all pairs, and a dense graph stores up to $O(n^2)$ links. |
| Union-find | It gives all groups at once, and a new record or link joins groups cheaply. | It gives no hop count and no paths, and it cannot remove a link. |
| Buckets on sets of fields | It compares no pairs at all. | The number of sets grows as $2^F$, and values must match exactly. |

3. **Production changes:** I would name these in order of value.
   - I would keep an index from (field, value) to record ids, so one query does not scan every record.
   - I would clean the values once at write time, with one shared function for email and name.
   - I would return the matching fields with each link, so a reviewer can see why two records are linked.
   - I would keep weights and thresholds in versioned configuration, and I would log the version with each decision.
   - I would add limits on result size, metrics for the link rate, and access control, because emails are personal data.
4. **Very common values:** One shared company name can create a huge group. I would count how many records hold each value and lower the weight of common ones, as inverse document frequency does. I would also skip placeholder values such as "N/A", and I would never let a weak field link two records alone. Limiting the search to two hops also limits this damage.
5. **Weights and threshold:** I would collect labeled pairs from past reviews and fit a simple model, such as logistic regression, on "field agrees" features. The Fellegi-Sunter model is the classic form of this idea. I would choose the threshold from the cost of a false link against a missed link, and I would report precision and recall on held-out pairs.
6. **Almost equal values:** First I would trim and lowercase the text. For typing errors I would score fields with a similarity measure such as edit distance or token overlap. Comparing every pair is too slow, so I would only compare records that share a cheap key, such as the email domain or the first letters of the name. The set-of-fields method needs exact equality, so fuzzy scores need the adjacency list over candidate pairs.
7. **Many machines:** I would emit one row per (set of fields, key, record id) and group by the key. For Part 2, I join the direct links of the target with that table. For full groups, I would link each record in a key group to one representative record and run a distributed connected-components job. Very common keys need special handling, because one key can overload one worker.
8. **Testing:** I would write a small table by hand that covers a tie at the threshold, a missing email on both sides, a record reached through two middles, and a third hop. After that, I would compare the fast version with the plain loops on random records.

**Pitfalls:**

- Calling the similarity function inside the BFS loop. The report names this as the main thing that interviewers check.
- A record reached through two middle records is printed twice when the results go into a plain list. This bug appeared in the Aug 2026 interview.
- The target comes back as its own two-hop match, because the link from the middle record leads back to it.
- Two missing values compare as equal, so all records without an email become linked.
- Float weights fail at the threshold. For example, `0.1 + 0.2 >= 0.3` is true and `0.1 + 0.7 >= 0.8` is false in Python.
- Part 2 needs links between the middle record and others. Checking the similarity with the target again is a common slip.
- Joining every pair that shares any value. In the weighted version, only pairs at or above the threshold may be joined.
- Starting with the fastest version. The report says that interviewers want to hear the trade-off, and that the first version does not have to be the best one.

**How to say it in the interview:**

1. "I will confirm the rules first: the similarity is the sum of matching weights, a tie counts, and missing values never match."
2. "I will write one function that scores two records, because every part uses it. Part 1 is then one scan."
3. Run the sample: "Record 2 shares email and company, so it has 0.8. Records 3 and 4 have 0.2 and 0.3. Part 1 gives record 2 only."
4. "For Part 2, I run the same scan from each direct link and keep the ids in a set, so there are no duplicates."
5. "For Part 3, I see a graph. I compare each pair once, store the links in an adjacency list and run a BFS. The build is $O(n^2)$ for a fixed number of fields, and later targets are cheap."
6. "If you need all groups or records keep arriving, I would use union-find. If $n$ is large, I would group records by the sets of fields that are strong enough to link them, and then no pair is compared."
