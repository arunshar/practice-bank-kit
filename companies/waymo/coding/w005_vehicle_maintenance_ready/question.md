# w005: Vehicle readiness from maintenance events

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes, coding only | **Difficulty:** easy | **Reported month:** Sep 2026 and Oct 2026 | **Mentions:** 2 (the Q4 2026 trend guide counts 2 from May to Oct 2026, and the question page gives only a low frequency band)

**Source:** a reported Waymo interview (Oct 2026). The source gives a short statement with no sample data and no function signature.

## Problem

A vehicle has a log of maintenance work. Each entry is `[action, time, type]`:

- `action` is `"open"` when a piece of work starts and `"end"` when it finishes.
- `time` is the timestamp of the entry.
- `type` is the maintenance category, such as `"oil"` or `"brake"`.

Return `True` when the vehicle is ready to drive, and `False` otherwise. The vehicle is ready when both of these rules hold:

1. Every `open` entry has a matching `end` entry.
2. Each type has at most one active entry at any moment. A second `open` of a type that is still open breaks this rule. Different types may be active together.

You start from an empty file. You write the program, compile it if your language needs that, and run it on your own test cases.

Implement `is_vehicle_ready(events, tie_rule="end_first")`. The `tie_rule` argument is an addition of this bank, and the Assumptions section defines its values.

## Examples

The source names four cases to test but shows no data for them. The data below is written for this bank.

| Case | Named by the source | Events | Answer |
|---|---|---|---|
| One finished job | no | `[open, 1, oil], [end, 4, oil]` | `True` |
| Unclosed event | yes | `[open, 1, oil], [end, 4, oil], [open, 6, brake]` | `False` |
| Double open of one type | yes | `[open, 1, oil], [open, 2, oil], [end, 3, oil], [end, 4, oil]` | `False` |
| End without an open | yes | `[end, 2, brake]` | `False` |
| Interleaved types | yes | `[open, 1, oil], [open, 2, brake], [end, 3, oil], [end, 5, brake]` | `True` |
| Same type used again later | no | `[open, 1, oil], [end, 3, oil], [open, 7, oil], [end, 9, oil]` | `True` |

## Constraints

The source gives no limits. This bank uses these limits:

- The log has 0 to 200,000 entries.
- Each time is an integer, and it may be negative.
- Each type is a non-empty string.
- Entries may arrive in any order.

## Variants

The source reports no variant. The source does say that the tie rule changes the answer, so this bank makes it an argument:

- **Tie variant:** Support `tie_rule="open_first"` and `tie_rule="input_order"` as well as the default `"end_first"`.

## Follow-ups

The source says that a follow-up exists and that its content is not known. The follow-ups below are written for this bank as likely choices, and none of them is a reported question.

1. **Explain the answer:** Implement `find_problems(events, tie_rule="end_first")`. It returns every broken rule as a `Problem(kind, time, type)`, so that a technician can fix the log.
2. **Readiness at given moments:** Implement `ready_at(events, query_times)`. For each query it says whether no maintenance was active at that moment.
3. **Live events:** Implement the class `ReadinessTracker` with `record(action, time, type)` and `is_ready()`. Entries arrive one at a time, and the caller asks for the status after any entry.
4. **A whole fleet:** Each entry also carries a vehicle id. Say which vehicles are ready. This one is for discussion only.
5. **Late events:** Entries of a live feed can arrive late. Say how the design changes. This one is for discussion only.

## Assumptions

- **Sorting:** The source does not promise sorted input. The log may be in any order, and the times decide what happened first.
- **Ties, default rule:** With `"end_first"`, all `end` entries at one time happen before all `open` entries at that time. A job may therefore start at the moment when the previous job of its type ends.
- **Zero-length jobs:** Under `"end_first"`, an `open` and an `end` of one type at the same time do not match each other. If nothing of that type was active, the answer is `False`.
- **Tie variant, open first:** With `"open_first"`, all `open` entries at one time happen first. A zero-length job is then valid, and two touching jobs of one type are not.
- **Tie variant, input order:** With `"input_order"`, entries at one time happen in the order of the input list.
- **End without an open:** This is a broken rule, so the answer is `False`. The source leaves this open.
- **Empty log:** An empty log means that nothing is pending, so the answer is `True`.
- **Unknown types:** Any non-empty string is a valid type. Types are compared exactly, so `"Oil"` and `"oil"` differ.
- **Malformed data:** The code raises `ValueError` when an entry does not have three fields, the action is not exactly `"open"` or `"end"`, the time is not an integer (a `bool` does not count as one), or the type is not a non-empty string. An unknown `tie_rule` also raises `ValueError`. A malformed entry raises even when an earlier entry already breaks a rule.
- **Meaning of ready:** The answer describes the whole log after its last entry. Any broken rule in the history gives `False`.
- **Problem list, follow-up 1:** The kinds are `"double_open"`, `"end_without_open"` and `"never_closed"`. After a double open, the first `open` stays active and the second one is ignored. A stray `end` is ignored after it is reported. Double opens and stray ends come first, in the order in which they happen. Entries that never close come last, ordered by open time and then by type.
- **Query rule, follow-up 2:** A job is active from its open time up to, but not including, its end time. An open job with no end stays active forever. Ties use `"end_first"`. A log with a double open or a stray `end` raises `ValueError`, because its active periods are not defined. A query time follows the same integer rule as an entry time, and any other value raises `ValueError`.
- **Live rule, follow-up 3:** Entries must arrive with times that never decrease, and an earlier time raises `ValueError`. Entries at the same time count in arrival order. A rejected call changes nothing. After a double open or a stray `end`, the status stays `False`.
