# q033: Frontend for an endless image feed or carousel

**Metadata:** kind system-design | topic ML system design | roles SWE, frontend, full stack | level untagged | round phone screen or onsite system design, 60 minutes | reported May, Jun and Oct 2026 (last asked 1 Oct 2026) | mentions 2 (May to Oct 2026) | difficulty medium | frequency low

**Source:** a reported Roblox interview (May 2026, Jun 2026 and Oct 2026).

## Problem

Design the client for a photo album or image feed that never seems to run out. The backend is already built, and people cannot like or comment on this screen. Treat the round as a client architecture interview. You may state the smallest API that the client needs, but most of the hour belongs to behavior and state in the user interface.

The interviewer is reported to score three things:

1. **Infinite loading:** Explain how the next content arrives before the user reaches an edge.
2. **Offline support:** Explain what a person can still see without a connection.
3. **Testability:** Explain how the parts are split so that each one can be tested.

The main version is a swipe album, and it must do the following:

- It shows one photo at a time.
- It moves by left and right swipe, by arrow buttons and by keyboard arrows.
- It feels endless. A finite album can wrap around, and a large one can load more pages during swiping.
- It has clear loading, error, empty and offline states.
- It keeps the user's place after a rotation, after leaving and returning, and when a shared link opens one photo.

Describe the components and their duties, state, data flow, gestures, preloading, caching, accessibility and failure handling.

## Examples

**Neighbors in a finite album:**

| Active position | Previous | Next |
|---|---|---|
| index 0 | last photo | index 1 |
| last index | last index minus 1 | index 0 |

**Album data:** This is the kind of record that the client receives.

```json
{"album": {"album_id": "album_123", "owner_id": "user_456", "photo_count": 248, "sort_order": "created_at_desc"}}
```

**One page of photos:** The request asks for 40 records with an opaque cursor. One record and the page fields look like this.

```json
{
  "photos": [{
    "photo_id": "photo_001", "album_id": "album_123", "index_hint": 0,
    "width": 1600, "height": 900, "dominant_color": "#34495e",
    "blurhash": "<short string>", "alt_text": "<text>", "status": "ready",
    "variants": {"thumbnail_url": "<path>", "medium_url": "<path>", "large_url": "<path>"}
  }],
  "next_cursor": "cursor_next", "prev_cursor": null, "has_next": true, "has_prev": false
}
```

**Shared link:** A link to `photo_120` asks for 10 photos before it and 10 after it. The reply holds the surrounding records, the active id, and a cursor for each direction.

**Error:** A removed photo returns `{"error": {"code": "PHOTO_DELETED", "message": "<text>", "retryable": false}}`. The message is readable text.

**Scroll version:** A request with a cursor and a limit of 20 returns `{"items": [...], "nextCursor": "abc", "hasMore": true}`.

## Constraints

| Item | Reported value |
|---|---|
| Client | web or mobile web |
| Album size | 1 to 10,000 photos |
| Metadata page | 30 to 50 records |
| Rendered slides | the current photo, 2 before and 2 after |
| Preload range | 2 to 5 photos each way, set by the network |
| Image variants | thumbnail, medium and large, served by a CDN |
| Drag response | the picture moves within one frame |
| Next photo | it is usually decoded before the user moves to it |
| Layout | loading an image causes no major shift |
| Memory | the slide window is small and the image cache has a limit |
| Accessibility | keyboard and screen reader users can do everything |
| Failure | one bad photo does not stop browsing |

Upload, image processing, CDN internals, sharing permissions, ML sorting and face recognition are out of scope unless the interviewer adds them.

## Variants

1. **Swipe album:** This is the main version above, with one photo on screen.
2. **Scrolling feed:** A home page shows a list of cards with an image, a title or author, and basic metadata.
   - More cards load by pagination or infinite scroll, and images load lazily.
   - It needs loading, error and empty states, a fast first load, smooth scrolling and a good mobile layout.
   - The answer should cover components, data flow, API use, caching, error handling, performance and user experience.
3. **Full-stack home feed:** A question card attached to an Oct 2026 onsite report widens the task to the whole system. The candidate only named an image feed.
   - Users upload images with titles, tags and descriptions. The system validates and processes each image, and a CDN serves it.
   - Ranking can combine follows, popularity, freshness and personal signals.
   - Scrolling loads older items, and pull to refresh fetches newer ones.
   - Each card returns thumbnails, author data, engagement counts and an id for the detail page.
   - Likes, saves and comments can affect ranking.
   - The design must handle moderation, takedowns and cache invalidation.
   - It must explain the data model, the upload pipeline, feed generation and reads, pagination, caching and CDN, and scaling with degraded modes.
   - Plan for a user base in the tens of millions and an image library in the hundreds of millions. Feed reads far exceed uploads.

## Follow-ups

1. How would you add a thumbnail strip or a grid overview?
2. How would you add pinch to zoom and panning?
3. How would you add captions, tags, likes or comments?
4. How would you add upload and editing?
5. How does a shared link open one photo in the middle of a large album?
6. What changes when some items are videos?
7. When does wrapping beat paging, and can one design support both?
8. How much should the client preload, and when should it preload less?

Items 1 to 6 are listed as optional extensions in the source. Items 7 and 8 come from its trade-off discussion.

## Assumptions

1. **Meaning of infinite:** The source leaves this open on purpose. I choose a hybrid. The album wraps when the client knows the full sequence, and it loads pages otherwise.
2. **Default version:** The reports mix a swipe album with a scrolling feed. I design the swipe album first and reuse its data layer for the scrolling feed.
3. **Fixed API:** I assume the backend returns stable ids, dimensions, variants, placeholders, cursors and a context lookup by photo id. The answer states a fallback for each missing piece.
4. **Photo count:** I treat it as optional, because an active album may not know it.
5. **Offline scope:** The user can view what the client has already cached. The client does not download whole albums unless the user asks.
6. **Offline writes:** There are none, because this screen has no likes, comments or uploads.
7. **Framework:** I use React terms because the listing is tagged with React. The core logic is plain JavaScript, because some Roblox frontend rounds forbid frameworks.
8. **Zoom and video:** Both stay out of the first version.
9. **Rounds:** The main page lists both the phone screen and the onsite. One Jun 2026 report mentions the feed as an earlier senior developer interview, outside its three onsite rounds. I read that as a phone screen, but the wording is unclear.
10. **Full-stack scale:** The source gives only orders of magnitude, so the answer states its own exact figures.
11. **Missing hints:** The hint panels were closed in two source pages, so the bank does not hold their content.
