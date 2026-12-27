# m062 solution: Values that only the current user has

**Clarifying questions:**

- Can one user own the same value twice? I assume yes, and the repeat changes nothing.
- Is the current user in the dictionary for sure? The source says yes. I raise an error otherwise, because an empty list would hide a misspelled name.
- Should the output be sorted and free of repeats? The source asks for ascending order.
- Will you ask this once or for many users? One question needs only a small set. Many questions justify an index.

**Brute force:** For each value of the current user, scan every other user's collection. Let $C$ be the number of values that the current user owns, and let $M$ be the number of values that all users own together. The scan costs $O(C \cdot M)$ time. With $M = 2 \cdot 10^5$ split evenly between the current user and the others, that is about $10^{10}$ comparisons, which is too slow.

**Optimal approach:** Copy the current user's values into a hash set. Then walk through every other user and delete each of their values from the set. A value survives exactly when no other user owns it. Sort the survivors and return them.

The key insight is that the other users matter only through the values they share with the current user. The code can cross those values out as it reads them, so it never builds the union of everyone else's values. The source's solution does build that union. It gives the same answer and the same running time, but it uses more memory when the other users own much more.

For the source example, the set starts as {1, 2, 3, 5}. Bob's values delete 2, and Carol's values delete 3. The sorted result is `1 5`.

**Why it is optimal:** Suppose the answer is not empty and an algorithm skips one value of another user. That value could equal a value in the answer, and the algorithm could not tell. A correct algorithm must therefore read every value of the other users in that case. It must also read all of the current user's values, because a skipped one could belong in the answer. This gives a lower bound of $\Omega(M)$. If there is only one user and the values are distinct, the task is plain sorting. Sorting $K$ values needs $\Omega(K \log K)$ comparisons in the comparison model. A radix sort could avoid that bound for bounded integers, but it does not help in practice at this size.

**Complexity:** Let $n$ be the number of users and $K$ the number of values in the answer.

- Time is $O(n + M + K \log K)$ on average, because hash operations take constant time on average.
- Extra space is $O(C)$ for the base function. The text version uses $O(n + M)$, because it holds the parsed input.
- The early exit on an empty set saves time in lucky cases and does not change the worst case.

**Variants:**

1. **Every user at once:** Running the base function for each user costs $O(n \cdot (n + M))$. One pass is enough. Store the first owner of each value, and mark the value as shared when a different user brings it again. Then give each unshared value to its owner and sort each list. The time is $O(n + M + E \log E)$ on average, where $E$ is the number of exclusive values. The space is $O(n + M)$.
2. **Live updates:** Keep the set of owners for each value, and keep the set of exclusive values for each user. An add matters when the owner count goes from 0 to 1 or from 1 to 2. A remove matters when it goes from 2 to 1 or from 1 to 0. Each change takes $O(1)$ time on average, and a read sorts $K$ values. The code needs the owner names and not only a count, because a drop from 2 to 1 must tell which user is left.
3. **SQL:** Select the current user's distinct values and keep a row only when `NOT EXISTS` finds no other owner. An index on `(value, user_id)` makes the inner check fast, and an index on `(user_id, value)` finds the current user's rows.

The tests run the query in SQLite. I did not run it in PostgreSQL. Two details differ there:

- The `:current_user` parameter style belongs to SQLite. A Python driver for PostgreSQL such as psycopg uses `%(current_user)s`.
- `current_user` without quotes is a reserved word in PostgreSQL that returns the database role. Do not use it as a column name.

**Follow-ups:**

1. **Memory when others own much more:** The base function already keeps only the current user's values, so extra space is $O(C)$. The other users can come from a file or a database cursor one row at a time.
2. **Many questions:** Run the all-users pass once and store the result. Each answer is then a dictionary lookup. If ownership changes between questions, use the tracker from variant 2.
3. **Hundreds of billions of rows:** Group the rows by value and compute the smallest and the largest user id in each group. A value is exclusive when the two are equal. Minimum and maximum can be combined early on each machine, so a very common value sends only one small record per map task. That avoids both a heavy `COUNT(DISTINCT user_id)` and a slow group for one popular value. If only one user matters, send that user's value set to every machine and filter there, because no other value can affect the answer.
4. **SQL returns no rows:** I would first look for `NOT IN` with a subquery that contains a NULL. A comparison with NULL is unknown, so `NOT IN` then keeps no row. `NOT EXISTS` does not have this problem. Next I would check that the user id matches exactly, including case and spaces.
5. **Tests:** I would test the source example, a single user, a fully shared set, an empty collection and repeats inside one user. I would also put the current user first, in the middle and last. Negative values and the pair 9 and 10 check that sorting is numeric. A seeded random test against the brute force covers the rest.

**Pitfalls:**

- Counting how often a value appears is wrong when one user owns it twice. The count must be of distinct owners.
- Forgetting to skip the current user in the loop deletes everything.
- Calling `difference_update` on a set taken directly from the input changes the caller's data. Copy it first.
- Sorting the text tokens puts "10" before "9". Convert to integers before sorting.
- `int()` in Python accepts `1_0`, `+1` and digits from other scripts. The parser checks for ASCII digits first.
- A symmetric difference is a different operation. It would also return values that only the other users own.

**How to say it in the interview:**

1. "I want the values that this user owns and nobody else owns, sorted. Repeats inside one user do not count twice. Is the user always present?"
2. "The direct way compares each of the user's values with every other collection. That can reach about ten billion steps at these limits."
3. "I will copy the user's values into a set and delete every value that I see under another user. Whatever is left is the answer."
4. "This reads each value once, so it is linear on average, plus the sort of the result. The extra memory is only the current user's set."
5. "Let me trace the example. I start with 1, 2, 3, 5. Bob removes 2 and Carol removes 3, so I return 1 and 5."
6. "If you need this for all users, I would store one owner per value and mark shared values in a single pass. In SQL I would use NOT EXISTS, because NOT IN breaks on NULL."
