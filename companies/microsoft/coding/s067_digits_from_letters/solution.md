# s067: Solution

**Clarifying questions:**

- Can a word repeat, and should its digit then repeat in the output?
- Is `s` guaranteed to come from whole words, or should I detect bad input?
- Is the alphabet only lowercase English letters?
- Do you want the digits in sorted order? The original order is lost when the letters are mixed.
- Will the ten words stay fixed, or can a client change them later?

**Brute force:** Try each number of copies for every word, and backtrack when a letter runs out. A string of length $n$ holds at most $n/3$ words, because the shortest word has three letters. The number of ways to choose up to $n/3$ words from ten kinds is $\binom{n/3+10}{10}$. That grows like $n^{10}$ for ten fixed words, which is far too slow for $n = 10^5$. `all_decodings` uses this kind of search and is meant for short inputs.

**Optimal approach:** Mixing the letters destroys their order, so only the letter counts carry information. Some letters occur in just one of the ten words. The number of `z` letters is therefore the number of zeros. Once a word is counted, remove all its letters. More words then have a letter of their own.

| Step | Digit | Letter | Why the letter is free at this step |
|---|---|---|---|
| 1 | 0 | `z` | only in zero |
| 2 | 2 | `w` | only in two |
| 3 | 4 | `u` | only in four |
| 4 | 6 | `x` | only in six |
| 5 | 8 | `g` | only in eight |
| 6 | 3 | `h` | eight is already removed |
| 7 | 5 | `f` | four is already removed |
| 8 | 7 | `s` | six is already removed |
| 9 | 1 | `o` | zero, two and four are already removed |
| 10 | 9 | `i` | five, six and eight are already removed |

Nine uses `i` because nine has two `n` letters, so `n` would need a division by two.

Here is a trace for `owoztneoer`. The counts are o = 3, e = 2, and one each of w, z, t, n and r. One `z` gives one zero, and removing it leaves o = 2 and e = 1. One `w` gives one two, and removing it leaves o = 1, n = 1 and e = 1. The remaining `o` gives a one. Nothing is left, so the answer is `012`.

The code also checks the guarantee. It raises an error when a marker count is negative, or when any letter count is not zero at the end.

**Why it is optimal:** At each step the count is forced, so the answer is the only one that fits the letters. For the running time, note that every word has at most five letters. The output therefore has at least $n/5$ digits, and writing it takes $\Omega(n)$ time. The method takes $O(n)$ time, so no method is faster by more than a constant factor.

**Complexity:** Counting takes $O(n)$ time. The ten steps take constant time, and building the output takes $O(n)$. The extra space is $O(1)$ apart from the output for valid input, because only 15 different letters occur in the ten words.

**Variants:**

1. **Unmixed or interleaved words:** The same function works with no change. It reads only the counts, so joined words and interleaved words are special cases of mixed letters.
2. **Client vocabulary:** `decode_with_words` writes one linear equation for each letter. For each letter, the copies of each word times its uses of that letter must add up to the supply. Exact elimination with fractions solves the system. The answer must be whole and non-negative, and every leftover equation must hold.
3. **Find a bad vocabulary:** `find_conflict` runs the same elimination without the input letters. When some word is a linear combination of the others, a signed mix of words uses zero letters in total. Scale that mix to whole numbers. Its positive part and its negative part are two different digit strings with the same letters.
4. **List every reading:** `all_decodings` is the backtracking search. It helps with debugging an ambiguous vocabulary.

With $k \le 10$ words that contain $m$ different letters and $L$ letters in total, decoding takes $O(n + L + m k^2)$ arithmetic operations plus a small sort of the alphabet.

**Follow-ups:**

1. **Do arbitrary client words still work?** The fixed letter table does not carry over, because it belongs to the English words. There are three cases.
   - Each word can be given a free letter in some order. Then the same method works, with an order that the program finds. It looks repeatedly for a letter that only one unhandled word contains, and it divides the count by the uses in that word.
   - No free letter exists, but the answer is still unique. The words `ab`, `bc` and `ca` are an example, because every letter is in two words. Linear equations solve this case.
   - The vocabulary is ambiguous. The words `on` and `no` have the same letters, so no method can separate them. The same holds for `ab` + `cd` against `ac` + `bd`, where no two single words are anagrams.
2. **Can we warn the client at registration?** Yes. Treat each word as a vector of letter counts. Every buildable input has one answer exactly when these vectors are linearly independent. If they are independent, two different choices of words cannot give the same counts. If they are dependent, `find_conflict` builds two such choices. This check runs once for each vocabulary, and the error can show the client the exact pair.
3. **What if `s` is not buildable?** The code raises `ValueError`. The check for a negative count is needed as well as the check for leftovers. The letters `ournnnsee` equal four + seven + nine minus one five. Without the negative check, every leftover is zero and the code would return `479`.
4. **Can we recover the original order?** We cannot do so from mixed letters, because `onetwo` and `twoone` have the same letters. If the words are joined but not mixed, a scan from left to right can read them in order. No English digit word is a prefix of another, so each step has at most one match.
5. **What about a huge stream?** Keep only the letter counts, which need constant memory for these words. Several machines can count separate parts, and then the counts are added. The output can be stored as ten numbers instead of a long string.

**Pitfalls:**

- The order of the steps matters. Reading `h` for three before eight is removed counts the eights too.
- Using `n` for nine without dividing by two doubles the count.
- Removing only the marker letter leaves the other letters in place and breaks later steps.
- Floating point elimination can turn a whole count into 2.9999999. The code uses `Fraction`.
- Checking a client vocabulary only for anagram pairs misses conflicts between groups of words.

The source compares this problem to LeetCode 1277. That number appears to be wrong, so do not quote it.

**How to say it in the interview:**

1. "The letters are mixed, so only the counts matter. I will count each letter first."
2. "Some letters appear in one word only. For example, `z` gives me the number of zeros at once."
3. "After I remove zero, two, four, six and eight, the words one, three, five and seven each have a letter of their own. Once I also remove five, the letter `i` is left only in nine." Write the table on the board.
4. "I print each digit as many times as I counted it, from 0 to 9. This is linear, and the output alone already needs linear time."
5. "If the guarantee can fail, I check for negative counts and leftovers." Then trace `owoztneoer`.
6. "For client words, my table no longer applies. I would test at registration whether the letter-count vectors are independent. Then I would solve the linear equations, or reject the vocabulary and show the conflicting pair."
