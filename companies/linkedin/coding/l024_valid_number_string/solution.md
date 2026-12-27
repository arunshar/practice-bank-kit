# l024 solution: Validate a numeric string

**Clarifying questions:**

- Are `".5"` and `"5."` valid? (The structured version says no, and the six reported cases do not cover them.)
- Are a leading plus sign and surrounding spaces allowed? (No.)
- What should an empty string return? (False.)
- Are leading zeros such as `"007"` allowed? (I assume yes, because no rule forbids them.)
- Do only the ASCII digits 0 to 9 count? (Yes.)
- Do you want only a verdict, or the numeric value too? (Only a verdict.)

**Brute force:** Remove one leading minus sign, split the rest at every decimal point, and check the parts. There must be one or two parts, and each part must be a non-empty run of digits. This is correct and short. It takes $O(n)$ time, but the parts are copies of the text, so it also takes $O(n)$ extra space. The tests use this version as the reference.

**Optimal approach:** The key insight is that a valid string has a fixed order: an optional minus sign, a run of digits, and then optionally a point and a second run of digits. One index can walk through these parts from left to right and never go back.

1. Skip a minus sign if it is the first character.
2. Skip digits. If there were none, return false. This rejects `""`, `"-"`, `".5"` and `"--1"`.
3. If the string ends here, it is an integer, so return true.
4. The next character must be a point. This step rejects `"1e2"` and `"12^2"`.
5. Skip the digits after the point. Return true only if there was at least one and the index reached the end. This rejects `"5."` and `"2.2.4"`.

**Why it is optimal:** Suppose that the string is valid and an algorithm answers true without reading some character. Replace that character with `x`. The algorithm sees the same characters as before and still answers true, but the new string is invalid. So a correct algorithm must read all $n$ characters of every valid string, and $O(n)$ time cannot be improved in the worst case. The extra space is already constant.

**Complexity:** The time is $O(n)$, because the index only moves forward. The extra space is $O(1)$, because the code stores a few indices and copies no part of the text that grows with $n$.

**The same code in TypeScript:** The report gives a TypeScript signature. I ran this version under Node on the eight source examples and the nine extra examples in question.md, and all of them passed. I did not run the TypeScript type checker.

```typescript
function isNumber(toTest: string): boolean {
  const n = toTest.length;
  const skipDigits = (start: number): number => {
    let i = start;
    while (i < n && toTest[i] >= "0" && toTest[i] <= "9") i++;
    return i;
  };

  const wholeStart = toTest[0] === "-" ? 1 : 0;
  const wholeEnd = skipDigits(wholeStart);
  if (wholeEnd === wholeStart) return false;
  if (wholeEnd === n) return true;
  if (toTest[wholeEnd] !== ".") return false;

  const fractionEnd = skipDigits(wholeEnd + 1);
  return fractionEnd > wholeEnd + 1 && fractionEnd === n;
}
```

**Variants:**

1. **Relaxed grammar:** `is_number_relaxed` uses the same walk with three changes. It accepts either sign, it adds up the digits on both sides of the point and needs at least one in total, and it reads an optional exponent at the end. The exponent needs its own digit, so `"1e"` and `"1e-"` are invalid. The final check is still that the index reached the end. The cost stays $O(n)$ time and $O(1)$ space.
2. **Text in pieces:** `is_number_in_chunks` cannot use an index into the whole text, so it stores one of five states: nothing read, sign read, inside the whole part, point just read, or inside the fraction. Each character moves the state or ends the scan with false. The text is valid if it ends inside the whole part or inside the fraction. The time is $O(n)$ plus the number of pieces, and the extra space is $O(1)$ beyond the current piece.

**Follow-ups:**

1. **Which rules would you confirm?** "The six cases settle integers, one leading minus sign, one inner point, and the rejection of exponents. They do not settle a missing digit on one side of the point, a plus sign, spaces, the empty string, leading zeros or non-ASCII digits. I would ask about those six points, write the answers as test cases, and then code."
2. **Why not use the built-in conversion?** It follows a different grammar. Python's `float` accepts `"1e2"`, `" 1 "`, `"+5"`, `".5"`, `"5."`, `"1_000"`, `"nan"` and `"inf"`, and all of these are invalid here. In JavaScript, `Number("")` is 0, and `parseFloat("2.2.4")` returns 2.2 because it reads only a prefix.
3. **Would you use a regular expression?** In production I would consider `re.fullmatch(r"-?[0-9]+(\.[0-9]+)?", text)`, because it states the rule in one line. Three details matter.
   - `\d` in a Python string pattern matches digits from other scripts, so I write `[0-9]`.
   - `re.match` with `$` accepts a newline at the end, so I use `fullmatch`.
   - Nested repeats such as `([0-9]+)*` can take exponential time on a bad input in a backtracking engine. The pattern above has no nested repeat.

   In the interview I would write the scan, because the question is a test of careful parsing.
4. **How would you return the value?** I would validate first and then convert, and return `None` for an invalid string. The number type is the real decision. A `float` rounds long inputs and turns a run of 400 ones into infinity. `Decimal(text)` keeps every digit. Recent Python versions also limit `int(text)` to 4300 digits by default, so a valid string of $10^5$ digits raises an error there.
5. **How would you support group separators?** I would first agree on the grammar: the first group has one to three digits, every later group has exactly three, and the fraction has no separator. The scan then counts the digits since the last comma. The text `"1234"` stays valid only if groups are optional, so I would ask. Some locales swap the comma and the point, so the locale must be an input. The code should not guess it.
6. **How would you test it?** I would use three layers. The first is a table with the agreed cases and one case for each boundary: a missing digit on each side, a sign in the wrong place, a second point, and an extra character at the end. The second compares the function with the split version on every string of up to five characters over a small alphabet. The third uses seeded random strings that are valid or damaged in one place.

**Pitfalls:**

- `str.isdigit` accepts characters such as `"²"` and `"٣"`. The reference code on the source page uses it, so that code accepts strings that break its own rule of digits 0 to 9. This entry compares with the ten ASCII digits and tests the difference.
- Checking only that all characters come from the allowed set accepts `"1-2"`, `"-"` and `"."`.
- Forgetting the final check for the end of the string accepts `"2.2.4"`, because `"2.2"` is a valid prefix.
- Reading `text[0]` before checking the length fails on the empty string. The code uses the slice `text[:1]`.
- Removing signs with `lstrip("-")` accepts `"--1"`, because it removes all of them.
- Trimming the input first accepts `" 1"` and `"1\n"`.

**How to say it in the interview:**

1. "The examples leave some rules open, so I will confirm them first: a missing digit next to the point, a plus sign, spaces and the empty string."
2. "I will not use the built-in conversion, because it accepts exponents and spaces."
3. "A valid string has a fixed order: an optional minus sign, digits, and then maybe a point and more digits. I will walk one index through these parts."
4. "Each run needs at least one digit, and the index must end exactly at the end of the string."
5. "This is $O(n)$ time and $O(1)$ extra space. Every character of a valid string must be read, so the time cannot improve."
6. "I will trace `-455`, `2.2.4`, `5.` and the empty string by hand, and then we can move to the main problem."
