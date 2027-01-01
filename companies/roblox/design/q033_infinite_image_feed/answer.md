# q033 answer: Frontend for an endless image feed or carousel

**Short version:** Keep the active photo id as the source of truth, and keep an ordered list of ids beside it. Render five slides, decode the neighbors early, and fetch the next metadata page well before the edge. A service worker and IndexedDB make viewed photos work offline. The navigation and paging rules are pure functions behind small interfaces, so tests can run them without a browser or a network.

**Plan for 60 minutes:** Spend 6 minutes on scope, 9 on the data model, 10 on the API, 12 on components and data flow, 18 on deep dives and 5 on questions. Leave the most time for infinite loading, offline support and tests, because those three are reported to be scored.

Numbers marked (reported) come from the source. Every other number is my assumption or is computed from one.

**Clarify:**

I would ask these questions and state a default for each.

1. Does "infinite" mean that a finite album wraps, or that an unbounded feed keeps loading? I support both. The album wraps once the full sequence is known, and it loads pages until then.
2. Is it one photo at a time or a scrolling list? I start with one photo and show the scrolling list as a second view on the same data layer.
3. What must work offline? I assume the user can open the app and see photos that are already cached.
4. Do shared links open a specific photo? I assume yes, so the client needs a context lookup by photo id.
5. Does the API return width and height? I assume yes, because the client needs them to reserve space.
6. Which clients matter? I assume web and mobile web, including phones with little memory.

Upload, storage, ranking, zoom and video are out of the first version.

**Scale:**

Client scale is about memory, network time and the frame budget.

| Quantity | Arithmetic | Result |
|---|---|---|
| Metadata pages in the largest album | 10,000 photos / 40 per page | 250 pages |
| Metadata for the largest album | 10,000 x 0.8 KB | 8 MB before compression |
| One decoded 1600 x 900 photo | 1600 x 900 x 4 bytes | 5.76 MB |
| All 10,000 photos decoded | 10,000 x 5.76 MB | 57.6 GB, which is impossible |
| Five large slides (2048 x 1152) | 5 x 9.4 MB | about 47 MB |
| Five medium slides (1080 x 608) | 5 x 2.6 MB | about 13 MB |
| Medium download at 10 Mbps | 150 KB x 8 / 10 Mbps | 0.12 s plus round trips |
| Medium download at 1 Mbps | 150 KB x 8 / 1 Mbps | 1.2 s |
| Thumbnail download at 1 Mbps | 20 KB x 8 / 1 Mbps | 0.16 s |
| Frame budget | 1,000 ms / 60 or 120 frames | 16.7 ms or 8.3 ms |
| Offline image budget | 200 x 150 KB + 1,000 x 20 KB | 50 MB |

The table leads to four decisions.

- **Window:** Memory depends on decoded pixels, so the client renders five slides at most. File size is a poor guide to memory.
- **Variant:** A phone that is 390 CSS pixels wide with a pixel ratio of 3 needs 1,170 pixels. The 1080 variant is close enough and uses about a quarter of the memory of the large one.
- **Slow network:** At 1 Mbps, one swipe per second is faster than the medium variant can arrive. The client shows the thumbnail first and upgrades it when the user pauses.
- **Page trigger:** Suppose a user swipes twice per second and a page takes 1 second at p95. The user passes 2 photos while waiting. I fetch when 10 photos remain, which allows about 5 seconds for delay and one retry.

**API:**

The backend is fixed, so this is the contract that I would confirm.

```text
GET /api/v1/albums/{album_id}
    -> {album_id, title, photo_count?, sort_order, version?}

GET /api/v1/albums/{album_id}/photos?limit=40&cursor=<opaque>
    -> {photos: [...], next_cursor, prev_cursor, has_next, has_prev}

GET /api/v1/albums/{album_id}/photos/{photo_id}/context?before=10&after=10
    -> {photos: [...], active_photo_id, next_cursor, prev_cursor}

Error -> {error: {code, message, retryable}}
```

An adapter turns each response into the client's own types. The rest of the app never sees raw fields, so a backend change touches one file.

| Need | Reason | Fallback if the fixed API lacks it |
|---|---|---|
| stable photo id | deep links, removal of duplicates and cache keys | there is no safe fallback, so I would raise this as a blocker |
| width and height | space is reserved before the image loads | use a fixed box with `object-fit: contain`, then save the measured size |
| cursor paging | inserts do not shift later pages | use offsets, drop duplicate ids and accept some skipped items |
| context lookup | a shared link opens in the middle of an album | load pages up to a limit, then offer the start of the album |
| several variants | small screens download fewer bytes | use the one size and shrink the preload window |
| CORS headers on images | the client can store readable image responses offline | keep a smaller offline cache, as explained in deep dive 3 |

**Data model:**

```text
entities                                durable, saved in IndexedDB
  albumsById[album_id]  -> title, photo_count?, sort_order
  photosById[photo_id]  -> width, height, color, blurhash, variants, alt, status

sequences                               durable, saved in IndexedDB
  [album_id] -> ids[], next_cursor, prev_cursor, has_next, has_prev, saved_at

route state                             in the URL
  album_id, active_photo_id

session state                           in memory
  paging status, error, generation
  image status by (photo_id, variant): idle | loading | decoded | failed, retries

local component state                   never in the store
  drag offset, velocity, animation, focused control, strip scroll
```

- **Identity:** `active_photo_id` decides which photo is shown. The index is computed from the id list, because prepending a page or deleting a photo shifts every index.
- **Update rate:** A drag produces a value on every frame. Keeping it out of the store stops the whole tree from rendering again.
- **Position:** The URL holds the photo id. Each settled swipe replaces the current history entry, so Back leaves the album in one step.

**Architecture:**

```text
 URL: album_id, photo_id
          |
     AlbumRoute ----------------- page-level loading, error, empty, missing link
          |
  CarouselController  <---- commands: NEXT, PREV, GO_TO(id), RETRY
     |         |    \
     |         |     +--> Controls, LiveAnnouncer, ThumbnailStrip (optional)
     |         +--------> GestureLayer (pointer and keys become commands)
     +------------------> WindowedSlides --> PhotoSlide x 5
          |
   pure core: feedReducer, neighbor, decideSwipe, preloadPlan
          |
   ports:  FeedApi | ImageLoader | OfflineStore | Network | Clock
          |              |              |
   fetch + adapter   Image.decode    IndexedDB
          \              /
           service worker ---- Cache Storage (app shell, image bytes)
                |
          API and image CDN
```

| Part | Duty | State it owns |
|---|---|---|
| AlbumRoute | It reads the URL and loads either the first page or the context of a photo. | none |
| CarouselController | It moves the active photo and asks for pages near an edge. | active id and transition phase |
| GestureLayer | It turns touch, mouse and keys into the same commands. | drag offset and velocity |
| WindowedSlides | It places five slides and moves them with one transform. | none |
| PhotoSlide | It reserves space, shows the placeholder, then the image or an error. | none, because it reads image status |
| ImageLoader | It runs a priority queue of downloads and decodes. | queue and decoded set |
| Data layer | It fetches, merges, retries and saves pages. | entities and sequences |

**First load of a shared link:** The route reads the saved copy and calls the context lookup at the same time. It paints the placeholder from the metadata, then the active photo, and then it preloads the neighbors. If the photo is gone, the page says so and links to the album.

**One swipe:**

1. The pointer goes down, and the layer records the position and time.
2. After about 10 pixels of mostly horizontal movement, the layer captures the pointer. Each frame then writes one `translate3d` value straight to the element.
3. On release, the layer picks next, previous or snap back.
4. The strip animates, and the controller sets the new active id once.
5. The controller replaces the URL, announces the photo, updates the preload plan and checks the distance to the edge.

The phases are idle, dragging and settling. Page loading and image errors are separate state machines, because a slow page must not block a drag.

**Deep dives:**

**1. Infinite loading:**

This reducer holds the paging rules. It is pure, so it needs no browser.

```js
export const initialFeed = {
  generation: 0, status: "idle", ids: [], byId: {}, cursor: null, error: null,
};

function merge(state, items) {
  const byId = { ...state.byId };
  const fresh = [];
  for (const item of items) {
    if (!Object.hasOwn(byId, item.id)) fresh.push(item.id);
    byId[item.id] = item;                       // newer metadata wins
  }
  return { byId, ids: [...state.ids, ...fresh] };
}

export function feedReducer(s, e) {
  switch (e.type) {
    case "LOAD":                                // sentinel, edge swipe or retry
      if (s.status === "loading" || s.status === "end") return s;
      if (s.status === "error" && !e.retry) return s;
      return { ...s, status: "loading", error: null };
    case "PAGE": {
      if (e.generation !== s.generation || s.status !== "loading") return s;
      const stuck = e.hasMore && e.nextCursor === s.cursor;
      return {
        ...s, ...merge(s, e.items), cursor: e.nextCursor,
        status: stuck ? "error" : e.hasMore ? "idle" : "end",
        error: stuck ? "CURSOR_STUCK" : null,
      };
    }
    case "FAIL":
      if (e.generation !== s.generation || s.status !== "loading") return s;
      return { ...s, status: "error", error: e.error };
    case "REFRESHED":                           // swap lists in one step
      return {
        ...initialFeed, ...merge(initialFeed, e.items),
        generation: s.generation + 1, cursor: e.nextCursor,
        status: e.hasMore ? "idle" : "end",
      };
    default: return s;
  }
}

export function neighbor(ids, activeId, step, { hasPrev, hasNext }) {
  const i = ids.indexOf(activeId);
  if (i < 0) return { kind: "none" };
  const j = i + step;                           // step is 1 or -1
  if (j >= 0 && j < ids.length) return { kind: "photo", id: ids[j] };
  if (step > 0 && hasNext) return { kind: "load-next" };
  if (step < 0 && hasPrev) return { kind: "load-prev" };
  if (hasPrev || hasNext) return { kind: "edge" };   // the far side is unknown
  if (ids.length < 2) return { kind: "none" };
  return { kind: "photo", id: ids[(j + ids.length) % ids.length] };
}
```

The reducer shows forward paging only. After a shared link, the album also grows backward. I keep a second cursor, status and error for that direction, and its merge puts new ids at the front in page order. Both directions share one `generation`.

The code protects against these common bugs.

- **Double requests:** The sentinel can fire many times, but `LOAD` does nothing while a page is loading. The effect sends one request for each move into `loading`.
- **Late replies:** A refresh raises `generation`, so an old page cannot join the new list. The client also aborts the old request to save bandwidth. It runs one refresh at a time, because `REFRESHED` itself carries no check for order.
- **Duplicates:** Items can repeat across pages, and the merge keeps the first position with the newest metadata.
- **Retry storms:** After a failure, only an explicit retry moves the state forward. The data layer makes two automatic attempts with growing, randomized delays before it reports `FAIL`.
- **Cursor loops:** A page that says there is more but returns the same cursor becomes an error.

**Edge behavior:** `neighbor` returns a photo, a request to load, or an edge. It returns `none` when the active id is not in the list. This can happen after a refresh, so the controller then loads the context of the active photo, or moves to the nearest photo if it was deleted. Wrapping happens only when both ends are known. After a deep link into the middle, the first photo may be unknown, so the client cannot wrap yet.

For albums of 400 photos or fewer, I fill in the missing pages in idle time. That is at most 10 full pages and about 320 KB, and the 248-photo example needs 7 pages. For larger albums, the last slide offers a button that loads the first page and starts there.

**Slides without clones:** Many carousels copy the first and last slides and jump at the end of the animation. I give each slide a track position that only grows or shrinks, and I ask `neighbor` which photo belongs there. The track position is the React key. This also works for an album of two photos, where the previous and next photo are the same.

**Waiting at the edge:** If the page has not arrived, the user sees a placeholder slide with a loading label. A drag past it resists and returns. When the page arrives, the slide fills in, and the active id stays the same until the user moves.

**Scrolling view:** The reducer stays the same, and three things change.

- **Trigger:** An `IntersectionObserver` watches a sentinel after the list. At 3,000 pixels per second and 0.8 seconds per page, the user covers 2,400 pixels. I set the bottom margin to about three phone screens.
- **Short pages:** The observer reports changes, so it may stay silent if the sentinel is still visible after a short page. After every page, the client checks the sentinel again.
- **Long lists:** The client renders the visible cards plus a margin. Known ratios give each image height as `card_width x height / width`. Text gets a fixed number of lines, so most cards need no measurement. Prefix sums and a binary search find the first visible card.

To restore the scroll, the client saves the top card id and the offset inside that card. It recomputes positions after a resize, so a raw pixel value would be wrong after rotation.

**2. Images:**

| Photo | Good network | Slow network or data saver |
|---|---|---|
| Active | best variant for the box and pixel ratio | thumbnail first, then medium |
| Next one in the swipe direction | medium, high priority, decoded | medium, low priority |
| Second and third in that direction | medium, low priority | thumbnail of the second one, or none with data saver |
| Previous two | medium, already decoded in most cases | keep a copy that is in memory, and otherwise fetch the thumbnail unless data saver is on |
| Farther away | metadata only | metadata only |

- **Readiness:** The loader calls `image.decode()` before it swaps the placeholder. This keeps most decode work away from the animation, but the browser may still discard decoded pixels later.
- **Adaptation:** The plan grows after several quick swipes in one direction. It shrinks after failures, and it returns to the base size when the user reverses.
- **Network hints:** `navigator.connection` is missing in some browsers. The client also measures its own recent download times, and it treats an unknown network as medium.
- **Cancellation:** When the user jumps far away, queued work is dropped and running requests for distant photos are aborted.
- **Layout:** The box uses the known aspect ratio, so an image never pushes the page. This matters most in the scrolling view.
- **First image:** In the scrolling view, images above the fold load eagerly, and the first gets high fetch priority. Cards below use `loading="lazy"`, `srcset` and `sizes`. Lazy loading the first image would slow down the first view.

**Gesture details:** I set `touch-action: pan-y` on the stage, so the browser keeps vertical scrolling and the app handles horizontal drags. The browser may cancel the pointer when it takes over, and that event must snap the slide back.

A release counts as a swipe if the drag passes 30% of the width, or if speed passes 0.5 pixels per millisecond in the drag direction. On a 390-pixel screen the distance rule is 117 pixels. During the settle animation, the controller keeps one more command and drops the rest.

**3. Offline support:**

| Layer | Content | Rule |
|---|---|---|
| Cache Storage, shell | HTML, scripts and styles with version hashes | cache first, replaced on a new release |
| IndexedDB | photos, id lists, cursors and the last position | show the saved copy, then refresh from the network |
| Cache Storage, images | viewed medium images and nearby thumbnails | cache first, with a 50 MB limit |

- **Cache key:** I key images by photo id, variant and version. Signed links change their query string, so a cache keyed by the full link would miss every time.
- **CORS:** A cross-origin image fetched without CORS gives an opaque response. The app cannot read its status, and some browsers charge much more quota for it. I request images with CORS and store only successful responses.
- **Eviction:** An IndexedDB record tracks size and last view time. The client removes the least recently viewed images first, and it never removes the active one. Browsers can also clear this storage, so it is a cache and not a promise.
- **Detecting offline:** `navigator.onLine` can be true with no working internet. I trust a false value, and I also treat repeated request failures as offline.
- **What the user sees:** A banner says that saved photos are shown. Cached photos open normally. Uncached photos show the blurhash with a short message, and paging stops at an offline edge slide.
- **Wrapping:** The album wraps offline only when the full id list is saved. Otherwise a wrap would hide the missing photos.
- **Reconnection:** The client refreshes metadata first and continues from the saved cursor. If the cursor has expired, it loads the context of the active photo again.
- **Privacy:** Logout clears IndexedDB and the image cache. Private albums get a short lifetime, and a removed photo is deleted from the cache on the next refresh.

Offline use is read only here, so there is no queue of writes and no conflict to solve.

**4. Testability:**

The core rules take values and return values. Network, storage, time and decoding sit behind ports, and each port has a fake for tests.

| Level | What it checks | How |
|---|---|---|
| Unit | reducer, neighbor, swipe decision, preload plan and eviction | plain calls with tables of cases |
| Property | random orders of load, reply, failure and refresh | ids stay unique, and only one page loads at a time |
| Component | states, buttons, keys, focus and announcements | a mocked API and a fake observer |
| Contract | the adapter accepts recorded API responses | a schema check on every backend release |
| Browser | real gestures, service worker, offline mode and rotation | an automated real browser |
| Performance | long tasks, layout shift and memory after 500 swipes | a fixed device profile with budgets in CI |

These cases are the ones that I would name aloud:

1. The album opens from an album link, from a shared photo link and from a removed photo link.
2. A drag of 116 pixels at low speed snaps back, and a drag of 118 pixels moves.
3. A short fast flick moves, and a cancelled pointer snaps back.
4. Wrapping works in both directions for albums of 1, 2 and 3 photos.
5. The sentinel fires three times, and the client sends one request.
6. A refresh finishes before an old page, and the old page is ignored.
7. The next page fails, and the loaded photos still work.
8. One image fails, and the user can retry it or move on.
9. The browser goes offline and reloads, and the last photo opens from the cache.
10. Reduced motion is on, and the photo changes without a slide animation.

The simulated DOM used by most component tests does no layout. Gesture, sentinel and scroll restore tests therefore need a real browser.

**5. Accessibility:**

- The buttons are real buttons with labels, and they stay outside the slides. Focus does not disappear when a slide unmounts.
- Slides that are off screen are inert, so a screen reader does not find five photos.
- A polite live region says "Photo 5 of 248" after the move settles. It leaves out the total when the count is unknown.
- Missing alt text falls back to a neutral label such as "Photo 5". The client never guesses the content.
- When the user asks for reduced motion, the photo changes at once or with a very short fade. The drag still follows the finger.
- The scrolling view uses the feed pattern, where each card is an article with a position. It keeps the focused card mounted, and it offers a Load more button so that keyboard users can reach the footer.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Hybrid wrap and paging | it fits both readings of the prompt | more edge cases to test | wrap only, for small story-like albums |
| Custom pointer code | full control of thresholds and commands | more code and device testing | CSS scroll snap, if native feel matters more than control |
| Five slides in the DOM | flat memory use | a fast user can outrun it | three slides on phones with little memory |
| Preload in the swipe direction | fewer blank slides | some bytes are wasted | one neighbor when data saver is on |
| Saved copy first | the page appears at once and works offline | it can show old data for a moment | network first, for sensitive albums |
| Infinite scroll in the feed | browsing needs no clicks | the footer and a known place are harder to reach | numbered pages, for search or management screens |
| Windowed list | long sessions stay smooth | find-in-page and scroll restore get harder | plain list, when the feed has under about 100 cards |

**Failure modes and monitoring:**

| Failure | What the user sees | What the client does |
|---|---|---|
| Album request fails with no saved copy | a page error with Retry | it retries only errors marked as retryable |
| Next page fails | an error on the edge slide only | it keeps all loaded photos usable |
| One image fails | a slide error with Retry, and arrows still work | it tries another variant once, then stops |
| Signed link expired | a short placeholder | it refreshes the metadata once and tries again |
| Photo removed while open | a short notice, then the nearest neighbor | it drops the id and clears the cached bytes |
| Album is empty | a clear empty state | it hides the arrows |
| Storage is full | nothing changes | it evicts old images and continues without saving |
| New release with an old service worker | a prompt to reload | it keeps the old shell until the page reloads |

I would collect these measures from real users, split by device class, network and release.

- **Readiness rate:** This is the share of moves where the next photo was already decoded. My target is 95% on a good network.
- **Edge waits:** This is the share of sessions that see a page loading slide. My target is under 1%.
- **Web vitals:** At p75, I aim for largest contentful paint under 2.5 s, interaction to next paint under 200 ms and layout shift under 0.1.
- **Errors:** I track image errors by CDN host and variant, failed pages by error code, and offline opens that fail.
- **Waste:** I track preloaded bytes that nobody viewed, because this number stops the preload window from growing forever.

A release starts at a small share of users. It rolls back if readiness, crash rate or errors get worse than in the control group.

**Follow-ups:**

1. **Thumbnail strip or grid:** Both read the same id list and send `GO_TO(id)`. The strip needs its own window and small images. A jump beyond the loaded range uses the context lookup when the id is known. Jumping to an unknown position needs a new API parameter.
2. **Zoom and pan:** I add a zoomed phase. A second pointer starts it, and panning then moves the photo. A swipe changes photos only when the scale is 1 or the photo is already at its edge. The large variant loads only on zoom.
3. **Captions, tags, likes and comments:** Captions and tags are read-only fields. A like updates the screen first and rolls back on failure. Offline likes go into a saved queue that stores the wanted final state, so a repeat is safe. Comments need an idempotency key.
4. **Upload and edit:** The client asks for an upload session and sends the file straight to storage. It shows a local preview with the status `processing`. The temporary id is replaced by the server id, and the active id changes in the same update.
5. **Shared link in a large album:** The context lookup returns 10 photos on each side and two cursors. The client grows the list both ways. A page added at the front does not move the user, because the id is the source of truth.
6. **Video items:** Each item gets a type. Only the active slide plays, and neighbors load a poster and the first segment. The offline cache leaves out full videos because they would fill the budget.
7. **Wrapping or paging:** Wrapping suits a small album that is fully known. Paging suits a large or changing one. The hybrid makes the choice from `has_next` and `has_prev`.
8. **Less preloading:** The client shrinks the window for data saver, slow measured downloads, failures and low memory. It also shrinks it for users who often leave after one photo.

**Full-stack version:** If the interviewer opens up the backend, I would add the parts below.

```text
Upload:  client -> upload API -> signed upload -> private object storage
         -> event -> workers: validate, strip metadata, resize, moderate
         -> mark ready -> CDN serves approved variants

Read:    client -> feed API -> candidates (follows, trending, recommended)
         -> filter (visibility, blocks, moderation, seen) -> rank -> cards + cursor
```

| Quantity | Arithmetic | Result |
|---|---|---|
| Feed pages, average | 30M daily users x 10 pages / 86,400 s | about 3,500 per second |
| Feed pages, peak | 3,500 x 3 | about 10,400 per second |
| Uploads, average | 1M per day / 86,400 s | about 12 per second |
| Image traffic | 300M pages x 30 cards x 50 KB | 450 TB per day, or about 42 Gbps on average |
| Image storage | 300M images x 3.5 MB for all sizes | about 1 PB before copies |

- **API:** `GET /v1/feed?cursor=&limit=30` returns cards and the next cursor, and `POST /v1/feed/refresh` starts a new ordering.
- **Tables:** I keep images, image variants, tags, engagement counters, follows and a moderation log. Metadata is sharded by image id, with a second index by author and time.
- **Feed reads:** I prepare candidate lists ahead of time for active users, and I compute them on read for everyone else. Popular creators are always merged at read time, so one upload does not cause millions of writes.
- **Cursor:** It holds the ranking version, the last score and the last image id. A page then continues the same ordering, even when new images arrive. Pull to refresh starts a new ordering.
- **Counters:** Likes, saves and comments flow through an event stream. The counts on cards can lag by a few seconds.
- **Takedown:** The metadata service blocks the image first, and every feed read checks that state. The CDN purge and cache cleanup follow. Image links are short lived and carry a version, so a missed purge has a limited effect.
- **Overload:** The service returns cached candidates, then a simpler ranking, and then smaller thumbnails. Upload workers scale on their own queue, so a burst of uploads does not slow the feed.

**What a strong answer shows at each level:**

The reports have no level tag, so this guide is my own estimate.

- **IC3:** The candidate separates components clearly, uses cursor paging, and handles loading, error and empty states. The candidate knows why the DOM must not hold every photo.
- **IC4:** The candidate asks what infinite means, uses the photo id as the source of truth, and handles duplicate and late pages. Offline behavior and tests come up without a prompt.
- **IC5:** The candidate ties numbers to choices, such as decoded memory to window size and page delay to the fetch trigger. The candidate explains cache keys, eviction, CORS and scroll restore, and names measures from real users.
- **IC6 and above:** The candidate also covers rollout, performance budgets, API contracts across teams, privacy on shared devices, and how one data layer serves several products.

**Mistakes to avoid:** Do not spend the hour on storage or the CDN when the backend is given. Do not keep the drag offset in the global store. Do not promise offline support without saying which bytes are saved.
