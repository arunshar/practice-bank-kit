# i035: Design single and bulk merchant catalog updates

**Metadata:** kind system-design | topic ML system design | roles SWE and MLE | level untagged | round onsite system design, 60 minutes | reported Sep and Oct 2026 | mentions 4 | difficulty Medium | frequency Medium

**Source:** reported Pinterest interviews (Sep and Oct 2026). The trend guide ranks this question fourth, and its count rose from 2 to 4 between the two half-year periods.

## Problem

Merchants keep a product catalog on the platform, and those products are used to annotate shoppable pins. A merchant can change the catalog in two ways.

1. **Single update:** The merchant calls `PUT /products/{id}` for one product and waits for the answer. The call has a latency budget of a few hundred milliseconds.
2. **Bulk update:** The merchant uploads a CSV file with up to hundreds of thousands of rows, or a file that holds the whole catalog. The system returns a job id and does the work in the background.

Both ways must end in the same catalog store. Design the two write paths and that shared store. Your answer should cover these points.

1. A merchant can change price, stock, description and images. Merchants send original images, and the server makes the resized copies.
2. Price and stock changes should take effect soon. Image work has lower priority and may finish later.
3. Explain what happens when some rows of a bulk job fail.
4. Explain retries and idempotency on both paths.
5. Explain concurrency control. State exactly what happens when a single update and a bulk update change the same product at the same time.
6. Show how a merchant follows the progress of a bulk job.
7. Choose a database and defend the choice.

## Examples

The source gives this interface data.

| Item | Value |
|---|---|
| Single write | `PUT /products/{id}` |
| Job status | `GET /bulk-jobs/{job_id}` |
| Retry identity of a single call | a `request_id` made by the client |
| Retry identity of a bulk row | `(merchant_id, job_id, row_number)` |

The two exercises below give the source's practice tasks concrete values. The values were written for this bank.

**Exercise A, a race:** Product p1 starts with price 20.00 and the description "Blue mug".

| Time | Event |
|---|---|
| 10:00:00 | The merchant starts bulk job J1. Its row 7 sets p1 to price 18.00 and description "Blue ceramic mug". |
| 10:00:30 | A single call with `request_id` r1 sets the price of p1 to 15.00. |
| 10:00:31 | The client did not see the response, so it sends r1 again. |
| 10:01:00 | A worker applies row 7 of J1 and crashes before it reports success. |
| 10:01:30 | Another worker applies row 7 of J1 again. |
| 10:02:00 | A single call with `request_id` r2 sets the price of p1 to 16.00. |

Give the price and the description after each event, and say which events are true retries.

**Exercise B, two image versions:** The merchant sets image A on p1 and then sets image B. A stock update for p1 arrives between them. The resize job for B finishes first. The resize job for A fails once, is retried and finishes last. Write the condition that lets only the wanted image go live.

## Constraints

| Quantity | Value from the source |
|---|---|
| Merchants | 50,000 |
| Products | 1 billion |
| Writes | from 0 to 100,000 requests per second |
| Reads | about 100,000 requests per second |
| Bulk jobs | about 100 |
| Attribute payload | about 1 KB |
| Original image | 500 KB on average |

- A single update has a budget of a few hundred milliseconds.
- One bad row must not fail the whole job.
- The source does not give the number of images per product, the number of rows in a typical job or the share of rows that change an image.

## Variants

- **Rule-based bulk update:** The merchant sends a selection rule, such as "all products in category X", and one change. There is no file. This form comes from an expanded card in the September report, and that card is a reconstruction.
- **Wider product management system:** The same card adds more features. Merchants create and read products, and they update title, category and custom attributes. They upload, delete and fetch images, list the images of a product, and view the history of attribute changes.
- **Short form:** One candidate reported a one-line prompt. Merchants update product attributes one at a time or in batches, and they upload images.
- **Ads framing:** The trend guide connects the question to the ads catalog, and it says that interviewers ask how the design changes as scale grows.

## Follow-ups

1. How do you make the bulk path reliable when workers, queues or the store fail?
2. What is the partition key of the catalog store, and what is the partition key of the job queue?
3. How do you handle a hot merchant?
4. Is last write wins acceptable here? What does "last" mean when a bulk job runs for 20 minutes?
5. How do you stop an old image from replacing a newer one?
6. How does a merchant learn that a job has finished, and what if the merchant's server is down?
7. How do you size the attribute path and the image path separately?
8. What changes if a bulk update must be all or nothing?
9. What changes if the bulk input is a selection rule and not a file?
10. How does the design change as traffic grows?

The first three are the points that recent loops stressed. The others come from the notes and practice tasks on the source pages.

## Assumptions

| Open point | Choice for this answer |
|---|---|
| Form of the bulk input | It is a CSV file. The rule-based form is a variant that feeds the same workers. |
| Meaning of PUT | A field that is absent stays unchanged, and an explicit null clears an optional field. I would tell the interviewer that PATCH describes this better. |
| Product identity | The merchant's own item code, called the SKU, never changes. The product id is built from the merchant id and a hash of the SKU. |
| Unknown SKU in a file | The row creates the product. |
| Products missing from a whole-catalog file | They stay unchanged by default. A separate replace mode removes them after a safety check. |
| Conflict rule | The newest merchant intent wins for each field. A single update counts from its arrival, and all rows of a job count from the moment the job starts. |
| Same product twice in one file | The later row wins. |
| Stock values | Every update sets an absolute value. The system refuses "minus 3" in a bulk file. |
| What 100,000 writes per second covers | It is the peak of single calls. Bulk rows need extra capacity. |
| Rows per job | A typical large job has 500,000 rows. |
| What "about 100 bulk jobs" means | 100 jobs run at the same time in the worst case. |
| Images per product | One main image. |
| Rows with a new image | 5% of the rows in a job. |
| Freshness | Price and stock reach readers within 5 seconds at the 99th percentile for single updates. New images go live within 1 hour. |
| Atomicity of a job | A job is not atomic. Each row succeeds or fails alone. |
| Regions | Each merchant has one home region for writes. |
| Validation | A row with a bad price, currency or SKU is rejected as a whole row, so no half of it applies. |
