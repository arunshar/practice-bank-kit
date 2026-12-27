# l045: Solution

**Clarifying questions:**

- Does a session of exactly `max_time` count? The source says "at most", so it does.
- Can several records share a timestamp? They can, because the order is only non-decreasing. I treat the listed order as the true order.
- Is every sign-out matched? The source promises valid pairs. I still choose a rule for a sign-out with no sign-in, because a real log can begin in the middle of a session.
- Can one user have two sessions open at once? The source excludes this.
- Does one long session disqualify a user? It does not. The user needs only one short session.

**Brute force:** For each sign-out, walk backward through the log until you reach the previous record of the same user. That record is the matching sign-in. Compare the length with the limit. The walk can cover the whole prefix, so the time is $O(n^2)$ in the worst case. With 200,000 records that is on the order of $10^{10}$ steps, which is too slow.

**Optimal approach:** The backward walk only looks for one number, which is the time of the user's open sign-in. A user has at most one open session, so one stored number per user is enough.

1. Keep a hash map from user ID to the time of the open sign-in.
2. On a sign-in, store the time.
3. On a sign-out, remove the stored time and compute the length. If the length is at most `max_time`, add the user to a set.
4. Sort the set at the end and return it.

On the source example with a limit of 10, alice signs out at 8 with a stored time of 1. Her length is 7, so she joins the set. Bob has length 12 and carol has length 15, so the answer is `["alice"]`.

**Why it is optimal:** Two arguments give a matching lower bound for the time.

- **Reading the log:** Let user $i$ sign in at time $2i$ and sign out at time $2i+1$, with `max_time` equal to 0. No user qualifies. Changing one sign-out time from $2i+1$ to $2i$ keeps the log valid and sorted, but it makes user $i$ qualify. A correct algorithm must therefore read all $n/2$ sign-outs, which is $\Omega(n)$ work.
- **Sorting the output:** Give each of $k$ users a session of length 0, in any order of IDs. The output is then the sorted list of $k$ distinct strings. Sorting by comparisons needs $\Omega(k \log k)$ comparisons in the worst case.

The space is also necessary for a single pass, up to the size of each stored number. Suppose each of $u$ users signs in at time 0 or at time 1, and the limit is 0. A later sign-out at time 1 qualifies only for a user who signed in at time 1. The algorithm must remember one bit for each user, because it does not know who signs out next. That is $\Omega(u)$ bits.

**Complexity:** Let $n$ be the number of records, $k$ the number of users who qualify, and $u$ the number of users who are signed in or already qualify. The expected time is $O(n + k \log k)$, and the space is $O(u)$. These bounds treat one hash or one comparison of a user ID as constant work. For IDs of length up to $L$, multiply by $L$.

**Variants:**

1. **Text input and output:** `answer_text` checks the header, the line count and the three fields, and then it calls the same function. Joining an empty list gives an empty string, which prints as the required empty line.
2. **Many limits:** A user qualifies for a limit exactly when the user's shortest finished session is at most that limit. `SessionLog` keeps one shortest length per user and sorts the users by that length. This costs $O(n + s \log s)$ for $s$ users with a finished session. For each query, a binary search finds how many users qualify, and sorting those $k$ IDs gives $O(\log s + k \log k)$.

**Follow-ups:** The source reports none, so these are practice questions of mine.

1. **Live stream:** The same map works one record at a time, and a user can be reported at the first short session. The risk is memory, because some users never sign out. Once the current time is more than `max_time` past a sign-in, that session can no longer qualify, so its entry can be dropped. Sign-ins arrive in time order, so a queue of sign-ins lets you drop old entries from the front. An old queue entry may belong to a session that has already closed, so remove the map entry only when it still holds the same sign-in time. A later sign-out then finds no entry and is ignored, which gives the right answer. The map then holds only sign-ins from the last `max_time` units. The set of reported users still grows, so store it outside the process or limit it to a reporting window.
2. **Unsorted log:** Sort by timestamp first, which costs $O(n \log n)$. Python's sort is stable, so ties keep their input order, but that order may be wrong in an unsorted log. I would ask for a sequence number to break ties. When records are late by at most a known bound $D$, a min-heap can hold each record until time has moved more than $D$ past it.
3. **Broken data:** The code rejects two sign-ins in a row and ignores a sign-out with no sign-in. A production job should not stop on one bad record, so I would count bad records, log them and continue. For two sign-ins in a row, keeping the later one assumes that a sign-out was lost. Keeping the earlier one assumes that the second record is a duplicate. These rules give different answers, so the owner of the data should choose.
4. **Log too large for one machine:** Partition the records by a hash of the user ID, because sessions of different users do not affect each other. Each worker sorts its records by time and runs the same pass. Each worker then sorts its own answer, and a final $w$-way merge over $w$ workers gives global order. Splitting by time range would cut sessions at the borders, so each piece would also need to pass on its open sign-ins. One very active user still lands on one worker, but the pass keeps only one number for that user.
5. **Several open sessions per user:** The log needs a session ID or a device ID. The map key then becomes the pair of user ID and session ID, and the rest stays the same. Without such an ID the matching is ambiguous. Pairing each sign-out with the latest open sign-in gives the smallest single length at that step, but it is only a guess about what happened.

**Pitfalls:**

- Writing `if started:` drops a sign-in at time 0. Compare with `None`.
- Using `<` in place of `<=` loses sessions of exactly `max_time`.
- Reading the value without removing it leaves a closed session in the map. A stray sign-out would then be paired with an old sign-in.
- Storing only the first or the last session of each user gives wrong answers, because any session can be the short one.
- Collecting users in a list creates duplicates when a user has two short sessions.
- Lexicographic order puts `"u10"` before `"u2"`. Say this aloud, because an interviewer may expect numeric order.

**How to say it in the interview:**

1. "I will restate the task. I need the users who have at least one finished session no longer than the limit, sorted by ID."
2. "I want to confirm that a length equal to the limit counts, and that ties in time follow the order of the log."
3. "A direct solution looks back from each sign-out to find its sign-in, and that is quadratic."
4. "Each user has at most one open session, so I can store the open sign-in time in a hash map and remove it at sign-out."
5. "I add short-session users to a set and sort it once. The time is $n$ plus $k \log k$, and the space grows with the number of active or qualifying users."
6. "I will dry run the example, then test a sign-in at time 0, a zero-length session, a session equal to the limit, and a user who never signs out."
