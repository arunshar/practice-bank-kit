# n018: Simplified DNS resolver built in steps

**Kind:** coding. **Topic:** graph traversal, topological order and union-find. **Difficulty:** medium. **Roles:** Fellows. **Level:** not stated. **Round:** first of two Fellows online assessments on CodeSignal, 90 minutes, Python only, proctored with a webcam and a microphone. **Reported month:** May 2026. **Mentions:** 2.

**Source:** a reported Anthropic interview (May 2026). Only a summary was available. It lists the seven steps in order, but it shows no signatures, no starter code, no record format and no examples. The interface and the exact rules below are therefore this bank's own choices.

## Problem

You receive part of a codebase and a written spec with several steps. Each step has its own group of unit tests, and that group must pass before the next step opens. Build a simulated DNS resolver that turns a name into its record values. Everything runs in memory.

These are the public pieces:

- `Record(rtype, value, ttl)` is one record. The TTL is a life in whole seconds.
- A **source** is any callable that takes a normalized name and returns all records at that name, of every type. It raises `NameNotFound(name)` when it knows that the name does not exist. It raises `SourceFailure(name)` when it cannot answer.
- `StaticSource(zone)` is a source over a fixed `{name: records}` map.
- `Resolver(sources, clock=time.monotonic, capacity=None)` holds an ordered list of sources and a clock that returns seconds.
- `Resolver.resolve(name, rtype="A") -> list[str]` returns the values of the asked type.
- `NameNotFound`, `NoRecord`, `SourceFailure` and `AliasLoop` are subclasses of `DnsError`. Each one is built with the name that failed and keeps it in `.name`.

**Step 1, names and direct lookup:**
- `normalize_name(name) -> str` returns the name in lower case and drops one trailing dot. A bad name raises `ValueError`.
- `resolve` normalizes the name first, and it returns the values of the asked type in the order that the source gave. The type is not case sensitive.
- An unknown name raises `NameNotFound`. A known name without a usable record raises `NoRecord`.

**Step 2, aliases:**
- When the name has no record of the asked type but has a `CNAME`, continue with the name in the `CNAME` value. A chain can have many aliases.
- A question for the type `CNAME` returns the alias itself and does not follow it.
- An error in the middle of a chain carries the name of the hop that failed.

**Step 3, fallback:**
- Each hop asks the first source. When that source raises `SourceFailure`, the hop asks the next source, and so on in order. The next hop starts again at the first source.

**Step 4, which errors pass and which are hidden:**
- `SourceFailure` from one source is hidden while another source is left. When every source fails, `resolve` raises `SourceFailure` for that hop.
- `NameNotFound`, `NoRecord` and `AliasLoop` go to the caller at once, and no other source is asked.
- Any other exception from a source, such as a `KeyError` from a bug, also goes to the caller at once.

**Step 5, loops:**
- When a query comes back to a name that it already visited, raise `AliasLoop` with that name.

**Step 6, caching:**
- Keep what the sources return, and do not ask again while the answer is alive. A record lives while `now < arrival + ttl`, so it is dead at exactly `arrival + ttl`. Arrival is the clock value just after the source answers.
- The answer of one hop is alive only while every record in it is alive. Reading does not extend a life.
- Errors are never kept. The tests move the clock by hand between calls.

**Step 7, simultaneous queries:**
- Many threads may call `resolve` on one resolver. Queries that need the same name at the same time must share one round of source calls, even when they started from different aliases.
- A failed round gives its error to every query that shared it, and a later query tries again.
- A slow name must not hold up queries for other names. Queries that walk into a loop from different sides must all end with `AliasLoop`.

## Examples

The source shows no examples. All of these are this bank's own.

```text
normalize_name("WWW.Example.COM.")   -> "www.example.com"
normalize_name("a..b")               -> ValueError

zone = {
  "www.example.com":  [CNAME "edge.example.net" ttl 100],
  "edge.example.net": [A "198.51.100.7" ttl 10, MX "10 mail.example.net" ttl 60],
  "old.example.com":  [CNAME "gone.example.com" ttl 60],
  "x.example.com":    [CNAME "y.example.com" ttl 60],
  "y.example.com":    [CNAME "x.example.com" ttl 60],
}

resolve("WWW.example.com.")          -> ["198.51.100.7"]
resolve("www.example.com", "MX")     -> ["10 mail.example.net"]
resolve("www.example.com", "CNAME")  -> ["edge.example.net"]
resolve("www.example.com", "TXT")    -> NoRecord, name "edge.example.net"
resolve("old.example.com")           -> NameNotFound, name "gone.example.com"
resolve("x.example.com")             -> AliasLoop, name "x.example.com"
```

**Fallback:** source 1 raises `SourceFailure` for `a.com`, and source 2 has `a.com -> A "2"`. The answer is `["2"]`. If source 1 raises `NameNotFound`, the query fails and source 2 is not asked.

**Cache:** a query for `www.example.com` at time 1000 asks for two names. The same query at 1009 asks for none. At 1010 it asks only for `edge.example.net`.

**Simultaneous queries:** twelve threads ask for `www.example.com` on an empty resolver. The source sees one call for each of the two names.

## Constraints

- Only the Python standard library is allowed. There is no real network and no outside resolver.
- A valid name has printable ASCII characters without spaces. Each label between dots has 1 to 63 characters, and the whole name has at most 253 characters without the trailing dot.
- A TTL is an `int` of 0 or more. A chain may hold thousands of aliases.
- Bad arguments raise `ValueError`. That covers bad names, types, TTLs, an empty value, an empty source list and a bad capacity.

## Variants

- **Limited memory (the bank's own, prompted by the source's advice to practice an `lru_cache`-style TTL cache):** `capacity` limits how many names the resolver keeps. When a new name goes over the limit, the name that was used least recently leaves. A read from the cache and a new answer both count as use.
- **Fallback over names (the bank's own second reading of step 3):** `resolve_first(resolver, names, rtype="A")` returns the answer of the first name that resolves. It hides every `DnsError` while a name is left. When all names fail, it raises the error of the first name.
- **Second assessment (from the source):** the same Fellows group takes a separate 60-minute Python debugging assessment. It is a different question.

## Follow-ups

The source shows no follow-ups. These are likely ones, written by this bank.

1. What goes wrong if whole queries share one result per name, and two queries enter a loop from opposite sides?
2. How would you cache "this name does not exist"?
3. How would you keep serving when every source is down and the record has expired?
4. How would you add a timeout to a query?
5. When is it right to try the next source after `NameNotFound`?
6. How would this change with `asyncio`?
7. How would you guard against an endless chain of new aliases?

## Assumptions

1. **Interface:** the source shows none, so the classes, signatures and exception names here are chosen by this bank. Expect different names in the real starter code.
2. **Meaning of fallback:** the source only says that a fallback chain runs when the primary record path fails. The base problem reads this as an ordered list of sources, and the name reading is a variant.
3. **Error rules:** the real spec states them step by step, but the summary does not repeat them. This bank hides only `SourceFailure`, because the other errors are real answers.
4. **Trailing dot:** exactly one dot is removed, so `a..` and `.` are bad names.
5. **Characters:** hyphens and underscores are allowed in any position. An address value is any non-empty string and is not checked as an IP address.
6. **Mixed records:** a record of the asked type wins over a `CNAME` at the same name. If a name has several `CNAME` records, the first one is followed.
7. **Stored form:** `Record` keeps its type in upper case and normalizes a `CNAME` value, so a bad target fails when the record is built.
8. **Repeated keys:** `StaticSource` joins the records of keys that normalize to one name, in map order. It copies the map.
9. **Empty record list:** the name exists, so the result is `NoRecord`.
10. **TTL of 0:** the answer serves the query that fetched it and the queries that were waiting for it. No later query reuses it.
11. **Different TTLs at one name:** only the records in the answer count. A dead `MX` record does not end the life of the `A` answer.
12. **New answer:** it replaces everything kept for that name. A failed refresh changes nothing that is kept.
13. **Missing type:** a kept name that has neither the asked type nor a `CNAME` is asked again, because `NoRecord` is an error and errors are never kept.
14. **Clock:** it does not go backward. It is safe to call from several threads and does not call the resolver.
15. **Sources:** a source may be called from several threads at once and does not call the resolver.
