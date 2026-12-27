# j003 solution: Invoice and payment reconciliation

**Clarifying questions:**

- On an ID match, must the amount also agree? The source says that the ID wins alone.
- When two invoices share the amount and the due date, which one wins? I take the first one in the input.
- Can amounts be zero or negative? I accept zero and treat a negative amount as malformed.
- Is the date format guaranteed to be `YYYY-MM-DD`? The answer decides whether text comparison is safe.
- When the memo names an ID that is not in the list, do we go on to the amount rules? I assume yes.
- How many parts are you hoping to see today? Most phone-screen reports treat all three as the bar. One intern report from Dec 2025 said that three were not needed.

**Brute force:** Write one pass per rule. Collect all the invoices that satisfy the rule, sort them by due date, and return the first. Move to the next rule only when the list is empty. With $n$ invoices this costs $O(n \log n)$ time and $O(n)$ space. It is easy to read, and it is a good first version when time is short.

**Optimal approach:** Only the best candidate matters, so sorting is not needed. Give each invoice a rank, which is a pair of the rule level and the due date.

1. Level 0 is an ID match, level 1 is an exact amount match, and level 2 is a match within the tolerance.
2. Test the levels in that order for each invoice, and stop at the first one that fits. An exact amount can then never be labeled as a tolerance match.
3. Keep the invoice with the smallest pair `(level, due date)` while reading the list once.

The key insight is that comparing pairs applies both rules at once. The level decides first, and the date matters only when the levels are equal. Dates written `YYYY-MM-DD` have a fixed width with the largest unit first, so plain text comparison gives calendar order. A strict `<` keeps the earlier row on a full tie.

The payment is split on `", "` at most twice, so every later comma stays inside the memo. A case-insensitive search on the original memo finds the marker and keeps the letter case of the ID.

**Why it is optimal:** Any correct algorithm must read every invoice in the worst case. Suppose none of the invoices match, and the algorithm answers "no match" without reading one row. Changing that row into a match would change the right answer, but the algorithm would still give the old one. The time is therefore $\Omega(n)$, and the single pass meets that bound.

**Complexity:** The time is $O(n)$ for $n$ invoices when lines have bounded length. The extra space is $O(1)$ beyond the input, because the loop keeps only one invoice. In general the time is linear in the total number of input characters.

**Variants:**

- **Part 1 alone:** `reconcile_by_reference` keeps the rows whose ID equals the reference and takes the earliest date. It runs in $O(n)$ time.
- **Same currency preferred:** The rank becomes `(level, other currency, due date, position)`. The value `False` sorts before `True`, so the payment's own currency wins inside a level. Ask whether another currency should match on amount at all, because 1000 cents of USD and 1000 cents of EUR are different amounts of money. The flag `require_same_currency` gives the stricter reading, and I would recommend it for real money.
- **One payment over several invoices:** `distribute_payment` sorts by `(is not the named invoice, due date)` and pays down the list. Python's sort is stable, so input order breaks ties. The time is $O(n \log n)$ and the space is $O(n)$. When only $k$ invoices get paid, a heap lowers the time to $O(n + k \log n)$. The money is conserved, because the applied cents plus the cents left over equal the payment.
- **Integration round:** `reconcile_over_http` uploads the invoice text, matches with the same function, and posts the result. The network call is passed in as `send`, so the tests run without a network. A real sender for the interview looks like this:

```python
import urllib.error
import urllib.request

def http_send(request):
    try:
        with urllib.request.urlopen(request, timeout=10) as reply:
            return reply.status, reply.read()
    except urllib.error.HTTPError as error:  # urllib raises on 4xx and 5xx
        return error.code, error.read()
```

I ran this sender through the full flow against a small HTTP handler in the same process, including one reply with status 500. I did not run it against a real server.

**Follow-ups:**

1. **Show that it works:** Run the six table examples right after the first version. Say the expected sentence before each run, so the interviewer can see that you check it.
2. **Earlier parts still pass:** Keep the old examples as tests and run all of them after every change. The default `forgiveness=0` makes the tolerance test `abs(difference) <= 0`. That test is true only for equal amounts, which level 1 has already taken, so Part 2 behaves as before.
3. **More edge cases:** Try an empty invoice list, a short payment, a memo with commas, and a reference to an unknown invoice. Then try a difference equal to the tolerance and one cent beyond it, a repeated ID, a full tie, and a malformed invoice row.
4. **Exact match with forgiveness on:** The exact match wins, even when a tolerance match is older. An equal amount is stronger evidence than a near amount, and the tolerance exists only to explain a gap. The rank puts level 1 before level 2, so the date cannot reverse that order.
5. **Many payments, one large list:** Build an index once. One dictionary maps each ID to its earliest invoice, and another maps each amount to its earliest invoice. For the tolerance rule, sort the invoices by amount and build a sparse table of the earliest due date over ranges. Two binary searches find the amount range, and the table answers it in constant time. The index costs $O(n \log n)$ to build, and each payment then costs $O(\log n)$. If a payment also closes its invoice, the list changes, and a segment tree that supports updates replaces the sparse table.
6. **Epoch seconds:** Ask for the unit and the time zone first. Convert at the parsing step with `datetime.fromtimestamp(seconds, tz=timezone.utc).date().isoformat()`, and leave the matching code alone. A missing `tz` uses the machine's local zone and can move a date by one day. Check for milliseconds too, because those values are 1000 times larger.
7. **Idempotency ID:** A reply can be lost after the server has done the work, so the client must be able to send the call again safely. The server stores the key with its first reply and returns that reply for a repeat. I hash the inputs, so a restarted process creates the same ID. The cost is that two intended runs on identical input look like one run. If those must differ, create a random UUID once, save it before the first call, and reuse it on every retry. Each step gets its own key, because one key must stand for one request.

**Pitfalls:**

- A plain split on every comma breaks a memo that contains commas.
- Lowercasing the whole memo changes the ID. Finding the marker in a lowercased copy and cutting from the original usually works, but a few letters become longer in lower case. For example, `len("\u0130".lower())` is 2, so the position shifts. A case-insensitive search on the original avoids this.
- If one loop labels an exact amount as a tolerance match, an older near match can beat it.
- A strict bound on the tolerance misses a difference equal to `forgiveness`.
- `str.isdigit` accepts digits from other scripts and characters such as a superscript two. The code allows only the ten ASCII digits.
- Text comparison of dates fails on `2026-9-1`, so the parser checks the width first.
- Floating-point money brings rounding errors. Keep amounts as integers in cents.
- The code trusts the reply shape of my practice contract. In a real integration round, read the API documentation and print the first reply before you parse it.
- `urllib` follows a 301, 302 or 303 reply to a POST by sending a GET without the body, so the sender above can hide a redirect. A reply that stops early raises `http.client.IncompleteRead`, which is not an `OSError`. Handle both before real use.
- The retry loop does not wait between tries. Production code should add a growing delay with some randomness.

**About the round:** Integration reports usually finish 2 to 3 of the 4 parts in 60 minutes, and Part 3 with clean code is a strong signal. Date handling takes more time than people expect, and one candidate lost over 10 minutes to a mix of epoch seconds and ISO dates. Interviewers look for tests that you add on your own. To prepare, write helpers for ISO dates, for amounts within a tolerance, and for grouping invoices by customer and currency. Then build a small command-line tool that POSTs JSON with a bearer token, reads the reply and prints a repeatable ID.

**How to say it in the interview:**

1. "I will restate the rules. An ID match wins, then an exact amount, then an amount within the tolerance, and the earliest due date wins inside each level."
2. "I have a few questions about ties, zero amounts, and references to unknown invoices. I will write my assumptions at the top."
3. "I will parse first, with one helper for the payment and one for the invoice, so that the matching code never touches raw text."
4. "Each invoice gets a pair of level and due date, and I keep the smallest pair in one pass. That is linear time, and any correct solution has to read every invoice."
5. "I will run the earlier examples again after each new part, and then test the tolerance boundary and an exact match against an older near match."
6. "For the HTTP version I will keep this function as it is, wrap it with calls that carry the authorization header, and use one key per step so that retries are safe."
