# q032: Matchmaking for multiplayer games

**Metadata:** kind system-design | topic ML system design | roles SWE and Infra Eng | level not reported | round system design, 60 min, stage not reported | reported month not given | mentions 3, all in the six months before May 2026 and none from May to October 2026

**Source:** reported Roblox interviews. Only a short summary of this question was visible, and its last line was cut off.

## Problem

Design the service that puts waiting players into fair multiplayer matches.

A player who wants a match enters a queue. The service groups waiting players of similar skill into teams of a fixed size, and 16 is the usual number. Each finished group then goes to a game server that was started for that match.

The report says that the interviewer spends the time on how you partition the queue. The question's tags are system design, scaling, distributed locks and queueing. They suggest three points to defend:

1. You split the queue so that it scales, and similar players can still find each other.
2. You make sure that two workers never place the same player in two matches.
3. You connect a finished group to a new server, even when a step fails.

## Examples

The source gave no example. This small case was written for the bank, with 2 teams of 2 players.

| Ticket | Skill | Waited (s) |
|---|---|---|
| A | 1500 | 12 |
| B | 1480 | 3 |
| C | 1900 | 5 |
| D | 1520 | 8 |
| E | 1510 | 1 |

- **Input:** the five tickets above, with an allowed skill spread of 100 points
- **Group:** A, B, D and E, because their spread is 1520 - 1480 = 40
- **Teams:** {A, E} with average 1505, and {B, D} with average 1500
- **Left in the queue:** C, whose nearest neighbor is 380 points away
- **Result:** one new server receives the match, and all four players receive its address and a join token

## Constraints

**Given by the report:**

- Groups have a fixed size, commonly 16.
- Players are grouped by skill, and the sessions should be balanced.
- Every group goes to a newly started server.
- The round lasts 60 minutes.

The report gives no traffic, wait target or latency target. Ask for them, or state your own numbers before you design.

## Variants

Only one form of this question was reported. These are likely changes to rehearse, and none of them comes from the source:

- **Team size of 16:** Two teams of 16 make a 32-player match.
- **No teams:** A free-for-all match needs 16 similar players and no team split.
- **Join a running game:** A player fills an open place on a server that is already running.

## Follow-ups

The source listed no follow-ups. The first three below come from the visible focus and tags, and the rest are common extensions:

1. How do you partition the queue, and what happens when one partition becomes hot or almost empty?
2. How do you stop two matchers from taking the same player? Is a distributed lock enough?
3. What happens when a matcher dies after it picks a group and before a server is ready?
4. How do friends queue together?
5. How do you treat a very strong player who has few peers?
6. How do you handle players in different regions?
7. What happens when some players never connect?
8. How do you survive a launch that brings many times the normal traffic?
9. How do you know that the matches are fair?

## Assumptions

- **Meaning of 16:** The report does not say whether 16 is one team or the whole match. I choose 16 players per match, as 2 teams of 8. Team size and team count stay in configuration, so 2 teams of 16 also works.
- **Traffic:** I assume 50 million match requests per day, a peak of 5 times the average, and an event target of 10,000 requests per second. These are planning numbers and not Roblox figures.
- **Wait target:** I choose a median wait under 20 seconds and a 95th percentile under 60 seconds in busy pools. Thin pools show an honest estimate.
- **Match length:** I assume 10 minutes on average.
- **Parties:** Friends may queue together, up to one full team of 8. A party is never split.
- **Regions:** Players match inside a region group by default. The search widens to another group only after a wait and only within a latency limit.
- **Skill:** A rating service already stores a rating and its uncertainty for each player and mode. The design reads the rating and sends results back.
- **New server:** "New" means a fresh game process that has served no earlier match. It may come from a warm pool.
- **Correctness:** A player is in at most one active match. A short delay is acceptable, and a double placement is not.
- **Cut-off text:** The end of the summary was not visible, so claims, failures and server allocation are covered in full.
