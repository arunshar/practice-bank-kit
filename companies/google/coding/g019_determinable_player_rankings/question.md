# g019: Players whose rankings can be determined from match results

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE (useful for Research Engineer coding rounds), level L5, round Onsite 3 coding, reported Aug 2026 (window Jul to Sep 2026), mentions 1. Source: a reported Google interview (Aug 2026).

## Problem

A tournament has N players with IDs 1 to N. You are given M match results, and each result is a pair (winner, loser) that says the winner beat the loser.

Wins chain together. If player A beat B and B beat C, then we may infer that A is stronger than C, even if they never played.

A player p has a determinable rank when every other player q is comparable to p. That means either p is inferred to beat q, or q is inferred to beat p.

Return how many players have a determinable rank, and list their IDs in ascending order.

The input is consistent. No two different players can each be inferred to beat the other, so the results form a directed acyclic graph.

## Input and output format

The input starts with a line "N M". Then M lines follow, and each line holds "winner loser".

The output has K on the first line. The second line holds the K IDs in ascending order, separated by spaces. The second line is empty when K is 0.

## Examples

**Example 1:** N = 5, M = 5, results (1,2), (2,3), (3,4), (4,5), (1,3). The output is K = 5 and the IDs are 1 2 3 4 5. The chain 1 > 2 > 3 > 4 > 5 orders everyone.

**Example 2 (added for practice):** N = 5, M = 5, results (4,3), (4,2), (3,2), (1,2), (2,5). The output is K = 2 and the IDs are 2 5. Player 2 is below 1, 3 and 4 and above 5. Player 5 is below all four others. Players 1 and 3 are never compared.

**Example 3 (added for practice):** N = 3, M = 0. The output is K = 0 and an empty second line.

**Example 4 (added for practice):** N = 1, M = 0. The output is K = 1 and the ID 1, because a lone player has no one to be compared with.

## Constraints

1 <= N <= 500 and 0 <= M <= N(N-1)/2.

## Variants

**Variant A (exact rank):** For each determinable player, also report the exact rank, where rank 1 is the strongest. The rank equals one plus the number of players inferred to beat that player.

**Variant B (full order or not):** Report whether the results fix the complete ranking of all N players. If they do, return that ranking.

**Variant C (contradiction check):** Drop the consistency guarantee. Detect when the results contain a cycle, which means some player is inferred to beat itself.

## Follow-ups

1. What is the complexity of Floyd-Warshall against a search from every node, and which do you prefer for N = 500?
2. Can bitsets speed up the transitive closure, and by how much?
3. Results arrive one at a time. After each new result, report the current number of determinable players.
4. How would you handle N = 100,000 players with sparse results?
5. How does this relate to Course Schedule IV and Number of Provinces?

## Assumptions

- **Player IDs:** IDs run from 1 to N. Every result uses valid IDs and the winner differs from the loser.
- **Duplicate results:** The same (winner, loser) pair may appear more than once. Duplicates add no information and are harmless.
- **Consistency:** The base problem trusts the guarantee of no cycles. Variant C is the only place that checks it.
- **Single player:** With N = 1 the player is determinable, because the condition over all other players holds vacuously.
- **Unplayed players:** A player who appears in no result is determinable only when N = 1.
- **Output order:** IDs are printed in ascending order, and the count line is always present.
- **Variant B:** A full order exists exactly when all N players are determinable. It is returned strongest first.
