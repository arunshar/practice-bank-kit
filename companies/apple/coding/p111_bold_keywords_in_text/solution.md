# p111: solution

**Clarifying questions:**

- Do matches that only touch share one pair of tags? The rule about the fewest tags says yes, and variant 3 covers the other rule.
- Is matching case sensitive, and may a word match inside a longer word? I assume yes to both.
- Can the word list hold duplicates or an empty string? I accept duplicates and reject an empty string.
- How long are the text and the word list? With 500 characters and 50 words of at most 10 characters, the simple scan is enough.
- Does the result go into a web page? If it does, the text needs escaping.

**Brute force:** Keep one flag per character. For every word and every start, compare the word with the text and set the flags of the characters that it covers. Then walk over the flags and place a tag at each change. Let $n$ be the text length, $m$ the number of words, $L$ the longest word length and $S$ the total length of the words. Comparing and marking cost $O(nS)$ time in the worst case. The extra space is $O(n)$ plus the output. At the source's limits $S$ is at most 500, so this is at most 250,000 character comparisons.

**Optimal approach:** The problem is interval merging, and the matches are the intervals. The first improvement removes the flags, and the second one speeds up the matching.

1. **Merge while scanning:** Visit the starts from left to right and take the longest word that matches at each start. Shorter matches at the same start lie inside it. The starts are already sorted, so a new match can only meet the last range. It extends that range when `start <= last_end`, and otherwise it opens a new range. `bold_ranges` does this. It is short enough for a live round, but matching still costs $O(nS)$ in the worst case.
2. **Match all words at once:** `add_bold_tags_many_words` uses the Aho-Corasick automaton. This is a trie of the words with one extra link per node. The link of a node points to the longest proper suffix of its string that is also a prefix of some word. When the next character does not fit, the scan follows links and never moves back in the text.
3. **Keep one length per state:** Each state stores the length of the longest word that ends there. Every other word that ends at the same position is a suffix of that word, so its characters are already covered.
4. **Merge by end:** This scan finds matches in order of their end. A long match can reach back over several earlier ranges, so the code pops ranges while `last_end >= start`. Each range is pushed once and popped at most once.

**Why it is optimal:** The output contains the whole text, so any solution needs at least $n$ steps to write it. The automaton takes $O(n + S)$ expected time, which is linear in the size of the input. I do not claim that every solution must read all $S$ characters of the words. A word can be ruled out early, for example when it is longer than the text.

The scan is linear because of the depth of the state. Each text character raises the depth by at most one, and each link lowers it by at least one. So the scan follows at most $n$ links in total. The same argument along each word bounds the link construction by $O(S)$.

**Complexity:**

| Version | Time | Extra space without the output |
|---|---|---|
| Flags | $O(n + S + nS)$ | $O(n)$ |
| `add_bold_tags` | $O(n + S + nS)$ worst case | $O(m + r)$ for $r$ ranges |
| `add_bold_tags_many_words` | $O(n + S)$ expected, with hash maps | $O(S + r)$ |

The terms $n$ and $S$ cover an empty word list and the check of the words. A comparison often fails on its first character, so the simple scan is usually close to $O(nm)$. A plain trie sits between the two versions with $O(nL + S)$ time.

**Variants:**

1. **Large input:** Use the automaton above. The test runs a text of 200,000 characters with about 97,000 word characters.
2. **Ignore case:** Fold the case of the text and the words, find the ranges, and cut the original text with them. Fold one character at a time and keep the length, because `"ß".casefold()` is `"ss"` and would shift every later index.
3. **Touching parts stay apart:** Change the merge test from `start <= last_end` to `start < last_end`. A third match that covers the border still joins the two sides, because it is found before the scan reaches the border.
4. **Safe HTML:** Find the ranges on the original text, and escape each piece while you build the output. If you escape first, the word `amp` matches inside `&amp;` and breaks the page. If you escape last, you destroy your own tags.

**Follow-ups:**

1. **The same word list for millions of texts:** Build the automaton once and reuse it, since the scan never changes it. Each text then costs time linear in its own length. When the list changes, build a new automaton and swap it in, so that running scans keep the old one.
2. **A stream of characters:** The depth of the current state tells how many of the last characters could still be the start of a longer match. Earlier characters are settled, because no future match can reach them. Write them out and hold back only the rest, which is less than or equal to $L$ characters. A closing tag also waits until the next character is known not to be bold.
3. **Whole words only:** Accept a match only when both of its ends fall on a word border. The simple scan needs one extra check per match. The automaton needs more care, because the longest word at a position may fail the check while a shorter one passes. So it must walk through all the words that end there. Splitting the text into words and using a set is simpler when no listed word has spaces or punctuation.
4. **Relation to p009:** Each match is an interval, and the bold parts are the merged intervals. In p009 the intervals arrive in any order, so they must be sorted first. Here the scan creates them in order of their start, so no sort is needed. Both tasks join intervals that only touch. If each word had its own style, merging would be wrong, because two styles can claim the same letter.
5. **First tests:** I would write one test for each rule: no match, overlap, touch, a gap of one character, a word that overlaps itself, a match at each end of the text, and an empty text. Then I would compare the function with the flag version on random strings over two letters, because a small alphabet creates many overlaps.

**Pitfalls:**

- Calling `text.replace(word, "<b>" + word + "</b>")` for each word fails. It nests tags, and it can match the letter `b` inside a tag that was just added.
- Searching for the next match after the end of the last one misses overlaps such as `ana` in `banana`.
- Using `<` in place of `<=` in the merge test splits touching matches.
- Setting the end of the merged range to the new end, without `max`, shrinks the range when a short match lies inside a long one.
- Forgetting the text after the last range drops the end of the string.
- Building the output with repeated insertion into a string costs $O(n)$ per tag. Collect the pieces and join them once.

**How to say it in the interview:**

1. "I will first confirm the rules: matches may overlap, touching matches share a tag, and matching is case sensitive."
2. "Each match is an interval over the text, so I need the union of the intervals and then one pair of tags for each part."
3. "I scan the starts from left to right and take the longest word at each start. The starts are sorted, so I only compare with the last range."
4. "I keep finding the ranges apart from writing the output. That makes both parts easy to test, and a front end could use the ranges directly."
5. "Now I run my tests: overlap, touch, a one-character gap, a word that overlaps itself, and an empty text."
6. "The worst case is the text length times the total word length. If the lists are large, I would switch to Aho-Corasick, which makes it linear in the input."
