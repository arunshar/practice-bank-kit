# k020: Page with real-time asset prices

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated, and the one full report comes from a candidate with a master's degree | **Round:** system design in the onsite loop | **Reported month:** Dec 2025 (interview held between Apr and Jun 2025), also in the May 2026 trend guide | **Mentions:** 5 | **Difficulty:** untagged, and the guide describes a high bar

**Source:** a reported Coinbase interview (Dec 2025). The trend guide ranks this fifth among all topics, and it is the most frequent design prompt. The candidate's report also calls it a common Coinbase topic.

## Problem

Design a web page that lists many assets and keeps their prices current while the user watches. The model is the public Explore page of Coinbase, where a visitor browses assets and sees prices move without a reload.

The report and the guide give only the topic, so the candidate must set the scope. Settle these four points before you draw anything:

1. **Real time:** Decide how old a displayed price may be, and which fields need to be live.
2. **Subscription:** Decide how a browser tells the server which assets it wants, and how it stops.
3. **Brokerage boundary:** Decide where the price display ends and where buying and selling begins.
4. **Failure handling:** Decide what the user sees when a price source, a server or a connection fails.

## Examples

The reports show no examples. This bank added the cases below to fix the behavior that the answer assumes.

| Case | Input | Expected result |
|---|---|---|
| First load | A visitor opens the page, sorted by market cap | The first rows appear with recent prices, and then live updates start. |
| Fast asset | BTC trades 200 times in one second | The browser gets at most one BTC update for that second, and it holds the latest price. |
| Scroll | Rows 1 to 30 leave the screen and rows 31 to 60 enter | The browser drops the first set and subscribes to the second set. |
| Old message | The screen shows sequence 57, and sequence 56 arrives | The browser ignores sequence 56. |
| Percent change | The price was $100.00 exactly 24 hours ago and is $103.50 now | The row shows +3.50%. |
| Failed source | The feed for one asset stops sending heartbeats | The last price stays on screen with a visible "delayed" mark and its time. |
| Trade click | The page shows $100.00, and the user presses Buy | The brokerage service issues its own quote. The page price is never used to fill an order. |

## Constraints

The reports give no numeric limits. They do not state the number of assets, users or updates per second, and they do not state the accepted delay. Ask for each one. The Assumptions section holds the numbers that this bank chose.

## Variants

The reports name no separate variant. The two sources do use different words for the asset type:

1. **Crypto assets:** The trend guide names the Explore page and a real-time price stream. Crypto trades all day, every day.
2. **Stocks:** The candidate's report speaks of real-time stock prices on a page like Explore. Stocks add market hours, exchange licenses and delayed data for some users.

## Follow-ups

The reports list no follow-up questions. The guide does say that the three boundaries (real time, subscription and brokerage) must be clarified, and its preparation advice adds failure handling.

This bank added these likely follow-ups for practice:

1. Why do you use WebSocket here, and when would polling be enough?
2. How do you keep a snapshot and a live stream consistent?
3. What happens to a client with a slow connection?
4. How do you sort by price change when the prices keep moving?
5. How do you compute the 24-hour change?
6. How do you survive ten times the traffic during a market crash?
7. How would you add a watchlist and the value of the user's holdings?
8. How does the design change for stocks?
9. How would you add price charts?
10. How would you serve professional traders who need every update?

## Assumptions

1. **Number of assets:** The page lists 20,000 assets. About 500 trade heavily, and the other 19,500 change about once every 10 seconds.
2. **Update rate:** A heavily traded asset gets 40 source updates per second on average. The peak is 5 times higher.
3. **Users:** One million browsers are connected at peak, and each one shows about 30 rows.
4. **Accepted delay:** For 95% of updates, the time from receiving a source update to showing it is under 2 seconds. Each row changes at most once per second, because people cannot read faster changes.
5. **Live fields:** Price, 24-hour change and 24-hour volume are live. Name, logo and supply are ordinary cached data. Market cap follows from price and supply.
6. **Price source:** The price is the last trade on our own exchange when the asset trades there. Otherwise it comes from a market data vendor.
7. **Meaning of the brokerage boundary:** The sources do not explain this term. We take it to mean that this system only reads and shows prices. Orders, balances, binding quotes and settlement belong to a separate brokerage system.
8. **Charts:** A small 24-hour line in each row is in scope. The full chart page is a follow-up.
9. **Currency:** Prices are in US dollars. Other currencies are converted with a separate live rate.
10. **Login:** The page is public. Login is needed only for a watchlist or holdings.
11. **Consistency:** Two users may briefly see different prices. One user never sees a price go back to an older update.
12. **Availability:** The target is 99.95% for showing the page. A marked old price is better than an empty page.
