# f096: Dictionary with repeated words, deletion and one-letter wildcards

**Metadata:** kind coding, topic trees, tries and linked lists, roles not shown, level not shown, round not shown, reported Dec 2026, mentions 1.

**Source:** a reported Snowflake interview (Dec 2026). The full statement was visible, and the hint and solution were not. The month is the month of a linked interview guide.

## Problem

Build a dictionary of words that starts empty and can hold several copies of the same word. It supports three operations, in any order.

1. `add w` stores one more copy of the word `w`.
2. `delete w` removes one copy of `w`. It does nothing when `w` is not stored. When the last copy goes, you must also free the internal storage that no other stored word still needs.
3. `match p` finds every stored word that fits the pattern `p`. A pattern holds lowercase letters and `?`. Each `?` stands for exactly one letter. List the words in lexicographic order, and list each word once for every stored copy.

**Program input:** The first line holds the number of operations `q`. Each of the next `q` lines holds one operation.

**Program output:** Each `match` operation prints one line. The words on the line are separated by single spaces. The line is `EMPTY` when nothing matches.

**Code to write (names are mine):** Write a class `WildcardDictionary` with these methods.

- `add(word: str) -> None` stores one copy.
- `delete(word: str) -> bool` removes one copy. It returns `True` when a copy was removed.
- `match(pattern: str) -> list[str]` returns the matching words, with copies. It returns an empty list when nothing matches.
- `prefix_count() -> int` returns how many different non-empty prefixes the stored words have. It lets a test check that deletion leaves nothing behind.

Also write these functions.

- `run(text: str) -> str` maps the whole program input to the whole program output.
- `main(source=None, sink=None) -> None` runs the program on two text streams, which default to standard input and output.

## Examples

Example 1 comes from the source.

```
4
add cat
add car
add cat
match ca?
```

Output:

```
car cat cat
```

Example 2 is mine.

```
8
add cat
add cat
add cart
delete cat
match ca?
match ca??
delete cat
match ???
```

Output:

```
cat
cart
EMPTY
```

In Example 2, `prefix_count()` is 4 at the end, for `c`, `ca`, `car` and `cart`.

## Constraints

- The source states `q <= 10^5`.
- The source gives no limit on word length. This bank requires that a word of several thousand letters works.
- The source gives no limit on output size.

## Variants

The source shows no variant. These are mine, and each one is another method of `WildcardDictionary`.

1. **Yes or no:** `has_match(pattern) -> bool` says whether any stored word fits.
2. **Count only:** `count(pattern) -> int` returns how many stored copies fit.
3. **First few:** `match(pattern, limit=k)` returns only the first `k` entries of the full answer.
4. **Compact answer:** `match_counts(pattern) -> list[tuple[str, int]]` returns each fitting word once, with its number of copies, in lexicographic order.

## Follow-ups

The source shows no follow-up. These are mine.

1. Many copies make the answer much longer than the input. What can you change?
2. Some patterns make your search visit many dead ends. How do you reduce them?
3. The dictionary uses too much memory. What do you change?
4. Many threads read while some threads write. How do you keep the answers correct?
5. The pattern may also hold `*`, which stands for any number of letters. What changes?
6. The words no longer fit on one machine. How do you split them?

## Assumptions

- **Letters:** The source names lowercase letters for patterns, and we assume the same for words. The code also accepts any other character except whitespace and `?`, and it treats each one as a letter.
- **Order:** Lexicographic order compares character codes. One pattern only returns words of one length.
- **Length:** The whole pattern must fit the whole word, so a match has the same length as the pattern.
- **Wildcard:** A `?` stands for one letter and never for zero letters.
- **Empty text:** An empty word or pattern raises `ValueError`.
- **Bad words:** A value that is not a string, or a word with whitespace or `?`, raises `ValueError`. A pattern with whitespace also raises `ValueError`.
- **Absent delete:** Deleting a word that is not stored changes nothing and returns `False`. This includes a word that is only the start of a longer stored word.
- **Limit:** `limit` counts copies. It is `None` or a whole number of at least 0. The value 0 gives an empty list, and any other value raises `ValueError`.
- **Program input:** The count is written with the digits 0 to 9 and equals the number of operation lines. Each operation line holds a name and one argument. Blank lines at the end are ignored. Other shapes raise `ValueError`.
- **Program output:** Every line ends with a newline. A program with no `match` prints nothing. The word `EMPTY` is in capitals, so it cannot be confused with a lowercase word.
