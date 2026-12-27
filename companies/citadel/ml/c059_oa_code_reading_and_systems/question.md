# c059: Code reading and systems theory quiz

**Kind:** ml-fundamentals. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE, SDE. **Level:** full-time experienced hire with a Master's tag in the first version of the source, and no level shown in the second. **Round:** online assessment. **Reported month:** Sep 2026. **Mentions:** 1.

**Difficulty:** The candidate rated question 1 slightly above easy, question 2 medium and question 3 easy. No rating was given for questions 4 to 8.

**Source:** a reported Citadel interview (Sep 2026).

**Second check:** A second check of the source on 26 Dec 2026 shows the same single report. It adds no question text, no code and no answer choices.

## Problem

The assessment opens with eight multiple-choice questions, and two coding problems follow them. You choose answers in this part and write no code.

1. **Python debugging:** You see a faulty Python fragment and three proposed fixes. Exactly one fix is correct, and you pick it.
2. **JavaScript shuffles:** You see three shuffle algorithms. You decide which of them are fair.
3. **JavaScript maximum:** You see three algorithms that return the largest number in a sequence. You compare how much extra space they use.
4. **Systems theory (questions 4 to 8):** You answer five standard questions about caches, message queues, locks and replication control. The report does not say how many questions each topic received.

## Examples

The original fragments and answer choices were not reported. **The practice set below was written for this bank.** It follows the reported formats, and it is not a reconstruction of the real quiz. Give yourself about two minutes per question.

### Practice 1: Python debugging

The function must update the caller's `book` in place and return it. When the caller passes no book, it must start from an empty one.

```python
def apply_ticks(ticks, book={}):
    for symbol, price in ticks:
        book[symbol] = price
    return book

apply_ticks([("A", 10)])   # returns {"A": 10}
apply_ticks([("B", 20)])   # returns {"A": 10, "B": 20}, expected {"B": 20}
```

- **Fix A:** Change the default to `book=None` and add `book = book or {}` as the first line.
- **Fix B:** Change the default to `book=None` and add `if book is None: book = {}` as the first line.
- **Fix C:** Keep the signature and change the last line to `return dict(book)`.

### Practice 2: JavaScript shuffles

Which of these are fair? Treat `Math.random()` as an ideal uniform draw from [0, 1).

```javascript
function shuffleA(a) {
  for (let i = 0; i < a.length; i++) {
    const j = Math.floor(Math.random() * a.length);
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function shuffleB(a) {
  for (let i = 0; i < a.length - 1; i++) {
    const j = i + Math.floor(Math.random() * (a.length - i));
    [a[i], a[j]] = [a[j], a[i]];
  }
  return a;
}

function shuffleC(a) {
  return a.sort(() => Math.random() - 0.5);
}
```

### Practice 3: JavaScript maximum

Give the auxiliary space of each function for a nonempty array of `n` finite numbers.

```javascript
function maxA(a) {
  let best = a[0];
  for (let i = 1; i < a.length; i++) if (a[i] > best) best = a[i];
  return best;
}

function maxB(a, lo = 0, hi = a.length - 1) {
  if (lo === hi) return a[lo];
  const mid = (lo + hi) >> 1;
  return Math.max(maxB(a, lo, mid), maxB(a, mid + 1, hi));
}

function maxC(a) {
  return [...a].sort((x, y) => y - x)[0];
}
```

### Practice 4: Cache

A service reads through a cache. On a miss, it loads the row from the database and stores it in the cache. A writer updates the database and then deletes the cache key. Which event order can leave an old value in the cache after both have finished?

- **A:** The reader hits the cache just before the writer updates the database.
- **B:** The reader misses and loads the old row, the writer updates and deletes the key, and then the reader stores the old row.
- **C:** The writer updates and deletes the key, and then the reader misses and loads the row from the primary.
- **D:** No order can do this, because the delete always comes after the update.

### Practice 5: Message queue

A queue delivers each message at least once. A consumer commits a payment to its database and crashes before it acknowledges the message. Which design applies the payment exactly once?

- **A:** Acknowledge the message before the database commit.
- **B:** Increase the number of retries.
- **C:** Record the message id under a unique constraint in the same transaction as the payment.
- **D:** Use one partition, so that messages stay in order.

### Practice 6: Deadlock

Each transfer thread locks the source account and then the destination account. One thread moves money from X to Y while another moves money from Y to X. Which change removes the deadlock?

- **A:** Always lock the account with the smaller id first.
- **B:** Make both locks reentrant.
- **C:** Replace each mutex with a spinlock.
- **D:** Add more worker threads.

### Practice 7: Distributed lock

A client holds a lease lock for 10 seconds, pauses for 15 seconds, and then writes to storage. A second client took the lock during the pause. Which measure protects the storage from the late write?

- **A:** Make the lease shorter.
- **B:** Check the lease on the client just before each write.
- **C:** Run the lock service on five nodes.
- **D:** Attach an increasing token to each grant, and let storage reject any token older than the newest one it has seen.

### Practice 8: Replica control

Five replicas use strict quorums, and a write needs three acknowledgments. What is the smallest read quorum that overlaps every completed write? How many replicas can be down while both reads and writes still work?

- **A:** The read quorum is 2, and three replicas can be down.
- **B:** The read quorum is 3, and two replicas can be down.
- **C:** The read quorum is 3, and three replicas can be down.
- **D:** The read quorum is 5, and no replica can be down.

## Constraints

- The reported format has eight questions, and only question 1 is stated to have a single correct option.
- Question 2 asks which shuffles are fair, so more than one may qualify.
- The time limit for this version was not reported. The trend guide gives 75 to 90 minutes for software assessments in general.
- Input sizes, array contents and empty-input rules were not reported.

## Variants

No variant was reported, and the second capture adds none. A different assessment for new graduates and interns has two coding problems and no reported quiz section.

## Follow-ups

A multiple-choice quiz has no spoken follow-ups, and none were reported. Two coding problems came next in the same assessment:

- **Queue simulation:** The candidate simulated a system with two queues and kept two or three variables about the latest actions to decide who goes next. The candidate rated it medium to hard. The full rules were not reported.
- **Shortest path:** The candidate described a basic breadth-first search and rated it easy.

The question page also suggests four self-study drills. They are preparation advice, and nobody reported them as quiz questions.

1. Spend 15 minutes on a short Python bug. Trace a failing input, then test three repairs on it and on two boundary cases. Write down why each rejected repair fails.
2. Spend 20 minutes on a shuffle that you believe is fair. List every sequence of index choices for three items and count the resulting orders. Explain why this count is a proof, while many random trials are not.
3. Spend 10 minutes on a table of peak extra memory for a loop, a recursive scan and a copy that is then sorted. Keep the workspace of the engine's sort in its own column.
4. Spend 20 minutes on one failure story for each systems topic: a stale cache read, a duplicate queue delivery, a deadlock and a lagging replica. Give one mitigation for each, and state what it assumes.

An interviewer in practice can push on any systems answer with these four questions:

- How does a stale cache entry become invalid?
- Can a redelivered message repeat an effect?
- Which operations does the lock protect?
- When can a replica serve stale data?

## Assumptions

- **Missing code:** The real fragments are unknown, so the practice set stands in for them. Its bug and algorithms are my choices.
- **Topic split:** The count per systems topic is unknown. The practice set uses one cache, one queue, two lock and one replica question.
- **Fair:** A shuffle of `n` distinct items is fair when each of the `n!` orders has probability `1/n!`.
- **Random source:** `Math.random()` is treated as ideal and independent. The answer bank covers its real limits separately.
- **Space:** Auxiliary space excludes the input array. It includes copies, argument lists and stack frames.
- **Maximum input:** The array is nonempty and holds finite numbers. Empty arrays and `NaN` are handled as separate points.
- **Cache:** The word most likely means an application cache in front of a database. The answer bank also covers CPU caches.
- **Replication control:** The page says replication control, and the earlier record says replica control. The phrase is read as the database term for keeping copies of data consistent. The answer bank also defines the Kubernetes controller with a similar name.
- **Level:** The two versions of the source differ only in whether a level is shown. The drill does not depend on it.
- **Page guidance:** The page states that its hints are general advice and not reconstructed quiz items. They are treated that way here.
- **Scoring:** Negative marking was not reported, so the plan is to answer every question.
