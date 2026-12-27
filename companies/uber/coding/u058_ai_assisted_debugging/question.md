# u058: AI-assisted debugging round on a small full-stack app

**Kind:** coding | **Topic:** AI-usage and collaboration probes | **Roles:** SWE | **Level:** untagged on the question page, Senior and above in the trend guide | **Round:** virtual onsite coding, 60 min | **Difficulty:** medium | **Reported:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). The page describes the round, one failing scenario and the prompting advice. It shows no app code and does not name the bug, so the practice app in this folder is mine.

## Problem

**The round as reported:** You work in an IDE hosted by HackerRank. It has a built-in AI assistant, and you are allowed to use it. A small app with a frontend and a backend is already loaded, often with a feature that moves money, and you can run it in the browser. The interviewer describes something that goes wrong, and you must find the cause and fix it. The reported scenario is that transfers between accounts sometimes end with the wrong balance. You may then be asked to add a small feature to the same code. The interviewer also grades the record of your prompts to the AI.

**The practice app:** This folder holds a small money-transfer app that is broken on purpose.

| File | Role |
|---|---|
| `broken_app.py` | the backend: amounts, accounts, transfers and request routes |
| `broken_client.js` | the browser code that sends a transfer and tries again when no answer arrives |
| `page.html` | the page with the form and the balances |
| `serve.py` | a local server that joins the three |

**Setup:** Copy `broken_app.py` over `exercise.py`, and do your work there. Start the app from this folder with `python3 serve.py exercise`. The option `--lose-every 2` carries out every second transfer request but loses its reply. The option `--read-delay 1` makes each balance read take one second. Run the tests with `practicebank test u058` from the top of the bank.

**Your task:**

1. Customers report that balances are sometimes wrong after a transfer. Reproduce each report in the examples, find its cause and fix it. One report needs a change in the browser code as well as in the backend.
2. Add the missing feature, which is the history of one account (variant 1).
3. Use an AI assistant as a helper, and keep a log of your prompts.

**Intended behavior of the backend:** All money is a whole number of cents.

- `parse_amount(text)` turns a typed dollar amount such as `"12"`, `"12.5"` or `"12.50"` into cents. Any other form raises `ValueError`.
- `Ledger(store=None)` uses the given store, or a new `MemoryStore`. A store has `read(account_id)`, which returns the cents or `None`. It also has `write(balances)`, which saves every balance in the dictionary, or raises and saves none of them.
- `open_account(account_id, opening_cents=0)` opens an account. A used id raises `ValueError`.
- `balance(account_id)` returns the cents. An unknown id raises `UnknownAccount`.
- `transfer(source, target, cents, request_id=None)` moves the money and returns the transfer id, which counts 1, 2, 3 and so on. It raises `UnknownAccount` for a missing account and `InsufficientFunds` when the source holds less than `cents`. A call that raises changes nothing.
- A repeated `request_id` with the same source, target and cents returns the first transfer id and moves nothing. The same `request_id` with other details raises `RequestConflict`.
- Calls may overlap in time. The result must match some order in which the calls run one after another.
- `handle_request(ledger, method, path, body=None)` returns a status and a reply dictionary, as this table shows.

| Request | Success reply |
|---|---|
| `GET /accounts/<id>` | 200 with `account` and `balance_cents` |
| `POST /transfers` with `from`, `to`, `amount` (text in dollars) and an optional `request_id` | 201 with `transfer_id` |

An error reply is a dictionary with the single key `error`. The status is 400 for bad input, 404 for an unknown account or route, and 409 for too little money or a reused request id.

## Examples

The scenario "transfers sometimes leave the wrong final balance" comes from the source. All seven examples are mine. The "broken app" column says what the practice app does today.

| Example | Start (cents) | Action | Expected | Broken app |
|---|---|---|---|---|
| 1 | ana 10000, bo 5000 | `transfer("ana", "bo", 3000)` | returns 1, ana 7000, bo 8000 | correct |
| 2 | ana 10000 | `transfer("ana", "ana", 3000)` | `ValueError`, ana 10000 | ana 13000 |
| 3 | ana 10000 | `transfer("ana", "boo", 3000)`, where "boo" is a typing mistake | `UnknownAccount`, ana 10000 | the error is raised, but ana holds 7000 |
| 4 | none | `parse_amount("19.99")` | 1999 | 1998 |
| 5 | ana 10000, bo 0 | `transfer("ana", "bo", 3000, "r1")`, called twice | both return 1, ana 7000, bo 3000 | ana 4000, bo 6000 |
| 6 | ana 10000, bo 10000, cy 0 | ana sends 1000 to cy while bo sends 2000 to cy | ana 9000, bo 8000, cy 3000 | cy can end with 1000 or 2000 |
| 7 | ana 10000, bo 0 | ana sends 3000 to bo, bo sends 500 to ana, then `history("ana")` | `(2, "bo", 500, 7500)`, then `(1, "bo", -3000, 7000)` | not written yet |

## Constraints

The source gives no limits. These are mine.

- The round lasts 60 minutes.
- Amounts are at least 1 cent. Python integers have no fixed upper size.
- One server process handles all requests, and it may use many threads.
- Use only the standard library.

## Variants

1. **New small feature (from the source, which does not name one):** My choice is `history(account_id, limit=None)`. It returns the transfers of one account as `HistoryEntry(transfer_id, other_account, change_cents, balance_after)`, newest first. `change_cents` is negative for money sent. `limit` caps the number of entries. Add the route `GET /accounts/<id>/history`, which replies 200 with `account` and `entries`. Each entry is a dictionary with the four field names.
2. **Another IDE (from the source):** The tool differs between teams and may not look like Cursor. Practice finding files, searching and running tests without shortcuts that belong to one editor.

## Follow-ups

The source names only the extra feature, which is variant 1. These are mine.

1. Which prompts would you send to the AI, and which would you avoid?
2. How do you check a fix that the AI proposes?
3. The balances now live in PostgreSQL, and several servers run at once. What changes?
4. How would you find this kind of error in production, before a customer reports it?
5. One lock now covers every transfer. How do you let unrelated transfers run at the same time?
6. How do you repair the balances that are already wrong?

## Assumptions

- **Same account:** A transfer from an account to itself is refused with `ValueError`. Returning success without a change would also protect the balance.
- **Exact balance:** A source that holds exactly `cents` can send it and ends at 0.
- **Order of checks:** Bad input comes first, then a repeated request id, then unknown accounts, and then too little money.
- **Refused requests:** A transfer that raised is not remembered, so the same request id may be sent again.
- **No request id:** Two equal transfers without a request id are two separate transfers.
- **Request id lifetime:** The ledger remembers request ids for as long as it lives.
- **Amount text:** One or more digits 0 to 9 may be followed by a point and one or two digits. Signs, spaces, commas and a missing whole part raise `ValueError`. `"0"` parses to 0, and a transfer of 0 is refused.
- **Types:** An account id or a request id is any non-empty string. A boolean is not accepted as an amount or a limit. Bad input raises `ValueError`.
- **Opening balance:** It is an integer of at least 0, and it does not appear in the history.
- **History limit:** `None` means no limit, 0 gives an empty list, and a negative limit raises `ValueError`. An unknown account raises `UnknownAccount`.
- **Escaped ids:** The path may hold percent-escaped characters, so `d%2Fe` means the account `d/e`.
- **Sign-in:** The app has no users or permissions, because the source mentions none.
