# f084: Bulk data load from S3 to a database

**Metadata:** kind system-design | topic ML system design | roles untagged (the guide ties it to some backend teams) | level untagged | round phone screen, as the design round | reported month Oct 2026 | mentions 1 | difficulty untagged | source: a reported Snowflake interview (Oct 2026)

**Record status:** The source shows only the title, three keywords (S3, bulk load, data pipeline) and the round. The full prompt was not shown. Text that was added for practice is marked as such below.

## Problem

A large set of data files sits in an S3 bucket. Design a pipeline that loads all of the rows in those files into a database.

The source gives nothing beyond that sentence. The rest of this section is the practice version, which follows the standard form of the problem:

1. A caller names a set of files and a target table, and then starts a load job.
2. The system reads the files in parallel, parses them, checks each row and writes the rows to the database.
3. A worker can crash at any moment. The final table must still have no missing rows and no duplicate rows.
4. The caller can see progress, read the rejected rows, and cancel or retry the job.
5. The database may serve live queries during the load, so the load must not slow them down too much.

## Examples

The source shows no example. This small one was written for practice, and all of its data is made up.

Input files:

```text
s3://example-bucket/orders/part-0001.csv
order_id,customer_id,amount,created_at
1001,7,25.00,2026-10-01T09:00:00Z
1002,8,abc,2026-10-01T09:01:00Z
1003,7,12.50,2026-10-01T09:02:00Z

s3://example-bucket/orders/part-0002.csv
order_id,customer_id,amount,created_at
1004,9,80.00,2026-10-01T09:03:00Z
```

| Step | Event | Expected result |
|---|---|---|
| 1 | The caller starts a load of both files and allows 1 bad row | The system returns a job id |
| 2 | Row 1002 has the amount `abc` | The row goes to the reject file with its file name, line number and reason |
| 3 | The worker commits the rows of `part-0001.csv`, then crashes before it reports success | Another worker retries the file, and rows 1001 and 1003 still appear once each |
| 4 | A user queries the table before the job ends | The user sees none of the new rows |
| 5 | The job ends | The table gains rows 1001, 1003 and 1004. The report says 4 read, 3 loaded, 1 rejected. |
| 6 | The caller sends the same start request again with the same key | The system returns the same job id and loads nothing new |

## Constraints

- The input is in S3, and the output is a database.
- The load is a bulk load, so total throughput matters more than the delay of one row.
- The source gives no file format, volume, deadline, target database or delivery guarantee. Ask for all five.
- Phone screen rounds at this company last 45 to 60 minutes. They open with an introduction or a project talk, so plan for about 40 minutes of design.

## Variants

The source shows no variants. These practice variants change the design the most:

1. **Warehouse target:** The target stores immutable columnar files, as Snowflake does. You design the load command itself.
2. **Continuous arrival:** New files land all day, and each one must be visible within a few minutes.
3. **Upsert load:** The files hold updates to existing rows as well as new rows.
4. **Single database node:** The target is one PostgreSQL server, with no shards.

## Follow-ups

The source shows no follow-ups. These are practice follow-ups:

1. A worker commits its rows and dies before it reports success. How do you avoid duplicate rows?
2. One file is a single 50 GB gzip file. How do you load it in parallel?
3. How do you keep the load from hurting live queries?
4. How do readers see all of the load or none of it across many shards?
5. What happens when a source file changes during the load?
6. What do you do with bad rows, and when do you stop the job?
7. How do you prove that every row arrived?
8. The load is too slow. How do you find the bottleneck?
9. Would you use Spark, Kafka or a managed service here?
10. How do you undo a load that turned out to be wrong?
11. How do you share the system fairly among many customers?
12. New files now arrive all day. What changes?
13. A producer adds or drops a column. What happens to the load?

## Assumptions

None of these values came from the interviewer.

| Open point | Choice |
|---|---|
| File format | CSV with gzip compression. Parquet is covered as an extension. |
| Volume | 10,000 files of 100 MB each, so 1 TB compressed and about 4 TB of raw text |
| Row size | 500 bytes of raw text on average, so about 8 billion rows |
| Deadline | 6 hours from the request to visible data |
| Target database | PostgreSQL with 16 hash shards and one synchronous replica each. It serves live reads. |
| Query path | Applications reach the shards through a query gateway that we control |
| Write mode | Append of new rows. Upsert is a deep dive. |
| Delivery guarantee | Each source row has exactly one effect on the table |
| Visibility | A load becomes visible all at once, or not at all |
| Source files | A manifest lists the files, and their content does not change after that. The system checks this. |
| Bad rows | The caller sets a limit. The default limit is zero. |
| Row order | Order between rows does not matter for appends |
| Transformations | Type casts and simple column mapping only. Joins happen later, inside the database. |
| Region | The bucket, workers and database are in one AWS region |
| Pseudocode | Python style, because the source names no language |
