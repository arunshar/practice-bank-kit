# a147: Seller product image upload

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** SDE L6 | **Round:** phone screen, after two behavioral questions | **Reported:** Aug 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** not tagged

**Source:** a reported Amazon interview (Aug 2026). The candidate recorded only a one-line prompt. The list of areas below comes from an expanded version of the question that the source shows under the report, so the interviewer may not have listed them aloud.

## Problem

Sellers on a large marketplace need to add pictures to the products they list. A product can have one picture or several. Shoppers anywhere in the world must then see those pictures quickly and reliably. Design the system behind this, from the seller's upload to the shopper's screen.

Your design should cover these areas:

1. Describe the upload API and the steps that a seller's client follows.
2. Explain how the system handles a large file, a failed request and an upload that stops halfway and later resumes.
3. Choose where image bytes live, where image metadata lives, and how an image is tied to its product.
4. Describe the background work on each image. It includes format conversion, compression, thumbnails and a content policy check.
5. Explain how images reach shoppers around the world and how they are cached.
6. Cover authorization, idempotency, availability, scaling and observability.

## Examples

The source gives two naming patterns and no worked example.

| Item | Pattern |
|---|---|
| Storage key of an original file | `sellerId/productId/imageId/original` |
| Public address of one resized copy | `/images/{imageId}/v{version}/800.webp` |

I wrote the two examples below to fix the expected behavior.

**Example 1 (mine), a dropped connection:**

| Step | Event | Expected result |
|---|---|---|
| 1 | Seller `s1` starts a 100 MB upload for product `p9` | The system returns image ID `i7` |
| 2 | The connection drops after 60 MB | The bytes that were fully received are kept |
| 3 | The client reconnects ten minutes later | It sends only the missing bytes, still under `i7` |
| 4 | The client reports completion twice | One image exists, and both calls return the same result |

**Example 2 (mine), a replaced main picture:** Product `p9` shows picture `i3`. The seller uploads `i7` to replace it. Shoppers keep seeing `i3` until `i7` passes every check. If `i7` is rejected, `i3` stays and the seller sees the reason.

## Constraints

- **Scale:** The numbers of sellers, products and images are all very large. The source gives no figures.
- **Traffic:** Many uploads and many reads happen at the same time.
- **Read latency:** Shoppers need low latency. The source gives no target.
- **Not specified:** The source sets no maximum file size, image count, accepted format or moderation rule. Ask about each one.

## Variants

No separate variant was recorded. The trend guide lists the same August 2026 question under the keywords seller image upload, storage and processing pipeline.

## Follow-ups

No follow-up was recorded. These practice follow-ups are mine, and `answer.md` answers each one:

1. A seller imports one million images in an hour. How do other sellers stay unaffected?
2. A picture passed moderation and must now be removed everywhere. How fast can you do that?
3. The team adds a new image format. How do you convert ten billion existing images?
4. A seller changes the file after it was approved. Can the new bytes reach a shopper?
5. Many sellers upload the same manufacturer photo. Should you store it once?
6. An entire region fails. What still works?
7. Would you create resized copies on demand when a shopper asks for them?

## Assumptions

The source leaves these points open. The answer uses the choices below.

1. **Volume:** Sellers upload 50 million new images per day. The store already holds 10 billion images.
2. **Reads:** Shoppers request 20 billion images per day.
3. **Peak:** Peak traffic is five times the daily average for both uploads and reads.
4. **File size:** The average original is 4 MB, and the maximum is 100 MB.
5. **Formats:** Sellers send JPEG, PNG, WebP or HEIC. SVG is refused because it can carry scripts.
6. **Images per product:** A product holds at most 20 images in a chosen order, and one is the main image.
7. **Resized copies:** Each image gets 5 widths in 3 formats, which makes 15 copies.
8. **Processing target:** 95% of images that need no human review are ready within 30 seconds of completion.
9. **Availability:** The target is 99.99% for shopper reads and 99.9% for uploads.
10. **Consistency:** A seller reads their own writes. A shopper may see a gallery change up to one minute late.
11. **Moderation:** Every image is checked before a shopper can see it. A model decides clear cases, and people decide uncertain ones.
12. **Replacement:** A replacement file is a new image with a new ID. The version number changes only when the system regenerates the resized copies.
13. **Out of scope:** Video, the photo editor and the wider product catalog are out of scope. A catalog service already knows which seller may edit which product.
