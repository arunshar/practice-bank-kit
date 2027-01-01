# p152: Store a batch of listing images at the same time and report each image's status live

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, Infra Eng | **Level:** not stated | **Round:** phone screen that mixed system design with live coding in Java (the source's stage tag says online assessment) | **Difficulty:** untagged | **Frequency:** single report | **Reported month:** Nov 2025 (last asked 30 Nov 2025) | **Mentions:** 1

**Source:** a reported Apple interview (Nov 2025). Parts of the answer are reused from the Amazon bank (a147), which covers product images for a marketplace. The live status channel and the coding half are new.

## Problem

Design the image upload part of a classified ads site such as Craigslist. A user who writes a listing picks several images and sends them together. The service stores the images in parallel and tells the user about each image as soon as that image is safe.

The service must do five things:

1. **Accept a batch:** One request carries all the images of a listing.
2. **Store in parallel:** A slow image must not hold up the others.
3. **Report each image live:** The user hears about an image when it finishes, without waiting for the whole batch.
4. **Report the batch:** The user gets a final result when every image has either succeeded or failed.
5. **Retry safely:** A failed image can be sent again, and the images that succeeded are not stored twice.

The round had two halves:

- **Design half:** The interviewer spent most of it on how the server tells the client about progress. Be ready to compare WebSocket, long polling and short polling.
- **Coding half:** The candidate then had to write the handler for the uploads on CoderPad, in Java. The image bytes stay in memory. The candidate had to create and manage the threads by hand, and `ThreadPoolExecutor` was not allowed.

**What status means here:** Status is about storage on the server. The browser already knows how many bytes it has sent, so upload progress is a separate matter. Confirm this early.

## Examples

**From the source:** A batch has three images.

| Image | Final status | Detail |
|---|---|---|
| `img-001` | `STORED` | Its storage key is `images/2025/11/img-001.jpg`. |
| `img-002` | `FAILED` | The error is `storage_unavailable`. |
| `img-003` | `STORED` | The source shows only the count for this one. |

The client hears about each image separately. At the end it hears that the batch is complete, with 2 stored and 1 failed.

**Written for this bank:**

| Case | Expected result |
|---|---|
| All images finish before the client starts to listen. | The client still learns every final status. |
| The client sends the same request twice after a timeout. | One batch exists, and each image is stored once. |
| The user retries `img-002`. | Only that image is stored again. |
| A file named `cat.jpg` holds HTML text. | The service refuses the request. |

## Constraints

The source gives these planning figures:

| Item | Figure |
|---|---|
| Daily active users | about 5 million |
| Listings per day | about 2 million, with about 4 images each |
| Images per day | about 8 million, or about 100 per second |
| Peak | about 10 times the average, or 1,000 images per second |
| Average image | about 500 KB |
| Peak incoming data | about 500 MB per second |
| Status delay | about 1 second after the image is safely stored |
| Availability of uploads | 99.9% |
| Durability | An image that is reported as stored must never be lost |

## Variants

1. **Design only:** Stop after the architecture, the status channel and the failure cases.
2. **Coding only:** Write the in-memory upload handler with threads that you create yourself.
3. **Much larger scale:** The image bytes no longer pass through your servers.

## Follow-ups

The source names or implies questions 1 to 10. Questions 11 to 13 were written for this bank.

1. What happens if an image finishes before the client has opened its status channel?
2. Why WebSocket? When would long polling or short polling be good enough?
3. The same upload request arrives twice. What do you do?
4. Three of five images succeed and two fail. What does the user see, and what can they do?
5. Several threads finish at the same moment and share one client connection. What can go wrong?
6. The thread that waits for the workers is interrupted. What should it do?
7. How many threads may one request start?
8. What changes if a batch holds dozens of large images?
9. How do you know that a file is really an image?
10. When do you need a message bus between the workers and the client connections?
11. The server crashes after it accepted the batch and before it stored the images. What does the user see?
12. The load balancer sends the status connection to a different server from the one that holds the batch. What happens?
13. How do you keep one user from filling the service with uploads?

## Assumptions

The source leaves these points open. Each choice was made for this bank.

1. **Batch limit:** A listing has 1 to 20 images, and each image has at most 10 MB.
2. **Formats:** The service accepts JPEG, PNG and HEIC. The code sketch checks only JPEG and PNG.
3. **Bad file:** One invalid file rejects the whole request before anything is stored. The source makes the same choice.
4. **Storage time:** Writing one image to the object store takes about 200 ms.
5. **Repeated requests:** A request key belongs to one user and is remembered for 24 hours.
6. **Listening time:** A client keeps its status connection open for about 30 seconds on average.
7. **Regions:** One region with three zones is enough at this scale.
8. **Viewing:** Showing the images to other users, resizing them and checking them for banned content are separate steps. The answer covers them briefly.
9. **Coding half:** The handler keeps the bytes in memory for good, and it must not use an executor or another ready-made pool.
