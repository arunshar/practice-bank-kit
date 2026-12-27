# n023 solution: Find every recipe that can be made from the given supplies

The source shows only the title, so this answer solves the standard form of the problem that question.md restates.

**Clarifying questions:**

- Does cooking use up the items, or can one item serve many recipes? This bank assumes that nothing runs out.
- Must the output follow the input order, the cooking order, or any order? The standard form accepts any order, and this bank returns the input order.
- Can recipes depend on each other in a circle, and is that an error? A circle is allowed, and its dishes are left out.
- Can a name be both a recipe and a supply? The standard form says no.
- Can a recipe have an empty list, or can a list repeat an item? The standard form rules out both.

**Brute force:** Keep a set of the items you have. Scan all recipes, and add every dish whose items are all in the set. Repeat until a full scan adds nothing. In the costs below, $R$ counts recipes, $S$ counts supplies, and $E$ is the combined length of all ingredient lists. Each useful scan adds at least one dish, so there are at most $R + 1$ scans, and the time is $O(S + R(R + E))$. A chain that is listed from the last dish to the first needs one scan per dish, so the quadratic cost is real. The extra space is $O(R + S)$. At the stated limits this is about one million checks, which still runs. It is a fair first answer.

**Optimal approach:** The key insight is that a recipe needs our attention only when one of its items has just arrived. The brute force checks every recipe again after each change. We can store who is waiting for each item, and tell only those recipes.

1. Build a map from each item to the recipes that need it.
2. Give each recipe a counter that starts at the length of its list. The counter holds how many items are still missing.
3. Put all supplies in a queue.
4. Take an item from the queue. Subtract one from the counter of each recipe that needs it.
5. When a counter reaches zero, the dish can be made, so put its name in the queue as a new item.
6. When the queue is empty, return the recipes whose counter is zero, in the order of `recipes`.

This is Kahn's algorithm for topological sorting. The supplies are the starting nodes, and an edge goes from each item to each recipe that needs it.

**Trace of Example 2:**

| Item taken | sandwich is missing | bread is missing | Queue after |
|---|---|---|---|
| start | 2 | 2 | yeast, flour, meat |
| yeast | 2 | 1 | flour, meat |
| flour | 2 | 0 | meat, bread |
| meat | 1 | 0 | bread |
| bread | 0 | 0 | sandwich |
| sandwich | 0 | 0 | empty |

The cooking order is bread and then sandwich. The final pass over `recipes` gives `["sandwich", "bread"]`, which matches the example.

**Why it is correct:** There are two directions to show.

- **Every returned dish can be made:** A counter reaches zero only after every item on the list has left the queue. Each of those items was a supply or a dish that was finished earlier. So the order of finishing is a real cooking order.
- **Every dish that can be made is returned:** Take a real cooking order, and suppose that the method misses some dish in it. Look at the first missed dish. All its items are supplies or dishes that come earlier, and those were not missed. So all of them entered the queue, and the counter reached zero. This contradicts the assumption that the dish was missed.

**Why it is optimal:** The method does a fixed amount of work per recipe, supply and ingredient entry. In the worst case, any correct method must read all of them.

- **Ingredient entries and recipes:** Take an input where every entry is a supply, so all $R$ dishes are in the output. Writing the output takes $R$ steps. If a method skips one entry, we can change that entry to a name that nobody has. The right answer changes, but the method sees the same input.
- **Supplies:** Take an input where one recipe needs item `x`, and `x` is not a supply. If a method skips one supply, we can change that supply to `x`. The right answer changes, but the method sees the same input.

So the worst case needs $\Omega(R + S + E)$ time, and the method matches it.

**Complexity:** The time is $O(R + S + E)$ and the extra space is $O(R + S + E)$. Names have at most 10 letters in the standard form, so hashing one name takes constant time. The bound is an expected bound because it relies on hash tables. The checks on the input stay within the same bound.

**Variants:**

The source shows no variants, so these are practice variants from this bank.

1. **Stages:** Store a stage number beside each item in the queue. Supplies have stage 0. A dish gets the stage of its last item plus one. Items leave the queue in stage order, so the last item to arrive is also the latest one. The time is still $O(R + S + E)$. Joining the stages gives a valid cooking order.
2. **Blocked dishes:** Run the base method first. Then list, for each dish that was not made, the items that are neither supplies nor finished dishes. This adds one pass over the entries. In a circle, each dish names the next one in the circle.
3. **Supplies over time:** Keep the map and the counters between calls. Each arrival runs the same loop from one new item. Each entry causes at most one subtraction over the whole life of the object, so all calls together cost $O(R + S + E)$ plus the sorting of each returned group. The set of past supplies is needed, because a repeated arrival would otherwise subtract twice.

**Follow-ups:**

The source shows no follow-ups, so these are practice questions from this bank.

1. **Circles:** Each item enters the queue at most once, because a counter passes zero only once. So the loop ends. In a circle, each dish waits for another dish of the same circle, and none can be the first to finish. Their counters stay above zero. No separate cycle check is needed, because the question does not ask us to report circles.
2. **Alternative recipes:** Keep one counter per recipe line, and let several lines share a dish name. The dish becomes available when the first of its lines reaches zero. A set of available names stops the dish from entering the queue twice. The bound stays the same.
3. **Amounts that run out:** Ask what the goal is, because this becomes a different problem.
   - **One target dish:** Work backwards from the target. Process a dish only after everything that uses it, add up the required amount, use the stock first and cook the rest. Then compare the demand for each basic item with the stock. This needs recipes without circles.
   - **As many dishes as possible:** This is NP-hard in general. If each item has one unit and each recipe needs a set of items, then the question is exactly maximum set packing. I would use integer programming for small inputs and a heuristic for large ones.
4. **What to buy:** Start at the wanted dish and follow only the items that are blocked. Collect each blocked item that has no recipe. If only basic items are for sale, all of them are needed, because every item on the way is needed. If the walk also finds a circle, then basic items are not enough. The customer must also get a finished dish from the circle, and may need more than one when several circles overlap.
5. **A supply is taken away:** Add one to the counter of each recipe that needs it. When a counter goes from zero to one, that dish is lost, so continue from that dish in the same way. This is exact here because each dish has one recipe and needs all its items. With alternative recipes it can fail, because two dishes can seem to support each other. In that case I would compute the affected part again.
6. **100 million recipes:** Split the recipes and their counters by recipe, and split the item map by item name. Work in rounds, as in the stage variant. Each round sends the newly available items to their users and combines the subtractions per recipe. The number of rounds is the number of stages plus one or two, so a very long chain is the slow case. Each round must be applied exactly once, because a repeated subtraction gives a wrong answer.

**Pitfalls:**

- **Order of the output:** Appending dishes when they finish gives `["bread", "sandwich"]` for Example 2. That is fine when any order is accepted, but this bank asks for the order of `recipes`. Confirm the rule first.
- **Repeated names:** A supply that appears twice would subtract twice. With supplies `x, x` and a recipe that needs `x` and `y`, the counter would reach zero without `y`. The code rejects repeats. Removing them with a set would also work.
- **Empty lists:** A counter that starts at zero never reaches zero by subtraction. The code puts those dishes in the queue at the start. The standard limits rule them out, but the extra line is cheap.
- **A plain string as a list:** Python reads `"meat"` as four letters. The code raises `ValueError`.
- **Recursion:** A recursive search over needs is correct with three states per dish, but a chain of about 1000 dishes would hit Python's default limit. The queue has no such limit.
- **Caching during a circle:** A recursive search must not treat "in progress" as available, because that would accept circles.

**How to say it in the interview:** The source does not name the round. The reported coding phone screen lasts 55 minutes, so keep the talk short and leave time for follow-ups.

1. "Let me confirm the rules. Items are never used up, a finished dish counts as an item, circles are allowed, and I will return the input order unless you prefer another one."
2. "A simple method scans all recipes until nothing changes. That is quadratic for a long chain, because each scan can add only one dish."
3. "A recipe matters only when one of its items arrives. So I map each item to the recipes that need it, and I count what each recipe is still missing."
4. "I put the supplies in a queue. Each item lowers the counters of its users, and a counter of zero makes a new item." Write the code while you say this.
5. "I trace the sandwich example. Bread finishes first, but the last pass returns the input order. A circle never reaches zero, so its dishes stay out."
6. "Time and space are linear in recipes, supplies and ingredient entries. I would test a circle, a dish that needs itself, a missing item and a long chain."
