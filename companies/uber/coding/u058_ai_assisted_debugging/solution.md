# u058: AI-assisted debugging round on a small full-stack app, solution

The first half covers the practice app. The talk track and follow-up 1 cover how to run the round, which matters more, because the real app will be different.

**Clarifying questions:**

- Can you show me one failing case, with the starting balances, the action and the wrong result?
- Is the failure repeatable, or does it depend on timing? This separates a logic bug from an overlap bug.
- What should happen for a transfer to the same account, and for a repeated request?
- Does the total of all balances change, or does the money only land in the wrong place?
- May I add tests and logs, and may I change the API, or only the function bodies?
- What exactly may I ask the AI, and will you read the prompt log?

**Brute force:** Read every file from top to bottom, or paste the whole app into the AI and try each suggestion. With $L$ lines and $k$ suspected causes, that means $O(L)$ reading and up to $k$ full rounds of change and test. It wastes the hour, and a changed symptom can look like a fix. The code also has a brute-force fix, which recomputes each balance from all past transfers. It costs $O(n)$ per read for $n$ transfers, and the tests use it as the reference.

**Optimal approach:** State what must be true, and find the first line that breaks it. Two rules cover this app.

1. A transfer never changes the total of all balances.
2. One customer request moves money at most once, by exactly the amount typed.

Each report breaks one of the rules, and the broken rule points to the code.

| Report | Broken rule | Cause in the practice app | Fix |
|---|---|---|---|
| 2, same account | total grows | Both balances are read first. The credit then overwrites the debit with a stale value. | Refuse equal accounts. |
| 3, mistyped target | total shrinks | The debit is saved before the target is checked. | Do every check first, then save both sides in one `write`. |
| 4, one cent missing | amount differs | `int(float("19.99") * 100)` cuts 1998.999... down to 1998. | Build cents from the digits with integers. |
| 5, paid twice | moved twice | The backend ignores `request_id`, and the browser makes a new id for each attempt. | Remember finished ids, and create the id once per transfer. |
| 6, overlapping calls | total changes | Two calls read the same old balance, and the later save hides the earlier one. | Hold one lock from the first read to the last save. |

The backend fix has one shape. Inside the lock, look up the request id, read both balances, run the checks, save both sides with one call, and then record the history and the id. The history and the id are recorded after the save, so a failed save leaves nothing behind.

The browser fix moves one line out of the loop in `broken_client.js`.

```js
async function sendTransfer(post, form, attempts = 3) {
  const body = { ...form, request_id: newRequestId() };  // one id for every attempt
  for (let attempt = 1; attempt <= attempts; attempt++) {
    try {
      const answer = await post("/transfers", body);
      if (answer.status < 500) return answer;
    } catch (error) {
      console.warn("attempt", attempt, "failed:", error.message);
    }
  }
  throw new Error("the server did not answer");
}
```

I ran this client in Node 25 against `serve.py`, with every second reply lost. In a later check, the same three runs with a simulated lost reply and no HTTP server gave the same balances. Two transfers of 19.99 dollars from ana (10000 cents) should leave 6002. I drove the client functions directly, so I have not clicked through `page.html` in a browser.

| Backend | Browser code | ana ends with | Reading |
|---|---|---|---|
| broken | broken | 4006 | three transfers of 1998 |
| fixed | broken | 4003 | three transfers of 1999, so the backend fix alone is not enough |
| fixed | fixed | 6002 | correct |

**Why it is optimal:** A transfer must read the source to check the funds, and it must change two balances. It therefore needs at least constant work, and this version adds only an expected constant amount. Each backend cause has one local fix, and a test fails when that fix is removed. The Python tests do not cover the browser fix, so the Node run above is its only check.

The lock is enough for correctness inside one process. Every read and save of a balance happens while the lock is held, so the transfers run in the order in which they took the lock. That order is the one-after-another order that the problem asks for.

**Complexity:** Let $n$ be the number of finished transfers, and let $k$ be the number of returned entries.

| Call | Time | Memory |
|---|---|---|
| `parse_amount` | linear in the text for normal amounts | small |
| `balance` | expected $O(1)$ | none |
| `transfer` | expected amortized $O(1)$, plus lock waiting | two history lines and at most one request id |
| `history` | $O(k)$ | $O(k)$ for the reply |

Total memory is $O(n)$ plus the accounts.

**Variants:**

- **History feature:** The transfer already knows both new balances, so it appends one line per account inside the same lock. The read walks backward from the end and stops after `limit` lines. The route only turns the entries into dictionaries. In the round, I would first find how an existing route is written and copy its style.
- **Another IDE:** Four actions are enough in any editor. They are searching the whole project, jumping to a definition, running one test and reading the log. Find all four in the first five minutes.

**Follow-ups:**

1. **Prompts:** Good prompts are narrow and name a function or a rule. I would send them in this order.
   - **Locate:** "List the entry points, the routes and the file that saves balances. Do not change anything."
   - **Locate:** "Which function handles POST /transfers, and which functions does it call?"
   - **Hypothesis:** "The function `transfer` should keep the sum of both balances unchanged. List each line where an exception or a second call could break that."
   - **Hypothesis:** "I reproduced it. ana starts with 10000, sends 3000 to ana, and ends with 13000. Which read is stale at the second save?"
   - **Verify:** "Write one failing test for this case, using the style of the existing tests. Do not change the app code."
   - **Change:** "Move the target check above the first save in `transfer`. Change nothing else."

   Each prompt asks for one small thing that I can check, much like a unit test. I would avoid "fix this bug", and I would avoid pasting the full problem and accepting the first answer. The source says that both are marked down.
2. **Checking an AI fix:** I reproduce the failure before I ask, so I have a failing test. I read the change line by line and say what it does. Then I run the failing test and the whole suite. I also undo the fix once to see the test fail again. If I cannot explain a line, I do not keep it.
3. **PostgreSQL and several servers:** A lock in one process no longer protects anything. Put the whole transfer in one database transaction.
   - **Balances:** Lock both rows with `SELECT ... FOR UPDATE`, ordered by account id. Two opposite transfers then lock in the same order and do not wait for each other in a circle. Add `CHECK (balance_cents >= 0)` as a second guard.
   - **Request ids:** Insert the id into a table with a unique constraint, in the same transaction. A second insert waits for the first transaction. It then finds the stored result, or it goes ahead if the first one rolled back.
   - **History:** Insert the two ledger lines in the same transaction, so that the balances and the history cannot disagree.
4. **Finding errors in production:** Run a job that compares each balance with the opening amount plus the sum of its ledger lines. Check also that the two lines of every transfer sum to zero. Log the transfer id, the request id and both balances before and after. Raise an alert on any mismatch, and count the repeated request ids.
5. **Unrelated transfers at the same time:** Use one lock per account, and take the two locks in sorted order of account id. The request id needs its own protection, because two copies of one request must not both pass the check. The transfer counter and the shared dictionaries also need a short lock. I would do this only after a measurement shows that threads wait for the single lock.
6. **Repairing wrong balances:** Stop the cause first. Rebuild the correct balance from trusted records, such as request logs or bank statements. Then add a correcting ledger line for the difference, and never edit old lines. The practice app kept no history, so its old errors could be traced only from outside records.

**How to prepare:** This plan follows the advice on the source page.

- Open an unfamiliar small repository and find one named function in under two minutes, using only AI prompts.
- Practice on broken Python or Node apps with an assistant, and time each attempt.
- Learn three steps by heart: reproduce the failure, guess where the cause is, and check the guess with one small change. The AI may speed up the last two steps. The first step is yours.
- Spend 30 minutes on a small Express and React app with a planted bug. Find its entry points, routes and data layer before you look for the bug.

**Pitfalls:**

- Losing time in an unknown project. The source says that several candidates failed the round this way, so use the first five minutes to learn the layout.
- Preparing only algorithms. The source says that stack traces, logs and a small failing case count for more here.
- Fixing the first cause and stopping. The word "sometimes" can cover several causes, so run every reported case again after each fix.
- Letting the AI skip the reproduction. Without a failing case, there is no proof that a change helped.
- Rounding with `round(float(text) * 100)`. It repairs 19.99, but it is wrong for very large amounts such as `"90071992547409.93"`.
- Adding the lock only around the saves. Both reads must be inside it as well.
- Checking the request id before the lock. Two copies of the request can then both pass the check.
- Remembering a request id before the save succeeds. A failed save would then block the honest retry.
- Keeping the id only inside `sendTransfer`. If all three attempts fail and the customer clicks again, the new click has a new id. A finished product keeps the id with the form until a clear answer arrives. The practice page does not do this.
- Changing many files at once. A small change is easier to explain and to undo.

**How to say it in the interview:**

1. **Minutes 0 to 5, look around:** "I will run the app and find the entry point, the routes and the data layer. I am asking the AI for a map, and I will open each file it names."
2. **Minutes 5 to 15, reproduce:** "I want one failing case with exact numbers. I will write it as a test before I change any code."
3. **Minutes 15 to 25, narrow down:** "A transfer must keep the total unchanged. I will log both balances before and after each save and find the first wrong value."
4. **Minutes 25 to 40, fix and verify:** "My hypothesis is that the second save uses a stale balance. I will make one small change, run the failing test, and then run the full suite."
5. **Minutes 40 to 55, extend:** "The feature needs the same data, so I will follow the pattern of the existing route and test the empty case."
6. **Minutes 55 to 60, close:** "This was the cause, this test guards it, and these risks remain. The AI helped me find code, and I checked each of its claims myself."
