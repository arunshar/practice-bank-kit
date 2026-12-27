# f059: Document target coverage and minimum window

**Clarifying questions:**

1. Does the shortest excerpt mean the fewest characters or the fewest words? I assume characters, and I can swap the measure.
2. Is matching case-insensitive? I assume yes.
3. How should I treat `don't`, `well-known` and `3.14`? I keep an inner apostrophe or hyphen, and every other mark splits words.
4. What do I return when the targets are not covered, and which excerpt wins a tie? I assume `None` and the leftmost one.
5. Should the excerpt keep punctuation at its outer edges? I assume that it starts and ends on a word.
6. Can a target be a phrase or an empty string? I assume that each target is one word, and I reject anything else.

**Brute force:** Split the document into $W$ words. For each start word, extend the end one word at a time and update the counts. Stop at the first end that covers the targets, because a longer end only adds characters. This takes $O(W^2)$ expected time after the split.

**Optimal approach:** Keep offsets while splitting, drop the words that are not targets, and slide a window over the rest.

The first insight is about offsets. Comparison needs normalized words, but the answer needs original text. So each word stores its normalized text together with its `start` and `end` in the original. Nothing has to be mapped back later.

The second insight is that a shortest excerpt starts and ends on a target word. Any other edge word could be cut off, and the excerpt would still cover the targets. So the window only has to look at target words, which I call hits.

The third insight is that coverage is monotone. A longer window never loses coverage. So when the right edge moves forward, the best left edge never moves back.

1. Normalize the targets and count them in `need`. Set `unmet` to the number of distinct targets.
2. Split the document and keep the hits. Count them to get the counts and the coverage answer.
3. For each hit, add it to the window. Lower `unmet` only when its count becomes equal to its need.
4. While `unmet` is 0, measure from the start of the left hit to the end of the right hit. Save the span if it is strictly shorter. Then drop the left hit, and raise `unmet` if that hit had exactly the needed count.
5. Slice the original document once at the end.

Here is the trace for example 1, where `need` is two `the` and one `cat`:

| Right hit | Window checked while covered | Characters | Left hit after |
|---|---|---|---|
| `The` at 0 | none | | `The` at 0 |
| `cat` at 4 | none | | `The` at 0 |
| `The` at 19 | `(0, 22)` | 22, saved | `cat` at 4 |
| `the` at 28 | `(4, 31)` | 27 | `The` at 19 |
| `CAT` at 32 | `(19, 35)` | 16, saved | `the` at 28 |

**Why it is correct:** Let hits $l$ to $r$ form any shortest covering excerpt. The left edge passes $l$ only after some window from $l$ to $r'$ covered the targets. If $r' < r$, that window would have fewer characters than a shortest one, which is a contradiction. So the left edge is at most $l$ when the right edge reaches $r$. Every window from that left edge to $r$ contains the excerpt, so it also covers the targets. The inner loop therefore continues until it checks $l$ to $r$ itself. The loop checks every shortest excerpt, so it can also list all the ties.

The same argument works for the number of words, because both measures shrink strictly when a hit is dropped from either end.

**Why it is optimal:** A deterministic algorithm must read a constant fraction of the input in the worst case. Let the document be $n$ characters of `a a a ... a` and the targets be `a, b`. The answer is "not covered". If the algorithm skips one of the letters, we can change that letter to `b`, and the old answer becomes wrong. So it must read all of the roughly $n/2$ letters. For the targets, let both the document and the target list hold $k$ copies of `a`. The answer is "covered". Changing any unread target to `b` makes that answer wrong, so all $k$ targets must be read. Together this gives $\Omega(n + t)$ in the worst case, where $t$ is the total target length.

**Complexity:** Let $n$ be the document length, $t$ the total target length, and $d$ the number of distinct targets.

- **Time:** The split reads each character a constant number of times. Each hit enters the window once and leaves it at most once. The total is $O(n + t)$ in expectation with a hash table.
- **Space:** My code stores all the words, so it uses $O(n + t)$. Keeping only the hits as they are found would lower this to the hits plus $O(d)$ table entries.

**Variants:**

- **Fewest words:** Each word also stores its index among all words. The length becomes the difference of the two indices plus one. The loop does not change.
- **All ties:** A strictly shorter span replaces the list, and an equal length appends to it. Each left hit is yielded at most once, so the list has no duplicates and is ordered by start.
- **Many queries:** `DocumentSearcher` stores the list of places for each word once. A query merges the lists of its $d$ distinct targets and slides the same window. With $P$ places in those lists, the query costs $O(P \log d)$ plus the target length. It does not read the rest of the document, except to copy the excerpt.

**Follow-ups:**

1. **A document that arrives as a stream:** I split words as characters arrive and keep a running offset. I need to hold a partial word and one character of lookahead for a joiner. The window keeps only its hits in a queue. That queue can still grow, for example when one target is common and another is missing. To bound it, I keep a separate queue for each target, with only its latest `need` places. The best start is the oldest place over all the queues, and an ordered structure finds it in $O(\log t)$. The memory is then bounded by the target list. I return offsets, and the caller reads the excerpt from storage. If storage is not available, I must also buffer the text from the earliest kept place onward.
2. **Many target lists for one document:** I build the word index once, as `DocumentSearcher` does. For many documents, this becomes an inverted index from a word to its documents and places. I first intersect the document lists to find the documents that hold every target, and then I run the window in each one.
3. **Phrase targets:** I normalize a phrase into a list of words. A hit then has a start word and an end word, so I look for the phrase in the word list. With several phrases, an Aho-Corasick automaton over words finds all the hits in one pass. Hits can now have different lengths and can overlap, so I must ask whether overlapping hits both count. The window also needs care, because the last hit to start may not be the last one to end.
4. **Targets in a fixed order:** The count window is not enough, because it ignores order. For each target position $j$, I keep the latest start of a chain that matches the first $j$ targets in order. A new word updates the positions that hold this word, from the last position to the first. When the final position is updated, I compare the span. This takes $O(W + U)$ time, where $U$ is the number of updates, and $U$ is at most $W$ times the number of targets.
5. **Word forms:** I add a stemmer or a lemma table as the last step of normalization, for the document and the targets alike. The offsets stay original, so the excerpt is unaffected. The cost is false matches, so I would make this step an option.

**Pitfalls:**

- Do not clean the whole document first and search the cleaned text. Removing characters shifts the offsets, and the original excerpt is lost.
- Do not rebuild the excerpt by joining words with spaces. That loses the original punctuation and capital letters.
- Case folding can change the length of a word. For example, `Straße` folds to `strasse`. Take the end offset from the original text and never from the length of the normalized word.
- Splitting on whitespace alone leaves `dog.Then` as one word. Deleting the punctuation there gives `dogthen`, which matches nothing.
- Lower `unmet` only when the count becomes equal to the need. A test with `>=` counts extra copies again.
- Measure the window before dropping the left hit, and use `while` for the shrink step.
- Return `None` for "not covered" and `""` for "no targets", so the caller can tell them apart.

**Source check:** The source shows only a summary, so there was no source answer to check. The code agrees with a brute force over all word ranges on seeded random documents.

**How to say it in the interview:**

1. "I want to fix the rules first. Matching ignores case, inner apostrophes and hyphens stay, repeats count, and the shortest excerpt means the fewest characters."
2. "The brute force tries every start word and extends it, and that is quadratic in the number of words."
3. "I split the document once and keep the original offsets next to each normalized word. I compare the normalized words, but I return a slice of the original text."
4. "I keep only the target words, because the best excerpt must start and end on one. Counting them already answers the coverage and count parts."
5. "Then I slide a window. I grow the right edge, and while all the needs are met I record the length and drop the left word. Each word enters and leaves once, so the work is linear."
6. "I will test repeated targets, a missing target, punctuation next to words, and a tie. If you prefer the fewest words, only the measure changes."
