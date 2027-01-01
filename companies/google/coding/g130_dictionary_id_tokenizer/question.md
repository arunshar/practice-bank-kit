# g130: Tokenize text with dictionary ids, taking the longest matching key and keeping unmatched characters

**Metadata:** kind coding, topic trees, tries and linked lists, roles SWE, level not stated on the page, round phone screen (coding round 1, 45 minutes), last asked Jun 2026, mentions 2, difficulty medium.

**Source:** a reported Google interview (Jun 2026). The mention count is the number of related discussions listed on the page, dated May and June 2026. One of them covers a phone screen and the other an onsite loop. The page rates the frequency as low. It says that several candidates confirm the `key:id` dictionary and the rule for unmatched characters.

## Problem

You get a text and a dictionary that maps each key, which is a string, to an id. Turn the text into a list of ids and plain characters. Read the text from left to right and repeat these steps.

- Take the longest key that the remaining text starts with. Output its id and move past the key.
- When no key fits, output the single character at this position and move forward by one.

The output keeps the order of the text. The interviewer may ask for a list or for one joined string.

Write `tokenize(text, dictionary) -> list[int | str]`. An `int` is an id, and a `str` is one unmatched character. Also write `join_tokens(tokens) -> str` for the joined form. The names are mine.

## Examples

Example 1 comes from the source. Examples 2 to 4 are mine. The source also names the keys `ab` and `abc` as a case to discuss, without an output.

| # | dictionary | text | output |
|---|---|---|---|
| 1 | `{"the": 1, "theater": 2, "a": 3}` | `"theater"` | `[2]` |
| 2 | `{"the": 1, "theater": 2, "a": 3}` | `"theatre!"` | `[1, 3, "t", "r", "e", "!"]` |
| 3 | `{"ab": 7, "abc": 8, "c": 9}` | `"abcabdc"` | `[8, 7, "d", 9]` |
| 4 | `{"ab": 1, "abc": 2, "cd": 3}` | `"abcd"` | `[2, "d"]` |

In example 4, the longest key at the first position is `abc`. The rule takes it, although `ab` and `cd` together would cover the whole text.

## Constraints

The source gives no limits. For practice, assume a text of up to $10^6$ characters and up to $10^5$ keys with at most 50 characters each.

## Variants

1. **Many texts, one dictionary (mine):** Write the class `Tokenizer(dictionary, rule=longest_key)` with the method `encode(text)`. It prepares the dictionary once.
2. **Text that arrives in pieces (the source mentions it):** Write the class `StreamTokenizer(dictionary, rule=longest_key)`. The method `feed(chunk)` returns the tokens that are settled, and `finish()` returns the rest.
3. **Largest total score (the source mentions it):** Each key has a score, and plain characters score 0. Cut the text into keys that do not overlap so that the total score is as large as possible. Write `best_total_score(text, scores)`. This is a different problem, and the source warns you to say so.

## Follow-ups

The first two come from the source.

1. **Another rule for the winning key:** When several keys fit, the interviewer changes which one wins. For example, the key that comes first in the dictionary wins, even when it is shorter. Make such a change cheap. In this bank, a rule is a function `rule(key, place)` that returns a number, and the highest number wins. Write `longest_key`, `first_listed_key` and `Tokenizer.change_rule(rule)`.
2. **Very large dictionary:** How do you keep the memory small and the lookup at each position fast? Write the class `CompactTokenizer(dictionary, rule=longest_key)` with `encode(text)` and `stored_pieces()`. The second method returns how many separate pieces your structure holds. For $V \ge 1$ keys it may return at most $2V$, whatever the length of the keys. An empty dictionary may count as one piece.
3. (Mine) Can you recover the text from the output?
4. (Mine) The text has a gigabyte. Can several machines work on it?

With `first_listed_key`, example 1 gives `[1, 3, "t", "e", "r"]`, because `the` is listed before `theater`.

## Assumptions

- **Dictionary form:** The source writes the entries as `key:id`. Here they arrive as a Python dictionary, and its order is the order of the entries.
- **Ids:** They are integers of any sign, and zero is a real id. Two keys may share an id. An integer id in the output can never be mistaken for a character, because characters are strings.
- **Empty key:** It raises `ValueError`, because it would match without moving forward. A key that is not a string, or an id that is not an integer, also raises `ValueError`.
- **Empty inputs:** An empty text gives an empty list. With an empty dictionary, every character comes back unchanged.
- **One-character keys:** They follow the same rule. A longer key that fits still wins.
- **Matching:** It is exact, so upper and lower case differ. Any Unicode character is allowed.
- **Ties in a rule:** When the rule gives two fitting keys the same number, the longer key wins.
- **Joined form:** `join_tokens` writes each id in decimal. Different token lists can give the same string.
- **Stream:** The chunks are strings. Calling `feed` or `finish` after `finish` raises `ValueError`.
- **Scores:** They are numbers. The source does not say how plain characters count, and here they count 0. A key with a negative score is never needed, because its characters can stay plain.
