# h027: Solution

**Clarifying questions:**
1. Is a field with start 5 and duration 10 still valid at 15? I assume that it is not.
2. What does a read without a time return for a field that has a window? I assume the stored value.
3. Does an object still exist after its last field is removed? I assume that it does not.
4. What are the order and the format of a scan? I assume `(field, value)` tuples ordered by field.
5. Does a write for a later time replace the current value now? I assume that it does, because a field holds one value.

**Brute force:** Keep one flat list of rows `(object_id, field, value, window)` and search all of it in every call. With $N$ stored fields, each read, write and delete costs $O(N)$. The test file uses this version as the reference.

**Optimal approach:** The key insight is that a window is only two numbers stored next to the value. A field does not need a timer, because any call can compare its own timestamp with those numbers.

1. **Storage:** A dictionary maps each object id to a dictionary of its fields. A record holds the value, an optional start and an optional end. I compute the end once, as `start_time + duration`.
2. **Mixed records:** A write without times leaves both bounds empty, and that means "valid at every time". So all stages share one record type, and stage 1 needs no special case.
3. **Two linked checks:** `expired_at(t)` is true when an end exists and `end <= t`. `valid_at(t)` is true when the field has started and `expired_at(t)` is false. The end rule is written in one place only.
4. **Cleanup:** `remove_expired` uses `expired_at` and not the opposite of `valid_at`. A field that has not started is not valid, but it is also not expired, so it must stay.
5. **Empty objects:** Every path that removes a field also removes an object that became empty.

**Why it is optimal:** The claim covers the single-field calls and the order of a scan.
- `set_value`, `get_value` and `delete_value` take expected $O(1)$ time besides reading the strings, and any call needs at least constant time.
- Suppose $r$ fields were inserted in any order, and a scan with an empty prefix returns them sorted. The inserts and the scan together have sorted $r$ names, so they need $\Omega(r \log r)$ comparisons in the worst case when names can only be compared. This solution pays that cost inside the scan.
- I do not claim that the full pass in `remove_expired` or `list_valid` is optimal. Follow-up 2 gives a faster cleanup.

**Complexity:** Let $F$ be the number of fields of one object, $N$ the number of stored fields in all objects and $r$ the number of results. String lengths count as constant.

| Operation | Time |
|---|---|
| `set_value`, `get_value`, `delete_value` | $O(1)$ expected |
| `delete_object` | $O(1)$ expected to unlink it, plus $O(F)$ for Python to free its fields |
| `scan_by_prefix` | $O(F + r \log r)$ |
| `remove_expired` | $O(N)$ |
| `list_valid` | $O(N + r \log r)$ |

The store uses $O(N)$ space. Expired fields count toward $N$ until a cleanup or a delete removes them.

**Variants:** The source shows none. If the tests want text such as `city(Rome)`, sort by field first and build the text last. Sorting the finished strings can change the order when one name is the start of another. For example, `a(1)` sorts after `a!(1)`, although `a` sorts before `a!`.

**Follow-ups:**
1. **End time still valid:** I change `end <= time` to `end < time` in `expired_at`. Every timed read, the listing and the cleanup follow, because they all use that check. My boundary tests must change too.
2. **Frequent cleanup:** I keep a min-heap of `(end, object_id, field)` and add one entry for each write that has an end. A cleanup pops entries while `end <= timestamp`. Before it deletes a field, it checks that the stored record still has the same end, because the field may have been overwritten or deleted. An overwrite with the same end leaves two entries, and the second one finds nothing to delete. With $k$ popped entries and a heap of size $H$, a cleanup costs $O((k + 1) \log H)$. Old entries stay in the heap until their end time comes.
3. **Large object with many scans:** I keep the field names of each object in sorted order. Binary search finds the first name that is not below the prefix, and the matches follow it in one block. A balanced tree gives $O(\log F + r)$ for a scan, plus the matching names that are not valid at the time. A new field then costs $O(\log F)$. A sorted Python list is simpler, but an insertion shifts up to $F$ entries.
4. **Scheduled value:** Each field holds a list of windows sorted by start. If windows may not overlap, a read uses binary search for the last start at or before the time, and then checks its end. If they may overlap, I must agree on a rule first, such as "the latest write wins". `delete_value` must also say whether it removes one window or all of them.
5. **Old times after a cleanup:** The cleanup moves expired records to an archive and does not drop them, and queries about the past read both places. This answers what the windows said. If the question is what the store held at that moment, I also need the time of each write and delete, so I would keep a log for each field.
6. **Many threads:** One lock around each public method is correct and simple. For more parallel work, I split the object ids into groups with one lock each. `remove_expired` can then lock one group at a time, because each removal stands alone. `list_valid` must hold all locks, taken in a fixed order, if it has to show one consistent state.

**Pitfalls:**
- A cleanup that removes everything "not valid" also deletes fields that have not started.
- `if start_time:` treats a start of 0 as missing. Compare with `None`.
- `if not value` treats an empty string as missing. Compare the record with `None`.
- A plain write over a timed field must also clear the old window.
- Python raises an error when a dictionary changes size during a loop over it. Collect the names first.
- A prefix check that compares characters by index can run past the end of a short name. `startswith` handles this.
- `setdefault` before the argument checks would leave an empty object behind after a rejected write.

**How to say it in the interview:** The online assessment has no interviewer, so this talk track suits a later review or a live version of the problem.
1. "I will fix the window rule first. A field is valid from its start up to, but not at, its start plus its duration."
2. "I store a dictionary of dictionaries. Each record has the value and two optional bounds, so plain and timed fields share one shape."
3. "The prefix scan filters the fields of one object and sorts the matches. That is linear in the fields of the object plus the sort."
4. "One check says expired, and the valid check builds on it. Cleanup uses expired, so a field for the future survives."
5. "I test the exact start, the last valid moment and the exact end. I also test a start of 0 and a plain write over a timed one, and I run the earlier tests again after each change to the record."
6. "If cleanup becomes frequent, I add a heap ordered by end time and skip entries that no longer match the store."
