# h002: Code review of several pull requests, solution

The source shows no diff, so every line number below refers to this bank's practice files. I ran PR 1, PR 2 and PR 3 and confirmed the failures that are marked "confirmed". The Java class was not compiled or run, because this machine has no Java runtime.

**Clarifying questions:**

- How much discussion do you want while I write? One candidate advised settling this at the start, because some interviewers prefer quiet writing.
- Where does this code run: one process or many, with threads or with asyncio, and how many servers?
- Who calls it, and what does the caller do with `None` or with an exception?
- Is it already live? This decides whether a signature or a stored format may change.
- For money: what is the unit, and what happens when the job runs twice?
- Do you want me to touch every pull request, or go deep on fewer?

**Brute force:** Start at line 1 and comment on everything in the order of the file. With $L$ lines and $c$ review areas this costs about $L \cdot c$ checks, and every line gets the same attention. A naming nit on line 4 then uses the minutes that the race on line 30 needed. The source calls this the weak review.

**Optimal approach:** Use two passes per pull request, and write the most serious findings first.

1. **Context pass (about 2 minutes):** Read the description and the public functions. Write one paragraph that says what the change does and which failure worries you most.
2. **Risk pass:** Find the lines that touch shared state, money, time, the network or a loop boundary. Check them against the list correctness, concurrency, errors, tests, observability, API, docs.
3. **Label each comment:** Use `blocker`, `non-blocking`, `nit` or `question`. Give the line, the failing input, the effect on a user, and a suggested fix.
4. **Ask before you accuse:** When a bug depends on how the code is deployed, write a `question` that says what follows from each answer.
5. **Close with a verdict:** Name the comments that must be fixed and the tests that would have caught them.

The key insight is that a bug is a pair: a line and a situation. Reading a line alone shows little. Asking "what if two threads are here", "what if this call times out", and "what if this runs twice" is what exposes it.

A time plan for 60 minutes is 3 minutes of setup, 12 for PR 1, 18 for PR 2, 22 for PR 3 and 5 for the wrap-up. PR 4 replaces another one when the round is in Java.

## Model review, PR 1

**Summary:** This change adds paging, a pager count and a rating summary to the host dashboard. My main worry is that the default list on line 4 carries state from one request to the next, so listings vanish for later users. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 4 | blocker | `seen_ids=[]` is created once, when the function is defined. Every later request in the process sees the ids of earlier requests. The second identical call returns an empty page (confirmed). Create a local set inside the function. |
| 8 | blocker | `is not` compares object identity. The city comes from JSON, so an equal string is a different object and every listing is skipped (confirmed). Use `!=`. |
| 13 | blocker | The header says that pages start at 1, but `page * page_size` skips the first page. Use `(page - 1) * page_size`. |
| 14 | blocker | A slice already excludes its end, so `- 1` loses one listing per page. With five listings and size 2, page 1 shows only listing 3 (confirmed, together with line 13). |
| 20 | blocker | Exactly 20 listings give 2 pages, and 0 listings give 1 page (confirmed). Round up with `(total + page_size - 1) // page_size`. |
| 26-27 | blocker | `except Exception: pass` turns bad data, such as ratings stored as text, into "no rating". Check for the empty list and let the other errors surface. |
| 32-35 | blocker | `rated` is a generator. `list(rated)` consumes it, so `max` sees nothing and the top listing is `None` every time (confirmed). The `default` hides the mistake. Make one loop, or keep a list. |
| 4 | non-blocking | Nothing validates `page` or `page_size`. After the fixes for lines 13 and 14, page 0 would return an empty page without an error, and page -1 would count back from the end of the list and could return the wrong rows. Raise an error, and set a maximum size at the API edge. |
| 7 | non-blocking | The function filters the full list for each page. This is fine for one host. If the list can be large, move the filter and the limit into the query. |
| 4 | question | Does the caller guarantee a fixed order? Without one, a listing can move between pages while the user clicks. |
| 10 | nit | `in` on a list is a linear scan. The local set from the first comment solves this too. |
| 32 | nit | The name `l` looks like `1`. `listing` is clearer. |
| all | blocker | There are no tests. Three would catch most of this: page 1 of a short list, the same call twice, and a summary with one rated listing. |

## Model review, PR 2

**Summary:** This job sends money to hosts every night and retries when the provider fails. My main worry is a timeout after the provider has already paid: the retry carries a new idempotency key, so the host is paid twice. The opposite error is there too, because the job marks a payout as paid when every attempt failed. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 30 | blocker | `uuid4()` runs again on each attempt, so the provider treats every retry as a new payout. Build the key from the payout id. It must also stay the same when the job is run again tomorrow. |
| 42-43 | blocker | The result of `send` is ignored. After three timeouts the status still becomes `paid` (confirmed), so the host gets nothing and no one is told. |
| 34-36 | blocker | Every exception disappears and the caller gets a silent `None`. Catch only network errors. Raise one error for "refused" and another for "unknown", because the two need different follow-up. |
| 27 | blocker | There is no `timeout=`. The `requests` library waits without a limit by default, so one stuck connection can stall the whole job. |
| 10 | blocker | Money is a float and `int` cuts off the remainder. A price of 19.99 for one night with no fee gives 1998 cents (confirmed). Use integer cents and basis points, and write down the rounding rule. |
| 15 | blocker | `now()` is naive local time, while `check_in` is in UTC. The job pays hours early or late, depending on the machine. Use datetimes with a time zone and pass `now` in, so that a test can set it. |
| 41 | blocker | This prints the whole payout, which may include bank details. Log the payout id and the outcome through the logger. |
| 25-35 | non-blocking | A 400 is retried although it will fail again, and all three tries happen at once. Retry only unclear failures, with a growing wait and some jitter. |
| 32 | non-blocking | Only 200 counts as success, so a 201 would be sent again. |
| 29 | non-blocking | The body is the whole internal record. Send only the fields that the provider needs. |
| 39 | question | Nothing here calls `is_payout_due`. Who filters the list? |
| 39 | question | Can two copies of the cron job overlap? The status lives in a dict, so where is it saved, and what happens after a crash halfway through? |
| 39 | non-blocking | Please count paid, rejected and uncertain payouts, and alert when a payout stays uncertain. |
| 8 | nit | `nightly_rate` does not show its unit. `nightly_cents` does. |
| all | blocker | "Tested by hand" does not cover the failure path. I want a fake provider that pays and then loses the reply, and a test that one payment exists afterward. |

## Model review, PR 3

**Summary:** This change reserves nights in the memory of a web server while a guest pays. My main worry is the design. There are twelve servers and each has its own dictionary, so two guests on different servers can hold the same night. No lock inside one process can fix that. The claim on a night must live in the shared database, under a unique key on listing and night. I would settle this before going line by line.

| Line | Label | Comment |
|---|---|---|
| 13 | blocker (design) | The state is local to one process. It also disappears on every deploy. Store the claims in the main database with the primary key `(listing_id, night)`. |
| 20-31 | blocker (design) | `place_hold` never looks at existing bookings. After a booking is confirmed, its hold still expires, and the nights look free again ten minutes later. |
| 28-30 | blocker | This is a check followed by an act, with no lock around it. Two threads can both see a free night, and the second write replaces the first. The lock exists, but only `confirm` uses it. |
| 28 | non-blocking | A guest who retries after a lost reply is refused by their own live hold (confirmed). Treat a hold of the same guest as free, and renew it. |
| 26-30 | blocker | When the third night is taken, the first two stay held by a guest who was told no (confirmed). The hold must take all nights or none. |
| 26 | blocker | `+ 1` also holds the check-out day, so the next guest cannot arrive on that day (confirmed). |
| 33-36 | blocker | `confirm` does not check that this guest still holds the nights. A payment that takes eleven minutes books nights that another guest may hold by then. |
| 35-37 | blocker | If `save_booking` raises, the lock is never released (confirmed), and every later `confirm` on that server waits without end. Use `with self.lock:`. |
| 36 | non-blocking | The lock is held during a database call, so one slow write blocks every other confirmation on the server. |
| 39-42 | blocker | Deleting from a dictionary while looping over it raises `RuntimeError` (confirmed). If the background thread does not catch it, the thread ends and cleanup stops without a message. |
| 46 | blocker | `mailer.send` is a coroutine function and it is never awaited. No message goes out (confirmed). |
| 52 | blocker | The task has no owner. The event loop keeps only a weak reference to it, so it can vanish before it finishes, and its exception is not handled. Gather the tasks and report the failures. |
| 22, 30 | question | `time.time()` can jump when the system clock is corrected. For state shared between servers I would use the clock of the database. Is that available? |
| 13 | non-blocking | `holds` is a class attribute, so all instances share one dictionary while each has its own lock (confirmed). With one instance per process this mostly hurts the tests. It belongs in `__init__`. |
| 24 | non-blocking | A stay with check-out before check-in passes the loop zero times and returns `True`. Reject it. |
| 24 | question | What does the caller do when the answer is `False`? If it needs to say which nights are taken, a richer result is better, and it is cheaper to add now than later. |
| all | blocker | "Will add tests later" does not work for a change whose purpose is to stop a race. I want two service instances, several threads, one night and exactly one winner. |
| all | non-blocking | Please count refused holds, expired holds and failed confirmations. A guest who paid but lost the hold needs an alert and a refund path. |

## Model review, PR 4 (Java)

**Summary:** This class prices a stay and caches the nightly rate in one instance that all request threads share. My main worry is a wrong price that nobody notices. An `int` overflows for currencies with large minor-unit amounts, and two shared objects are not thread safe. I would request changes.

| Line | Label | Comment |
|---|---|---|
| 29 | blocker | The math is in `int`, whose limit is 2,147,483,647. A rate of 5,000,000 rupiah is 500,000,000 minor units, and five nights give -1,794,967,296. Use `long` with `Math.multiplyExact` and `Math.addExact`. |
| 19 | blocker | `==` on two `Integer` objects compares references. Values from -128 to 127 are cached, so small test ids pass and real ids fail. Use `equals`, or take primitive ids. |
| 8 | blocker | `SimpleDateFormat` is not thread safe, and it is static. Parallel requests can parse each other's dates. Use `LocalDate` with `DateTimeFormatter`. |
| 25 | blocker | A day is not always 24 hours. In a US time zone, 7 to 9 March 2026 is 47 hours, so the division gives 1 night. Use `ChronoUnit.DAYS.between` on `LocalDate` values. |
| 30-31 | blocker | Every failure becomes `null`. A caller that unboxes it gets a `NullPointerException` far from the cause. Reject bad dates with one exception, and let a failed rate call surface as another. |
| 9, 26-28 | blocker | A plain `HashMap` is changed by many threads. The check and the put are also two separate steps. |
| 27 | blocker | The cache never expires, so a host who changes the price keeps the old one until a restart. Does the rate also depend on the date? If it does, the key is wrong too. |
| 23 | non-blocking | The parser is lenient, so 31 February becomes 3 March. Check-out before check-in gives a negative price. |
| 17 | question | Changing the return type from `Integer` to `long` breaks callers. Who uses this class today? If it is new, change it now. |
| 20 | question | Is zero right for a host who is viewing the page and not blocking dates? |
| all | blocker | There are no tests. I want a large price in a currency with big minor-unit amounts, ids above 127, a stay across a clock change, and parallel calls. |
| 30 | non-blocking | Nothing is logged when a quote fails. Please count failed quotes and log the listing id with the cause. |

This is the corrected method. It was not compiled or run here. `RateClient` changes its return type to `long`.

```java
import java.time.LocalDate;
import java.time.temporal.ChronoUnit;

public final class QuoteService {
    private final RateClient rates;

    public QuoteService(RateClient rates) {
        this.rates = rates;
    }

    /** Returns the total in minor units. Throws DateTimeParseException for a bad day. */
    public long quote(long listingId, long hostId, long viewerId,
                      String checkIn, String checkOut, long cleaningFee) {
        long nights = ChronoUnit.DAYS.between(LocalDate.parse(checkIn), LocalDate.parse(checkOut));
        if (nights < 1) {
            throw new IllegalArgumentException("check-out must be after check-in");
        }
        if (viewerId == hostId) { // safe now, because both are primitives
            return 0;
        }
        // The cache is gone. If a measurement shows that it is needed,
        // add one that is thread safe and has an expiry time.
        long nightly = rates.nightlyMinorUnits(listingId);
        return Math.addExact(Math.multiplyExact(nightly, nights), cleaningFee);
    }
}
```

**Why it is optimal:** This is an argument about the order of comments, and it is not a proof about the grade. Assume that each finding has a severity and takes about the same time to write, and that time can run out at any moment. If you write findings from most to least severe, then after any $k$ comments you hold the $k$ most severe ones that you found. No other order can hold a more serious set of $k$. The opening summary follows the same logic, because it records the worst risk before anything else.

**Complexity:** The review itself is $O(L)$ reading for $L$ lines, plus deeper checks on the few risky lines. These are the costs of the corrected code:

| Code | Time | Extra space |
|---|---|---|
| `search_listings` for $n$ listings | $O(n)$ expected | $O(n)$ |
| `dashboard_summary` for $r$ ratings in $n$ listings | $O(n + r)$ | $O(1)$ |
| `send` with $a$ attempts | at most $a$ requests, plus the waits between them | $O(1)$ |
| `place_hold` and `confirm` for $k$ nights and $m$ stored claims | $O(k \log m)$ through the primary key | $O(k)$ |
| `sweep` for $m$ claims | $O(m)$, because `expires_at` has no index | $O(1)$ |
| `notify_guests` for $g$ guests | $g$ sends at the same time | $O(g)$ |

**Variants:**

- **Java in place of Python:** The areas to check stay the same, but the traps change. Look for `==` on boxed values, `int` overflow, `SimpleDateFormat`, a shared `HashMap`, a `null` return, and a resource opened without try-with-resources.
- **One larger diff:** Spend the first five minutes on a map of the change. List the files, say which one holds the risk, and tell the interviewer that you will start there. Suggest a split when one part could ship alone.
- **Four pull requests:** Give each one its summary and its blockers first. Return for the smaller comments if time is left.
- **A well-known exercise:** Review the code on the screen, even when it looks familiar. The planted bugs may differ from the version that you practiced.
- **The rewrite:** `solution.py` holds it. PR 3 changes the most. One table has the primary key `(listing_id, night)`, an expiry time marks a hold, and `NULL` marks a booking. SQLite stands in for the main database. In PostgreSQL, `BEGIN IMMEDIATE` does not exist. An `INSERT ... ON CONFLICT` with a condition on the expiry time does the same job, and you compare the number of written rows with the number of nights. Insert the nights in sorted order there, so that two overlapping requests do not deadlock.

**What the source says about grading and practice:**

- **Signal:** The grade has roughly three parts. They are the visible bugs, the design concerns raised before the nits, and questions about the runtime before a claim.
- **Labels:** The source says that the four labels match how the company reviews code internally, and that using them comes across as senior.
- **Often missed:** The source lists shared mutable state, retries without idempotency, off-by-one paging, swallowed exceptions, and `None` where a value is expected. It also lists datetimes without a zone, integer overflow in cost math, and no test for the failure path. The four practice files plant all of these.
- **Language:** Most people pick Python, because more practice material exists for it.
- **Public recap:** A senior candidate's public recap of this round is well known, and interviewers assume that you have read it. The source advises reading it twice.
- **Practice:** Review four or five medium open source pull requests without looking at the comments, and then compare. Also generate a 200-line change with a planted race, a swallowed exception, an off-by-one error and a missing test, and review it in 30 minutes.

Other Python traps that the source names or that fit the same round:

| Trap | What to write |
|---|---|
| `with sqlite3.connect(path) as db:` | This commits or rolls back, but it does not close the connection. Close it yourself. |
| A context manager with no `try/finally` around `yield` | The cleanup is skipped when the body raises. |
| An `async def` that calls a blocking function | It stops the whole event loop. Use an async client or `asyncio.to_thread`. |
| A check, then `await`, then an act | Another task can run at the `await`, so asyncio code has races too. |

**Follow-ups:**

1. **One comment on PR 3:** I would keep the design comment on line 13. The state is in one process, but the promise covers twelve servers. If the author fixes every other line, two guests can still hold the same night. Moving the claim into a table with a unique key also removes the race, the lock leak and the loop bug.
2. **"The provider is reliable":** I would agree that it is rare and describe one concrete sequence. The provider pays, the reply is lost on the network, our client times out, and the retry has a new key. The provider did nothing wrong, and the host is still paid twice. The fix is one line, and I would offer the test that shows the problem.
3. **Verdicts:** I would request changes on all four. In PR 1 the feature does not work on its first page. PR 2 can lose or double money. PR 3 needs a new design. PR 4 can show a wrong price. I would also say what is good, such as the small functions in PR 1 and the injected HTTP client in PR 2.
4. **Tests to ask for first:** I would ask for one test per blocker, starting with the failure path. The first three are a lost reply that must not pay twice, two servers that compete for one night, and the same search called twice.
5. **Rolling out PR 3:** Create the table first. Copy existing bookings into it, and have the booking path write to both places. Compare the two for a while and count the differences. Then make the table the one that decides, behind a flag, for a small share of listings. Remove the old path at the end. Each step can be undone.
6. **The smallest safe version tonight:** For PR 2, use the stable key, a timeout, a status that follows the real result, and integer cents. Pass a UTC time and stop printing bank data. The backoff and the metrics can follow tomorrow. For PR 3, I would not ship the in-memory version, because it claims a protection that it does not give.

**Pitfalls:**

- Do not spend the first ten minutes on names and formatting.
- Do not only talk. The written comments are what gets graded.
- Do not write "this is racy" and stop. Name the two threads, the line where each one is, and the result.
- Do not claim a bug that depends on the deployment without asking about the deployment.
- Do not label everything `blocker`. When every comment is a blocker, the label carries no information.
- A retry with a stable key is safe only while the provider remembers the key. Check how long that is, because an uncertain payout may be sent again days later.
- Do not catch a broad database error in `place_hold`. A missing guest id raises the same `IntegrityError` class as a taken night, so the caller would read a bug as "taken". The solution counts the inserted rows instead.
- A finite timeout does not say that the payment failed. The outcome is unknown until the provider answers for that key.
- Two datetimes with the same `ZoneInfo` subtract as wall-clock times in Python, so a clock change is ignored. The solution converts both to UTC first for this reason.

**How to say it in the interview:**

1. "Before I start, would you like me to talk as I go, or mostly write? And how is this deployed?"
2. "I will read the description and the public functions first, and then write a short summary with my biggest concern."
3. "This change holds nights in memory while a guest pays. My main worry is that twelve servers do not share that memory. I am marking it as a blocker on the design."
4. "Now I go from the top. Here are two threads on line 28. Both see a free night, and both write on line 30. I will note the sequence and suggest a unique key."
5. "This one depends on context, so I am writing it as a question: can two copies of this job overlap?"
6. "To close: I would request changes. These are the blockers, this is the first test I would ask for, and the rest can come in a later change."
