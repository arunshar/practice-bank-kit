# h032 solution: Boxes, keys and candies

**Clarifying questions:**
- Which boxes are open at the start, and do I start with one box or several?
- Does a key open its box from anywhere, or must I find the box first?
- Does each key open exactly one box, and can I use a key again?
- Can the same box appear in two places, or can boxes contain each other in a cycle?
- Can a key refer to a box that does not exist? I raise an error for that case.
- Do you want only the total, or also the list of boxes that stayed locked?

**Brute force:** Scan all boxes again and again. In each pass, open every box that has been found and is open or has a held key. Stop when a full pass opens nothing. Let $n$ be the number of boxes and $m$ the total number of listed keys and children. Each pass costs $O(n)$ plus the contents of the boxes it opens. There can be $n + 1$ passes, so the time is $O(n^2 + m)$. The tests use this method as the reference.

**Optimal approach:** A locked box needs two events before it opens. You must find the box, and you must collect its key. The events can come in either order. The key insight is that whichever event comes second should trigger the opening, so no list ever needs to be scanned again.

The code keeps four pieces of state in the explorer:
- `found_keys` holds the ids of the collected keys.
- `seen_but_locked` holds the boxes that were found without a key.
- `scheduled` holds every box that has entered the queue, so each box enters once.
- `queue` holds the boxes that are ready to open.

When we find a box, we schedule it if it is open or its key is in `found_keys`. Otherwise we put it in `seen_but_locked`. When we collect a key, we schedule its box if the box is in `seen_but_locked`. Each box therefore moves one way, from not found to locked to scheduled, and an open box skips the locked state.

The source says that the object design counts for more than the algorithm. Spend the first few minutes on the `Box` class and on the open and locked states, and then write the search.

The object design has two parts. `Box` is an immutable record of what a box contains. The explorer owns everything that changes. The boxes refer to each other by id, which makes cycles and shared children easy to represent. `Box.is_open` means "open at the start", and the explorer never changes it.

**Why it is optimal:**
- The total is correct because opening a box never removes an option. Keys are kept, and found boxes stay found. Take any valid sequence of openings. By induction, each box in it also becomes openable in our run, because the boxes that supplied it and its key were opened too. Our run therefore opens every box that any sequence can open. Candy counts are not negative, so this gives the largest total.
- The time is linear, and a correct method must read the contents of every box that it can open. If it skipped one listed key, that key could be the one that opens a locked box with more candies. The same argument holds for a listed child. The work is therefore at least proportional to the contents of the opened boxes in the worst case. When all boxes can be opened, that is $\Omega(n + m)$.

**Complexity:** The time is $O(n + m)$ on average, because each set or dictionary operation takes $O(1)$ on average. The report also sorts the locked ids, which adds $O(L \log L)$ for $L$ boxes that stayed locked. `max_candies` calls `explore`, so it pays this small cost too, and it could skip the sort. The space is $O(n + m)$ for the box index and the copied contents.

**Variants:**
1. **Full report:** The explorer already knows the opening order and the contents of `seen_but_locked`, so `explore` only returns them.
2. **Keys that work from anywhere:** Collecting a key schedules its box at once. A box without a held key still has to be found and be open. This is one flag in the explorer.
3. **Array input:** The function builds `Box` objects from the arrays and calls the same code. It relies on the id check to reject negative indices, which a Python list would silently accept.

**Follow-ups:** These answers match the numbers in question.md.
1. **Order:** Opening a box only adds keys and boxes. An available box stays available, so any order reaches the same final set. A stack would give the same total as the queue.
2. **Own key and cycles:** A locked box that holds its own key stays locked unless another copy of the key exists. Two locked boxes that hold each other's keys also stay locked. A containment cycle ends safely because each box is scheduled once.
3. **Locked boxes:** The boxes left in `seen_but_locked` at the end are the answer. Boxes that were never found are all the others that were not opened.
4. **One key for many boxes:** I give each lock a `lock_id`, and I keep a map from `lock_id` to the found locked boxes. A new key releases the whole group. Each box leaves the map once, so the time stays linear.
5. **New boxes during the run:** The explorer already works on events. I would make "box found" and "key collected" public methods, and drain the queue after each call. A key for a box that arrives later waits in `found_keys`. I would also move the check for unknown ids from the start to the moment a box arrives.
6. **Keys that break after one use:** Nothing changes while each key fits one box, because a box needs to be opened only once. If one key fits several boxes, then the choice matters and the order argument fails. The simple method is no longer correct, and I would search over the choices for small inputs.

**Pitfalls:**
- The code forgets a box that was seen while locked, so a later key does not open it.
- The code opens a box as soon as its key is found, although the box itself was never found.
- The code counts a box twice because two boxes list it or because its key appears twice.
- The code scans all locked boxes for every new key. The result is correct, but the time can grow to $O(n^2)$ or more.
- The search state is stored on `Box`, so a second exploration gives a wrong answer.
- A recursive search fails on deep nesting, because Python's default recursion limit is 1000.

**How to say it in the interview:**
1. "I will first confirm which boxes start open, and whether I must find a box before its key helps."
2. "I will model a `Box` with candies, keys, children and an open flag. It will not know about the search."
3. "A locked box needs two events, finding it and getting its key. I will act on whichever comes second."
4. "I keep a queue of boxes that are ready, a set of found keys, and a set of boxes that I saw locked."
5. "Each box, key and child is handled a constant number of times, so the time is linear in the input."
6. "I will test a key that arrives late, a key that arrives early, a box with its own key, and a cycle."
