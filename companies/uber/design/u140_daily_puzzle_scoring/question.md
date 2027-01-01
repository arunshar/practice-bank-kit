# u140: Daily puzzle with one submission, a score and a leaderboard

**Kind:** system-design | **Topic:** heaps, top-k, intervals and sweep line | **Roles:** SWE | **Level:** the one report (May 2026) describes a mid-level loop | **Round:** onsite system design, 60 minutes | **Reported month:** Apr 2026 | **Mentions:** 1 (reported frequency: single report) | **Difficulty:** medium

**Source:** a reported Uber interview (Apr 2026). The source calls it an easier round than the heatmap round (u072) and the cart round (u083).

## Problem

Design a product that offers one puzzle each day. A user sends one answer, sees a score and looks at a leaderboard. The source compares it to a small version of a site for programming exercises.

**Required functions:**

1. Plan one puzzle for each day in each locale.
2. Accept one submission from each user for each puzzle. Score it on the server, and return the score and the current rank.
3. Show a leaderboard for each locale, for one day and for all time.

**Decisions that the interviewer expects you to discuss:**

- **Place of scoring:** It can happen in the client, in a server or in a function that starts on demand.
- **Single submission:** Only the first submission of a user counts, and a repeated request must change nothing.
- **Leaderboard storage:** The options are an in-memory sorted set and a batch job over columnar data.

## Examples

The source gives no example data. This small case was made for this bank and uses the scoring rule in the Assumptions section. All five users play the same puzzle.

| User | Share of the answer that is correct | Seconds from opening to submitting | Score |
|---|---|---|---|
| Ana | 100% | 60 | 800 + 180 = 980 |
| Ben | 100% | 90 | 800 + 170 = 970 |
| Chi | 100% | 62 | 800 + 180 = 980 |
| Dev | 50% | 30 | 400 |
| Eli | 100% | 700 | 800 + 0 = 800 |

The ranks are Ana 1, Chi 1, Ben 3, Eli 4 and Dev 5. Ana and Chi share a rank, so nobody has rank 2.

Suppose that Ben's app loses the connection and sends the same answer again. He must get the same score, and the board must still show him once.

## Constraints

These points come from the source:

- The product has more than 10 million users worldwide, and about 1 million of them are active each day.
- Leaderboard reads are heavy.
- Submissions arrive in a burst at midnight local time.
- The setup can be one region, or several regions that all accept traffic.

## Variants

1. **Rolling board (reported):** Show a leaderboard for the last seven days.
2. **Bank practice variants:** These are not in the source.
   - The puzzle opens at midnight on each user's own clock.
   - The user can submit several times, and the best score counts.

## Follow-ups

The source says that the follow-ups were mild. It names one main topic, which is how fresh the leaderboard must be and what that freshness costs. The other questions are likely ones, written for this bank:

1. How fresh is each leaderboard, and what does that cost? (reported theme)
2. Why would you not keep the all-time board in one live sorted set? (reported theme)
3. Two requests with different answers from one user arrive at the same moment. What happens?
4. The answer key of a puzzle was wrong. How do you correct the scores?
5. The leaderboard store loses its data. What do users see, and how do you recover?
6. How do you run the product in two active regions?
7. How do you stop cheating?
8. What breaks first at ten times the traffic?

## Assumptions

These choices are mine, because the source leaves them open.

- **Puzzle day:** Each locale has one reference time zone. A puzzle opens at midnight in that zone and closes when the next one opens.
- **Locale of a user:** It comes from the profile. A change takes effect with the next puzzle.
- **Answer type:** An answer is short data, such as a word, a number or a filled grid. No user code runs on the server.
- **Scoring:** The correct share of the answer gives up to 800 points. A fully correct answer also gets a speed bonus. The bonus starts at 200 and loses 1 point for every full 3 seconds, down to 0.
- **Clock:** The server measures the time from the first opening of the puzzle to the submission.
- **Ties:** Users with equal scores share a rank. The rank is one more than the number of users with a higher score.
- **All-time score:** It is the sum of the daily scores in one locale.
- **Largest locale:** It has 30% of the daily users.
- **Burst:** 30% of the users of a locale submit in the first 10 minutes. The highest second has five times the average of that period.
- **Freshness:** The user's own rank is current when the score is returned. The daily board can be 5 seconds old, and the all-time board includes only closed days.
