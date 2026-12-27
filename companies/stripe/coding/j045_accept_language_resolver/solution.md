# j045: HTTP Accept-Language resolver, solution

**Clarifying questions:**

1. Do I return the whole ordered list or one language? I return the list, and a small wrapper picks one.
2. Does `q=0` refuse a language, or is it only the lowest score? I treat it as a refusal, as the HTTP standard does.
3. When `fr` and `fr-CA` both match, which one sets the score? I use the more specific entry.
4. How are ties ordered? I use header order and then server order.
5. Is matching case sensitive, and whose spelling do I return? It is not case sensitive, and I return the server's spelling.
6. Should a malformed header raise an error? The parser raises, and the function that serves a page falls back to the default.

**Brute force:** For each header entry in order, scan the whole server list and append each match that is not placed yet. This is a fine first version for Parts 1 to 3. Part 4 also has to compare every server tag with every entry to find the most specific one. With $R$ entries, $S$ supported tags and tags of length $L$, this costs $O(R \cdot S \cdot L)$ time.

**Optimal approach:** Turn the question around. Do not ask which languages an entry matches. Ask which entries could match a given language. For `zh-Hant-TW` there are only four: `zh-Hant-TW`, `zh-Hant`, `zh` and `*`.

1. Parse the header into (tag, quality) pairs. Store the quality as an integer in thousandths, so ties are exact.
2. Put the entries in a dictionary from tag to (quality, position). The first copy of a repeated tag stays.
3. For each server tag, look up the tag, then each shorter prefix cut at a hyphen, then `*`. The first hit is the most specific one, so it sets the quality.
4. Among the hits with that same quality, take the smallest position as the place of the tag.
5. Drop the tags with quality 0. Sort the rest by quality from high to low, then by position. The sort is stable, so equal rows keep the server's order.

Parts 2 and 3 are the same code with every quality equal to 1000. All hits then share one quality, so the place is the first matching entry. That is exactly the rule of Part 2. Part 2 also removes `*` before the lookups. Part 1 needs only one lookup per header entry.

**Why it is optimal:** Let $N$ be the total number of characters in the header and the server list. When the header is `*`, every server tag is in the output, so any method has to read the whole list. When the server list is fixed, an unread header entry could name one of its languages and change the answer. A correct method therefore needs $\Omega(N)$ time in the worst case. The solution takes time linear in $N$ when the number of subtags is a small constant, plus the final sort. The sort keys are small integers (1001 qualities and $R$ positions), so a radix sort could remove the $\log S$ factor. It would not help at this size.

**Complexity:** Let $K$ be the largest number of subtags in a tag. Building and hashing the prefixes of one tag costs $O(K \cdot L)$. The total expected time is $O(N + S \cdot K \cdot L + S \log S)$. The extra space is $O(N)$. The word "expected" is there because dictionary lookups depend on hashing.

**Variants:**

1. **Refused languages last:** Skip the filter on quality 0. The sort already puts 0 after every other score. The switch is `keep_refused=True`.
2. **One language to serve:** `best_language` returns the first item of Part 4 or the default. It checks the server list and the default first, because an error there is a configuration bug and must not be hidden. A single result needs `min` and not a full sort, but reusing Part 4 keeps one set of rules.
3. **Fall back to a shorter tag:** Part 4 only lengthens the client's tag, so `fr-CH` does not find `fr`. `lookup_language` shortens the tag until the server has it. It goes through the entries by quality, so all forms of the first choice come before the second choice. The standard for language matching calls the Part 2 rule filtering and this rule lookup.

**Follow-ups:**

1. **Fixed server list:** Validate the list once at startup, and store each tag with its lower-case prefixes. A request then costs one parse and $S \cdot K$ dictionary lookups. Real headers repeat a lot, so a bounded cache keyed by the header text can remove most of that work. I would measure before adding the cache.
2. **Malformed header:** The header is only a preference, so an error page would be a poor answer. The server returns the default language and counts the event in a metric. A softer choice skips only the bad entry and keeps the rest. I would keep the strict parser as the core, because the caller can then choose the policy.
3. **Caches and CDNs:** The response must carry `Vary: Accept-Language`, or a cache may give French content to an English reader. The raw header has many spellings, so varying on it lowers the hit rate. A better setup resolves the header at the edge to one supported tag and uses that tag in the cache key. The response should also state its language in `Content-Language`. Separate URLs per language avoid the problem.
4. **Huge header:** Limit the header size at the web server, before this code runs. The parts grow linearly with the number of header entries. Variant 3 also sorts the entries, which adds a factor of $\log R$. There is no quadratic case in the number of entries. A tag with very many subtags is still costly in Variant 3, because each shortening builds a new string. The size limit covers that case too.
5. **Account setting:** The explicit choice wins, because the user made it on purpose. The usual order is the language in the URL, then the account setting, then a cookie, then the header, then the default.
6. **More tests:** I compare the code with a slow version that walks the header directly, on random small inputs. I also check properties. Every result is a supported tag, no tag repeats, and Part 4 with no scores equals Part 3. For the parser I feed random bytes and accept only a list or a `ValueError`.

**Pitfalls:**

- `tag.startswith("en")` also matches `eng`. The prefix must end at a hyphen.
- Taking the highest matching score is wrong for `fr-CA;q=0, *;q=0.5`, because it brings back a refused language.
- Dropping the `q=0` entries while parsing gives the same bug. They must stay until the scores are set.
- Sorting the header by quality and then walking it fails on `fr-CA;q=0.2, fr;q=0.9`. The entry `fr` would place `fr-CA` too early.
- `float("nan")`, `float("1e0")` and `float("-1")` all parse, so `float` alone does not check a score.
- `str.isdigit` and `\d` accept digits outside ASCII. The patterns spell out `[0-9]`.
- Walking the parsed list in Variant 3 lets a later copy of a tag count. For `de;q=0.1, fr;q=0.5, de`, the first `de` has the score, so the answer is `fr`. Walk the dictionary of first entries.
- Lower-casing the result loses the server's spelling. Lower-case only the lookup keys.

**How to say it in the interview:**

1. "I will confirm the tie order and the meaning of `q=0` first, because both change the output."
2. "Part 1 is a dictionary lookup per header entry. I keep the parser separate, since Part 4 will extend it."
3. "For prefixes, I look from the server tag's side. A tag has only a few prefixes, so I look up each one in the header."
4. "The wildcard is one more lookup, and it is the least specific one."
5. "With scores, the most specific hit sets the quality. Then I sort by quality, header position and server order."
6. "I will test `eng` against `en`, a refused language under a wildcard, and equal scores. Then I will talk about the default language and the `Vary` header."
