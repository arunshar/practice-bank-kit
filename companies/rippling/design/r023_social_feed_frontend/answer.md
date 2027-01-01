# r023 answer: Frontend of a social news feed

**Short version:** The client keeps an ordered list of post ids and a separate map of posts by id. The shell owns shared data and the network, the list owns the window and the scroll position, and the item owns only its own small display state. The list renders about 7 posts at any time and holds the reading position by anchoring to a post id. A saved copy in IndexedDB makes the feed readable offline. After reconnection, the client sends queued likes first, then checks saved posts by id and version.

**Plan for 60 minutes:** Spend 7 minutes on questions, 5 on scale, 8 on the API, 7 on the data model, 10 on the architecture, 18 on deep dives and 5 on follow-ups. Say early that ownership of state will organize the whole answer, because the interviewer is reported to press on it.

The source gives no numbers. Every number below is an assumption or is computed from one.

**Clarify:**

I would ask these questions and offer a default for each.

1. Which measure matters most? I assume smooth scrolling and quick response to input, and then the time to the first post.
2. Is the feed ranked or chronological? I assume that the server ranks it, so the client never sorts.
3. Can the user act while offline? I assume likes only. Comments and new posts can use the same queue later.
4. How much must work offline? I assume the last 200 posts, with images when they are cached.
5. What should happen when new posts exist? I assume a button that shows the count, because content should not move under a reader.
6. Which devices matter? I assume desktop and mobile web, and a tap replaces hover on touch screens.
7. Who owns the API? I assume that I can propose the contract to the backend team.

Ranking, uploads, ads and video are out of scope.

**Scale:**

Client scale is about nodes, pixels, bytes and time per frame.

| Quantity | Arithmetic | Result |
|---|---|---|
| DOM without a window | 1,000 posts x 60 nodes | 60,000 nodes |
| Rows in the window | (900 px screen + 2 x 900 px margin) / 450 px per post, plus 1 partial | about 7 rows |
| DOM with a window | 7 rows x 60 nodes | about 420 nodes |
| One decoded image | 1,200 x 800 pixels x 4 bytes | 3.84 MB |
| Images for 1,000 posts | 1,000 x 3.84 MB | 3.84 GB, which is far too much for one tab |
| Images for 7 posts | 7 x 3.84 MB | about 27 MB |
| One page of data | 20 posts x 3 KB | 60 KB before compression |
| Post data for 1,000 posts | 1,000 x 3 KB | 3 MB, which is fine to keep |
| Offline copy | 200 x 3 KB + 100 images x 120 KB | 0.6 MB + 12 MB |
| Distance covered during a slow fetch | 3,000 px/s x 0.8 s | 2,400 px, or about 5 posts |
| Eager hover cards for one page | 20 posts x 3 mentions or tags | 60 requests |
| Frame budget | 1,000 ms / 60 frames | 16.7 ms |

The table leads to four decisions.

- **What to bound:** Rendered rows and decoded images are the real cost. Post data is small, so the client keeps up to 2,000 post bodies in memory, which is about 6 MB. Past that limit it moves the bodies farthest from the screen to IndexedDB and keeps only their ids and heights. Memory for post bodies then stays bounded, as the prompt asks.
- **When to fetch:** I ask for the next page when 10 posts remain. That is 4,500 px, or 1.5 seconds of fast scrolling, so a fetch of 0.8 seconds usually finishes first.
- **Hover data:** Cards load only when the user points at something. Loading them early would cost 60 requests per page for cards that few people open.
- **Main thread:** Adding a page must not block a frame. The work per row matters more than the size of the response.

**API:**

```text
GET  /v1/feed?limit=20
GET  /v1/feed?limit=20&cursor=<opaque>
  -> { feed_id, as_of, posts: [Post], authors: [UserLite],
       next_cursor, has_more, head_token }

GET  /v1/feed/new?feed_id=<id>&after=<head_token>
  -> { as_of, posts: [Post], authors: [UserLite], head_token, truncated }

POST /v1/posts/revalidate       body: { posts: [{id, version}] }   up to 100
  -> { as_of, changed: [Post], removed: [id],
       counters: [{id, like_count, viewer_liked}] }

GET  /v1/cards/users/{user_id}        GET /v1/cards/tags/{tag}

PUT  /v1/posts/{id}/like        body: { liked: true, device_id, seq }
  -> { as_of, id, like_count, viewer_liked }

Error -> { error: { code, message, retryable } }
```

```text
Post = { id, version, author_id, created_at, text,
         entities: [{type, start, end, ref}],
         media: [{id, width, height, color, alt, variants}],
         like_count, viewer_liked }
```

- **Cursor:** It is opaque, and it belongs to one `feed_id`. The server continues the same ordering, so a post is rarely skipped or repeated. An offset would shift whenever a post is added or removed.
- **Expired cursor:** The server answers 410 with the code `CURSOR_EXPIRED`. The client then starts a new feed session.
- **version and as_of:** `version` rises when the content of a post is edited, and it is part of the height cache key. `as_of` is the server time of the data that was read. The client keeps the content with the highest `version` and the counters with the newest `as_of`.
- **Entities, not HTML:** Ranges are easy to check and safe to render. The client adds behavior to a mention without parsing markup.
- **Media size:** Width and height arrive with the post, so the client reserves space before the image loads.
- **New posts:** The endpoint returns up to 20 posts for the top of the feed. `truncated` is true when more exist, and then the client loads a fresh first page.
- **Like as a state:** The request says the wanted final state, so repeating it is safe. The pair `device_id` and `seq` lets the server ignore an old retry that arrives after a newer choice.

**Data model:**

```text
Shared store (in memory)
  posts[id]        -> Post + as_of
  users[id]        -> name, avatar
  cards[key]       -> data, fetched_at, status      key = "user:u42" or "tag:maps"
  gone[id]         -> true, for posts the server removed
  pendingLikes[id] -> {liked, seq}
  feed             -> generation, feed_id, ids[], cursor, head_token,
                      status, error, newHead[]

List only (in memory, not in the shared store)
  heights["id:version:width:expanded"] -> pixels
  tops[]           -> running sum of the heights
  anchor           -> post id and offset inside that post

Item only
  image error, menu open

IndexedDB, one database per account
  snapshot         -> feed_id, ids[], cursor, head_token, anchor, saved_at
  posts, users, cards
  outbox           -> key "like:<post id>", liked, seq, attempts
  meta             -> schema version, device_id, next seq
```

- **Ids and records are separate:** An edit changes one record and leaves the list alone. The same post can also appear on a profile page without a second copy.
- **Pending likes are separate from server data:** The screen shows the server value with the pending choice on top. A refresh can replace the server value, and the user's choice is still there.
- **Expanded text:** The "show more" flag affects height and must survive a row leaving the window. I keep it in the list as a small set of ids.

**Architecture:**

```text
+---------------------------- AppShell ------------------------------+
|  session, router, theme, offline banner, error boundary            |
|                                                                    |
|  FeedStore <----- SyncEngine -----> ApiClient ---> HTTP API        |
|   |    ^             |    |                                        |
|   |    |             |    +--> connection state, tab leader        |
|   |    |             +-------> IndexedDB (snapshot, posts, outbox) |
|   |    |                                                           |
|   |    +--- commands: loadMore, showNew, toggleLike, openCard      |
|   v                                                                |
|  FeedRoute                                                         |
|   +-- NewPostsButton                                               |
|   +-- FeedList      window, heights, anchor, load trigger          |
|        +-- FeedItem (memo, gets only an id)  x about 7             |
|             +-- Author, RichText, Media, Actions                   |
|                                                                    |
|  HoverCardHost      one card for the whole page, in a portal       |
+--------------------------------------------------------------------+
     Service worker: app files and image bytes in Cache Storage
```

This table is the center of the answer.

| Layer | It owns | It must not own | Reason |
|---|---|---|---|
| Application shell | session, shared store, network calls, connection state, outbox, card cache, the open hover card | scroll position, row heights | These things outlive one screen or are shared between screens. |
| Feed list | visible range, heights, anchor, expanded ids, the decision that more posts are needed | post content, request retries | These things depend on layout, and they are meaningless without the list. |
| Feed item | image error, open menu | likes, card data, anything that must survive scrolling | A row is destroyed when it leaves the window, so its state is disposable. |

I use one test for each piece of state: "Should this survive when the row unmounts, when the list unmounts, or when the tab closes?" The answer places it in the list, the shell or IndexedDB.

**First load:**

1. The service worker returns the saved application files.
2. The client reads the snapshot from IndexedDB and requests the first page at the same time.
3. If the snapshot arrives first, the client shows it and marks it as saved content.
4. If the user has not scrolled or clicked when the network page arrives, the fresh page replaces the saved list. Otherwise it waits behind the "new posts" button.
5. With no snapshot, the client shows gray placeholders. For a first visit, the server can put the first page of data into the HTML, which removes one round trip.

**Loading more:** The list knows its last rendered index. When 10 or fewer posts remain, it sends `loadMore`. The store ignores the command if a page is already loading. The list checks again after every page, because a short page may still leave too few posts. A failure shows a Retry row at the end, and the loaded posts keep working.

**Updates:** The visible tab asks for new posts every 60 seconds and when it regains focus. The results wait in `newHead`. When the user presses the button, the client adds them at the front and scrolls to the top. If the reply was truncated, the client loads a fresh first page and raises `generation`.

**Deep dives:**

**1. Merging pages safely:**

These functions are pure, so they need no browser. I ran the three code blocks in this file with Node against the cases in the question.

```js
export const initial = {
  generation: 0, status: "idle", ids: [], posts: {}, gone: {},
  cursor: null, error: null, pendingLikes: {},
};

function merge(old, item, asOf) {                    // content by version, counters by as_of
  if (!old) return { ...item, as_of: asOf };
  const content = item.version >= old.version ? item : old;
  const count = asOf >= old.as_of ? { ...item, as_of: asOf } : old;
  return { ...content, like_count: count.like_count,
           viewer_liked: count.viewer_liked, as_of: count.as_of };
}

function upsert(state, items, asOf) {
  const posts = { ...state.posts };
  const live = [];
  for (const item of items) {
    if (state.gone[item.id]) continue;               // a late page cannot revive it
    posts[item.id] = merge(posts[item.id], item, asOf);
    live.push(item.id);
  }
  return { posts, live };
}

const unique = (ids) => [...new Set(ids)];

export function reduce(s, e) {
  switch (e.type) {
    case "LOAD":
      if (s.status === "loading" || s.status === "end") return s;
      if (s.status === "error" && !e.retry) return s;
      return { ...s, status: "loading", error: null };
    case "PAGE": {                                    // next page of this session
      if (e.generation !== s.generation || s.status !== "loading") return s;
      const { posts, live } = upsert(s, e.posts, e.asOf);
      return { ...s, posts, ids: unique([...s.ids, ...live]),
               cursor: e.cursor, status: e.hasMore ? "idle" : "end" };
    }
    case "FAIL":
      if (e.generation !== s.generation || s.status !== "loading") return s;
      return { ...s, status: "error", error: e.error };
    case "SHOW_NEW": {                                // the user pressed the button
      const { posts, live } = upsert(s, e.posts, e.asOf);
      return { ...s, posts, ids: unique([...live, ...s.ids]) };
    }
    case "REPLACE": {                                 // new session, new order
      const { posts, live } = upsert(s, e.posts, e.asOf);
      return { ...s, posts, ids: unique(live), generation: s.generation + 1,
               cursor: e.cursor, status: e.hasMore ? "idle" : "end", error: null };
    }
    case "REVALIDATED": {                             // edits and removals by id
      const gone = { ...s.gone };
      for (const id of e.removed) gone[id] = true;
      const { posts } = upsert({ ...s, gone }, e.changed, e.asOf);
      for (const c of e.counters) {
        const p = posts[c.id];
        if (p && e.asOf >= p.as_of) posts[c.id] = { ...p, ...c, as_of: e.asOf };
      }
      for (const id of e.removed) delete posts[id];
      return { ...s, gone, posts, ids: s.ids.filter((id) => !gone[id]) };
    }
    default: return s;
  }
}

export function likeView(post, pending) {             // server value + user's choice
  if (!pending || pending.liked === post.viewer_liked)
    return { liked: post.viewer_liked, count: post.like_count };
  return { liked: pending.liked, count: post.like_count + (pending.liked ? 1 : -1) };
}
```

The reducer protects against four problems.

- **Repeated posts:** Ids are unique, and the first position wins.
- **Late replies:** An old page carries an old `generation`, so it cannot join a new list.
- **Old copies:** Content follows `version`, and counters follow `as_of`. The two rules are separate because a like reply carries new counters and no text. With one rule for both, that reply would make a late page with a real edit look old. A like reply uses the `REVALIDATED` event with counters only.
- **Removed posts:** The `gone` map stops a slow page from bringing back a deleted post. The client clears this map when the page reloads.

**2. Virtualization with unknown heights:**

The list renders a tall empty box, and it places the visible rows inside it. The scroll bar then has the right length even though most rows do not exist.

```js
export function buildTops(ids, heightOf) {            // tops[i] is the top of row i
  const tops = new Float64Array(ids.length + 1);
  ids.forEach((id, i) => { tops[i + 1] = tops[i] + heightOf(id); });
  return tops;
}

export function rowAt(tops, y) {                      // last row whose top is <= y
  let lo = 0, hi = Math.max(0, tops.length - 2);
  while (lo < hi) {
    const mid = (lo + hi + 1) >> 1;
    if (tops[mid] <= y) lo = mid; else hi = mid - 1;
  }
  return lo;
}

export function visibleRange(tops, scrollTop, viewport, overscan) {
  if (tops.length < 2) return [0, 0];
  return [rowAt(tops, scrollTop - overscan),
          rowAt(tops, scrollTop + viewport + overscan) + 1];   // end is exclusive
}

export function takeAnchor(ids, tops, scrollTop) {
  const i = rowAt(tops, scrollTop);
  return { order: ids.slice(i), delta: scrollTop - tops[i] };
}

export function restoreScroll(anchor, ids, tops) {
  const index = new Map(ids.map((id, i) => [id, i]));
  const [first, ...rest] = anchor.order;
  if (index.has(first)) return tops[index.get(first)] + anchor.delta;
  const next = rest.find((id) => index.has(id));      // the anchor was deleted
  return next === undefined ? tops[ids.length] : tops[index.get(next)];
}
```

- **Estimate, then measure:** A new row gets an estimated height from its text length and media size. A `ResizeObserver` reports the real height after layout, and the list caches it.
- **Cache key:** The key holds the id, the version, the column width and the expanded flag. An edit or a resize therefore cannot reuse a wrong height.
- **Holding the position:** The anchor is the first visible post and the offset inside it. After any change, the list rebuilds `tops` and calls `restoreScroll` before the browser paints. This covers deletions, new heights and posts added above.
- **One owner for corrections:** I set `overflow-anchor: none` on the scroll box. Otherwise the browser could apply its own correction as well as mine.
- **Touch scrolling:** Changing the scroll position during a fling can stop the fling in some browsers. On touch, I hold the correction as a temporary offset on the rows and apply it when scrolling stops.
- **Cost of the sums:** Rebuilding the sums for 1,000 rows takes 1,000 additions, so a plain array is enough. A Fenwick tree makes each update logarithmic, and I would add it only for lists with tens of thousands of rows.
- **Fast flings:** The user can outrun the window. Rows that enter during a fast scroll show text at once and delay images until the speed drops.

A lighter option is the CSS rule `content-visibility: auto`. It skips layout and paint for rows off the screen, but the nodes and React components still exist. It does not bound memory, so it fails this requirement by itself.

**3. Rich text and hover cards:**

```js
export function toSegments(text, entities) {
  const out = [];
  let at = 0;
  for (const e of [...entities].sort((a, b) => a.start - b.start)) {
    if (e.start < at || e.end <= e.start || e.end > text.length) continue;  // bad range
    if (e.start > at) out.push({ type: "text", text: text.slice(at, e.start) });
    out.push({ type: e.type, ref: e.ref, text: text.slice(e.start, e.end) });
    at = e.end;
  }
  if (at < text.length) out.push({ type: "text", text: text.slice(at) });
  return out;
}
```

- **Safety:** React renders each segment as text, so a post cannot inject markup. External links allow only `http` and `https`.
- **Unknown types:** The client shows an unknown entity type as plain text. An old client then survives a new feature.
- **Cost:** The segments are cached by post id and version, so a row that returns to the window does no parsing.

The hover card lives in the shell, and the page has one card at most.

1. The list has one `pointerover` listener. It reads the entity key from the element, so rows carry no listeners of their own.
2. After 300 ms on the same mention, the list sends `openCard` with the key and the position of the element.
3. The host shows cached data at once if it is under 5 minutes old. Otherwise it shows a small placeholder and sends one request. Two callers for the same key share that request.
4. The card stays open for 150 ms after the pointer leaves, so the pointer can move onto the card.
5. The card closes on Escape, on scroll, on navigation and when its row leaves the window.

The data stays in the shell when the row disappears, so pointing at the same person again needs no request. A late reply only fills the cache, and it never reopens a closed card. Keyboard focus on a mention opens the same card. Offline, the card shows cached data, or the name with a short offline note.

**4. Offline use and reconciliation:**

The service worker keeps the application files and recent images. IndexedDB keeps the data. The client saves the snapshot shortly after the feed changes and again when the page becomes hidden. It writes the list, the cursor and the posts in one transaction, so they always match.

**Detecting the state:** `navigator.onLine` can be true when nothing works. I trust a false value, and I also treat repeated network failures as offline. The client calls itself online again only after a real request succeeds.

**While offline:** The banner says that posts are saved copies and shows their age. Scrolling stops at a clear end row. A like updates `pendingLikes` and the outbox. A second tap on the same post replaces the first entry, because only the final state matters.

**After reconnection:**

```text
1. Send the outbox          likes in order, one request in flight per post
2. Revalidate saved posts   200 posts / 100 per call = 2 requests
3. Apply the result         new text by id, removals by id, hold the anchor
4. Ask for new posts        show the button, do not move the reader
5. Resume paging            use the saved cursor, or start a new session on 410
```

I send likes first so that the counts in step 2 already include them. The order is a convenience. If step 1 is slow, the pending choice still sits on top of the server value.

| Reply to a queued like | What the client does |
|---|---|
| success | It stores the new server value and removes the pending entry in one update. |
| the post is gone | It drops the entry and removes the post. |
| sign in needed | It pauses the queue and asks the user to sign in. |
| other 4xx | It removes the entry, so the heart returns to the server value, and it shows a short message. |
| 5xx, 429 or timeout | It retries with growing, randomized delays, and it obeys a retry time from the server. |

If the user taps again while a request is in flight, the reply must not remove the newer entry. The client removes an entry only when its `seq` matches the reply's request.

**Why not a full sync protocol:** The feed is mostly a cache of server data. Only the user's own actions start on the client. A small outbox and a version check are enough, and nobody needs to merge documents.

**5. Rendering work in React:**

- `FeedList` passes only an id to `FeedItem`. The item is memoized and subscribes to its own post and its own pending like. A like then renders one row.
- The scroll handler reads the position once per frame. It sets React state only when the first or last row index changes.
- The key of each row is the post id. An index key would attach the wrong state to a row after an insertion.
- The list reads the post ids through `useDeferredValue`, so React can interrupt the render of a new page to handle a click. A transition would not do this, because React renders updates from an external store (`useSyncExternalStore`) without interruption.
- Handlers come from the store and stay the same between renders, so memoization is not defeated.

**Trade-offs:**

| Choice | Gain | Cost | When I would switch |
|---|---|---|---|
| Windowed list | nodes and images stay bounded | browser find, printing and focus get harder | a plain list, for feeds under about 50 posts |
| One screen of margin each way | fewer blank rows | more rows render | half a screen, on phones with little memory |
| Button for new posts | the reader's place is safe | new posts need a click | direct insertion, when the user is idle at the top |
| Polling every 60 seconds | simple, and easy to cache and retry | up to a minute of delay | server-sent events, for live event feeds |
| Revalidation by id and version | the server keeps no record per client | the request lists up to 100 ids | a change log with a token, for very large saved sets |
| Text plus ranges | safe, and one format for every client | new formatting needs a client release | a small document tree, for nested lists or tables |
| Own store with selectors | exact control of what renders | more code to maintain | a query cache library, when the team already uses one |
| Own window code | full control of anchoring | tricky browser differences | a tested library, which I would pick first at work |

Polling has a server cost. With 1 million visible tabs, one request per 60 seconds is about 16,700 requests per second. I would spread the timers randomly, and stop polling in hidden tabs.

**Failure modes and monitoring:**

| Failure | What the user sees | What the client does |
|---|---|---|
| First page fails and a snapshot exists | saved posts with a notice | it retries in the background |
| First page fails with no snapshot | an error with Retry | it keeps the shell and navigation alive |
| Next page fails | a Retry row at the end | it makes two automatic retries, then waits for the user |
| Cursor expired | a short "refresh the feed" row | it starts a new session when the user agrees |
| One post cannot render | a small fallback row | an error boundary per row contains the crash |
| Card request fails | the name with a short message | it caches the failure for a few seconds |
| Storage is full or blocked | nothing changes while online | it removes old images, then runs without saving |
| Saved data has an old format | a normal first load | it migrates the data, or deletes the posts and keeps the outbox |
| Shared computer | no trace of the earlier account | logout clears the database and the image cache |

Logout with unsent likes needs a choice. I would try to send them for a moment and then discard them.

I would collect these measures from real users, split by device class, browser and release.

- **Input delay:** Interaction to next paint should be under 200 ms at p75.
- **First view:** Largest contentful paint should be under 2.5 seconds at p75, and layout shift should be under 0.1.
- **Scrolling:** I track long tasks during scrolling, blank rows on screen, and scroll corrections over 50 px.
- **Paging:** I track how often a user reaches the end before the next page arrives. My target is under 1% of sessions.
- **Offline:** I track the outbox age, the share of queued likes that fail, and the time from reconnection to a settled feed.
- **Memory:** I track the node count and the heap after 500 posts, in a lab test on a fixed device.

A release starts with a small share of users behind a flag. It rolls back when input delay, errors or blank rows get worse than in the control group.

**Follow-ups:**

1. **Bottlenecks and fixes:** I measure first and then fix the largest item. The React profiler gives render counts, the browser performance panel gives long tasks, the network panel shows requests that wait on each other, and heap snapshots show leaks.

| Bottleneck | Sign in the measurement | Targeted fix |
|---|---|---|
| Every row renders on scroll or on a like | high render counts for rows that did not change | pass ids, use narrow selectors, and update state only when the range changes |
| Layout is forced many times per frame | repeated layout events inside one task | read sizes in a `ResizeObserver`, then write once |
| Images are too large | long decode time and high memory | serve sizes with `srcset`, decode asynchronously, and unmount far rows |
| Text parsing repeats | the same function in many profiles | cache segments by id and version |
| A page is added in one long task | a task over 50 ms after each response | defer the new ids with `useDeferredValue` and render only the rows in the window |
| First load waits in a chain | script, then feed, then authors, then images | put authors in the feed response, preload the first image, split the code |
| Scroll jumps | corrections above 50 px | send media sizes, improve the estimate, and anchor by id |
| Memory grows without end | detached nodes or a growing cache | disconnect observers, limit the card cache, and drop old bodies to IndexedDB |
| Storage writes block typing or scrolling | long tasks near snapshot saves | write only changed posts, in idle time |

Memoization and prefetching come after the measurement. Memoization adds comparisons, and prefetching spends the user's data.

2. **Ownership:** I apply the survival test from the architecture section. Card data survives the row, so the shell owns it. Heights depend on the column width, so the list owns them. An open menu can disappear with its row.

3. **How the parts affect each other:** Stable ids connect all of them. A page merge, an offline edit and a height lookup all use the same id. An edit raises the version, which clears the segments and the height, which moves the rows below, which needs the anchor.

4. **Position after changes above:** The list records the anchor, applies the change, rebuilds the sums and restores the scroll in the same frame. If the anchor post was deleted, the next surviving post takes its place at the top.

5. **Card and unmounted row:** The card closes, because its reference point is gone. The data stays in the shared cache.

6. **Actions applied twice:** A like sends the wanted state with a sequence number, so a repeat changes nothing. A comment creates something new, so it needs a client-made idempotency key. The server stores the key with the result and returns the same comment on a retry.

7. **Live updates:** I would use server-sent events for counts and removals on visible posts. The client groups them and applies them about once per second. For most feeds, polling is enough, and an open connection per tab costs more to run.

8. **Several tabs:** One tab holds a lock through the Web Locks API. That tab sends the outbox and polls. A `BroadcastChannel` tells the other tabs what changed. If the leader closes, the browser releases the lock and another tab takes over.

9. **Keyboard and screen readers:** The list uses the `feed` role, and each post is an `article` with its position. The focused row stays mounted even when it leaves the window. A Load more button gives keyboard users a way to reach the rest of the page. The hover card can be opened by focus, closed with Escape, and entered with the pointer.

10. **Testing:** Unit tests cover the reducer, the window math and the text segments. Property tests run random orders of pages, refreshes and removals, and check that ids stay unique and that removed posts stay removed. Browser tests cover scrolling, focus, offline reload and reconnection, because a simulated DOM does no layout. A performance test scrolls 500 posts and fails the build when the node count or long tasks pass a limit.

**Chronological variant:** After a long absence, 20 new posts may not reach the saved ones. The client can start a new session, as above. It can also insert a gap row that loads the missing posts, which keeps the old position.

**Mobile variant:** Mentions open the profile on tap. The margin shrinks to half a screen, images use smaller sizes, and the saved copy keeps fewer images.

**What a strong answer shows at each level:**

The report has no level tag, so this guide is my own estimate.

- **Mid level:** The candidate draws clear components, uses cursor paging, and explains why a long list needs a window. Loading, error and empty states are present.
- **Senior:** The candidate separates ids from records, justifies the owner of each piece of state, and handles heights that vary. Offline reconciliation covers edits, deletions and repeated writes. The candidate raises failures without being asked.
- **Staff:** The candidate ties numbers to choices, shows how the features affect each other, and proposes a contract that the backend team could accept. The plan includes measures from real users, rollout, accessibility, privacy on shared devices, and a view on building or buying the window code.

**Mistakes to avoid:** Do not stop at the component tree. Do not keep likes or card data inside a row. Do not say "use a virtualization library" without explaining heights and anchoring. Do not name memoization as the fix before you name the measurement.
