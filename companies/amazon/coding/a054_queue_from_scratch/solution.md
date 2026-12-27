# a054: solution

**Clarifying questions:**

- Does the ban on native structures cover a temporary helper inside a deletion method, or only the storage of the queue?
- Should `delete(x)` remove the first match or every match? What should it return when nothing matches?
- Should `removeAllDuplicates()` keep one copy of each value, or remove every copy of a repeated value? If one copy stays, which one?
- What should `dequeue()` do on an empty queue? I raise an error, because `None` can be a stored value.
- Is there a time target for the deletion methods? The report gives none.
- Can the values be hashed or sorted, or can I only test them for equality?

**Brute force:** Keep linked nodes with a pointer to the front only. `dequeue` is $O(1)$, but `enqueue` must walk to the back, so it costs $O(n)$. Another simple idea is a fixed block of memory that shifts every value left on each `dequeue`, and that also costs $O(n)$.

**Optimal approach:** Keep one pointer to the front node (`head`) and one to the back node (`tail`). Each node holds a value and a `next` pointer to the node behind it.

The key insight is the direction of the links. `dequeue` needs the node behind the front, and `head.next` gives it in one step. `enqueue` needs only the back node, and `tail` gives it in one step. No operation of the base queue needs the node before the tail, so single links are enough.

- `enqueue` makes a node and links it after `tail`. If the queue was empty, the node also becomes `head`. Then `tail` moves to the new node.
- `dequeue` moves `head` to `head.next`. If that was the last node, `tail` must become `None` too.

One rule must hold after every call. Either both pointers are `None`, or `tail` is the last node reachable from `head`.

All removals go through one helper, `_unlink(previous, node)`. It repairs `head`, `tail` and the size in one place, so `dequeue` and all four deletion methods share the same tested pointer code.

**Trace of the important states:** Start empty and call `enqueue(1)`, so both pointers name node 1. Call `dequeue()`, so `head` becomes `None` and `tail` becomes `None`. Call `enqueue(3)`, so both pointers name node 3. If `dequeue` had left `tail` on the old node, the value 3 would be linked behind a dead node and lost.

**Why it is optimal:** Every call must do at least a constant amount of work, so $O(1)$ for `enqueue` and `dequeue` cannot be improved beyond constant factors. The queue must be able to return all $n$ stored values, so it needs room for $n$ of them.

`delete(x)` needs $n$ comparisons in the worst case if equality tests are the only tool. Suppose that $x$ matches nothing and some stored value was never compared with $x$. That value could have been equal to $x$, and the method would have seen no difference.

Duplicate removal needs $n(n-1)/2$ comparisons in the worst case under the same limit. Take $n$ distinct values, and suppose that two of them were never compared directly. Making those two equal keeps every answer that the method saw, because all of those answers were "not equal". The correct output would change, so the method would be wrong on one of the two inputs. The nested scan uses exactly $n(n-1)/2$ comparisons on distinct values, so it meets this bound.

**Complexity:** Let $n$ be the number of stored values and $d$ the number of distinct ones.

| Method | Time | Extra space |
|---|---|---|
| `enqueue`, `dequeue`, `peek`, `is_empty`, `len` | $O(1)$ | $O(1)$ |
| `delete`, `delete_all` | $O(n)$ | $O(1)$ |
| `remove_all_duplicates`, `remove_repeated_values` | $O(nd)$, at most $O(n^2)$ | $O(1)$ |
| The same two methods in `ContainerAssistedQueue` | $O(n)$ expected | $O(n)$ |

The nested scan costs $O(nd)$ because each outer step removes all later copies of its value. So there is one outer step for each distinct value. The nodes themselves take $O(n)$ space. These times count one comparison, one hash and one node allocation as $O(1)$ each.

**Variants:**

1. **First match or every match:** Both versions walk with a `previous` pointer. `delete` stops at the first match. `delete_all` keeps walking, and `previous` does not move after a removal. That detail makes two matches in a row work.
2. **Keep one copy or keep none:** For each node, scan the nodes behind it and unlink every equal value. To keep one copy, move on. To keep none, also unlink the node itself if the scan removed anything. No earlier copy can exist at that point, because an earlier copy would have removed this node already.
3. **Helpers allowed:** Walk once with a set of the values seen so far, and unlink a node when its value is already in the set. To keep none, count the values in a dictionary first and unlink during a second walk. The code checks that every value is hashable before it unlinks anything, so an error leaves the queue unchanged.

**Follow-ups:**

1. **Add delete(x):** Ask about first match or all matches, then write the walk with `previous`. Say aloud the three cases to check. A match at the front moves `head`, a match at the back moves `tail` to `previous`, and a match that is the only node clears both.
2. **Add removeAllDuplicates():** Ask whether one copy stays and whether a helper set is allowed. With no helper, use the nested scan with $O(1)$ extra space. With a set, use one walk in expected $O(n)$ time.
3. **Faster without native containers:** Equality alone cannot do better than $n(n-1)/2$ comparisons in the worst case, as shown above. More knowledge about the values helps. If they can be ordered, give each node its position and run a merge sort on the links by value and then by position. Drop the equal neighbors and sort by position again. That takes $O(n \log n)$ time. If they can be hashed, write a small hash table by hand from nodes. That table needs an array of buckets, so ask whether a raw fixed-size array is allowed.
4. **Frequent delete(x):** Use doubly linked nodes and a map from each value to its nodes. The nodes of one value form their own small queue. The first match is then found in expected $O(1)$ time, and the double links remove it in $O(1)$. `dequeue` and `enqueue` must also update the map. The cost is more memory per value and more pointers to keep correct. Another choice is to mark a node as deleted and skip it in `dequeue`. This still needs the map to find the node, but single links are enough. Marked nodes keep their memory until they reach the front, and `dequeue` becomes amortized $O(1)$.
5. **Many threads:** Put one lock around each public method first, because it is easy to get right. A blocking `dequeue` can wait on a condition variable until a value arrives. A design with one lock for the front and one for the back lets a producer and a consumer work together. It needs a dummy node so that the two ends never share a node, and the delete methods must take both locks. Both ends change the stored size, so the size needs an atomic counter or its own lock.
6. **Growing array:** A circular buffer has better memory locality and no pointer per value. Its `enqueue` is amortized $O(1)$, because a resize copies all values. Linked nodes avoid that copy, so no single call has a long pause from resizing. Deleting from the middle of the buffer shifts values. In practice I would choose the buffer for speed, but this question bans arrays.

**Pitfalls:**

- `tail` is left on the old node after the last value leaves. The next `enqueue` is then lost.
- `tail` is not repaired when a deletion removes the last node.
- `previous` moves onto a node that was just removed, so a run of equal values is only partly deleted.
- `node.next` is read after the helper has cleared it. The code saves `following` first.
- `dequeue()` returns `None` for an empty queue, which hides a stored `None`.
- A set is used in the duplicate method without asking, even though native structures are banned.
- A Python set matches by identity before equality. One NaN object stored twice then looks like a duplicate, while `==` says that it is not. The code adds a self-comparison so that both classes agree.
- A recursive walk fails on a long queue, because Python's default recursion limit is 1000. All of the walks here use loops.

**How to say it in the interview:**

1. "I will use linked nodes with a pointer to the front and a pointer to the back. An empty `dequeue` raises an error. Is that fine?"
2. "The links point from front to back. Removing at the front and adding at the back each change a constant number of pointers, so both are $O(1)$."
3. Write `enqueue`, `dequeue` and the shared unlink helper. Then trace the empty queue, one value, and an `enqueue` after the queue has been emptied.
4. "Before I write `delete(x)`, do you want the first match or all matches? For duplicates, should one copy stay, and may I use a set as a helper?"
5. Write the agreed version. Trace a removal at the front, in the middle and at the back, and then two equal values in a row.
6. "Deletion is $O(n)$. Duplicate removal is $O(n^2)$ with no extra space, or expected $O(n)$ with a set. If deletions were frequent, I would add double links and an index from values to nodes."
