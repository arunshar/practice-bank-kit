# d022: Calculator without parentheses, solution

The source holds only a short summary. This is the well-known calculator problem without parentheses, so I use its usual rules and state each choice.

**Clarifying questions:**

1. How should division treat a remainder? I drop the fraction, so the result rounds toward zero.
2. Which characters stand for the operators? I accept both the keyboard signs and the printed signs.
3. Can a number carry its own minus sign, as in `2*-3`? I say no for the base problem and handle it as a variant.
4. Can the input be malformed, and what should I do then? I raise `ValueError`, and a division by zero raises `ZeroDivisionError`.
5. How large can the numbers get? Python integers grow as needed, but another language could overflow.

**Brute force:** Split the string into a list of numbers and operators. Find the leftmost `*` or `/`, replace it and its two neighbors with the result, and repeat. Then do the same for `+` and `-`. Each replacement shifts the rest of the list, so $n$ characters cost $O(n^2)$ time in the worst case and $O(n)$ space. The test file uses this method as its reference.

**Optimal approach:** An expression without parentheses is a sum of terms, and each term is a chain of `*` and `/`. The key insight is that a `+` or `-` finishes the term before it. No later character can change that term, so it can go into the total at once.

The scan keeps four values:

- `total` is the sum of the finished terms.
- `sign` is the sign of the open term.
- `term` is the value of the open term so far.
- `pending` is the `*` or `/` that waits for its right side.

A number either starts the term or is multiplied or divided into it. A `+` or `-` adds `sign * term` to `total` and starts a new term. The answer is `total + sign * term` at the end.

A flag called `need_number` says whether a number or an operator must come next. It catches every malformed string in the base grammar.

**Trace of `14-3/2`:**

| Token | `total` | `sign` | `term` | `pending` |
|---|---|---|---|---|
| `14` | 0 | +1 | 14 | none |
| `-` | 14 | -1 | 14 (old) | none |
| `3` | 14 | -1 | 3 | none |
| `/` | 14 | -1 | 3 | `/` |
| `2` | 14 | -1 | 1 | `/` |

The result is $14 - 1 = 13$.

**The stack version:** Many solutions push each signed term on a stack, change the top for `*` and `/`, and sum the stack at the end. It is correct and takes $O(n)$ space. Only the top ever changes, so the rest of the stack can be one running sum. That step gives the version above.

**Why it is optimal:** Take the valid expression `1+1+...+1` and suppose that an algorithm skips one character. Changing that character from `1` to `2`, or from `+` to `-`, changes the value and keeps the string valid. The algorithm would return the same answer for both strings, so one of the answers is wrong. An algorithm that is correct on every input must therefore read all $n$ characters of this one, and $O(n)$ time is the best possible in the worst case.

**Complexity:** The time is $O(n)$ and the extra space is $O(1)$, when each arithmetic step costs $O(1)$ and each number fits in a fixed number of words. Python integers can grow past that. A long chain of products then costs more, because each multiplication works on more digits.

**Variants:**

1. **Exact division:** The scan is the same, and only the division step changes to `Fraction`. Order still matters, because `1/3*3` must divide first. Numerators and denominators can grow quickly, so this version is slower on long inputs.
2. **Signed numbers:** When a number is expected and a `+` or `-` appears, it is the sign of the next number. When an operator is expected, the same character is an operator. The `need_value` flag already separates the two cases. At most one sign is stored, so `3---2` is rejected.
3. **Parentheses:** On `(`, save the four values on a stack and start fresh. On `)`, compute the value of the group, restore the saved values, and use the group as if it were one number. The time is $O(n)$ and the space is $O(d)$ for nesting depth $d$. I use my own stack, because Python's default recursion limit of 1000 would stop a recursive version on deep input.

**Follow-ups:**

1. **Memory:** The base problem needs only the four values and the flag, plus the number that is being read. This is constant when numbers have a bounded size. Slicing out a number makes a short copy of its digits.
2. **Division with a negative side:** In Python, `-7 // 2` is `-4`, because `//` rounds down. C++ and Java give `-3`. I divide the absolute values and then set the sign. In my base version the choice does not matter. Numbers have no sign and the term's sign is kept apart, so the left side of a division is never negative. It does matter in the stack version, which pushes `-7` for `0-7/2`, and in variants 2 and 3.
3. **Chunks:** Keep the same state between chunks, plus the digits of an unfinished number. A chunk end does not finish a number, because the next chunk may start with more digits. Only another character or the end of the input finishes it.
4. **A power operator:** Four fixed values are no longer enough, because `2^3^2` must wait for its right side. I would use precedence climbing, or one stack of numbers and one of operators. Before pushing an operator, apply the stacked operators of higher rank. Also apply those of equal rank when the new operator groups from left to right.
5. **Many rows:** Parse once and evaluate many times. I would turn the expression into postfix order or a small tree, with column names as leaves. Then I would run each operator over a whole column in batches. The parsed form can be cached by the expression text.
6. **Why not `eval`:** It runs any Python code, so user input could call functions or read files. It also has different rules. Its `/` returns a float, it accepts `**` and names, and it rejects `007`.
7. **64-bit integers:** A product can overflow even when the final answer would fit. I would check each step, for example with checked arithmetic, and report an error. The smallest 64-bit value divided by `-1` also overflows.

**Pitfalls:**

- Writing `int(a / b)` goes through a float and loses digits for large numbers. `9007199254740993/1` shows the error.
- Python's `//` rounds down, so it is wrong for a negative left side.
- Forgetting to add the last term after the loop loses it. `42` alone tests this.
- Doing every `*` before every `/` gives the wrong value. `8/3*3` is `6`, because equal ranks run from left to right.
- Removing all spaces first turns `1 2` into `12` and hides an error.
- `str.isdigit` accepts characters such as `²` and digits from other scripts. I compare with the ten ASCII digits.
- The printed minus `−` and the keyboard `-` are different characters.
- Recent Python versions refuse to convert a string of more than 4,300 digits with `int`, and they raise `ValueError`. The limit of 100 digits per number stays far below this. Printing a very long result can hit the same limit.

**How to say it in the interview:**

1. "I will confirm the division rule, the operator characters, signed numbers and what to do with bad input."
2. "The simple way rewrites the list one operation at a time, and it takes quadratic time."
3. "Without parentheses, the expression is a sum of terms. A plus or minus closes the term before it, so I can add that term to a running total."
4. "I keep the total, the open term, its sign and the waiting operator. One flag tells me whether a number or an operator must come next."
5. "This reads each character once, so it takes linear time and constant extra memory for numbers of bounded size."
6. "I will test one number, left-to-right division, a trailing operator and division by zero. For parentheses, I would save the same state on a stack."
