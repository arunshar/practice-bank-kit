# m093: File sharing service

**Kind:** system-design | **Topic:** ML system design | **Role:** Production Engineer | **Level:** IC4 | **Round:** onsite system design | **Reported month:** Aug 2026 (the report tags the interview period as Oct to Dec 2025) | **Mentions:** 1 | **Source:** a reported Meta interview (Aug 2026)

## Problem

The interviewer asks you to design file sharing. The candidate's own note is only that short, so expect to set the scope yourself. The fuller brief below comes from an expanded write-up of the question, and it may hold more detail than the interviewer gave.

Design a cloud drive in the style of Dropbox or Google Drive. People store files in it, arrange them in folders, and share both with others.

**What users can do:**

1. A user can upload a file of any type. The user can create, move and delete files and folders inside a personal namespace.
2. A user can download every file that the user is allowed to access.
3. A user can share a file or a folder with named people. Each person gets one of three roles.
   - A viewer can look at the content and download it.
   - An editor has the viewer's rights. An editor can also upload new versions, and can add or change content in a shared folder.
   - An owner controls everything, including the sharing settings and deletion.
4. A user can share through a link. A link may be open to anyone, may work only for invited people, or may stop working at a set time.
5. A file keeps its older versions after a new upload, and a user can bring an older version back.
6. Access granted on a folder reaches everything below it. You must explain what happens when a child item has its own explicit permission that differs from the inherited one.
7. Very large files must work in both directions, and a broken transfer must be able to resume.

**What you should present:**

1. Show the main APIs, the components, and the data models for metadata, file objects, versions and permissions.
2. Walk through the upload, download, sharing and authorization flows.
3. Explain how multipart upload, resume, deduplication and versioning work.
4. Defend your decisions on scale, availability, consistency and security.
5. Name the main bottlenecks, the trade-offs, and how the system would change later.

## Examples

The report gives no example inputs or outputs.

## Constraints

- The service has tens of millions of users.
- The metadata runs to billions of records, and the stored files add up to petabytes.
- Stored files must survive hardware failures and stay available almost all the time.
- A permission change must take effect quickly. A person whose access was removed must not keep it for long.
- Application servers must not limit the speed of large uploads and downloads.
- The report gives no numbers for latency, file size, request rate or availability.
- System design rounds usually last 45 minutes.

## Variants

The report shows no variant. A separate trend listing from the same month has the same title with the keywords file sharing, storage and sync. It has no further detail, so treat device sync as a possible direction.

## Follow-ups

The report shows no follow-up from the interviewer. The brief itself asks for bottlenecks and future changes. These practice follow-ups were written for this bank, and nobody reported them:

1. A user loses access while a 10 GB download is running. What happens to that download?
2. Someone revokes access on a folder with 10 million descendants. How long does it take to apply?
3. Two editors upload a new version of the same file at the same time. What does each of them see?
4. The server crashes after the bytes are stored and before the version is recorded. How does the system recover?
5. A public link to a 100 MB file becomes popular. Which component overloads first?
6. How would you add a desktop client that keeps a local folder in sync?
7. Uploads began to fail for 5% of users ten minutes after a deploy. How do you find the cause?

## Assumptions

1. **Users:** There are 50 million registered users, and 10 million are active each day.
2. **Content:** Each user has 100 items on average, and the average file is 1 MB.
3. **File size limit:** One file can be up to 50 GiB.
4. **Sync:** Version 1 covers web and API access. Device sync is a planned extension, because only the keyword list mentions it.
5. **Ownership:** Every item belongs to the namespace that holds it. A file that an editor adds to a shared folder belongs to the folder's owner, and the system records who created it.
6. **Override rule:** The closest explicit entry for a person or group replaces the inherited entry for that same person or group. A folder can also stop inheritance completely.
7. **Deny rules:** Version 1 has no separate deny rule. Stopping inheritance and granting access again covers the need.
8. **Links:** Expiry can be added to any link. A link gives viewer access only.
9. **Revocation target:** The API refuses new requests as soon as the revocation commits. A signed URL that was already issued stops working within 60 seconds.
10. **Deletion:** Deleted items can be recovered for 30 days.
11. **Versions:** The system keeps the last 100 versions or 30 days of versions, whichever is larger.
12. **Availability:** The target is 99.95% for the metadata API. The storage layer is designed for eleven nines of yearly object durability.
13. **Concurrent edits:** The service stores opaque files. Live editing of one document by several people is out of scope.
