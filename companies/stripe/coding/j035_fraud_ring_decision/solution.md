# j035 solution: Six degrees of collusion: fraud ring size and block decision

**Clarifying questions:**

1. Does Task 1 follow chains? No. The statement says that one user connects her devices, but the function asks for one step only. Chains start in Task 2.
2. Is a tie with 75 a block? No. The average must be strictly greater.
3. Do trusted users disappear from the ring? No. A score of 0 removes a user from the average only.
4. What is the answer for a target that is not in the log? The size is 0 and the decision is `"false"`. I return an empty list in Task 1.
5. Is the result a boolean? No. Task 3 returns the text `"true"` or `"false"`.
6. Can an identifier be empty, and can a device match a card with the same text? I assume no for both.

An online assessment has no interviewer to ask. There I look for each answer in the statement and in the sample cases, and I write the rest down as comments.

**Brute force:** Let $n$ be the number of strings. Compare every pair of strings and record a link when they share an identifier. Then start with the target alone, and keep adding linked users until nothing changes. The comparison costs $O(n^2)$ time, and the links can take $O(n^2)$ space. The test file uses this method as its reference answer.

**Optimal approach:** The key insight is that we never need all of the links. Suppose 1,000 users share one device. There are 499,500 pairs among them, but it is enough to join each user to the first user who had that device. Everyone still ends up in the same ring, because rings follow chains of links.

1. Parse each string into a user, a list of (column, text) identifiers and a score. Skip the empty identifiers. The column in the key keeps a device apart from a card with the same text.
2. For Task 1, collect the devices of the target in one pass. A second pass collects every user who has one of them. Remove the target and sort.
3. For Task 2, keep a dictionary from each identifier to the first user who had it. Keep a union-find structure over users, which stores disjoint groups and can merge two of them quickly. For each identifier in a string, merge the current user with the first user of that identifier. Return the size stored at the root of the target.
4. For Task 3, build the same rings with every user, including the trusted ones. Keep one score per user in a dictionary, so repeated strings do not count twice. Collect the members of the target's ring and drop the scores of 0. Compare `total > 75 * count`.

The comparison in step 4 uses whole numbers, so there is no rounding at the boundary. It also covers a ring of trusted users without a special case, because `0 > 0` is false.

Step 3 is correct for two reasons. Each merge joins two users who share an identifier, so it never joins two different rings. Any two users who share an identifier are both merged with its first user, so they always end in the same group.

A breadth-first search also works, and it is a natural choice here because there is only one target. It needs maps from each identifier to its users and from each user to the identifiers. Mark every identifier as visited, or a device with many users is scanned again for each of them.

**Why it is optimal:** Any correct algorithm must read every string on some inputs. Take an input where all users are separate, and suppose an algorithm skips one string that belongs to another user. That string could hold the target's device, and then the ring would have one more member. The algorithm would give the same answer in both cases, so it would be wrong in one of them. This shows that $\Omega(n)$ time is needed. The solution takes $O(n\,\alpha(n))$ expected time, where $\alpha$ is the inverse Ackermann function. Its value is at most 4 for any input size that fits in a computer. A breadth-first search reaches $O(n)$ expected time, so it meets the bound exactly.

**Complexity:** Each string has at most two identifiers, and I treat the length of a string as a constant. The symbol $u$ is the number of users.

| Function | Time | Space |
|---|---|---|
| `find_direct_links` | $O(n + r \log r)$ expected, for $r$ results | $O(n)$ |
| `fraud_ring_size`, `should_block_ring` | $O(n\,\alpha(n))$ expected | $O(n)$ |
| `ring_size_without_trusted`, `should_block_by_rows` | $O(n\,\alpha(n))$ expected | $O(n)$ |
| `ring_size_within` | $O(n)$ expected | $O(n)$ |
| `rings_to_block` | $O(n\,\alpha(n) + u \log u)$ expected | $O(n)$ |
| `RingTracker.add` and both queries | $O(\alpha(n))$ amortized expected | $O(n)$ in total |
| `should_block_custom` with $s$ scores and $t$ trusted users | $O(n\,\alpha(n) + s + t)$ expected | $O(n + s + t)$ |

**Variants:**

1. **Trusted users do not connect others:** I drop the strings of trusted users and then build the rings as before. An identifier that a trusted user shares with two untrusted users still links those two. They share it with each other, so the trusted user is not needed for that link.
2. **Scores that differ between rows:** The rings are built in the same way. The average then runs over strings, so the loop goes over rows and not over users. A user with three strings counts three times.
3. **Limited degrees:** Union-find does not store distances, so this variant needs a breadth-first search from the target. One round goes from users to their identifiers and then to the other users of those identifiers. I remove an identifier after its first visit, because that visit has already found all of its users. Each user and identifier pair is therefore read once, even when thousands of users share one device.
4. **Every ring to block:** I sort the users once and append each one to the list of its root. Each list comes out sorted, and the rings come out in order of their first member.
5. **Strings arrive over time:** The root of each ring also stores the total score and the number of counted members. A merge adds the two totals and the two counts. All checks run before the first change, so a rejected string leaves the tracker as it was.
6. **A rule from the caller:** The ring does not change. The comparison becomes `total >= threshold * count`, and a ring with no counted user needs its own check, because `0 >= 0` is true.

**Follow-ups:**

1. **A third kind of identifier:** The parser takes the number of identifier columns, and the key of an identifier holds its column. Adding an IP address means one more column, and the code that builds rings stays the same. I would discuss whether an IP address is strong enough to link two accounts, because an office or a mobile network shares one address among many people.
2. **Public devices:** One shared device must not put thousands of honest users in one ring. I would count the distinct users of each identifier and ignore an identifier above a limit, or give it a low weight. I would choose the limit per kind, because a shared card is stronger evidence than a shared device. I would also report the largest ring as a health metric, because a sudden jump usually means that a bad identifier got in, such as the text `unknown`.
3. **Trusted users as bridges:** The statement keeps them as bridges, and the right answer depends on what trust means. If a trusted user is a verified large business, its device may be public, and the link says little. Then I would use Variant 1. If trust means only that the user has a good history, the account could have been taken over, and the link is still useful. In both cases I would not block a trusted member automatically. I would send that account to manual review.
4. **The average:** The average is easy to explain, but a ring can lower it by adding new accounts with low scores. A ring with two users at 95 and eight at 10 has an average of 27. I would add other signals, such as the highest score, the number of members above a limit, and the total amount of money at risk. I would then compare the rules on past cases with known labels, and look at precision and recall together.
5. **Removal:** Union-find cannot undo a merge in general. For links that expire, I would keep the raw strings and rebuild the rings on a schedule over a recent time window. For a single deletion, I can rebuild only the ring that holds it. A fully dynamic connectivity structure exists, but I would use it only if measurements showed that rebuilding is too slow.
6. **Many machines:** I would treat users and identifiers as nodes and run connected components as a batch job. In each round, every node takes the smallest label among its neighbors, and the job stops when nothing changes. Plain label passing needs about as many rounds as the longest chain, so I would use a version that also shortcuts label chains. A streaming layer can add the merges that happened since the last batch run.
7. **Explaining a block:** I would show the shortest chain from the user to a high-risk member, with the shared identifier on each step. A breadth-first search that stores the previous step gives this chain. I would mask the card values. I would also save the scores and the limit that were used at decision time.
8. **Testing:** I would run each task on a tiny ring that I can check by hand. Then I would test a score-0 user who connects two high-risk users, an average of exactly 75, a ring of trusted users, a missing target, and one user with several strings. A hidden test does not show its expected output, so these cases must come from me. If time allows, I would compare against the brute force on small random inputs.

**Pitfalls:**

- `>=` in the comparison with 75 blocks a ring that the statement does not block.
- Removing trusted users before the rings are built splits a ring at its bridge. Skip them only when you average.
- Leaving a 0 in the count lowers the average. In the source example, (90 + 0 + 80) / 3 is about 56.7, and the answer flips to `"false"`.
- Division by zero happens when every user is trusted.
- A user can have several strings. A solution that counts strings gives the wrong size and the wrong average.
- Returning Python's `True` fails a check that expects the text `"true"`.
- Looking up a missing target in a dictionary raises `KeyError`. The expected answers are 0 and `"false"`.
- Two empty identifiers must not match, or most users can fall into one large ring.
- Identifiers of different kinds need different keys, or a device can match a card.
- A recursive search or a recursive `find` can hit Python's default recursion limit of 1000 on a long chain. The code here uses loops.

**How to say it in the interview:**

1. "I will treat users as nodes. Two users are linked when they share a device or a card, and a ring is everyone I can reach through links."
2. "Task 1 is one step on devices only. I collect the target's devices, then everyone who used one of them, and I sort."
3. "For Task 2, comparing all pairs is quadratic. Links are transitive, so I only join each user to the first user of each identifier, with union-find."
4. "For Task 3, I reuse the same ring. Users with score 0 stay in it as bridges, and I skip them only when I average."
5. "I compare the sum with 75 times the count. That keeps the strict boundary exact, and a ring of trusted users gives false."
6. "The total cost is close to linear. In production I would worry most about public devices that join honest users, so I would limit very common identifiers."
