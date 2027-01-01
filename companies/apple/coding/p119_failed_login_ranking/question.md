# p119: Rank IP addresses by number of failed logins

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE and infrastructure engineer | **Level:** not stated | **Round:** phone screen, 45 minutes | **Difficulty:** easy | **Reported:** Nov 2025 | **Frequency:** single report | **Mentions:** 1

**Source:** a reported Apple interview (Nov 2025). The question page gives a full statement with three examples and the limits. Its summary line describes a slightly different task, which groups the failures by IP and machine. Variant 1 covers that form.

## Problem

You get a list `logs` of login attempts. Each entry is `[ip, machine, status]`:

- `ip` is the address of the client.
- `machine` is the name of the host that the client tried to log into.
- `status` is either `"failed"` or `"success"`.

Write `rank_failed_logins(logs)`. It returns the IPs that failed one or more times, without repeats. The IP with the most failed attempts comes first. IPs with equal counts go in ascending text order.

All failures of one IP count together, whatever the machine was. The machine name does not appear in the result.

## Examples

Examples 1 to 3 come from the source. Examples 4 and 5 are mine.

**Example 1:** `10.0.0.2` failed 3 times, and `192.168.1.1` failed 2 times.

```
logs = [["192.168.1.1","server-a","failed"], ["192.168.1.1","server-b","failed"],
        ["192.168.1.1","server-a","success"], ["10.0.0.2","server-a","failed"],
        ["10.0.0.2","server-a","failed"], ["10.0.0.2","server-c","failed"]]
result: ["10.0.0.2","192.168.1.1"]
```

**Example 2:** Both IPs failed once, so the text order decides.

```
logs = [["10.0.0.1","server-a","failed"], ["10.0.0.2","server-a","failed"]]
result: ["10.0.0.1","10.0.0.2"]
```

**Example 3:** Nobody failed.

```
logs = [["192.168.1.1","server-a","success"]]
result: []
```

**Example 4:** `10.0.0.9`, `10.0.0.10` and `10.0.0.2` failed once each. The result is `["10.0.0.10","10.0.0.2","10.0.0.9"]`, because the order compares text and not numbers.

**Example 5:** An empty log gives `[]`.

## Constraints

These come from the source.

- `0 <= logs.length <= 10^5`, and each entry has exactly three fields.
- The only two status words are `"failed"` and `"success"`.
- `ip` and `machine` have 1 to 50 characters.

## Variants

Variant 1 follows the summary line of the source, and its exact interface is mine. The source also tags the question with parsing and top-k but shows no such part. Variants 2 to 4 are my own practice extensions.

1. **Group by IP and machine:** Write `rank_failed_pairs(logs)`. It returns one row `(ip, machine, failures)` for each pair with at least one failure. Larger counts come first. Ties go by IP text and then by machine text.
2. **Raw text lines:** Write `parse_login_lines(lines)`. A valid line has three fields separated by whitespace, such as `10.0.0.2 server-a failed`. The function returns the list of valid `(ip, machine, status)` entries and the number of lines that it skipped.
3. **Only the first k:** Write `top_failed_logins(logs, k)`. It returns the first `k` items of the full ranking, or all of them if there are fewer.
4. **Bursts:** Write `find_bursts(events, window, threshold)`. Each event is `(time, ip, status)` with the time in whole seconds, and times never decrease. An IP qualifies when `threshold` of its failures happen so close together that the last one comes less than `window` seconds after the first. Return the qualifying IPs in ascending text order.
   - Example: one IP fails at seconds 0, 5 and 10. With `threshold = 3`, a window of 11 reports it and a window of 10 does not.

## Follow-ups

The source shows none. These are my own practice questions.

1. The security team wants ties in numeric IP order. What changes?
2. The log does not fit in memory, or it is spread over many machines. How do you get the exact ranking?
3. Events arrive without end, and the team wants the ranking over the last hour at any moment. What do you keep?
4. There are too many different IPs to count each one exactly. What do you do?
5. An attacker spreads the attempts over thousands of IPs. Does this report still help?
6. How do you handle damaged lines in production?

## Assumptions

- **Exact text:** Two IPs are the same only when their text is identical. The code does not check that `ip` is a real address.
- **Success has no effect:** A successful login neither counts nor resets the failures of its IP.
- **Order of entries:** The order of the log does not matter, except in variant 4.
- **Bad entry:** An entry raises `ValueError` if it is not a list or tuple of three nonempty strings, or if its status is another word. `"FAILED"` in capital letters is another word.
- **Bad line in variant 2:** Damaged and blank lines are skipped and counted. They do not raise. A single string in place of a list of lines raises `ValueError`.
- **Bad numbers:** `k`, `window` and `threshold` must be integers of at least 1, and a boolean is not accepted. Anything else raises `ValueError`.
- **Bad events in variant 4:** A time that decreases, a time that is not an integer, or an unknown status raises `ValueError`.
- **Limits that the code does not check:** It accepts more than $10^5$ entries and fields longer than 50 characters.
