# s055: Solution

The source gives only a short summary, so the grammar comes from the Assumptions list in `question.md`. Confirm that grammar with the interviewer before you write code. The listing also carries topic tags for parsing and a state machine, and the approach below matches them.

**Clarifying questions:**

1. Which syntax marks a name and a comment? I assume `Name <address>` and nested parentheses.
2. Can a semicolon appear inside quotes or a comment without ending the record? I assume that it can.
3. Are `Ann@x.com` and `ann@x.com` duplicates, and which spelling do I return? I ignore case and keep the first spelling.
4. What should I do with a broken record or an unclosed quote? I skip a broken record. An unclosed quote voids the rest of the log.
5. How strict is the address check? I use a light check with one `@` and text on both sides.
6. Does the log fit in memory, or does it arrive as a stream?

**Brute force:** For every index, rescan from the start of the log to learn whether that index is inside quotes or a comment. Then cut the log at the top-level semicolons, delete the comments, and check each record. The rescans read $1 + 2 + \dots + n$ characters, so this takes $O(n^2)$ time. The tests use a slow reference of a similar kind that cuts out quotes and comments first and then applies regular expressions.

**Optimal approach:** The meaning of a character depends only on a small summary of what came before it. The scanner therefore keeps that summary and never looks back at the log. This is a state machine with a counter:

- **Mode:** The scanner is in plain text, inside quotes, or inside a comment. Only plain text gives `;`, `<`, `>` and `@` their special meaning.
- **Depth:** A counter holds the number of open parentheses. The comment ends when the counter returns to zero. A counter is enough because there is only one kind of bracket, so no stack is needed.
- **Escaped:** One flag says that the last character was an active backslash, so the next character is ordinary.
- **Angle position:** The scanner is before `<`, between the brackets, or after `>`.

Two small builders sit under the scanner. The address builder has a list for each side of `@`. The record starts by treating its text as a possible bare address. When `<` arrives, that text was only a name, so the scanner starts a fresh address. This removes the need to look ahead for a bracket.

Whitespace needs one more flag, called `gap`. Whitespace after a non-empty part sets it. If another ordinary character follows, the part was split in two and the address is invalid. If `@` or the end follows, the whitespace was harmless.

At a top-level semicolon, the scanner checks the record and starts a new one. It does the same at the end of the log, but only when no quote or comment is open. A set of lowercase addresses removes duplicates, and a list keeps the order.

**Why it is optimal:** Take the log `aaa...a@x.com`. If a program skips one of the letters `a`, changing that letter to `b` changes the correct answer, and the program cannot notice. A correct program must therefore read all of those letters, so the worst case needs $\Omega(n)$ time. The scan matches this bound in expected time.

**Complexity:** Let $n$ be the length of the log, $r$ the length of the longest record, and $u$ the total length of the distinct addresses.

- **Time:** The time is $O(n)$ expected, because hashing uses a set. Each log character is read once. The characters that are kept are handled a constant number of extra times when the pieces are joined.
- **Space:** The space is $O(r + u)$. The mode, the depth and the flags take constant space. Comments are never stored, and an address that is already invalid stops storing characters.
- **Name buffer:** `extract_emails` shares its scanner with variant 2, so it also collects the name of the current record. A version that needs only addresses can skip that list.

**Variants:**

1. **The log arrives in pieces:** The scanner takes any iterable of characters. `extract_emails_from_chunks` chains the pieces and runs the same scan. A cut may fall inside a quote, a comment or an escape, because the state survives between pieces. The tests try every pair of cuts on one difficult log.
2. **Keep the names:** The record already collects the plain and quoted text before `<`. Quote marks and escaping backslashes go to the address but not to the name. At the end, `split` and `join` clean the whitespace. The time stays $O(n)$.

**Follow-ups:**

1. **Why not split and use a regular expression?** A plain split on `;` cuts `"Lee; Ann" <ann@x.com>` in the wrong place. Balanced parentheses of any depth are not a regular language, and Python's `re` module has no recursive patterns. A regular expression also becomes hard to read once quotes, escapes and comments interact. If the interviewer rules out quotes and comments, then split plus a short pattern is the simpler choice.
2. **How would you recover from an unclosed quote?** I need a rule from the log format that says where a quote cannot continue. A newline or a maximum quote length are two examples. When the rule fires, I report the record, drop it, and restart in plain text just after that point. Restarting at the opening quote saves more records, but it rereads up to $L$ characters for each failure, where $L$ is the length limit. I would also count these events, since a rise suggests a broken writer.
3. **What if the distinct addresses do not fit in memory?** I write each address with its position to one of $k$ files, chosen by a hash of the lowercase address. Equal addresses land in the same file, so I can remove duplicates one file at a time. Then I merge the survivors by position to restore the order. A Bloom filter saves memory, but its false positives would silently drop some new addresses.
4. **How would you scan one file with several workers?** A worker that starts in the middle does not know its mode. One option is a fast first pass that tracks only mode, depth and escape, and records safe cut points at top-level semicolons. That pass is sequential, but it does little work per character. Another option is to let each worker assume plain text at its start. The workers then report their end states in order, and any block whose start guess was wrong is scanned again. Results are merged in block order so that the first spelling still wins.
5. **How strict should the check be?** It depends on the use. A log report can be lenient, because a strict check hides records that someone may want to see. A mailing system should also check length limits, empty labels such as `a@x..com`, and allowed characters, or use a tested library. Syntax cannot show that a mailbox exists. Only a delivered message can show that.

**Pitfalls:**

- The last record often has no semicolon after it, so the code must close it at the end.
- A quote inside a comment is ordinary text, and a parenthesis inside quotes is ordinary text. Checking the mode first gets both right.
- A boolean for "inside a comment" fails on `(a(b)c)`, because the first `)` would end the comment.
- A simple test such as `log[i-1] == "\\"` fails on two backslashes in a row. The flag handles that case.
- Deleting all whitespace would turn `ann lee@x.com` into a false address `annlee@x.com`.
- String `+=` in a loop can cost quadratic time, so the code collects characters in lists.
- Recursion on nested comments would hit Python's default limit of 1000. The counter has no such limit.
- Mail standards allow the part before `@` to be case-sensitive. Ignoring case is a practical choice, so say it aloud.

**How to say it in the interview:**

1. "The rules for names and comments are open, so let me fix a grammar and two or three examples with you first."
2. "A plain split on semicolons fails, because a quoted name or a comment can contain a semicolon."
3. "I will read each character once and keep a mode, a comment depth and an escape flag. Only plain text gives special meaning to the separators."
4. "I treat the text as a bare address until I see an opening angle bracket. Then I know it was a name, and I start a new address."
5. "At each real semicolon, and at the end, I check the record and add the address if its lowercase form is new."
6. "This takes linear expected time. I will trace a quoted semicolon, a nested comment and an unclosed quote to test it."
