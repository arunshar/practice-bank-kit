# r008: solution

The source is a short summary, so this answer solves the completed version in question.md. The time limit is 75 minutes, so agree on a small set of endpoints first.

**Clarifying questions:**

- Which operations must run by the end? I propose create, get, list, answer and vote.
- Can a user change or remove a vote, and can authors vote on their own posts?
- Is a trusted user header enough, or do you want a login?
- Must the data survive a restart? I would use SQLite, because it needs no setup and shows the real schema.
- Which orders do the lists need, and how large can they get?

**Brute force:** Keep three Python lists for questions, answers and vote events. A read replays all $V$ vote events to compute each score, then sorts all $Q$ questions. One listing costs $O(QV + Q \log Q)$ time. The brute force in the tests works this way, and it is easy to trust. It also loses its data on restart.

**Optimal approach:** Treat a vote as a state, and store its sum next to the post.

1. The `votes` table has the primary key `(post_id, user)`, so the database itself allows one vote per user and post.
2. A vote request reads the old value and computes `change = new - old`. It writes the vote and adds `change` to the stored score in the same transaction. A repeated request has a change of 0, so a retry is harmless.
3. Questions and answers share one `posts` table. A question has no parent. One votes table can then reference both kinds with a real foreign key.
4. The index `(parent_id, score, id)` keeps the questions in score order. The index `(parent_id, id)` keeps them in creation order. A page is a short scan of one index.
5. A cursor holds the sort key of the last row, and the next page asks for rows strictly after that key. An offset would count rows again, and a new question would shift every later page.

The code keeps HTTP away from the rules. `handle` is a function from a request to a response, so the tests need no socket. The WSGI adapter only parses bytes, headers and lengths. WSGI is the standard interface between a Python web server and an application, and the same design moves to Flask or FastAPI by replacing the adapter.

**Why it is optimal:** A page of $L$ questions needs $\Omega(L)$ time, because every item must be written out. The index adds one search of $O(\log P)$. In the comparison model with arbitrary scores, some logarithmic cost is needed. Suppose that $n$ inserts and one full read in score order took $o(n \log n)$ comparisons in total. This would sort $n$ values too fast, which contradicts the sorting lower bound. The argument does not cover a system where scores only move by 1 or 2, so I do not claim a lower bound for that case.

**Complexity:** $P$ is the number of posts, $V$ the number of votes, $L$ the page size, $A$ the number of answers to one question, and $M$ the number of questions with one tag. Text length and tag count have fixed limits, so they count as constants.

| Operation | Time |
|---|---|
| Create a question or an answer | $O(\log P)$ |
| Vote | $O(\log V + \log P)$ |
| Get one question | $O(\log P)$ |
| List a page by newest or by score | $O(L \log P)$ |
| List a page with a tag, by newest | $O(L \log P)$ |
| List a page with a tag, by score | $O(M \log P)$ |
| List the answers | $O((A + 1) \log P)$ |

The extra $\log P$ per listed row comes from reading the row and its tags by id. The space is $O(P + V)$, plus one saved response for each retry key. I checked the listing plans with `EXPLAIN QUERY PLAN`. SQLite sorts whole result sets only for the last two rows of the table. A later page in score order also sorts at most $2(L + 1)$ rows that it has already picked.

**Variants:**

1. **Paging:** The condition is `(score, id) < (last_score, last_id)`, and it compares the pair as a whole. The code writes it as two index ranges, which are the rest of the tie and then the lower scores. The plan in SQLite 3.53 used only the score from the pair form. A page deep inside 10,000 questions with score 0 then walked the whole tie, and new questions all start at 0. The id breaks ties, so the order is total and no row is repeated because of a tie. The query reads $L + 1$ rows, and the extra row tells whether a next page exists.
2. **Tag filter:** The table `post_tags` has the primary key `(tag, post_id)`, so one tag is a range that is already in id order. The query orders by `post_tags.post_id`, because SQLite added a sort when I ordered by `posts.id`. Score order within a tag needs a sort of the $M$ matches. A copy of the score in `post_tags` would remove that sort, and each vote would then update up to five more rows.
3. **Accepted answer:** The question row holds `accepted_id`, so at most one answer can be accepted. The update checks that the answer belongs to the question.
4. **Safe retries:** The key, a fingerprint of the request and the response are saved in the transaction that creates the post. Either both exist or neither does. A production table also needs an expiry time.

**Follow-ups:**

1. **Schema and stored score:** The schema is at the top of `solution.py`. The stored score lets an index hold the order, while a computed score would need a count over the votes of every question on each listing. The cost is a second copy of the truth, so both writes share a transaction. A periodic job can recount the votes and report any difference.
2. **Concurrent votes:** Two requests can both read "no vote" and both add 1. The score is then 2 with one vote row. Here one lock serves the threads, and `BEGIN IMMEDIATE` takes the write lock before the read, which also covers several processes on one file. In PostgreSQL I would lock the post row with `SELECT ... FOR UPDATE` before I read the old vote. The first vote has no vote row to lock, so locking the post row is the safe choice.
3. **Security:** I would replace the header with a signed session cookie or a bearer token that is checked on every request, over TLS only. Bound SQL parameters stop SQL injection. Escaping in the page stops stored cross-site scripting, since the bodies come from strangers. A cookie login also needs protection against cross-site request forgery. Size limits, rate limits per user and new-account limits on voting reduce abuse. Error responses never include a stack trace.
4. **PUT and POST:** PUT sets a state, so sending it twice gives the same state. POST creates something new each time. After a timeout the client cannot know whether the server finished. It can repeat a PUT safely, and it can repeat a POST only with an idempotency key. An old PUT that arrives late can still overwrite a newer vote, and a version number would catch that.
5. **From address to page:** The browser resolves the name through DNS and opens a TCP connection, or QUIC for HTTP/3. TLS then checks the certificate and agrees on keys. The request reaches a load balancer, which forwards it to an application server. The server queries the database and returns JSON with a status code. Connection reuse saves the handshakes on later requests.
6. **Read growth:** I would measure first and confirm that the indexes are used. Then I would run several stateless application servers behind a load balancer, with PostgreSQL behind a connection pool. A cache for the first pages with a lifetime of a few seconds takes the most repeated reads. Read replicas come next. A replica lags, so a user who just posted should read from the primary for a short time.
7. **Viral question:** All votes update one row, so they wait for one row lock. I would still write each vote row at once and send the score change to a queue. A worker adds up the changes and updates the score about once per second. The displayed score is then slightly old, and the vote rows stay correct. Splitting the counter into several rows is another option, but then the sum must be written back for sorting.
8. **Search:** `LIKE '%word%'` scans every post. PostgreSQL full-text search with a GIN index is enough at first, and SQLite has FTS5. A separate search engine helps with ranking and typing errors at larger size. It is fed from the database through a queue, so its results can lag.

**PostgreSQL differences:** The id becomes `GENERATED ALWAYS AS IDENTITY`. `WITHOUT ROWID` and the pragma go away. The null-safe test `id IS ?` becomes `id IS NOT DISTINCT FROM $1`. The partial index `(score, id) WHERE parent_id IS NULL` is the natural choice for the question list. The upsert syntax works in both. PostgreSQL can use both columns of `(score, id) < (a, b)` as an index bound, so the split into two ranges is not needed there.

**Pitfalls:**

- Adding the vote value to the score, without subtracting the old vote, lets one user vote many times.
- `True == 1` and `1.0 == 1` in Python, so the vote check must test the type too.
- `str.isdigit` and `\d` accept digits from other scripts. The code matches `[0-9]` and limits the length, because SQLite rejects integers above 64 bits.
- Paging by score alone skips or repeats rows with equal scores.
- A correct cursor query can still be slow. Test it with thousands of tied scores and read the query plan.
- A question id must not work under `/answers`, so each lookup checks the kind of post.
- JSON can carry half of a surrogate pair such as `"\ud800"`. SQLite cannot store it, and an unchecked value becomes a 500 error.
- Extreme nesting makes `json.loads` raise `RecursionError`, which is not a `ValueError`.
- `BEGIN` without `IMMEDIATE` lets two processes read the same old vote. One of them then fails when it tries to write.
- The single lock serves one request at a time. It suits a live exercise, and it is the first thing to replace under load.

**How to say it in the interview:**

1. "I will build create, get, list, answer and vote first. Let me confirm the vote rules and the sort orders with you."
2. "Here is the schema. The key `(post_id, user)` gives one vote per user, and the score is stored so that an index can sort by it."
3. "I will write one function from request to response and test it directly. The HTTP layer stays thin."
4. "Now I run the server and show it with curl: create a question, vote twice, and see that the score moves once."
5. "The vote is a PUT because it sets a state. A retry is safe, and the vote and the score change commit together."
6. "With more time I would add cursor paging and retry keys. For real use I would replace the header with a login and move to PostgreSQL."

**What was run:** The unit tests drive `handle` and the WSGI application in process. I also started `python3 solution.py` once on the loopback address and used curl to create a question, vote on it and list it. The PostgreSQL statements were not run.
