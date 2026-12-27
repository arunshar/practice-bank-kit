# l024: Validate a numeric string

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** new grad in one report, otherwise untagged | **Round:** phone screen, as a short warm-up before the main problem | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Sep 2026). The candidate reported the function signature and six test cases. A structured version of the same question added the exact rules, two more cases and the length limit. The main problem in the same screen was l047 (tournament_second_minimum).

## Problem

Write `is_number(to_test)`, which receives a string and returns a boolean. The report gives the signature in TypeScript as `isNumber(toTest: string): boolean`.

The function returns true when the whole string is a plain decimal number, and false otherwise. These rules define a plain decimal number:

- One minus sign may come first.
- At least one digit from 0 to 9 must follow.
- The string may hold one decimal point. When it does, at least one digit must stand on each side of the point.
- Nothing else is allowed. A space, a plus sign, an exponent letter (`e` or `E`), a caret or any other character makes the string invalid.

## Examples

These six cases come from the candidate's report:

```text
"234"   -> true
"-455"  -> true
"1e2"   -> false
"12^2"  -> false
"23.23" -> true
"2.2.4" -> false
```

These two cases come only from the structured version:

```text
".5" -> false
"5." -> false
```

These cases are mine, and they follow from the rules above:

```text
""      -> false     (there is no digit)
"-"     -> false     (there is no digit)
"-0.0"  -> true
"007"   -> true      (no rule forbids leading zeros)
"--1"   -> false
"1-"    -> false
" 1"    -> false
"+1"    -> false
"-.5"   -> false
```

## Constraints

The source gives these limits:

- The length of the string is between 0 and $10^5$.
- The target is $O(n)$ time and $O(1)$ extra space, where $n$ is the length.

## Variants

1. **Relaxed grammar (mine, close to LeetCode 65):** Implement `is_number_relaxed(to_test)`. The rules change in three ways.
   - The first character may be a plus or a minus sign.
   - A decimal point needs a digit on at least one side, so `".5"` and `"5."` are valid and `"."` is not.
   - An exponent may follow the number. It is one `e` or `E`, then an optional plus or minus sign, then at least one digit. It holds no decimal point.
2. **Text that arrives in pieces (mine):** Implement `is_number_in_chunks(chunks)`. The text arrives as an iterable of strings, and the function must give the same answer as `is_number` on the joined text without joining it. A piece may end anywhere, even right after the minus sign or the decimal point.

## Follow-ups

The source shows no follow-up questions. These are mine:

1. Which rules would you confirm with the interviewer if you had only the six reported cases?
2. Why not call the language's own number conversion and check whether it fails?
3. Would you use a regular expression here, and what could go wrong with it?
4. How would you return the numeric value as well as the verdict?
5. How would you support group separators, as in `"1,234.5"`?
6. How would you test this function?

## Assumptions

- The six reported cases leave several rules open. I follow the structured version for them: whitespace and a plus sign are invalid, the empty string is invalid, and a decimal point needs digits on both sides.
- Only the ten ASCII digits count as digits. Digits from other scripts and superscript digits are invalid.
- Only the ASCII hyphen-minus counts as a minus sign. The typographic minus sign (U+2212) is invalid.
- Leading zeros and negative zero are valid, because no rule forbids them.
- A newline at the end of the string makes it invalid, like any other extra character.
- An argument that is not a string raises `ValueError`. A string of any content returns a boolean and never raises.
- `is_number_in_chunks` treats an empty piece as no text. It returns false when there are no pieces, or when all of them are empty.
- `is_number_in_chunks` may stop reading as soon as the answer must be false. It raises `ValueError` when it reads a piece that is not a string, and pieces after an early stop are not checked.
- The length limit is a promise about the input, so the code does not enforce it.
