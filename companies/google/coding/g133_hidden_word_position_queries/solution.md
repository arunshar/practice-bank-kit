# g133: Identify a hidden five-letter word with the fewest position-and-letter questions

I use $C$ for the number of candidate words and $q$ for the number of calls.

**Clarifying questions:**

- Can the hidden word be any five letters, or is it a real word? Do I get a list?
- Do you score the worst case or the average number of calls?
- Must I confirm the last letter with a call, or may I conclude it from the other answers?
- Does a call only test one letter at one position? This is much weaker than a Wordle guess, which tests five letters at once.

**Brute force:** Ask for all 26 letters at all five positions. This takes 130 calls.

**Optimal approach without a list:** A call says something about one position only. So each position is a separate search.

1. Go through the positions in order.
2. At each position, ask for the letters from common to rare: `e, t, a, o, i, n` and so on.
3. Stop at the first "yes".
4. After 25 answers of "no", the last letter is certain and needs no call.

The word `grape` costs $17 + 9 + 3 + 19 + 1 = 49$ calls with the letter order in the code.

**Optimal approach with a list:** Keep the set of words that agree with all answers so far.

1. Count, for each pair of position and letter, how many remaining words have it.
2. Ask the pair whose count is closest to half of the remaining words.
3. Keep only the words that agree with the answer.
4. Stop when one word is left.

If all words are equally likely, this is the choice with the highest entropy. The entropy of a yes-or-no answer is largest at one half, and it falls on both sides. So "closest to half" and "most information" are the same rule here.

**Why it is correct:** The hidden word agrees with every answer, so it is never removed. Two different words differ at some position. The question about one of their letters there splits the set, so each call removes at least one word. The loop therefore ends with the hidden word.

**Why it is optimal, and where it is not:**

- **Without a list, worst case:** My method needs at most $5 \times 25 = 125$ calls, and no method can promise fewer. Let an opponent answer "no" as long as at least two letters stay possible at the asked position. Each "no" removes one letter from one position. So 25 calls are needed at each position before its letter is certain.
- **Without a list, on average:** Assume that the positions are independent. A letter in place $i$ of the order costs $\min(i, 25)$ calls. These costs grow with $i$, so the average is smallest when the more probable letters come first. If all 26 letters are equally likely, the average is $350 / 26 \approx 13.5$ per position and about 67.3 for the word.
- **With a list:** A call has two possible answers, so $q$ calls can tell apart at most $2^q$ words. The worst case therefore needs at least $\lceil \log_2 C \rceil$ calls. A lucky run can need fewer, so the bound does not hold for each single word.
- **The even split is a heuristic:** For the words `almon, patty, quake, rebop, runby, vexer`, it needs four calls in the worst case and 17 calls over all six words. I tried all possible plans by computer, and the best ones need three calls in the worst case and 16 in total. The number of plans grows far too fast to try them all for a long list. The source says that the interviewer does not expect the exact optimum.
- **The bound can be far away:** In `batch, catch, hatch, latch, match, patch, watch`, each call removes only one word. The worst case is 6 calls for every plan, although $\lceil \log_2 7 \rceil = 3$. Without a list, the same formula gives only 24 calls for all $26^5$ words, against 125.

**Complexity:** The word length is a constant.

| Function | Calls in the worst case | Time of my code | Space |
|---|---|---|---|
| `identify_word` | 125 | $O(1)$ | $O(1)$ |
| `identify_word_with_samples` | 125 | $O(C \log C)$ expected | $O(C)$ |
| `identify_from_candidates` | $\min(C - 1, 125)$ | $O(C \log C + Cq)$ expected | $O(C)$ |
| `identify_word_maybe_listed` | 125 | $O(C \log C + Cq)$ expected | $O(C)$ |

The factor $\log C$ comes from sorting the words, which makes the result repeatable. The limit of 125 also holds with a list. A "no" removes a letter that still occurs at that position, and a "yes" settles the position.

**Measured calls:** I ran the functions on the 8,506 words with five lower case letters in the macOS word list. The lower bound for the average is $\log_2 8506 \approx 13.1$.

| Strategy | Average calls | Largest number of calls |
|---|---|---|
| Letters in alphabetical order | 58.8 | 119 |
| Letters from common to rare | 44.5 | 101 |
| Samples, and the hidden word is one of them | 28.0 | 69 |
| Samples from every second word of the sorted list, hidden words from the rest | 28.6 | 76 |
| Candidates with an even split | 17.1 | 27 |

**Variants:**

1. **Typical words without a promise:** Count in the samples how often each letter follows the letter that was found before it, at the same position. Ask for the letters in this order. Letters with no such pair follow in the order of their count at this position, and then in the general order. This uses letter pairs, as the source suggests. Every letter stays in the order, so the result is right even for a word that is not in the samples.

**Follow-ups:**

1. **Dictionary of candidates:** I described the even split above. It uses the letter frequencies at each position, and it updates them after every answer. This also covers letter pairs. After a "yes" for `q` at position 0, the remaining words show by themselves that `u` is likely next.
2. **Smallest number of calls:** Without a list, it is exactly 125 in the worst case. With a list, it is at least $\lceil \log_2 C \rceil$ and at most $\min(C-1, 125)$, and the words themselves decide where it lies.
3. **Word may be missing:** First run the even split and take its result as a guess. Then ask for the guessed letter at each position that has no "yes" yet. If such an answer is "no", go through the letters that are still possible at this position. I store all answers, so no question is asked twice and the limit of 125 stays. For a listed word, this adds at most five calls.
4. **Some words are more common:** Give each word a weight equal to its probability. Then ask the pair whose total weight is closest to half of the remaining weight. Common words are then found with fewer calls on average, and rare words can need more. The worst case can grow.

**Pitfalls:**

- Asking for the 26th letter after 25 answers of "no".
- Claiming that $\lceil \log_2 C \rceil$ calls are always enough. The bound says only that fewer are not enough in the worst case.
- Building in a famous first guess from Wordle, such as SOARE or CRANE. Those words belong to a game with other answers, so one sentence about them as a comparison is enough.
- Asking a question that all remaining words answer in the same way. It costs a call and removes nothing.
- Keeping only the words that match a "yes" and forgetting to remove words after a "no".
- Trusting the last candidate when the hidden word may be missing from the list.
- Spending the interview on the perfect plan. Name the heuristic, pick one scoring rule and write it.

**How to say it in the interview:**

1. "Each call tests one letter at one position. Without a list, the positions are independent, so I search each one alone."
2. "I ask from common to rare letters and stop at the first yes. The last letter needs no call, so the worst case is 125 and not 130."
3. "With a dictionary, I keep the words that fit all answers. Each call should split them as evenly as possible."
4. "One call gives at most one bit. So a list of $C$ words needs at least the logarithm of $C$ calls in the worst case."
5. "The even split is greedy. It is not always the best plan. On a real word list, my average was about four calls above the lower bound."
6. "I would test a list with one word, words that differ in one place, and a hidden word with rare letters."

**Time plan:** Write the version without a list in about ten minutes. Use the rest for the candidate set, because the follow-up carries the main idea. The page advises against a long search for an exact optimum. It suggests the egg drop puzzle and the game of twenty questions as practice for even splits.

**Related entries:** g075 also narrows down an unknown with yes-or-no checks.
