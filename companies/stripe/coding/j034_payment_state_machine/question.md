# j034: Payment state machine

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE | **Level:** untagged | **Round:** online assessment, 60 minutes, leveled | **Reported:** Oct 2026 | **Mentions:** 1

**Source:** a reported Stripe interview (Oct 2026). The page was available, but it is a partial recollection. It gives the four command formats, the state names, a recalled table of allowed moves and a loose cancel rule. It does not give the output format, the handling of rejected commands, the meaning of the approved amount or the later levels. The signatures, output lines, error names, limits and every worked example below are mine.

## Problem

You receive payment commands one at a time, in order. Build an object that keeps the state of every payment and answers each command. The assessment unlocks in levels, and each level builds on the code from the level before.

Every command has exactly five fields. A field that a command does not use holds an empty string, so all commands have the same shape.

| Command | id | payer | payee | amount |
|---|---|---|---|---|
| `CREATE` | id | payer | payee | amount |
| `APPROVE` | id | `""` | `""` | amount |
| `CAPTURE` | id | `""` | `""` | amount |
| `CANCEL` | id | `""` | `""` | `""` |

A payment starts in `CREATED`. A candidate recalled these allowed moves, and the source warns you to check them against the real prompt:

| From | To |
|---|---|
| `CREATED` | `APPROVED` |
| `APPROVED` | `PARTIALLY_CAPTURED` or `SUCCEEDED` |
| `PARTIALLY_CAPTURED` | `SUCCEEDED` |

`CANCEL` cancels a payment that has not been approved yet. The payment then ends in `CANCELED`.

The amounts work like this in this version:

- `CREATE` sets the requested amount.
- `APPROVE` sets the approved amount, which may be at most the requested amount.
- `CAPTURE` takes part or all of the approved amount. The payment is `SUCCEEDED` when the captured total equals the approved amount. It is `PARTIALLY_CAPTURED` when the total is smaller.

Each command produces one line. An accepted command produces `OK <id> <new state>`. A rejected command changes nothing and produces `ERROR <id> <reason>`. The first matching reason in this list is the one to report:

1. `MALFORMED_COMMAND`: the command is not a list or tuple of five text fields. The id prints as `-`.
2. `UNKNOWN_COMMAND`: the command name is not supported.
3. `MALFORMED_COMMAND`: the id is empty or contains whitespace, a needed name is empty, or an unused field is not empty.
4. `INVALID_AMOUNT`: a needed amount is not a positive whole number.
5. `DUPLICATE_PAYMENT`: `CREATE` uses an id that already exists.
6. `UNKNOWN_PAYMENT`: another command uses an id that does not exist.
7. `INVALID_TRANSITION`: the current state never accepts this command.
8. `AMOUNT_TOO_LARGE`: the amount is above what is still available.
9. `INVALID_TRANSITION`: the move that this amount would cause is not in the table.

Write these parts:

- `parse_line(line) -> list[str]` splits one text line into fields. A double-quoted field may be empty or may contain spaces. It raises `ValueError` when a quote is not closed.
- `PaymentProcessor(cancel_scope="one", repeat_partial=False, refunds=False)` is the state machine. The three options belong to the variants.
- `PaymentProcessor.execute(fields) -> str` handles one command and returns its output line.
- `PaymentProcessor.payment(payment_id) -> dict` returns the fields `payer`, `payee`, `state`, `amount`, `approved`, `captured` and `refunded`. It raises `ValueError` for an unknown id.
- `process_commands(commands) -> list[str]` runs a list of commands on a new default processor.
- `process_lines(lines) -> list[str]` does the same for text lines and skips blank lines. A line with a quote that is not closed gives `ERROR - MALFORMED_COMMAND`.

## Examples

The source gives only the command formats. These examples are mine.

**Example 1:** a payment captured in two steps

```text
CREATE p1 alice shop 100      -> OK p1 CREATED
APPROVE p1 "" "" 80           -> OK p1 APPROVED
CAPTURE p1 "" "" 30           -> OK p1 PARTIALLY_CAPTURED
CAPTURE p1 "" "" 50           -> OK p1 SUCCEEDED
```

**Example 2:** cancel works only before approval

```text
CREATE p1 alice shop 100      -> OK p1 CREATED
CREATE p2 bob shop 40         -> OK p2 CREATED
APPROVE p2 "" "" 40           -> OK p2 APPROVED
CANCEL p1 "" "" ""            -> OK p1 CANCELED
CANCEL p2 "" "" ""            -> ERROR p2 INVALID_TRANSITION
CANCEL p3 "" "" ""            -> ERROR p3 UNKNOWN_PAYMENT
APPROVE p1 "" "" 100          -> ERROR p1 INVALID_TRANSITION
```

**Example 3:** a rejected command changes nothing

```text
CREATE p1 alice shop 100      -> OK p1 CREATED
CAPTURE p1 "" "" 10           -> ERROR p1 INVALID_TRANSITION
APPROVE p1 "" "" 101          -> ERROR p1 AMOUNT_TOO_LARGE
APPROVE p1 "" "" 0            -> ERROR p1 INVALID_AMOUNT
APPROVE p1 "" "" 100          -> OK p1 APPROVED
CAPTURE p1 "" "" 60           -> OK p1 PARTIALLY_CAPTURED
CAPTURE p1 "" "" 41           -> ERROR p1 AMOUNT_TOO_LARGE
CAPTURE p1 "" "" 20           -> ERROR p1 INVALID_TRANSITION
CAPTURE p1 "" "" 40           -> OK p1 SUCCEEDED
```

The second-to-last line fails because the recalled table has no move from `PARTIALLY_CAPTURED` back to `PARTIALLY_CAPTURED`.

**Example 4:** broken input

```text
CREATE p1 alice shop          -> ERROR - MALFORMED_COMMAND
CREATE p1 "" shop 100         -> ERROR p1 MALFORMED_COMMAND
CREATE p1 alice shop 1.5      -> ERROR p1 INVALID_AMOUNT
VOID p1 "" "" ""              -> ERROR p1 UNKNOWN_COMMAND
```

## Constraints

The source states no limits. These are mine.

- There are up to 200,000 commands.
- A valid amount has 1 to 18 characters, and each one is an ASCII digit. Amounts are whole cents.
- The commands arrive in order, and one thread handles them.

## Variants

The source shows no variants. The first two resolve its open points the other way. The third is my practice level.

1. **Cancel every unapproved payment:** With `cancel_scope="all"`, `CANCEL` cancels every payment that is still in `CREATED`. The id must still exist, but its own state does not matter. The output is `OK <id> CANCELED <count>`, and the count may be 0.
2. **Many partial captures:** With `repeat_partial=True`, a payment may stay in `PARTIALLY_CAPTURED` over any number of captures.
3. **Refunds and payee totals:** With `refunds=True`, the command `REFUND id "" "" amount` works on a `SUCCEEDED` payment. The state becomes `PARTIALLY_REFUNDED`, or `REFUNDED` when the whole captured amount is returned. A partly refunded payment accepts more refunds. Also write `payee_totals() -> dict[str, int]`. It returns captured minus refunded cents for every payee of a created payment.

## Follow-ups

The source says only that later levels exist, and their content is unknown. The questions below are mine.

1. How do you add a new level without breaking the earlier ones?
2. The client retries a `CAPTURE` after a timeout. How do you avoid capturing twice?
3. Two workers handle commands for the same payment at the same time. What changes?
4. An approval must expire after seven days. How do you add that?
5. An auditor asks how a payment reached its current state. What do you store?

## Assumptions

- **Output:** Each command gives one line in the `OK` or `ERROR` format above. The source does not confirm any format.
- **Rejected commands:** A rejected command changes nothing, and the run continues.
- **Cancel scope:** The base version cancels only the given id. Variant 1 covers the other reading.
- **Cancel state:** The recalled table has no cancel entry. I add the move from `CREATED` to `CANCELED`.
- **Approved amount:** It is a cap on captures, and it may be below the requested amount. A second approval is rejected.
- **Exact limits:** An amount equal to the available amount is accepted, and one cent more is rejected. An amount of 0 is invalid.
- **Second partial capture:** It is rejected in the base version, because the recalled table has no such move. Variant 2 allows it.
- **Amount text:** Leading zeros are accepted, so `007` means 7. Signs, spaces, decimals and non-ASCII digits are rejected.
- **Names:** Command names are case-sensitive. The payer and the payee may be the same and may contain spaces.
- **Reused ids:** An id stays taken after its payment is canceled or finished.
- **Printed id:** When the command name is unknown, the id prints as given. An empty id, or one that contains whitespace, prints as `-` in every case.
- **Bad options:** An unknown `cancel_scope` raises `ValueError`.
