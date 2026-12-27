# u061: TinyURL encode and decode

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** not stated | **Round:** onsite | **Difficulty:** not tagged (the candidate called it relatively simple) | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Uber interview (May 2026). The candidate's own report gives only the topic, and says that the questions were standard. The detailed statement below comes from the page's reconstruction, which matches LeetCode 535. The page also tags it as system design, so the round may have been a design talk.

## Problem

Build a small URL shortener that runs in one process. It offers two operations:

- `encode(long_url)` returns a short URL that stands for `long_url`.
- `decode(short_url)` returns the long URL that the short URL stands for.

For every long URL `x`, `decode(encode(x))` must equal `x` exactly. Two different long URLs must never share a short URL, and the codes should stay reasonably short.

The names to implement in Python are:

- `Codec()`, with `encode` and `decode`
- `FreshCodec()` (variant 1), with `encode` and `decode`
- `HardToGuessCodec(code_length=7, rng=None)` (variant 2), with `encode` and `decode`
- `AliasCodec()` (variant 3), with `encode`, `encode_with_alias` and `decode`

Every short URL is `SHORT_PREFIX` followed by a code.

## Examples

This example comes from the source. It does not show the short URL itself.

```text
codec = Codec()
short = codec.encode("https://example.com/a/b?c=1")
codec.decode(short)  ->  "https://example.com/a/b?c=1"
```

The next example is mine. It uses one `Codec`.

| Step | Call | Result |
|---|---|---|
| 1 | `s1 = encode("https://example.com/a")` | a short URL |
| 2 | `s2 = encode("https://example.com/b")` | a short URL that differs from `s1` |
| 3 | `encode("https://example.com/a")` | `s1` again |
| 4 | `decode(s1)` | `"https://example.com/a"` |
| 5 | `decode(s2)` | `"https://example.com/b"` |
| 6 | `decode(SHORT_PREFIX)` | `""`, because the code is missing |

## Constraints

- The source allows `encode` to return either the same short URL or a new one when a long URL repeats. Every short URL that was returned must decode correctly.
- The source asks for codes that do not collide and stay reasonably short. It gives no number.
- The source gives no limit on the number of calls or on the URL length. My tests use up to 4,000 different URLs in one `Codec`, and they require codes of at most 7 characters.
- Codes made by `encode` use only the 62 characters in `CODE_CHARACTERS`, which are the ASCII letters and digits.

## Variants

The first variant is the second behavior that the source allows. The other two are mine.

1. **A new link each time:** `encode` returns a different short URL on every call, even when the long URL repeats. All of them decode to that long URL.
2. **Codes that are hard to guess:** A person who holds some short URLs should not be able to work out the others. Every code has exactly `code_length` characters. A repeated long URL gets its earlier short URL. When every code of that length is in use, a new long URL raises `RuntimeError`.
3. **Chosen names:** `encode_with_alias(long_url, alias)` returns `SHORT_PREFIX + alias`. An alias that already stands for a different long URL raises `ValueError`. When `encode` needs a new code, it must not pick one that is already an alias.

## Follow-ups

The source lists no follow-ups. These are likely ones, written for practice.

1. How long must a code be for a given number of URLs?
2. Several threads call `encode` at the same time. What breaks, and how do you fix it?
3. The service must survive a restart and run on many servers. How do you make codes?
4. Why not use the first few characters of a hash of the URL as the code?
5. Can you avoid storing anything and compute the long URL from the short one?
6. How would you add expiry times?
7. Should `HTTP://Example.com/a` and `http://example.com/a` get the same code?
8. Should the web service redirect with status 301 or 302?

## Assumptions

1. **Repeats:** `Codec` returns the same short URL when a long URL repeats. The source allows both behaviors, and `FreshCodec` covers the other one.
2. **Unknown short URLs:** `decode` returns `""` for a short URL that this object never returned. The source's own solution returns an empty string too.
3. **Exact match:** A short URL is known only when the whole string matches. A different host, an extra slash or a change of letter case makes it unknown.
4. **Bad long URLs:** `encode` raises `ValueError` for an empty string or a value that is not a string. An empty long URL would look the same as the "unknown" answer. `decode` raises `ValueError` for a value that is not a string.
5. **No URL checking:** Any other string is accepted and kept character for character, including spaces and non-ASCII text.
6. **Separate objects:** Each object knows only its own short URLs. Nothing is saved to disk.
7. **Code length in variant 2:** `code_length` must be an integer of at least 1, or the constructor raises `ValueError`. The optional `rng` is a `random.Random` object that makes tests repeatable. Without it, the class must use a source that is safe for secrets.
8. **Aliases:** An alias has 1 to 30 characters from `CODE_CHARACTERS`, the hyphen and the underscore. Any other alias raises `ValueError`.
9. **Alias and automatic code together:** A long URL may have several aliases and also one automatic code. `encode` returns the automatic code. A new automatic code never equals an existing alias, even an alias of the same long URL. Asking again for the same alias and the same long URL returns the same short URL. An alias that equals the automatic code of the same long URL is also accepted.
10. **Failed calls:** A call that raises an error changes nothing.
11. **One thread:** The classes need not be safe for several threads. Follow-up 2 covers that case.
