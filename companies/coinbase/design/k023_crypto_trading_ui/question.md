# k023: Frontend of a crypto trading platform

**Metadata:** kind system-design | topic ML system design | roles Frontend | level not stated | round frontend system design (onsite) | reported May 2026 | mentions 1 | difficulty untagged

**Source:** a reported Coinbase interview (May 2026). The source is a one-line entry in a trend guide with two keywords, so the details below follow the standard form of this problem.

## Problem

Design the web user interface of a platform where people trade crypto. The report names two things that the answer must cover:

- **Tech stack (source):** Choose the framework and the main libraries, and defend each choice.
- **Reusable components (source):** Split the screen into components that other pages and teams can use again.

A complete answer also covers the parts below. We added them because a trading screen does not work without them.

- **Live data:** Show prices, an order book, recent trades and a chart that change many times per second.
- **Order entry:** Let a user build, check, submit and cancel an order, and show its true status.
- **State:** Decide where each kind of data lives, and how it recovers after a lost connection.
- **Quality:** Cover speed, accessibility, security and tests.
- **Experiments:** Explain how to run an A/B test on the trading screen. The guide says that frontend design rounds at Coinbase put heavy weight on A/B testing.

## Examples

The source gives no examples. We made these three cases to fix the expected behavior.

**Example 1 (order book updates):** A snapshot at sequence 100 has the levels below. The tick size is 0.01.

| Side | Levels (price: size) |
|---|---|
| Bids | 100.00: 2.0, 99.50: 1.0 |
| Asks | 100.50: 1.5, 101.00: 3.0 |

1. Update 101 sets the bid at 100.00 to size 0, so that level disappears.
2. Update 102 sets the ask at 100.50 to size 0.5.
3. The screen now shows a best bid of 99.50, a best ask of 100.50 and a spread of 1.00.
4. Update 104 arrives next. Update 103 is missing, so the book is marked as stale and the client loads a new snapshot.

**Example 2 (order preview):** A user has $1,000.00 and enters a limit buy of 0.02 BTC at $50,000.00. The assumed fee is 0.5%.

| Line | Value |
|---|---|
| Notional | 0.02 x 50,000.00 = $1,000.00 |
| Fee | $5.00 |
| Total | $1,005.00 |
| Result | The ticket shows that the user is $5.00 short, and the submit button stays disabled. |

The "Max" button fills in 0.01990049 BTC. That size costs $999.99962 with the fee. One more unit of 0.00000001 BTC would cost more than $1,000.

**Example 3 (double click and timeout):** A user clicks "Buy" twice, and the network then drops the response. Both requests carry the same client order id, so at most one order exists. The screen says that it is checking the order. It shows "Open" or "Rejected" only after the server confirms one of them.

## Constraints

The source gives no numbers. We use these assumptions:

- The peak is 1 million open trading screens, and there are 500 markets.
- A hot market has 500 order book changes and 50 trades per second.
- The book shows 15 levels on each side. The market list shows 20 rows at a time.
- A price reaches the screen within 300 ms at p95 after the exchange publishes it.
- The page meets these targets at the 75th percentile: largest contentful paint within 2.5 s, interaction to next paint within 200 ms, and layout shift of 0.1 or less.
- The first load has at most 200 KB of compressed JavaScript.
- The UI never shows a made-up price, balance or order status.

## Variants

1. **Whiteboard design (source, main form):** Discuss the tech stack and the reusable components of the trading UI.
2. **Onsite build (source):** The frontend onsite also includes building a trading UI in code from an animated mockup. The mockup's content is not shown. The answer has a build plan for this round.
3. **Mobile web (added for practice):** The same product must work on a small screen with a slow network.
4. **Simple buy and sell flow (added for practice):** A beginner wants to buy $100 of a coin without an order book.

## Follow-ups

The source reports no follow-ups. All of these were written for this bank, and the first one comes from the guide's remark on A/B testing.

1. How would you A/B test a new order ticket? Which metric decides, and what stops the test early?
2. The order book changes 500 times per second. How do you keep the page responsive?
3. A user clicks "Buy" and the request times out. What does the screen show?
4. The socket misses an update. How do you notice, and what do you do?
5. Why should you not use JavaScript numbers for amounts?
6. Another team wants your order book on a marketing page. What must be true of the component?
7. How do you make a table that changes all the time usable with a screen reader?
8. The user has the platform open in six tabs. What changes?
9. When would you use server rendering, and when would you not?
10. A third-party script on the page is compromised. What limits the damage?

## Assumptions

- **Product:** The page is an advanced spot trading screen for retail users. There is no margin, no derivatives and no chart drawing tools.
- **Screens in scope:** We design the market page with its list, chart, order book, trade list, order ticket and open orders. Login, identity checks, deposits and withdrawals exist elsewhere.
- **Platform:** The target is a responsive website on current browsers. A native app is out of scope.
- **Order types:** The ticket supports market and limit orders.
- **Backend:** Matching, balances and the price stream already exist. We define the contract that the frontend needs from them. Questions k020 to k022 cover the backend.
- **Freshness:** The book and chart may lag by a few hundred milliseconds. The order status must always match what the server says.
- **Framework:** We choose React with TypeScript. The guide says that the assessment accepts React, Vue or Angular, so the same design should be explained without depending on one of them.
- **Mockup round:** We assume a 60 minute build with a static or fake data feed. The candidate should confirm both points.
- **Fees:** A flat 0.5% is used only for the arithmetic. The real fee always comes from the server.
