# l001: Phone keypad: letter combinations and known-word match

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE, one report for a senior backend role | **Level:** Senior in one report, otherwise untagged | **Round:** phone screen and onsite coding, 55 minutes, often the warm-up | **Reported month:** Oct 2026 | **Mentions:** 8

**Source:** a reported LinkedIn interview (Oct 2026). One report was posted in Oct 2026 and carries a tag for Apr to Jun 2026. The approach panel, the four follow-up panels, the hint and the test cases were collapsed, so only their titles were available.

## Problem

A standard phone keypad prints letters on the keys 2 to 9. The keys 0 and 1 have no letters.

| Key | 2 | 3 | 4 | 5 | 6 | 7 | 8 | 9 |
|---|---|---|---|---|---|---|---|---|
| Letters | abc | def | ghi | jkl | mno | pqrs | tuv | wxyz |

One press of a key stands for any one letter on that key. The interviewer asks one of two forms, and sometimes both.

**Form A:** You get a string of digits from 2 to 9. Return every letter string that those digits can spell. The function is `letter_combinations(digits, keypad)`.

**Form B:** You get a phone number and a list of known words. Return each known word that spells the whole number. The word must have as many letters as the number has digits, and the letter at each position must be printed on the key at that position. The function is `words_for_number(phone_number, known_words, keypad)`.

The keypad is an argument that defaults to the table above. It is a map from an integer key to its letters, such as `{2: "abc", 8: "tuv"}`.

## Examples

The first four examples come from the source.

| Form | Input | Output |
|---|---|---|
| A | `"23"` | `["ad","ae","af","bd","be","bf","cd","ce","cf"]` |
| B | number `"228"`, words `["cat","bat","act","cab"]`, keypad `{2: "abc", 8: "tuv"}` | `["cat","bat","act"]`, because `cab` is typed as 222 |
| B | number `"2273377"`, words `["careers","career","car"]` | `["careers"]` |
| B | number `"54653346"`, words `["linkedin","linkedgo","careers"]` | `["linkedin","linkedgo"]` |

These examples are mine, and they show the choices listed under Assumptions.

| Form | Input | Output |
|---|---|---|
| A | `""` | `[]` |
| A | `"203"` | `ValueError`, because 0 has no letters |
| B | number `"228"`, words `["cat","act","cat"]` | `["cat","act"]` |
| B | number `"1228"`, words `["cat"]` | `[]` |

## Constraints

- The source gives no length limit for Form A. The output has to fit in memory.
- The practice page for Form B allows a number of 1 to 100,000 digits.
- It allows 0 to 100,000 known words. Each word is non-empty, and all words together have at most 1,000,000 letters.
- The practice page says that it added these limits itself. The original report did not state them.

## Variants

1. **JSON input:** The practice page reads one JSON object with the fields `phoneNumber` and `knownWords`, and it prints a JSON array. The function here is `answer_request(request)`, from text to text.
2. **Many queries:** The word list stays fixed and many numbers arrive. Build `KeypadDirectory(known_words, keypad)` once and call `lookup(phone_number)` for each number.
3. **Suggestions while typing:** The user has typed only the first digits. Return up to `limit` known words that start with those digits, through `TypeaheadDirectory(known_words, keypad).suggest(digits, limit)`. The source mentions this only as a link to the autocomplete design round, and the exact interface is mine.
4. **Shared by threads:** Many threads look up numbers while others change the word list. The class is `SharedKeypadDirectory` with `lookup`, `lookup_many`, `add_words`, `replace_words` and `version`. The source asks for this as a discussion, and the interface is mine.

## Follow-ups

1. What is the time complexity? The source says that interviewers ask this even when the problem is easy.
2. How do you make repeated queries fast?
3. What changes when the dictionary is constrained? Only this title was visible.
4. How do you support keypads for other languages?
5. How do you keep lookups, caching and dictionary updates safe when threads share the dictionary? The candidate in one report mentioned a ConcurrentHashMap.

The source also says that a second problem often follows in the same hour. It is Kth Largest Element after Form A, or Shortest Word Distance after Form B.

## Assumptions

- **Number type:** A number is a string, because an integer would lose its leading zeros. It may hold only the ten ASCII digits. Anything else raises `ValueError`, including spaces, dashes, a minus sign and digits from other scripts.
- **Digits without letters:** Form A promises digits that have letters, so 0, 1 or a digit missing from the keypad raises `ValueError`. In Form B such a number is valid and matches no word, which is the rule on the practice page.
- **Empty number:** Form A returns `[]`, and whole-number matching returns `[]` because no word is empty. For suggestions, an empty string means that nothing is typed yet, so every word that can be typed qualifies.
- **Order:** Form A lists strings with the last letter changing fastest, and it uses the letters of a key from left to right. Form B keeps the order in which the words first appear. The practice page chose that order for Form B, and the original report did not confirm it.
- **Repeats:** A word that appears twice in the list is returned once. The practice page made this choice too.
- **Characters without a key:** A word with such a character, for example a capital letter or a hyphen on the standard keypad, can never match. It is skipped without an error. The caller changes case first if that is wanted.
- **Bad words:** An empty word, a value that is not a string, or one bare string in place of the list raises `ValueError`.
- **Keypad rules:** Each key is an integer from 0 to 9, and each letter is one Unicode code point on exactly one key. A letter that appears twice raises `ValueError`, because its digit would not be clear. A key may have no letters.
- **Limit:** `limit` is `None` for no limit or an integer of at least 0. A limit of 0 returns `[]`, and a negative limit raises `ValueError`.
- **Updates:** Version 0 is the starting list, and each successful update adds 1. `add_words` puts new words at the end. An update with a bad word raises `ValueError` and changes nothing. All answers from one `lookup_many` call come from the same version.
