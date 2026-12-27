# Solution i002: Splitwise: settle group balances

The source's approach panel was closed. Its visible hints say to compute net balances first and then pair people with heaps. The answers below are mine, and they agree with those hints.

**Clarifying questions:**

- Can the payer also be a payee? The source says yes.
- Do you want any valid list or the shortest one? The source says that any valid list is fine for the base question.
- What happens when a bill does not divide evenly? I use integer cents and give the spare cents to the first payees in the list.
- May two people pay each other when they never shared a bill? I assume yes.
- Can a name appear twice in `payees`? I assume no, and I raise an error.

**Brute force:** Keep every debt as its own payback. For each bill, each payee other than the payer pays their share back to the payer. This is valid, but it ignores debts that cancel. With $B$ bills and at most $P$ payees per bill, it takes $O(BP)$ time and can return $O(BP)$ paybacks. Example 1 would give four paybacks, including 1000 from Charlie to Alice and 1000 from Alice to Charlie.

**Optimal approach:** The key insight is that only each person's net balance matters. Who shared which bill stops mattering after the balances are known.

1. For each bill, add the full amount to the payer and subtract each payee's share. The payer needs no special case, because both changes apply when the payer is also a payee.
2. The balances add up to zero, because each bill adds and subtracts the same total.
3. Put people with negative balances in a debtor list and people with positive balances in a creditor list.
4. Take the front debtor and the front creditor. The debtor pays the smaller of the two remaining amounts. Move past whoever reaches zero, and repeat.

Example 1 gives Alice +2000, Bob -1000, Charlie 0 and Daisy -1000. Bob pays Alice 1000, and Daisy pays Alice 1000.

Two heaps, ordered by largest amount, also work and cost $O(n \log n)$ for $n$ unsettled people. The order does not affect correctness, so plain lists are enough. The heap version often gives a short list, but it does not guarantee the shortest one.

**Why it is optimal:** Two facts show that the method is correct and that its time cannot be improved by more than a constant factor.

- **Correctness:** The total debt and the total credit start equal, and each payback lowers both by the same amount. The two lists therefore run out together, and everyone ends at zero.
- **Length:** Each payback brings at least one person to zero, and the last one brings two. For $n > 0$ unsettled people, the list has at most $n-1$ paybacks.
- **Time:** Every payer, amount and payee can change the answer, so any correct method must read the whole input. The method does linear work, counting each hash map operation as $O(1)$ on average. It matches that lower bound.

This argument covers the base question only. The shortest list needs the method in follow-up 1.

**Complexity:** Let $L$ be the total number of names in the input. The time is $O(L)$ on average. The space is $O(U)$ for $U$ different people, and this includes the output.

**Variants:**

- **Stateful class:** `ExpenseGroup` stores only the balances. `record` takes $O(p)$ time for $p$ payees, and `settle` takes $O(U)$ time. The contract has three invariants. The balances always add up to zero, a failed `record` changes nothing, and `settle` only proposes paybacks. A payback that really happened goes through `record`, because it has the same shape as a bill. The first three boundary tests I would write are an empty group, a payer who is also a payee, and a partial payback.

**Follow-ups:**

1. **Use the smallest number of paybacks:** A group of $k$ people whose balances add up to zero can settle itself with at most $k-1$ paybacks. If we split the $n$ unsettled people into $g$ zero-sum groups, the total is at most $n-g$. We therefore want the largest possible $g$.
   - **Method:** `settle_minimum` uses a table over subsets, stored as bitmasks. `best[mask]` is the largest number of zero-sum prefixes over all orders of the people in `mask`. Try each person as the last one in the order, take the best remaining value, and add 1 when the subset sums to zero. A walk back through the table recovers the groups, and the base method settles each group.
   - **Proof:** Draw an edge for each payback in any valid plan. Money never leaves a connected component, so the starting balances in each component add up to zero. A component with $v$ people has at least $v-1$ edges. If $c$ components contain unsettled people, the plan has at least $n-c$ paybacks. Those components split the unsettled people into $c$ zero-sum groups, so $c \le g_{\max}$. The minimum is exactly $n-g_{\max}$.
   - **Cost:** The table takes $O(n 2^n)$ time and $O(2^n)$ space, where $n$ counts only unsettled people. For $n=16$, this is about half a million inner steps.
2. **Why it is hard for a large group:** The problem is NP-hard, by a reduction from Partition. Take positive integers $a_1,\dots,a_k$ with an even total $S$. Create $k$ people who are owed those amounts and two people who each owe $S/2$. Every zero-sum group needs a debtor, so at most two groups exist. Two groups exist exactly when the integers split into two halves with equal sums. A fast exact solver would therefore solve Partition, and no polynomial method is known for that.
3. **Is one central person the best plan?** No. If the central person is one of the $n$ unsettled people, the plan is valid and uses $n-1$ paybacks, but a shorter plan can exist. Suppose Ben owes Ann 5 and Dee owes Cal 8. The central plan needs three paybacks, and two direct ones are enough. The claim says that each unsettled person must appear in at least one payback, which is true. However, one payback covers two people, so this only proves a lower bound of $n/2$.
4. **How far can the base answer be from the shortest one?** It uses less than twice the smallest number. Any plan needs at least $n/2$ paybacks, and the base method uses at most $n-1$.
5. **Unequal shares or several currencies:** For unequal shares, let each payee carry an integer weight. Give each person the rounded-down share, and then hand out the spare cents in list order. The settlement step does not change. For several currencies, keep one set of balances per currency and settle each one separately. If the group wants one currency, convert each bill at a rate that everyone agreed on before the split.
6. **Bills arrive all day with retries:** Keep an append-only log of bills and paybacks, each with a unique ID. Skip an ID that was already applied, so a retry does not count twice. Update the balances in the same database transaction as the log entry. Compute the settlement only when someone asks for it. A deleted bill becomes a reversing entry, which must repeat the original rounding.
7. **Testing a function with many correct answers:** Check properties and avoid comparing against one fixed list. Every payback must have a positive amount, two different people and one payee. After the paybacks are applied to independently computed balances, everyone must be at zero. For the shortest version, also compare the length with a brute-force search on small random groups.

**Pitfalls:**

- Skipping the payer's own share is the most common mistake. In example 2, Ann ends at +60. The values 0 and +90 are both wrong.
- Floating-point shares can leave a tiny balance that never reaches exactly zero. Integer cents avoid this.
- Dropping the remainder of an uneven split breaks the zero-sum rule, and one list then runs out early.
- The sign convention needs one clear sentence. A person with a negative balance is the payer of a payback.
- Always matching the largest debtor with the largest creditor does not give the shortest list. On $+5,+4,-4,-3,-2$ it uses four paybacks, and three are enough.
- A bare string passed as `payees` would be read as one-letter names, so the code rejects it.

**Time plan:** The source suggests about 5 minutes for the net balances and about 10 minutes for the pairing. Get the base version working before you talk about the shortest list. The source also says that a short explanation of why the shortest list is NP-hard is enough. People who met the question for the first time found it hard to finish, even with hints.

**How to say it in the interview:**

1. "I will confirm three rules first: the payer can share the bill, any valid list is fine, and amounts are integer cents with a fixed rounding rule."
2. "Only net balances matter. I add the full amount to the payer and subtract each share, and the balances add up to zero."
3. "I will check the payer-in-payees case by hand. A 90 bill split three ways leaves the payer at +60."
4. "Then I walk through debtors and creditors and pay the smaller amount each time. Each payback clears at least one person, so I need at most $n-1$."
5. "This is linear time. I will trace the Alice example and then test empty input, an uneven split and a group that is already even."
6. "The shortest list is NP-hard by a reduction from Partition. For a small group I can use a subset table in $O(n 2^n)$ time, and I am happy to write it if we have time."
