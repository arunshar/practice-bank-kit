# a032: solution

The source gave only a two-sentence summary, so this solution follows the assumptions listed in `question.md`. There was no source example to check.

**Clarifying questions:**

- Do logins arrive in time order, or can an event arrive late? I assume time order for the base problem.
- Does "exactly once" cover all history, or only a recent window? I assume all history.
- What should I return when nobody qualifies? I return `None`.
- Are queries mixed with logins, and which are more common? I assume both are common, so both must be fast.
- How many distinct users are there, and do their IDs fit in memory on one machine?

**Brute force:** Keep every login in a list. For a query, count the logins of each user, then scan the list again for the first user with a count of 1. With $n$ logins, recording costs $O(1)$ and each query costs $O(n)$ expected time. With $q$ queries the total is $O(n + qn)$.

**Optimal approach:** A user is in one of three states: never seen, seen once, or seen more than once. The state only moves forward. A user who logs in a second time can never qualify again.

The key insight is that a user joins the list of candidates once and leaves it at most once. New candidates always join at the back, because logins arrive in time order. The front is therefore always the answer. I need a structure that adds at the back, removes from any place and reads the front, each in constant time.

- `_seen` is a set of every user ever recorded.
- `_once` is an `OrderedDict` of the users with exactly one login, in login order. It combines a hash map with a doubly linked list, so removing a user from the middle needs no scan.

A login by a new user adds the user to both structures. A login by a known user removes that user from `_once`, and it does nothing when the user has already left. The single query reads the first key of `_once`.

**Why it is optimal:**

- **Time:** A login takes expected constant time, and a query must do at least constant work. No method can improve the order of growth. The list query writes up to $X$ names, so $O(X)$ also matches the size of its output.
- **Space:** An exact structure must remember which users it has seen, even the ones that no longer qualify. Take two different sets $S$ and $S'$ of $n$ users each, and suppose each user logged in once. Some user $u$ is in $S$ but not in $S'$. Now log in every other user of $S \cup S'$ twice more. The correct answer is $u$ after $S$ and `None` after $S'$, so a deterministic structure must be in different states for the two sets. With $U$ possible IDs, it needs at least $\log_2 \binom{U}{n} \ge n \log_2 (U/n)$ bits. Memory that is linear in the number of distinct users is therefore needed when $U$ is at least a constant factor above $n$.

**Complexity:** Let $d$ be the number of distinct users.

| Operation | `VisitLog` | `TimestampedVisitLog` |
|---|---|---|
| `record_login` | $O(1)$ expected | $O(\log d)$ |
| `earliest_single_visit_user` | $O(1)$ | $O(\log d)$ amortized |
| `earliest_single_visit_users(X)` | $O(\min(X, d))$ | $O(\min(X, d) \log d)$ amortized |
| Space | $O(d)$ | $O(d)$ |

These bounds treat hashing and comparing one ID as constant work.

**Variants:**

- **Late events:** A new user can now belong anywhere in the order, so adding at the back is wrong. I keep a min-heap with one entry per user: the timestamp, an arrival number and the ID. The arrival number breaks timestamp ties by recording order. When a user logs in again, I only add the user to a `_repeated` set. A query removes repeated users from the top of the heap until the top is valid. Each user enters the heap once and is dropped for good at most once, so the total cost of the drops is $O(d \log d)$. A repeated user never qualifies again, so it does not matter whether the second event has an earlier or a later timestamp.
- **Balanced tree:** A sorted map keyed by (timestamp, arrival number) is an alternative. It deletes repeated users at once and reads the first $X$ entries in order without removing them. Python's standard library has no such structure, but Java has `TreeMap` and C++ has `std::map`.

**Follow-ups:**

1. **First X users:** The candidates are already in order, so I walk $X$ steps from the front of `_once`. No sort is needed. In the heap version I pop $X$ valid entries and push them back, because a query must not change the log.
2. **No ordered library class:** I write a doubly linked list with two sentinel nodes, plus a hash map from the user to the node. A repeated user maps to a marker such as `None`. The first login appends a node before the tail sentinel. The second login unlinks the node and sets the marker. The answer is the node after the head sentinel, unless that node is the tail sentinel.
3. **Only the last W seconds:** Old logins now expire, so a user can drop from two logins to one and qualify again. The surviving login can belong in the middle of the order, so adding at the back fails here too.
   - I keep a queue of all logins in the window and a queue of login numbers per user.
   - When a user's count becomes 1, by a login or by an expiry, I push (login number, user) onto a min-heap.
   - An entry is valid only if the user's count is 1 and the login number matches the surviving login. Each login and each query first expires old logins, and then it drops invalid entries from the top.
   - After that step, the top entry is inside the window. Every other entry has a larger login number, so the heap never holds more than the window does.
   - Each login is pushed at most once, so the cost is $O(\log n)$ amortized per login, where $n$ is the largest number of logins in the window.
4. **Many machines:** I partition the logins by a hash of the user ID, so one machine sees every login of a given user and can judge "exactly once" alone. Each machine returns its first $X$ candidates with their timestamps, and a coordinator merges the sorted lists and keeps the first $X$. This is correct because a user in the global first $X$ is also in the first $X$ of its own machine. Events can arrive late here, so each machine runs the timestamped version. Retried messages would look like second visits, so each login needs an event ID to remove duplicates.
5. **Several threads:** One login reads and changes both `_seen` and `_once`, so the two steps must happen under one lock. Queries take the same lock, and the critical section is short. If the lock becomes a bottleneck, I partition by user ID as in follow-up 4.

If memory is the limit, a Bloom filter can replace `_seen`. A false positive then makes a new user look like a repeat, so the structure can miss a real candidate. I would offer that only if the interviewer accepts approximate answers.

**Pitfalls:**

- Removing a user from `_once` without remembering the user in `_seen` is wrong. The third login would then look like a first login.
- A plain `dict` also keeps insertion order, and it gives correct answers. In CPython, however, reading its first key skips over the slots of deleted keys. When many users leave from the front, repeated queries become quadratic. I timed $n$ rounds of "read the first key, then delete it" on Python 3.14. In one run, the `dict` took 0.5 s for 40,000 keys and 1.7 s for 80,000 keys, and the `OrderedDict` took under 0.02 s for 80,000 keys. The exact times change between runs, but the `dict` time grows much faster than the number of keys.
- A FIFO queue with lazy deletion works for the single query in the base problem. The list query then has to skip repeated users in the middle, so it can cost more than $O(X)$.
- In the heap version, a list query that forgets to push the entries back loses candidates.
- Comparing only timestamps leaves ties open, and a tuple of (timestamp, user) would break ties by name.

**How to say it in the interview:**

1. "I will confirm three points: logins arrive in time order, 'once' covers all history, and I return `None` when nobody qualifies."
2. "The simple way counts everything for each query, which is $O(n)$ per query. I want constant time for both operations."
3. "A user joins the candidates at the first login and leaves for good at the second. New candidates join at the back, so the front is the answer."
4. "I need to delete from the middle quickly, so I use a hash map with a linked list. In Python that is `OrderedDict`. I also keep a set of everyone seen, so that a third login does not bring a user back."
5. "I will trace `ana, bo, cy, ana`. The front moves from `ana` to `bo`, and a third `ana` changes nothing."
6. "For the first $X$ users I walk $X$ steps from the front. If events can arrive late, I switch to a heap keyed by timestamp and drop repeated users lazily."
