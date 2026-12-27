# a200: Set whose elements expire, and how to test it

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: not stated | level: not stated | round: not stated | reported month: Dec 2026 | mentions: 1

**Source:** a reported Amazon interview (Dec 2026). The title of a linked post mentions an SDE II loop, but the round that asked this question is not stated.

## Problem

Build a `TimedSet`. It is a set in which every element lives for a limited time. It handles three commands.

- `ADD x t ttl` puts `x` into the set at time `t`. The element expires at `t + ttl`, so it is absent at every time `>= t + ttl`. Adding an element that is already there replaces its expiry time.
- `CONTAINS x t` asks whether `x` is in the set at time `t`. It prints `true` or `false`.
- `REMOVE x t` takes `x` out of the set and prints nothing.

The interviewer also asks you to explain how you would test the class. Your tests must not depend on the real clock.

**Input:** The first line holds `q`. Each of the next `q` lines is one command. Timestamps never decrease from one line to the next.

**Output:** Print one line for each `CONTAINS` command.

**Python interface for practice:** The source gives the class name and the commands. The method signatures, `size`, `records`, `ExpiringSet` and `TimeMap` are practice additions.

- `TimedSet()` has `add(x, t, ttl)`, `contains(x, t)`, `remove(x, t)`, `size(t)` and `records()`.
- `size(t)` returns how many elements are present at time `t`.
- `records()` returns how many stored records the object holds right now. Expired elements must not pile up in memory. After any call, `records()` is at most `2 * n + 8`, where `n` is the number of elements present at the latest time seen.
- `run_commands(text)` takes the whole input as one string and returns the output lines as a list of strings.
- `ExpiringSet(clock)` is the same set for code that does not pass timestamps. `clock` is a function with no arguments that returns the current time as an integer. It has `add(x, ttl)`, `contains(x)`, `remove(x)` and `size()`.
- `TimeMap()` is the related problem under Variants. It has `set(key, value, timestamp)` and `get(key, timestamp)`.

## Examples

The first example comes from the source.

```
Input:
5
ADD a 0 5
CONTAINS a 4
CONTAINS a 5
ADD a 6 10
CONTAINS a 15

Output:
true
false
true
```

The next two examples are mine.

```
Input:
4
ADD a 0 100
ADD a 1 2
CONTAINS a 2
CONTAINS a 3

Output:
true
false
```

```
Input:
4
ADD a 0 5
REMOVE a 1
REMOVE b 1
CONTAINS a 2

Output:
false
```

## Constraints

From the source:

- `1 <= q <= 10^5`
- `time <= 10^9`
- Timestamps never decrease.

Practice rules that the source does not state:

- `t` and `ttl` are integers with `t >= 0` and `ttl >= 0`. A negative value raises `ValueError`.
- `x` is a string.
- A call with a time earlier than one already seen raises `ValueError`. A rejected call changes nothing.
- `run_commands` raises `ValueError` for a malformed input.

## Variants

- **Injected clock:** `ExpiringSet(clock)` reads the time from a function that the caller supplies. This version supports the testing question from the source.
- **Related public problem:** The source points to LeetCode 981, a time-based key-value store. The source gives only its name, so this summary comes from general knowledge. `set(key, value, timestamp)` stores a value. `get(key, timestamp)` returns the value stored for `key` at the latest time that is not after `timestamp`, or `""` when there is none. For each key, the `set` timestamps strictly increase.

## Follow-ups

The first follow-up comes from the source. The others are mine, for practice.

1. How do you test the class without depending on the real clock?
2. Many elements expire and nobody asks about them again. How do you keep memory small?
3. The same element is added again and again with a long lifetime. Does memory stay bounded?
4. How do you return the number of elements present at time `t`?
5. What changes if timestamps can arrive out of order?
6. How do you make the class safe for several threads?
7. How would the design change if the set had to live on several machines?

## Assumptions

- **Boundary:** An element added at `t` is present for times in `[t, t + ttl)`. It is absent exactly at `t + ttl`.
- **Zero lifetime:** `ttl = 0` means that the element is never present. It also replaces an earlier live copy, so that copy disappears.
- **Overwrite:** A new `ADD` replaces the expiry time, even when the new time is sooner.
- **Remove:** Removing a missing or expired element does nothing.
- **Time order:** Every call that carries a time counts, including `contains`, `remove` and `size`. An equal time is allowed.
- **Same time:** Commands with equal timestamps take effect in input order.
- **Limits on ttl:** The source states none, so any non-negative integer is accepted. `t + ttl` may exceed `10^9`.
- **Memory:** The source does not say whether expired elements must be freed. This bank requires it, with the `records()` bound above.
- **Input format:** Blank lines are ignored. The number of command lines must equal `q`, and `q >= 1`. Numbers use the digits `0` to `9` only.
