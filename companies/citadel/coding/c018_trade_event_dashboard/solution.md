# c018: Live trade and quote dashboard in React

The source gives only the event fields, so there is no source example to check. The examples in `question.md` were written for this bank, and the code matches all of them.

**Clarifying questions:**

- Which sections do you want? The examples name "quote", which is an event type, and "sell", which is a side. I propose three sections: quotes, buys and sells.
- Which statistics matter? I propose trade count, buy and sell volume, VWAP, quote count and average spread.
- Does an event that is exactly 30 seconds old still count? The prompt removes events that are older than 30 seconds, so I keep it.
- Is the 30-second window measured on the event timestamp or on the arrival time? I use the event timestamp.
- Can events arrive late, out of order or twice? I handle all three cases.
- Should the page show the events from a pause after resume? I will say yes and explain why.
- Does the stream function return a way to unsubscribe? I need one for cleanup.

**Brute force:** Keep every event in one array. On each event and on each timer tick, filter the array by age, compute the statistics and sort each section. With $N$ events so far, one update costs $O(N \log N)$ time, and memory grows all day. A page that has been open for hours becomes slow. This version is still useful as the reference in the tests.

**Optimal approach:** Split the page into three parts that change for different reasons.

1. **Feeds:** Each section is a list sorted by timestamp and cut to 200 events. An event that arrives in order goes on the end, and a late one goes in by binary search.
2. **Summary:** Keep running integer sums. Add an event to the sums when it arrives, and subtract the same event when it leaves the window. A min-heap ordered by timestamp gives the next event to leave, even when events arrived out of order.
3. **View:** The page reads the live data while it runs. Pause takes a copy of what is shown, and resume throws the copy away.

The key insight for pause is that only the view needs to stop. The data underneath keeps taking events and keeps dropping old ones. No separate buffer is needed, resume is immediate, and a long pause does not use more memory than normal running. The result equals storing the events and replaying them on resume.

The summary also changes when nothing arrives, because events get old. The page therefore needs a timer as well as removal on arrival. In the Python model the timer is `tick(now)`.

**Why it is optimal:**

- **Work per event:** Every event has to be read once, so constant time per event is the least possible. The running sums reach that. The heap adds a factor of $\log W$ on removal, which is the price of accepting late events.
- **In-order streams:** If timestamps never go backward, a plain queue replaces the heap. Each event enters and leaves once, so the summary work is $O(1)$ amortized per event. That matches the bound.
- **Memory:** The exact edge of the window depends on the timestamp and values of each active event. This design stores each active event once, plus the capped feeds. I do not claim that no smaller exact design exists.

**Complexity:** Let $W$ be the number of events in the window and $F$ the feed limit.

| Operation | Time |
|---|---|
| `receive` | $O(\log W + F)$, plus $O(\log W)$ for each event that expires |
| `tick`, `resume` | $O(\log W)$ for each event that expires, and $O(1)$ when none does |
| `summary` | $O(1)$ |
| `section`, `pause` | $O(F)$ |
| Space | $O(W + F)$ |

Each event expires at most once, so expiry costs $O(\log W)$ amortized per event. The $F$ in `receive` is a shift inside a list of at most 200 entries, so it is small in practice.

**Variants:**

1. **Two meanings of resume:** `"catch_up"` keeps feeding the data during the pause. `"skip"` throws the events away and counts them. In skip mode the summary covers less than the real market for up to 30 seconds after resume. The page should then show the missed count next to the numbers.
2. **High and low price:** A sum can be undone by subtracting, but a maximum cannot. `RollingHighLow` keeps two queues. When a new price arrives, it removes earlier prices from the back that are not better. Those prices leave the window no later than the new one, so they can never be the answer again. The front of each queue is the answer. Each price enters and leaves a queue at most once, so the cost is $O(1)$ amortized. Old prices leave the front only inside `high_low`. The page must therefore call it on every timer tick, or a price that falls all day makes the first queue grow. This needs timestamps in order. With late events I would use two heaps and remove expired entries at the top. An expired entry below the top stays in its heap, so a price that rises all day would make the max-heap grow. I would therefore rebuild a heap from its unexpired entries each time its size has doubled since the last rebuild.

**React version:** The store below is plain JavaScript, and the component only connects it to React. The store assumes valid events. It keeps `active` as a sorted array, because JavaScript has no built-in heap. An in-order event is a plain append there, and a very late one costs a longer shift.

**What was run:** The store ran in Node 25.9 against the Python class in catch-up mode. The window was cut to 40 ms and the feeds to 4 events, so that both limits were reached often. The view agreed after all 24,000 steps of 60 random streams. The React component was **not run**, because no React install was used here. Test it in a browser before you rely on it.

```js
const WINDOW_MS = 30_000;
const FEED_LIMIT = 200;
const SECTIONS = ["quote", "buy", "sell"];
const sectionOf = (e) => (e.tradeType === "quote" ? "quote" : e.side);

function createStore() {
  let feeds = { quote: [], buy: [], sell: [] }; // newest first
  let active = [];  // ascending by timestamp, live part starts at head
  let head = 0;
  let clock = 0;
  const places = new Map(); // id -> number of lists that still hold it
  const totals = { trades: 0, buy: 0, sell: 0, notional: 0, quotes: 0, spread: 0 };
  const listeners = new Set();

  const apply = (e, sign) => {
    if (e.tradeType === "quote") {
      totals.quotes += sign;
      totals.spread += sign * (e.ask - e.bid);
    } else {
      totals.trades += sign;
      totals[e.side] += sign * e.size;
      totals.notional += sign * e.price * e.size;
    }
  };
  const leave = (id) => {
    const left = places.get(id) - 1;
    if (left === 0) places.delete(id);
    else places.set(id, left);
  };
  const advance = (now) => {
    clock = Math.max(clock, now);
    while (head < active.length && active[head].timestamp < clock - WINDOW_MS) {
      apply(active[head], -1);
      leave(active[head].id);
      head += 1;
    }
    // Drop the dead front only when it is at least half of the array.
    if (head * 2 >= active.length) {
      active = active.slice(head);
      head = 0;
    }
  };
  const snapshot = (paused) => {
    const volume = totals.buy + totals.sell;
    return {
      paused,
      feeds,
      summary: {
        tradeCount: totals.trades,
        buyVolume: totals.buy,
        sellVolume: totals.sell,
        vwap: volume ? totals.notional / volume : null,
        quoteCount: totals.quotes,
        averageSpread: totals.quotes ? totals.spread / totals.quotes : null,
      },
    };
  };

  let view = snapshot(false);
  const publish = (next) => {
    view = next;
    listeners.forEach((listener) => listener());
  };

  return {
    // The stream calls this. It changes data only and does not render.
    receive(e, now) {
      advance(now);
      if (places.has(e.id)) return;
      places.set(e.id, 1);

      const name = sectionOf(e);
      const rows = feeds[name];
      let i = 0;
      while (i < rows.length && rows[i].timestamp > e.timestamp) i += 1;
      const next = [...rows.slice(0, i), e, ...rows.slice(i)];
      if (next.length > FEED_LIMIT) leave(next.pop().id);
      feeds = { ...feeds, [name]: next }; // a new object, so old views stay valid

      if (e.timestamp >= clock - WINDOW_MS) {
        let j = active.length;
        while (j > head && active[j - 1].timestamp > e.timestamp) j -= 1;
        active.splice(j, 0, e);
        apply(e, 1);
        places.set(e.id, (places.get(e.id) ?? 0) + 1);
      }
    },
    // A timer calls this. It expires old events and renders at a fixed rate.
    tick(now) {
      advance(now);
      if (!view.paused) publish(snapshot(false));
    },
    pause() {
      if (!view.paused) publish({ ...view, paused: true });
    },
    resume(now) {
      advance(now);
      publish(snapshot(false));
    },
    getView: () => view,
    listen(listener) {
      listeners.add(listener);
      return () => listeners.delete(listener);
    },
  };
}
```

```jsx
import { useEffect, useState, useSyncExternalStore } from "react";

const RENDER_EVERY_MS = 250;

export function Dashboard({ subscribe }) { // subscribe(callback) returns unsubscribe
  const [store] = useState(createStore);
  const view = useSyncExternalStore(store.listen, store.getView);

  useEffect(() => {
    const unsubscribe = subscribe((event) => store.receive(event, Date.now()));
    const timer = setInterval(() => store.tick(Date.now()), RENDER_EVERY_MS);
    return () => {
      unsubscribe();
      clearInterval(timer);
    };
  }, [subscribe, store]);

  return (
    <main>
      <button onClick={() => (view.paused ? store.resume(Date.now()) : store.pause())}>
        {view.paused ? "Resume" : "Pause"}
      </button>
      <dl>
        {Object.entries(view.summary).map(([name, value]) => (
          <div key={name}><dt>{name}</dt><dd>{value ?? "none"}</dd></div>
        ))}
      </dl>
      {SECTIONS.map((name) => (
        <section key={name}>
          <h2>{name}</h2>
          <ul>
            {view.feeds[name].map((e) => (
              <li key={e.id}>
                {new Date(e.timestamp).toLocaleTimeString()}{" "}
                {name === "quote"
                  ? `${e.bid} x ${e.bidSize} / ${e.ask} x ${e.askSize}`
                  : `${e.size} @ ${e.price}`}
              </li>
            ))}
          </ul>
        </section>
      ))}
    </main>
  );
}
```

The page redraws every 250 ms, so an expired event can stay on the screen for up to about 250 ms. If the interviewer wants a simpler version, `useReducer` with the actions `event`, `tick`, `pause` and `resume` also works. The reducer must then return new state and must not change the old one, because React can call it twice in development.

**Follow-ups:**

1. **What does resume do?** My page catches up. The summary is defined as the last 30 seconds of the market, so leaving out events from the pause would make it wrong right after resume. The reader paused to look at something, and that does not mean the events should be lost. The cost is that the feed jumps on resume, and a label such as "42 new" would help. Continuing from the live point is a fair choice when only new events matter, but the page should then mark the gap.
2. **What if the stream goes quiet?** The timer keeps moving the clock, so old events leave the summary. After more than 30 seconds without events the counts are zero, and VWAP and spread show no value. The feeds keep their last events. Without the timer the old numbers would stay on the screen.
3. **How do you avoid old state?** The subscription effect runs once, so its callback keeps the variables of that first render. Code such as `setEvents([event, ...events])` then loses events. The callback must use `setEvents(prev => ...)`, a reducer, or a store outside React. I use a store, and the effect returns a cleanup that ends the subscription and the timer.
4. **How do you handle 10,000 events per second?** I separate taking events in from drawing. The callback only updates the store, and the page redraws four times per second. The feed is cut to 200 rows, and list virtualization can draw fewer. The window would hold about 300,000 events. If that is too much, I add up events in buckets of 100 ms and drop whole buckets. The edge of the window is then off by up to 100 ms. The last step is to move the store into a Web Worker.
5. **What about a pause of two hours?** Memory stays at the active window, the capped feeds and one frozen view. A simple buffer would hold every event of the two hours, and replaying it could block the page. If a buffer is required, it only needs the events of the last 30 seconds and the newest 200 of each section.
6. **What if the clocks differ?** If the browser runs 5 seconds ahead, events leave 5 seconds early. If it runs behind, they stay too long. I estimate the offset, for example as the smallest recent value of arrival time minus event timestamp, and correct `now` with it. That estimate also contains the smallest network delay. A time exchange with the server is better when it is available.
7. **What if events are sent again?** The page ignores an `id` that it still holds, so a repeated event does not count twice. For a gap after a reconnect, I would ask the server to send events after the last `id` or sequence number. If it cannot, the page should mark the summary as incomplete for 30 seconds.

**Pitfalls:**

- Expiring events only when a new one arrives leaves old numbers on a quiet page.
- Removing an event at exactly 30,000 ms breaks the stated rule, which removes only older events.
- An effect without cleanup leaves two subscriptions after a remount, and each event then counts twice.
- Freezing the feeds but not the summary shows two different moments on one page.
- Float sums that are added to and subtracted from all day drift away from the true value. Integer cents stay exact.
- Using the array index as the React key makes React update every row when an event is added at the top.
- Changing an array in place and passing the same reference to React means that no redraw happens.
- An event with a timestamp far in the future stays in the window for a long time. A real page should reject or clamp it.

**How to say it in the interview:**

1. "The section examples mix a type and a side, so I will use quotes, buys and sells. For the summary I will show counts, volume, VWAP and average spread. Is that fine?"
2. "I will write down the time rule first. An event counts while its age is at most 30 seconds, measured on its own timestamp."
3. "The simple version filters all events on each update. I will keep running sums, add an event when it arrives and subtract it when it expires."
4. "Events also expire when nothing arrives, so I need a timer. The same timer can control how often I draw."
5. "Pause freezes the view while the data keeps updating. Resume then shows the correct last 30 seconds, and memory stays bounded. The other option is to skip the gap, and then I would mark the summary as incomplete."
6. "I will test the 30-second edge, a quiet stream, a late event, a repeated event and a remount."
