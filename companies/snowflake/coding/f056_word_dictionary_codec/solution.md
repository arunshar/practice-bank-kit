# f056: Serialize and deserialize a dictionary trie (solution)

**Clarifying questions:**

- Does `serialize` take the word list or a built trie? I take the list and build the trie inside.
- Can the empty word appear? I allow it, so the root can be the end of a word.
- Are the letters only `a` to `z`? I assume yes. This leaves other characters free to use as marks.
- Is a small string a goal, or is any correct format fine? I start with a simple format and then shrink it in variant 2.
- Can the text be damaged? I check it and raise `ValueError`.

**Brute force:** Sort the words and join them with commas. This is correct after one extra rule separates `[]` from `[""]`. Let $T$ be the total number of letters and $W$ the number of words. The text has about $T + W$ characters, so a prefix that 1,000 words share is written 1,000 times. A second slow idea writes one record per trie node, with the full path to the node. For one word of length $n$ this writes $1 + 2 + \dots + n = O(n^2)$ characters.

**Optimal approach:** Write down the moves of a depth-first walk over the trie. There are three moves.

| Mark | Meaning |
|---|---|
| a letter | Go down to the child with this letter. |
| `*` | A word ends at the current node. |
| `^` | Go back up to the parent. |

The key insight is that the decoder does not need node numbers or pointers. It keeps one path of letters. A letter extends the path, `^` removes its last letter, and `*` means that the current path is a word. Each trie edge is written once, so a shared prefix is written once.

The words `car`, `care`, `cart` and `dog` become `car*e*^t*^^^^dog*^^^`.

| Read | Path after it | Word found |
|---|---|---|
| `car*` | `car` | `car` |
| `e*` | `care` | `care` |
| `^t*` | `cart` | `cart` |
| `^^^^` | empty | none |
| `dog*` | `dog` | `dog` |
| `^^^` | empty | none |

The walk visits children in letter order, and it reports a node before its children. A word therefore comes before its extensions, and the words come out sorted. The decoder needs no sort. The empty dictionary becomes the empty string, and `[""]` becomes `*`.

**Why the round trip is exact:** The path in the decoder equals the path of the encoder's current node after every move, by induction on the moves. The encoder writes `*` exactly at the nodes that end a word, so the decoder yields exactly those words.

**Strict decoding:** The decoder accepts a text only if the walk could have made it.

- Letters that leave the same node must increase, so a branch cannot repeat.
- `*` must come first in the text or right after a letter.
- `^` cannot come right after a letter, because every leaf of the trie ends a word.
- The path must never climb above the root, and it must be empty at the end.

Each accepted text then describes one trie in the one order that the encoder uses. The tests check this property on all short texts: decoding fails, or encoding the result gives back the same text.

**Why it is optimal:** `serialize` must read all $T$ letters. If it skipped one, two inputs that differ only there would give the same text. It must also look at each of the $W$ words, so it needs $\Omega(T + W)$ time. `deserialize` returns new strings with $T$ letters in total, so building the output already takes $\Omega(T + W)$ time. Unique words allow at most one empty word, so $W \le T + 1$. The time bounds below match for a fixed alphabet. This argument covers time only. I do not claim that the text is the shortest possible.

**Complexity:** $P$ is the number of different non-empty prefixes, which is also the number of trie nodes without the root, so $P \le T$. $H$ is the length of the longest word, and $L$ is the length of the text. The base text has $P$ letters, $P$ climbs and $W \le P + 1$ word marks, so $L \le 3P + 1$.

| Function | Time | Extra space |
|---|---|---|
| `serialize`, `serialize_compact` | $O(T)$, since sorting at most 26 children per node is constant work per child | $O(P)$ for the trie |
| `deserialize`, `deserialize_compact` | $O(L + T)$ | $O(H)$ beyond the output and one list of size $O(T)$ |
| `iter_words` | $O(L + T)$ in total | $O(H)$ plus one chunk |
| `serialize_any` | $O(T + P \log A)$ for $A$ different characters | $O(P)$ |
| `deserialize_any` | $O(L + T)$ | $O(H)$ beyond the output |
| `contains` | $O(L)$ worst case | $O(1)$ |

**Variants:**

1. **Arrival in chunks:** The decoder looks at one character at a time and keeps only the current path. A generator can therefore yield a word as soon as its `*` arrives. The base `deserialize` is this generator run on one chunk. The caller must accept that an error can come after some good words.
2. **Smaller string:** Every run of climbs follows a word, because every leaf ends a word. So one number can replace `*` and the climbs after it. The number says "a word ends here, now climb this many levels". The first example becomes `car0e1t4dog3`, which has 12 characters where the base text has 20. The last number climbs to the root, so a missing end is noticed. A climb of $k$ costs $1 + k$ characters in the base text, and it costs the digits of $k$ here. The digits never cost more, so the text is never longer. Each number is at most the length of its word, which gives the limit $P + W \cdot D$.
3. **Any characters:** A real `*`, `^` or `\` gets a `\` in front. The decoder takes the character after a `\` as a letter, and it refuses a `\` before anything else. Digits are ordinary letters here, so this variant uses the base format.
4. **Lookup on the string:** Keep the current depth and the number of leading letters that match the word. A letter can extend the match only when the current path is fully matched. A `*` at the right depth with a full match means success. A climb out of a matched node means failure, because each prefix has only one node and its whole branch is now over.

**Follow-ups:**

1. **Sorted words joined with commas:** This is simple, and it wins on small or unrelated words. For the first example it needs 17 characters, while the base text needs 20 and the compact text needs 12. For `["snow"]` it needs 4, against 9 and 5. The trie wins when prefixes are long and shared. I ran 26 words that share 1,000 letters and differ in the last one. The joined text had 26,051 characters, the base text had 2,078, and the compact text had 1,055. A general compressor such as gzip on the sorted list is also a fair baseline to measure.
2. **Shared endings:** A trie shares only prefixes. Merging equal subtrees gives a directed acyclic word graph, which is the smallest deterministic automaton for the words. The text then needs node numbers, because two edges can point to the same node. I would write the nodes with children before parents, and each edge as a letter plus the number of its target. Numbers cost space, so I would measure it on the real dictionary first.
3. **One lookup in a huge file:** Cut the sorted words into blocks of, for example, 64 KB, and encode each block on its own. Keep a small index with the first word and the byte offset of each block. A lookup does a binary search in the index and then reads one block. Each block repeats a few prefixes, which is the price of random access.
4. **Merging two dictionaries:** `iter_words` gives each dictionary as a sorted stream. Merge the two streams and drop equal neighbors. The writer can also run as a stream. For each new word it finds the common prefix with the previous word, climbs to it, and writes the remaining letters. Memory is then $O(H)$ for the two readers and the writer.
5. **Damage and new versions:** The strict decoder catches many errors, but a changed letter can still give another valid dictionary. I would add a header with a version number, the word count and a checksum such as CRC32. A new reader looks at the version and picks the matching decoder. An old reader refuses a version that it does not know.

**Pitfalls:**

- A format without a word mark loses `car` when `care` is also present.
- `[]` and `[""]` must not give the same string.
- Recursion fails on a word longer than about 1,000 letters, because of Python's default limit. The code uses an explicit stack.
- `str.isdigit` accepts characters such as `²`, and `int` then fails or reads a foreign digit. The code compares with the ten ASCII digits.
- The order of a Python dictionary is insertion order. Without sorting the children, the result is not sorted and the text depends on the input order.
- Copying the path at every node costs $O(n^2)$ for one long word. The code builds a string only when a word ends.

**How to say it in the interview:**

1. "I will confirm the alphabet, the empty word, and whether size matters."
2. "Joining sorted words works, but it repeats shared prefixes. I will write the walk over the trie, so each edge appears once."
3. "I need three symbols: a letter goes down, a star ends a word, and a caret goes up." Then trace `car`, `care`, `cart` and `dog` by hand.
4. "The decoder keeps one path. Children are visited in order, so the words come out sorted." Then write both functions with an explicit stack.
5. "Both directions are linear in the letters. I will test the empty list, the empty word, a word inside another word, and one very long word."
6. "To make it smaller, I merge the star and the carets after it into one number."
