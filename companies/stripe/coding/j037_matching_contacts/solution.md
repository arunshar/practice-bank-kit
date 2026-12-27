# j037 solution: Matching contacts by email domain and preference

Only a two-sentence summary of this question was available, so the rules come from the Assumptions list in question.md. In the real screen, ask the clarifying questions first, because the actual prompt may choose differently.

**Clarifying questions:**

- Does a fitting domain mean an equal domain, or does a subdomain also count? I use equality, and Variant C handles subdomains.
- Do preferences remove contacts, order them, or do both? I use one ordered list that does both.
- What breaks a tie? I keep input order.
- Can a person appear in the contact list? I leave out the person's own address.
- Should a person with no match appear in the output? I return an empty list.
- What should malformed rows do? I raise `ValueError`. A production import might skip and count them.

**Brute force:** Compare every person with every contact, check the domain and the preferences, and sort what is left. With $P$ people and $C$ contacts, this makes $P \cdot C$ domain comparisons, even when almost no pair matches.

**Optimal approach:** Contacts with a different domain can never matter to a person, so the program should not look at them.

1. Parse each row once into a small record. Lowercase the domain there, so that later code never thinks about case.
2. Put the contacts into a dictionary from domain to a list of contacts. Appending keeps input order.
3. For each person, read one list from the dictionary and skip the person's own address. This finishes Part 1.
4. Turn each preference item into a dictionary from value to its position. For the item `role=engineer|manager`, engineer has position 0 and manager has position 1.
5. Build a tuple of positions for each contact, with one number per item. If a value is missing from an item, the contact is filtered out. This finishes Part 2.
6. Sort by that tuple. Python compares tuples from left to right, which is exactly the rule that the first item matters most. Input order is the last sort component, so ties are settled. This finishes Part 3.

The key insight is that one tuple does both jobs. Failing to build it is the filter, and comparing it is the ranking.

For ana, c6 gets $(0, 0)$, c2 gets $(0, 1)$ and c1 gets $(1, 0)$. The sorted order is c6, c2, c1.

**Why it is optimal:** Let $M$ be the number of domain matches over all people. Part 1 must read all $P + C$ rows, because any unread row could change the answer. It must also write $M$ ids. The method takes expected $O(P + C + M)$ time when rows have bounded length, so it meets that bound up to a constant factor. For Part 3, sorting by comparisons needs $\Omega(m \log m)$ comparisons in the worst case for one person with $m$ accepted contacts whose keys can come in any order. The code matches that bound for a fixed number of items. That bound covers only methods that compare keys. The positions are small whole numbers, so a stable counting sort can order the contacts one item at a time, from the last item to the first. With at most $V$ values in one item, it takes $O(T (m + V))$ time. I keep the built-in sort because it is shorter and fast enough.

**Complexity:** Let $L$ be the total input length in characters, $T$ the largest number of preference items, and $m_p$ the number of domain matches of person $p$, so $M = \sum_p m_p$.

| Part | Expected time | Extra space besides the output |
|---|---|---|
| 1 | $O(L + M)$ | $O(L)$ |
| 2 | $O(L + M T)$ | $O(L + T \max_p m_p)$ |
| 3 | $O(L + M T + \sum_p T\, m_p \log m_p)$ | $O(L + T \max_p m_p)$ |

A person with an empty list still costs constant time, which $L$ covers. Hashing makes the time an expected value.

**Variants:**

- **Variant A, short list:** `heapq.nsmallest` keeps only `limit` items at a time. With $k$ as the limit, the selection takes $O(T\, m_p \log k)$ time for one person. The input position is part of each item, so ties agree with the full sort.
- **Variant B, shared mail providers:** Drop the contacts on blocked domains before grouping. A person on a blocked domain then finds nothing, and no second check is needed.
- **Variant C, subdomains:** File each contact under every suffix of its domain that starts at a label. The address `jon@eu.acme.test` goes under `eu.acme.test`, `acme.test` and `test`. Each person still reads one list. Cutting at the dots keeps `notacme.test` away from `acme.test`. The cost is one extra entry for each label. Real domain names have at most 253 characters, so this stays small. A person whose domain is a shared suffix, such as `co.uk`, would match too much, so real code needs the public suffix list.
- **Variant D, optional items:** An optional item gives a missing value the position after the last listed one. The contact stays and ranks last at that item.

**Follow-ups:**

1. **One huge domain:** With 50,000 people and 50,000 contacts on one domain, there are $2.5 \times 10^9$ pairs. Grouping does not help, because every pair matches in Part 1 and the output itself has that size. I would first ask whether anybody needs the full lists, and return a short list per person. Next, I would index contacts by domain, field and value, and start from the smallest list that satisfies a required item. People with identical preferences can share one ranked list, and the program removes each person's own address when it reads the list.
2. **Live changes:** Keep the domain index in a store, and update one group when a contact changes. Compute the ranking when the page is read, because one group is usually small. For large groups, cache the ranked list with a version number per domain. A contact change raises the version, and a preference change drops only that person's entry. In a database, this is an index on `(domain, contact_id)` with the domain saved as its own lowercase column.
3. **Files larger than memory:** Partition both files by a hash of the domain, so that each person and all of the matching contacts land in the same partition. Then run the same code on each partition. A very large domain can still overflow, so split its people into batches and scan its contacts once for each batch. Carry the original row number, because partitions lose the global input order.
4. **Weighted score:** A weighted sum lets several weak items beat one strong item, while my order never does. A sum also needs a rule for how much each position is worth. The change in code is small, because the tuple becomes one number. I would compute it with integers so that ties stay exact, and I would show the parts of the score so that a user can see the reason for a rank.
5. **Long prompt:** I read the signature, the output format and one example first, and then I read the rules. I write down every rule as a comment, mark the unclear ones, and ask about them together. I finish Part 1 and run it before I read deeply into Part 2. My first tests are the given example, a person with no match, a full tie and a mixed-case domain.

**Pitfalls:**

- Comparing domains with `endswith` makes `notacme.test` match `acme.test`.
- Forgetting to lowercase the domain drops c2 in the example.
- Leaving a person with no match out of the result loses a key that the caller expects.
- Breaking ties by id puts `c10` before `c9`, because strings compare character by character.
- Using `list.index` for each comparison rescans the values, and it raises an error on a missing value.
- Sorting by a sum of positions is a different rule. It would let a good city outweigh a better role.
- Giving a missing optional value a place equal to the number of distinct values fails when the list repeats a value. The code uses the largest position plus one.

**How to say it in the interview:**

1. "Let me restate this. I match on the email domain, then I filter by the person's preferences, and then I rank by the same preferences."
2. "Before I code, I want to settle three rules, which are subdomains, ties, and people with no match."
3. "Checking all pairs is $P$ times $C$, so I will group the contacts by domain and read one group per person."
4. "For each contact I build a tuple of positions in the person's lists. If I cannot build it, the contact is filtered out. Otherwise the tuple is the sort key."
5. "I will run Part 1 on the example now, before I add preferences, and then test a tie and a mixed-case domain."
6. "The time follows the size of the input plus the matches, with a sort for each person. If one domain is huge, I would return a short list and index by preference value."
