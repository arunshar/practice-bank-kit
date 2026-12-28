# j019 solution: Linked merchant records by shared fields and weights

**Clarifying questions:**

1. What is the score? I assume it is the sum of the weights of the equal fields.
2. Does a score equal to the threshold count? I assume yes.
3. Is Part 3 limited to two hops, or does it follow chains of any length? One candidate learned the answer halfway through and lost the round. Ask this before you write a line of Part 3.
4. Does the two-hop answer include direct links? I assume yes.
5. How do two link scores combine into one path score, and which path wins? I take the lower score on a path and the best path.
6. Do two missing emails match? I assume no.
7. Which order should the output have? I use input order.
8. Do I write my own test cases? A reader of the report asked this, and nobody answered.

**Brute force:** Let $n$ be the number of records, $F$ the number of fields and $k$ the number of direct links. Parts 1 and 2 scan all records once and cost $O(nF)$. Part 3 repeats the Part 2 scan for each direct link:

```python
direct = dict(linked_by_score(records, target_id, weights, threshold))
second = {}
for middle, first in direct.items():
    for other, last in linked_by_score(records, middle, weights, threshold):
        if other != target_id and other not in direct:
            second[other] = max(second.get(other, 0), min(first, last))
```

This costs $O((k+1)nF)$ time, which is $O(n^2F)$ when most records are direct links. **Write this version first in the interview.** The recruiter told one candidate that finishing Part 3 is a required bar, and that candidate wished for two plain loops. The candidate's advice was to finish quickly, because optimizing did not matter. The dictionary `second` also removes duplicates, so no separate visited set is needed. The test file uses the same loops as its reference answer.

**Optimal approach:** Parts 1 and 2 stay as one scan. Part 3 can avoid comparing pairs.

The key insight is that a link means "the two records agree on some set of fields whose total weight meets the threshold". There are at most $2^F$ such sets, and $F$ is small.

1. List every set of fields $S$ whose weight $w(S)$ is at least the threshold.
2. For each direct link $m$ and each set $S$, read the values of $m$ on $S$ as a key. Store the best first-link score seen for that key.
3. For each other record $x$ and each set $S$, look up the values of $x$ on $S$. A hit gives a path with score $\min(\text{best}, w(S))$. Keep the largest one.

This gives the right score. Suppose $m$ and $x$ agree exactly on the set $E$. The true path score uses $w(E)$. Any smaller set $S \subset E$ gives a value that is no larger, because weights are positive and $\min$ never falls when an argument grows. The set $E$ itself is on the list when the link is valid. So the maximum over sets equals the true answer.

**Why it is optimal:** In Part 1, any algorithm that returns correct answers on every input must look at each record. A record that it skips could share the target's email or not, and the two cases need different answers. So $\Omega(n)$ time is needed, and the same argument holds for Parts 2 and 3. For a fixed number of fields, all three parts here run in expected $O(n)$ time, which matches that bound. I do not claim that the factor $2^F$ is the best possible.

**Complexity:**

| Function | Time | Extra space beyond the parsed rows |
|---|---|---|
| Parts 1 and 2 | $O(nF)$ | $O(k)$ |
| Part 3 | $O(nF2^F)$ expected | $O((k+1)F2^F)$ plus the answer |
| Any number of hops | $O(nF2^F)$ expected | $O(nF2^F)$ |
| All groups | $O(nF2^F + n \log n)$ expected | $O(nF2^F)$ |

The parsed rows use $O(nF)$ space. Three fields give at most 7 sets. The limit of 8 fields gives at most 255. With many more fields, use the plain loops or a lookup table per single field.

The factor $2^F$ matters in practice. I ran both searches once on 100,000 random records. With 3 fields, each took about 0.3 seconds. With 8 equal weights and a threshold of 4 fields, each took about 5 seconds, and the search over any number of hops used about 1.8 GB of memory.

**Variants:**

1. **Any number of hops:** I run a breadth-first search over the same kind of keys. Only reachability matters here, so I keep only the sets that stop meeting the threshold when any one field is dropped. Every larger set contains one of them. Each key has a bucket of records, and I empty the bucket the first time a record reaches it. Every record in it has been found by then, so no bucket is read twice. The search uses a queue, so a long chain does not hit the recursion limit.
2. **Exact metadata match:** This is the Part 2 scan with weight 1 per field and a threshold of $F$.
3. **All groups:** I start the same search from every record that has no group yet. Union-find over the keys also works, and it is the better choice when records arrive over time.
4. **Exactly two hops:** I drop the direct links from the Part 3 answer.
5. **Product confidence:** The product also never falls when one score grows, so the same method works with a different join function. The best middle record can change. In one test, the paths have scores (9, 2) and (3, 3). The minimum prefers the second path, and the product prefers the first.
6. **Records arrive over time:** The directory maps each (field, value) pair to the records that hold it. A query adds weights over the target's own values. It costs the total size of those lists plus a sort of the kept results, so it does not touch unrelated records.

**Follow-ups:**

1. **Production changes:** I would name these in order of value.
   - I would keep an index from (field, value) to merchant ids, so one query does not scan every merchant.
   - I would clean the values once at write time, with one shared function for email and name.
   - I would return the matching fields with each score, so a reviewer can see why two merchants are linked.
   - I would keep weights and thresholds in versioned configuration, and I would log the version with each decision.
   - I would add limits on result size, metrics for the link rate, and access control, because emails are personal data.
2. **Very common values:** One shared company name can create a huge group. I would count how many merchants hold each value and lower the weight of common ones, as inverse document frequency does. I would also skip placeholder values such as "N/A", and I would never let a weak field link two records alone. Limiting the search to two hops also limits this damage.
3. **Weights and threshold:** I would collect labeled pairs from past reviews and fit a simple model, such as logistic regression, on "field agrees" features. The Fellegi-Sunter model is the classic form of this idea. I would choose the threshold from the cost of a false link against a missed link, and I would report precision and recall on held-out pairs.
4. **Almost equal values:** First I would trim and lowercase the text. For typing errors I would score fields with a similarity measure such as edit distance or token overlap. Comparing every pair is too slow, so I would only compare records that share a cheap key, such as the email domain or the first letters of the name. The set-of-fields method in Part 3 needs exact equality, so fuzzy scores need the plain loops over candidate pairs.
5. **Many machines:** I would emit one row per (set of fields, key, record id) and group by the key. For two hops, I join the direct links of the target with that table. For full groups, I would link each record in a key group to one representative record and run a distributed connected-components job. Very common keys need special handling, because one key can overload one worker.
6. **Testing:** I would write a small table by hand that covers a tie at the threshold, a missing email on both sides, a record reached through two middles, and a third hop. After that, I would compare the fast version with the plain loops on random records.

**Pitfalls:**

- A record reached through two middle records is printed twice when the results go into a plain list. This is the bug in the reported interview.
- The target comes back as its own two-hop match, because the link from the middle record leads back to it.
- Two missing values compare as equal, so all merchants without an email become linked.
- A direct link is reported again as a two-hop link.
- Float weights fail at the threshold. For example, `0.1 + 0.2 >= 0.3` is true and `0.1 + 0.7 >= 0.8` is false in Python. Whole numbers avoid this.
- Part 3 needs links between the middle record and others. Checking the score with the target again is a common slip.
- A general search for any number of hops takes time that this round does not leave.

**How to say it in the interview:**

1. "I will confirm the rules first: the score is the sum of matching weights, a tie counts, missing values never match, and Part 3 stops at two hops."
2. "Part 1 is one scan. I will write a small function that scores two records, because Parts 2 and 3 will both use it."
3. "Part 2 is the same scan with a threshold. I will run it on a small example before I go on."
4. "For Part 3, I loop over the direct links and run the Part 2 scan from each one. I skip the target and the direct links, and I keep the best score per id in a dictionary, so there are no duplicates."
5. "That is $O(kn)$ for $k$ direct links and a fixed number of fields. It is clear and correct, so I will run it now."
6. "With more time, I would key records by the sets of fields that are strong enough to link them. That removes the pair comparisons and makes Part 3 linear in the number of records."
