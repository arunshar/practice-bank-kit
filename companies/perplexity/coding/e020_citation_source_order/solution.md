# e020 solution

**Clarifying questions:**

- What is the exact citation pattern? Can one pair of brackets hold several numbers?
- Do the numbers start at 0 or at 1?
- Should Task 1 keep repeats, or list each number once in appearance order?
- What makes two sources the same: the exact string, a normalized URL or an id?
- What happens to a number that has no source, and to a source that nobody cites?
- Must the text be renumbered to match the new list?

**Brute force:** Read each paragraph and collect the numbers. For each citation, check whether its source is already in the new list by comparing it with every entry. With $T$ characters of text, $m$ citations, $u$ distinct sources and source length at most $L$, this costs $O(T + m \cdot u \cdot L)$ time.

**Optimal approach:** Match `\[([0-9]+)\]` across the paragraphs in order. Keep a dictionary from source string to its position in the new list. For each number at its first appearance, look up its source and add it if it is new. A Python dictionary keeps insertion order, so its keys are already the new source list.

The key insight is that two different things can repeat. The same **number** can appear twice, and two different numbers can point to the same **source**. So the answer needs one memory for numbers and one for sources. The mapping from old number to new number comes out of the same loop.

For renumbering, run one substitution over the original text with a function that reads the mapping. Replacing one number at a time is wrong. If 1 becomes 2 and then 2 becomes 1, the first change is undone.

**Why it is optimal:** A citation has at least three characters. Suppose a program skips three neighboring characters. Those characters could be `[1]` or `aaa`, and the two inputs need different outputs. So a correct program must read at least one character in every run of three, which is $\Omega(T)$ work when paragraphs have three or more characters. It must also write its output. The solution reads the text a constant number of times.

**Complexity:** Time is $O(p + T + S)$ expected, where $p$ is the number of paragraphs and $S$ is the total length of the cited source entries. The dictionaries rely on hashing, which gives the "expected". Renumbering also writes the new text, which costs time linear in its length. Extra memory is $O(m)$ for the list of numbers plus the two dictionaries.

**Variants:**

- **Keep or drop repeats:** `dict.fromkeys(numbers)` keeps the first appearance of each number. A plain `set` loses the order.
- **Numbering base:** Subtract `base` to get the list index, and add `base` to get the new number. Check the range after subtracting.
- **Renumbering:** Several old numbers can map to one new number. The mapping therefore cannot be reversed in general.

**Follow-ups:**

1. **Same page, different strings:** Compare by a key, for example `key(source)`, and keep the first original entry for each key. For URLs I would agree on the rules first, such as lowercasing the host and dropping a trailing slash. I would not lowercase the path, because paths can be case sensitive.
2. **Grouped citations:** Match a bracket that holds digits, commas and spaces. Split it into numbers, map each one, remove repeats inside the group and write the group again. Ranges such as `[2-4]` need their own rule.
3. **Streaming:** New numbers follow first appearance, so a finished citation can be rewritten at once and never changes later. The only problem is a citation cut between two pieces. Hold back a tail that looks like `[` followed by digits, and release it when the next piece settles it. Cap the digit count so that the held tail stays small. At the end of the stream, send the held tail as ordinary text.
4. **A number with no source:** Raising is right for a test or a batch check. In a product I would remove the marker or leave it unlinked, and I would log the event. Showing a wrong source is the worst outcome.
5. **Repeated markers:** After renumbering, collapse a run of citations into its distinct numbers in first order. Do this only for markers that touch each other, so that the text between other citations stays unchanged.

**Pitfalls:**

- With `base=1`, the number 0 gives index -1, and Python reads the last source without an error.
- Converting a very long digit run fails in Python, by default above 4,300 digits. A product should cap the digit count in the pattern.
- `\d` and `str.isdigit` accept digits from other scripts. Use `[0-9]`.
- A pattern with one digit misses `[12]`.
- Chained `str.replace` calls renumber the same citation twice.
- Removing duplicates from `sources` before reading the text shifts every index.
- Sorting the numbers destroys the order of first use.

**Source example note:** The source example does not print the Task 2 list. With `base=1` it is `["src2", "src1"]`, and with `base=0` it is `["src2", "src3"]`. Both results are my working.

**How to say it in the interview:**

1. Restate the two tasks, then ask about the pattern, the base, repeats, equality and bad numbers.
2. Walk through the example by hand, and point out that numbers 2 and 3 share one source when the base is 1.
3. State the simple solution and its cost, then say that a dictionary removes the inner search.
4. Code the extraction first and run it on the example.
5. Add the source ordering and the range check, then the renumbering with a single substitution.
6. Test empty input, the number 0, a two-digit number and a swap of 1 and 2.
