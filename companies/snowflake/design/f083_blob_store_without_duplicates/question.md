# f083: S3-style blob storage with deduplication

**Metadata:** kind system-design | topic ML system design | roles SWE | level not shown | round 60 minutes (the May 2026 guide places system design in the onsite) | reported month May 2026 (date of the guide, because the listing card shows no month) | mentions 1 | difficulty not shown | source: a reported Snowflake interview (May 2026)

**Record status:** The source shows only a title, a one-sentence summary and a few tags. Text that was added for practice is marked as such below.

## Problem

Design a service that stores files as blobs, in the style of Amazon S3. The scope is smaller than the real S3, so you do not have to cover every S3 feature.

The main goal is lower storage cost. When the same file is uploaded more than once, the service should avoid keeping a second copy of its bytes.

The visible tags on the listing are distributed systems, storage, hashing and deduplication. Two more tags are hidden.

The May 2026 guide adds general advice about design rounds at this company. Interviewers ask in depth about topics such as lock contention, replicas and sharding. They may also ask for pseudocode that takes and releases a lock, so a diagram alone is not enough.

## Examples

The source shows no example. This table was written for practice, and it follows the choices in the Assumptions list. All three buckets belong to one account.

| Step | Call | Result | Copies of the 100 MB content |
|---|---|---|---|
| 1 | `PUT photos/a.bin` with 100 MB of content X | `200`, etag `x1` | 1 |
| 2 | `PUT backup/b.bin` with the same content X | `200`, etag `x1` | 1 |
| 3 | `GET backup/b.bin` | the 100 MB of content X | 1 |
| 4 | `DELETE photos/a.bin` | `204` | 1, because `backup/b.bin` still needs it |
| 5 | `GET backup/b.bin` | the 100 MB of content X | 1 |
| 6 | `PUT backup/b.bin` with new content Y | `200`, etag `y1` | X now has no owner and becomes garbage |
| 7 | Cleanup starts to remove X while a client runs `PUT logs/c.bin` with content X | `200`, and a later `GET` returns all of X | 1 after cleanup ends |

A copy here means one logical copy. The replicas or coded fragments that protect it from disk failure are extra.

## Constraints

- The service stores and returns files under names, like S3 with a smaller feature set.
- Identical files must not take up space twice, because cost is the main goal.
- The round lasts 60 minutes.
- The source gives no data size, request rate, duplicate rate, file size limit, latency target or durability target. Ask for them, and state your own numbers if the interviewer leaves them open.

## Variants

The source shows no variant. These practice variants change one decision each:

1. **Chunk-level deduplication:** Files are large and similar but not identical, such as daily backups.
2. **Deduplication across accounts:** Two unrelated customers upload the same file, and the service wants to store it once.
3. **Existing data:** The store already holds 10 PB without deduplication, and it must be cleaned up without downtime.

## Follow-ups

The source shows no follow-ups. These practice follow-ups come from the tags, the open points of the record and the guide:

1. Do you compare whole files or chunks, and why?
2. Which hash do you use, and what happens if two different files have the same hash?
3. Two clients upload the same new file at the same moment. What happens?
4. One client deletes the last name of a file while another client uploads the same file. Write the code, with its locks, that keeps the data safe.
5. Why not keep a simple reference counter?
6. The server crashes in the middle of an upload. What is left behind, and who removes it?
7. Can the client skip the upload when the server already has the file? What can go wrong?
8. Do you deduplicate across customers? What does that change for security, encryption, deletion and billing?
9. One file is uploaded millions of times. What becomes hot?
10. How do you hash a 1 TB file that arrives in parallel parts?
11. What happens when the deduplication index is down?
12. How do you know that deduplication is worth building?
13. How do you deduplicate data that is already stored?

## Assumptions

None of these values came from the interviewer.

| Open point | Choice |
|---|---|
| Unit of deduplication | Whole files. Chunk-level deduplication is a variant. |
| Scope of deduplication | Inside one account, across all of its buckets. Sharing across accounts is a variant. |
| Operations | `PUT`, `GET` with byte ranges, `HEAD`, `DELETE`, `COPY`, `LIST` by prefix, and multipart upload |
| Left out | Object versions for users, lifecycle rules, static websites, events and cross-region copies |
| Objects | Immutable. A second `PUT` to the same name replaces the object. |
| Delete rule | A name disappears at once. The bytes go away only after no name uses them and a waiting period has passed. |
| Data size | 2 billion objects with an average of 5 MB, so 10 PB before deduplication |
| Duplicate share | 30% of the bytes and 30% of the objects. This is a guess that must be measured. |
| Object limit | 1 TB |
| Small objects | Files under 16 KB skip deduplication |
| Traffic | 100 `PUT` per second on average and 500 at peak. 5,000 `GET` per second at peak. |
| Consistency | A read or list after a successful write or delete sees that change |
| Region | One region with three availability zones |
| Durability target | 11 nines per year for committed objects, and no loss when one zone is lost |
| Availability target | 99.95% |
| Trust | The service holds the encryption keys, so it can read and hash the content |
| Language for pseudocode | Python style, because the source names no language |
