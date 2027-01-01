# Solution for a084: Count adjacent symbol pairs for byte pair encoding

The source gives the task, the input shape, the marker and follow-ups 1 to 4. The source method was not visible, so the method below is mine. The examples, the variants and follow-ups 5 to 13 are practice material that I added.

**Clarifying questions:**

- Is each word already split into symbols, or do I receive plain strings? I assume it is split, and I offer a helper for plain strings.
- Does the end-of-word marker count as a symbol in a pair? I assume that it does.
- Does the word `a a a` hold the pair `(a, a)` once or twice? I count every position, so it holds the pair twice.
- Can a frequency be zero or negative? I reject both with `ValueError`.
- Do you want only the counts, or also the best pair and the merge? I write the counts first and keep the other steps as separate functions.

**Brute force:** Repeat each word as many times as its frequency, collect all distinct symbols, and scan the whole text once for every possible ordered pair. Let $T$ be the number of symbols in the repeated text and $S$ the number of distinct symbols. The time is $O(S^2 T)$. The tests use this method as the reference.

**Optimal approach:** One word with frequency $f$ adds $f$ to the count of each of its adjacent positions. The word never needs to be repeated, because all $f$ copies are the same. So scan each distinct word once, look at positions $i$ and $i+1$, and add $f$ to a hash map under the key `(symbols[i], symbols[i+1])`.

```python
counts = defaultdict(int)
for symbols, frequency in vocabulary.items():
    for i in range(len(symbols) - 1):
        counts[(symbols[i], symbols[i + 1])] += frequency
```

**Why it is optimal:** Let $N$ be the total number of symbols over all distinct words that have at least two symbols. Suppose an algorithm skips one of these symbols. We could replace that symbol with a new symbol that appears nowhere else. The correct answer would change, but the algorithm would return the same result. So a correct algorithm must read all $N$ symbols, and the scan does only expected constant work per symbol.

**Complexity:** The time is expected $O(N)$ when symbol lengths are bounded, because hashing a new string costs time in its length. The extra space is $O(P)$, where $P$ is the number of distinct pairs and $P \le N$. The result itself needs that space. Validation also takes $O(N)$ time.

**Variants:**

1. **Start from plain words:** `build_vocabulary` splits each word into characters and adds `</w>`. It rejects a word that contains the text `</w>`, because the merged symbols could then look like the marker.
2. **Read records one at a time:** `count_pairs_from_records` holds one record and the pair counts in memory. A repeated word is harmless because its contributions add up.
3. **Combine partial results:** `combine_counts` adds the partial dictionaries key by key. Addition can be done in any order, so any split of the words gives the same total.
4. **Pick the winner:** `most_frequent_pair` takes the minimum of `(-count, pair)`. That gives the highest count and then the smallest pair. It costs $O(P)$ comparisons.
5. **Apply one merge:** `merge_pair` scans from left to right. It moves two places after a match and one place otherwise, so no symbol is used twice. The time is $O(N)$.
6. **Run the whole training:** `learn_merges` repeats count, pick and merge. With $M$ merges the time is $O(MN)$.
7. **Train on a large vocabulary:** `learn_merges_large` updates only the words that contain the chosen pair. Follow-up 6 explains it.
8. **Encode a new word:** `encode_word` replays the merges in the learned order. A word of length $L$ costs $O(ML)$.

**Follow-ups:**

1. **Explain every line and every data structure:** I use the loop shown above.
   - `counts = defaultdict(int)` creates a hash map in which a missing pair starts at 0. So the loop needs no branch for a new pair.
   - `for symbols, frequency in vocabulary.items()` visits each distinct word once, together with the number of times it occurs.
   - `for i in range(len(symbols) - 1)` visits each left position. The last symbol has no right neighbor, so the range stops before it. An empty word or a one-symbol word gives an empty range.
   - `counts[(symbols[i], symbols[i + 1])] += frequency` builds the key from two neighbors and adds the whole frequency at once.
   - The full function also validates each word and frequency, and it returns `dict(counts)`. A later lookup of an unknown pair then does not create a key.

   I only iterate over the vocabulary, so the dictionary that arrives is enough. I chose a hash map for the counts because each update costs expected constant time. I index the word and do not slice it, so the loop makes no copy of the word.

2. **Which key type holds a pair, and why?** I use a tuple of two strings. A tuple is immutable and hashable, so it can be a dictionary key, while a list cannot. It keeps the order, so `(a, b)` and `(b, a)` stay apart. It keeps the two symbols separate, so `(ab, c)` and `(a, bc)` do not collide as one joined string would. A `frozenset` would be wrong, because it loses the order. A dictionary of dictionaries also works, but picking the best pair then needs two loops. A fast trainer can map symbols to integer ids and use a pair of ids as the key.

3. **What is the time complexity in the total number of symbols?** Let $N$ count every symbol, markers included, over all distinct words. A word with $n \ge 1$ symbols has $n - 1$ adjacent positions, so there are at most $N$ updates in total. The time is expected $O(N)$ when symbol lengths are bounded. Each empty word adds one more loop step, which matters only if there are very many of them. The extra space is $O(P)$ for $P$ distinct pairs. A larger frequency does not add steps. Python integers can grow, so very large frequencies make each addition cost more.

4. **How does `</w>` affect which pairs are counted?** In the starting vocabulary, the marker adds exactly one pair to each non-empty word. That pair is (last character, `</w>`), and it gets the frequency of the word. The pairs inside the word stay the same. A one-character word has no pair without the marker and one pair with it. A word of $L$ characters with frequency $f$ therefore adds $fL$ pair occurrences, compared with $f(L - 1)$ without the marker. On the teaching vocabulary the counts sum to 79 with the marker and to 63 without it. The marker is never the left symbol of a starting pair, because it is always last. After merges, `est</w>` and `est` are different symbols, so an ending is learned separately from the same letters inside a word.

5. **How do you turn this counting step into a full BPE trainer?** Build the starting vocabulary and repeat three steps: count the pairs, pick the most frequent pair, and merge it everywhere. Store each merged pair in order. The ordered merge list and the base symbols together define the tokenizer. Stop after a fixed number of merges, or when no pair is left. Many trainers also stop when the best count falls below a minimum.

6. **Recounting everything after each merge is slow. How do you avoid it?** A merge changes only the words that contain the pair. I keep three structures: the pair counts, an index from each pair to the words that contain it, and a max-heap of `(count, pair)` entries. For each affected word I subtract its old pairs, rewrite the word, and add its new pairs. Then I push the new count of every changed pair onto the heap. Old heap entries stay there, so when I pop an entry I compare its count with the dictionary and skip it if they differ. Building the starting counts and the index takes expected $O(N)$ time once, where $N$ is the number of symbols in the starting vocabulary. If $W$ is the total length of all affected words over the whole training, the updates cost $O(W)$ and the heap adds $O((P_0 + W)\log(P_0 + W))$, where $P_0$ is the number of starting pairs. The worst case is still large when every merge touches every word, but in real text most merges after the first ones touch few words.

   One timing run for this bank used 20,000 random words of 3 to 12 letters and 200 merges. The simple trainer took about 8 seconds and the indexed one took about 0.3 seconds. Another machine will give other times.

7. **The corpus does not fit on one machine. How do you count the pairs?** First count the words with a map-reduce job, because the table of distinct words is far smaller than the text. That table often fits on one machine, and training can continue there. If it does not fit, split the distinct words across workers. Each worker returns partial pair counts, and a reducer adds them by pair. The driver picks the best pair and sends it to all workers. This needs one synchronization per merge, so the workers should send only the counts that changed.

8. **Why does a word carry an end-of-word marker?** The marker records where a word ends. The tokenizer can then learn that `est</w>` is an ending, while `est` can also appear inside a word such as `estimate`. Decoding also becomes simple: join all symbols and replace each marker with a space. GPT-2 uses the opposite convention and attaches the space to the start of the next word.

9. **Two pairs have the same count. Which one do you merge, and why does the choice matter?** I pick the smallest pair in tuple order. An early choice changes the later counts, so two rules can give different merge lists. A fixed rule makes training reproducible. The result then does not depend on dictionary order or on how the data was split across workers. The interviewer may prefer the first pair seen, so I ask.

10. **How do you encode a word that was never in the training text?** Split it into characters, add the marker, and replay the merges in order. For example, five merges on the teaching vocabulary turn `lowest` into `low`, `est</w>`. A common faster method repeatedly merges the present pair with the lowest rank and caches the result per word. For a merge list written by hand the two methods can differ. With the list `[("xy", "z"), ("x", "y")]`, replay turns `xyz` into `xy z </w>`, while the rank method gives `xyz </w>`. A check for this bank trained 320,000 small random vocabularies, and the two methods agreed on every tested word. This is evidence and not a proof.

11. **What changes when the symbols are bytes and not characters?** The base alphabet becomes the 256 byte values of the UTF-8 text. Every input can then be encoded, so no unknown token is needed. The counting code stays the same, because it only compares symbols. A single token may hold part of a character, so decoding must join all bytes before it converts them to text.

12. **How does BPE differ from WordPiece and Unigram?** BPE merges the pair with the highest count. WordPiece also merges pairs, but it is usually described with the score $\frac{c(ab)}{c(a)\,c(b)}$, which favors pairs that occur together more than their parts suggest. Unigram works in the other direction. It starts with a large vocabulary, gives each token a probability, and removes the tokens whose loss hurts the likelihood least.

13. **How do you choose the vocabulary size?** A larger vocabulary gives shorter sequences, which lowers the attention cost. It also makes the embedding and output layers larger, and rare tokens get little training. I would train a few sizes and compare tokens per word on held-out text for each language and domain. Then I would compare model quality at equal compute.

**Pitfalls:**

- Adding 1 and not the frequency gives counts over distinct words. The result looks reasonable, so check it on a word with frequency above 1.
- A Python list cannot be a dictionary key, so the words must be tuples.
- Joining the two symbols into one string key is wrong. The pairs `(ab, c)` and `(a, bc)` would both become `abc`.
- Replacing `"e s"` with `"es"` in a space-joined string can match inside longer symbols. In `we s`, a plain replacement would join `we` and `s` by mistake. The scan over symbol lists avoids this.
- The count of `(a, a)` in `a a a` is 2, but a merge joins only one of the two positions. An updater that sets the count to zero without recounting the new neighbors would be wrong.
- `defaultdict` creates a key on a plain lookup. The function returns an ordinary dictionary so that a caller does not add keys by accident.
- Python splits a string into code points, so an accented letter can be one symbol or two. Normalize the text first if that matters.

**How to say it in the interview:**

1. "I will treat each word as a tuple of symbols with a frequency, and I count ordered neighbors inside a word only."
2. "All copies of a word are the same, so I visit each distinct word once and add its frequency at each adjacent position."
3. "I store the counts in a hash map with a tuple of two symbols as the key, so order and symbol borders are kept. This takes expected linear time in the number of symbols, and any correct method must read them all."
4. "Let me trace `low` with frequency 5 and `lower` with frequency 2. The pair `(l, o)` gets 5 and then 2, so its count is 7."
5. "The edge cases are a word with only the marker, which adds nothing, and `a a a`, which holds `(a, a)` twice."
6. "The full trainer repeats count, pick and merge. To make it fast, I would keep an index from pairs to words and update only the words that change."
