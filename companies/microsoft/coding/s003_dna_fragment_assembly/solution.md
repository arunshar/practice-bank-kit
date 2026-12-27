# s003: solution

**Clarifying questions:**

- Does the payload flip when I read a fragment from its second tag to its first tag? The source warns that interviewers do not always say this, so ask before writing Part 2.
- If the same fragment shows up twice, is it a repeat to drop or a second real piece? I drop exact repeats.
- Are the tags truly unique in Part 1, and can a tag join more than two fragments in Part 2?
- When several walks are valid, may I return any of them? I fix one so that the output is repeatable.
- Should bad input raise an error, or should it return an empty string?
- In Part 3, are the tags labeled as start and end again, and in what order should the chains come back?

**Brute force:** Try every order of the $n$ fragments, and in Part 2 try both reading directions for each one. Keep an order in which all neighbors match. Part 1 checks up to $n!$ orders, and each check costs $O(n)$. Part 2 checks up to $n! \cdot 2^n$ arrangements. The tests use small versions of these searches as an oracle.

**Optimal approach:** Treat each tag as a point and each fragment as a link between two points.

- **Part 1:** Store the fragments in a dictionary keyed by `start_id`. The first fragment is the one whose `start_id` is nobody's `end_id`. Follow `end_id` to the next `start_id` until no fragment follows. A closed ring has no first fragment, so compare the number of visited fragments with $n$ at the end.
- **Part 2, key insight:** We must use every fragment once, while tags may repeat. That is an Eulerian path in an undirected graph that may have parallel links. A walk enters and leaves each middle tag in pairs, so only the first and last tags can appear an odd number of times. A connected group therefore has a full walk exactly when it has zero or two odd tags.
- **Part 2, choosing the start:** With two odd tags, every full walk runs from one of them to the other, so these are the only possible starts. With no odd tag, every full walk is closed, and it can start at any tag. The start rule in `question.md` then picks one.
- **Part 2, building the walk:** Hierholzer's algorithm starts at an odd tag when one exists. It walks along unused fragments until it is stuck. It then backs up, and it writes down a fragment only when the tag it led to has nothing left. Any side loop found while backing up lands in the right place. The written list is the walk in reverse order.
- **Part 3:** Split the fragments into connected groups, and run the Part 2 walk on each group.

The Part 2 source example shows why a simple pointer walk is not enough. Tag B touches three fragments, so a dictionary with one entry per tag loses a fragment.

**Why it is optimal:** Every payload character of a distinct fragment appears in the output, and any fragment can change the answer. An algorithm must therefore read all the input, which takes $\Omega(n + L)$ time for total payload length $L$. The solution meets this bound when tags have bounded length and hashing takes expected constant time.

**Complexity:** Let $n$ be the number of fragments and $L$ the total payload length. The tags are short, so I treat hashing one as constant time.

| Function | Time | Extra space |
|---|---|---|
| `shotgun_sequence` | $O(n + L)$ expected | $O(n + L)$ |
| `assemble_undirected` | $O(n + L)$ expected | $O(n + L)$ |
| `assemble_chains`, `assemble_directed_chains` and `analyze_fragments` | $O(n \log n + L)$ | $O(n + L)$ |

The logarithm comes only from sorting indices inside groups or sorting chains by first position. The walk itself is linear because each tag keeps a pointer into its list, and the pointer never moves back.

**Variants:**

- **Clean check:** `analyze_fragments` counts the uses of each tag in a group. The group is an open line when no count is above 2 and some count is 1. An open line has one order, up to reading the whole line from the other side. Suppose instead that a walk passes a tag twice. The closed section between the two visits can be read the other way around, so the text is not settled. A full ring can also start at any of its tags. The code reports the whole group as ambiguous. An interviewer may prefer to report only the fragments near a branch, so ask.
- **Lone loop:** A single fragment with equal tags has only one placement, but it has no end tag to start from. The rule in `question.md` counts it as a ring, so it is ambiguous.
- **Labeled ends in Part 3:** `assemble_directed_chains` finds every fragment with no predecessor and follows each one. Part 1 is the same function plus a check that at most one chain came back.
- **Labeled ends with reused tags:** This version is not in the source. It becomes a directed Eulerian path. The start tag has one more outgoing than incoming fragment, and the same stack method works without the backward links.

**Follow-ups:**

1. **Does the payload flip?** I would assume that it does, because reading a piece of text from its far end reverses it. The source suggests the same rule, but its example reads every fragment forward and cannot confirm it. I pass the rule in as a function, so a different answer changes one argument.
2. **Repeated fragments:** I drop records that match in all three fields. Otherwise a repeat in Part 1 looks like a tag clash, and a repeat in Part 2 adds a false link that can change which tags are odd. If repeats were real pieces, I would skip that step in Parts 2 and 3. A mirrored record (tags swapped, payload reversed) could also be a second reading of the same piece. I keep it, and I would ask.
3. **Very long chains:** A recursive walk goes one level deeper per fragment, and Python stops near 1,000 levels by default. The code keeps its own stack, and a test runs 100,000 fragments.
4. **Several valid walks:** I return the walk that uses the earliest input positions first. A test that accepts any answer needs the order of the fragments as well as the string. It then checks that every fragment is used once, that neighbors share the right tags, and that the joined text matches.
5. **Real DNA:** The opposite strand is read backward with A swapped for T and C swapped for G. I pass `reverse_complement` in place of `reverse_payload`. Real shotgun reads also have no tags. They overlap and contain errors, so assemblers build an overlap graph or a de Bruijn graph first.
6. **Fragments that do not fit in memory:** Keep the payloads on disk, and hold only integer tag ids and file offsets in memory. If the tags do not fit either, Part 1 becomes list ranking. Repeated distributed joins double the distance that each pointer covers, so about $\log_2 n$ rounds give every fragment its position. A final sort by position writes the output.

**Why the walk is the smallest one:** Links are tried in input order, so at tag $v$ the method first takes the earliest unused fragment $e$.

- Suppose the unused fragments left after $e$ can all be reached from its far side. They are all used before the method backs up to $v$, so $e$ stays first in the answer.
- Suppose some of them can be reached only from $v$. Then every full walk must finish that part and return to $v$ before it takes $e$. The method does the same, because it finds that part when it backs up to $v$.

The same argument applies to each smaller part. The random tests also compare the result with a search that tries fragments in input order.

**Pitfalls:**

- Part 2 is not another labeled walk. Each fragment must be reachable from both of its tags, and its payload flips when it is read from the second tag.
- A fragment is used once, but a tag is not. Mark fragments as visited, and never mark tags.
- Greedy walking without backing up fails when it enters a dead end early. The test with the walk `2341` covers this case.
- Having zero or two odd tags is not enough. Two separate rings pass that check, so also confirm that every fragment was used.
- A fragment with equal tags adds 2 to the count of its tag. One entry in the list of links is enough, and a second entry is harmless because the fragment is already marked as used.
- Joining strings with `+=` in a loop can take quadratic time. Collect the pieces and join once.

**How to say it in the interview:**

The source suggests finishing Part 1 in under 8 minutes, so that most of the hour is left for Parts 2 and 3. It adds that the in-memory database and beam search questions from the same group of interviews also grow through several follow-ups.

1. "In Part 1, I index fragments by start tag, find the one that nothing leads into, and follow the links. It takes linear time, and I check for rings at the end."
2. "In Part 2, I treat tags as points and fragments as two-way links. I need to use each link once, so this is an Eulerian path."
3. "Before I code, does a payload flip when I read it backward, and can the same fragment appear twice?"
4. "I count odd tags. There must be zero or two, and I start at an odd one if it exists. I write Hierholzer's method with my own stack, so long chains are safe."
5. "At the end I check that every fragment was used, because the odd count alone does not prove that everything is connected."
6. "In Part 3, I split the input into connected groups and reuse the same walk. For the clean check, I report any group with a branch or a ring as ambiguous."
