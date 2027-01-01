# Solution: h008 Tag tokens inside a review text

**Clarifying questions:**

- If `Airbnb` and `Airbnb Inc` both match at the same position, does the longer one win? The source says this is the question that earns credit.
- If two matches overlap but start at different positions, does the earlier one win?
- Should `cat` be tagged inside `Scathing`, or only as a whole word?
- Do two spaces or a line break between `San` and `Francisco` still count as a match?
- Can two tokens differ only in case and carry different labels?
- How many tokens are there, how long are they, and does one map serve many reviews?

**Brute force:** At each position, compare every token with the review text at that position and keep the longest one that matches. Let $n$ be the length of the review and $T$ the total length of all tokens. One position costs up to $O(T)$, so the scan costs $O(nT)$.

**Optimal approach:** There are two steps, and the first one makes the second one simple.

1. **Clean both sides the same way:** Remove the case of each character and turn each whitespace run into one space. For every cleaned character, store its position in the original review. Matching uses the cleaned text, and the output uses slices of the original text.
2. **Scan with a trie:** A trie is a tree in which each edge is one character, so tokens with the same beginning share a path. At a position, walk down the trie and remember the last token end that you pass. That token is the longest match. Wrap it and jump to its end. If no token matched, move one character forward.

The key insight is that one walk tests all tokens at once. The walk also stops as soon as no token continues with the next character. For a normal token map this is the version to write first.

**Faster version for a large map:** The trie scan can still repeat work, because a long walk may fail and the next position starts again. Let $L$ be the length of the longest token. The scan then costs up to $O(nL)$.

Aho-Corasick removes the repeated walks. It adds a fail link to each trie node, which points to the longest proper suffix of the node's text that is also a path in the trie. After a mismatch, the scan follows fail links and never moves back in the review.

One detail needs care. Aho-Corasick naturally reports the longest token that **ends** at a position, while this problem needs the longest token that **starts** there. The code therefore builds the automaton from the reversed tokens and reads the review from right to left. A reversed token that ends at position $i$ is a token that starts at $i$. Each state stores its longest token once, so each position needs one lookup. A left-to-right pass then makes the same choices as the base scan.

**Trace:** Take the cleaned review `new york citadel` with the tokens `new york` and `new york city`. The walk from position 0 passes the end of `new york` and remembers it. It goes on through ` cit` and fails at `a`. The answer at position 0 is `new york`, and the scan resumes at the space after it.

**Why it is optimal:** The output contains the whole review, so any method needs at least $n$ steps to write it. A correct method must also read every token character in the worst case. To see this, take a review that lists every token once, where no token contains another. If the method never read one token character, that character could be changed so that the token no longer occurs. The correct output would change, but the method would return the old one. The Aho-Corasick version takes $O(n + T)$ expected time plus the output size, which matches this bound. The trie scan does not reach it in the worst case, but it is shorter and it is fast when failed walks are short.

**Complexity:** Let $R$ be the length of the output. Dictionary lookups are expected $O(1)$.

| Function | Time | Extra space |
|---|---|---|
| `tag_review` | $O(T + nL + R)$ | $O(T + n + R)$ |
| `tag_review_whole_words` | $O(T + nL + R)$ | $O(T + n + R)$ |
| `tag_review_many_tokens` | $O(T + n + R)$ | $O(T + n + R)$ |

The source quotes $O(n + T + \text{matches})$ for Aho-Corasick. That is the cost of listing every match, including overlapping ones. This task needs one token per position, so the match count drops out.

**Variants:**

1. **Very large token map:** Use `tag_review_many_tokens`. The number of tokens affects only the build step. One test uses a review of 150,000 characters and near-miss tokens of 3,001 characters, where the plain trie scan would need about 450 million steps.
2. **Whole words only:** A match may start or end only at a position that does not have word characters on both sides. The walk checks this rule before it records a token end. With `San Francisco Bayview`, the token `San Francisco Bay` is refused, and the shorter `San Francisco` still wins. The rule compares both neighbors, so the token `C++` matches in `I like C++, yes`. The pattern `\bC\+\+\b` misses it there, because `\b` needs a word character on exactly one side. To combine this variant with Aho-Corasick, store on each state a link to its next shorter token and walk those links until one passes the check. That walk adds up to one step for each token that starts at the same position.

**Follow-ups:**

1. **Which one wins:** The longest match is the usual answer, because `Airbnb Inc` is the more specific name. The walk supports it directly, since a later token end on the same path is a longer token. I would confirm the rule before writing code.
2. **Why repeated `replace` fails:** The result depends on the order of the map. If `San Francisco` is replaced first, then `San Francisco Bay` no longer appears in the text. A later token can also match inside a label that an earlier step inserted. Finally, `replace` is case-sensitive, and lowercasing the review first loses the original casing.
3. **Tens of thousands of tokens:** The trie scan already avoids a factor for the number of tokens. Its remaining risk is long tokens that almost match. Aho-Corasick removes that risk and gives $O(n + T)$ plus the output. I would mention its price, which is more code and one fail link per node.
4. **Edge cases to test:** I test a token next to punctuation and one that contains punctuation. I also test a token that is the whole review, repeated and touching tokens, and a token inside another token. The last group holds a partial token at the end of the review, an empty review and an empty map.
5. **Every match, including overlaps:** Build Aho-Corasick over the normal tokens and give each state a link to its next shorter token. At each position, follow those links and report each token. The cost is $O(n + T + \text{matches})$. The wrapped string cannot show crossing matches clearly, so I would return a list of start, end and label.
6. **One map, many reviews:** Put the build step in a constructor and the scan in a method. The finished automaton is read-only, so workers can share it. When the map changes, build a new object and swap it in.
7. **Brackets in the review:** A reader cannot tell a real tag from the same text typed by a guest. I would either escape the four bracket characters and the escape character itself, or return spans and leave the display to the caller.

**Pitfalls:**

- Calling `lower()` or `casefold()` on the whole review can change its length. For example, `"İ".lower()` has two characters, and every later position is then wrong. The code folds one character at a time and keeps the length fixed.
- Returning at the first token end gives the shortest match and breaks Example 2.
- After a failed walk, the scan must resume at the next character and not at the point of failure. Otherwise `hot tub time` misses `tub` when `hot tub party` is also a token.
- An empty token would match everywhere, so it is rejected.
- Copying the cleaned text into the output loses the line breaks and the casing.
- A regular expression that joins the tokens with `|` takes the first alternative that matches. The tokens must be escaped and sorted from longest to shortest before that idea works.

**Preparation (from the source):** The tie between two tokens at one position is the most common follow-up, so practice explaining it. Prepare the Aho-Corasick version if you have time. The same string slot also uses the text table and URL parser questions.

**How to say it in the interview:**

1. "I will first confirm the rules. The longest token wins at one position, the earliest match wins on overlap, and I need to know whether a token may match inside a word."
2. "Replacing token by token depends on the order and can match inside my own labels, so I will scan the review once from left to right."
3. "I put the caseless tokens in a trie. At each position I walk down and remember the last token end, which is the longest match."
4. "I keep the original positions next to the cleaned text, so the output is cut from the original review."
5. "With $n$ review characters and a longest token of $L$, the scan costs $O(nL)$. I will test overlap, punctuation, both ends of the review and a failed long match."
6. "For tens of thousands of tokens I would use Aho-Corasick. I read the review from right to left with reversed tokens, which gives the longest token at each start in linear time."
