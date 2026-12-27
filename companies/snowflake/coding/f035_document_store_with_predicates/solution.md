# Solution f035: Document store with predicate queries

**Clarifying questions:**

- `InsertDoc` takes only a name, so where does the text come from? I pass in a `read_file` function, which also makes testing easy.
- Does `&&` bind tighter than `||`? Can parentheses or negation appear?
- What counts as a word? I ask about case, punctuation and partial matches.
- What happens on a malformed predicate, an unknown file, or a second insert of the same name?
- Are there many more queries than inserts? This decides how much work to do at insert time.

**Brute force:** Keep the raw text of each document. For every check, split the text into words again and scan them for each term. A document with $N$ characters and a predicate with $m$ terms cost up to $O(Nm)$ per check. `GetAllFiles` repeats this for every document.

**Optimal approach:** Do the text work once, at insert time, and keep two maps.

- The first map goes from a file name to the set of its words. `CheckContains` uses it.
- The second map goes from a word to the set of files that contain it. This is an inverted index, and `GetAllFiles` uses it.

The key insight is that one parsed predicate serves both methods. The parser turns the string into postfix order, where each operator comes after its operands. `a && b || c` becomes `a b && c ||`. A small stack then evaluates it from left to right.

- For `CheckContains`, the stack holds booleans. A term pushes "is this word in the set of the document".
- For `GetAllFiles`, the stack holds sets of files. A term pushes the file set of that word, `&&` becomes intersection, and `||` becomes union.

The parser is the shunting-yard method. It keeps waiting operators on a stack. When a new operator arrives, it first sends out each waiting operator that binds at least as tightly. One flag, `need_operand`, records whether a term or an operator must come next. That flag catches missing terms and missing operators. The tokenizer rejects unknown characters such as a single `&`, and the operator stack catches unbalanced parentheses.

When the base grammar has only `&&` and `||`, a shorter answer also works. Split the string on `||`, split each part on `&&`, and test `any(all(...))`. It is a good first version in the interview. Say that it must still reject an empty part, a part with two words and a stray `&` or `|`. It also does not extend to parentheses.

**Why it is optimal:** An insert must read all $N$ characters, because an unread character could change a word. A check on a predicate such as `a && b && c` must read every term when all the earlier ones are true. So linear time in the predicate length is necessary in the worst case, and expected linear time is what the method takes. `GetAllFiles` must at least write its answer. I do not claim a matching lower bound for it, because intersecting two large sets can cost far more than the size of the answer.

**Complexity:** Let $N$ be the characters in the document, $L$ the characters in the predicate, $m$ its number of terms, and $F$ the number of files. All bounds are expected time, because they use hashing. They treat a file name as constant size.

| Operation | Time | Extra space |
|---|---|---|
| `insert_doc` | $O(N)$, plus the old word set on a replacement | $O(N)$ |
| `check_contains` | $O(L)$ | $O(L)$ |
| `get_all_files` | $O(L + mF)$ worst case, plus sorting the answer | $O(L + mF)$ worst case |

The worst case of `get_all_files` looks the same as testing every file, but the usual cost is much lower. An intersection scans only the smaller set, and a union costs the sum of its two sides. A query on rare words touches only the files that hold them. The two maps together store each (file, distinct word) pair twice.

**Variants:**

1. **Parentheses and negation:** The same parser handles both. An opening parenthesis waits on the stack until its partner arrives. A prefix `!` waits there too, and it leaves before any `&&` or `||` because it binds tightest. For sets, `!` means all stored files minus the operand, which costs $O(F)$ each time. For `a && !b`, a query planner should compute the difference $A \setminus B$ directly, and this costs only $O(|A|)$.
2. **Sharded store:** `shard_of` hashes the file name with CRC-32 and takes the remainder. Python's own `hash` of a string differs between processes, so it would send a file to the wrong shard after a restart. `insert_doc` and `check_contains` go to one shard. `get_all_files` asks every shard and merges the sorted answers. No file is in two shards, so the merge needs no duplicate removal. Negation also stays correct, because each shard complements within its own files.

**Follow-ups:**

1. **GetAllFiles:** The inverted index above answers it. Replacing a document must remove its name from the sets of words that disappeared. The code compares the old and new word sets, so unchanged words cost no index update.
2. **Distributed version:** I would split by document.
   - **Partition by document:** Each shard holds whole documents and a local index for them. An insert touches one shard, so it is atomic there. A check goes to one shard. A `GetAllFiles` query goes to all shards, so its latency follows the slowest one.
   - **Partition by term:** Each shard holds the full file set of some words. A query touches only the shards of its terms. However, one insert writes to many shards, large file sets cross the network, and a very common word overloads one shard. I would choose this only when queries are short, inserts are rare and the fan-out is the bottleneck.
   - **Moving data:** A plain remainder moves most files when the shard count changes. I would hash into a fixed number of partitions, such as 1,024, and keep a table from partition to machine. Growth then moves whole partitions.
   - **Replicas:** Each partition has one leader and two followers in different zones. The leader writes the insert to a log, and it confirms after a majority has the entry. Reads that must see the latest insert go to the leader. Other reads can use a follower, which may be slightly behind.
   - **Failures:** An insert retry is safe because it replaces the same name. A version number per file stops an old retry from overwriting a newer document. If a partition stays down, the query either fails or returns a partial answer that is marked as partial. The client should choose, because a silent partial answer looks like a complete one.
   - **Large answers:** Return pages with a cursor on the file name. Each shard sends only its next page, and the front end merges them.
3. **Many threads:** The danger is a query that sees half of an insert. Read and split the file with no lock, because that is the slow part. Then take a lock only to change the two maps.

   ```python
   def insert_doc(self, filename):
       new_words = set(split_words(self._read_file(filename)))  # no lock here
       with self._lock:
           self._replace(filename, new_words)
   ```

   Two inserts of the same name can finish in the other order, so the older text could win. A per-file lock or a version number fixes this. Queries take the same lock, or a read-write lock when reads dominate. Another choice is immutable snapshots, where a writer builds new sets and publishes them with one reference change. Readers then never wait, and they may see slightly old data. Sharding also helps, because each shard has its own lock.
4. **Text in pieces:** Read the text chunk by chunk and add each finished word to the set. A word can be cut at a chunk border, so carry the unfinished run of word characters into the next chunk. Memory then depends on the number of distinct words and the longest word. Publish the document only after the last chunk, so that a failed upload changes nothing.
5. **Common and rare words together:** Python intersects by scanning the smaller set, so one `&&` is already cheap. For a long chain, collect all the operands and intersect from the smallest to the largest. On disk, store sorted file ids with skip pointers, and look up the rare ids in the long list. Compressed bitmaps are a good choice for common words.
6. **Repeated predicates:** Cache the parsed form by predicate string. It never becomes stale, because parsing does not depend on the documents. A cache of results needs invalidation. I would tag each result with the store version, or keep it for a short time when slightly old answers are fine.

**Pitfalls:**

- Evaluating strictly from left to right gives the wrong answer for `a || b && c`. Test that one, because `a && b || c` passes even with the wrong precedence.
- A substring test finds `cat` in `catalog`. Compare whole words.
- A replaced document leaves old names in the index unless they are removed.
- The sets in the index are shared. An in-place `&=` or `|=` on one of them corrupts the store.
- A lookup in a `defaultdict` adds an empty entry for each unknown query word, so queries would grow the index. Use `get`.
- A recursive parser reaches Python's recursion limit on deep parentheses. The stack version has no such limit.
- Stopping at the first true term can hide a syntax error later in the predicate.
- Calling `eval` on the predicate runs text from a client as code. Do not do it.

**How to say it in the interview:**

1. "I will first fix the rules. The text comes from a reader function, words are whole and ignore case, and `&&` binds tighter than `||`."
2. "Queries are more common than inserts, so I split the text once at insert time and keep a set of words per file."
3. "I turn the predicate into postfix order with an operator stack. That gives me precedence, clear errors, and room for parentheses."
4. "To check one file, I evaluate the postfix form with booleans. This is linear in the predicate."
5. "For GetAllFiles, I add a map from each word to its files. The same evaluation now runs on sets, with intersection and union."
6. "To distribute it, I partition by document. Inserts and checks go to one shard, and GetAllFiles asks all shards and merges. Then I would talk about replicas and slow shards."
