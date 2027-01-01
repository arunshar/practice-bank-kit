# j045: HTTP Accept-Language resolver, solution

**Clarifying questions:**

1. Is matching case sensitive, and whose spelling do I return? I match in any case and return the server's spelling.
2. In what order do `en-US` and `en-GB` come out under `en`? I use the server's order.
3. Does `zh` match `zh-Hans-CN`, and does `zh-Hans` match it? I accept the first and not the second, because only a tag without a hyphen is generic here.
4. Does a score of 0 remove a language or put it last? The examples put it last, and a switch removes it.
5. When `fr` and `fr-CA` both match, which one sets the score? The more specific entry does.
6. With equal scores, which entry gives a language its place? I use the entry that gave the score, then the server's order.
7. How many decimals can a score have, and what about `q=5`? I accept three decimals and raise an error for anything outside 0 to 1.

**Brute force:** For each header entry in order, scan the whole server list and append each match that is not placed yet. This is a fine first version for Parts 1 to 3. Part 4 compares every server tag with every entry to find the most specific one, and then sorts. With $R$ entries, $S$ supported tags and tags of length $L$, this costs $O(R \cdot S \cdot L + S \log S)$ time.

**Why the left-to-right loop fails in Part 4:** Take the header `*;q=0.5, fr-CA;q=0`. The loop lets `*` place `fr-CA` with 0.5 before it reads the entry that refuses `fr-CA`. The header `fr;q=0.5, fr-CA;q=0` fails in the same way. A broad entry can come first, so a language must see all of its entries before it gets a score.

**Optimal approach:** Turn the question around. Do not ask which languages an entry matches. Ask which entries could match a given language. For `fr-CA` there are only three: `fr-CA`, `fr` and `*`.

1. Parse the header into (tag, quality) pairs. Store the quality as an integer in thousandths, so ties are exact.
2. Put the entries in a dictionary from tag to (quality, position). The first copy of a repeated tag stays.
3. For each server tag, look up the full tag, then the part before the first hyphen, then `*`. Part 1 uses only the first lookup, and Part 2 uses the first two.
4. In Part 4, the first hit is the most specific one. It gives both the quality and the position. Sort by quality from high to low, then by position, then by server order.
5. In Parts 1 to 3, the hit with the smallest position places the language, because that is the entry where a left-to-right loop would meet it. Within one entry, an exact match goes before the others, and then the server's order decides.

The refused languages need no special step, because quality 0 sorts after every other quality. The switch `drop_refused` skips them.

**Why it is optimal:** Let $N$ be the total number of characters in the header and the server list. When the header is `*`, every server tag is in the output, so any method has to read the whole list. When the server list is fixed, an unread header entry could name one of its languages and change the answer. A correct method therefore needs $\Omega(N)$ time in the worst case. The solution takes expected time linear in $N$ plus the final sort. The sort keys are small integers (1001 qualities, $R$ positions and $S$ indexes), so a radix sort could remove the $\log S$ factor. It would not help at this size.

**Complexity:** Each server tag needs at most three lookups, and building their keys costs $O(L)$ for a tag of length $L$. The total expected time is $O(N + S \log S)$, and the extra space is $O(N)$. The word "expected" is there because dictionary lookups depend on hashing.

**Variants:**

1. **Refused languages left out:** Skip a language when its quality is 0. The check must come after the scores are set, and not in the parser.
2. **Closer to the HTTP rules:** The standard lets an entry match any longer tag that continues at a hyphen. The code therefore looks up the tag and every shorter prefix of it, and then `*`. With $K$ as the largest number of subtags in a tag, the time is $O(N + S \cdot K \cdot L + S \log S)$. Among the hits with the same quality as the first one, the smallest position places the language. With no scores, this gives the same order as a left-to-right loop that uses only the server's order within one entry.
3. **One language to serve:** `best_language` returns the first item of Variant 2 or the default. It checks the server list and the default first, because an error there is a configuration bug and must not be hidden. A single result needs `min` and not a full sort, but reusing one ranking keeps one set of rules.
4. **Fall back to a shorter tag:** The other functions never shorten the client's tag, so `fr-CH` does not find `fr`. `lookup_language` shortens the tag until the server has it. It goes through the entries by quality, so all forms of the first choice come before the second choice. The standard for language matching calls the rule of Variant 2 filtering and this rule lookup.

**Follow-ups:**

1. **Fixed server list:** Validate the list once at startup, and store each tag with its lower-case lookup keys. A request then costs one parse, three dictionary lookups per server tag and the sort. Real headers repeat a lot, so a bounded cache keyed by the header text can remove most of that work. I would measure before adding the cache.
2. **Malformed header:** The header is only a preference, so an error page would be a poor answer. The server returns the default language and counts the event in a metric. A softer choice skips only the bad entry and keeps the rest. I would keep the strict parser as the core, because the caller can then choose the policy.
3. **Caches and CDNs:** The response must carry `Vary: Accept-Language`, or a cache may give French content to an English reader. The raw header has many spellings, so varying on it lowers the hit rate. A better setup resolves the header at the edge to one supported tag and uses that tag in the cache key. The response should also state its language in `Content-Language`. Separate URLs per language avoid the problem.
4. **Huge header:** Limit the header size at the web server, before this code runs. The base function takes expected linear time in the header length. Variant 4 also sorts the entries, which adds $O(R \log R)$. A tag with very many subtags is still costly in Variant 4, because each shortening builds a new string. The size limit covers that case too.
5. **Account setting:** The explicit choice wins, because the user made it on purpose. The usual order is the language in the URL, then the account setting, then a cookie, then the header, then the default.
6. **More tests:** I compare the code with slow versions on random small inputs. One walks the header directly, and the other compares every language with every entry. I also check properties. Every result is a supported tag, no tag repeats, and the examples of each part still hold in the later parts. For the parser I feed random bytes and accept only a list or a `ValueError`.

**Pitfalls:**

- Looking for an exact match and stopping there is wrong for a short code. When the server has both `en` and `en-US`, the entry `en` must return both.
- `tag.startswith("en")` also matches `eng`. Compare with `"en-"`, or cut the tag at the hyphen.
- Taking the highest matching score is wrong for `*;q=0.5, fr-CA;q=0`, because it brings back a language that the user does not want.
- Dropping the `q=0` entries while parsing gives the same bug. They must stay until the scores are set.
- Sorting the header by quality and then walking it fails on `fr-CA;q=0.2, fr;q=0.9`. The entry `fr` would place `fr-CA` too early.
- `float("nan")`, `float("1e0")` and `float("5")` all parse, so `float` alone does not check a score.
- `str.isdigit` and `\d` accept digits outside ASCII. The patterns spell out `[0-9]`.
- Walking the parsed list in Variant 4 lets a later copy of a tag count. For `de;q=0.1, fr;q=0.5, de`, the first `de` has the score, so the answer is `fr`. Walk the dictionary of first entries.
- Lower-casing the result loses the server's spelling. Lower-case only the lookup keys.

**How to say it in the interview:**

1. "I will confirm letter case, the tie order and the meaning of `q=0` first, because all three change the output."
2. "Part 1 is a dictionary lookup per tag. I keep the parser separate, since Part 4 will extend it."
3. "For short codes, I look from the server tag's side. A tag has one language part, so I look up the tag and then that part."
4. "The wildcard is one more lookup, and it is the least specific one."
5. "With scores, a broad entry may come before a narrow one, so I cannot place languages while I walk the header. The most specific hit sets the score, and then I sort by score, header position and server order."
6. "I will run the earlier examples again, then `eng` against `en`, a refused language under an early wildcard, and equal scores."
7. "For a real server I would add a default language and the `Vary` header."
