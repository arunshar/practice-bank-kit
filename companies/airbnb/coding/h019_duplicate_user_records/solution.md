# h019 solution: Account merge and duplicate user records

**Clarifying questions:**
- Does a duplicate add its own email and phone to the known set? This choice changes the label of a record that touches only a duplicate.
- Can a later record change an earlier label? If it can, I need the full groups before I label anything.
- Is a name an identifier? I assume that it is not.
- Do missing values match each other? I assume that they never do.
- Are values already cleaned, or do I handle case and phone punctuation?

**Brute force:** Compare each record with every earlier record on each identifier. With $n$ records and $k$ identifiers this takes $O(n^2 k)$ comparisons and $O(1)$ extra space beyond the output. It is a good oracle for tests, and it is too slow for $10^5$ records.

**Optimal approach:** The key insight is that a record does not need to look at earlier records. It only needs to know whether each of its values was seen before. Keep a dictionary from `(attribute, value)` to the first record that held it. For each record, look up all of its values first. The record is a duplicate if any lookup hits. Then add its values to the dictionary. The attribute is part of the key, so the phone "77" does not collide with the email "77".

The base labels need no graph. Union-find is needed only when the question asks for groups, because two old records can become linked by a later one.

**Why it is optimal:** Take an input with $n \ge 2$ records in which all identifier values are present and distinct, so every label is `"new"`. Suppose that a correct algorithm skips one value. An adversary can set that value equal to the same attribute of another record. The later of the two is now a duplicate, but the algorithm saw nothing different and gives the old answer. So a correct algorithm must read all $nk$ values, and the single pass matches this bound in expected time.

**Complexity:** The base solution takes $O(nk)$ expected time and $O(nk)$ space, when hashing one value counts as one step. With long strings, the time is linear in the total number of characters. Grouping adds at most $nk$ union operations. Union by size with path halving makes each one $O(\alpha(n))$ amortized, where $\alpha$ is the inverse Ackermann function and is below 5 for practical sizes.

**Variants:**
1. **Only registered records count:** Add the values to the set only when the label is `"new"`. The time is the same. The result now depends more on order, and two linked people can both stay `"new"`.
2. **Which record did it hit:** Store the first holder of each value and take the minimum over the hits. `label_records` is built on this function.
3. **Group the accounts:** Treat records as nodes. When a value already has a holder, join the current record with that holder. One link per value is enough, because all records with that value are linked to the same holder.
4. **Labels after the whole list is known:** The smallest index in each group is `"new"`, and the rest are duplicates.
5. **Merge the accounts:** Walk each group in index order and collect distinct values. A dictionary with `None` values works as an ordered set.
6. **Records arrive one at a time:** Keep the holder dictionary and the union-find between calls. Store the smallest index at each root, because union by size may pick a root that is not the smallest.
7. **Messy input:** Clean the values before the lookup. The phone rule accepts only ASCII digits, because `str.isdigit` also accepts other digit characters. It rejects letters, since "555 x12" would otherwise become a different real number.

The three labeling rules are nested. Every duplicate under the registered-only rule is a duplicate under the base rule, because the base rule compares against more records. Every base duplicate is a duplicate under the final rule, because it is linked to an earlier record and so is not first in its group. The random test checks this.

**Follow-ups:**
1. **Shared family phone:** One shared value is weak evidence, and chains make the error spread. I would treat verified email or a government id as strong and phone as weak. A weak match alone would go to a review queue or ask the user to confirm. I would also flag any value held by an unusual number of accounts, such as a front desk phone, and stop using it for linking. I would measure precision on hand-labeled pairs, because a wrong merge exposes one person's data to another.
2. **Two servers at once:** A check followed by an insert has a race. I would keep an identifier table with a unique constraint on `(attribute, value)` and insert the values inside the registration transaction. The database lets one transaction win, and the other sees the conflict and becomes a duplicate. Inserting the values in sorted order lowers the risk of deadlock, and a retry handles the rest.
3. **Billions of records:** For base labels, emit one row per `(attribute, value)` with the record index, and partition by that key. Inside each key, every row except the one with the smallest index is a hit. A second shuffle by record combines the hits. Grouping needs connected components, for example by passing the smallest known index along links until nothing changes. The number of rounds of that simple method grows with the longest shortest path, so long chains need a faster method such as large-star and small-star. Very common values cause skew, so I would link each row to the smallest index and avoid all pairs.
4. **Undo a merge:** Plain union-find cannot delete a link. I would keep the raw records and the reason for each link, and treat groups as derived data. After a change, I recompute the affected group from its current records. I also look up each new value, because it can link the record to a second group. The cost is linear in the size of the groups involved. An audit log of merges also supports a manual split.
5. **Home and work phone:** Use a kind in the key instead of the attribute name. Both attributes map to the kind `phone`, so their values share one space. A record whose two phones are equal must not collide with itself, so all lookups happen before any insert.

**Pitfalls:**
- Inserting a value before all lookups are done can make a record collide with itself once two attributes share a key space.
- Treating `None` or an empty string as a value links all incomplete records into one group.
- Leaving the attribute out of the key lets an email match a phone.
- Using union-find for the base labels and then calling only group heads `"new"` gives the final rule. It turns record 1 of Example 2 into a duplicate.
- Recursive depth-first search fails on a long chain, because the default recursion limit of Python is 1000.
- Labels from `group_of` must use the smallest index and not the raw root.

**How to say it in the interview:**
1. "First I want to fix the collision rule. One shared email or phone is enough, missing values never match, and I need to know whether duplicates add their values."
2. "Comparing all pairs is quadratic. I will keep that version as a test oracle."
3. "Each record only asks if its values were seen before, so one dictionary keyed by attribute and value gives a single pass."
4. "I will code it, then test a chain through a duplicate, missing values, and equal strings in different attributes."
5. "If you want merged accounts, I add union-find, because a later record can link two accounts that both looked new."
6. "In production I would worry most about wrong merges and about races, so I would use strong identifiers and a unique constraint."

**Note on the source:** The source gave only a cut-off summary, so there was no example to check. The labels follow the direct reading in Assumption 1.
