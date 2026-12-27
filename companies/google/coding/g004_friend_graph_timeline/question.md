# g004: Friend graph with a timeline of friend and unfriend events

**Metadata:** kind coding, topic graph traversal, topological order and union-find, roles SWE, level early career and L4 (including an L4 AI/ML loop), round onsite coding, onsite machine learning coding and phone screen (45 minutes), reported Apr to Sep 2026 (last asked 29 Sep 2026), mentions 3, difficulty hard.

**Source:** a reported Google interview (Sep 2026), plus two other reports from Aug to Oct 2026. The source links 6 related reports. That number covers every month, so it is not comparable with the mention count, which covers only the Aug to Oct 2026 window.

## Problem

A social network has N people. You receive a log of events in time order. Each entry has the form (timestamp, person_a, person_b, action).

In the base problem every action is "friend". Two people belong to the same group when a chain of friendships links them. Return the earliest timestamp at which all N people belong to one group. If that never happens, say so.

The interviewer then adds harder layers one at a time. Each layer reuses the same log format.

## Examples

**Base:** N = 3 and the log is [(1, A, B, friend), (5, B, C, friend)]. After time 1 the groups are {A, B} and {C}. After time 5 everyone is in one group, so the answer is 5.

**Follow-up 1 on the same log:** the query (0, A, C) returns false because no events have happened yet. The query (5, A, C) returns true because the chain A to B to C exists at time 5.

## Variants

1. **Other framings:** The same connectivity core appears as "friends form a chain over time". One report also mentions a framing with two chess pieces, R and L, that move among walls. Its rules were not given, so this bank does not code it. The connectivity reasoning is the same.

## Follow-ups

1. **Pairwise queries over time:** On the same log, answer many questions of the form "are X and Y in the same group at time t?". The expected offline method builds a segment tree over the time axis. Each friendship is stored on the time ranges where it is alive. A walk over the tree uses a union-find that can undo its last unions.
2. **Fully dynamic connectivity:** The log can now contain "unfriend" events too. Answer both the global question (when is everyone connected?) and the pairwise question. The best online algorithms are hard (link-cut trees or Holm, de Lichtenberg and Thorup). Many candidates write a rebuild-and-BFS per query and then explain where the optimal method lies. Some interviewers accept that if the trade-off is stated. In one L4 R1 round, the interviewer asked for a graph and DFS solution, and then kept asking for an optimization that reuses the earlier union-find work. Finishing the rebuild did not end that follow-up.
3. **Maximum friendship hops:** After building the graph, return the largest number of hops needed to reach a friend. The scope is left open on purpose. You must ask about the source person, whether the metric is one person's eccentricity or the diameter of the whole graph, and which point on the timeline to use. The expected tool is BFS.
4. **Bounded-diameter connectivity (L4 onsite):** The input is lines like "timestamp, userA connects to userB" plus the total user count. Find a timestamp after which all users are connected and every pair of users is at most k hops apart. The same round then added lines like "timestamp, userB unfriends userC" and asked for the all-connected timestamp again.

## Assumptions

**Assumptions:**

- Timestamps are non-negative integers. The log may arrive unsorted, so the code sorts it and keeps input order for ties.
- All events that share a timestamp apply together, in their input order, and only the final state at that timestamp is visible. A query at time t sees every event with timestamp at most t. So "friend then unfriend" at one time leaves the pair apart, and "unfriend then friend" leaves them friends.
- Friendship is a set of unordered pairs. A repeated "friend" changes nothing, and an "unfriend" on a pair that is not friends changes nothing. A self-pair is ignored.
- People who never appear in the log still count toward N, and they stay isolated.
- With N equal to 0 or 1, the group is connected before any event, so the answer is 0.
- If the group never becomes connected, the answer is None (null).
- A person is always connected to themself. Two different people are not connected before the first event.
- In follow-up 2, "when is everyone connected" has two readings. The first moment of full connectivity is the default. The code also returns the start of the final stretch in which everyone stays connected to the end of the log.
- In follow-up 3, with a source the answer is the source's eccentricity inside its own group. Without a source the answer is the largest finite distance over all pairs. Pairs that cannot reach each other are ignored. The default snapshot is the end of the log.
- In follow-up 4, "a timestamp after which" means the earliest timestamp from which the condition holds at every later snapshot in the log. For a friend-only log that is the same as the first good snapshot.
- Follow-ups are solved offline, which means the whole log and all queries are known before answering.
