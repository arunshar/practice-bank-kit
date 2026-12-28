# j001: Solution

**Clarifying questions:**

- Can I see one full sample rule, one transaction and the expected output?
- Do `AND` and `OR` have equal rank, or does `AND` bind tighter? One reported session used equal rank.
- What is the decision when no rule matches?
- Are text values quoted, and can a value contain `and`, `or` or parentheses?
- Can the literal stand on the left, as in `10000 < amount`?
- What should a missing field or a field of the wrong type do?
- Is the input promised to be well formed, or should a bad rule raise an error?

**Brute force:** Keep the rules as strings and parse each one again for every transaction. With $T$ transactions and a total rule length of $L$ characters, this costs $O(T \cdot L)$ time. The assistant may also offer to rewrite the string and call `eval`. Reject that offer, because it runs rule text as code, and Python's `and` binds tighter than `or`, which breaks the equal-rank rule.

**Optimal approach:** Read each rule once and turn it into a small condition object. Then ask that object about each transaction.

The work has three layers:

1. **Tokens:** One regular expression cuts the text into quoted text, numbers, comparison signs, parentheses and words. Quoted text is matched first, so `"Land and Sea"` is one token and its `and` can never act as an operator.
2. **Parser:** There is one method for each line of the grammar. A condition is a term, followed by any number of `AND term` or `OR term` pairs. A term is a flag, a comparison, or a condition inside parentheses.
3. **Conditions:** `_Flag`, `_Comparison` and `_Group` each have one method, `matches(transaction)`.

The key insight is that parentheses are the only recursive part of the grammar. Parts 1 and 2 are flat, so Part 3 adds one branch to `_term` and changes nothing else.

The left-to-right rule becomes a simple loop. The loop holds a running result. The next term matters only in `true AND term` and `false OR term`, and in both cases the running result becomes the value of that term. In the other two cases the term is skipped and the loop goes on. The loop cannot stop at the first true value before an `OR`, because a later `AND` can still turn the result false.

`_Group` keeps a flat list of terms. A tree with two children per node would become as deep as the number of terms, and a long flat rule would then hit the recursion limit. With the flat list, only parentheses add depth, and `MAX_NESTING` caps that at 100.

**Why it is optimal:** Suppose a parser accepts a rule without reading one of its characters. Replacing that character with a symbol such as `&` outside quotes makes the rule malformed, and the parser would not notice. So checking a valid rule needs $\Omega(n)$ time in its length $n$ outside quoted text, and this parser meets that bound. For decisions, take $R$ rules of the form `BLOCK if f_i` with $R$ different flags that are all false. A program that skips one flag cannot tell whether that flag is true, so it must look at all $R$ flags. In the worst case a decision needs work proportional to the number of terms, and this approach meets that bound too. Rules with shared structure can do better, and follow-up 6 covers that.

**Complexity:** Let $L$ be the total length of the rules, $K$ the total number of terms and $T$ the number of transactions. Field values and literals have bounded length.

- **Time:** Parsing takes $O(L)$ and all decisions take $O(T \cdot (1 + K))$ in the worst case, because an empty rule list still returns $T$ defaults.
- **Space:** The parsed rules take $O(L)$, and the call depth is $O(d)$ for a nesting depth $d \le 100$.

**Variants:**

1. **String equality:** The same parser covers it. When the literal is on the left, the parser swaps the two sides and mirrors the sign, so `10000 < amount` becomes `amount > 10000`. Equality keeps its sign.
2. **Ordinary precedence:** `_join_and_first` cuts the list of terms at each `OR`. Each run of `AND` terms becomes one group, and the runs are joined with `OR`. The rest of the code stays the same.
3. **Filter text records:** `parse_record` reads `field=value` pairs, and a quoted value may hold commas. `filter_records` parses each condition once with the same parser and keeps a record when every condition holds. The time is $O(L + S + N \cdot K)$ for $N$ records of total length $S$.
4. **Session with an Opus model:** The code is the same. Keep talking while the model works, and do not read an early stop as approval of unreviewed code.
5. **Forward deployed engineer loop:** Write the plan first, and give the assistant one bounded task at a time, such as one component or one API call. Then check by hand that a repeated request uses the cache, that a change refreshes it, and that the loading, empty and error states look right.

**Follow-ups:**

1. **Improve the structure of Part 3:** I look for three common faults in generated code: one long function that mixes tokens, parsing and evaluation, the same `AND` / `OR` logic written twice, and parsing that runs again for each transaction. I split the code into the three layers above, give each grammar line one method, and name things after the domain. I make each change with the tests green before and after it.
2. **Defend code that I did not type:** I tie each answer to a rule or a test. For example, I accept the regular expression because quoted text comes first, and the `Land and Sea` test proves it. I reject `eval` because it is unsafe and has the wrong precedence. I reject a plugin system for operators because our grammar has six comparisons, and a dictionary holds them.
3. **Merchant names with `and` or `or`:** Splitting the raw string on ` and ` breaks `merchant = "Land and Sea"`. The tokenizer reads the quoted text as one unit. It also reads whole words, so a field named `android` is safe. If the task has unquoted values, the grammar is ambiguous, and I ask for a rule before I write code.
4. **Which tests:** I write one test per rule in the README, plus the boundaries. The boundaries are an amount equal to the limit, a literal on the left, rule order in both directions, no match, a missing field, `a OR b AND c`, redundant parentheses and each kind of syntax error. I then add a random test that builds the rule text and its truth value together, so the check does not share code with the parser.
5. **The next grammar change:** `NOT` adds one branch to `_term` and one condition class. `country IN ("US", "CA")` adds one branch to `_comparison`. A new action such as `review` adds one keyword and one accepted action. The evaluator loop and the rule order stay the same in each case.
6. **Ten thousand rules at high request rates:** I would measure first. For rules that need `field = "value"`, I index them by that field and value, and I put every other rule in a general list. A request then checks only its candidates, in insertion order. The order must survive, because the first match wins. I would also store each distinct term once per request so that shared terms are evaluated once.
7. **Explain a decision:** `matching_rule` returns the text of the rule that fired. In production I would log the rule id, the rule version, the values of the fields it read and the decision. I would keep card data out of that log.
8. **Change a rule safely:** I would validate the rule when it is saved, run it on past transactions and compare the decisions. Then I would run it in shadow mode, where it is logged and has no effect. Rules would be versioned, so a rollback is one switch.

**Pitfalls:**

- Splitting the raw string on `and` or `or` breaks quoted names.
- Python's own `and` and `or` do not follow the equal-rank rule.
- Stopping at the first true term before an `OR` gives the wrong answer for `a OR b AND c`.
- Swapping a left-hand literal without mirroring the sign turns `10000 < amount` into the opposite test.
- `bool("false")` is true in Python, so text flags need a check. A `bool` is also an `int`, so the type check must look at `bool` first.
- The parser must check for leftover tokens. Without that check, `a)` and `a b` pass silently.
- A float such as `10.1` is not exactly equal to `Decimal("10.1")`. The code converts through `str` first. Amounts in integer cents avoid the problem.
- The assistant may drop a condition without saying so. Compare the diff with the README line by line.
- The source examples hold no input and output pairs, so nothing in them could be checked as wrong.

**How to say it in the interview:**

1. "I will read the README first, check which models the selector offers, and pick a fast one. Then I will confirm four things: precedence, the default action, quoting, and missing fields."
2. "My plan has three layers: tokens, a parser with one method per grammar line, and condition objects. I will ask the assistant to criticize this plan before it writes code."
3. "I will give it Part 1 only: the processor, flag rules and tests for rule order and the default. I will run the tests and read the diff before I go on."
4. "For Part 2, my prompt states that `AND` and `OR` have equal rank, and it names the test `a OR b AND c`. I also ask for a merchant called `Land and Sea`."
5. "Part 3 should touch only the term method. If the diff is larger than that, I will ask why, and I will make a small edit myself when that is faster."
6. "To finish, I will review names and structure, run every test, and state the cost: parsing is linear in the rule text, and a decision is linear in the number of terms."

**About the round:** This format appeared around April 2026, often in place of one traditional coding round, and some candidates heard about it only a few days ahead. Gemini Flash was available in recent sessions and answered faster than some other models. One candidate stayed on the default GPT model and saw several mistakes. Mock sessions with planted bugs can mislead you, because bug hunting is not the main goal. Practice asking for a plan, splitting it into bounded tasks, and saying why you accept or reject each suggestion.

Keep talking while the model works. The reported rubric is inconsistent: some candidates were questioned for leaning on the assistant, and others for writing too much by hand. One SDE-2 candidate finished two parts with good tests and steady narration and still failed this round. The best defense is a visible reason for each suggestion that you accept or reject.
