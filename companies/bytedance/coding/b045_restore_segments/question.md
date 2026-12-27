# b045: List every valid IPv4 address in a digit string

- **Kind:** coding
- **Topic:** backtracking and recursion
- **Roles:** SWE
- **Level:** untagged, and one note mentions a senior screen
- **Round:** phone screen, 60 minutes, with a project deep dive in the same hour
- **Reported month:** Aug to Sep 2026
- **Mentions:** 2
- **Difficulty:** medium
- **Source:** a reported ByteDance interview (Aug to Sep 2026)

The full question page was available for this entry. It gives the rules and the general-k follow-up, but it shows no examples and no limits.

## Problem

You get a string `digits`. Put three dots into it so that the result is a valid IPv4 address. Return every address that you can build this way.

An address is valid when all of these rules hold:

1. It has exactly four segments.
2. The segments use every character of `digits` once, in the original order.
3. Every segment is a decimal number from 0 to 255.
4. A segment with two or more digits does not start with `0`. The segment `0` alone is fine.

Write a function `restore_ip_addresses(digits)` that returns a list of strings.

## Examples

The source gives no examples. All of these were written for this bank.

| Input | Output | Reason |
|---|---|---|
| `"19216811"` | `["1.92.168.11", "19.2.168.11", "19.21.68.11", "19.216.8.11", "19.216.81.1", "192.1.68.11", "192.16.8.11", "192.16.81.1", "192.168.1.1"]` | Nine different cuts are valid. |
| `"10203"` | `["1.0.20.3", "10.2.0.3"]` | A zero is a full segment or the end of one, and it never starts a longer segment. |
| `"0000"` | `["0.0.0.0"]` | Each zero is its own segment. |
| `"255255255255"` | `["255.255.255.255"]` | Twelve digits is the longest useful input, and 255 is allowed. |
| `"256256256256"` | `[]` | Every segment needs three digits, and 256 is too large. |
| `"00000"` | `[]` | Five zeros need five segments. |
| `"123"` | `[]` | Three digits cannot fill four segments. |
| `"12a4"` | `[]` | A letter cannot be part of a segment. |

## Constraints

The source gives no limits. This bank uses these limits for practice:

- `digits` can have any length, including 0. Only lengths 4 to 12 can give a base answer.
- In the general version, the length $n$ and the segment count $k$ can both reach about 1,500. A recursive solution can then exceed Python's default recursion limit of 1000.

## Variants

1. **General k (from the source):** The number of segments `k` becomes an argument, and the other rules stay the same. Ask whether the limit of 255 still applies. Write `split_into_segments(digits, k)`.
2. **Another limit or no limit (written for this bank):** The caller passes the largest allowed value, or `None` for no value limit. Write `split_into_segments(digits, k, max_value)`.

| Input | Output |
|---|---|
| `"1234"`, `k = 2` | `["1.234", "12.34", "123.4"]` |
| `"1234"`, `k = 1` | `[]` |
| `"1234"`, `k = 1`, no limit | `["1234"]` |
| `"2560"`, `k = 2` | `["25.60"]` |
| `"2560"`, `k = 2`, no limit | `["2.560", "25.60", "256.0"]` |

These variant examples were also written for this bank.

## Follow-ups

The first follow-up comes from the source. The other four were written for this bank.

1. **General k:** How does your code change when the number of segments is an argument? This is variant 1.
2. **Dead ends:** With a large `k`, can your search spend a long time and find nothing? How do you prevent it?
3. **Counting:** The caller wants only the number of valid splits. Write `count_splits(digits, k, max_value)` without building the splits.
4. **Too many results:** The full list does not fit in memory. Write `iter_splits(digits, k, max_value)`, which yields one split at a time.
5. **Testing:** Which test cases would you run, and why is each one needed?

## Assumptions

1. **Limit for general k:** The limit of 255 still applies by default, because the source changes only the segment count. `max_value` changes the limit, and `max_value=None` removes it. The source leaves this point open.
2. **Range ends:** Both ends of the range are allowed, so 0 and `max_value` are valid segment values.
3. **Output order:** Results are sorted by the length of the first segment, then by the length of the second one, and so on, with shorter first. The source does not state an order.
4. **Other characters:** A string with any character outside the ten ASCII digits has no valid split, so the result is an empty list and not an error. This covers spaces, signs, dots, and digits of other scripts. The source says only that segments must have valid characters.
5. **Empty segments:** A segment has at least one character. The empty string therefore gives an empty list for every valid `k`.
6. **Too many segments:** When `k` is larger than the length of the string, the result is an empty list.
7. **Bad arguments:** `k < 1` or a negative `max_value` raises `ValueError`, even when the string is empty. `iter_splits` raises it at the call, before the first item is requested.
8. **Leading zeros without a limit:** The leading-zero rule still applies when `max_value` is `None`.
9. **Separator:** The general version also joins segments with dots, although the result is not an IPv4 address when `k` is not 4.
