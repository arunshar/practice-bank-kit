# a034: solution

Only a two-line summary of this question was available. The summary does say that part 4 ends in backtracking. The interface and the examples are mine, and the code follows the Assumptions list in question.md.

**Clarifying questions:**

- Which characters are in the table, and what should happen to punctuation and lower case?
- Which separators mark letters and words in part 2?
- May a dictionary word be used more than once in part 3?
- Can two dictionary words have the same code, and are they then two readings?
- Do you want all readings, a count, or just one? How long can a signal be?

**Brute force:** Parts 1 and 2 are table lookups, so there is nothing slow to improve. For part 3, try each dictionary word at the front of the signal and recurse on the rest. The same suffix is solved again and again. With words `E` (`.`) and `I` (`..`) and a signal of $n$ dots followed by one dash, the number of calls grows like the Fibonacci numbers, and the answer is still False.

**Optimal approach:** The key insight is that the part of the signal after position $i$ can be solved without knowing how we reached $i$. So each suffix needs only one answer.

1. Encode every dictionary word once, and put the codes in a trie with two branches, dot and dash. Each node stores the words that end there, because several words can share one code.
2. Let `can_finish[i]` be True when `signal[i:]` splits into whole words. Set `can_finish[n]` to True, because the empty rest needs no more words.
3. Go from the last position back to the first. Walk the trie from position $i$. Set `can_finish[i]` to True when some word ends at $j$ and `can_finish[j]` is True.
4. Part 3 returns `can_finish[0]`.
5. For part 4, backtrack from position 0 and take only words whose end can still finish. Every partial sentence then leads to at least one answer, so the search has no dead ends. Words are tried in alphabetical order, so the lists come out sorted.

Here is Example 4 by hand, with `TEN`, `TE`, `N` and `NET` on the signal `-.-.`. `TE` and `N` both have the code `-.`, `TEN` has `-.-.` and `NET` has `-..-`.

| Position | Rest | Words that match | Their ends | `can_finish` |
|---|---|---|---|---|
| 4 | empty | none needed | none | True |
| 3 | `.` | none | none | False |
| 2 | `-.` | `N`, `TE` | 4 | True |
| 1 | `.-.` | none | none | False |
| 0 | `-.-.` | `N`, `TE`, `TEN` | 2, 2, 4 | True |

There are two choices at position 0 that lead to position 2, and two choices there. That gives four readings, and `TEN` gives the fifth.

**Why it is optimal:** Parts 1 and 2 must read all their input and write all their output, and they do constant work per symbol. For part 3, take the dictionary `["E"]` and a signal of $n$ dots. The answer is True, but changing any one symbol to a dash makes it False. A correct method must therefore look at all $n$ symbols, so $\Omega(n)$ is a lower bound. My method takes $O(D + nM)$ time, where $D$ is the total code length of the dictionary and $M$ is the length of the longest code. For a fixed dictionary this is $O(n)$, which matches the bound. I do not claim that the factor $M$ is necessary in general. For part 4, any method must write its output, and after the setup the search does work in proportion to that output, apart from sorting the choices.

**Complexity:** Let $n$ be the signal length, $D$ the total code length of the dictionary, $M$ the longest code, and $L$ the total number of words in all the returned lists.

| Function | Time | Extra space |
|---|---|---|
| `encode_text`, `decode_text` | linear in input plus output | linear |
| `can_decode` | $O(D + nM)$ | $O(D + n)$ |
| `all_decodings` | $O(D + nM + L)$, plus sorting the choices at each position used | $O(D + n)$, plus the stored choices and the output |
| `count_decodings` | $O(D + nM)$ arithmetic steps | $O(D + n)$ numbers |

The counts can have $O(n)$ digits for a fixed dictionary, so each step on Python integers is not constant time on very long signals. With a `limit`, the search stops early, but it may first have sorted choices that it never uses.

**Variants:**

1. **Distinct codes:** Encode each word with no gaps and return the size of the set. `GIN` and `ZEN` both give `--...-.`, for example.
2. **Count only:** Replace the True or False value with a number. `ways[i]` is the sum of `ways[j]` over all words that match from $i$ to $j$, with `ways[n] = 1`. Two words with the same code count twice.
3. **No dictionary:** Use the characters of the table as the dictionary and count. With letters and digits, `...---...` has 216 readings, which shows why the gaps matter.
4. **Fewest words:** Store the smallest number of words needed from each position. Then rebuild from the front and take the alphabetically first word that keeps the total smallest.

**Follow-ups:**

1. **Cost of part 4:** With words `E` and `I` and $n$ dots, the number of readings is a Fibonacci number, so it grows exponentially. A method that returns every reading must write every reading. Offer a count, a limit or a generator when the caller does not need the full list.
2. **Longest match first:** Take the signal `..-` and the words `I` (`..`), `E` (`.`) and `A` (`.-`). The longest match at the front is `I`, which leaves a dash that no word covers. The right reading is `E` and then `A`. Shortest first also fails, because with `E` and `U` (`..-`) it takes `E` and gets stuck.
3. **Only the word gaps are lost:** Decode each letter with the table first. The task is then the normal word break problem on letters, with a trie over letters. There are far fewer readings, because letters are no longer in doubt.
4. **Symbols arrive one at a time:** Run the recurrence forward. `reach[i]` is True when the first $i$ symbols split into words. Keep the set of trie nodes for words that are still in progress. Each new symbol moves every node one step and drops those with no branch. If some node now ends a word, the new position is reachable, and a new walk starts at the root. A walk lives for at most $M$ symbols, so each symbol costs $O(M)$ time and memory. Listing the readings still needs the history.
5. **Most likely reading:** Give each word a log probability from a language model with word frequencies, and keep the best score for each position in place of True or False. A bigram model needs the last word in the state, so the state becomes (position, last word). This is the Viterbi algorithm. A larger model can rank the best few readings after that.
6. **Noisy symbols:** Allow a trie step along the wrong branch at a cost, which is the negative log of the flip probability. The state becomes (position, trie node), and we minimize the channel cost plus the word cost. Missing or extra symbols become steps that move only one of the two. A cap on the errors, or a beam that keeps only the best states, keeps the search small.
7. **Fixed dictionary:** Build the trie once and share it as read-only data, so each signal costs $O(nM)$. The code here builds the trie on each call to keep the functions simple. In production I would put the trie in a decoder object.

**Pitfalls:**

- `all_decodings("")` must return `[[]]`, which is one empty reading. Returning `[]` would mean that no reading exists.
- A map from code to a single word loses readings, because `N` and `TE` share `-.`. Store a list of words for each code.
- An empty dictionary word matches everywhere and never moves forward, so reject it.
- Python's `upper()` turns the dotless `ı` into `I` and the long `ſ` into `S`. The code folds only ASCII letters, so these characters raise an error.
- Recursion goes one level deeper per word. A signal of 5,000 dots with the word `E` passes Python's default recursion limit of 1000, so the search uses its own stack.
- Storing every sentence for every suffix can use a huge amount of memory even when the full signal has no reading. Check `can_finish` first.
- Appending the working sentence to the result without a copy makes all the answers change together.

**How to say it in the interview:**

1. "Let me confirm the format: one space between letters, a slash between words, and an error for unknown characters."
2. "Parts 1 and 2 use the table and its inverse. The gaps are what make decoding easy, because the code of `E` is a prefix of the code of `A`."
3. "Without gaps, I encode the dictionary and ask, for each position, whether the rest of the signal can be finished. Each position is solved once."
4. "A trie finds all words that start at a position in one walk, and each node holds a list because two words can share a code."
5. "To list the readings, I backtrack, but only through positions that can finish. There are no dead ends, so the cost follows the size of the output."
6. "I will trace `-.-.` with `TEN`, `TE`, `N` and `NET`, which gives five readings, and then check the empty signal and a signal with no reading."
