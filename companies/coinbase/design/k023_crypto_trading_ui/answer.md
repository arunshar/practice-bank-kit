# k023: Frontend of a crypto trading platform, design answer

**Short version:** The screen has two kinds of data with opposite needs. Market data is fast and replaceable, so we batch it and drop old values. Order data is slow and must be right, so the server decides every status and each order has an id that makes retries safe. We build the page from layers of components. The lower layers receive plain values and know nothing about the network, so other teams can use them again.

**Time plan (45 minutes):** Spend 5 minutes on scope, 4 on scale, 6 on the stack, 10 on components, 10 on live data and orders, 7 on A/B testing, and 3 on failures and trade-offs.

**Clarify:**

- "Who is the user, a beginner or an active trader?" We assume an active retail trader. The beginner flow is a variant.
- "Which screens are in scope?" We take one market page with a list, chart, book, trades, ticket and open orders.
- "Do we need web only, or native apps too?" We assume a responsive website.
- "How fresh must prices be?" We propose 300 ms at p95.
- "Does a design system exist already?" We assume that basic tokens exist and that we own the trading components.
- "Who else will use these components?" We assume a portfolio page and a public price page.
- "What does the business want to improve?" We need this answer for the A/B test. We assume that the goal is more users who finish an order that they started.

The must-have properties come in this order: a truthful order status, truthful prices, fast input, and then visual polish.

**Scale:**

All inputs are our assumptions. The frontend question is how much data one browser receives and draws. We ask the gateway to merge changes into one update every 100 ms.

| Stream for one screen | Arithmetic | Rate |
|---|---|---|
| Order book of a hot market | 50 changes x 24 B = 1.2 KB, 10 times per second | 12 KB/s |
| Trades of a hot market | 50 per second x 80 B | 4 KB/s |
| Market list | 20 visible rows x 2 per second x 60 B | 2.4 KB/s |
| Current candle | 1 per second x 100 B | 0.1 KB/s |
| Total | | 18.5 KB/s, or 148 kbit/s |

- **Data use:** 18.5 KB/s is about 67 MB per hour. That is fine on a desktop and too much on a phone plan. Phones therefore get a slower tier with 2 updates per second and fewer levels.
- **Drawing without batching:** Suppose one React update of the book takes 2 ms. At 500 changes per second, that is 1,000 ms of work per second, so the main thread is fully busy.
- **Drawing with batching:** Ten updates per second take 20 ms per second, or 2% of the main thread. This one decision matters more than any other speed trick.
- **Gateways:** At 20,000 connections per server, 1 million screens need 50 servers. We run 75 for spare capacity. The worst case per server is 20,000 x 18.5 KB/s = 370 MB/s, or about 3 Gbit/s.
- **First load:** 200 KB of JavaScript takes about 1 second at 1.6 Mbit/s. The chart library loads after the shell.
- **Chart history:** 300 candles x 48 B is about 14 KB, so one request is enough.

**Tech stack:**

| Need | Choice | Reason | Alternative and when it wins |
|---|---|---|---|
| Language | TypeScript in strict mode | It catches mixed-up units and missing states early. | Plain JavaScript suits only a throwaway demo. |
| UI library | React | It has a large component ecosystem, and hiring is easy. | Solid or Svelte do less work per update. They win if the team knows them. |
| Page framework | Next.js or a similar server renderer | Public price pages need fast first paint and search indexing. | A plain Vite app is simpler if every page sits behind a login. |
| Server data | TanStack Query | It handles caching, retries and refetching for normal requests. | A small fetch wrapper works for a few endpoints. |
| Live data | A small store outside React, read with `useSyncExternalStore` | Each component subscribes to one slice, so a price tick does not redraw the page. | Redux works if updates are batched and selectors are narrow. |
| Chart | A canvas chart library behind our own wrapper | Canvas draws hundreds of candles cheaply. | SVG is easier to style and suits small sparklines. |
| Styling | CSS variables for tokens, plus CSS modules or Tailwind | Themes change without a new render. | Runtime CSS-in-JS adds cost on each update. |
| Base widgets | A headless accessible library | Focus, keyboard and ARIA behavior are hard to write well. | Write our own only for a widget that does not exist. |
| Tests | Vitest, Testing Library, Playwright, Storybook | They cover logic, components, full flows and visual changes. | Any equal set is fine. |

The interviewer cares about the reasons more than the names. State the need first, then the choice, then the case where you would choose differently.

**API:**

Reads and orders use HTTPS. Live data uses WebSocket. Every amount is a decimal string. Prices in the book are integer ticks.

```text
GET  /v1/products                       id, base, quote, tick_size, base_increment, min_size, status
GET  /v1/products/{id}/candles          ?interval=1m&limit=300
GET  /v1/products/{id}/book             seq, bids[[ticks, size]], asks[[ticks, size]]
GET  /v1/accounts                       currency, available, held, version
GET  /v1/orders?status=open&cursor=...  open orders, one page at a time
POST /v1/orders/preview                 fee, total, average price, warnings, valid_until
POST /v1/orders                         client_order_id, product_id, side, type, size, limit_price,
                                        max_slippage, submit_deadline
     201 order | 409 same id with a different body | 422 reason code | 429 slow down
GET  /v1/orders/by-client-id/{client_order_id}
POST /v1/orders/{id}/cancel             202 cancel requested

WebSocket, public:   subscribe {channel: "book"|"trades"|"ticker"|"candle", product_ids, tier}
  book frame         {product_id, first_seq, last_seq, bids, asks, published_at}
WebSocket, private:  order and balance events, each with a version number
```

- **Two sockets:** The public socket carries no user data. A flood of prices then cannot delay an order event.
- **Shared frames:** The gateway encodes one frame per market and tier, and it sends the same bytes to every viewer. When a client is slow, the gateway drops that client's queue and sends a new snapshot.
- **Deadline:** The server refuses a request that arrives after `submit_deadline`. A delayed market order then cannot execute minutes later.

**Data model:**

Every piece of state has one owner. Most frontend bugs of this kind come from two copies that disagree.

| State | Owner | Rule |
|---|---|---|
| Selected market, chart interval, tab | URL | A link or refresh restores the view. |
| Book, trades, tickers | Live store | Keep the current book, the last 50 trades and visible tickers only. |
| Products, order history, fees | Query cache | Refetch on focus and after reconnect. |
| Open orders, balances | Query cache, updated by private events | Apply an event only if its version is higher. |
| Order form text | The ticket component | Keep the raw text, and convert it to a decimal on read. |
| Theme, layout | Local storage | Losing it does no harm. Never store tokens here. |
| Experiment variant | Server, sent with the page | It stays fixed for the session. |

```ts
type Decimal = string & { readonly __brand: "Decimal" };   // never a JavaScript number

type OrderView = {
  clientOrderId: string; orderId?: string; version: number;
  side: "buy" | "sell"; type: "market" | "limit";
  size: Decimal; filled: Decimal; limitPrice?: Decimal;
  status: "submitting" | "unknown" | "open" | "partially_filled"
        | "cancel_requested" | "filled" | "canceled" | "rejected";
  reason?: string;
};
```

`submitting`, `unknown` and `cancel_requested` are states of our screen. The other values come from the server.

**Architecture:**

```text
 HTTPS API            public socket               private socket
     |                     |                            |
     v                     v                            v
 +--------+      +------------------+        +--------------------+
 | query  |      | stream client    |        | user event client  |
 | cache  |<--+  | sequence checks, |        | version checks     |
 +--------+   |  | reconnect        |        +--------------------+
     |        |  +------------------+                   |
     |        +----------|------------------------------+
     |                   v
     |          +------------------+
     |          | live store       |  notifies at most once per frame
     |          | book, trades,    |
     |          | tickers          |
     |          +------------------+
     |                   |
     v                   v
 +-----------------------------------------------------------+
 | feature containers: hooks that connect data to components |
 +-----------------------------------------------------------+
     |            |             |            |            |
 MarketList   PriceChart    OrderBook   OrderTicket  OrdersTable
     \____________\_____________|____________/____________/
                                v
        trading parts: PriceText, AmountInput, StatusBadge
        base widgets:  Button, Tabs, Dialog, Table, Toast
        tokens:        color, space, type, motion
```

```text
 +----------------------------------------------------------------+
 | BTC-USD v   51,240.10   +1.8% 24h                   Live  o    |
 +-----------+-------------------------------+---------+----------+
 | Markets   | Chart                         | Book    | Buy Sell |
 | BTC-USD   |                               | asks    | Market   |
 | ETH-USD   |                               | spread  | Limit    |
 | SOL-USD   |                               | bids    | Amount   |
 |           |                               |         | Fee      |
 |           |                               | Trades  | [Buy]    |
 +-----------+-------------------------------+---------+----------+
 | Open orders | Order history | Balances                         |
 +----------------------------------------------------------------+
```

On a phone, the chart stays on top. The book, trades and orders become tabs, and the ticket opens from a fixed button at the bottom.

**Deep dives:**

**1. Reusable components:**

We use four layers. A component may import only from a layer below it, and a lint rule enforces this.

| Layer | Examples | What it knows |
|---|---|---|
| Tokens | color, spacing, motion | It holds design values only. |
| Base widgets | Button, Tabs, Dialog, Table | It knows accessibility and style, and nothing about money. |
| Trading parts | PriceText, AmountInput, OrderBook, OrderTicket | It knows prices and sizes, and nothing about the network. |
| Features | MarketPage, OrderBookContainer | It connects data, permissions, analytics and experiments. |

The contract of the order book shows the rules in practice.

```tsx
type OrderBookProps = {
  bids: readonly BookRow[];            // already sorted and cut to the depth
  asks: readonly BookRow[];
  tickSize: Decimal;
  status: "loading" | "live" | "stale" | "error";
  onPriceSelect?: (price: Decimal) => void;     // the ticket fills in this price
  renderEmpty?: () => React.ReactNode;
};

function OrderBookContainer({ productId }: { productId: string }) {
  const book = useBook(productId, { depth: 15 });   // reads the live store
  const { setLimitPrice } = useTicketDraft();
  return <OrderBook {...book} onPriceSelect={setLimitPrice} />;
}
```

- **Plain inputs:** The component takes values and callbacks. It can run in Storybook, in a test or on a marketing page without a socket.
- **All states are required:** `status` is a required prop, so nobody can forget the stale view.
- **Logic apart from looks:** `useOrderTicket` holds the ticket rules. The advanced ticket and the simple "$100 of BTC" ticket share this hook and draw different screens.
- **Composition over flags:** `OrderTicket` accepts parts such as `OrderTicket.Amount` and `OrderTicket.Summary`. A growing list of boolean props is a sign that the component should be split.
- **When to extract:** We share a component after a second real use. An early guess at a shared API is costly to undo.
- **Release rules:** The package uses semantic versions. Each component has stories for every state, an accessibility check and a visual snapshot in light and dark themes. A breaking change ships with an automated code change for its users.

`AmountInput` deserves care because every order passes through it. It keeps the raw text while the user types, so "0." and an empty field are legal. It accepts pasted text with commas, follows the user's decimal mark and never moves the caret. It rounds a computed size down to the product's increment. It tells the user about too many digits and does not silently change what they typed.

**2. A correct order book under load:**

The store applies frames in sequence and stops when one is missing. Example 1 of the question was run through this code.

```ts
type Level = [ticks: number, size: string];          // price in integer ticks, "0" removes the level
type Frame = { first: number; last: number; bids: Level[]; asks: Level[] };
type Snapshot = { seq: number; bids: Level[]; asks: Level[] };

class BookStore {
  private bids = new Map<number, string>();
  private asks = new Map<number, string>();
  private seq = -1;
  private waiting: Frame[] = [];                      // frames that arrive before the snapshot
  status: "syncing" | "live" = "syncing";

  onSnapshot(s: Snapshot): void {
    this.bids = new Map(s.bids);
    this.asks = new Map(s.asks);
    this.seq = s.seq;
    this.status = "live";
    const queued = this.waiting;
    this.waiting = [];
    queued.forEach((f) => this.onFrame(f));
  }

  onFrame(f: Frame): void {
    if (this.status === "syncing") { this.waiting.push(f); return; }
    if (f.last <= this.seq) return;                   // old or repeated frame
    if (f.first > this.seq + 1) {                     // gap: keep the frame and ask for a snapshot
      this.status = "syncing";
      this.waiting.push(f);
      return;
    }
    for (const [p, s] of f.bids) s === "0" ? this.bids.delete(p) : this.bids.set(p, s);
    for (const [p, s] of f.asks) s === "0" ? this.asks.delete(p) : this.asks.set(p, s);
    this.seq = f.last;
  }
}
```

- **Order of steps:** The client subscribes first and loads the snapshot second. The other order can lose the updates between the two steps.
- **Overlap is safe:** Each size is an absolute value and not a difference. Applying part of a frame twice gives the same book.
- **Limit on waiting frames:** Production code caps the waiting list at 100 frames and starts again with a new snapshot.
- **Drawing:** The store marks itself as changed and notifies React once per animation frame. Rows have a fixed height, use the price as the key and skip drawing when their values are equal.
- **Depth bars:** The bar behind each row uses a CSS transform, so it does not trigger layout. Digits use a fixed-width style, so the columns do not shake.
- **Hidden page:** After 30 seconds in the background, the client unsubscribes from the book. It loads a new snapshot when the user returns.
- **Web Worker:** We start without one, because ten small frames per second are cheap to parse. We move parsing to a worker if profiling shows tasks over 50 ms.

**3. Placing an order without lies:**

```text
 editing -> previewed -> submitting -> open -> partially_filled -> filled
                             |          |             |
                             |          +-> cancel_requested -> canceled (or filled first)
                             +-> rejected (with a reason)
                             +-> unknown -> look up by client order id -> true status
```

1. The ticket creates a `client_order_id` when the user confirms the preview. The id stays the same for every retry of that order. The client saves the id and the order body in session storage before it sends, so a page reload can still look the order up.
2. A synchronous guard ignores the second click, and the button is then disabled. The id protects us when the guard fails, for example with two network retries.
3. On success, the row shows the status from the server.
4. On a timeout, the row says "Checking your order". The client looks up the id with growing delays.
5. If the server does not know the id before the deadline, the client may send the same body and id again. A missing id is final only after the deadline plus a short margin, because a request that arrived just in time may still be committing. The lookup must read the primary database and not a lagging replica. The order was then not placed. The user must confirm a new preview.
6. The form keeps the user's input after a rejection, and the message says how to fix it.

We do not use optimistic success here. An optimistic "like" button is harmless, but a false "Filled" can make someone sell coins that they do not own. The instant feedback is the `submitting` row, which is true.

- **Balance check:** The browser checks the balance to help the user, and the server checks it again to protect the money.
- **Amounts:** `0.1 + 0.2` is not `0.3` in JavaScript numbers. We use a decimal library or scaled `BigInt` values, and we format only at the last step.
- **Moving price:** A market order shows an estimated average price and carries `max_slippage`. If the preview is older than `valid_until`, the ticket asks for a new preview.
- **Stale prices:** The server sends a heartbeat every second, so a quiet market does not look broken. If the last frame or heartbeat is older than 5 seconds, the page shows "Prices delayed" and pauses market orders. Canceling still works, because it does not depend on the price stream.

**4. Reconnecting:**

The client waits a random time between 0 and a limit before each attempt. The first limit is 10 seconds, and it doubles after each failure up to 40 seconds. If one gateway dies, its 20,000 clients would otherwise return at once. Spread over the first 10 seconds, they arrive at 2,000 per second. After a reconnect, the client loads new snapshots, refetches open orders and balances, and only then shows "Live".

**5. A/B testing:**

Suppose we test a ticket that shows the full cost earlier in the flow.

- **Hypothesis:** Showing the fee before the last step helps more users finish the order that they started, because the total no longer surprises them.
- **Unit:** We assign by user id and not by session. A trader must not see two different tickets on two days or on two devices.
- **Who counts:** A user enters the test when the ticket is first shown to them. Users who never open the ticket only add noise.
- **Deciding metric:** We measure the share of exposed users who have an order accepted within 24 hours. Each user counts once, so the samples are independent.
- **Guardrails:** We watch rejected orders, cancels within 10 seconds, support contacts, client errors, input delay and accepted order latency. A test may not win by making people trade by mistake.
- **Sample size:** We use `n = 16 p (1 - p) / d^2` per group, for 80% power at the 5% level. With a base rate of 20% and a change of 1 percentage point, `n = 16 x 0.16 / 0.0001 = 25,600`. For a change of 0.2 points, `n` grows to 640,000.
- **Duration:** Two groups of 25,600 users arrive in about one day at 50,000 new users per day. We still run two full weeks, because weekdays and weekends differ and crypto markets move a lot. The 0.2 point test would need about 26 days even at that steady rate.
- **Volatile markets:** Both groups run at the same time, so a price jump hits both. It can still change who trades that day, so we check the result by day.
- **Delivery:** The server picks the variant and includes it in the first HTML. The page then does not flash the old ticket. If the assignment service fails, the user gets the control version, and we do not count that user as exposed.
- **Stable variant:** The variant cannot change while a ticket is open.
- **Checks:** We run an A/A test first. We alert if a planned 50/50 split differs by more than chance allows, because that usually means a logging bug.
- **Stopping:** We fix the end date before the start, or we use a sequential test that allows early looks. Checking a normal p-value every day finds false winners. A guardrail breach stops the test at any time.
- **Rollout:** We go to 1%, 10% and 50%, with a remote switch that turns the variant off without a release. We delete the losing code within two weeks after the decision.
- **Limits on what we test:** We never test hiding a fee or a risk notice. Trading volume is not our success metric, because more trades are not always good for the user.

**6. Accessibility:**

- **Color:** Direction also has a sign or an arrow. The user can swap or change the red and green colors.
- **Screen readers:** The live book is a table, and its changes are not announced. A button reads the current best bid and ask on request. Order status changes use a polite live region.
- **Keyboard:** Every action works from the keyboard. Single-key shortcuts for orders are off by default and still need a confirmation.
- **Motion:** Price flashes stop when the user prefers reduced motion.

**7. Security:**

- **Session:** The token lives in an HttpOnly, Secure, SameSite cookie, and state-changing calls check a CSRF token. The private socket checks the `Origin` header when it opens, because browsers do not apply the usual cross-origin rules to WebSocket.
- **Scripts:** A strict content security policy with nonces limits which scripts run. The trading page has no third-party tags.
- **Framing:** `frame-ancestors 'none'` stops another site from placing our button under its own.
- **Risky actions:** Large orders and new devices need a second factor. The server decides when.
- **Logs:** Analytics events never hold tokens, full balances or addresses.

**8. Tests:**

- **Unit:** We test decimal math, book updates and the order status rules. Property tests drop, repeat and reorder frames, and then compare the book with a simple reference.
- **Component:** We test every ticket state with a fake API.
- **End to end:** Playwright covers buy, reject, timeout, cancel and reconnect against a test server.
- **Speed:** The build fails above 200 KB. A recorded hot market is replayed to check input delay.

**9. Build plan for the mockup round:**

This plan assumes 60 minutes. The main risk is a polished half of the screen with nothing that works.

| Minutes | Work |
|---|---|
| 0 to 5 | Watch the animation twice. List the regions, the states and what triggers each change. Ask which parts matter most. |
| 5 to 15 | Build the static layout with CSS grid and fixed sample data. |
| 15 to 35 | Add the main interaction, which is usually the ticket with side, amount, total and validation. |
| 35 to 45 | Add a fake price feed behind a `subscribe(callback)` function, with cleanup on unmount. |
| 45 to 52 | Add motion, such as the price flash or the tab change. |
| 52 to 60 | Test the empty, error and loading states, then say what you would do next. |

Common bugs in this round are a timer that is never cleared, a stale value inside an interval callback, an array index used as a key, and derived totals copied into state.

**Trade-offs:**

| Decision | We choose | We give up | We would switch when |
|---|---|---|---|
| Live transport | WebSocket | Server-sent events are simpler and pass through more proxies. | The page only shows prices and never changes its subscriptions often. |
| Update rate | 10 per second | Users do not see every single change. | Professional traders need the full feed, which should go to an API client. |
| Rendering | Server shell, client trading area | We run and pay for a render server. | All pages are behind a login. |
| Order feedback | True `submitting` state | The screen feels slower than optimistic success. | We would not switch for money. |
| Code structure | One app with clear packages | Teams share one release train. | Several teams block each other, and separate frontends are worth the extra weight. |
| Chart | Library behind a wrapper | We accept its limits and size. | Product needs drawing tools that it cannot support. |

**Failure modes and monitoring:**

| Failure | What the user sees | How we recover |
|---|---|---|
| Socket closes | "Reconnecting" badge and dimmed prices | Random growing delay, then new snapshots |
| Missing sequence | Book marked as updating | New snapshot for that market only |
| Socket open but silent | "Prices delayed" after 5 seconds | Heartbeat check, then reconnect |
| Order request times out | "Checking your order" | Lookup by client order id |
| Private socket down | Orders still load | Poll open orders every 5 seconds |
| Chart code fails to load | The chart area shows a retry button | An error boundary keeps the ticket working |
| Bad release | Errors rise for the new version | Remote switch or rollback, compared by version |
| Exchange halts a market | Clear notice, submit disabled | A product status event reopens it |

We collect these numbers from real browsers, split by version, device, region and experiment variant:

- **Speed:** We track load time, input delay, layout shift and long tasks.
- **Data:** We track the age of the displayed price, sequence gaps per hour and reconnects. We estimate the clock offset from heartbeats, because the user's clock may be wrong.
- **Orders:** We track accepted, rejected and `unknown` orders, plus the time from click to true status.
- **Alerts:** We page someone when the `unknown` rate passes 0.1% for 5 minutes, when price age at p95 passes 1 second, or when accepted orders fall far below the usual level for that hour. We also measure the delay from `published_at` to the screen, corrected for the clock offset, and we page someone when its p95 stays above the 300 ms target for 5 minutes.

**Follow-ups:**

1. **A/B test of a new ticket:** Deep dive 5 has the full plan. The deciding metric is the share of exposed users with an accepted order, and guardrails cover mistakes and errors.
2. **500 changes per second:** The gateway merges them into 10 frames, the store notifies once per animation frame, and only changed rows draw.
3. **Timeout after "Buy":** The screen says that it is checking. It looks up the client order id and never guesses.
4. **Missed update:** Each frame carries its first and last sequence. A gap marks the book as stale and loads a snapshot.
5. **JavaScript numbers:** They are binary fractions, so many decimal amounts are not exact. They also lose whole units above 2^53. A coin with 18 decimals passes that limit at about 0.009 coins when it is counted in its smallest unit.
6. **Book on a marketing page:** The component must take plain props, have no socket or login code, use tokens for its theme, set its own size limits and load lazily. The marketing team writes a small container with a slower tier.
7. **Screen readers:** The table stays readable but silent. A summary is available on request, and only the user's own order events are announced.
8. **Six tabs:** Hidden tabs unsubscribe from fast channels. If the load still matters, one shared worker holds the sockets for all tabs. Logout is sent to every tab with `BroadcastChannel`.
9. **Server rendering:** We use it for public price pages and for the first shell. We do not use it for the book, because its content is old before the page becomes interactive.
10. **Compromised script:** The trading page loads no third-party scripts, and the security policy blocks unknown ones. Dependencies are pinned and reviewed. The server still demands a second factor for large orders, new devices and withdrawals. A script that runs in the page could still place small orders in the user's session, so server limits and alerts must cover that case.

**What changes for the variants:**

- **Mobile web:** The slow tier sends 2 updates per second, the book shows 8 levels, and the chart loads after the ticket is ready.
- **Simple buy flow:** The user types an amount in dollars. The page shows a quote with an expiry time, and it reuses `AmountInput`, the ticket hook and the order states.

**What a strong answer shows at each level:**

- **Entry level:** The candidate splits the page into sensible components, names a stack, uses a WebSocket for prices and handles loading and error states.
- **Mid level:** The candidate batches updates, separates server data from form state, prevents double orders and gives clear component contracts.
- **Senior level:** The candidate leads the scope, works out the numbers, handles sequence gaps and unknown orders, and designs a sound A/B test with guardrails.
- **Staff level:** The candidate also defines how many teams share the component package, how releases and experiments are governed, which contract the backend must offer, and what to leave out of the first version.

**Mistakes that cost points:**

- The candidate lists libraries without a need for each one.
- The candidate puts live prices in React context at the top of the page, so each tick redraws everything.
- The candidate shows an order as filled before the server says so.
- The candidate treats A/B testing as one sentence at the end, although reports say that it carries weight in this round.
- The candidate picks trading volume as the success metric and ignores harm to users.
