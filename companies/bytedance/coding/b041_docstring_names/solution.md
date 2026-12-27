# b041 solution: rewrite snake_case names inside backticks as camelCase

**Clarifying questions:**

- Can a backtick be missing its partner? If so, does the text after it count as inside?
- Can a name hold digits, and can it start or end with an underscore?
- Can the text inside backticks hold anything other than names and spaces, such as parentheses?
- Do repeated spaces have to survive?
- Can a name mix lowercase and uppercase words?

An online assessment has nobody to answer these. In that case I would choose the rule that changes the least text and write it in a comment.

**Brute force:** Decide each output character from its position alone. For position $i$, count the backticks before it to learn whether it is inside a span, and check that a closing backtick follows. Then walk left and right to find the whole name, and decide whether to keep, drop or capitalize the character. Each position can cost $O(n)$, so the total is $O(n^2)$ time. That is about 4 million steps for 2,000 characters, which the source allows. The test file uses this method as its check.

**Optimal approach:** Split the line at the backticks.

The key insight is that the part with index $i$ has exactly $i$ backticks before it. The parts with odd index therefore follow an opening backtick, and the parts with even index are outside text. The last part has no backtick after it, so it is never a span. One loop, `range(1, len(parts) - 1, 2)`, covers all of these rules, including a backtick with no partner.

1. Split `docstring` at every backtick.
2. For each odd part before the last one, split it at every single space, convert each name, and join with a space.
3. Join all parts with backticks.

One name is converted like this:

1. If `name.islower()` is false, keep the name. This test is true when the name has a letter with case and none of those letters is a capital. Digits and underscores do not affect it.
2. Set aside the underscores at the two ends.
3. Split the middle at underscores. Keep the first word, and capitalize the first character of each later word.

Here is the trace for `` `a_b` then `c_d ``.

| Index | Part | Kind | Result |
|---|---|---|---|
| 0 | empty | outside | empty |
| 1 | `a_b` | span | `aB` |
| 2 | ` then ` | outside | ` then ` |
| 3 | `c_d` | last part, no closing backtick | `c_d` |

A scanner with an `inside` flag works equally well and is also linear. It needs two extra steps that are easy to forget. It must finish the current name at each space and backtick, and it must decide what to do at the end of the line. Variant 3 uses a flag of this kind.

**Why it is optimal:** Take a line of $n$ letters with no backtick, where the correct output equals the input. Suppose an algorithm leaves one character unread. Changing that character changes the correct output, but the algorithm would still give the old answer. So a correct algorithm must read all $n$ characters of this line, and the worst case needs $\Omega(n)$ time. The method above takes $O(n)$ time and meets that bound.

**Complexity:** Each split, conversion and join touches each character a constant number of times. The time is $O(n)$ and the space is $O(n)$.

**Variants:**

1. **The way back:** `restore_in_docstring` uses the same loop with a different function for one name. It puts an underscore before each capital letter and makes the letter lowercase. A constant starts with a capital, so the first character is enough to recognize it. The time is $O(n)$.
2. **Name collisions:** `find_collisions` groups the old names by their new name in a dictionary of sets and returns the groups with at least two members. The expected time is $O(n)$ plus the sorting of the groups that clash. On input that keeps the promise of the statement, no collision can happen. Follow-up 3 explains why.
3. **Text that arrives in pieces:** `rename_stream` keeps an `inside` flag and the text since the opening backtick. It holds that text until the closing backtick arrives. It cannot release a converted name earlier, because a span that never closes must stay unchanged. The memory is $O(s + c)$, where $s$ is the longest held span and $c$ is the longest piece. A single backtick with no partner near the start makes $s$ close to $n$. If the closing backtick is guaranteed, it is enough to hold one name at a time.

**Follow-ups:**

1. **Regular expression:** Yes. I would call `re.sub` with the pattern `` `([^`]*)` `` and a function that converts the captured span. Each match uses up its closing backtick, so the pairing runs from left to right as required. It is linear, because a match can start only at a backtick and `` [^`]* `` stops at the next one. Only the last backtick can fail to match, and that costs one extra scan. I would still write the split version in an assessment, because it is easier to check by eye.
2. **Markdown with two backticks:** The parity rule no longer works, because two backticks are now one delimiter. I would read each run of backticks as one token and remember its length. The span closes at the next run of the same length, and shorter or longer runs inside it are plain text. If no such run follows, the opening run is plain text. To keep this linear, I would list all runs first and store the positions for each length.
3. **Reversibility:** It is reversible for the names in the statement. Every word starts with a letter, so each capital in the result marks exactly one removed underscore. Two different names then give two different results. A renamed name starts with a lowercase letter and a constant starts with a capital, so those cannot clash either. The argument fails when a word can start with a digit, because `v_2` and `v2` both become `v2`. It also fails for repeated underscores, because `a__b` and `a_b` both become `aB`, and when camelCase names are already in the text. `find_collisions` reports all three cases.
4. **Renaming in the code:** I would not run a text replacement over the source files, because it would also change strings, comments and longer names that contain the name. I would use the language's tokenizer or syntax tree and rename only identifier tokens. I would build one map from old names to new names, check it for collisions with names already in use, and apply the same map to the code and the docstrings. Public names also need a period in which the old name still works.
5. **Cases before submitting:** I would test a snake_case word outside backticks, a constant beside a variable, a name with no underscore, several spans, repeated spaces, and a name at each end of the line. Then I would test the choices the statement leaves open, which are digits and a backtick with no partner. I would plan about 15 minutes for the code and 10 minutes for these tests.

**Pitfalls:**

- `split()` with no argument drops repeated spaces, and joining cannot bring them back. Use `split(" ")`.
- `str.title()` capitalizes after a digit, so it turns `v2beta` into `V2Beta`. Capitalize only the first character of the word.
- A test such as `name[0].isupper()` handles the promised input but reads `_MAX_SIZE` as a variable. Looking at the whole name is safer.
- A loop over all odd parts converts the text after an unpaired backtick. The loop must stop before the last part.
- A scanner that finishes a name only at a space forgets the last name before the closing backtick.
- Converting the whole line at once also changes snake_case words outside backticks.
- Taking the first character of an empty word raises an error on `a__b`. The slice `w[:1]` is safe.

**How to say it in the interview:**

1. "Only text between a pair of backticks can change, so I will separate the spans from the rest first."
2. "If I split at backticks, the parts with odd index are the spans. The last part is never a span, so a missing closing backtick is handled too."
3. "Inside a span I split at single spaces. That keeps repeated spaces when I join again."
4. "A name with no capital letters is a variable or a function. I keep its first word, capitalize the later words and drop the underscores. Anything else stays."
5. "This is linear in time and space. Every character has to be read, so the time cannot be better than linear."
6. "I will test a constant beside a variable, a snake_case word outside backticks, repeated spaces, and a backtick with no partner."

**Checks against an earlier solution:** An older version in the study notes agreed with this one on random lines that follow the statement. It differs on three kinds of input that the statement does not cover. It converts the text after an unpaired backtick, it converts names with mixed case, and it drops underscores at the ends of a name. This entry keeps the text unchanged in the first two cases, and in the third it keeps those underscores.
