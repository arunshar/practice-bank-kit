# i043: Design blob storage with upload, download and delete

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite, first of two design rounds | **Difficulty:** untagged | **Reported month:** Aug 2026 | **Mentions:** 1

**Source:** a reported Pinterest interview (Aug 2026). The report gives the task in one line only. The candidate said that the topic was unfamiliar and that the answer stayed broad, so depth is the thing to prepare. A trend list names the same task as an S3-style blob store.

## Problem

Design a service that stores blobs, which are opaque files such as images, videos and backups. The service does not look inside a blob. It must support three operations:

1. **Upload:** A client sends bytes under a name, and the service keeps them.
2. **Download:** A client gives the name and gets the same bytes back.
3. **Delete:** A client removes the blob, and later downloads no longer find it.

The comparison point is Amazon S3. You are designing the storage service itself, so you may not use an existing object store as a building block.

## Examples

The report gives no example. These cases were constructed for this bank, and they fix the expected behavior.

| Case | Request | Expected result |
|---|---|---|
| Upload | `PUT /pins/img/42.jpg` with 1 MB of bytes | 200 with an ETag, after the bytes are durable |
| Read after write | `GET /pins/img/42.jpg` right after that reply | 200 with exactly those bytes |
| Partial read | `GET` with `Range: bytes=0-65535` | 206 with the first 64 KB |
| Overwrite | A second `PUT` to the same name during a `GET` | The reader gets all old bytes or all new bytes, and never a mix |
| Delete | `DELETE /pins/img/42.jpg`, then `GET` | 204, then 404 |
| Repeated delete | The same `DELETE` again | 204 again |
| Failed upload | The client disconnects at 60% | No object appears, and the space is reclaimed later |

## Constraints

The report gives no sizes, traffic, durability target or consistency rule. The candidate must ask or propose them. The Assumptions section holds the values that the answer uses.

## Variants

1. **Three-operation version:** This is the version in the onsite report. It asks for upload, download and delete only.
2. **S3-style version:** The trend list uses the S3 name for the same task. Buckets, listing, versioning and multipart upload are natural extensions, but neither source asks for them.
3. **Related bank question:** i040 covers a file upload service for companies, which sits on top of a blob store. This question asks for the layer below it.

## Follow-ups

The report lists no follow-ups. These are likely ones, written for this bank.

1. How do you handle a 100 GB upload over an unreliable network?
2. How do you store billions of small images without wasting disk seeks?
3. Would you use replication or erasure coding, and what does each cost?
4. When does a delete take effect, and when are the bytes really gone?
5. What happens if a server crashes between writing the bytes and writing the metadata?
6. How do you handle one blob that suddenly gets a huge number of reads?
7. How would you add listing by prefix and object versions?
8. How do you survive the loss of a zone, and then of a region?
9. How do you detect silent disk corruption?
10. How do you stop one tenant from slowing down the others?
11. How do you handle clients that upload or download very slowly?

## Assumptions

Each value is my choice, because the source leaves it open.

1. **Object size:** The mean is 1 MB and the median is about 100 KB. The largest object is 5 TB.
2. **Traffic:** Clients upload 500M objects, download 5B objects and delete 50M objects per day. The peak is 3 times the average. Downloads are counted after a CDN has absorbed most public reads.
3. **Durability:** The design target is 99.999999999% (11 nines) per object per year.
4. **Availability:** The target is 99.99% for reads and writes in one region with three zones.
5. **Consistency:** A read that starts after a successful upload or delete sees that change. This holds at the service itself. A CDN copy can be stale for a short, bounded time.
6. **Mutability:** Stored bytes never change. An overwrite creates a new version, and the last commit wins.
7. **Naming:** An object is named by a bucket and a key. Folders are only a naming habit inside the key.
8. **Listing and versioning:** They are out of scope for the first design. The index layout keeps them possible.
9. **Delete:** The object disappears at once. Its bytes become unreadable for everybody within 30 days, and the disk space is reclaimed later.
10. **Access:** Buckets are private by default, and a signed URL grants short access to one object.
11. **Regions:** The first design serves one region. Cross-region copies are a follow-up.
