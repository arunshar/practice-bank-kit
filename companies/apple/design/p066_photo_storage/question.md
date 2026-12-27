# p066: iCloud photo storage

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer (full time) | **Level:** ICT4 | **Round:** onsite 2, system design (virtual onsite) | **Difficulty:** untagged | **Frequency:** untagged | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026). The candidate interviewed with a storage team and not with the photo product team. The candidate also said that the round felt close to a general object storage design.

## Problem

Design the backend and the sync protocol for a personal photo library, in the style of iCloud Photos. A user takes photos and videos on one device. The service backs them up, and the user can then see and fetch them on every other device.

The service has these functions:

1. **Upload:** Photos and videos reach the service reliably. An interrupted upload continues from where it stopped, failed requests are retried, checksums catch damaged data, and the same content is not stored twice.
2. **Browse and view:** A user scrolls a timeline of small previews and opens the original photo or video.
3. **Download and delete:** A user can save a copy of an item to a device or remove the item.
4. **Sync:** New items, changes and deletions on one device appear on the user's other devices.
5. **Separate stores:** Descriptive data lives apart from the media bytes. It covers the owner, albums, capture time, access rights and the version of the stored object.
6. **Storage tiers:** Often used data and rarely used data live on different tiers. The split weighs read latency, cost and durability.

Your answer should walk through the APIs, the data model, the upload and download paths, sync, the storage layer, capacity, failure handling and observability.

## Examples

The report shows no examples. These cases were written for this bank to make the expected behavior concrete.

| Case | Input | Expected behavior |
|---|---|---|
| Interrupted video | A 60 MB video is split into eight parts. The phone loses its network after part 5. | The phone later sends only parts 6, 7 and 8. The item appears once. |
| Same photo again | A user imports a photo that is already in the library. | The service stores no second copy of the bytes. |
| Lost reply | The final upload call succeeds, but the phone never gets the reply and calls again. | The second call returns the same item and creates nothing new. |
| Offline delete | A tablet is offline for two weeks. The user deletes 40 photos on the phone. | The tablet removes those 40 photos when it reconnects, and it does not upload them again. |
| Old video | A user opens a video from four years ago. | A preview shows at once, and the original follows from the cheaper tier. |

## Constraints

The report gives requirements in words and no numbers.

- The scale is very large.
- The mix holds many small files and some large videos.
- The service must be highly available, and stored media must be highly durable.
- You must choose and defend the consistency rules.
- Browsing is sensitive to latency.

Ask the interviewer for traffic, sizes and targets, or propose your own.

## Variants

1. **Full prompt:** This is the version above.
2. **Short version from the candidate:** The discussion covered five topics. They were photo upload and download, separate stores for metadata and bytes, object storage ideas, sync across devices, and the handling of hot and cold data.
3. **Object storage focus:** The candidate compared the round to a general object store design. Be ready to spend more time on data placement, erasure coding, small file packing and repair. The related entry is p057.

## Follow-ups

The report lists no follow-ups. These likely ones were written for this bank.

1. How do you prove that a multipart upload is intact without reading the whole file again?
2. What happens if the service crashes after the bytes are stored and before the metadata is written?
3. A device returns after a year offline. How does it catch up, and how do you stop it from restoring deleted photos?
4. Two devices change the same photo while offline. Which change wins?
5. When may the phone delete its local original to free space?
6. How do you store billions of tiny thumbnails efficiently?
7. How do you decide when an original moves to the cold tier, and what does the user see when it is read again?
8. Should you deduplicate across users?
9. What changes if the library is end-to-end encrypted?
10. A user signs in on a new phone with a 200 GB library. What does the phone download first?

## Assumptions

Each item settles a point that the report leaves open.

- **Users:** The service has 500M users, and 200M of them open the library each day.
- **Uploads:** Users add 3 items per day on average. 95% are photos of 3 MB, and 5% are videos of 60 MB.
- **Peak:** Peak traffic is 3 times the average.
- **Devices:** Each user has three devices, so a change must reach two others.
- **Largest item:** One item can be up to 50 GB.
- **Latency targets:** A page of cached thumbnails loads in under 200 ms at p95. A new photo on Wi-Fi reaches an online device in under 10 seconds at p95.
- **Durability and availability:** The targets are 11 nines of yearly durability for originals and 99.99% availability for browsing.
- **Consistency:** One library has one ordered history in its home region. A device sees its own committed writes, and other devices converge a little later.
- **Visibility:** An item appears on other devices only after its original is verified and durable.
- **Deduplication scope:** The service removes duplicates inside one library and never across users.
- **Deletes:** A deleted item stays recoverable for 30 days. Its bytes are then removed, and a small delete record stays for 180 days.
- **Edits:** An original never changes. An edit creates a new version that points to the same original.
- **Sharing:** The prompt mentions permissions, so the data model supports shared albums with viewer and contributor roles. Public links and social features are out of scope.
- **Encryption:** The service holds the keys in the base design. The end-to-end encrypted version is a follow-up.
- **Out of scope:** Face recognition, content search and memories are left out. The metadata change feed could supply them later.
- **Hint text:** The source gave no hint text, so this entry cannot include it.
- **Mentions:** The trend table lists one object storage design for Aug 2026. It appears to be this report, so the count stays at one.
