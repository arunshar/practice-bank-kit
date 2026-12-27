# i055: Count the valid IPv4 addresses in text

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Senior SRE in the related report | **Level:** senior (from the related report) | **Round:** technical phone screen (from the related report) | **Reported month:** Oct 2026 | **Difficulty:** not tagged | **Mentions:** 1

**Source:** a reported Pinterest interview (Oct 2026). One question page was available. It gives the rules, the limits and two examples. It does not show the details of the fetch step, and its hint and solution panels were not read.

## Problem

The reported task had two steps. First, you send GET requests to given URLs with supplied HTTP headers and take one named field out of each response. Then you combine the text from two URLs and count the addresses in it. The base problem below is the counting step, and variant 1 adds the fetch step.

You get several lines of text. Find every valid IPv4 address and count how many times each distinct address appears.

An address is valid when all of these rules hold:

1. It has exactly four decimal parts, and dots separate them.
2. Each part is between 0 and 255.
3. A part does not start with `0`, unless the part is exactly `0`.
4. It is not just a piece of a longer token. A token may hold letters, digits, underscores and dots.

Order the result by count from high to low. When two counts are equal, order the two addresses as strings, from small to large.

Write these two functions:

- `count_addresses(lines)` takes an iterable of strings and returns a list of `(address, count)` pairs in the order above.
- `solve(data)` takes the whole input as one string. The first line holds `N`, and the next `N` lines hold the text. It returns one line `<ip> <count>` per distinct address, joined with `\n`.

## Examples

Examples 1 and 2 come from the source.

**Example 1:**

```text
Input:
3
source A: 10.0.0.1, invalid: 256.1.1.1
source B: 10.0.0.1 and 192.168.1.20
ignore x10.0.0.1 and 01.2.3.4

Output:
10.0.0.1 2
192.168.1.20 1
```

**Example 2:**

```text
Input:
1
client=8.8.8.8; server=1.1.1.1; client=8.8.8.8

Output:
8.8.8.8 2
1.1.1.1 1
```

The rows below are mine. Each one is a single line given to `count_addresses`.

| Line | Result | Reason |
|---|---|---|
| `"10.0.0.2 10.0.0.10"` | `[("10.0.0.10", 1), ("10.0.0.2", 1)]` | Ties compare as strings, so `"10.0.0.10"` comes first. |
| `"10.0.0.1:443 10.0.0.1/24"` | `[("10.0.0.1", 2)]` | A colon and a slash end a token. |
| `"ping 10.0.0.1."` | `[]` | The final dot belongs to the token (assumption 2). |
| `"1.2.3.4.5 a_1.2.3.4"` | `[]` | Both addresses are pieces of longer tokens. |
| `"0.0.0.0 255.255.255.255"` | `[("0.0.0.0", 1), ("255.255.255.255", 1)]` | Both ends of the range are allowed. |

## Constraints

- $1 \le N \le 10^5$
- The total length of the text is at most $10^6$ characters.

## Variants

1. **Original interview form (from the source, details mine):** Write `count_from_urls(urls, headers, field, fetch)`. The call `fetch(url, headers)` returns the response as a dictionary. Take the string under `field` from each response, combine the strings and return the same kind of list as `count_addresses`. The source does not show the field name, the headers or the response format.
2. **Sentences (mine):** Write `count_addresses_in_prose(lines)`. It works like `count_addresses`, except that dots at the end of a token are treated as punctuation. So `"ping 10.0.0.1."` counts `10.0.0.1` once.
3. **Only the busiest (mine):** Write `top_addresses(lines, k)`. It returns the first `k` pairs of the ordered result. A negative `k` raises `ValueError`.

| Call | Result |
|---|---|
| `count_from_urls(["a", "b"], {}, "log", fetch)`, where the two `log` fields are `"1.1.1.1"` and `"1.1.1.1 2.2.2.2"` | `[("1.1.1.1", 2), ("2.2.2.2", 1)]` |
| `count_addresses_in_prose(["Up: 10.0.0.1. Down: 10.0.0.2..."])` | `[("10.0.0.1", 1), ("10.0.0.2", 1)]` |
| `top_addresses(["3.3.3.3 2.2.2.2 3.3.3.3 1.1.1.1"], 2)` | `[("3.3.3.3", 2), ("1.1.1.1", 1)]` |

These variant examples are mine.

## Follow-ups

The source lists no follow-ups. All of these are mine.

1. A log line ends a sentence with an address and a period. What does your code do, and what would you ask the interviewer?
2. The text is a 100 GB log file. What changes?
3. The logs live on 50 machines. How do you get one ordered result?
4. A GET request times out, returns an error status or returns a body without the field. What does your program do?
5. How would you also count IPv6 addresses?
6. Which test inputs would you run, and why is each one needed?

## Assumptions

1. **Token:** A token is a longest run of letters, digits, underscores and dots. Every other character ends it, including space, comma, semicolon, colon, slash, hyphen and `=`. Letters and digits of any script belong to the token.
2. **Final period:** The rules are read strictly, so `10.0.0.1.` is a longer token and is not counted. A leading dot rejects the token in the same way. The source leaves this open, and variant 2 gives the other reading.
3. **Digits:** A part uses only the ten ASCII digits `0` to `9`.
4. **Tie order:** Addresses with equal counts are compared character by character, not by numeric value.
5. **No address:** `count_addresses` returns `[]`, and `solve` returns an empty string.
6. **Bad input to `solve`:** It raises `ValueError` when the first line is not a whole number of at least 1, or when fewer than `N` text lines follow. Lines after the first `N` are ignored. A Windows line ending does no harm.
7. **Fetched text:** The response is a dictionary, and `field` is a top-level key whose value is a string. A missing field or another type raises `ValueError`. Errors from `fetch` are passed on to the caller. The texts are joined with a line break, so no address can form across two responses.
8. **Number of URLs:** The source uses two. The function accepts any number, including none.
