# p071: Online voting system API

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** senior, from the title of the report | **Round:** not stated | **Reported month:** Jul 2026 (a trend table dates it Aug 2026) | **Mentions:** 1

**Source:** a reported Apple interview (Jul 2026).

## Problem

The candidate reported only one line: design the APIs for a voting system. It was the second of two parts, and the first part was an access-log parsing exercise. The detail below is a later expansion of that line, so treat it as a likely version of the question.

Design a REST API for online polls. A signed-in user can write a poll with several options, publish it, and later read the results. Other signed-in users can vote in it. One user gets at most one vote in any one poll.

Your answer should cover these points.

1. Describe how you store polls and their options.
2. Give the endpoint, method, request fields and response body for five actions: create a poll, publish it, read its details, vote, and read its results.
3. Name the states of a poll, such as draft, open and closed, and say which moves between them are legal.
4. Restrict publishing and closing to the creator of the poll. Restrict voting to signed-in users.
5. Keep the limit of one vote when a client retries, and when two copies of the same request arrive together.
6. Say what the API returns when the poll is closed, the option does not exist, the caller lacks permission, or the user has already voted.
7. Keep result reads fast when many people read at once, and keep the counts correct.
8. Say whether a voter picks one option or several, and define what the vote request means in that case.

## Examples

The values below are data for private study.

**Create a draft:**

```text
POST /v1/polls
{"question": "Which release date do you prefer?",
 "options": ["May", "June", "July"],
 "closes_at": "2025-06-30T23:59:59Z"}

201 Created
{"id": "poll_123", "status": "draft",
 "question": "Which release date do you prefer?",
 "options": [{"id": "opt_1", "text": "May"},
             {"id": "opt_2", "text": "June"},
             {"id": "opt_3", "text": "July"}]}
```

**Read the details:** the response repeats the fields above with `"status": "open"` and adds `"viewer_has_voted": false`.

**Vote:**

```text
POST /v1/polls/poll_123/votes
Idempotency-Key: <uuid>
{"option_id": "opt_2"}

201 Created
{"vote_id": "vote_789", "poll_id": "poll_123",
 "option_id": "opt_2", "created_at": "2025-03-08T12:00:00Z"}
```

**Read the results:**

| Option | Votes | Percentage |
|---|---|---|
| May | 350 | 29.17 |
| June | 500 | 41.67 |
| July | 350 | 29.17 |
| Total | 1200 | not returned |

The three rounded percentages add up to 100.01. This is a rounding effect, and a careful candidate mentions it.

## Constraints

- A poll has more than one option.
- A user has at most one accepted vote per poll, even with retries and concurrent duplicates.
- Only the creator can publish or close a poll.
- Only authenticated users can vote.
- The report gives no traffic, latency, storage or availability numbers.

## Variants

The report describes one version only. The statement leaves one explicit choice open, and that choice creates two versions.

- **Single choice:** The vote names exactly one option.
- **Multiple choice:** The vote names a set of options, and the whole set counts as the one vote of that user.

## Follow-ups

The report shows no follow-ups. The items below are practice prompts written for this bank, and they were not reported.

1. Let a user change a vote while the poll is open.
2. Support multiple-choice polls without breaking existing clients.
3. Handle one poll that receives 10,000 votes per second.
4. Explain what happens to a vote that arrives while the creator closes the poll.
5. Hide from the operators how each person voted.
6. Stop one person from voting through many accounts.

## Assumptions

1. **Scope:** It is unclear whether the interviewer wanted only the API or a full system design. The answer leads with the API and data model, then covers scale.
2. **Time:** The question shared a session with a coding task, and the session length is unknown. Plan a core answer of 25 to 30 minutes.
3. **Identity:** A bearer token identifies the user. The request body never carries a user id.
4. **Choice:** Version 1 is single choice.
5. **Vote changes:** A vote is final in version 1.
6. **Result visibility:** By default, only the creator sees results while the poll is open, and everyone allowed to see the poll sees them after it closes. The creator can choose live results for everyone.
7. **Poll visibility:** Anyone signed in who has the poll id can read an open or closed poll. Only the creator can see a draft.
8. **Edits:** The question and options are frozen at publication. A closed poll never opens again.
9. **Closing time:** `closes_at` is optional. The poll closes at that time even if no background job has run.
10. **Freshness:** Live counts can be up to about 3 seconds old. The final count is exact.
11. **Scale:** The traffic numbers in the answer are chosen for practice and do not come from the report.
12. **Risk level:** This system is for product polls. Public elections need ballot secrecy and independent audits, which are out of scope.
