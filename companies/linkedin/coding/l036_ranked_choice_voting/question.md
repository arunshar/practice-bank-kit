# l036: Ranked-choice voting winner

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** not stated. **Round:** onsite coding, 55 minutes. **Reported month:** Nov 2025. **Difficulty:** medium. **Mentions:** 1, marked as a single report.

**Source:** a reported LinkedIn interview (Nov 2025). The full question page was available. It gives the signature, the elimination and transfer rules, the line of more than half, one example and a few notes. It leaves the tie rule open. The tie rule, the constraints and the variant signatures below are choices made for this bank.

## Problem

An election uses ranked ballots. `preferences[v]` is the list from voter `v`, and it orders every candidate from most preferred to least preferred.

The count runs in rounds. In each round, every ballot counts for the highest candidate on it who is still in the race. The round then ends in one of two ways.

- If one candidate holds more than half of the ballots, that candidate wins.
- Otherwise the candidate with the fewest votes leaves the race. The ballots that counted for that candidate move to their next choice who is still in the race, and the next round begins.

If several candidates share the fewest votes, the one whose name sorts last leaves. Only one candidate leaves per round.

Write `instant_runoff(preferences) -> str` and return the name of the winner.

## Examples

**Source example:** The candidates are A, B and C.

```python
preferences = [
    ["A", "B", "C"],
    ["A", "C", "B"],
    ["B", "A", "C"],
    ["B", "A", "C"],
    ["C", "B", "A"],
]
```

Round 1 gives A 2, B 2 and C 1, so nobody has more than 2.5 votes and C leaves. The fifth ballot moves to B. Round 2 gives B 3 and A 2, so the result is `"B"`.

**Our example, an exact split:** `[["A", "B"], ["B", "A"]]` gives 1 vote each. Neither has more than half. B sorts last and leaves, so the result is `"A"`.

**Our example, a tie for last place:** Three ballots are `[A, B, C]`, two are `[B, C, A]` and two are `[C, B, A]`. Round 1 gives A 3, B 2 and C 2. C sorts last and leaves. B then has 4 of 7, so the result is `"B"`.

## Constraints

The source states only that each ranking is full. We choose the rest.

- There are 1 to 200,000 voters and 1 to 2,000 candidates.
- The total number of names over all ballots is at most 5,000,000.
- Every ballot holds every candidate exactly once.
- Aim for a running time close to the total length of the ballots.
- In the variants a ballot may be short or empty, and there may be no ballots at all.

## Variants

The source gives the tie choices and the exhausted-ballot and half-way cases as points to clarify. The function names and exact rules here are ours, and all are in the tests.

1. **Named candidates and short ballots:** `instant_runoff_winner(candidates, ballots)` takes a list of distinct names, and a voter may leave candidates out. A ballot with no candidate still in the race is set aside and leaves the total. A tie for last place removes the tied candidate listed latest in `candidates`. Return `None` when no ballot names anyone. Listing names in the order they are first seen gives the "first seen survives" tie rule.

The next four examples are ours and belong to this variant. In all of them, `candidates` is `["Ana", "Ben", "Cy"]`.

**Short-ballot example 1:** There are nine ballots.

| number of ballots | ranking |
|---|---|
| 4 | Ana, Cy, Ben |
| 3 | Ben, Cy, Ana |
| 2 | Cy, Ben, Ana |

Round 1 gives Ana 4, Ben 3 and Cy 2, so nobody has more than 4.5 votes and Cy leaves. Both of Cy's ballots move to Ben. Round 2 gives Ben 5 and Ana 4, so the result is `"Ben"`.

**Short-ballot example 2:** The ballots are `[Ana]`, `[Ana]`, `[Ben]` and `[Cy, Ben]`. Ana has 2 of 4 votes, which is exactly half and does not win. Ben and Cy tie for last, and Cy is listed later, so Cy leaves. Ana and Ben now have 2 votes each. Ben is listed later, so Ben leaves. The result is `"Ana"`.

**Short-ballot example 3:** Three ballots say `[Ana]`, two say `[Ben]` and two say `[Cy]`. Cy leaves after round 1, and the two Cy ballots are set aside. Ana then has 3 of the 5 ballots that still count. The result is `"Ana"`.

**Short-ballot example 4:** With no ballots, or with only empty ballots, the result is `None`.

2. **Show the count:** `instant_runoff_rounds(candidates, ballots)` returns one `RoundRecord` per round. Each record holds the tally of every candidate still in the race, the candidate who leaves, and the winner. Exactly one of the last two is set, and the other is `None`. The result is an empty list when no ballot names anyone.
3. **Half of all ballots:** `winner_by_all_ballots(candidates, ballots)` needs more than half of all submitted ballots, including empty ballots and ballots that were set aside. Return `None` when nobody reaches that line, even as the last candidate. Short-ballot example 3 then gives `None`, because Ana has 3 of 7.
4. **Drop all tied:** `winners_with_joint_elimination(candidates, ballots)` removes every candidate who shares the fewest votes in the same round. If everyone still in the race has the same tally and nobody has a majority, return all of them in list order. A normal win returns a list with one name. The list is empty when no ballot names anyone.
5. **Grouped ballots:** `weighted_instant_runoff_winner(candidates, groups)` takes pairs `(ranking, count)`, where `count` voters cast the same ranking. The rules are those of variant 1. This one is ours and not from the source.
6. **At least half:** `winner_with_at_least_half(candidates, ballots)` follows variant 1, but half of the counting ballots is enough to win. If two candidates hold exactly half each, the one listed first wins.

**Our example for variant 4:** Three ballots say `[Ana]`, two say `[Ben, Cy]` and two say `[Cy, Ben]`. Variant 1 removes Cy and elects Ben with 4 of 7. Variant 4 removes Ben and Cy together and returns `["Ana"]`.

**Our example for variant 6:** Two ballots say `[Ana]`, one says `[Ben]` and one says `[Cy, Ben]`, in the list `["Ben", "Ana", "Cy"]`. Variant 6 elects Ana in round 1 with 2 of 4. Variant 1 goes on and elects Ben.

## Follow-ups

The source numbers no follow-ups. Items 1 and 2 restate points from its notes, and the rest are ours.

1. Before you write code, state what is true about every ballot after each removal.
2. You are at a whiteboard and the interviewer does not use your language. How do you explain your data layout?
3. The ballots no longer fit on one machine. How do you run the count?
4. Ballots arrive while the polls are open, and a page shows the current winner. What can you reuse?
5. A fixed order of names is a poor way to break ties in a real election. What would you use?
6. The election now fills several seats. What changes?
7. How would you convince an auditor that the result is right?

## Assumptions

- **Winning line:** A winner needs strictly more than half. Exactly half is not enough. Variant 6 makes the other choice.
- **Ties for last place:** In `instant_runoff` the name that sorts last leaves. Names are sorted by character code, so uppercase letters come before lowercase letters. In the variants the tied candidate listed latest leaves.
- **Full rankings:** `instant_runoff` reads the candidates from the first ballot. An empty list of ballots, an empty ballot, or a ballot with a missing, extra or repeated name raises `ValueError`. A full ranking cannot run out, so there is always a winner.
- **Ballots that run out:** In the variants they leave both the tallies and the total. Variant 3 makes the other choice.
- **No majority when ballots run out:** The source suggests returning the plurality leader. In variant 1 the count goes on until someone has more than half of the ballots that still count. The same person would be the last one standing if the count went on down to a single name.
- **Zero votes:** A candidate with no votes is still in the race and can be the one who leaves.
- **Check order:** The winning line is checked before anyone leaves, so a first-round majority ends the count.
- **One candidate:** A sole candidate wins if at least one ballot names that candidate. Otherwise variant 1 returns `None`.
- **Invalid candidates:** An empty candidate list, a repeated name, an empty name or a name that is not a string raises `ValueError`.
- **Invalid ballots:** A name that is not a candidate, or a name that appears twice on one ballot, raises `ValueError`. A plain string in place of a list of names raises it too.
- **Invalid counts:** In variant 5 a count must be an integer of at least 1. A boolean raises `ValueError`.
- **Names:** Names are compared exactly, so `"Ana"` and `"ana"` differ.
- **Inputs:** The function does not change its arguments.
