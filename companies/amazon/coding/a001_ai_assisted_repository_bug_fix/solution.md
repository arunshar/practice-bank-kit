# a001: solution

This round is an online assessment, so nobody interrupts you. The useful skill is a debugging loop that you can repeat for each failing test. The code in `solution.py` shows what a correct version of each reported service looks like.

**Clarifying questions:** No interviewer is present, so look for these answers in the repository.

- Which command runs the tests, and does the suite start at all?
- What does the README promise for each function, status code and message?
- Do the test names mention behaviors that the prompt leaves out?
- Can the assistant see the whole project or only the open file?
- Does the task need a push or a submit step at the end?

**Brute force:** You ask the assistant to rewrite whole files, or you add prints and rerun until something changes. Suppose the request passes through $m$ steps between the test and the stored data. Checking the steps one after another takes up to $m$ checks per bug. A full rewrite also adds changes that no failing test asked for, and you must review all of them.

**Optimal approach:** You use the failing test to choose the smallest piece of code to read. The key insight is that a request passes through a chain: route, handler, service, model, store, response. The data is right at the start of the chain and wrong at the end, so you can check the middle and drop half of the chain each time.

1. **Orient (5 minutes):** Read the README and every test name. Run the suite once and write down which tests fail.
2. **Reproduce (10 minutes):** Run one failing test alone. Write one sentence with the expected value and the actual value.
3. **Localize:** Check the value at the middle of the chain. Ask the assistant for the file, function and line range, and then read those lines yourself.
4. **Patch:** Make the smallest change that meets the README. Look for the same mistake in sibling functions.
5. **Retest:** Run the one test and then the whole suite. Keep the change only if no passing test broke.
6. **Finish (last 10 minutes):** Run everything again in the sandbox, try each listed behavior by hand, and submit. Keep at least 5 minutes for this.

A short prompt is enough for step 3:

```text
Here is one failing test, its output, and the file it calls.
The README says: <one sentence>.
Name the function and line range that break this rule.
Then propose the smallest patch, and do not change the tests.
```

**Repair of the practice repository:** All six checks fail at first. The table shows the real results of `check_loans.py` after each patch, applied in this order.

| Patch in `loans.py` | Defect type | Checks that pass |
|---|---|---|
| `create_loan`: call `store.save_loan(loan)` before the return | missing state update | 3 of 6 |
| `list_loans`: keep a loan when `user in (loan["borrower"], loan["lender"])` | inverted comparison | 4 of 6 |
| `fund_loan`: compare the balance with `loan["amount"]`, where the code compares it with 0 | wrong threshold | 5 of 6 |
| `repay_loan`: return 400 when the balance is below the amount, before any money moves | missing check, not listed | 6 of 6 |

The third row matches the source, where 5 of 6 tests pass after the listed fixes. The last bug is easy to find if you ask where else money leaves an account.

```python
    if store.balances[borrower] < loan["amount"]:
        return 400, {"error": "Insufficient balance"}
```

**Why it is optimal:** Take a chain of $m$ steps with one first bad step, and let each check answer only "good so far" or "already bad". With $k$ checks there are at most $2^k$ different answer patterns, and $m$ possible locations must be told apart. So the worst case needs at least $\lceil \log_2 m \rceil$ checks, and halving the chain reaches that number. The argument covers one bug in one chain. It does not cover a test that hides several defects, so you rerun after every patch.

For the code, a search or recommendation over an unindexed list of $n$ movies must look at every movie, because a skipped movie could be the best match. The scan part is therefore as small as it can be in the worst case.

**Complexity:** Let $n$ be the number of stored records that a call looks at.

| Code | Time | Extra space |
|---|---|---|
| Loan create, fund, repay | $O(1)$ expected | $O(1)$ |
| `list_loans`, `list_comments`, `my_cars`, `my_posts` | $O(n)$ | size of the reply |
| `RateLimiter.allow` | $O(1)$ amortized | up to `limit` times per user |
| `find_banned_words` | $O(L + B)$ expected for text length $L$ and total banned length $B$, plus sorting the hits | $O(L + B)$ |
| `add_movies` | $O(a + s)$ expected for $a$ new ids and a list of size $s$ | $O(a + s)$ |
| `recommend_movies` | $O(n \log n)$ with few genres per movie | $O(n)$ |
| `search_movies` | one substring check per field, then $O(r \log r)$ comparisons for $r$ matches | $O(r)$ |
| `add_movie` for notifications | the total number of followers of the cast | the same |

A size-10 heap would lower the recommendation step to $O(n \log 10)$ comparisons. The full sort is easier to read, and it is fast enough here.

**Variants:** Each line gives the likely defect and the rule that fixes it.

1. **Password reset:** Store the code together with `generated_at`, and reject only when `now > generated_at + 30`. Write the new password back to the profile. Repair the undefined names in the test and URL file first, because no test can run before that.
2. **Rate limit and blocklist:** Keep the accepted times of each user, and drop those that are `window_seconds` old or older. Put the check in middleware so that every route gets it.
3. **Fraud scoring:** Six wrong numbers fail in different ways. Write one test on each side of every threshold, and change one input at a time. My weights make one pair add up to exactly 60, so the tests also check the final comparison.
4. **Issue creation:** Validate, create the id, save, and only then return 201.
5. **Comments:** Check that the comment is stored and carries its issue id. Return 401 before 403, because you must know the user before you can compare owners.
6. **Review moderation:** Route both add and edit through one `_moderate` function. The easy mistake is to fix only the add path. Save the count before you return 403.
7. **Watch lists:** Run every existence and duplicate check before the first write. A bulk add that stops halfway leaves a partly changed list.
8. **Recommendations:** Handle the three signals separately. A rating of exactly 5 belongs to the low group. The code uses exact fractions, so an average of 7.5 with the 1.2x boost ties with 9.0.
9. **Search:** Convert both sides to the same case, filter unpublished movies, and then sort. `casefold` handles more letters than `lower`. In Java, use `toLowerCase(Locale.ROOT)`.
10. **C++ engines:** Test the parser alone before you read the policy rules, because a wrong field makes a correct rule look broken. The source gives no C++ code or rules, so I wrote only a Python model and no C++.
11. **Notifications:** Collect the followers of all cast members in a set, so that nobody gets the same movie twice. Test through the UI as well, since the Java tests miss some listed bugs.
12. **Blog posts:** Read `request.data`, reject a body that is not an object, validate the three required fields, fill the defaults, and attach the user before you save. Compare your JSON with the test's expected keys one by one.
13. **Car rental:** Filter by owner, insert the new car into the store, and write the edit back. In Node, check that the save call is awaited.

For the framework and Mongoose versions, learn how to run one test and set a breakpoint before you edit. In Mongoose, changing a document in memory does not store it. Check for a missing `await doc.save()`, and check whether an update call returns the old document because the `new: true` option is absent.

**Follow-ups:**

1. **Accepting a patch:** I read the diff line by line and explain each change with a README rule. I check that it does not edit tests, catch errors silently or touch unrelated code. Then I run the failing test, the full suite, and one boundary case that I chose myself.
2. **Twelve minutes left:** I try each listed behavior by hand, because the tests may not cover all of them. Then I reread the README for promises without a test, and I check sibling functions for the same defect. I stop editing with 5 minutes left and do the last run.
3. **The suite does not start:** I read the first error, not the last one. It is often a missing package, an undefined variable or a bad import in a fixture. I fix only the setup, leave the assertions alone, and note the change.
4. **Concurrent funding:** Both requests can read the same balance, pass the check and then overdraw the account. I would put the check and the write in one database transaction. A conditional update such as `UPDATE accounts SET balance = balance - :a WHERE id = :u AND balance >= :a` works, and one affected row means success. The loan status needs the same guard.
5. **Password reset in production:** The code must go to the user by email or text and never appear in the API reply. I would use a cryptographic random source, limit the number of guesses, and store only a keyed hash of the code. The reply should be the same for known and unknown users. Passwords need a slow hash with a much higher cost than the 1,000 rounds in this stand-in.
6. **Ten servers:** Each server would count alone, so a user could get up to ten times the limit. I would keep the counters in a shared store and make the check and the insert one atomic step. I would also decide whether requests pass or fail when that store is down.

**Pitfalls:**

- Fixing only the front end fails, because the tests read the API's status code and message.
- A handler can return 201 with a correct body although nothing was saved. Read the record again to check.
- `==` against `!=`, and `<` against `<=`, are the most common planted defects. Test the exact boundary value.
- Money must not move before all checks have passed.
- `True` equals 1 in Python, so it can match the record with id 1. The code checks the type first.
- Editing an assertion to make a test pass hides the bug. Repair a fixture only when the fixture itself is broken.
- One failing test can hide several defects, so a new error message after a patch may be progress.
- The last run in the sandbox and the push take time. A fix that you did not submit does not count.

**How to say it in the interview:** The assessment itself is silent. Use this track when a later round asks how you debug or how you work with AI tools.

1. "I start with the README and the test names, because they define the expected behavior."
2. "I reproduce one failure at a time and state the expected and the actual value."
3. "I check the data in the middle of the request path, and that tells me which half to read."
4. "I ask the assistant for a location and a small patch, and I read the diff before I accept it."
5. "I rerun the single test and then the full suite, and I look for the same mistake in nearby functions."
6. "At the end I check the behaviors that no test covers, and I keep time for the final run and the submission."

**What the source leaves open:** The notes disagree about how much the assistant helps, so practice for the weaker version. The SDE II report says that the assistant was of little use and that reading the README mattered most. Passing 4 of 6 tests has still led to recruiter contact, so submit partial work.
