# g073 solution: Visible people in a line

## Clarifying questions:

- Which end is the front? I will treat index 0 as the front, so the last person looks toward smaller indices.
- The rule says nobody between is "taller than both." Is that the exact rule, or do you mean the classic rule where everyone between must be shorter than both? The example only works under "taller than both," so I will confirm that reading.
- Does a person of equal height block the view? I will assume equal heights do not block.
- In Part 2, does each person look both ways or only toward the front?
- Can the array be empty, and how large can it be?

## Brute force:

For each pair $(a, b)$, compute the maximum height strictly between them and test $\max(\text{between}) \le \max(h_a, h_b)$. A running maximum makes each person's scan linear, so Part 1 costs $O(n)$ and Part 2 costs $O(n^2)$ time with $O(1)$ extra space. Recomputing the maximum for every pair would cost $O(n^3)$.

## Optimal approach:

**Part 1:** Walk from the back toward the front and keep `running_max`, the tallest person passed so far. A person at $j$ is visible when `running_max <= h[last]`, because nobody between is taller than the last person. A person is also visible when $h_j \ge$ `running_max`, because then nobody between is taller than person $j$. This takes $O(n)$ time and $O(1)$ space.

**Part 2:** Compute the count toward the front for every person in one left-to-right pass, then run the same pass on the reversed array for the count toward the back, and add the two.

The key insight is a split around one special person. For person $i$, let $p$ be the nearest index in front of $i$ with $h_p > h_i$.

- Everyone from $p$ up to $i-1$ is visible, because nobody between them and $i$ is taller than $h_i$. That gives $i - p$ people.
- Anyone in front of $p$ is visible only if they are at least as tall as everyone between them and $i$. The blocker at $p$ is already taller than $h_i$, so the tall person must cover it alone.

The people who are at least as tall as everyone behind them (up to $i-1$) are the non-strict suffix maxima of the prefix. These form a monotonic stack whose heights never increase from bottom to top. Person $p$ is the topmost stack entry taller than $h_i$, and the number of entries below $p$ equals $p$'s position in the stack. So the count toward the front is $(i - p) + \text{pos}(p)$, or simply $i$ when nobody in front is taller.

To update the stack, pop every entry strictly shorter than $h_i$ and push $i$. Runs of equal heights could make the search for $p$ slow, so each entry stores the stack position of the nearest strictly taller entry below it. When the top has the same height as $h_i$, person $i$ reuses that pointer in $O(1)$.

**Hand trace of Example 1 for the last person:** Before index 9 the stack holds heights 10, 9, 8, 4, 3 at indices 1, 4, 5, 7, 8. The topmost entry taller than 5 is the 8 at index 5, which sits at stack position 2. The count is $(9 - 5) + 2 = 6$, which matches the example.

## Why it is optimal:

Any correct algorithm must read every height, because changing one unread height can change some person's count. Part 2 also writes $n$ outputs. So $\Omega(n)$ time is a lower bound, and the stack solution meets it. Each index is pushed once and popped at most once, so the total stack work is $O(n)$ across the whole pass.

## Complexity:

Part 1 runs in $O(n)$ time and $O(1)$ extra space. Part 2 runs in $O(n)$ time and $O(n)$ space for the stack and the output.

## Variants:

**Variant A (direction):** The front-only count is the single left-to-right pass. The back-only count is the same pass on the reversed array, reversed again. `visible_counts(heights, direction)` supports "both", "front" and "back".

**Variant B (classic rule):** Under the rule $\max(\text{between}) < \min(h_a, h_b)$, keep a stack of strict suffix maxima with strictly decreasing heights. For person $i$, every popped entry shorter than $h_i$ is visible. The next entry, if one exists, is visible too, and it is popped when its height equals $h_i$. Part 1 under this rule walks toward the front, counts each new strict record, and stops at the first person at least as tall as the last person. The code is `visible_counts_classic` and `last_person_visible_classic`.

## Follow-ups:

**Follow-up 1 (streaming arrivals):** The left-to-right pass is already online, because it only looks at people in front of the newcomer. `LineWatcher.add(h)` keeps the stack between calls and answers each arrival in amortized $O(1)$ time.

**Follow-up 2 (total pairs):** Seeing is symmetric, so every visible pair is counted exactly once by the person standing further back. The total is the sum of the front-only counts, which costs $O(n)$.

**Follow-up 3 (ties):** With the stated rule, equal heights never block, so the stack keeps equal entries and pops only strictly shorter ones. If equal heights should block, the rule becomes $\max(\text{between}) < \max(h_a, h_b)$. Then $p$ becomes the nearest entry with $h_p \ge h_i$, and the stack pops entries with height $\le h_i$. The same counting formula then applies.

**Follow-up 4 (complexity argument):** I state $O(n)$ before coding and support it with the amortized push and pop argument above.

## Pitfalls:

- Using the classic rule by habit gives 3 for Example 1, which contradicts the reported answer of 6. Read the rule carefully and check it against the example.
- Equal heights can break a naive search for $p$, because the top of the stack may have the same height as $h_i$. The stored pointer fixes this.
- Forgetting that the neighbor at $i-1$ is always visible leads to off-by-one errors.
- Counting both directions and then dividing by two works only for the pair total, not for the per-person counts.
- An empty line or a single person should return 0 or an empty list without touching the stack.

## How to say it in the interview:

1. Restate the rule, confirm "taller than both" against the example, and fix the direction and the tie behavior.
2. Give the brute force with a running maximum, $O(n)$ for Part 1 and $O(n^2)$ for Part 2.
3. Solve Part 1 with one backward scan and explain the two conditions that make a person visible.
4. For Part 2, introduce the nearest strictly taller person $p$ and show that the count is $(i - p)$ plus the stack entries below $p$.
5. Trace Example 1 by hand to get 6, then trace the tie case `[5, 9, 5, 5]` to get 2.
6. State $O(n)$ time with the push-once, pop-once argument, and mention the streaming and classic-rule extensions.
