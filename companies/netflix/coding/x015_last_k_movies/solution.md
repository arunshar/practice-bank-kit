# x015: Group users by their last k movies (solution)

**Clarifying questions:**

- Does "same set" ignore repeat views, or must the counts match too? I take the set literally, and variant 1 covers counts.
- Does a rewatch use up one of the `k` places? I say yes, and variant 2 covers the other reading.
- What happens to a user with fewer than `k` movies? I compare the full history.
- Which order should the groups have? I use the first appearance in the input, which agrees with the example.
- Can a user id appear in two rows? I treat that as invalid input and raise `ValueError`.

**Brute force:** Build the window set of each user, and compare it with one member of every group found so far. With $n$ users this makes up to $n(n-1)/2$ set comparisons of up to $k$ items each. The expected time is $O(n^2 k)$ in the worst case, when no two users match.

**Optimal approach:** Users belong together exactly when their window sets are equal. An order-free, hashable form of the window can therefore be the key of a hash map.

1. Slice the last `k` movies with `row[max(1, len(row) - k):]`. The `max` keeps the slice away from the user id at index 0.
2. Turn the slice into a `frozenset`. Two frozensets are equal, and have equal hashes, when they hold the same items in any order.
3. Append the user id to the list stored under that key.
4. Sort each list and return it as a tuple. A Python dictionary keeps insertion order, so the groups come out by first member.

**Why it is optimal:** Take $n \ge 2$ users who all have the same $k$ distinct movies, so the answer is one group. Suppose a deterministic algorithm skips one of these $nk$ window entries. Replacing that entry with a new movie id splits the group, but the algorithm sees the same data and gives the same answer. It is wrong on one of the two inputs, so $\Omega(nk)$ reads are needed in the worst case. The hash map uses $O(nk)$ expected time for the grouping step, which matches. Sorting is also needed because the output lists ids in order. When all users share one group, a comparison sort needs $\Omega(n \log n)$ comparisons.

**Complexity:** Let $n$ be the number of users. The expected time is $O(nk + n \log n)$, where one id comparison counts as one step. The extra space is $O(nk)$ for the keys. The work does not depend on the full history length, because the slice copies at most `k` items.

**Variants:**

1. **Repeats count:** The key becomes `frozenset(Counter(window).items())`, a set of (movie, count) pairs. The cost stays the same. A sorted tuple also works when the movie ids can be compared, and it costs $O(k \log k)$ per user.
2. **Distinct movies:** Walk back from the newest view and stop at `k` different movies. One user can cost the full history length $h$ when the same few movies repeat, so the total is $O(\sum h + n \log n)$ in the worst case.
3. **Live object:** Each user has a `deque(maxlen=k)`, the current key, and a place in a map from key to members. One view rebuilds the key in $O(k)$ expected time and moves the user between two member sets. The code deletes a member set when it becomes empty, because old keys would otherwise use memory forever. `group_of` costs $O(g \log g)$ for a group of $g$ users, plus the cost of hashing the key.

**Follow-ups:**

1. **Pairs with at least m shared movies:** Equality no longer decides the answer, so one key per user is not enough. I keep a map from each movie to the users who have it in their window.
   - I visit the users in id order. For each movie in the current window, I add one to the count of every earlier viewer of that movie. A count that reaches `m` gives a pair.
   - Let $f_x$ be the number of windows that hold movie $x$, and let $R$ be the number of pairs returned. The expected time is $O(nk + n \log n + \sum_x f_x^2 + R \log R)$. The space is $O(nk)$ beyond the output, because the counts are kept for one user at a time.
   - Since $\sum_x f_x \le nk$ and $f_x \le n$, the sum is at most $n^2 k$. This is no worse than comparing all pairs, and it is much smaller when most movies are rare in the windows.
   - The output alone can hold $n(n-1)/2$ pairs, so no method avoids quadratic time on every input.
2. **Merging pairs into groups:** This does not work directly, because a shared overlap is not transitive. With `m = 1`, the windows {1, 2}, {2, 3} and {3, 4} link the first user to the second and the second to the third. The first and the third share nothing. I would ask whether the caller wants pairs, connected components or groups in which every pair qualifies. Connected components need only a union-find pass over the pairs.
3. **A very popular movie:** One movie in $n$ windows adds about $n^2/2$ count updates. Two steps help, and neither one is in `solution.py`.
   - Users with equal window sets can be merged first by the base solution. The pair work then runs on distinct sets, and the pairs are expanded at the end.
   - Order all movies from rarest to most common, and sort each window that way. For $m \ge 1$, index only the first $|S| - m + 1$ movies of a window $S$. Windows with fewer than `m` movies are skipped. No pair is lost. If two windows share at least `m` movies, let $c$ be the first shared one in the global order. At least `m` movies of each window are at $c$ or later, so $c$ is inside the indexed part of both. Each candidate pair then needs an exact overlap check.
   - Popular movies come last in this order, so they are often left out of the index when `m` is above 1. With `m = 1` this step removes nothing.
4. **Data on many machines:** Each worker reduces a history to its last `k` views. It sends the user id under a key made from the sorted distinct movie ids. All equal keys reach the same reducer, which sorts the ids. A 128-bit hash of the sorted ids makes a smaller key, and the reducer compares the real ids to rule out a collision. If the views of one user are spread over files, a first step must collect the latest `k` by timestamp. One huge group can overload a reducer, so I would split its key and merge the sorted parts.

**Pitfalls:**

- The solution on the source page uses `user[-k:]` on the whole row. When a user has fewer than `k` movies, this slice includes the user id. Two users with the same short history then land in different groups. The source example does not show the problem, because every user there has at least `k` movies.
- The slice `row[-0:]` returns the whole row, so `k = 0` needs an explicit check.
- A plain `set` or `list` cannot be a dictionary key in Python. Use a `frozenset`, or a sorted tuple of the distinct ids.
- A sorted tuple of the raw window compares counts too. It answers variant 1 and not the base problem.
- Joining ids into text without a separator confuses the windows {1, 23} and {12, 3}.
- Text order puts `user10` before `user2`. Confirm that this is wanted.
- In the pair follow-up, loop over the set of the window. Otherwise a repeated movie counts more than once.

**How to say it in the interview:**

1. "I will first confirm three rules: repeats inside the window, users with fewer than k movies, and the order of the groups."
2. "The direct method compares every user with every group, which is quadratic in the number of users."
3. "Two users match exactly when their window sets are equal, so I use the frozen set of the last k movies as a hash map key."
4. "I slice only the movie part of the row, so a short history never pulls in the user id. Then I sort the ids in each group."
5. "This takes expected O(nk + n log n) time and O(nk) space. I will run the given example, a short history and a history with repeats."
6. "For pairs with at least m shared movies, I map each movie to its viewers and count shared movies per pair. The popular movies are the expensive case."
