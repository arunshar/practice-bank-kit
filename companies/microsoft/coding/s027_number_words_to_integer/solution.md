# s027: Solution

The source names two methods. The candidate used section accumulation, and the interviewer wanted a stack. The source does not show the stack algorithm, so the version here is this bank's own.

**Clarifying questions:**

- Do I receive tokens or raw text?
- Which languages matter first, and will the word-to-value mapping always be given?
- When you ask for a general solution, do you mean no grouping rules for each language? This question matters most, because the reported round was lost on it.
- Can I assume well-formed numbers, or should I reject bad ones?
- Can the result go beyond 64 bits?

**Brute force:** Find the largest word $m$ in the list. The words on its left say how many $m$ there are, and the words on its right are the remainder. So $\text{value} = \text{value}(\text{left}) \cdot m + \text{value}(\text{right})$, and an empty left side counts as 1. This needs only the mapping. Each call scans its part of the list, so the worst case is $O(n^2)$ time and $O(n)$ recursion depth. The tests use this method as the reference.

**Section accumulation (Part 1):** Keep three numbers.

- `current` holds plain words such as "twenty three".
- `section` holds the finished part of the open group, such as "four hundred".
- `total` holds the closed groups.

A small unit moves `current * unit` into `section`. A group unit moves `section * unit` into `total`. This takes $O(n)$ time and $O(1)$ space, but someone must list the small units and the group units of each language.

A group unit can also arrive after a smaller one, as in 一万亿 or "two thousand million". When it is larger than every earlier group unit, it multiplies everything so far. With three running numbers, "one trillion two thousand million" cannot be handled this way. The last word must multiply the 2000 and leave the trillion alone, but both are already merged in `total`. The code raises `ValueError` there.

**Optimal approach:** Use one rule for every word. A word multiplies the smaller words just before it, and it is added to what comes after a larger word.

Keep a stack of pairs `(total, unit)`. The unit is the word that closed the part, so "three hundred" is `(300, 100)`. For each word with value $v$:

1. Pop every pair whose unit is less than $v$, and add up their totals. Call the sum $s$.
2. The new part is $s \cdot v$, or $v$ when nothing was popped.
3. Check that the new part is smaller than the unit now on top. Then push `(part, v)`.

The answer is the sum of all totals. The key insight is that the relative size of two neighboring words already says whether to multiply or to add. The group size of three or four digits never appears in the code.

Here is a trace for 一亿二千三百万零五.

| Word | Value | Stack after the word |
|---|---|---|
| 一 | 1 | (1, 1) |
| 亿 | 10^8 | (10^8, 10^8) |
| 二 | 2 | (10^8, 10^8) (2, 2) |
| 千 | 1000 | (10^8, 10^8) (2000, 1000) |
| 三 | 3 | (10^8, 10^8) (2000, 1000) (3, 3) |
| 百 | 100 | (10^8, 10^8) (2000, 1000) (300, 100) |
| 万 | 10^4 | (10^8, 10^8) (23000000, 10^4) |
| 零 | 0 | no change |
| 五 | 5 | (10^8, 10^8) (23000000, 10^4) (5, 5) |

The sum is 123000005.

The method compares $v$ with the unit and not with the total. In the Indian phrase "five hundred lakh crore", the part before "crore" has the total $5 \cdot 10^7$, which is larger than a crore ($10^7$). Its unit is a lakh ($10^5$), so the crore still multiplies it.

**Why it is optimal:** The stack gives the same result as the brute-force split. When the largest word $m$ arrives, every unit on the stack is smaller, so $m$ pops everything and multiplies it. Nothing after $m$ is larger, so its pair stays until the end and the rest is added. The same argument holds inside each side. For the lower bound, any algorithm must read every word. Changing one unread word, such as "one" to "two", can change the answer. So $\Omega(n)$ time is needed, and the stack meets it.

**Complexity:** Each word is pushed once and popped at most once, so there are $O(n)$ stack steps. Units strictly decrease from bottom to top. The stack therefore holds at most $\min(n, V)$ pairs, where $V$ is the number of distinct values in the vocabulary. For a fixed vocabulary that is a small constant. These bounds count one arithmetic step as $O(1)$, which is fair for results of normal size.

**Variants:**

- **Rules allowed:** `words_to_int_with_rules` is the section method.
- **Mapping only:** `words_to_int` is the stack method. The core is about eight lines, and the other lines are checks.
- **Raw text:** `split_number_text` first evens out case, width and accents. It then splits on spaces, commas and hyphens. Inside each chunk it works from right to left and stores, for each position, the longest vocabulary word after which the rest can still be read. This costs at most $O(cL)$ dictionary lookups for $c$ characters and longest word length $L$. A plain greedy scan can hit a dead end. With the words `a`, `ab` and `bc`, it takes `ab` from `abc` and is left with `c`.

**Follow-ups:**

1. **One solution for all languages:** Use the stack method and change only the mapping. The tests run English, Chinese, Japanese and French through the same function. French needs no special case, because quatre-vingt is $4 \times 20$ and soixante-dix is $60 + 10$. Both follow from the sizes of the words.
2. **Is it simpler to configure?** Yes, but the gain is modest. Both methods need the full vocabulary, which is most of the work. The stack removes two short lists of units for each language. In exchange, the section method is easier to debug, because `total`, `section` and `current` have clear names and the lists document the language. It can also give stricter error messages. I would pick the stack for many languages and the section method for one or two.
3. **Are values alone enough?** They are not enough for every language if words are split finely. German says four-and-twenty for 24. Without the filler, its values are $(4, 20)$. French uses the same values $(4, 20)$ for 80. One function of the values cannot return both. The fix stays inside the mapping: list `vierundzwanzig` as one word with value 24, just as `eleven` is listed as 11. The Chinese short form 两万五 has the same problem, because its values $(2, 10000, 5)$ mean 25000 in casual speech and would mean 20005 under the general rule.
4. **Detecting bad input:** The stack can reject what is wrong by size, such as "one thousand two thousand". It cannot reject "four twenty" in English, because those values are valid French. For strict checks, write the result back into words with a generator for that language and compare it with the input. That needs one generator for each language, plus a list of accepted spellings.
5. **Fixed-size integers:** In C++ or Java, check before each multiplication that $s \le \text{MAX} / v$, and check each addition as well. A signed 64-bit integer holds up to about $9.2 \times 10^{18}$. An `int` already overflows at three billion.
6. **Testing an unknown language:** Get a trusted number-to-words generator or a table checked by a native speaker, and run round trips. Cover all numbers up to about 10000, then random large ones. Also test the numbers just before and after each unit.

**Pitfalls:**

- Defending the section answer after the interviewer asks twice for a general one can cost the round. The report says that a correct $O(n)$ answer was not accepted, that time ran out, and that the last round of the loop was then called off. Treat the repeated question as a hint, and ask which generalization is wanted.
- Looking for a library does not help. The report says that libraries also use rules for each language.
- Do not add a word that should multiply. In 一万亿, the 亿 must scale the 万.
- Do not forget the missing one in "hundred", 十五 and French mille.
- Do not replace a total of zero with one. A zero word needs its own rule.
- The same character can differ by region. The word 兆 is $10^{12}$ in Japanese and $10^6$ in some Chinese usage, so each language needs its own mapping.
- The words 万万 and "million million" are real but rare, and they raise an error here. Popping equal units would accept them, but it would also read "five five" as 25.

**Practice plan:** The source suggests this order.

1. Write the English section method, and then reuse its structure for Chinese. State $O(n)$ time and $O(1)$ space.
2. Rewrite it with a stack, and check that only the mapping changes between the two languages.
3. Explain the trade-off in one minute. The stack needs less configuration, and the section method is easier to debug.

**How to say it in the interview:**

1. "I will assume tokens and a word-to-value mapping. Let me confirm whether you want rules for each language or one general method."
2. "The direct method keeps a running group and closes it at thousand or at 万. It is linear, but I must configure the group words."
3. "To drop that configuration, I look only at sizes. A word multiplies the smaller words before it, and otherwise it is added."
4. "A stack does this. I pop everything with a smaller unit, multiply the sum by the new word, and push the result. The answer is the sum of the stack."
5. "Let me trace 一万亿 and 'two million three hundred thousand' through the same code." Then state $O(n)$ time and a stack no deeper than the number of distinct values.
6. "The trade-off is less configuration against easier debugging. The limit is a language like German, where I would list 24 as one word."
