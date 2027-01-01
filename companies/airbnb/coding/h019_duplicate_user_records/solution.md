# h019 solution: Account merge and duplicate user records

**Clarifying questions:**
- Which attributes identify a person? The rule as stated counts every attribute, and then two people who share a name or a region collide. I would ask for the list of identifiers.
- Does a duplicate add its own values to the owned set? The reported rule says no.
- Is the data uniform, or can an attribute be missing? I assume that missing values never match.
- Does the letter case of an email matter, and do spaces in a phone matter?
- Do you want only the duplicate indices, or also the merged accounts?

**Brute force:** Compare each record with every earlier registered record on each attribute. With $n$ records and $k$ attributes per record this takes $O(n^2 k)$ string comparisons and $O(n)$ extra space for the owners. It is a good oracle for tests, and it is too slow for $10^5$ records.

**Optimal approach:** The key insight is that a record does not need to look at earlier records. It only needs to know whether each of its values is owned. Keep a dictionary from `(attribute, value)` to the record that owns it. For each record, look up all of its values first. The record is a duplicate if any lookup hits. Only a record with no hit adds its values to the dictionary. The attribute is part of the key, so the phone "77" does not collide with the email "77".

The loop runs over the attributes of the record, or over the identifier list, and no attribute name appears in the code. This answers the reported follow-up with no change, and the interviewer looks for it. A set of values per attribute works as well, and the stored owner also answers variant 3.

The base answer needs no graph. Union-find is needed only when the question asks for groups, because two old records can become linked by a later one.

**Why it is optimal:** Take an input with $n \ge 2$ records in which all counted values are present and distinct, so the answer is empty. Suppose that a correct algorithm skips one value. An adversary can set that value equal to the same attribute of another record. The later of the two is now a duplicate, but the algorithm saw nothing different and gives the old answer. So a correct algorithm must read all $nk$ values, and the single pass matches this bound in expected time.

**Complexity:** The base solution takes $O(nk)$ expected time and $O(nk)$ space, when hashing one value counts as one step. The source writes the cost as the record count plus the attribute count. That is right only when the second number counts every stored value, which is $nk$ here. I would say this aloud. With long strings, the time is linear in the total number of characters. Grouping adds at most $nk$ union operations. Union by size with path halving makes each one $O(\alpha(n))$ amortized, where $\alpha$ is the inverse Ackermann function and is below 5 for practical sizes. So grouping takes $O(nk\,\alpha(n))$ expected time. Merged profiles also read every attribute, including those that do not count.

**Variants:**
1. **More attributes (reported):** Pass the identifier list from the schema, or `None` for all attributes. I would say aloud that a region is not an identifier, because Example 3 flags an unrelated person when it counts.
2. **Merge linked records (reported):** One design makes each distinct `(attribute, value)` a node and joins all nodes of one record. Records whose values land in one component are the same user. This code makes each record a node and joins it with the first record that held the value. The groups are the same, because a shared value links the same records in both designs. Record nodes have one advantage, since a record with no usable value still has a node and forms its own group. One link per value is enough, because all records with that value are linked to the same holder.
3. **Who owns the value:** Store the owner index in the dictionary and take the minimum over the hits. `find_duplicates` is built on this function.
4. **Duplicates also count:** Add the values of every record, and keep the first holder of each value. The time is the same. The answer changes only for a record that shares no value with a registered record and shares one with a duplicate.
5. **Labels after the whole list is known:** The smallest index in each group is `"new"`, and the rest are duplicates.
6. **Merge the accounts:** Walk each group in index order and collect distinct values. A dictionary with `None` values works as an ordered set.
7. **Records arrive one at a time:** Keep the holder dictionary and the union-find between calls. Store the smallest index at each root, because union by size may pick a root that is not the smallest.
8. **Messy input:** Clean the values before the lookup. The phone rule accepts only ASCII digits, because `str.isdigit` also accepts other digit characters. It rejects letters, since "555 x12" would otherwise become a different real number.

The three rules are nested. Every base duplicate is a duplicate under variant 4, because variant 4 compares against more records. Every duplicate under variant 4 is a duplicate under variant 5, because it is linked to an earlier record and so is not first in its group. The random test checks this.

**Follow-ups:**
1. **Shared family phone:** One shared value is weak evidence, and chains make the error spread. I would treat verified email or a government id as strong and phone as weak. A weak match alone would go to a review queue or ask the user to confirm. I would also flag any value held by an unusual number of accounts, such as a front desk phone, and stop using it for linking. I would measure precision on hand-labeled pairs, because a wrong merge exposes one person's data to another.
2. **Two servers at once:** A check followed by an insert has a race. I would keep an identifier table with a unique constraint on `(attribute, value)` and insert the values inside the registration transaction. The database lets one transaction win, and the other sees the conflict, rolls back and becomes a duplicate. Inserting the values in sorted order lowers the risk of deadlock, and a retry handles the rest.
3. **Billions of records:** The base rule is sequential, because whether a record owns its values depends on the records before it. Variant 4 is easier to spread out. Emit one row per `(attribute, value)` with the record index, and partition by that key. Inside each key, every row except the one with the smallest index is a hit, and a second shuffle by record combines the hits. Grouping needs connected components, for example by passing the smallest known index along links until nothing changes. The number of rounds of that simple method grows with the longest shortest path, so long chains need a faster method such as large-star and small-star. Very common values cause skew, so I would link each row to the smallest index and avoid all pairs. I would ask whether the business needs the sequential rule at all at this size.
4. **Undo a merge:** Plain union-find cannot delete a link. I would keep the raw records and the reason for each link, and treat groups as derived data. After a change, I recompute the affected group from its current records. I also look up each new value, because it can link the record to a second group. The cost is linear in the size of the groups involved. An audit log of merges also supports a manual split.
5. **Home and work phone:** Use a kind in the key instead of the attribute name. Both attributes map to the kind `phone`, so their values share one space. A record whose two phones are equal must not collide with itself, so all lookups happen before any insert.

**Pitfalls:**
- Registering the values of a duplicate gives variant 4. With email and phone, it adds record 3 of Example 2 to the answer.
- Writing `email` and `phone` into the loop fails the reported follow-up.
- Inserting a value before all lookups are done can make a record collide with itself once two attributes share a key space. It can also leave part of a duplicate registered.
- Treating `None` or an empty string as a value links all incomplete records.
- Leaving the attribute out of the key lets an email match a phone.
- Using union-find for the base answer and keeping only group heads gives variant 5.
- Recursive depth-first search fails on a long chain, because the default recursion limit of Python is 1000.
- Labels from `group_of` must use the smallest index and not the raw root.

**How to say it in the interview:**
1. "First I want to fix the rule. One shared value is enough, missing values never match, and a duplicate does not own anything. Which attributes identify a person?"
2. "Comparing all pairs is quadratic. I will keep that version as a test oracle."
3. "Each record only asks if its values are owned, so one dictionary keyed by attribute and value gives a single pass."
4. "I loop over the attributes of the schema, so a new attribute such as an SSN needs no code change."
5. "With N records and A attributes, this is O(N times A) expected time and space."
6. "If you want merged accounts, I add union-find, because a later record can link two accounts that both looked new."
7. "In production I would worry most about wrong merges and about races, so I would use strong identifiers and a unique constraint."

**Practice target:** The source suggests 10 minutes for the single pass. Write the merge variant separately, so that you can switch to it when the interviewer asks.
