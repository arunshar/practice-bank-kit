# a081: Book title lookup with extra or missing spaces

**Kind:** coding | **Topic:** backtracking and recursion | **Roles:** Software Engineer | **Level:** SDE II | **Round:** onsite round 4 with the hiring manager, 30 minutes of coding plus behavioral questions | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). Only a short summary by the candidate was available. The report gives no signature, no examples, no limits and no exact matching rule, so those parts below are mine.

## Problem

A library stores a collection of book titles. You receive one title as a query, and you must say whether the library has that book.

The spacing cannot be trusted. A title may contain spaces that should not be there, and it may lack spaces that should be there.

Write a class `TitleLibrary(titles)` with these methods.

- `add_title(title)` adds one more title.
- `has_title(query)` returns `True` when some title is the same as the query once spacing is ignored.
- `find_titles(query)` returns all of those titles as they were first written, in the order they were added.

Ask the interviewer what counts as a match before you code. The report shows that the rule was a point of disagreement.

## Examples

All of these examples are mine, because the source shows none. The library is `["the great gatsby", "war and peace", "now here", "nowhere"]`.

| Query | `has_title` | `find_titles` |
|---|---|---|
| `"war and peace"` | `True` | `["war and peace"]` |
| `"thegreat gatsby"` | `True` | `["the great gatsby"]` |
| `"  war  and pe ace "` | `True` | `["war and peace"]` |
| `"no where"` | `True` | `["now here", "nowhere"]` |
| `"the great"` | `False` | `[]` |
| `"the great peace"` | `False` | `[]` |

## Constraints

The source reports no limits. These limits are my working choice for practice.

- The library holds up to $10^5$ titles, and each title has up to 200 characters.
- Many queries arrive for one library, so work done once per title is acceptable.
- A scan of the whole library for each query is too slow.
- The candidate wrote on a whiteboard, and the interviewer did not ask for code that compiles.

## Variants

1. **Entries stay intact (based on the report):** The interviewer did not accept a plan that removes the spaces from the library entries. Return the same answer as `find_titles`, but never store or rebuild a library entry without its spaces. The method is `find_titles_from_intact_entries(query)`.
2. **Word rule (based on the report):** The rule that the interviewer had in mind was looser. The query matches when its characters, with spaces ignored, can be cut into words that each appear somewhere in the library. The words may come from different titles. The method is `is_made_of_library_words(query)`. Under this rule `"the great peace"` matches the library above.
3. **Show the cut (mine):** Return one valid list of words for the word rule, or `None`. Choose the cut with the fewest words. Break ties by the longest first word, then the longest second word, and so on. The method is `split_into_library_words(query)`. The query `"thegreatpeace"` gives `["the", "great", "peace"]`.

## Follow-ups

The source reports no follow-up questions. These are mine.

1. The word rule accepts a query that is not a title. When is that a problem, and how do you fix it?
2. Two different titles can have the same characters in the same order. What should the library return?
3. How do you support removing a title?
4. How would you also accept small typing errors?
5. The library no longer fits on one machine. How do you split it?

## Assumptions

1. **Matching rule:** The base problem uses the title rule. One whole title must equal the whole query after spaces are ignored. The word rule is a separate variant.
2. **Where spacing is wrong:** Both the query and the library titles may have wrong spacing. A space may also fall inside a word.
3. **What a space is:** Only the plain space character is ignored. A tab, a hyphen and any other character must match.
4. **Letter case:** Matching is case-sensitive, because the report mentions only spaces.
5. **Library words:** A word is a longest run of non-space characters in a title as it was written. A title with a missing space therefore gives one joined word.
6. **Blank query:** A query with no non-space character matches nothing. The methods return `False`, `[]` or `None`.
7. **Invalid title:** A title that is not a string, or that has no non-space character, raises `ValueError`. Passing one bare string as `titles` also raises `ValueError`.
8. **Duplicates:** Adding the identical string twice keeps one copy in its first place. Two titles that differ only in spacing are both kept.
9. **Partial titles:** The start of a title is not a match, and neither is a title with extra characters after it.
