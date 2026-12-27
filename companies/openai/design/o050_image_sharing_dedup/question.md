# o050: Image storage and sharing with content deduplication

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen and onsite system design | **Reported:** Nov 2026 | **Mentions:** 4 (2 in the Aug to Oct 2026 trend table) | **Difficulty:** medium | **Frequency:** medium

**Source:** a reported OpenAI interview (Nov 2026). The suggested approach and the follow-up answers were collapsed in the source, so the answer in this bank is original work.

## Problem

Build a service where people store and share pictures. The service has three user actions:

1. **Upload:** A user adds an image and receives an identity for it.
2. **View or download:** A user later opens the image through that identity. The identity belongs to the product and is separate from the content hash.
3. **Delete:** A user removes an image.

The special requirement is deduplication. When several people upload exactly the same bytes, the system keeps a single stored blob. A SHA-256 digest of the content identifies that blob. You must say which component computes the digest, at what moment, and where the digest is saved.

Your design should also cover these points:

- Image metadata and image bytes live in different stores. Explain how you keep the two lifecycles in step.
- Uploads can be large, and they can stop halfway. Two clients can also upload the same content at the same moment. Parts of the system can fail during any step.
- One user may delete an image while other users still refer to the same content. State what happens to the shared blob.

## Examples

The source gives no examples. I wrote these cases to fix the expected behavior.

| Case | Events | Expected result |
|---|---|---|
| Shared content | Ana uploads a file and gets `img_1`. Ben uploads the same bytes and gets `img_2`. | There are two image records and one blob. |
| One delete | Ana deletes `img_1`. | `img_1` returns 404. `img_2` still works, and the blob stays. |
| Last delete | Ben then deletes `img_2`. | `img_2` returns 404 at once. The blob is removed soon after, without waiting for a sweep. |
| Same moment | Ana and Ben finish identical uploads together. | Both succeed. One set of bytes is kept, and the other set is removed. |
| Broken network | A client sends 5 of 13 parts and loses its connection. | The client later sends only the 8 missing parts. |
| Wrong hash | A client claims hash `H` and sends bytes with a different hash. | The upload is rejected, and content `H` is not touched. |
| Upload against delete | Cy uploads the same content while Ben's last delete is in progress. | Cy's image works. The old cleanup cannot remove the bytes that Cy's image needs. |

## Constraints

- **Content identity:** The digest must be SHA-256.
- **Storage:** Identical content must be stored once, across all users.
- **Not specified:** The source gives no traffic, file size, latency, retention or privacy figures. Ask for them or propose your own.

## Variants

The source reports no variants.

## Follow-ups

The source lists two follow-ups:

1. The last user who refers to an image deletes it. How do you guarantee that the blob goes away promptly and does not wait for a periodic sweep?
2. Describe the upload to the object store in detail.

The preparation notes in the source suggest these exercises, so treat them as likely probes:

3. Draw four separate sequences: a normal upload, a concurrent duplicate upload, a failed upload and the deletion of the last reference.
4. Explain the consistency boundary between the metadata store and the object store, and the recovery from a partial failure.
5. Write a race table for two uploads with one hash and for an upload against a delete. Give the retry or cleanup action for each operation that loses.

I added these practice follow-ups:

6. Can the client skip sending the bytes when the server already has them?
7. One image is uploaded by a million people. What becomes slow?
8. What changes if the metadata database cannot run a transaction across shards?
9. How would you support near-duplicate images, such as a resized copy?
10. How do you remove illegal content that many users have uploaded?

## Assumptions

Each choice settles a point that the source leaves open.

1. **Volume:** Users upload 20 million images per day, view 400 million per day and delete 2 million per day.
2. **Peak:** Peak traffic is five times the daily average.
3. **Size:** The average image is 3 MB, and the maximum is 100 MB.
4. **Duplicates:** 30% of uploaded bytes match content that is already stored. Measure this figure before you rely on it.
5. **Hash:** The client may send a digest as a claim. The server side always verifies the digest from the received bytes before it commits.
6. **Identity:** Each upload creates a new random image ID, even when one user uploads the same file twice. Each image record is one reference.
7. **Equality:** Only byte-identical files are duplicates. A resized or re-encoded copy is different content.
8. **Privacy:** The service never tells a user that another user has the same content.
9. **Sharing:** An image is private to its owner by default. The owner can create a link that lets its holder view the image, and can revoke that link.
10. **Delete meaning:** There is no trash folder. The API denies new access as soon as the delete commits. A signed address that was already issued can work for up to 5 minutes.
11. **Prompt removal target:** 99% of unreferenced blobs leave the live object store within 60 seconds of the last delete.
12. **Availability:** The target is 99.99% for views and 99.9% for uploads.
13. **Consistency:** A user reads their own writes. Metadata writes are strongly consistent.
14. **Out of scope:** Editing, feeds, search and video are out of scope.
