# c018: Live trade and quote dashboard in React

- **Kind:** coding
- **Topic:** two pointers and sliding window
- **Roles:** SWE, front end
- **Level:** not stated
- **Round:** tech screen
- **Difficulty:** medium
- **Reported month:** Jul 2026
- **Mentions:** 1 (a single report)
- **Source:** a reported Citadel interview (Jul 2026)

## Problem

You are given a stream function that already works. You pass it a callback, and it calls you once for each market event. Some events are trades and some are quotes. Build a React page on top of it. You do not write the stream itself.

Each event has these ten fields:

`id`, `timestamp`, `tradeType`, `side`, `size`, `price`, `bid`, `ask`, `askSize`, `bidSize`

The page must do three things.

1. **Feeds:** Show the events with the newest first, in separate sections by trade type. The report names a quote section and a sell section as examples.
2. **Summary:** Show summary statistics for the last 30 seconds. An event that is older than 30 seconds must stop counting.
3. **Pause and resume:** Pause stops the data on the page from changing. Resume starts the changes again. You choose what happens to the events that arrived during the pause, and you must explain that choice.

Styling does not matter. AI tools are not allowed in this round.

**Practice model:** The tests in this bank cover the logic behind the page in Python, because the rules for time and pausing can be checked without a browser. This part was designed for this bank. Write a class `Dashboard(window_ms=30000, feed_limit=200, resume_mode="catch_up")` with these methods. All times are whole milliseconds, and the caller passes the current time as `now`.

- `receive(event, now)` handles one event, given as a dictionary with the field names above.
- `tick(now)` tells the page that time has passed.
- `section(name)` returns the events that the page shows in `"quote"`, `"buy"` or `"sell"`, newest first. It shows at most `feed_limit` events.
- `summary()` returns the statistics that the page shows, as a `Summary` with six fields: `trade_count`, `buy_volume`, `sell_volume`, `vwap`, `quote_count` and `average_spread`.
- `pause()` freezes everything that `section` and `summary` return.
- `resume(now)` ends the pause.
- `missed_count` is a property. It holds the number of events that were thrown away during pauses.
- `paused` is a property. It is true from `pause()` until `resume(now)`.

A trade goes to the section of its side, and a quote goes to the quote section. `vwap` is the volume-weighted average price, which is the sum of price times size divided by the sum of size. The spread of a quote is `ask - bid`.

## Examples

The source gives only the list of event fields. It gives no worked example, so every example here was written for this bank. Prices are whole cents. Fields that do not matter are left out.

The examples use these events:

```text
A = {id: "A", timestamp: 1000, tradeType: "trade", side: "buy",  price: 10000, size: 10}
B = {id: "B", timestamp: 2000, tradeType: "trade", side: "sell", price: 10010, size: 30}
Q = {id: "Q", timestamp: 3000, tradeType: "quote", bid: 9990, bidSize: 5, ask: 10010, askSize: 7}
C = {id: "C", timestamp: 4000, tradeType: "trade", side: "sell", price: 10020, size: 20}
```

**Example 1:** feeds and summary. All four events arrive in order, each at its own timestamp.

```text
section("sell")  -> C, B
section("buy")   -> A
section("quote") -> Q
summary()        -> trade_count 3, buy_volume 10, sell_volume 50,
                    vwap 10011.666..., quote_count 1, average_spread 20.0
```

**Example 2:** time passes and no event arrives, continuing from Example 1.

```text
tick(31000)  -> A is exactly 30 seconds old and still counts, so trade_count is 3
tick(31001)  -> A no longer counts: trade_count 2, buy_volume 0, vwap 10014.0
section("buy") -> A   (the feed still shows it)
```

**Example 3:** pause with `resume_mode="catch_up"`. A arrives at 1000, then `pause()` is called, and B arrives at 2000.

```text
section("sell") -> empty, and summary().trade_count is 1
resume(2500)
section("sell") -> B, and summary().trade_count is 2
missed_count    -> 0
```

**Example 4:** the same steps with `resume_mode="skip"`.

```text
resume(2500)
section("sell") -> empty, and summary().trade_count is 1
missed_count    -> 1
```

## Constraints

The source states no limits. These are the choices of this bank.

- The stream can deliver thousands of events per second, so one event must not cause a pass over all events of the last 30 seconds.
- The page can stay open all day, and a pause can last for hours. Memory must not grow without limit in either case.
- The summary must be correct at every `tick`, even when no event has arrived for a while.
- `window_ms` and `feed_limit` are positive integers. `resume_mode` is `"catch_up"` or `"skip"`.
- An invalid argument raises `ValueError`, and the failed call changes nothing.

## Variants

The source shows no variants. Both of these were written for this bank.

1. **Two meanings of resume:** Support `"catch_up"`, where the page includes the events from the pause, and `"skip"`, where it continues from the live point. The source leaves this choice to the candidate.
2. **High and low price:** Add the highest and lowest trade price of the window. Write a separate class `RollingHighLow(window_ms=30000)` with `add(timestamp, price)` and `high_low(now)`. The second method returns `(high, low)`, or `(None, None)` for an empty window. Timestamps in this variant never go backward, so `add` raises `ValueError` for one that does.

## Follow-ups

The first one comes from the source. The rest were written for this bank.

1. Does resume apply the events from the pause, or does it continue from the current point of the stream? Why?
2. The stream goes quiet for a minute. What does the summary show, and what makes it change?
3. Events arrive very fast. How do you make sure that no update reads old React state?
4. The stream delivers 10,000 events per second. How do you keep the page responsive?
5. The user pauses for two hours. How much memory does the page use?
6. The event timestamps come from a server whose clock differs from the browser clock. What breaks, and how do you fix it?
7. The connection drops, and the server sends some events again. What does your page do?

## Assumptions

- **Sections:** The examples in the source mix an event type (quote) with a side (sell). This bank uses three sections: quote, buy and sell. `tradeType` is exactly `"quote"` or `"trade"`, and the `side` of a trade is exactly `"buy"` or `"sell"`.
- **Statistics:** The source does not name them. This bank uses the six fields of `Summary`. `vwap` and `average_spread` are `None` when there is nothing to average.
- **Window edge:** An event counts while `now - timestamp <= window_ms`. An event that is exactly 30,000 ms old counts, and one that is 30,001 ms old does not.
- **Feeds and age:** The 30-second rule applies only to the summary. A feed keeps old events until `feed_limit` pushes them out.
- **Late events:** Events can arrive out of timestamp order. A feed is sorted by `timestamp`, not by arrival. An event that arrives already too old appears in its feed and does not count in the summary.
- **Ties:** Of two events with the same timestamp, the one that arrived later is shown first.
- **Future timestamps:** An event with a timestamp after `now` counts at once.
- **Clock:** A `now` smaller than an earlier one is treated as the largest `now` seen so far.
- **Repeated ids:** An event is ignored when its `id` belongs to an event that is still in a feed or in the summary. Ids that have left both are forgotten.
- **Pause:** The feeds and the summary freeze together, so the page shows one consistent moment. `pause()` while paused does nothing. `resume(now)` while running acts like `tick(now)`.
- **After a pause:** On resume, the summary covers the 30 seconds before the `now` of the resume. An older event from the pause can appear in a feed without counting.
- **Skip mode:** Each valid event that arrives during the pause is thrown away and adds one to `missed_count`. An invalid event still raises `ValueError`.
- **Values:** `id` is a non-empty string. `timestamp` and `now` are integers of at least 0. `price`, `size`, `bid` and `ask` are positive integers, and the quote sizes are integers of at least 0. Booleans and floats are rejected.
- **Unused fields:** The quote fields of a trade and the trade fields of a quote are not checked. They can be missing.
- **Crossed quotes:** A quote whose bid is above its ask is accepted, and its spread is negative.
- **Copies:** The page keeps its own copy of each event. Changing a dictionary that was passed in or returned does not change the page.
- **High and low variant:** `RollingHighLow` uses the same window edge and clock rule. A price is a positive integer, and a timestamp after `now` counts at once.
- **One stock, one thread:** All events belong to one instrument, and one thread uses the object.
