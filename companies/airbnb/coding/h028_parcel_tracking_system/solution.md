# h028: Solution

The source example passes as written. The source shows the full interface for level 1 only, so levels 2 to 4 follow the choices in the Assumptions section of the question.

**Clarifying questions:**
1. Does "number of recorded events" mean the sum of the counts or the number of event types? I use the sum and keep the other one as an option.
2. How are ties in the ranking broken? I use the smaller id, so that the output is always the same.
3. Does undo work on one parcel or on the whole system, and how many steps can it go back? I take one parcel and any number of steps.
4. What happens when undo would bring back a courier who has signed out? I leave the parcel without a courier.
5. Is a sign-out itself a change that can be undone? I say no in the base version and yes in the global variant.
6. Can a count be zero or negative? I reject both, and I would check what the given tests expect.

**Brute force:** Keep one flat list of all events and one flat list of all courier changes. Every lookup scans the events. The current courier of a parcel is its latest entry in the change list. With $E$ events and $H$ courier changes, a lookup costs $O(E)$ or $O(H)$, and a ranking costs $O(PE)$ for $P$ parcels. The assessment grades on passed tests, so this can be good enough there. The test file uses this version as its reference.

**Optimal approach:** Give each parcel one record that holds everything about it. The record has the totals, the sum of the totals, the courier shares, the current courier and a stack of earlier couriers. Deleting the record then removes all of that data at once.

1. **Counts:** A dictionary maps a parcel id to its record, and the record maps an event type to its total. Removing the last event type deletes the record.
2. **Ranking:** The sum of the totals is updated with every event, so a ranking reads one number for each parcel. `heapq.nsmallest` picks the best `limit` entries by the key `(-score, parcel_id)`.
3. **Couriers:** The link is stored in both directions. The parcel knows its courier, and the courier has a set of parcel ids. Only `_set_courier` changes the link, so the two sides cannot disagree.
4. **Courier events:** The method checks the courier, adds to the share, and then calls `record_event`. Level 1 behavior is reused and not copied.
5. **Undo:** Each successful assignment pushes the previous courier onto the parcel's stack, and `None` stands for nobody. Undo pops one entry and restores it.
6. **Sign-out:** Remove the courier from the set of signed-in couriers and release the parcels that the courier holds now.

The key insight is about step 6. The signed-out courier can still be deep inside the stacks of many other parcels. Searching all stacks at sign-out would be slow and easy to get wrong. The code leaves them alone, and undo asks at the last moment whether the restored courier is signed in.

**Why it is optimal:** `sign_out` returns $k$ ids, so any solution needs $\Omega(k)$ time to write them. Ours needs $O(k \log k)$ because the ids are sorted. The count, assignment and undo methods take expected $O(1)$ time, and no method can beat a constant. The ranking is not optimal for very frequent queries, and follow-up 1 gives a faster structure. I do not claim a lower bound for it.

**Complexity:** Let $P$ be the number of parcels, $k$ the size of the limit or of the output, and $C$ the number of couriers with a share of one event type. Ids count as constant size, and dictionary costs are expected costs.

| Operation | Time |
|---|---|
| `record_event`, `get_event_count`, `record_courier_event`, `get_courier_event_count` | $O(1)$ |
| `remove_event` | $O(1)$, plus $O(C)$ to free the shares |
| `top_parcels` | $O(P \log k)$, and never more than $O(P \log P)$ |
| `assign_courier`, `get_courier`, `undo_courier_change` | $O(1)$ |
| `get_courier_parcels`, `sign_out` | $O(k \log k)$ |

When a removal deletes the parcel, freeing its undo stack also takes time in the length of the stack. The space is linear in the number of stored totals, shares, signed-in couriers and assignments that can still be undone.

**Variants:**
- **Ranking by event types:** The score is the length of the totals dictionary. Everything else stays the same.
- **One undo order for the whole system:** `GlobalUndoTracker` keeps one journal. An entry holds the kind of change, the courier before the change and the changed parcels. An assignment has one parcel. A sign-out has every parcel that it released, so one undo gives them all back.
  - Undo runs strictly backwards. When an entry is popped, every later change is already undone, so the restored courier is signed in again and no check is needed.
  - Deleted parcels are the difficult part. The journal stores the record object, and undo tests with `is` whether that same object is still in the tracker. A test on the id alone would change a new parcel that uses an old id.
  - An assignment of a deleted parcel is skipped. A sign-out always counts, because signing the courier in is a visible change. Each entry is popped once, so skipping costs amortized $O(1)$ per change.

**Follow-ups:**
1. **Frequent ranking:** Keep the parcels in an ordered set with the key `(-total, parcel_id)`. Each event removes the old key and inserts the new one in $O(\log P)$. A ranking then reads the first $k$ keys in $O(\log P + k)$. This pays off only when rankings are frequent, because every event becomes slower.
2. **Redo:** Add a second stack for each parcel. Undo pushes the courier it replaced onto that stack, and redo moves the entry back. A new assignment clears the redo stack. Redo needs the same check for signed-out couriers.
3. **Undo of courier events:** The history must hold typed entries, for example an assignment or an event with its type and count. Undo of an event subtracts its count from the total and the share. We must decide what happens when the total reaches zero, or when someone removed that event type in between. I would drop the entries of a removed event type.
4. **Bounded history:** Use a double-ended queue with a maximum length for each parcel, so the oldest step disappears first. The method then promises only the last $m$ steps. The rule must be in the interface, because users notice when undo stops early.
5. **Limit on parcels per courier:** Check the size of the courier's set in `assign_courier` before anything changes. Undo can break the limit too, because the earlier courier may have taken other parcels since. I would refuse that undo and keep the history entry, so that it can be tried again later. The interviewer should confirm this choice.
6. **Threads:** One lock around each public method is correct and simple. Locks for each parcel are harder, because a sign-out touches many parcels and the courier's set. If the lock becomes a bottleneck, I would split the parcels by id and take the locks in a fixed order.
7. **Restart:** Append every successful change to a log on disk before answering, and rebuild the state by replaying it. A snapshot from time to time keeps the replay short. In a database, I would use one table for totals, one for shares and one for assignments with a sequence number. The undo and the sign-out each run in one transaction.

**Pitfalls:**
- `if not total` is the wrong test for a missing value. Compare with `None`, so that the code still works if zero counts become legal.
- Creating the parcel during a lookup, for example through a `defaultdict`, makes an empty parcel appear in the ranking.
- Forgetting to delete the empty parcel leaves its courier and history behind for the next parcel with the same id.
- `sign_out` must not release a parcel that was reassigned before. The set of the old courier has to be updated at every reassignment. The source names a sign-out after a reassignment in its preparation advice.
- Undo can bring back a courier who has signed out. Check the sign-in state at the moment of the undo.
- Changing the courier's set while looping over it raises an error in Python. The code loops over a sorted copy.
- An assignment to the same courier must not add an undo step, or the next undo seems to do nothing.
- Sorting with `reverse=True` on `(score, id)` also reverses the ids. The key needs the negative score.

**How to say it in the interview:**
1. "Level 1 is a dictionary of parcels, and each parcel has a dictionary of totals. I will test repeated removal and the deletion of an empty parcel first."
2. "I put everything about a parcel into one record, because later levels add a courier and a history, and deletion must clear all of it."
3. "For the ranking I keep a running sum in the record and select by negative score, then id. Can you confirm the tie-break and what counts as an event?"
4. "The courier link goes both ways, so only one helper may change it. Courier events check the courier and then call the level 1 method."
5. "Undo is a stack of earlier couriers for each parcel. At sign-out I release the current parcels only, and undo checks whether the old courier is still signed in."
6. "My tests for level 4 are a sign-out after a reassignment, two undos in a row, and a parcel that is deleted and created again."
