# a035: Longest uptime run after one fixed-length repair

**Metadata:** kind coding | topic two pointers and sliding window | roles SWE | level SDE intern (embedded) | round online assessment, 100 min | reported month untagged | mentions 2 | difficulty medium | frequency new or rising

**Source:** a reported Amazon interview. Only a short summary was available. It gave the task and one hint, with no examples, limits or function signature. The signatures, examples and limits below were added for this bank.

## Problem

A server writes one character per time slot to an uptime log. The character `1` means that the server was up, and `0` means that it was down.

You may apply at most one repair. A repair picks a block of exactly `k` neighboring slots in the log and sets every slot of the block to `1`. Slots in the block that were already `1` stay `1`.

Return the length of the longest unbroken run of `1` characters that you can get.

Write `longest_run_after_repair(log, k)`, where `log` is a string and `k` is an integer.

## Examples

All of these examples were added for this bank. The source shows none.

| Example | `log` | `k` | Output | Reason |
|---|---|---|---|---|
| 1 | `"1101011"` | 2 | 4 | Repairing slots 2 and 3 gives `1111011`. No block of 2 slots holds both zeros. |
| 2 | `"1101011"` | 3 | 7 | Repairing slots 2 to 4 gives `1111111`. |
| 3 | `"0001000"` | 2 | 3 | Repairing slots 1 and 2 gives `0111000`. |
| 4 | `"10011100"` | 2 | 6 | Repairing slots 1 and 2 gives `11111100`. |
| 5 | `"111"` | 2 | 3 | The log has no zeros, so a repair changes nothing. |
| 6 | `"1011"` | 5 | 2 | No block of 5 slots fits in the log, so no repair is possible. |

## Constraints

The source gives no limits. These were chosen for this bank:

- The log has up to $10^6$ slots, and it can be empty.
- `k` is an integer with $k \ge 0$, and it can be larger than the log.

## Variants

The source shows no variants. Its hint does contrast this task with the well-known task of variant 1. All three variants were added for this bank, and `solution.py` implements them.

1. **Free flips:** You may turn any `k` or fewer zeros into ones, and they do not need to be neighbors. Write `longest_run_after_flips(log, k)`. The log of example 1 with `k = 2` gives 7 here.
2. **Report the repair:** Return the best length and the slot where the repair block starts. Write `best_repair(log, k)`, which returns a pair `(length, start)`. The value of `start` is `None` when no repair beats the untouched log. Example 1 gives `(4, 1)`.
3. **Several repairs:** You may apply up to `repairs` repairs, each of exactly `k` slots. Write `longest_run_after_repairs(log, k, repairs)`. The log `"0100100"` with `k = 2` gives 4 for one repair, 6 for two and 7 for three.

## Follow-ups

The source shows no follow-ups. These were added for this bank:

1. The log arrives one slot at a time and is too long to keep. How do you compute the answer? Write `longest_run_from_stream(slots, k)`, where `slots` is any iterable of `"0"` and `"1"`.
2. The log is stored as run lengths, such as 5000 ones and then 3 zeros. Can the work depend on the number of runs and not on the number of slots?
3. The log is split over many machines. How do you combine the partial results?
4. How does the answer change if a repair longer than the log is allowed to hang over the end?

## Assumptions

- **A block longer than the log:** The block must fit fully inside the log. When `k` is larger than the log, no repair is possible and the answer is the longest run in the untouched log. The source leaves this point open, so confirm it in the interview.
- **Zero-length repair:** `k = 0` changes nothing.
- **Optional repair:** "At most one" means that skipping the repair is allowed.
- **Touching runs:** A run that touches the repaired block joins it and counts in full.
- **Empty log:** The answer is 0.
- **Ties in variant 2:** The smallest `start` wins. If the best repair only equals the untouched log, `start` is `None`.
- **Variant 3:** Repair blocks may overlap or touch, and each one must fit inside the log.
- **Bad input:** Any character other than ASCII `0` and `1`, a negative `k`, a negative `repairs`, or a count that is not an integer (including `True` and `False`) raises `ValueError`.
