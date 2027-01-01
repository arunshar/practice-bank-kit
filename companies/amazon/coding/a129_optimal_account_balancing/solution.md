# Solution a129: Optimal Account Balancing

The source gave only the title, so every variant and follow-up here is mine.

**Clarifying questions:**

- Does each entry mean that the giver is owed the money? I assume yes.
- May two people pay each other when they never shared an entry? I assume yes, and this choice changes the problem a lot.
- Should I return the count or the actual transfers? I return the count first, then extend it to the transfers.
- How many people can be unsettled at the end? The exact method is exponential in that number, so I need it to be small.
- Are amounts positive integers? I assume yes, so there is no rounding.

**Brute force:** First compute each person's balance and drop the zeros. Take the first unsettled person and try to settle them fully against every later person whose balance has the opposite sign. Add the first person's balance to that partner, recurse on the rest, and keep the smallest count. The first person has at most $n-1$ partners, the next has at most $n-2$, and so on, so the time is $O((n-1)!)$ for $n$ unsettled people. The recursion uses $O(n)$ space.

**Optimal approach:** The individual entries stop mattering once we know the balances. The balances add up to zero.

The key insight concerns groups. If a group of $k$ people has balances that add up to zero, the group can settle itself with $k-1$ transfers. Each transfer clears at least one person, and the last one clears two. So each separate zero-sum group saves one transfer. With $g$ groups, the total is $n-g$, and we want to split the people into as many zero-sum groups as possible.

We find the best split with a table over subsets, stored as bitmasks:

1. Let `sums[mask]` be the total balance of the people in `mask`.
2. Let `best[mask]` be the largest number of zero-sum prefixes over all orders of the people in `mask`.
3. Try each person $i$ in `mask` as the last one in the order. Then `best[mask]` is the largest `best[mask without i]`, plus 1 when `sums[mask]` is zero.
4. The answer is $n - \text{best[all]}$.

Orders and groups count the same thing for a zero-sum set. If we list the groups one after another, each group end is a zero-sum prefix. In the other direction, the people between two neighboring zero-sum prefixes form a zero-sum group.

Here is example 4. The balances are $+5, +4, -3, -2, -4$. The best split is $\{+5,-3,-2\}$ and $\{+4,-4\}$, so the answer is $5-2=3$.

**Why it is optimal:** We need to show that no plan uses fewer than $n-g_{\max}$ transfers.

1. Take any valid plan and draw one edge between payer and payee for each transfer.
2. Money never leaves a connected component of this graph, so the original balances in each component add up to zero.
3. A connected component with $v$ people needs at least $v-1$ edges. People with a zero balance who act as go-betweens only increase $v$.
4. Let $c$ be the number of components that hold at least one unsettled person. Summing over them gives at least $n-c$ transfers.
5. These components split the unsettled people into $c$ zero-sum groups, so $c \le g_{\max}$. The plan therefore has at least $n-g_{\max}$ transfers.

The construction above reaches $n-g_{\max}$, so this number is the exact minimum. The proof covers the answer. It does not show that the running time is the best possible.

**Complexity:** Let $m$ be the number of entries and $n$ the number of unsettled people. The balances take $O(m)$ time. The table takes $O(n 2^n)$ time and $O(2^n)$ space. For $n=16$, there are 65,536 subsets and about half a million inner steps.

**Variants:**

- **Return the transfers:** `settlement_plan` walks back through the table from the full set. At each step it removes a person whose removal explains the stored value. The people removed between two zero-sum subsets form one group, and each group is settled by walking through its debtors and creditors. The walk back adds $O(n^2)$ time.
- **Large group:** `quick_settlement` keeps one list of debtors and one of creditors. It matches the two front people, pays the smaller of the two amounts, and moves past whoever reaches zero. It takes $O(m+n)$ time and uses at most $n-1$ transfers when $n>0$.

**Follow-ups:**

1. **Can the exact answer be found in polynomial time?** No polynomial method is known, because the problem is NP-hard. The proof is a reduction from Partition. Take positive integers $a_1,\dots,a_k$ with even total $S$, and create $k$ people who are owed those amounts and two people who each owe $S/2$. Every zero-sum group needs at least one debtor, so there are at most two groups. Two groups exist exactly when the numbers split into two halves of equal sum. The minimum is $n-2$ in that case and $n-1$ otherwise, so a fast solver would also solve Partition.
2. **How far from the best answer can the large-group method be?** It uses less than twice the best count. One transfer changes only two balances, so any plan needs at least $n/2$ transfers. The method uses at most $n-1$, which is below $2 \cdot n/2$. One idea is to pair exact opposites first with a hash map. Pairing them never raises the smallest number of transfers that the whole settlement needs. If $a$ and $-a$ sit in different groups of a best split, we can make them their own group and merge what is left of the two groups, and the number of groups stays the same. If they sit in one group, splitting them off cannot lower the number. The pairing can still lengthen the answer of the front-matching method. Take the balances $-2,-3,+5,+7,+5,-6,-1,-5$ in that order. The method alone uses 5 transfers, and pairing the first $+5$ with $-5$ before it runs leads to 6.
3. **What changes if the goal is to move the least total money?** That version is easy. Each person who owes money must pay out at least their debt, so the total is at least the sum of all debts. Any plan in which only debtors pay and only creditors receive meets this bound. Both of my plan functions have this property, so the shortest plan here also moves the least money.
4. **What changes if two people may pay each other only when they already share an entry?** The groups must now also be connected in the graph of shared entries. People with a zero balance matter again, because they can pass money along. Let $V$ be everyone in the graph. The answer is $|V|$ minus the largest number of connected zero-sum groups that cover $V$, and a settled person may form a group alone. A subset table can check this by trying every connected zero-sum group that holds the lowest remaining person, which takes $O(3^{|V|})$ time after the connected subsets are marked.
5. **New entries arrive all day. What do you store, and when do you compute the settlement?** I would keep the entries in an append-only log and update two balances per entry, which is $O(1)$. I would compute the settlement only when someone asks for it. Each entry needs a unique ID so that a retry does not count twice. The settlement transfers go into the same log once they are paid.
6. **How do you handle cents and several currencies?** I would store integer minor units, such as cents, because binary floating point can leave a tiny balance that never reaches zero. Each currency gets its own set of balances and its own settlement. If the group wants one currency, convert at one agreed rate and assign the rounding remainder to a named person so that the balances still add up to zero.

**Pitfalls:**

- Matching the largest creditor with the largest debtor looks natural and can fail. On $+5,+4,-4,-3,-2$ it pays 4 first and ends with four transfers, but the best answer is 3.
- People with a zero balance must be dropped. The table would otherwise still be right, but it doubles in size for each one.
- The exponential part depends on unsettled people. The number of entries only affects the first pass.
- In the walk back, the test must include the extra 1 for a zero-sum subset. Without it, no person matches at a zero-sum subset, and the loop never ends.
- In the backtracking version, trying only the first partner gives a valid plan that may be too long.
- The sign convention needs one sentence out loud. A debtor has a negative balance and is the payer in the new transfers.

**How to say it in the interview:**

1. "I will first reduce the entries to one balance per person, because only the balances matter. They add up to zero."
2. "A simple search settles the first person against each possible partner. It is factorial in the number of unsettled people."
3. "A zero-sum group of $k$ people needs $k-1$ transfers, so each extra group saves one. I want the most zero-sum groups."
4. "Any plan forms a graph, and each connected part is a zero-sum group with at least $k-1$ edges. That proves the count is a true minimum."
5. "I will fill a table over subsets, where the last person added closes a group when the subset sums to zero. That is $O(n 2^n)$ time and $O(2^n)$ space."
6. "I will trace example 4 by hand. For a large group I would switch to the linear method, which stays below twice the best count."
