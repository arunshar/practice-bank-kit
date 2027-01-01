# r005: solution

**Clarifying questions:**

- Does each handler receive the previous handler's output, or the original message? This decides the whole design, and reported candidates lost time on it.
- Should the store keep the raw text or the transformed text?
- Does a keyword match a whole word or any substring, and is search case sensitive?
- If the same text was logged twice, should search return it twice?
- Which happens more often, logging or searching?

Interviewers reportedly dismiss generic edge-case questions, so keep each question tied to the handler contract.

**Brute force:** Keep the messages in a list. For each search, split every message and test each word against a set of the keywords. With $C$ total stored characters, a search costs $O(C)$ expected time plus the time to read the keywords. A write only copies one reference. This is a good answer when searches are rare.

**Optimal approach:** The logger is a small loop over objects that share one method.

- **Handlers:** Each behavior is a Strategy, which means an object with a common `handle` method. The base logger composes them as a pipeline. It carries the message forward and combines the print flags with a logical AND.
- **Independent contract:** The handlers do not change. A second logger passes the original message to each one and prints each allowed copy.
- **Search lives outside the handler:** `StoreHandler` writes to a `SearchableStore`, and the store owns `search`. A later handler can reuse the same store class, and the handler does not change when the index changes. The source describes this reuse as the main grading point.
- **Key insight:** Do the splitting work once, when a message is written. An inverted index maps each word to the positions of the logs that contain it. Positions are added in increasing order, so every list is already sorted.
- **Query:** Merge the sorted lists of the keywords. Equal positions are neighbors in the merged stream, so comparing with the previous position removes duplicates. No separate sort or set of seen logs is needed.

On example 3, `import` has positions $[1, 2]$ and `failed` has $[0, 2]$. The merge gives $0, 1, 2, 2$, and dropping the repeated 2 gives logs 0, 1 and 2.

**Why it is optimal:** Let $k$ be the number of distinct keywords, $P$ the total length of their position lists, and $R$ the number of results.

- A write must read the whole message, because any unread character could change its words. So linear time per write cannot be improved for an index that is ready at once.
- A search must read the keywords and write $R$ results. With one keyword, $P = R$, so the search matches that bound.
- With $k$ keywords, a log appears in at most $k$ lists, so $P \le kR$. The merge costs $O(P \log k)$, which is within a factor of $k \log k$ of the output size.
- A method that only compares positions needs $\Omega(P \log k)$ comparisons in the worst case. For $k$ disjoint lists of equal length, the number of possible interleavings is $P!/((P/k)!)^k$, and its logarithm is $\Theta(P \log k)$.
- Positions are integers, so a method that is not limited to comparisons can do better. Marking hits in an array of $n$ flags takes $O(P + n)$ time and $O(n)$ space, where $n$ is the number of logs. That wins when the keywords match a large share of the logs.

**Complexity:** Hash operations are expected time. $L$ is the message length.

| Operation | Time | Extra space |
|---|---|---|
| Remove, truncate or capitalize | $O(L)$ for a short fixed target | $O(L)$ |
| `WordStore.append` | $O(L)$ | $O(L)$ while the message is split, and one position per distinct word stays in the index |
| `WordStore.search` | $O(P \log k)$ plus reading the keywords | $O(k)$ plus the output |
| `search_with_repeats` | $O(P)$ plus reading the keywords | $O(k)$, results are streamed |
| `SubstringStore.append` | $O(1)$ amortized | one reference |
| `SubstringStore.search` | $O(kC)$ for typical text | the output, plus one message copy at a time when case is ignored |

The index holds one entry per distinct word, plus one integer for each pair of a log and a distinct word in it.

**Variants:**

- **Independent handlers:** `IndependentLogger` keeps `message` unchanged and writes each result to a separate `output` variable. A refusal affects only that handler's own copy.
- **Case-insensitive search:** Normalize words on write and keywords on read with `casefold`. Return the original text. To support both modes on one store, keep two indexes and pay for the extra memory.
- **Repeats allowed:** Walk each keyword's list in turn. The merge is gone, and the first result is available at once.
- **Substring search:** A word index cannot answer this directly. `SubstringStore` scans, which gives cheap writes and slow reads. For heavy reads, index every run of three characters (trigrams). Intersect the lists of the keyword's trigrams to get candidates, then check each candidate, because the trigrams may occur in the wrong places. Keywords shorter than three characters fall back to a scan.
- **Configuration:** `build_handlers` turns names and settings into objects. Callers pass their own types in `extra_types`, so no global state changes.

**Follow-ups:**

1. **Punctuation and fuzzy matching:** Put one tokenizer function in front of both writing and searching, so that they agree. It can strip punctuation, but names such as `user_id` or `10.0.0.1` need a stated rule. For fuzzy matching, first find candidate words in the vocabulary by shared trigrams, then keep those within a small edit distance. Finally search the kept words as normal keywords. The vocabulary is usually much smaller than the logs, so this avoids comparing the query with every message.
2. **Production logger:** Measure first. The caller should not wait for slow output, so `log` places the message in a bounded queue and a worker thread writes batches. The team must choose what happens when the queue is full: block, drop low-severity messages, or sample. Count the drops. Flush on shutdown, and accept that a crash can lose the queued messages unless they are written to disk first. Check the severity level before building an expensive message. Protect the store and its index with one lock, because an append changes both.
3. **Very many messages:** Memory grows without limit in this version. Split the logs into segments by time. Keep the newest segment in memory, and write older segments to disk with their own index. A search visits segments in time order and joins their results, so order is preserved. Delete whole segments when they expire. Store position lists as gaps between neighbors to compress them. Page the results. For more than one machine, partition the data and merge the partial results by timestamp and sequence number.
4. **Repeats acceptable:** The index can stay the same, and the query just concatenates the lists. The write can also skip the per-message set, which saves a little work, but then a log that repeats a word appears several times for one keyword. The messages themselves are still stored once. Repeats save the merge, but they can send up to $k$ copies of a log to the caller.
5. **Database or remote API handler:** Write a new `LogHandler` subclass and pass it in. The logger does not change, and `test_new_handler_needs_no_logger_change` shows this with SQLite and one connection per call. Give the handler a `connect` function, so a pool can replace per-call connections later. Opening a connection each time adds a round trip or more to every log call, so I would suggest a pool and batches. For a remote API, add a timeout, limited retries with growing random delays, and a message id so that a retry is not stored twice. Decide the failure rule too. In the independent contract, I would catch and count one handler's error so that the others still run. The code here lets errors reach the caller, because hiding them by default would be a silent choice.
6. **Configuration and injection:** Handlers take their settings and their resources in the constructor, so tests can pass fakes. `build_handlers` reads the list from configuration and checks it at startup. To change handlers at run time, build a full new list and swap it in one step. To optimize, keep handlers without mutable state so they can be shared, and place truncation early when the output rules allow it. Reordering can change the result, so it needs a check. Run slow handlers on a worker.

**Read and write trade-off:** The plain list has the cheapest write and the slowest search. The word index costs more memory and more work per write, and it makes search depend on the matches. A middle choice is to append quickly and index in the background. Searches then use the index for old logs and scan the short new tail.

**Pitfalls:**

- Using `str.capitalize()` changes the first letter to upper case and the rest to lower case. The task wants `str.upper()`.
- A negative limit in `message[:n]` cuts characters from the end without an error.
- Stripping the trailing space in example 1 gives the wrong answer.
- Upper case can make text longer, since the German letter "ß" becomes "SS". Put truncation last if the limit is strict.
- Stopping the chain at the first refusal skips the handlers after the store.
- Using `if result:` to test for suppression confuses an empty printed message with `None`.
- Adding a position twice for a repeated word breaks the count of results when repeats are allowed.
- Lowercasing by default breaks the case-sensitive version.
- Putting `search` on `StoreHandler` forces every later storing handler to copy it.

**How to say it in the interview:**

1. "First I want to confirm the contract. Does each handler take the previous output, or the original message?"
2. "I will give each behavior its own class with one `handle` method. The logger only loops and combines the print flags, so a new handler needs no logger change."
3. "I will write the four handlers and run your two examples, including the trailing space. I will reject a negative limit."
4. "Search belongs to a separate store interface. A scan is the simple version. If reads matter, I will index words by position when I write."
5. "The position lists are sorted, so I can merge them and skip equal neighbors. That keeps the order and returns each log once in $O(P \log k)$."
6. "With the time left, I would discuss slow handlers, a bounded queue, failure rules, and time-based segments for large volumes."

In an AI round, settle each handler's rules first, let the tool write one class at a time, and then ask it for tests. Explain every line. One reported candidate finished the handlers quickly with an AI tool and still failed, so save time for extensibility and optimization.
