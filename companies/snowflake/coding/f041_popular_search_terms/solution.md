# f041 solution: Top-K search terms counted once per user

**Clarifying questions:**

- What does the input look like? I assume one list of `(user, term)` pairs that fits in memory.
- Does one user add 1 to each different term that they search? I assume yes, because the rule only removes repeats of the same term.
- How do I break ties, and does the order of the result matter? I return the most popular term first and put ties in string order.
- Are `"Snow"` and `"snow"` the same term? I compare exactly in the base version and clean the text in Variant 1.
- What should happen when `k` is larger than the number of terms? I return all of them.
- Do searches keep arriving, or do I get one batch? I start with one batch.

**Brute force:** For each different term, scan the whole list and collect its users without repeats. Then sort all the terms. Let $n$ be the number of searches and $T$ the number of different terms. With a set of users per term, this takes $O(nT + T \log T)$ time. The test file uses this idea with plain lists, so its code shares nothing with the solution.

**Optimal approach:** The problem splits into two independent steps, which are counting and selecting.

The key insight is that the unit to count is a distinct `(user, term)` pair. After the repeats are gone, each pair adds exactly 1 to its term, and the rest is the ordinary top-k problem.

1. Put all the pairs into a set. Repeats disappear.
2. Go through the set and add 1 to `popularity[term]` for each pair.
3. Keep a heap of the best $k$ terms seen so far, with the worst of them on top. A new term replaces the top when it ranks higher.
4. Sort the $k$ survivors and return them.

`heapq.nsmallest(k, items, key=...)` does steps 3 and 4. The key `(-popularity, term)` turns "highest count, then smallest string" into one ascending order, so a single comparison handles both rules.

For example 2, the set holds `(u1, cats)`, `(u2, dogs)` and `(u3, dogs)`. The counts are 1 for `cats` and 2 for `dogs`, so `dogs` wins although `cats` has more searches.

**Why it is optimal:** The counting step has to look at every search. Suppose a correct algorithm skips one entry of an input where two terms are one user apart. That entry could hold a new user for either term, and the two cases can need different answers. So $\Omega(n)$ time is necessary in the worst case, and the counting step meets that bound in expected time.

The selection step costs $O(T \log k)$, which is small when $k$ is small. It is not the last word. Quickselect finds the $k$ best terms in expected $O(T)$ time, and sorting them adds $O(k \log k)$. Since $T \le n$, the total becomes expected $O(n + k \log k)$. I still prefer the heap in an interview because it is short and handles ties cleanly.

**Complexity:** Let $D$ be the number of distinct pairs, so $T \le D \le n$. The time is $O(n + T \log k)$ on average, and the space is $O(D)$. These bounds treat hashing and comparing a term as one step. For long terms, add the total number of characters.

**Variants:**

1. **Messy text:** Clean each term with `" ".join(term.casefold().split())` before the pairs go into the set. The order matters. Cleaning after the counting step would count one user twice for `CAT` and `cat`. `casefold` also joins forms such as `Straße` and `STRASSE`, which `lower` does not. It does not join the two Unicode spellings of an accented letter, such as one character `é` and `e` plus a combining accent. If those must match, apply `unicodedata.normalize` as well. The time is the same as in the base problem plus the length of the text.
2. **Little memory:** In sorted order, all the users of one term sit together and repeats are neighbors. One pass compares each item with the previous one, counts the new users, and closes a term when the next term starts. The code keeps a sorted list of the $k$ best keys, so the extra space is $O(k)$. Each closed term costs $O(\log k)$ comparisons, and the insertion shifts up to $k$ entries. A heap of size $k$ would avoid the shifts for a large $k$. An in-memory list can be sorted in place first, and a file can use an external sort.
3. **Live stream:** Popularity only grows here, so a search can improve the rank of one term only. A term that falls off the list of the best $k$ can return only when a new user searches it, and that search gives it a fresh key. So the class keeps a sorted list of $k$ keys and touches one key per new pair. A repeat costs $O(1)$ on average. A new pair costs $O(\log k)$ comparisons plus up to $k$ shifts. `top()` costs $O(k)$. The space is still $O(D)$, because every pair must be remembered.
4. **Recent searches only:** Store the latest time of each pair in an ordered dictionary, and move a pair to the end when it repeats. The oldest pair is then always first. Each call removes expired pairs from the front and lowers their counts. Every search adds or refreshes one entry, and an entry expires at most once per search. The cost of `record` is therefore $O(1)$ amortized on average. `top` costs $O(T \log k)$ plus the expired pairs. The short list of Variant 3 does not work here, because counts can fall and a term from outside the list can move up without a new search.
5. **Many threads:** The test "is this pair new?" and the update must happen under one lock. Without it, two threads can both see a new pair and count one user twice. One global lock is correct but slow under load, so I split the terms into 16 parts by a hash of the term, with one lock each. A term lives in one part only, so its count is complete there. `top` takes the best $k$ from each part and merges them. In standard CPython the global interpreter lock limits the speedup, so the design pays off mainly in free-threaded builds or in languages such as Java and C++.
6. **SQL:** Group by term and order by the number of distinct users:

   ```sql
   SELECT term
   FROM searches
   WHERE term IS NOT NULL AND user_id IS NOT NULL
   GROUP BY term
   ORDER BY COUNT(DISTINCT user_id) DESC, term ASC
   LIMIT 10;
   ```

   The tests run this query in SQLite. The same text works in PostgreSQL, with two differences. PostgreSQL sorts text by the collation of the database, so write `ORDER BY ..., term COLLATE "C"` to get code point order. PostgreSQL also rejects a negative `LIMIT`, while SQLite reads it as "no limit". To keep every term that ties for the last place, compute `RANK() OVER (ORDER BY COUNT(DISTINCT user_id) DESC)` and keep the ranks up to $k$. I have not run the query on PostgreSQL or Snowflake.

**Follow-ups:**

1. **Avoiding the full sort:** The heap already avoids it, with $O(T \log k)$ in place of $O(T \log T)$. When $k$ is close to $T$, the two costs are about the same, so I would just sort. `heapq.nsmallest` itself switches to a sort when $k$ is at least the number of items and that number is known.
2. **Log larger than memory:** Split the log into files by a hash of the term. All the searches of one term land in one file. Process each file alone with the base algorithm, keep its best $k$ terms with their counts, and merge the lists. When one file is still too large, sort it on disk by `(term, user)` and use Variant 2, which needs little memory even for one huge term.
3. **Many servers:** The answer depends on how the log is split. When each term lives on one server, each server can send its own top $k$, because a term with $k$ better terms on its own server cannot be in the global answer. When the log is split by user, local lists are not enough. For $k = 1$, let server A have `x: 3, y: 2` and server B have `z: 3, y: 2`. The local winners are `x` and `z`, but `y` wins with 4 users. When the log is split at random, even full counts fail, because one user can appear on two servers. The fix is to repartition the distinct pairs by term. Each server drops its local repeats first to reduce the traffic.
4. **One very hot term:** Split the pairs by a hash of `(user, term)`. Each distinct pair then lives on one machine, so the partial counts of a term can be added without counting a user twice. A second step groups the partial counts by term, adds them and selects the top $k$. This second step receives at most one number per term from each machine.
5. **Approximate answer:** Keep one HyperLogLog sketch per term in place of its set of users. A sketch with $m$ registers has a standard error of about $1.04 / \sqrt{m}$. With $m = 16384$, that is about 0.8 percent for roughly 12 KB per term. Rare terms can keep a small exact set and switch to a sketch later. Sketches from different servers merge by taking the maximum of each register, so a split by user or at random also works. Terms whose counts are closer than the error may swap places. In Snowflake SQL, `APPROX_COUNT_DISTINCT` is this idea. `APPROX_TOP_K` counts rows, so it needs input without repeated pairs.
6. **Fake accounts:** Counting each user once stops one account from inflating a term. It does not stop many accounts. I would count only accounts that pass some trust check, such as age or a verified sign-in, and I would flag terms with a sudden jump from new accounts. I would also keep the raw log so that the ranking can be recomputed after bad accounts are removed.
7. **Testing:** I start with the case where the term with the most searches loses to the term with the most users. Then I test a tie at the last place, a `k` larger than the number of terms, an empty log and a bad `k`. Last, I compare random small logs with the brute force. A small set of users and terms makes repeats and ties common.

**Pitfalls:**

- Counting searches in place of users. Example 2 catches this mistake.
- Removing repeats by term alone or by user alone. The pair is the unit.
- Joining user and term into one string without a safe separator. `"ab" + "c"` and `"a" + "bc"` collide, while a tuple does not.
- Writing the size-$k$ heap by hand with `(count, term)`. The smallest item is then on top, and for tied counts it has the smallest string, so the heap drops the wrong term. The term order has to be reversed, or `nsmallest` has to be used with a negated count.
- Expiring a user in the window variant by the first search. The latest search decides.
- Checking for a repeat outside the lock in the version with threads.

**How to say it in the interview:**

1. "I will restate the rule with a small example. If one user searches cats three times and two users search dogs, then dogs wins with two users."
2. "Before I code, I want to confirm the tie rule, the output order, and whether case matters."
3. "The brute force scans the log once per term. The better way removes repeated user and term pairs first, and then it is a normal top-k problem."
4. "I use a set of pairs, a counter per term, and a heap of size k. That takes O(n + T log k) time and O(D) space for D distinct pairs."
5. "I will run it on the cats and dogs case, a tie at the cut, an empty log, and a k that is too large."
6. "If searches keep arriving, counts only grow, so I can keep a short sorted list of the best k. If only recent searches count, I also store the latest time of each pair. For many machines, I split the pairs by term."
