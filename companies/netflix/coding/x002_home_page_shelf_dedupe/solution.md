# x002 solution: Remove repeated titles across home page shelves

**Clarifying questions:**

The usual rejection note for this round asks for more collaboration. One candidate spent about 15 minutes on these questions before writing code, and the last 10 minutes went to production scale. Put one small page on the screen and ask the interviewer for the expected output. The page `[[1,2,3],[3,1,4]]` with 2 visible titles separates the main readings:

| Reading | Output |
|---|---|
| Unique inside each shelf only | `[[1,2,3],[3,1,4]]` |
| Unique on the whole page (part 1) | `[[1,2,3],[4]]` |
| Unique in the visible part (part 2) | `[[1,2,3],[3,4]]` |

Then ask these questions:

1. Does "the same title" mean the same id, or the same show with different episodes?
2. How many titles does a shelf show, and is that number the same on every device?
3. Does vertical scrolling matter, or do all shelves count as on screen?
4. Which copy stays when two shelves have the same title? The upper shelf is my default.
5. How many titles can one shelf hold? One candidate opened with this question.
6. Does an empty shelf stay in the output?
7. Should a shelf be refilled when it loses titles, or may it get shorter?

**Brute force:**

For each title, scan every earlier position on the page and check for an equal title. With $N$ titles in total, this takes $O(N^2)$ comparisons and no extra memory beyond the output. At $N = 2 \times 10^6$, that is about $2 \times 10^{12}$ comparisons in the worst case, which is far too slow.

**Optimal approach:**

*Part 1.* Keep one set of the titles already kept on the page. Read shelf by shelf and left to right. Keep a title when it is not in the set, and add it at once.

One set is enough. A kept title enters the set immediately, so the same check also catches a second copy inside the same shelf. The source's code has an extra set per shelf, and a commenter correctly called it unnecessary.

*Part 2.* The key insight is that a title now has two scopes. A visible title restricts the whole page, and a hidden title restricts only its own shelf. So use two sets:

- `shown` holds every visible title on the page.
- `in_shelf` holds every title kept on the current shelf, both visible and hidden.

The number of kept titles tells which set to ask. When it is below `x`, check `shown` and add the title to both sets. Otherwise, check `in_shelf` and add the title only there.

The visible phase needs no second check. During that phase, every title in `in_shelf` was also added to `shown`, so `shown` already covers it.

**Why it is optimal:**

*Correctness of part 1.* Before each step, the set holds exactly the distinct titles read so far. A title is therefore kept exactly when it is the first copy on the page, and this is the rule.

*Correctness of part 2.* Before each step, `shown` holds exactly the visible titles, and `in_shelf` holds exactly the titles on the current output shelf. The two branches copy the two stated rules, so each decision matches them.

*Lower bound on time.* Every correct algorithm must read all $N$ titles. Suppose it skips one position. Replace the title there with a brand-new title that appears nowhere else. That title must be in the part 1 answer. The algorithm sees no difference between two such pages with different new titles, so it is wrong on at least one of them. The same argument holds for part 2, because a brand-new title is kept in both phases. So $\Omega(N)$ is needed, and the expected running time matches it.

**Complexity:**

| Function | Expected time | Extra space beyond the output |
|---|---|---|
| `dedupe_everywhere` | $O(N)$ | $O(D)$ for $D$ distinct titles |
| `dedupe` | $O(N)$ | $O(V + L)$ for $V$ visible titles and longest shelf $L$ |
| `dedupe_by_device` | $O(KN)$ for $K$ devices | $O(V + L)$ at a time |
| `UniquePage.insert` | $O(R + m)$ for $R$ shelves and $m$ new titles | $O(D)$ kept in the page |
| `ViewportPage.insert` | $O(N)$ in the worst case | $O(N)$ kept in the page |
| `ScrollSession.load` | $O(c)$ for $c$ candidates read | $O(S)$ for $S$ served titles |

The bounds with $N$ assume that the page has at least as many titles as shelves. Otherwise, read $N$ as $N + R$, because the code also visits every empty shelf. Hash sets give expected time. Titles also need hashing, which costs time in proportion to the name length for strings. When the input can be hostile, sorting pairs of (title, position) gives $O(N \log N)$ comparisons in the worst case for part 1.

**Variants:**

1. **Text input:** `dedupe_text` parses the format and calls part 1. An empty line must stay an empty shelf, so do not filter blank lines. `str.splitlines` also splits on rare control characters, so the code splits on the newline only.
2. **Readings of the vague prompt:** Each of these pages separates one reading from part 2.
   - *Whole page unique:* The page `[[1,2,3],[3,1,4]]` with $x = 2$ gives `[4]` on shelf 2. Part 2 gives `[3,4]`, because the first 3 was hidden.
   - *A limit on the page-wide count:* The candidate's code compared the size of the page-wide set with `x`. On example 6, that set is full after shelf 1, so shelf 2 comes back as `[1,2,5,6,4]`. Titles 1 and 2 are then visible twice. The limit belongs to each shelf, so the code must count the titles kept on the current shelf.
   - *Hidden part compared only with itself:* The candidate's code did not add the visible titles to the shelf's own set. The page `[[1,2,1]]` with $x = 2$ then gives `[1,2,1]`. Part 2 gives `[1,2]`.
   - The candidate fixed this in the last 5 minutes with an extra flag. The clean version after the interview is the two-set code here.
3. **Open design talk:** The next section gives the talk, and `ScrollSession` is the code part.

**Design talk for the scrolling page:**

One candidate prepared for this talk with a public Netflix engineering article about the personalized home page.

- **Duplicate:** I map each item to an identity key before any comparison. The default key is the show id, so two episodes of one show count as the same title. The key is a function, because a "continue watching" shelf may need a different rule.
- **Where the rule lives:** The server owns it. Shelves are produced independently, so only a step that sees all of them can remove repeats across them. The client keeps a small set of rendered ids as a safety net and for logging.
- **When it runs:** I remove repeats after ranking and before the response is sent. Removal before retrieval can still help as a cheap filter for titles already served, but it cannot see which titles the other shelves will choose now. Removal in the client before rendering comes too late, because it leaves holes that need another request.
- **Priority:** Shelves claim titles in page order, so the upper shelf wins. A product owner may let a personal shelf claim first. That choice must be fixed, or the page changes between two loads.
- **Refill:** Each source returns more candidates than the shelf needs. If the visit has served $s$ titles and the shelf needs $k$, then $k + s$ distinct candidates are always enough, because at most $s$ of them are already served. In practice, I fetch a smaller surplus and ask for more only when it runs out. A shelf that stays too short is hidden or merged.
- **API:** `GET /home?session=...&cursor=...` returns shelves with ids and the next cursor. The session state is the set of served ids and the answer of each page key.
- **Retries:** A client may repeat a request after a timeout. The first answer is stored under the page key and returned again. Without this, the retry would mark a second group of titles as served, and the user would never see the first group.
- **Concurrent requests:** Two shelves can load at the same time and choose the same title. The check and the claim must be one atomic step per session. In the code, a lock does this. In production, one worker per session or one atomic script in the store does this.
- **Layout jumps:** A shelf that is on screen does not change. The page reserves space for each shelf, and a late change applies only to shelves that the user has not reached.
- **A/B experiments:** The experiment arm is fixed for the whole visit and belongs to the cache key. The removal step runs after the arms and sources are merged, so all of them share one rule.
- **Caching:** Ranked candidates per shelf can be cached. The final page depends on the visit, so it is cached only per session and with a short lifetime.

**Follow-ups:**

1. **Insert a shelf:** The two parts behave differently.
   - *Part 1:* Store the owner shelf of each kept title. Take each distinct title of the new shelf. If its owner is above the insertion point, skip it. If its owner is below, delete it there and give it to the new shelf. If it has no owner, give it to the new shelf. No other shelf changes, because a title that leaves its owner is now on an earlier shelf. Each output shelf is a dictionary, so a deletion keeps the order and takes $O(1)$ expected time.
   - *Part 2:* The effect can travel down the page. With $x = 1$, the shelves `[1,2]`, `[2,3]`, `[3,4]` stay as they are. After `[1]` arrives at the top, the answer is `[1]`, `[2]`, `[3]`, `[4]`. Every old shelf changed. So the code keeps the shelves above the insertion point, rebuilds `shown` from their visible parts, and recomputes the rest.
   - *Raw data:* Part 2 must keep the raw shelves, because a skipped title can come back. Part 1 insertion does not need them.
   - *Tests on the spot:* Insert at the top, in the middle and at the bottom. Then insert random shelves and compare with a full rebuild after each step.
2. **Different devices:** The width is an input, so I run part 2 once per width. A cached answer needs the width in its key.
   - One answer for the widest screen is also safe on narrower ones. If the first $W$ titles of all shelves are distinct, then the first $x \le W$ titles are distinct too.
   - The price is that a narrow screen loses titles that it could have shown. For `[1,2,3]` and `[2,3,4]`, a width of 3 leaves only `[4]` on shelf 2, but a width of 1 keeps all of `[2,3,4]`.
   - When a phone turns or a window is resized, I keep the shelves on screen and apply the new width to the shelves below.
3. **Production scale:** First I ask what the state is. One visit serves perhaps hundreds or a few thousand titles, so one session's set is small. The number of sessions is the large part. Any server may receive the next request, so the state cannot live in one process.
   - *Default:* I use an exact set per session in a shared store such as Redis, with an expiry time. An atomic script checks and claims a batch of ids. Adding ids one by one with `SADD` also works, because it reports whether the id was new.
   - *Bloom filter:* One candidate proposed it. A false positive hides a title that the user has never seen. It never shows a duplicate, because a Bloom filter has no false negatives. The size for $n$ items at rate $p$ is $-n \ln p / (\ln 2)^2$ bits. For $n = 1000$ and $p = 0.01$, that is about 9,600 bits, or 1.2 kB. The same ids take 8 kB as raw 8-byte integers, and more inside a real set. The saving matters with very many live sessions. For one page, I prefer the exact set.
   - *Limits of a plain Bloom filter:* It cannot delete an item, so it does not support removing a shelf. The check and the claim must still be atomic.
   - *Alternative:* The server can compute the whole page once and store the finished page. Later scroll requests read slices of it. This removes the claim race, but late changes in ranking do not appear.
   - *When the store fails:* I serve the page without the cross-request rule and let the client drop repeats. A repeated title is a smaller problem than an empty home page.
4. **Remove a shelf:** In part 1, only the titles that the removed shelf kept can move, and each of them goes to the next shelf that has it. This needs the raw shelves, or a map from each title to all shelves that contain it. The returning title must also go back to its original place in that shelf. In part 2, recompute from the removed position down, as for insertion.

**About example 7:** The source prints `[[5],[1,2,3]]` for `[[5,5,1,2],[1,1,1,2,3]]` with $x = 1$. Titles 1 and 2 on shelf 1 come after the visible part, and shelf 1 does not hold them yet. The rules therefore keep both, and the answer is `[[5,1,2],[1,2,3]]`. The source's own code returns the same answer. Cutting every shelf to `x` titles does not explain the printed output either, because shelf 2 would then be `[1]`. The code here follows the rules.

**Pitfalls:**

- Do not start coding after a verbal "yes". Confirm the rule with an input and its output.
- In part 2, count the titles kept on the output shelf. The input index is wrong, because skipped copies would use up visible places.
- Add visible titles to the shelf's own set as well. Otherwise, the hidden part repeats them.
- Do not add hidden titles to the page-wide set. That blocks them on later shelves.
- Create the shelf's own set inside the loop over shelves.
- `list(set(shelf))` loses the order.
- `list.insert` accepts a negative position without an error, so check the position first.
- Do not drop empty shelves, because the output must have one shelf per input shelf.

**How to say it in the interview:**

1. "I will write a tiny page with two shelves and three possible outputs. Which one do you want?" Wait for the answer before you write any code.
2. "So a visible title restricts the whole page, and a hidden title restricts only its own shelf. I will note the rules for ties, empty shelves and short shelves."
3. "The simple way looks back at every earlier title, which is quadratic. Two sets make each check constant time on average: one for visible titles on the page and one for the current shelf."
4. Write the loop and explain each branch while you type. Then trace example 6 aloud, and point at the moment when shelf 2 reaches three titles.
5. "Now I will run tests: the example, an empty shelf, a shelf of only repeats, and a title that is hidden above and visible below."
6. "For production, I would keep this rule on the server after ranking, store one small set per session with an expiry, and make the claim atomic. Would you like to go deeper into devices, insertion or scale?"
