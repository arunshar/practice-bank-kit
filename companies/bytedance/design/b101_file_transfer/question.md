# b101: File upload and download service for companies

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, likely on AI agent infrastructure | **Level:** not stated | **Round:** round 1 with the hiring manager, AI-enabled | **Reported month:** Aug to Sep 2026 | **Mentions:** 2 (one report, and a second candidate who had the same questions) | **Difficulty:** not stated

**Source:** a reported ByteDance interview (Aug to Sep 2026). The report confirms only the topic. The detailed requirements and every number below come from an expanded version of the question, so treat them as a practice brief.

## Problem

Companies want a shared drive for their employees. Design the service behind it. It must take files in, keep them safely, and give them back to the people who are allowed to read them.

The service has these requirements:

- **Upload:** A single file can be as small as 1 KB or as large as 100 GB. A client can send several parts of one file at once. It can retry a part that failed, and it can continue an upload that was interrupted.
- **Download:** A user asks for a finished file by its file ID or opens a share link. Large files can be fetched in byte ranges or in several parallel pieces. A content delivery network (CDN) should make delivery faster.
- **Completeness:** A reader can see a version only after its whole upload has finished. A partly uploaded version is never visible.
- **Metadata:** The service records each file's name, size, MIME type, owner, creation time, checksum, version and access policy.
- **Access:** A file can be private. A share link stops working after its expiry time.
- **Versions:** A new upload over an existing file does not destroy the old content. Older versions stay recoverable for a retention period.
- **Storage:** The bytes live in object storage. You choose the metadata store.

Your design should cover the API, the data model, the upload flow and the download flow. It should also explain how parts are joined and checked, how the service scales, how it survives failures, and how it is secured.

The round is reported as AI-enabled. You may be asked to explain the design first and then build part of it live with an AI tool while you share your screen.

## Examples

The sources give no examples. These three cases were written for this bank, and they show the expected behavior.

| Case | Events | Expected result |
|---|---|---|
| Resume | A client uploads a 100 GB file in 64 MiB parts, which makes 1,491 parts. The network drops after 900 parts have been stored. | The client asks which parts exist, sends the other 591, and completes the upload. It does not resend the first 900. |
| Overwrite | `plan.pdf` has version 1. A user starts to upload version 2, and a colleague downloads the file before that upload finishes. | The colleague gets all of version 1. After version 2 commits, new downloads get version 2, and version 1 stays recoverable. |
| Expired link | A share link expires at 12:00. One person opens it at 11:59 and another opens it at 12:01. | The first person gets the file. The second person gets an error that does not reveal the file's name or owner. |

## Constraints

- The file size runs from 1 KB to 100 GB.
- The peak load is 100,000 upload sessions at the same time.
- Download traffic is much larger than upload traffic. The brief gives no ratio.
- The report does not confirm these numbers, so state them aloud and ask the interviewer to agree.

## Variants

The sources show one design question and one related listing.

1. **Design only:** You draw and defend the full service, as described above.
2. **Design and build with AI:** A trend listing from the same period names a file upload and download task built with an AI tool. It shows only a title and keywords. A reasonable reading is that you explain the design first, and then build a small working part live. The sources do not confirm the deliverable.

## Follow-ups

The sources report no follow-ups. The questions below were written for this bank as likely probes.

1. The object store has joined the parts, and then your service crashes before it updates the metadata. What does the reader see, and how do you recover?
2. A client keeps an old signed upload URL and uses it after the file has been committed. Can it change the content?
3. Two employees overwrite the same file at the same time. Which version wins?
4. An administrator removes a user's access while that user is downloading a 100 GB file. When does the download stop?
5. How do you verify a 100 GB file without reading all of it again?
6. Can you store identical files only once? What does that reveal about other companies?
7. One company starts a migration and opens 50,000 sessions. How do you protect the other companies?
8. A whole region goes down. What do you lose, and how long does recovery take?
9. You have 30 minutes and an AI coding tool. Which part do you build, and how do you check its output?

## Assumptions

| Open point | Choice |
|---|---|
| What counts as an upload session | It is an upload that is actively sending bytes. This is the worst case for bandwidth. |
| Speed of one session | The average is 1 MB/s (8 Mbps). |
| Average file size | It is 20 MB, because most office files are small. Files near 100 GB are rare. |
| Peak against average load | The peak is 5 times the daily average. |
| Download to upload ratio | It is 10 to 1, both in bytes and in requests. |
| Units | GB, TB and PB are decimal. MiB is binary and is used only for part sizes. |
| Unfinished uploads | A session expires after 7 days. |
| Retention of old versions | It is 30 days by default, and each company can change it. A legal hold stops deletion. |
| Concurrent overwrites | The client names the version it started from. A mismatch returns a conflict, and the uploaded bytes are kept until the user decides. |
| Malware scanning | A version must pass a scan before it becomes current. A company can choose to relax this. |
| Object store features | It offers multipart upload, signed URLs, checksums on each part, conditional writes, and strong read-after-write consistency. |
| Availability target | It is 99.95% for the metadata path. |
| Regional failure | Each company has one home region. The targets are at most 1 minute of lost metadata and 30 minutes to recover. |
| Out of scope | The design leaves out live co-editing, full-text search, desktop sync and previews. |
| Deliverable in an AI-enabled round | It is a design talk first, and then a small runnable version of the upload and commit path with tests. |
