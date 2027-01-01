# b036: Repeatedly replace digit groups with their sums, solution

**Clarifying questions:**

- What is the allowed range of `k`? This question matters most, because with `k = 1` a longer string never changes. I assume `k >= 2`.
- Does a string with exactly `k` characters count as finished? I assume that it does.
- Do leading zeros stay in the answer? I assume that they do, because the answer is a string.
- Can the string be empty, or hold characters other than digits? I return `""` for an empty string and raise `ValueError` for other characters.
- How long can the string be? The answer decides whether I need to care about repeated string copies.

**Brute force:** Cut one group off the front with `rest = rest[k:]`, add its digits, and append the sum with `built = built + str(total)`. Each step can copy the whole string, and a round has about $n/k$ steps. One round therefore costs $O(n^2/k)$ in the worst case. The tests use this version as the reference.

**Optimal approach:** Simulate the rounds directly, but build each new string in one linear pass. Walk over the start positions $0, k, 2k, \dots$, add the digits of each group, collect the sums in a list, and join the list once at the end.

The key insight is that this simple simulation is already linear over all rounds together. The strings shrink geometrically, so the first few rounds hold most of the work. The proof is in the next section.

Two details decide whether the code is right:

1. The loop checks only `len(digits) > k`. It checks before each round, so a short input comes back unchanged.
2. The next string is complete before it replaces the current one. Every group of a round must see the old digits.

This is the trace of example 1, with `digits = "1234567"` and `k = 3`.

| Round | String | Groups | Sums | Next string |
|---|---|---|---|---|
| 1 | `1234567` | `123`, `456`, `7` | 6, 15, 7 | `6157` |
| 2 | `6157` | `615`, `7` | 12, 7 | `127` |
| end | `127` | the length is 3, so the loop stops | | |

**Why it is optimal:** The proof has three parts.

*A group never grows.* A group of $g$ digits has a sum of at most $9g$, and $9g < 10^g$ for every $g \ge 1$. The sum therefore has at most $g$ digits.

*The total work is linear.* Let $L$ be the length before a round, with $L > k$. Then $L = qk + r$ with $q \ge 1$ full groups and $r < k$ digits left over, so the full groups hold more than $L/2$ digits.

- **Case $k \ge 3$:** The sum of a full group has at most $\lfloor 2k/3 \rfloor$ digits, because $9k < 10^{\lfloor 2k/3 \rfloor}$. This holds for $k = 3, 4, 5$ by direct check. Going from $k$ to $k + 3$ at most doubles the left side and multiplies the right side by 100. A round therefore removes at least $qk/3 > L/6$ digits. The lengths fall by a factor below $5/6$ each time, and their sum is below $6n$.
- **Case $k = 2$:** A pair sum with two digits is at most 18, so it is a 1 followed by a digit of at most 8. Suppose that a round has $p$ pairs, that $b$ of them give a one-digit sum, and that $t \in \{0, 1\}$ digits are left over. Then $L = 2p + t$, and this round removes $b$ digits. In the next round, two neighbors that both come from two-digit sums add to at most 9. A new two-digit sum therefore needs one of the $b + t$ other digits. The next paragraph counts how many pairs lack such a digit.

The next string has length $2p + t - b$, so it has at least $p - (b - t + 1)/2$ pairs. At most $b + t$ of them give two-digit sums. The second round therefore removes at least $p - (3b + t + 1)/2$ digits. The two rounds together remove at least $p - (b + t + 1)/2$ digits, and they also remove at least $b$. One third of the second bound plus two thirds of the first bound is $(2p - t - 1)/3$, which is at least $L/3 - 1$. Two rounds therefore turn $L$ into at most $2L/3 + 1$. The lengths again have a sum of $O(n)$, and there are $O(\log n)$ rounds.

*No method can read less when $n > k$.* A number and its digit sum have the same remainder modulo 9, so a round keeps the digit sum of the whole string modulo 9. Take a string of $n$ zeros and change any one digit to 1. The remainder changes from 0 to 1, so the two answers differ. An algorithm that skips a position gives the same answer for both strings, and one of these answers is wrong. Every method therefore reads all $n$ digits in the worst case, which takes $\Omega(n)$ time.

**Complexity:** The total time is $O(n)$ over all rounds, and there are $O(\log n)$ rounds. The extra space is $O(n)$ for the next string. The source gives the safe bound $O(nr)$ for $r$ rounds. That bound is correct, and the argument above makes it tighter.

**Variants:** The source reports none, so these four are practice additions.

- **Full history:** Append each new string to a list. The lengths have a sum of $O(n)$, so storing the whole history also takes only $O(n)$ space.
- **In place:** The sum of a group fits in the cells of that group. The write position therefore never passes the first unread cell. The code adds up the whole group first, and then it writes the sum. The time is $O(n)$, and the extra space is a few integers plus the few characters of one sum.
- **Any `k` from 1:** With $k = 1$ every digit is its own sum, so a round changes nothing. The function returns a string of at most one character and gives `None` for a longer one. No cycle detection is needed, because $k = 1$ is the only bad case.
- **Stream:** Level $i$ holds the state of the string after $i$ rounds. Each level stores the sum and the size of its open group. A closed group sends the digits of its sum to the next level. A level also keeps its actual digits until it sees more than $k$ of them, because a string with at most $k$ digits is the answer. A level receives digits only after the level before it has passed $k$ digits, so only the last level keeps digits. The memory is $O(k + \log n)$. All levels together process $O(n)$ digits, so a push takes $O(1)$ amortized time. `result()` works on copies of the levels, and it closes the short last group of each one.

**Follow-ups:** The source reports none, so these are prepared answers to likely questions.

1. **Why does the loop end when `k >= 2`?** For $k \ge 3$, each round has a full group, and that group loses at least one digit. For $k = 2$, the length can stay the same only when every pair gives a two-digit sum. The next string then has pairs of the form 1 and $x$ with $x \le 8$, and each such pair gives one digit. The length therefore cannot stay the same for two rounds in a row.
2. **How many rounds are there, and what is the total time?** There are $O(\log n)$ rounds, and the total time is $O(n)$. For $k \ge 3$ each round leaves less than $5/6$ of the digits. For $k = 2$ every two rounds leave at most $2/3$ of the digits plus 1.
3. **What happens when `k = 1`?** Each round returns the same string, so a string with two or more characters loops forever. I ask about the range first. If `k = 1` is possible, I return early with the behavior that the interviewer chooses. In the base code I raise `ValueError`.
4. **Can the digit sum of the whole input give the answer?** It cannot do so in general. The digit sum modulo 9 stays the same, but the answer can have up to `k` digits, and the grouping decides them. For example, `"100"` and `"001"` have the same digit sum. With `k = 2` they give `"10"` and `"01"`. The remainder is still a useful check in a test.
5. **How do you use several threads or machines?** The groups of one round are independent. I split the string at multiples of `k`, let each worker build its own part, and join the parts in order. The lengths must be known before the next split, so each round ends with a synchronization step. The strings shrink quickly, so I switch to one thread once the string is small.
6. **Which cases do you test yourself?** I test an input that is already short, a length of exactly `k`, and a length of `k + 1`. I also test all zeros, a short last group, a two-digit sum, and a round that keeps the length, such as `"999"` with `k = 2`. For `k = 1` I first settle the expected behavior.

**Pitfalls:**

- Stopping when the length does not change gives `"189"` for `"999"` with `k = 2`. The right answer is `"99"`.
- Using `>=` in the loop condition runs one round too many on a string with exactly `k` characters.
- Converting the string to an integer drops leading zeros, so `"00"` becomes `0`.
- Overwriting the string during a round mixes old and new digits. The in-place variant is safe only because it adds up a whole group before it writes.
- Keeping only the last digit of a sum is wrong, because a group sum can have two or more digits. With `k = 12`, a group of twelve nines has the sum `108`.
- Python's `str.isdigit` accepts digits from other scripts, and `int` converts them without an error. The code compares against the ten ASCII digits.

**How to say it in the interview:** The report places this question in an online assessment, so there may be no listener. The same steps work as a plan before typing.

1. "I would like to confirm the range of `k` first, because `k = 1` never shrinks a longer string. I will assume that `k` is at least 2."
2. "I simulate the rounds. While the string is longer than `k`, I add up each group of `k` digits and join the sums into a new string."
3. "I trace `999` with `k = 2`. It becomes `189`, which has the same length, and then `99`. An unchanged length is therefore not a reason to stop."
4. "I keep everything as a string, so leading zeros and two-digit sums stay correct."
5. "A group never grows, and the length falls by a constant factor every one or two rounds. The total time is $O(n)$, and the extra space is $O(n)$."
6. "I test a short input, a length of exactly `k`, all zeros and a short last group. If memory matters, I can do the same work in place."
