# Solution a081: Book title lookup with extra or missing spaces

**Clarifying questions:**

- Does the query have to equal one whole title, or is it enough that each of its words appears in the library?
- Can the spacing be wrong in the query, in the stored titles, or in both?
- Can a space fall inside a word, as in `"pe ace"`?
- Do letter case and punctuation matter?
- Do you want yes or no, or the matching titles?
- Will there be many queries for one library, and can titles be added later?

The first question matters most. In the report, the candidate and the interviewer seem to have held different rules in mind.

**Brute force:** Compare the query with every title. Walk both strings with two pointers and skip spaces. For $T$ titles with $S$ characters in total and a query of $m$ characters, one query costs $O(S + Tm)$ at worst.

**Optimal approach:** Two strings are equal with spaces ignored exactly when their versions without spaces are equal. The version without spaces is therefore a perfect lookup key.

1. For each title, remove the spaces and use the result as a dictionary key.
2. Store the original title in the list under that key.
3. For a query, remove its spaces and look the key up once.

The original titles are never lost, because the key is an extra index beside them.

The report says that the interviewer did not accept removing spaces from the library entries. It gives no reason. The interviewer did accept an inverted index over the titles (a map from each word to the titles that hold it), but was not satisfied with the candidate's first way of matching against it. Present this plan as the answer to the title rule, then move to Variant 1 or 2 when the interviewer objects.

**Why it is optimal:** Consider a query that matches a title. If an algorithm answers yes without reading some query character, that character could be changed to one that appears in no title. The correct answer would become no, but the algorithm would still say yes. So a matching query needs $\Omega(m)$ time, and the lookup reaches that bound in expected time.

**Complexity:** $S$ is the total length of all titles, $m$ is the query length, $n \le m$ is the query length without spaces, and $L$ is the longest library word.

| Operation | Time (expected, with hashing) | Extra space |
|---|---|---|
| Build | $O(S)$ | $O(S)$ |
| `has_title` | $O(m)$ | $O(m)$ |
| `find_titles` | $O(m + k)$ for $k$ matches | $O(m + k)$ |
| `find_titles_from_intact_entries` | $O(m + L^2 + Cn + k \log k)$ for $C$ candidates | $O(m + k)$ |
| `is_made_of_library_words` | $O(m + nL^2)$ | $O(m)$ |
| `split_into_library_words` | $O(m + nL^2)$ | $O(m)$ |

The $L^2$ terms come from making and hashing up to $L$ slices of up to $L$ characters. A trie (a tree with one character per edge) reads those slices one character at a time and lowers $nL^2$ to $nL$.

**Variants:**

1. **Entries stay intact:** Index each title by its first word and its count of non-space characters. The first word of a matching title must be a prefix of the query without spaces, so try each prefix up to length $L$. For each candidate, check that its words follow one another through the query. The counts are equal, so a full pass over the words uses the whole query. The answer is the same as in the base problem, because a title matches exactly when its own words, in order, spell the query. A common first word such as "the" can still give many candidates of the same length.
2. **Word rule:** This is the word break problem. Put every library word in a set. Let `reachable[i]` mean that the first $i$ characters can be cut into library words. Then `reachable[end]` is true when some `reachable[start]` is true and `letters[start:end]` is in the set. The candidate in the report used backtracking for this step, and says that the interviewer had this in mind. The candidate later agreed that the code was word break, but doubted that the question should be read that way. Plain backtracking can take exponential time on a query such as `"aaaa...ab"` with the words `a` and `aa`, because it solves the same suffix many times. The table solves each position once.
3. **Show the cut:** Fill the table from the right with the fewest words for each suffix. Keep the longest first word among equal counts, then follow the saved cuts from the left.

**Follow-ups:**

1. **The word rule accepts non-titles:** It accepts `"the great peace"`, although no such book exists. It never rejects a real match, because a matching title supplies its own words as the cut. It can therefore work as a filter, but a yes answer still needs a check against one title. Variant 1 does that check. I would raise this point before coding and let the interviewer choose the rule.
2. **Titles with the same characters:** `"now here"` and `"nowhere"` cannot be told apart once spacing is ignored. Return all of them. If the caller needs one result, rank an exact match first, then the title with the fewest different space positions.
3. **Removing a title:** Delete it from the list under its key, and delete the key when the list is empty. The word set needs a count for each word, because another title may use the same word. The longest word length can stay too large. That costs time but does not change any answer.
4. **Typing errors:** Generate candidates from short character sequences (such as groups of three) taken from the version without spaces. Then compute the edit distance on that small set. Agree on a limit such as one or two edits, because short titles soon match too much.
5. **Many machines:** For the title rule, choose the machine by a hash of the version without spaces. Each query then goes to one machine. Copies of each part handle more reads. The word rule needs the full word set at one place, and that set is often much smaller than the titles, so each machine could hold a copy.

**Pitfalls:**

- Coding before the matching rule is agreed is the largest risk in this question.
- Collapsing repeated spaces into one does not fix a missing space or a space inside a word.
- Splitting the query at its own spaces fails, because those spaces cannot be trusted.
- Taking the longest word first fails. With the words `ab`, `abc` and `cd`, the query `"abcd"` needs `ab` and `cd`.
- A blank query makes the word break table true at position 0, so handle it separately.
- A recursive cut of a long query can pass Python's default recursion limit of 1000. The code here uses loops.
- `str.split()` with no argument also splits at tabs and at the no-break space, which breaks the rule that only plain spaces are ignored.

**How to say it in the interview:**

1. "I want to fix the matching rule first. Must the query equal one whole title, or can it be any mix of words from the library?"
2. "If it must equal one title, two titles match when their characters agree without spaces. I would keep the originals and add an index on that form, so each lookup is linear in the query."
3. "If you prefer that I leave the entries as they are, I can index their words and match the query against those words."
4. "For the word version, I put all words in a set and ask which prefixes of the query can be cut into words. I fill a table, so I never solve the same position twice."
5. "This version can accept words from different books, such as 'the great peace'. If that matters, I check the result against one title."
6. "Let me trace `thegreat gatsby`, then a blank query, then a query that ends in the middle of a word."
