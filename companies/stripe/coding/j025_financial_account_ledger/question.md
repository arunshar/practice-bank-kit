# j025: Financial account ledger with settlement and limits

**Metadata:** kind coding | topic heaps, top-k, intervals and sweep line | roles SWE | level untagged, with a 2027 intern assessment mentioned | round online assessment, about 60 minutes | reported Oct 2026 (last asked 12 Oct 2026) | mentions 2

**Source:** a reported Stripe interview (Oct 2026). The full problem and four examples were available.

## Problem

Write `process_ledger(commands)`. It receives a list of text commands about accounts and funding requests. It returns the results of all `BALANCE` commands as one string, joined by commas, in the order of the queries. The task grows over four parts, and the rules of earlier parts stay in force.

**Part 1: funding and settlement:** There are three commands:

- `INIT <account_id> <starting_balance>` opens an account. The starting balance is in minor units, such as cents, and it is settled at once.
- `FUND <day> <account_id> <method> <amount>` asks to add money. It does nothing when the account does not exist. `WIRE` money settles on the same day, and `ACH` money settles one day later.
- `BALANCE <day> <account_id>` reports the starting balance plus all accepted money from earlier commands that has settled by that day. It reports `FAILURE` when the account does not exist.

Commands come in time order. Commands on the same day keep their input order, and a query sees only the commands before it. Day 1 is a Monday. In this part every command falls on a weekday, and no ACH settlement crosses a weekend.

**Part 2: business days:** Commands may now fall on a weekend. Day `d` is a Saturday when `d % 7 == 6` and a Sunday when `d % 7 == 0`.

- A `WIRE` still settles on its own day, but a weekend request settles on the next Monday.
- An `ACH` settles one business day after it is submitted. A weekend request counts as submitted on the next Monday, and the one-day delay starts from there.
- A new method, `STABLECOIN`, settles on the day of the request, even on a weekend.

**Part 3: cutoff times:** `FUND` and `BALANCE` now carry a time in the form `<day>,<hour>`, with hours from 0 to 23. `INIT` does not change.

- The cutoff is hour 17 for `WIRE` and hour 20 for `ACH`. A weekday request before the cutoff counts for that day. A request at or after the cutoff counts for the next business day.
- A weekend `WIRE` or `ACH` request counts for the next Monday at any hour. `STABLECOIN` ignores both cutoffs and weekends.
- The day a request counts for is its effective day. The Part 2 settlement rules start from the effective day.
- Money settles by day and not by hour. Money that settles on day `d` shows in every later query on day `d`, whatever the hour. It never shows in a query that came before its `FUND` command.

**Part 4: ACH limits:** Each account may request at most 5,000,000 minor units of `ACH` per effective business day and at most 10,000,000 per week. Days 1 to 7 are week 1, days 8 to 14 are week 2, and so on. Both limits use the effective day. A request that would pass either limit is rejected as a whole. It never settles, and it uses up neither limit. `WIRE` and `STABLECOIN` have no limits.

The final function must accept both time forms. A day without an hour means hour 0.

Write these names. Only `process_ledger(commands)` comes from the source, and the rest are mine:

```python
def process_ledger(commands, enforce_limits=True): ...  # False gives the rules of Parts 1 to 3
def effective_day(day, hour, method): ...               # the day a request counts for
def settlement_day(day, hour, method): ...              # the day its money settles
```

## Examples

These four examples come from the source.

**Part 1** returns `"15000,18000"`:

```python
["INIT acct_1 10000", "FUND 1 acct_1 WIRE 5000", "FUND 1 acct_1 ACH 3000",
 "BALANCE 1 acct_1", "BALANCE 2 acct_1"]
```

**Part 2** returns `"5000,6000,6000,8000"`:

```python
["INIT acct_1 0", "FUND 5 acct_1 WIRE 5000", "BALANCE 5 acct_1",
 "FUND 6 acct_1 STABLECOIN 1000", "BALANCE 6 acct_1",
 "FUND 6 acct_1 ACH 2000", "BALANCE 8 acct_1", "BALANCE 9 acct_1"]
```

**Part 3** returns `"5000,8000"`:

```python
["INIT acct_1 0", "FUND 1,16 acct_1 WIRE 5000", "FUND 1,17 acct_1 WIRE 3000",
 "BALANCE 1,18 acct_1", "BALANCE 2,0 acct_1"]
```

**Part 4** returns `"5000000,9000000,9000000"`:

```python
["INIT acct_1 0", "FUND 1,10 acct_1 ACH 5000000", "FUND 1,11 acct_1 ACH 1000",
 "FUND 1,21 acct_1 ACH 4000000", "BALANCE 2,0 acct_1", "BALANCE 3,0 acct_1",
 "FUND 3,10 acct_1 ACH 2000000", "BALANCE 4,0 acct_1"]
```

These two examples are mine.

**Friday cutoffs** return `"1,1,111,1111"`:

```python
["INIT x 0", "FUND 5,16 x WIRE 1", "FUND 5,17 x WIRE 10", "FUND 5,19 x ACH 100",
 "FUND 5,20 x ACH 1000", "BALANCE 5,23 x", "BALANCE 7,23 x", "BALANCE 8,0 x",
 "BALANCE 9,0 x"]
```

**An unknown account** returns `"FAILURE,5"`:

```python
["INIT x 5", "FUND 1 ghost WIRE 10", "BALANCE 1 ghost", "BALANCE 1 x"]
```

## Constraints

- There are 1 to 1000 commands, and all of them are well formed.
- Account ids are not empty and contain no spaces.
- All `INIT` commands come before the first command with a time. Only the first `INIT` of an account counts.
- Starting balances are 0 or more, and funding amounts are positive.
- Amounts and all balances along the way fit in a signed 64-bit integer.
- Parts 1 and 2 use whole days. Parts 3 and 4 use `day,hour`, their times strictly increase, and no two commands share a time.

## Variants

1. **INIT with a currency (source):** The custom input shown at the start of the assessment is `INIT acct_1 USD 100`. The command definition and all four examples have no currency. The source advises asking which form the tests use.
2. **Rules without limits:** Replay the tests of Parts 1 to 3, where the ACH limits do not exist yet. Pass `enforce_limits=False`. For the Part 4 example this returns `"5001000,9001000,11001000"`, which is my own calculation.

## Follow-ups

The source lists no follow-ups. These are mine:

1. How would you add bank holidays?
2. How would you also report the money that is still waiting to settle?
3. An ACH request can fail after it was accepted. How do you handle the return?
4. What changes when commands arrive late or out of order?
5. The client retries a `FUND` request after a timeout. How do you avoid adding the money twice?
6. Two servers handle ACH requests for the same account at once. How do you keep the limits correct?

## Assumptions

- **INIT form:** Both forms are accepted. The currency must be three capital letters from A to Z. It is then ignored, because no rule uses it and nothing is converted.
- **Repeated INIT:** A second `INIT` of the same account is ignored, and its balance is still checked for form.
- **Cutoff tie:** A request at exactly hour 17 for `WIRE` or hour 20 for `ACH` has missed the cutoff.
- **Limit tie:** A request that lands exactly on a limit is accepted. Only a total above the limit is rejected.
- **Settlement tie:** Money that settles on day `d` counts in a query on day `d`, even at hour 0, when the `FUND` came earlier in the input.
- **Weekend quota:** A Friday request after the cutoff, a weekend request and a Monday request before the cutoff all use Monday's daily limit and the new week's limit.
- **Equal times:** Two commands with the same time are accepted and run in input order. This is needed for whole days, and it is harmless for the hour form.
- **Mixed time forms:** One input may mix both forms. Whole day `d` means `d,0`, so it is an error after a command at `d,5`.
- **Part 1 inputs:** The Part 2 rules give the same answers on every input that Part 1 allows, so there is no separate Part 1 mode.
- **Unknown account:** A `FUND` for an unknown account changes nothing, but its method and amount must still be valid.
- **Separators:** Any run of whitespace separates two fields, so a trailing newline does no harm.
- **No queries:** An input without `BALANCE` returns the empty string. An empty command list does the same.
- **Bad input:** The source promises good input. The code raises `ValueError` for an unknown command or method, a wrong number of fields, a day below 1, an hour outside 0 to 23, a negative or zero funding amount, a number with characters other than the ten ASCII digits, a time that goes backwards, and an `INIT` after a command with a time.
