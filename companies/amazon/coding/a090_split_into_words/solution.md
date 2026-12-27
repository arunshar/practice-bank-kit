# a090: Solution

The source gives only a short summary, so the approach, the variants and the follow-up answers here are original to this bank.

**Clarifying questions:**

- Can I return any valid split, or do you prefer the fewest words? (The source says any one split.)
- Is a split really guaranteed, and what should I do if the guarantee is broken? (I raise `ValueError`.)
- How long can the text be, and is there a longest word?
- What does one `isWord` call cost? Is it a local lookup or a network call?
- What should the empty text return? (I return an empty list.)

**Brute force:** Start at the left. Try every first word that `isWord` accepts, then recurse on the rest, and back up when the rest fails. A text of $n$ characters has $n-1$ gaps, and each gap is either cut or not cut. There are $2^{n-1}$ ways to cut, so plain backtracking can take exponential time. The recursion can also be $n$ levels deep, and Python stops at about 1000 levels by default.

**Optimal approach:** The key insight is that the way you reached a position does not matter. If the first 40 characters can be split, the rest of the text does not care which words were used to split them. Each prefix therefore needs one stored fact.

Keep an array `previous_cut`. The entry `previous_cut[end]` is the start of the last word in some valid split of the first `end` characters, or -1 if no split exists. The empty prefix is valid.

1. For each `end` from 1 to $n$, look at each earlier `start`.
2. If the prefix ending at `start` can be split and `text[start:end]` is a word, store `start` and stop looking.
3. After the last position, walk back from $n$ through the stored starts. Reverse the pieces to get the answer.

Here is the trace for `"abcd"` with the words ab, abc and cd.

| end | prefix | last word found | previous_cut |
|---|---|---|---|
| 1 | a | none | -1 |
| 2 | ab | ab | 0 |
| 3 | abc | abc | 0 |
| 4 | abcd | cd | 2 |

The walk goes from 4 to 2 to 0, and it gives `["ab", "cd"]`. The word abc was found, but it never blocked the answer.

**Why it is correct:** Use induction on `end`. Any valid split of a nonempty prefix has a last word that starts at some `start`, and the part before it is a shorter prefix with a valid split. The loop checks every such `start`, so it finds a split whenever one exists. Every stored start is also backed by a real word and a solved shorter prefix.

**Why it is optimal:** The number of `isWord` calls is within a constant factor of the best possible in the worst case. Take the text $a^m c\,b^m$, so $n = 2m+1$. Suppose every run of a's is a word and every run of b's is a word. Every split has exactly one piece that contains the letter c. That piece has the form $a^p c\,b^q$ with $p$ and $q$ from 0 to $m$, so there are $(m+1)^2$ different candidates. If any one of them is a word, the text can be split.

An adversary answers "no" to each candidate until one is left, and this keeps the guarantee true. While two candidates are still unasked, a deterministic algorithm cannot know which one is the word, so any answer it returns could be wrong. It therefore needs at least $(m+1)^2 - 1 = (n+1)^2/4 - 1$ calls. The solution makes at most $n(n+1)/2$ calls. This argument covers the number of helper calls and says nothing about character work.

**Complexity:**

- **Helper calls:** There are at most $n(n+1)/2$, because each pair of `start` and `end` is asked at most once.
- **Character work:** Each call builds and hashes a piece of up to $n$ characters, so the total is $O(n^3)$ if the helper is a hash lookup. Say this aloud, because many candidates claim $O(n^2)$ and forget the slices.
- **With a longest word of $L$ characters:** There are at most $nL$ calls and $O(nL^2)$ character work.
- **Memory:** The array and the answer take $O(n)$.

**Variants:**

1. **No guarantee:** `split_or_none` runs the same loop and returns `None` when the last entry is -1. The base function calls it and raises `ValueError` on `None`.
2. **Known longest word:** The inner loop stops after $L$ characters. A word of exactly $L$ characters is still tried.
3. **Fewest words:** `fewest_words_split` stores the smallest word count for each prefix as well as the last cut. It cannot stop at the first word it finds, because a later `start` may give fewer words. It makes at most $n(n+1)/2$ calls.
4. **Count and list:** `count_splits` adds up the counts of all valid starts. The count can reach $2^{n-1}$, so Python's large integers matter, and in another language you should ask about overflow or a modulus. `all_splits` first records, from right to left, which words leave a remainder that can be split. It then walks only those words, so it never enters a dead end. With $K$ splits it takes at most $n(n+1)/2$ calls plus $O(Kn)$ time to build the output. No method can list $K$ splits without writing all $K$ of them.

**Follow-ups:**

1. **How slow is plain backtracking, and does the guarantee help?** The guarantee does not help. Take $m$ copies of a followed by one b, where the words are a, aa and the whole text. A search that tries short words first explores every split of the a's before it tries the whole text. I counted the calls. For $m = 10$, 20 and 25, backtracking made 596, 75,001 and 832,011 calls. The solution here made 21, 41 and 51. Remembering failed positions fixes the recursive version too.
2. **Would taking the longest word each time work?** It fails. With ab, abc and cd, the text `abcd` starts with abc and leaves d, which is not a word. Taking the shortest word each time also fails, for example on the same text with a, ab and cd.
3. **What if `isWord` is a network call?** I would first ask for the longest word length, because it cuts the calls from about $n^2/2$ to at most $nL$. Next I would cache answers by piece, since the same piece can appear at several positions. If the service accepts batches, all candidate pieces are known before any answer arrives, so I would remove duplicates and send them in a few batches. That may ask about pieces the loop would have skipped, so it trades more lookups for fewer round trips. I would also set timeouts and treat a failed call as an error, never as "not a word".
4. **What if I get the dictionary as a list?** I would put the words in a hash set and compute the longest word length. I could also store the words in a trie, which is a tree that shares common prefixes. From each start that can be reached, I walk the trie one character at a time and stop when no word continues that way. That takes $O(nL)$ character steps with no slicing. Building the trie takes time linear in the total length of the words.
5. **What about millions of characters?** The $nL$ version is linear in $n$ when words are short, and the array of cuts is the main memory cost. For a stream, whether a prefix can be split depends only on the last $L$ entries, so a yes or no answer needs $O(L)$ memory. Returning the words needs the stored cuts, which can go to disk. If exactly one position in the last $L$ entries can be split, every later answer must pass through it, so the words before it can be sent out early.
6. **How do I pick the most natural split?** I would give each word a score, such as the log of its frequency in real text, and keep the best total score for each prefix. The loop keeps the same shape as the fewest-words variant. Using pairs of words gives better language quality, but the stored state must then include the last word as well.

**Pitfalls:**

- Returning the first greedy choice fails on the `abcd` example.
- Calling `isWord` before checking the array wastes calls, and the calls are the expensive part.
- Marking the empty prefix as not solvable makes every answer fail.
- Using 0 for "not found" confuses it with a real cut at position 0. The code uses -1 and compares against it explicitly.
- Stopping the inner loop one step early loses words of exactly $L$ characters.
- Building the full list of words for every prefix costs $O(n^2)$ memory. One stored start per prefix is enough.
- Recursion on a long text hits Python's recursion limit.

**How to say it in the interview:**

1. "I will confirm the contract first. Any valid split is fine, one is guaranteed, and I will raise an error if that turns out to be false."
2. "The direct method tries every first word and backs up. It can repeat the same suffix many times, so it is exponential in the worst case, even when a split exists."
3. "How I reached a position does not matter, so I store one fact per prefix: where its last word starts, or that no split exists."
4. "I fill that array from left to right. I check the array before I call the helper, because the helper may be costly. Then I walk back to build the words."
5. "I will trace `abcd` with ab, abc and cd, because it breaks the greedy method."
6. "This makes at most n(n+1)/2 helper calls, plus the cost of the slices. If you tell me the longest word length L, it drops to n times L."
