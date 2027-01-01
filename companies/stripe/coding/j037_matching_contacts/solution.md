# j037 solution: Matching contacts by email domain and preference

The source confirms the three parts and the use of standard input, but it gives no formats and no example. The detailed rules come from the Assumptions list in question.md. In the real screen, ask the clarifying questions first, because the actual prompt may choose differently.

**Clarifying questions:**

- Does a fitting domain mean an equal domain, or does a subdomain also count? I use equality, and Variant C handles subdomains.
- Do preferences remove contacts, order them, or do both? The task says both, and I use one ordered list for the two jobs.
- What breaks a tie? I keep input order.
- Can a person appear in the contact list? I leave out the person's own address.
- Should a person with no match appear in the output? I print a line with the id alone.
- What does a wildcard stand for, and where may it appear? I use `*` for any run of characters, in a preferred value only.
- What should malformed rows do? I raise `ValueError`. A production import might skip and count them.

**Brute force:** Compare every person with every contact, check the domain and the preferences, and sort what is left. With $P$ people and $C$ contacts, this makes $P \cdot C$ domain comparisons, even when almost no pair matches.

**Optimal approach:** Contacts with a different domain can never matter to a person, so the program should not look at them.

1. Read the whole text, take the two counts, and split the lines into person rows and contact rows.
2. Parse each row once into a small record. Take the domain after the last `@` and lowercase it there, so that later code never thinks about case.
3. Put the contacts into a dictionary from domain to a list of contacts. Appending keeps input order.
4. For each person, read one list from the dictionary and skip the person's own address. This finishes Part 1.
5. Build a tuple of positions for each contact, with one number per preference item. The number is the index of the first listed value that fits. If no value fits, the contact is filtered out.
6. Sort by that tuple. Python compares tuples from left to right, which is exactly the rule that the first item matters most. Input order is the next sort component, so ties are settled. This finishes Part 2.
7. All comparisons of a listed value with a contact value go through `matches(rule, value)`. Part 3 changes only that function, and the filter and the sort stay as they are.

The key insight is that one tuple does both jobs. Failing to build it is the filter, and comparing it is the ranking.

In Part 2, for ana, c6 gets $(0, 0)$, c2 gets $(0, 1)$ and c1 gets $(1, 0)$. The sorted order is c6, c2, c1.

**How a wildcard rule is checked:** Split the rule at each `*`. The value must start with the first piece and end with the last piece, and these two may not overlap. Then look for each middle piece from left to right, and take the leftmost place each time. The leftmost place leaves the most room for the later pieces, so this greedy choice never misses a match.

**Why it is optimal:** Let $M$ be the number of domain matches over all people. Part 1 must read all $P + C$ rows, because any unread row could change the answer. It must also write $M$ ids. The method takes expected $O(P + C + M)$ time when rows have bounded length, so it meets that bound up to a constant factor.

Part 2 is not the fastest possible method, and I choose it for its shape. It tries the listed values one by one, which costs up to $V$ comparisons for an item with $V$ values. With exact values only, a dictionary from value to its first position would replace that loop by one lookup. I keep the loop because Part 3 needs it for the patterns, and because $V$ is small in a list that a person typed. If the lists are long, keep the dictionary for the exact values and loop only over the patterns.

**Complexity:** Let $L$ be the total input length in characters, $T$ the largest number of preference items, $V$ the largest number of values in one item, and $m_p$ the number of domain matches of person $p$, so $M = \sum_p m_p$. Values have bounded length, so one call of `matches` takes constant time.

| Part | Expected time | Extra space besides the output |
|---|---|---|
| 1 | $O(L + M)$ | $O(L)$ |
| 2, filter only | $O(L + M T V)$ | $O(L + T \max_p m_p)$ |
| 2 and 3 | $O(L + M T V + \sum_p T\, m_p \log (m_p + 1))$ | $O(L + T \max_p m_p)$ |

A person with an empty list still costs constant time, which $L$ covers. Hashing makes the time an expected value.

**Variants:**

- **Variant A, short list:** `heapq.nsmallest` selects the first `limit` items. With $k$ as the limit, the selection takes $O(T\, m_p \log (k + 1))$ time for one person after the keys are built. The input position is part of each item, so ties agree with the full sort.
- **Variant B, shared mail providers:** Drop the contacts on blocked domains before grouping. A person on a blocked domain then finds nothing, and no second check is needed.
- **Variant C, subdomains:** File each contact under every suffix of its domain that starts at a label. The address `jon@eu.acme.test` goes under `eu.acme.test`, `acme.test` and `test`. Each person still reads one list. Cutting at the dots keeps `notacme.test` away from `acme.test`. The cost is one extra entry for each label. Real domain names have at most 253 characters, so this stays small. A person whose domain is a shared suffix, such as `co.uk`, would match too much, so real code needs the public suffix list.
- **Variant D, optional items:** An optional item gives a missing value the position after the last listed one. The contact stays and ranks last at that item.

**Follow-ups:**

1. **One huge domain:** With 50,000 people and 50,000 contacts on one domain, there are $2.5 \times 10^9$ pairs. Grouping does not help, because every pair matches in Part 1 and the output itself has that size. I would first ask whether anybody needs the full lists, and return a short list per person. Next, I would index contacts by domain, field and value, and start from the smallest list that satisfies a required item. People with identical preferences can share one ranked list, and the program removes each person's own address when it reads the list.
2. **Live changes:** Keep the domain index in a store, and update one group when a contact changes. Compute the ranking when the page is read, because one group is usually small. For large groups, cache the ranked list with a version number per domain. A contact change raises the version, and a preference change drops only that person's entry. In a database, this is an index on `(domain, contact_id)` with the domain saved as its own lowercase column.
3. **Files larger than memory:** Partition both files by a hash of the domain, so that each person and all of the matching contacts land in the same partition. Then run the same code on each partition. A very large domain can still overflow, so split its people into batches and scan its contacts once for each batch. Carry the original row number, because partitions lose the global input order.
4. **Weighted score:** A weighted sum lets several weak items beat one strong item, while my order never does. A sum also needs a rule for how much each position is worth. The change in code is small, because the tuple becomes one number. I would compute it with integers so that ties stay exact, and I would show the parts of the score so that a user can see the reason for a rank.
5. **Long prompt:** I read the input format, the output format and one example first, and then I read the rules. I write down every rule as a comment, mark the unclear ones, and ask about them together. I write the reading code and Part 1 and run them before I read deeply into Part 2. My first tests are the given example, a person with no match, a full tie and a mixed-case domain.
6. **Wildcard in the domain:** The dictionary lookup needs an exact key, so a pattern cannot use it directly. For the form `*.acme.test`, the suffix index of Variant C answers it with one lookup, and I remove the contacts on `acme.test` itself. For a star in any other place, I would test the pattern against each distinct domain with `matches` and join the groups that fit. There are usually far fewer domains than contacts.

**Pitfalls:**

- Comparing domains with `endswith` makes `notacme.test` match `acme.test`.
- Forgetting to lowercase the domain drops c2 in the example.
- Splitting at the first `@` gives the wrong domain for a name that contains one.
- Leaving a person with no match out of the result loses a line that the caller expects.
- Breaking ties by id puts `c10` before `c9`, because strings compare character by character.
- Sorting by a sum of positions is a different rule. It would let a good city outweigh a better role.
- Letting the rule `a*a` accept the single letter `a` uses one character twice. The length check prevents that.
- Turning a rule into a regular expression without escaping makes a dot match any character. Python's `fnmatch` also gives a meaning to `?` and `[`.
- Treating `city=*` as "no preference" accepts contacts without a city. In this reading, the field must still be present.

**How to say it in the interview:**

1. "Let me restate this. I match on the email domain, then I filter and sort by the person's preferences, and the last part adds wildcards to those preferences."
2. "I will write the reading code first and print what I parsed, because every later step depends on it."
3. "Checking all pairs is $P$ times $C$, so I will group the contacts by domain and read one group per person."
4. "For each contact I build a tuple of positions in the person's lists. If I cannot build it, the contact is filtered out. Otherwise the tuple is the sort key."
5. "One small function compares a listed value with a contact value. For wildcards I will change only that function."
6. "I will run Part 1 on the example now, before I add preferences, and then test a tie and a mixed-case domain."
7. "The time follows the size of the input plus the matches, with a sort for each person. If one domain is huge, I would return a short list and index by preference value."
