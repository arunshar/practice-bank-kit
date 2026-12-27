# j035 solution: Six degrees of collusion: fraud ring size and block decision

Only a short, cut-off summary of this question was available. The solution below follows the choices in the Assumptions list of `question.md`. The real assessment may use another string format or another rule for trusted users, so read its statement first.

**Clarifying questions:**

1. What are the fields of a transaction string, and which of them are identifiers? I assume five fields, with email, device and card as identifiers.
2. Do two empty identifiers match? I assume no.
3. Can an email match a device with the same text? I assume no.
4. Are links transitive with no limit on length? I assume yes. The title mentions six degrees, so I would confirm that there is no cap.
5. Are trusted users left out of the average only, or do they also stop linking others? I assume the average only.
6. Does an average equal to the threshold block the ring? I assume yes.
7. What happens when every member is trusted? I assume the ring is not blocked.
8. Does the score belong to a user or to a transaction? I assume a user.

An online assessment has no interviewer to ask. There I look for each answer in the statement and in the sample cases, and I write the rest down as comments.

**Brute force:** Let $n$ be the number of transactions. Compare every pair of transactions and record a link when they share an identifier. Then start with the target alone, and keep adding linked users until nothing changes. The comparison costs $O(n^2)$ time, and the links can take $O(n^2)$ space. The test file uses this method as its reference answer.

**Optimal approach:** The key insight is that we never need all of the links. Suppose 1,000 users share one device. There are 499,500 pairs among them, but it is enough to join each user to the first user who had that device. Everyone still ends up in the same ring, because rings follow chains of links.

1. Parse each string into a user and a list of (kind, text) identifiers. Skip the empty ones. The kind in the key keeps an email apart from a device with the same text.
2. Keep a dictionary from each identifier to the first user who had it. Keep a union-find structure over users, which stores disjoint groups and can merge two of them quickly.
3. For each identifier in a transaction, merge the current user with the first user of that identifier.
4. For Part 2, return the size stored at the root of the target.
5. For Part 3, collect the users who have the same root as the target, and drop the trusted ones. Compare `sum(scores) >= threshold * count`. This avoids division, so there is no rounding, and an empty list needs one explicit check.

Part 1 is simpler. It collects all identifiers of the target in one pass. A second pass collects every user who has one of them.

Step 3 is correct for two reasons. Each merge joins two users who share an identifier, so it never joins two different rings. Any two users who share an identifier are both merged with its first user, so they always end in the same group.

**Why it is optimal:** Any correct algorithm must read every transaction on some inputs. Take an input where all users are separate, and suppose an algorithm skips one string that belongs to another user. That string could hold the target's device, and then the ring would have one more member. The algorithm would give the same answer in both cases, so it would be wrong in one of them. This shows that $\Omega(n)$ time is needed. The solution takes $O(n\,\alpha(n))$ expected time, where $\alpha$ is the inverse Ackermann function. Its value is at most 4 for any input size that fits in a computer. A breadth-first search over users and identifiers reaches $O(n)$ expected time, so it meets the bound exactly.

**Complexity:** Each transaction has at most three identifiers, and I treat the length of a string as a constant. The symbol $u$ is the number of users. The table leaves out the validation of `risk_scores` and `trusted`, which reads each of their entries once. That adds time and space in proportion to their sizes, and `RingTracker` pays it only when it is created.

| Function | Time | Space |
|---|---|---|
| `direct_links` | $O(n + r \log r)$ expected, for $r$ results | $O(n)$ |
| `ring_size`, `should_block` | $O(n\,\alpha(n))$ expected | $O(n)$ |
| `ring_size_without_trusted`, `should_block_by_transactions` | $O(n\,\alpha(n))$ expected | $O(n)$ |
| `ring_size_within` | $O(n)$ expected | $O(n)$ |
| `rings_to_block` | $O(n\,\alpha(n) + u \log u)$ expected | $O(n)$ |
| `RingTracker.add` and both queries | $O(\alpha(n))$ amortized expected | $O(n)$ in total |

**Variants:**

1. **Trusted users do not link others:** I drop the transactions of trusted users and then build the rings as before. An identifier that a trusted user shares with two untrusted users still links those two. They share it with each other, so the trusted user is not needed for that link.
2. **Risk score on each transaction:** The rings are built in the same way. The average then runs over transactions, so the loop goes over rows and not over users. A user with three transactions counts three times.
3. **Limited degrees:** Union-find does not store distances, so this variant needs a breadth-first search from the target. One round goes from users to their identifiers and then to the other users of those identifiers. I remove an identifier after its first visit, because that visit has already found all of its users. Each user and identifier pair is therefore read once, even when thousands of users share one device.
4. **Every ring to block:** I sort the users once and append each one to the list of its root. Each list comes out sorted, and the rings come out in order of their first member.
5. **Transactions arrive over time:** The root of each ring also stores the total score and the number of untrusted members. A merge adds the two totals and the two counts. All checks run before the first change, so a rejected transaction leaves the tracker as it was.

**Follow-ups:**

1. **Public devices:** One shared device must not put thousands of honest users in one ring. I would count the distinct users of each identifier and ignore an identifier above a limit, or give it a low weight. I would choose the limit per kind, because a shared card is stronger evidence than a shared device. I would also report the largest ring as a health metric, because a sudden jump usually means that a bad identifier got in, such as the text `unknown`.
2. **Trusted users as bridges:** The answer depends on what trust means. If a trusted user is a verified large business, its device may be public, and the link says little. Then I would use Variant 1. If trust means only that the user has a good history, the account could have been taken over, and the link is still useful. In both cases I would not block a trusted member automatically. I would send that account to manual review.
3. **The average:** The average is easy to explain, but a ring can lower it by adding new accounts with low scores. A ring with two users at 95 and eight at 10 has an average of 27. I would add other signals, such as the highest score, the number of members above a limit, and the total amount of money at risk. I would then compare the rules on past cases with known labels, and look at precision and recall together.
4. **Removal:** Union-find cannot undo a merge in general. For links that expire, I would keep the raw transactions and rebuild the rings on a schedule over a recent time window. For a single deletion, I can rebuild only the ring that holds it. A fully dynamic connectivity structure exists, but I would use it only if measurements showed that rebuilding is too slow.
5. **Many machines:** I would treat users and identifiers as nodes and run connected components as a batch job. In each round, every node takes the smallest label among its neighbors, and the job stops when nothing changes. Plain label passing needs about as many rounds as the longest chain, so I would use a version that also shortcuts label chains. A streaming layer can add the merges that happened since the last batch run.
6. **Explaining a block:** I would show the shortest chain from the user to a high-risk member, with the shared identifier on each step. A breadth-first search that stores the previous step gives this chain. I would mask the card and email values. I would also save the scores, the trusted list and the threshold that were used at decision time.
7. **Testing:** I would run each part on a tiny ring that I can check by hand. Then I would test an empty identifier, one user who joins two groups through two transactions, an average exactly on the threshold, and a ring with only trusted users. A hidden test does not show its expected output, so these cases must come from me. If time allows, I would compare against the brute force on small random inputs.

**Pitfalls:**

- Two empty identifiers must not match. Without that check, most users can fall into one large ring.
- Identifiers of different kinds need different keys, or an email can match a device.
- A user can have several transactions. A solution that counts transactions gives the wrong ring size and the wrong average.
- Counting a user's direct links is not the ring size. The ring needs chains.
- A trusted user must stay in the ring size and must still link others under the base rule. Removing trusted users before the merge changes the ring.
- Division by zero happens when all members are trusted.
- A rounded or integer-divided average can block a ring that is just below the threshold.
- A recursive search or a recursive `find` can hit Python's default recursion limit of 1000 on a long chain. The code here uses loops.

**How to say it in the interview:**

1. "I will treat users as nodes. Two users are linked when they share an email, a device or a card, and a ring is everyone I can reach through links."
2. "Before I code, I want to confirm three rules. Empty identifiers never match, trusted users are left out of the average only, and a tie with the threshold blocks the ring."
3. "Comparing all pairs is quadratic. Links are transitive, so I only join each user to the first user of each identifier, with union-find."
4. "I will write the parser first and test it alone. Then the ring size is one lookup at the root."
5. "For the decision, I sum the scores of the untrusted members and compare the sum with the threshold times the count. That avoids rounding, and I handle an all-trusted ring separately."
6. "The total cost is close to linear. In production I would worry most about public devices that join honest users, so I would limit very common identifiers."
