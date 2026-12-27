# e009: solution

Everything beyond the short reported task is this bank's own design. The Python in `solution.py` models the logic, and the TypeScript below is the interview answer.

**Clarifying questions:**

1. What do the fetch helpers accept and return? Do they use a cursor, an offset or a page number, and how do I learn that the feed has ended?
2. Can two pages contain the same story, and does each story have a stable id?
3. Can the helper fail or answer slowly on purpose? If so, should the page retry alone or show a button?
4. What is the exact repeating layout, and how should it look on a phone?
5. Which parts matter most in 120 minutes: visual match, behavior or tests? May I use a library for data fetching or styling?

**Brute force:** Fetch every page on load and draw all the cards. With $n$ stories and a page size of $p$, this makes $\lceil n/p \rceil$ requests before the reader scrolls at all. It also creates $O(n)$ page elements at once. A second naive version listens to every scroll event and compares each new story with all shown stories, which costs $O(n^2)$ comparisons over the session.

**Optimal approach:** The key insight is that the feed is a small state machine, and scrolling is only one of the events that reach it. The page has one status: idle, loading, error or done. Each event is legal in only some of them.

1. **One guard:** A load starts only from idle. A burst of scroll events therefore starts one request, because the first one changes the status to loading before the next event runs.
2. **Tokens:** Each request gets a new number. An answer counts only if its number is the active one, so late answers after a reset cannot mix with new data.
3. **Set of ids:** A set of shown ids removes repeated stories in $O(1)$ expected time each.
4. **Trigger:** An invisible element sits after the last card, and an `IntersectionObserver` reports when it comes within 600 pixels of the screen. The Python function `should_load_more` states the same rule as arithmetic.
5. **Layout from the index:** The place of a card depends only on its index and the pattern. Adding a page never moves an earlier card. `card_slot` takes the quotient and the remainder of the index by the block size, and then finds the row inside the block. The column count is the least common multiple of the row sizes, so each row size divides it evenly.

**Why it is optimal:** Any correct feed must read each received story at least once, so processing $m$ received stories needs $\Omega(m)$ work. The Python loader does $O(m)$ expected work, which matches that bound. The TypeScript store does more, because it copies the whole list after each page so that React sees a new value. That costs $O(m)$ per page, which is small for a feed of this size. For requests, suppose the server returns at most $p$ stories per answer. Showing $k$ different stories then needs at least $\lceil k/p \rceil$ requests, and a server that sends full pages with no repeats lets the loader reach this count.

**Complexity:** Let $m$ be the number of stories received, $k$ the number of rows in the pattern and $n$ the number of articles that the dummy server holds.

| Part | Time | Extra space |
|---|---|---|
| `start_load`, `retry`, `reject`, `reset` | $O(1)$ | $O(1)$ |
| `resolve` | $O(\text{page size})$ expected | $O(m)$ in total for the set and the list |
| `articles` | $O(m)$ for the safe copy | $O(m)$ |
| `should_load_more` | $O(1)$ | $O(1)$ |
| `card_slot`, `visible_rows` | $O(k)$ | $O(k)$ |
| `page_after` | $O(n)$, because it rebuilds the index each time | $O(n)$ |

A real server would use a database index in place of the scan in `page_after`.

**Front-end code:**

The code has three files. The store in `feed.ts` has no React in it. That part was run under Node 25 with a small script that checked paging, the double-load guard, repeats, failure, retry and reset. `Feed.tsx` and `feed.css` were NOT run or type-checked, because no React project or TypeScript compiler was available here.

`feed.ts`:

```ts
export interface Article {
  id: string;
  title: string;
  summary: string;
  imageUrl: string;
  source: string;
}

export interface Page {
  articles: Article[];
  nextCursor: string | null;
}

export type FetchPage = (
  cursor: string | null,
  limit: number,
  signal: AbortSignal,
) => Promise<Page>;

export interface FeedSnapshot {
  articles: readonly Article[];
  status: "idle" | "loading" | "error" | "done";
  error: string | null;
  pagesLoaded: number;
}

const EMPTY: FeedSnapshot = {
  articles: [],
  status: "idle",
  error: null,
  pagesLoaded: 0,
};

export class FeedStore {
  private snapshot: FeedSnapshot = EMPTY;
  private cursor: string | null = null;
  private seenIds = new Set<string>();
  private requested = new Set<string | null>();
  private active: AbortController | null = null;
  private listeners = new Set<() => void>();
  private fetchPage: FetchPage;
  private pageSize: number;

  constructor(fetchPage: FetchPage, pageSize: number) {
    this.fetchPage = fetchPage;
    this.pageSize = pageSize;
  }

  // Arrow functions keep `this` when React calls them.
  subscribe = (listener: () => void): (() => void) => {
    this.listeners.add(listener);
    return () => {
      this.listeners.delete(listener);
    };
  };

  getSnapshot = (): FeedSnapshot => this.snapshot;

  loadMore = async (): Promise<void> => {
    if (this.snapshot.status === "idle") await this.load();
  };

  retry = async (): Promise<void> => {
    if (this.snapshot.status === "error") await this.load();
  };

  reset = (): void => {
    this.active?.abort();
    this.active = null;
    this.cursor = null;
    this.seenIds.clear();
    this.requested.clear();
    this.update(EMPTY);
  };

  private async load(): Promise<void> {
    const controller = new AbortController();
    this.active = controller;
    this.requested.add(this.cursor);
    // The status changes before the first await, so a second call stops.
    this.update({ status: "loading", error: null });
    try {
      const page = await this.fetchPage(
        this.cursor,
        this.pageSize,
        controller.signal,
      );
      if (this.active !== controller) return; // A reset happened.
      if (page.nextCursor !== null && this.requested.has(page.nextCursor)) {
        throw new Error("The server repeated a cursor.");
      }
      const fresh = page.articles.filter((article) => {
        if (this.seenIds.has(article.id)) return false;
        this.seenIds.add(article.id);
        return true;
      });
      this.cursor = page.nextCursor;
      this.active = null;
      this.update({
        articles: [...this.snapshot.articles, ...fresh],
        status: page.nextCursor === null ? "done" : "idle",
        pagesLoaded: this.snapshot.pagesLoaded + 1,
      });
    } catch (error) {
      if (this.active !== controller) return;
      this.active = null;
      const message = error instanceof Error ? error.message : "Unknown error";
      this.update({ status: "error", error: message });
    }
  }

  private update(change: Partial<FeedSnapshot>): void {
    this.snapshot = { ...this.snapshot, ...change };
    this.listeners.forEach((listener) => listener());
  }
}
```

`Feed.tsx` (not run):

```tsx
import { memo, useEffect, useRef, useState, useSyncExternalStore } from "react";
import { FeedStore, type Article, type FetchPage } from "./feed";
import "./feed.css";

const PAGE_SIZE = 12; // A multiple of 4 ends each full page on a full row.

const ArticleCard = memo(function ArticleCard(props: {
  article: Article;
  position: number;
  total: number;
}) {
  const { article, position, total } = props;
  const titleId = `title-${article.id}`;
  return (
    <article
      className="card"
      tabIndex={0}
      aria-labelledby={titleId}
      aria-posinset={position}
      aria-setsize={total}
    >
      <img src={article.imageUrl} alt="" loading="lazy" />
      <div className="card-text">
        <h2 id={titleId}>{article.title}</h2>
        <p>{article.summary}</p>
        <small>{article.source}</small>
      </div>
    </article>
  );
});

export function Feed({ fetchPage }: { fetchPage: FetchPage }) {
  const [store] = useState(() => new FeedStore(fetchPage, PAGE_SIZE));
  const feed = useSyncExternalStore(
    store.subscribe,
    store.getSnapshot,
    store.getSnapshot,
  );
  const sentinel = useRef<HTMLDivElement>(null);

  useEffect(() => {
    const node = sentinel.current;
    if (!node || feed.status !== "idle") return;
    const observer = new IntersectionObserver(
      (entries) => {
        if (entries.some((entry) => entry.isIntersecting)) {
          void store.loadMore();
        }
      },
      { rootMargin: "600px 0px" },
    );
    observer.observe(node);
    return () => observer.disconnect();
    // pagesLoaded makes the page observe again after every answer.
  }, [store, feed.status, feed.pagesLoaded]);

  const loading = feed.status === "loading";
  const total = feed.status === "done" ? feed.articles.length : -1;

  return (
    <main className="discover">
      <h1>Discover</h1>
      <div className="grid" role="feed" aria-busy={loading}>
        {feed.articles.map((article, index) => (
          <ArticleCard
            key={article.id}
            article={article}
            position={index + 1}
            total={total}
          />
        ))}
        {loading &&
          Array.from({ length: PAGE_SIZE }, (_, i) => (
            <div key={`skeleton-${i}`} className="card skeleton" aria-hidden />
          ))}
      </div>
      <div ref={sentinel} />
      {feed.status === "error" && (
        <div role="alert">
          <p>The next stories did not load. {feed.error}</p>
          <button onClick={() => void store.retry()}>Try again</button>
        </div>
      )}
      {feed.status === "done" && (
        <p>{feed.articles.length ? "You have reached the end." : "No stories yet."}</p>
      )}
    </main>
  );
}
```

`feed.css` (not run):

```css
.discover { max-width: 1100px; margin: 0 auto; padding: 24px 16px; }

.grid {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 20px;
}

.card { border-radius: 12px; overflow: hidden; background: #f4f4f2; }
.card img { display: block; width: 100%; aspect-ratio: 16 / 9; object-fit: cover; }
.card-text { padding: 12px 16px; }
.skeleton { min-height: 280px; opacity: 0.6; }

/* Cards 1, 5, 9 and so on fill a whole row. */
.card:nth-child(4n + 1) { grid-column: 1 / -1; }

@media (min-width: 721px) {
  .card:nth-child(4n + 1) { display: grid; grid-template-columns: 3fr 2fr; }
}

@media (max-width: 720px) {
  .grid { grid-template-columns: minmax(0, 1fr); }
}
```

The components are small on purpose. `FeedStore` owns the data rules, `Feed` connects the store to the page, and `ArticleCard` only draws. The CSS rule `nth-child(4n + 1)` is the `(1, 3)` pattern, so no layout code is needed in TypeScript for that case. An irregular pattern would use `card_slot` and set `gridColumn` on each card.

**Variants:**

1. **Repeating layout:** `card_slot` handles any list of row sizes. In CSS, a pattern with a block of $b$ cards needs one `nth-child(bn + i)` rule for each card whose width differs from the default.
2. **Drawing part of a long feed:** `visible_rows` uses the fact that heights repeat. The quotient of the scroll position by the block height gives the number of whole blocks above the screen. A binary search over the edges inside one block gives the rest. The page then draws those rows and puts an empty spacer above and below them. If card heights vary with their text, the page must measure each row, and running sums of the measured heights replace the fixed pattern.

**Follow-ups:**

1. **Offsets:** Suppose the reader has loaded the first 12 stories and one new story arrives on top. Offset 12 then returns the old 12th story again, and a deletion makes the page skip a story. The set of ids hides the repeats but cannot recover a skipped story. I would ask for a cursor that names the last story seen, or for a snapshot time that is sent with each offset request.
2. **Short first page:** An observer reports when the visibility of the marker changes. If the marker stays visible after a page loads, the same observer sends no second report. The effect therefore creates a new observer after each answer, and a new observer reports the current state once. Loading continues until the screen is full or the feed ends.
3. **Topic tabs:** The old request must not write into the new feed. The simplest way is to give `Feed` a `key` equal to the topic, so React builds a new store for each topic. Inside one store, `reset()` aborts the request and also ignores its answer, because a dummy helper may not honor the abort signal. With the `key` approach the old request keeps running, but its answer reaches only the old store, which no component reads.
4. **Thousands of cards:** I would measure first. `memo` already stops old cards from drawing again when `total` does not change. The next step is `content-visibility: auto` in CSS with a size hint. After that I would draw only the visible rows with `visible_rows`. Removing cards from the page has costs: browser find-in-page misses them, and focus must be handled with care.
5. **Page jumps:** Each image has a fixed aspect ratio, so its space exists before it loads. Skeleton cards hold space for the next page. New cards go only at the end, and their place depends on the index, so earlier cards keep their positions.
6. **Accessibility:** The list uses the `feed` role, each card is an `article` that can take focus, and `aria-busy` marks a load. The feed pattern also expects Page Down and Page Up to move between articles, which I would add next. A footer is hard to reach under an endless list, so I would offer a "Load more" button after a few automatic pages.
7. **Back button:** I would keep the store above the route, or cache its stories and cursor by topic. On return, the page draws the cached stories first and then restores the scroll position. Restoring before the cards exist would land in the wrong place.
8. **Testing:** The store gets unit tests with a fake `fetchPage` whose promises the test resolves by hand. Component tests use a fake `IntersectionObserver`. One browser test scrolls the real page and checks that each id appears once and that a forced failure shows the retry button.

**Pitfalls:**

- A React state variable is a poor guard against two loads, because two events can read the same old value before the next render. The store changes its own field at once.
- An automatic retry on error can loop, because the marker is still visible. This page waits for the button.
- The check `if (!nextCursor)` treats an empty string as the end. The code compares with `null`.
- An empty page is not the end while a next cursor exists.
- Using the array index as the React key hides bugs when the list changes. The article id is the right key.
- Skeletons sit inside the same grid, because the `nth-child` count then continues and the real cards take the same places.

**How to say it in the interview:**

1. "First I will read the fetch helper, because its paging style and its end signal decide my state."
2. "I model the feed with one status: idle, loading, error or done. A load can start only from idle, so fast scrolling cannot send the same request twice."
3. "I will get one static page of cards on the screen, then the grid pattern, and then paging. This way something works at every step."
4. "For infinite scroll I put a marker after the last card and observe it with a 600 pixel margin. I observe again after each page, so a tall screen also fills up."
5. "Now I handle repeats, failure with a retry button, the empty feed and the end message."
6. "With the remaining time I would test the store with hand-resolved promises, check the phone layout, and discuss drawing only the visible rows."
