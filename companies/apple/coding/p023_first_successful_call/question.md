# p023: First successful result from concurrent backend calls

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** Software Engineer. **Level:** not tagged. **Round:** first technical round, after the recruiter and hiring manager calls, with code that had to run in CoderPad. **Reported month:** Sep 2026. **Mentions:** 1. **Source:** a reported Apple interview (Sep 2026). The report is for an identity and security team. Its title says phone screen, but its text calls this the first onsite round. The candidate could not solve the question on the spot and did not pass.

## Problem

Your service can ask several slow backends for the same answer. Any backend may fail. Start every call at the same time and return the value of the first call that succeeds. One timeout covers the whole group.

These rules apply:

- A failed call is ignored, and the other calls keep going.
- If no call succeeds in time, the program prints `TIMEOUT`.
- After the first success, the unfinished calls are cancelled or ignored.

The runnable form replaces each backend with a pair `(delay, result)`. The call finishes after `delay` milliseconds. A result of `-1` means that the call fails at that moment, and any other result is the value it returns.

**Input:** The first line holds `n` and `timeout`. Each of the next `n` lines holds `delay` and `result` for one call.

**Output:** Print the value of the first successful call, or `TIMEOUT`.

Write these functions. The split into functions is ours, because the source shows only the text format.

- `parse_input(text)` returns the list of calls and the timeout.
- `predict_first_success(calls, timeout_ms)` returns the value that an ideal clock would give, or `None`. It does not wait.
- `first_success_async(calls, timeout_s)` really runs a list of functions that return awaitables.
- `run_program(text)` parses the text, really runs the simulated calls, and returns the output.
- `first_success_blocking(calls, timeout_s)` does the same job for ordinary blocking functions.

## Examples

The source gave no examples and no test cases. All six examples below are ours.

| Calls as (delay, result) | Timeout | Output | Reason |
|---|---|---|---|
| (50, 7), (20, -1), (30, 9) | 100 | 9 | The call at 20 ms fails, so the success at 30 ms is first. |
| (10, -1), (200, 5) | 100 | TIMEOUT | The only success comes too late. |
| (10, -1), (20, -1) | 100 | TIMEOUT | Every call fails. |
| (100, 4) | 100 | 4 | A delay equal to the timeout is in time on the ideal clock. |
| (30, 8), (30, 6) | 100 | 8 | The earlier call in the input wins a tie on the ideal clock. |
| (0, 0) | 1 | 0 | Zero is a normal success value. |

## Constraints

- $1 \le n \le 10^4$
- $1 \le timeout \le 10^6$, in milliseconds
- $0 \le delay \le 10^6$, in milliseconds
- `result` is `-1`, or it satisfies $0 \le result \le 10^9$

## Variants

1. **General form:** The interview asked the open question about real backend calls that can fail. The `(delay, result)` input is the runnable version from the source page.
2. **Blocking calls:** The backends are ordinary blocking functions. This variant is ours, because many client libraries have no awaitable interface.

## Follow-ups

The candidate suspected that follow-ups existed but did not reach them. The source names none, so all of these are ours.

1. How do you tell "every call failed" apart from "time ran out"?
2. What happens to the losing calls, and what if one of them ignores cancellation?
3. How would you limit the number of calls that run at once?
4. How would you avoid sending every request to every backend?
5. What changes if the calls write data?
6. How do you test this code without slow or flaky tests?

## Assumptions

- **Delay equal to the timeout:** The source leaves this open. On the ideal clock the call is in time, so the rule is `delay <= timeout`. On a real clock two events cannot be lined up that exactly, so either outcome is accepted.
- **Tie between two successes:** The source leaves this open. On the ideal clock the earlier call in the input wins. A real run may return any of the tied values.
- **Tie between a failure and a success:** The failure is ignored and the success wins.
- **Zero delay:** A call with delay 0 finishes at time 0 and can win.
- **Every call fails early:** The answer is known at once, so the function reports it without waiting for the timeout. The program prints `TIMEOUT` in this case too.
- **Start of the timeout:** The clock starts when the function is called. A failure does not restart it.
- **Late success:** A value that arrives after the timeout does not count, even when a badly behaved call kept the function busy past its deadline.
- **Success values:** Any returned value counts as a success, including `None`, `0` and an empty string. Only an exception means failure.
- **A call that cancels itself:** It counts as a failed call.
- **Losing calls:** The awaitable version cancels them and waits for their cleanup. The blocking version sets a shared event and does not wait.
- **Invalid input:** An empty call list, a timeout that is not positive, a negative delay or a result below `-1` raises `ValueError`. Malformed text does too. Values above the stated upper limits are accepted.
