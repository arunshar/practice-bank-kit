# l077: One simple metric for a skewed distribution of connection counts

**Kind:** ml-fundamentals | **Topic:** evaluation and experiment design | **Roles:** MLE | **Level:** untagged | **Round:** phone screen | **Reported:** Oct 2026 | **Mentions:** 1

**Source:** a reported LinkedIn interview (Oct 2026)

**Round context:** The same phone screen also held standard behavioral questions and a mini ML design, l073 (recruiter_hiring_assistant). Plan to finish this question in about 10 to 15 minutes. That time budget is a practice suggestion and was not reported.

## Problem

The number of connections per member on a professional network is very uneven. Most members have only a few connections, and a small group has a huge number.

You receive a summary table that is already grouped by connection count. Each row has two fields:

- `users` is the number of members who share one connection count.
- `connections` is the connection count that each of those members has.

Your job is to design one metric that tells a leadership review how uneven this distribution is. The audience should understand it at a glance, so make it as simple as you can.

Your answer should cover these points:

1. Define the metric and show how to compute it from the grouped rows.
2. State its range, which direction means "more uneven", and what it means for the business.
3. Tell leadership how to read the number.
4. Say what the metric hides, and whether it needs a second metric or a chart beside it.
5. Handle the edge cases, including members who all have equal counts and a table where every count is zero.

## Examples

Table A is a concentrated distribution:

| users | connections |
|---:|---:|
| 99 | 1 |
| 1 | 101 |

Table B is a perfectly equal distribution:

| users | connections |
|---:|---:|
| 100 | 2 |

Describe Table A with your metric, and show that the metric tells Table A apart from Table B. Both tables have 100 members and an average of 2 connections.

## Constraints

- The input is the grouped table. You do not have one row per member.
- The metric must be simple enough for a leadership review.
- The original report did not name a required metric, a data size or a presentation format.
- The example tables and the edge cases were added to the source's question page later. They may not have been part of the real interview.

## Variants

The source reports no variants.

## Follow-ups

The source reports no follow-ups beyond the five points in the Problem section. The answer bank adds likely follow-ups, and it labels them as practice material.

## Assumptions

- **Meaning of "skewed":** It means that connection counts are concentrated in a small share of members. It does not mean the third standardized moment from statistics.
- **Population:** The table covers all registered, non-deleted members on one snapshot date, and members with zero connections are included.
- **Row format:** Each `connections` value is an exact count. If the same value appears in two rows, the rows can be merged. Rows with zero users are dropped.
- **Outside members:** The example tables are treated as pure data. One member in Table A has 101 connections among 100 members, so some connections must go to people outside the table.
- **Data size:** The number of rows $k$ is far smaller than the number of members $N$, so one machine can sort the rows.
- **Choices left to you:** The metric, its counting rules and the output for each edge case are part of the answer. The bank's own choices are listed in answer.md.
