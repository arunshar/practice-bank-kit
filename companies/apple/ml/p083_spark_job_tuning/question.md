# p083: Diagnose and speed up a slow Spark job

**Metadata:** kind ml-fundamentals | topic ML system design | role Data Engineer (the report calls the opening a management role) | level not tagged | round first round, with the hiring manager | reported month Aug 2026 | mentions 1

**Source:** a reported Apple interview (Aug 2026).

## Problem

You own a Spark batch pipeline. It reads several big tables, filters them, aggregates them, and then joins the result to another big table. The run takes far too long. On some days it also dies, either because an executor ran out of memory or because a shuffle failed.

Walk the interviewer through an ordered plan that finds the cause and removes it. Your answer should cover six points.

1. Name the Spark UI numbers, the query plans and the logs that you open first.
2. Describe the signs of a skewed key, too much shuffle, a wrong partition count, many tiny files and a poor join choice.
3. Say when you would pick a broadcast join, a sort-merge join or special handling for skewed keys.
4. Explain how you would improve the reads, the partitioning, the caching, the aggregation and the writes.
5. List the settings that deserve tuning. Then list the problems that no setting can repair.
6. Show how you would prove that the faster job still returns the same answer.

## Examples

The report gives no example data and no example numbers.

## Constraints

- The report gives no table sizes, cluster size, Spark version or time target.
- Both sides of the main join are large, so a plain broadcast of either raw table is not available.
- The failures are occasional, so the job succeeds on some runs.
- The round is a conversation. The report describes a resume review with some simple Spark questions, and it mentions no code.

## Variants

- **Oversized job:** The interviewer asks what you do when a Spark job is too large to run well.
- **Two large tables:** The interviewer asks how you make a join between two very large tables faster.

These two short forms are what the report says was asked. The six-point prompt above is the source's longer version of them.

## Follow-ups

The report lists no follow-ups. `answer.md` ends each concept with a likely next question, and those questions are practice material written for this bank.

## Assumptions

1. **Interface:** The job uses the DataFrame or SQL API, so the optimizer can see the whole query. An RDD job would need these rewrites by hand.
2. **Version:** The cluster runs Spark 3.2 or later, where adaptive query execution is on by default. I would confirm this in the Environment tab.
3. **Storage:** The tables are Parquet files on object storage or HDFS, and they are partitioned by date.
4. **Join type:** The main join is an inner equi-join on one key. The answer states where an outer join changes the advice.
5. **Sizes for the worked math:** The join shuffles 1 TiB of compressed data. Each executor has a 16 GiB heap and 4 cores. The cluster has 200 task slots. These numbers are invented for practice.
6. **Target:** No time goal was given, so I would ask for the deadline and the cost limit, and stop tuning once both are met.
7. **Correctness:** The new output must match the old output as a multiset of rows. Floating-point sums may differ within a stated tolerance.
8. **Depth:** The reported questions were simple. I would give the two-minute version first and go deeper only when asked.
