# p057: File sync and object storage

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** untagged | **Round:** phone screen and onsite system design, 60 minutes | **Difficulty:** medium | **Frequency:** medium | **Reported:** Nov 2026 | **Mentions:** 3

**Source:** a reported Apple interview (Nov 2026). The file sync version is described in full. The object storage version is named in a one-line summary only.

## Problem

Design a service that stores people's files and keeps them the same on all of their devices. A user installs a desktop client, which watches one local folder. When the user saves a file into that folder, the file should show up on the user's other devices a few seconds later.

The service has five functions:

1. Users can upload and download files as large as several GB from desktop, mobile and web clients.
2. A change on one device reaches the user's other devices within seconds.
3. Users can share a file or a folder with other people and grant either read access or read and write access.
4. Users can restore an older revision of a file within a set retention window.
5. Two people, or two devices, can edit the same file while offline. When those edits collide, the service keeps both versions and saves one as a "conflicted copy".

Spend most of the time on three areas. They are how sync works, how the system avoids storing or sending the same block twice, and how a shared folder stays consistent across devices.

## Examples

These cases describe the behavior that the design must support.

| Case | Input | Expected behavior |
|---|---|---|
| Small edit | A user changes 10 KB inside a 1 GB file. | The client sends only the part that changed, and peers fetch only that part. |
| Partly known file | `/projects/report.docx` is 9,500,000 bytes, and the service already stores most of its content. | The client sends only the missing content and then publishes the new revision. |
| Device catches up | A device last saw change 9,817,234 of folder 123. The folder is now at change 9,817,301. | The device learns that `/a.txt` was added, `/b.txt` was modified and `/old/c.txt` was deleted. It then records 9,817,301 as its position. |
| Collision | Two people edit the same revision of `report.docx` offline on 21 Apr 2026, and Alice reconnects second. | The first edit keeps the name. Alice's edit appears on every device as `report (Alice's conflicted copy 2026-04-21).docx`. |
| Large share | A user shares a 50 GB folder with a coworker. | Access is granted at once, and the service copies no file bytes. |
| Preview | A user opens the first page of a 500 MB PDF. | The client reads only the bytes that the page needs. |

## Constraints

| Item | Value |
|---|---|
| Durability | 99.999999999% (11 nines) |
| Sync latency | p95 under 5 seconds from save on one device to visible on another, for files of a few MB |
| Metadata and notification availability | 99.99% |
| Bulk transfer availability | 99.9% |
| Users | 500M total and 100M active per day |
| Changes | 50 new or changed files per active user per day |
| Change rate | 5B per day, about 60K per second on average and about 500K per second at peak |
| File size | 500 KB median and 10 MB mean, because photos and videos form a long tail |
| New data before savings | About 2.5 PB per day at the median size. About 50 PB per day is a loose upper bound at the mean size. |
| Savings from deduplication and compression | 2x to 4x, with documents saving more than media |
| Stored data | Hundreds of PB |
| Metadata load | Millions of operations per second, mostly from clients that are idle and checking for changes |

## Variants

1. **File sync service:** This is the version above, and the report works through it in full.
2. **Object storage service:** Design an S3-style store with buckets, keys and immutable objects. The report names this version but gives no requirements for it.
3. **Storage fundamentals:** A storage team may ask about the basics under either design. The report names this theme without listing the questions. Likely areas are replication, erasure coding, checksums, repair and garbage collection.
4. **Phone screen version:** Keep the requirements to four or five points. The report says that the object storage team cares most about upload, download and sync. Offer sharing and version history as extra scope if time allows.

## Follow-ups

1. What is the full latency budget from a save on one device until a peer sees the change? List every network step.
2. Why would you address blocks by a hash of their content?
3. Why push changes over a WebSocket and not let clients poll?
4. Why shard the metadata by namespace (one personal or shared root folder) and not by file?
5. How exactly does the service detect and resolve a conflict? Why are CRDTs and operational transforms a poor fit here?
6. How do you delete unused blocks safely when many files share them?
7. Which layer becomes the bottleneck first, and how do you fix each layer?
8. What does a user still have when block storage, the notification service or a whole region fails?
9. What can an attacker learn from deduplication across users, and how do you stop it?

## Assumptions

- **Scope:** The answer designs Variant 1 in depth and gives a shorter design for Variant 2. Live co-editing inside a document is out of scope.
- **Block size:** A block is at most 4 MB, which is the size the report uses.
- **Devices:** Each active user has three devices, and two of them are peers that must receive a change. The report gives no device count.
- **Connections:** 100M devices are connected at the peak. The report gives no figure.
- **Savings factor:** The storage arithmetic uses 3x, the middle of the reported range.
- **Retention:** Old revisions and deleted files stay restorable for 30 days. The report says only that the window is configured.
- **Commit shape:** The reported commit call is named as a batch, but its example body holds one file. The answer accepts a list of up to 1,000 entries, and each entry succeeds or fails alone.
- **Folder permissions:** A grant on a folder covers everything below it. The owner alone can invite others in the first version.
- **Conflict winner:** The first commit that reaches the server keeps the original name. Client clocks never decide the winner.
- **Delete against edit:** An edit wins over a delete that did not know about it, so no work disappears.
- **Consistency:** A namespace is strongly consistent in its home region. Other regions receive copies later.
- **Encryption:** Data is encrypted in transit and at rest with keys that the service holds. End-to-end encryption is covered as a trade-off because it limits deduplication across users.
- **Mentions:** The trend guide lists three mentions in the earlier six months and one in the latest six, dated Aug 2026. That last one appears to be the photo storage report, which is p066, so this entry counts three. The question page itself gives Nov 2026 as the last date.
