# j024: Payment reconciliation with a clearing API

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | round onsite integration, 60 minutes (about 45 to 60 of work) | reported Nov 2026 (last asked 13 Nov 2026) | mentions 2 (the Q4 2026 trend report counts 1) | difficulty medium

**Source:** a reported Stripe interview (Nov 2026). The source gives the four parts, four endpoint paths and one JSON sample. It does not give the field widths, the login call, any API answer or the report format. Those details are my choices, and I mark them below.

## Problem

You get starter code, sample files and API instructions. You clone them, work on your own machine and share your screen. The interviewer gives little help, so you must lead. Clean, professional code is a stated goal. The source lists Python, JavaScript, Java, Go, C++, Ruby, Rust, Kotlin and C# as allowed languages.

Build a program that checks payment records against a clearing service. It has four parts, and each one builds on the last.

**Part 1, read the data:** Load one or more JSON files. Each file holds a list of payments with `merchant`, `amt` and `currency`. Amounts are in the smallest currency unit, such as cents for USD. Print the records in a readable form, and compute the total amount and the number of transactions. Keep the code easy to extend.

**Part 2, submit a clearing file:** Turn the payments into a text file. Each line has four fields with commas between them, and each field has a fixed width. The fields are the transaction ID, the timestamp, the amount (padded with zeros on the left) and the currency code. Log in to get an API key, send the file to `/submit_clearing_file` with the key as a Bearer token, and verify that the upload succeeded. The server is strict about the exact shape. Decide what happens when the network fails.

**Part 3, compare:** Fetch the bank records from `/get_bank_account_transactions` and match them with the clearing file. Report which items match and which do not. Send the report to `/validate_reconciliation_report`, which says whether it is correct. The two timestamps of one payment may differ, and an item may be in only one list.

**Part 4, disputes:** Fetch the contested or charged-back payments from `/get_disputes` and include them in the reconciliation. The report must show the disputed amounts. Disputes change the final settled total, and the submission needs extra information when disputes exist.

**File layout (mine):** Every line has 44 characters and then one newline, including the last line.

| field | width | rule |
|---|---|---|
| transaction ID | 12 | 1 to 12 visible ASCII characters without a comma, padded with spaces on the right |
| timestamp | 14 | `YYYYMMDDHHMMSS` in UTC |
| amount | 12 | digits, padded with zeros on the left |
| currency | 3 | lowercase letters |

**API contract (the four quoted paths are from the source, and the rest is mine):**

| call | request | answer with status 200 |
|---|---|---|
| `POST /login` | `{"client_id", "secret"}` | `{"api_key"}` |
| `POST /submit_clearing_file` | the file as `text/plain`, with an `Idempotency-Key` header | `{"status": "accepted", "file_id", "record_count"}` |
| `GET /get_bank_account_transactions` | no body | `{"transactions": [{"bank_id", "transaction_id" or null, "timestamp", "amount", "currency"}]}` |
| `GET /get_disputes` | no body | `{"disputes": [{"dispute_id", "transaction_id", "amount", "currency", "status"}]}` |
| `POST /validate_reconciliation_report` | the report as JSON | `{"valid": true or false, "errors": [...]}` |

Every call after the login sends `Authorization: Bearer <api_key>`. The service stores one file for each `Idempotency-Key`. When it sees a key again, it returns the first answer.

**Report body (mine):** The Part 3 keys are `matched` and `mismatched` (lists of `{"transaction_id", "bank_id"}`), `missing_in_bank` (transaction IDs), `unexpected_in_bank` (bank IDs) and `matched_totals` (one amount per currency). When the service returned at least one dispute, the body also has `disputes` (a list of `{"dispute_id", "transaction_id", "amount"}`), `unresolved_disputes` (dispute IDs), `disputed_totals` and `settled_totals`.

Write these names. The source gives no signatures, so they are mine. `solution.py` also defines small record classes with the fields that the tables show.

```python
# Part 1
def parse_payments(text) -> list[Payment]: ...
def load_payments(paths) -> list[Payment]: ...
def format_payments(payments) -> str: ...
def summarize(payments) -> dict[str, CurrencySummary]: ...      # count and total

# Part 2
def build_entries(payments, batch_time) -> list[ClearingEntry]: ...
def format_clearing_file(entries) -> str: ...
def parse_clearing_file(text) -> list[ClearingEntry]: ...
def http_transport(base_url, timeout=10.0): ...                 # Request -> Response

class ClearingClient:
    def __init__(self, send, client_id, secret, sleep=time.sleep,
                 max_attempts=4, base_delay=0.5): ...
    def login(self) -> None: ...
    def submit_clearing_file(self, text) -> str: ...            # the file_id
    def bank_transactions(self) -> list[BankRecord]: ...
    def disputes(self) -> list[Dispute]: ...
    def validate_report(self, payload) -> Validation: ...

# Part 3
def reconcile_by_id(entries, bank) -> Reconciliation: ...
def report_payload(result, disputes=()) -> dict: ...

# Part 4
def apply_disputes(result, disputes) -> DisputeOutcome: ...
def run_reconciliation(client, payments, batch_time): ...       # (report, verdict)
```

## Examples

**From the source:** One file holds these two records. The source shows no output for them.

```json
[
  {"merchant": "acct_707", "amt": 91088, "currency": "usd"},
  {"merchant": "acct_707", "amt": 77855, "currency": "usd"}
]
```

All of the results below are mine.

**Part 1:** The summary is `{"usd": count 2, total 168943}`. The readable form is:

```text
acct_707  91088 usd
acct_707  77855 usd
```

**Part 2:** The batch time is 2025-12-01 00:00:00 UTC (1764547200). The file is:

```text
txn000000001,20251201000000,000000091088,usd
txn000000002,20251201000000,000000077855,usd
```

A payment with the ID `ch_1`, the time 0 and the amount 1 gives `ch_1        ,19700101000000,000000000001,usd`.

**Part 3:** The clearing file has `t1` (91088), `t2` (77855) and `t3` (500), all in USD. The bank has these records:

| bank_id | transaction_id | amount | result |
|---|---|---|---|
| `b1` | `t9` | 500 | unexpected in the bank |
| `b2` | `t1` | 91088, five minutes later | matched with `t1` |
| `b3` | `t2` | 77800 | mismatched with `t2` |

`t3` is missing in the bank.

**Part 4:** Only `t1` (91088) is matched. It has one dispute of 1000 and one of 88. The matched total is 91088, the disputed total is 1088, and the settled total is 90000.

## Constraints

The source states no limits. These are my choices:

- There are up to $10^5$ payments, $10^5$ bank records and $10^5$ disputes.
- An amount is an integer from 0 to 999999999999.
- A time is from 1970-01-01 to 9999-12-31, in whole seconds.
- You have about 45 minutes of real coding time.

## Variants

The source shows no variants. This one is mine:

1. **No shared ID:** The bank does not know the transaction IDs. Write `reconcile_by_time(entries, bank, tolerance)`. A pair needs the same amount and currency, and timestamps that differ by at most `tolerance` seconds. Each item is used at most once. The number of matched pairs must be as large as possible, and any pairing of that size is accepted. For example, the times 100 and 160 in the file and 150 and 210 in the bank give two pairs with a tolerance of 50.

## Follow-ups

The source says that the interviewer can add requirements during the session, and it does not say which ones. These are mine:

1. The upload times out. How do you know whether the server stored the file?
2. The server rejects your file with status 400. How do you find the cause quickly?
3. The API key expires in the middle of a run. What does your client do?
4. The bank endpoint starts to return pages. What changes?
5. A later run sees a new bank record or a new dispute for an old payment. How do you handle it?
6. A payment settles in several bank records. How does the matching change?
7. The files no longer fit in memory. How do you reconcile them?
8. Which parts would you finish first when 20 minutes are left?

## Assumptions

- **Missing ID and time:** The sample records have no transaction ID and no timestamp, although the clearing file needs both. A record may carry the optional keys `id` and `created` (Unix seconds). Without them, the ID is `txn` plus the 1-based position over all files in nine digits, and the time is `batch_time`.
- **Field widths:** The widths are 12, 14, 12 and 3. A value that does not fit raises `ValueError` and is never cut.
- **Amounts:** An amount is a JSON integer. Zero is allowed. A negative number, a fraction, a string or a boolean raises `ValueError`.
- **Currency:** A code has three ASCII letters. Any letter case is accepted and becomes lowercase. Totals are kept per currency and are never added across currencies.
- **Repeated IDs:** A repeated transaction ID in the clearing data or a repeated bank ID raises `ValueError`.
- **Matching by ID:** The bank repeats the transaction ID, so Part 3 ignores the timestamps. The amount and the currency must both agree. An entry matches the first bank record that agrees. When none agrees, the first record with that ID is the mismatched partner. Every other bank record is unexpected.
- **Time tolerance:** In the variant, a difference of exactly `tolerance` seconds counts, in both directions. A tolerance of 0 needs equal times. A negative tolerance raises `ValueError`.
- **Order:** Lists of transactions keep the clearing file order, lists of bank IDs keep the bank order, and lists of disputes keep the dispute order.
- **Settled total:** It is the matched total minus the applied disputes. Mismatched, missing and unexpected items are not in it.
- **Partial disputes:** A dispute may cover part of a payment, and one payment may have several. Their sum may equal the payment. If the sum is larger, all disputes of that payment are unresolved.
- **Unresolved disputes:** A dispute is also unresolved when its payment is not matched or a dispute of that payment has another currency. It changes no total, and the report lists it.
- **Dispute status:** A dispute with the status `won` returned the money to the merchant, so it is left out. Every other status counts, and a missing status means `open`.
- **Repeated disputes:** An exact repeat counts once. The same dispute ID with different content raises `ValueError`.
- **Retries:** The client repeats a call after a network failure or after status 429, 500, 502, 503 or 504. It makes at most 4 attempts and waits 0.5, 1 and 2 seconds between them. It does not repeat other errors.
- **Status 401:** The client logs in again and repeats the call once. A second 401 raises `ApiError`, and so does a 401 from the login itself.
- **Upload check:** The upload succeeded only when the status is `accepted`, the `record_count` equals the number of lines and a `file_id` is present. An empty file raises `ValueError` before any call.
- **Bad answers:** An answer that is not the expected JSON raises `ApiError`. A verdict of `"valid": false` is a normal result and is returned.
