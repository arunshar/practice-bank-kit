# Solution h046: Shortest uncommon substring

**Clarifying questions:**

- Is it a substring or a subsequence? I assume a substring, so the characters must be neighbors.
- Do I return one answer per word, or one answer for the whole list? I assume one per word, in input order.
- What breaks a tie? I assume the lexicographically smallest substring wins.
- What do I return when nothing qualifies? I assume the empty string.
- Can words repeat? If they can, equal words block each other.
- How long are the words? With 20 letters I can list every substring. With thousands I need another method.

Below, $n$ is the number of words, $L$ is the longest word length, and $N$ is the total number of characters.

**Brute force:** For each word, list its substrings by length and then in sorted order. Search for each one in every other word. There are $O(nL^2)$ substrings and each needs $n-1$ searches. If one search costs $O(L)$, the time is $O(n^2L^3)$. For $n = 100$ and $L = 20$, that is up to 21,000 substrings with 99 searches each, or about 2 million searches.

**Optimal approach:** Search once for everything, by recording who owns each substring.

1. Walk over every substring of every word. Store the index of the first word that shows it in a dictionary.
2. If a different word shows the same substring later, replace the index with a "shared" mark.
3. Walk over the substrings of each word again. Keep those that the word still owns, and take the minimum by `(length, text)`.

The key insight is that the question "does any other word contain this?" does not need a search. It needs one stored fact per substring: a single owner, or shared. A second copy inside the same word has the same index, so it does not spoil the ownership.

Here is the first example, `["cab", "ad", "bad", "c"]`.

| Substring | Words that contain it | Stored value |
|---|---|---|
| `a` | cab, ad, bad | shared |
| `b` | cab, bad | shared |
| `c` | cab, c | shared |
| `d` | ad, bad | shared |
| `ab` | cab | 0 |
| `ca` | cab | 0 |
| `cab` | cab | 0 |
| `ad` | ad, bad | shared |
| `ba` | bad | 2 |
| `bad` | bad | 2 |

Word 0 owns `ab`, `ca` and `cab`, so its answer is `ab`. Word 2 owns `ba` and `bad`, so its answer is `ba`. Words 1 and 3 own nothing.

**Why it is optimal:** The dictionary method is not the fastest one in theory. It is the right choice for the standard limits, because it handles at most 21,000 substrings and it is short enough to write without bugs.

A method must read all $N$ characters in the worst case when $n \ge 2$. Take words that are all equal to `aaa...a`, so every answer is empty. Suppose a method skips one character. Changing that character to `b` changes the answer of its word to `b`, and the method cannot notice. So $\Omega(N)$ is a lower bound. The method in follow-up 1 takes $O(N \log^2 N)$, which is close to that bound.

**Complexity:** There are $O(nL^2)$ substrings, and building and hashing one costs $O(L)$. The time is $O(nL^3)$. The dictionary holds up to $O(nL^2)$ keys, which take $O(nL^3)$ characters.

**Variants:**

1. **Allow a few others:** One owner is no longer enough, so store how many different words contain each substring. Pass each word's substrings through a set first, so a word votes once. A substring qualifies when its count is at most `max_others + 1`, because the word itself is counted. The cost is the same as in the base problem.
2. **Two strings:** Solve the base problem for the list of two. Any string that lies in exactly one input is a candidate for that input, so the better of the two non-empty answers wins. When the strings differ, an answer exists. The longer string cannot lie inside the shorter one, and two different strings of equal length cannot contain each other.
3. **Changing collection:** Keep the counts from variant 1 as a live dictionary. Adding a word raises the count of each of its different substrings by one, and removing it lowers them. The owner index would not work here. After a removal, a "shared" mark does not say whether one owner is left. Each operation costs $O(L^3)$ and does not depend on the number of stored words.

**Follow-ups:**

1. **Long words:** Sort suffixes instead of listing substrings. Every substring is a prefix of some suffix.
   - Join all words, and end each one with its own unique marker. A match then cannot cross a word border.
   - Sort all suffixes, and compute the common prefix length of each neighboring pair (a suffix array with its LCP array).
   - Take one suffix of word $i$. The other suffix that shares the longest prefix with it, among suffixes of different words, is the nearest one above or below in the sorted order. Two sweeps find that shared length $s$.
   - The shortest uncommon substring that starts here has length $s + 1$, if the word is long enough. Keep the shortest one per word.
   - Suffixes arrive in sorted order, so the first candidate of a given length is also the smallest. The tie rule needs no extra comparison.

   Sorting by prefix doubling takes $O(N \log^2 N)$ time, and the rest is $O(N)$. The memory is $O(N)$. In a local run, two words of about 50,000 equal letters finished in under one second. A linear-time suffix array or a suffix automaton removes the log factors, but I would not write either in a 45 minute round.
2. **Empty answers:** The answer is empty exactly when the word is empty or the whole word lies inside another word. If the whole word lies inside another word, all of its substrings do too. If it does not, the whole word itself qualifies, so an answer exists.
3. **Less memory:** Work on one length at a time. For length 1, build the owner dictionary for all words, settle the words that own something, and drop the dictionary. Then go on to length 2 for the words that are left. Settled words must still add their substrings, because they can still block others. The dictionary holds at most $N$ keys at any time, and the loop stops early when answers are short.
4. **Unicode:** The code compares code points, so it already accepts any text. Some visible characters have two encodings, such as an accented letter in one or two code points. I would normalize the words first, for example with `unicodedata.normalize("NFC", word)`. A user-facing sort order would need a locale rule, because code point order differs from dictionary order.
5. **Testing:** I start with the two standard examples. Then I test equal words, a word inside another word, a repeat inside one word, a tie where the smaller option comes later, and empty inputs. I compare many small random lists over one to five letters with the brute force. A small alphabet matters, because it creates many shared substrings. For long words, I use cases with a known answer, such as 5,000 and 4,999 equal letters.

**Pitfalls:**

- Counting occurrences is wrong when the count should be per word. In `["aa", "b"]`, the letter `a` occurs twice but only in one word, so it qualifies.
- Taking the first substring of the shortest length breaks the tie rule. In `["xzxa", "x"]`, `z` comes first but `a` is the answer.
- Taking `min` of the substrings without the length returns the wrong one, because `aabz` sorts before `z`.
- Putting the words in a set at the start loses duplicates, and then equal words stop blocking each other.
- In the suffix method, a candidate must end before its word ends. Without that length check, an answer can include a word marker or letters of the next word.
- The name is close to "longest uncommon subsequence", which is a different and simpler problem.

**Source check:** The source gives only the title, so there is no source example to compare with. The code gives the usual results on the two standard examples.

**How to say it in the interview:**

1. "For each word, I want the shortest block of characters that no other word contains. Ties go to the smallest string, and I return an empty string when nothing works. Is that the task you have in mind?"
2. "The brute force searches every substring in every other word. That repeats the same searches many times."
3. "I store one fact per substring: which single word owns it, or that it is shared. One pass fills the dictionary, and a second pass picks the best substring that each word still owns."
4. "I trace `cab`, `ad`, `bad`, `c`. All single letters are shared, `cab` keeps `ab` and `ca`, and `ab` wins the tie."
5. "The time is $O(nL^3)$, counting the characters that I hash. With 100 words of 20 letters, that is about 21,000 substrings."
6. "I would test equal words, a word inside another, and a repeat inside one word. For very long words, I would sort suffixes and compare each one with its nearest neighbors from other words."
