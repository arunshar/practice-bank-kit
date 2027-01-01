# g120: Count the ways to spell a word with chemical element symbols

**Metadata:** kind coding, topic dynamic programming on sequences, roles SWE, level L4, round phone screen (45 minutes), last asked July 2026, mentions 1, difficulty medium.

**Source:** a reported Google interview (Jul 2026). The page marks the question as a single report. It gives the stage as a phone screen, and the title of the one related discussion speaks of an L4 onsite. The page describes the task, one worked example and several points to clarify.

## Problem

Every chemical element has a short symbol, such as `H`, `O`, `Si` or `Cs`. You get the set of all element symbols and a word. Cut the word into pieces so that every piece is a symbol. The pieces must cover the whole word in order, with no gap and no overlap. A symbol may be used more than once.

Return the number of different ways to do this. Two ways are different when the cuts are in different places.

The function to write is `count_symbol_spellings(symbols: Iterable[str], word: str) -> int`. The name is mine.

## Examples

The first example comes from the source. The others are mine, and they use all 118 symbols. The test file holds the full table.

| word | output | spellings |
|---|---|---|
| `Physics` | 4 | `P H Y Si C S`, `P H Y Si Cs`, `P H Y S I C S` and `P H Y S I Cs` |
| `Bacon` | 3 | `B Ac O N`, `Ba C O N` and `Ba Co N` |
| `Genius` | 2 | `Ge N I U S` and `Ge Ni U S` |
| `Ice` | 1 | `I Ce` |
| `Jazz` | 0 | No symbol contains the letter J. |

## Constraints

The source gives no limit on the length of the word. It says that each symbol has one or two letters.

## Variants

1. **Case must match:** The source asks you to clarify how upper and lower case are treated. In this version, a piece must equal a symbol exactly. Write `count_exact_case_spellings(symbols, word)`. With the full table, `Physics` gives 0, and `CO` and `Co` give 1 each.

## Follow-ups

The source shows no follow-ups. These are mine, for practice.

1. Return the spellings themselves. Write `list_symbol_spellings(symbols, word)`.
2. The letters arrive one at a time, and the count is needed after each letter. Write the class `SpellingCounter(symbols)` with the method `add(letter)`. For `C`, `S`, `C`, it returns 1, 2 and 3.
3. How large can the count get, and when does a 64-bit integer overflow?
4. What changes if each element may be used at most once in a spelling?
5. You get a long list of words and one fixed table. What do you prepare in advance?

## Assumptions

- **Case:** The base problem ignores case. The source example needs this, because `Physics` has a small `h` and the spelling uses `H`.
- **Who supplies the symbols:** The caller passes them. The source leaves open whether the table may be fixed in the code.
- **Symbol length:** The code accepts symbols of any length of at least 1. This also allows temporary three-letter symbols.
- **Repeated symbols:** A symbol that appears twice, or twice with different case in the base problem, counts once.
- **Empty word:** The answer is 1, because using no symbols covers it. The list then holds one empty spelling. Ask about this case, because the source does not state it.
- **Empty set of symbols:** The answer is 0 for any word with at least one letter.
- **Characters:** Symbols and words hold only the ASCII letters A to Z and a to z. Anything else raises `ValueError`, and so does one string passed as the whole collection of symbols.
- **Output of the list:** Each symbol is written with one capital letter first. A spelling with a shorter first symbol comes first, then a shorter second symbol, and so on.
