# s145: solution

**Clarifying questions:**

1. If a source word appears twice, which mapping applies? I assume the last one.
2. Is matching case-sensitive, and is punctuation part of a word? I assume yes to both.
3. Must the output keep repeated spaces? I assume yes.
4. Can a target be a phrase, or can a phrase be a source? I assume single words on both sides.
5. For the follow-up: how many requests per second, how long is a sentence, how large is the dictionary, and how often does it change?

**Brute force:** For each word of the sentence, scan all $m$ mappings and keep the last match. With $n$ words this takes $O(nm)$ word comparisons. At the stated limits that is $10^{10}$, which is too slow.

**Optimal approach:** Load the mappings once into a dictionary (a hash map) from source to target. Split the sentence on the single space character. For each original word, look it up once and keep the word itself when there is no entry. Join the results with single spaces.

The key insight is that each output word depends only on the matching input word. We look up input words and never look up outputs, so chaining cannot happen. Splitting on `" "` keeps an empty string for each extra space, so the join restores the spacing.

**Why it is optimal:** Let $M$ be the total length of the mapping lines, $S$ the length of the sentence and $T$ the length of the output. A program must write $T$ characters. It must read the sentence, because every character can change the output. When a sentence word has no mapping, it must also check every mapping line, because any unread line could have been a mapping for that word. So $\Omega(M + S + T)$ work is needed in the worst case, and the dictionary method matches it in expected time.

**Complexity:** Expected $O(M + S + T)$ time. The hash map gives expected constant time per lookup after hashing the word, not a worst-case guarantee. Extra space is $O(M + S + T)$ for the dictionary, the word list and the output. $T$ can be much larger than $S$, because one long target can replace many short words.

**Variants:**

The source shows no variant. `Translator` in `solution.py` is my practice variant V1.

- It builds the dictionary once, so each request costs only its own sentence and output.
- A replacement builds a complete new dictionary beside the old one. It then swaps one reference to the pair `(version, table)`.
- A request reads that reference once. It therefore never mixes two versions, and a batch keeps one version from start to end.
- A lock orders concurrent writers, so an older version cannot overwrite a newer one. Readers take no lock. This relies on attribute assignment being a single reference swap in CPython.
- The cost is that both tables are in memory during a replacement.

**Follow-ups:**

**1. How would you run this under high traffic?**

I would first state numbers, because the source gives none. The following are my assumptions: a peak of 10,000 requests per second, 20 words per sentence, $10^5$ mappings per language pair, a 99th percentile latency target of 50 ms, and dictionary updates a few times a day.

- **Load estimate:** The peak is $2 \times 10^5$ lookups per second across the fleet. That is a small amount of dictionary work, so network handling and request parsing are likely to cost more. A load test must confirm it.
- **Memory estimate:** $10^5$ pairs of short words are a few megabytes of raw text. As Python objects they are likely a few tens of megabytes. Every server can hold the whole table.
- **Serving:** I would run stateless replicas behind a load balancer, each with the table in its own memory. A lookup then needs no network call. I would add replicas as traffic grows and keep spare ones in a second zone.
- **Process model:** CPython threads share one interpreter lock for this kind of work, unless it is a free-threaded build. I would run one worker process per core, or write the service in a language with parallel threads.
- **Protection:** I would cap the request size in bytes and in words, set timeouts, rate limit each client and reject early when queues grow.
- **Caching:** A remote cache of whole sentences probably costs more than the lookups it saves. I would add one only if measurements showed heavy repetition and costly translation. Its key must include the dictionary version.
- **Monitoring:** I would track request rate, errors, latency percentiles, the share of unmapped words and the version on each replica.

**2. How do you change the mappings while serving?**

The source of truth is a database or a file in version control. A build job turns it into an immutable, numbered snapshot with a checksum and puts it in object storage. Each replica downloads the snapshot, verifies it, builds the new table in the background and swaps the reference. A replica reports ready only after its first table is loaded. I would roll a new version out to a few replicas first. Rollback means publishing the last good content under a new, larger number, which fits the version rule in `replace_mappings`.

Different replicas can serve different versions for a short time. If one user must see one version, the request can carry a pinned version, and each replica keeps the last two tables.

**3. What if the mappings do not fit on one machine?**

I would first try to split by language pair, so each group of servers loads only its own pairs. If one table is still too large, I would partition it by a hash of the source word. A front server collects the distinct words of a sentence and sends one batched request to each partition. It keeps the frequent words in a local cache, keyed by version and word. Each request must name a version, so that all partitions answer from the same snapshot. This adds network latency and new failure cases, so I would avoid it while one machine is enough.

**4. What if a phrase can have its own translation?**

The problem changes, because I now need a rule for overlaps. A common rule is to take the longest phrase that starts at the current word, then continue after it. I would store the phrases in a trie (a prefix tree) keyed by words. With a longest phrase of $k$ words, a sentence of $n$ words needs at most $nk$ steps. I have not coded this follow-up.

**Pitfalls:**

- Calling `str.replace` once per mapping is wrong twice. It matches inside longer words, and it translates earlier results again.
- A loop that keeps translating while the word has a mapping breaks the no-chaining rule. It also never ends on a cycle such as `a` to `b` and `b` to `a`.
- `split()` with no argument collapses repeated spaces and also splits on tabs.
- Building the dictionary again for every request wastes most of the server time.
- Clearing and refilling the live dictionary lets a request see half of an update.
- The count line needs validation. A negative count would silently cut the list of lines from the end.

**How to say it in the interview:**

1. "I will confirm the rules: exact word match, one translation per original word, and unknown words stay."
2. "Scanning all mappings for every word is $O(nm)$, about $10^{10}$ here."
3. "I will build a dictionary once, then look up each word of the sentence once. That also rules out chaining."
4. "The expected time is linear in the input plus the output." Then write the code and run the chain case `a b c`.
5. "For high traffic, the table is small and read-mostly, so I copy it into every stateless replica."
6. "I update it with numbered snapshots and an atomic swap, then discuss partitioning only if the table outgrows one machine."
