# t029: Stock trading agent with order deadlines

**Metadata:** kind system-design | topic ML system design | roles SWE | level untagged | round not shown | reported month not shown | difficulty not shown | mentions 1 | frequency single report

**Tags shown:** trading, API integration, idempotency, queueing. Two more tags are hidden.

**Source:** a reported Databricks interview (month not shown). Only a short summary was visible, and its last sentence is cut off. Everything marked "ours" was added for this bank.

## Problem

Design a service that sits between clients and an outside broker. The broker has its own API, and you cannot change it.

The service does four jobs:

1. **Accept orders:** A client sends an order to buy or sell a stock, and the order has a deadline.
2. **Forward orders:** The service places each order with the broker for the client.
3. **Track orders:** The service asks the broker for the order's status again and again until the order is filled.
4. **Enforce deadlines:** The service cancels an order by itself when the order is still unfilled at its deadline.

The summary names one main difficulty, which is tracking thousands of deadlines. The text after that point is not visible.

"Agent" here means a service that acts for the client. The summary does not mention a machine learning model.

## Examples

The source gives no examples. These cases are ours, and they fix the expected behavior. All of them use an order to buy 100 shares with the deadline 10:05:00.

| Case | Event | Expected final result |
|---|---|---|
| Filled in time | The broker fills 100 shares at 10:03:10. | FILLED with 100 shares. No cancel is sent. |
| Unfilled | Nothing fills by 10:05:00, and the broker confirms the cancel. | EXPIRED with 0 shares. |
| Partly filled | 30 shares fill at 10:04:00, and the broker cancels the rest after the deadline. | EXPIRED with 30 shares filled and 70 canceled. |
| Cancel loses the race | The cancel leaves at 10:05:00.2, but the broker already filled all 100 shares. | FILLED with 100 shares. |
| Client retry | The client times out and sends the same order again with the same key. | Both calls return one order ID, and the broker holds one order. |
| Lost broker reply | The broker accepts the order, but its reply never arrives. | The service finds the order by its own ID and tracks it. The broker does not get a second order. |
| Never sent | The order still waits in our queue at 10:05:00. | EXPIRED with 0 shares, and the order is never sent. |

## Constraints

- **Reported scale:** The summary only speaks of thousands of deadlines. It gives no request rate, latency target or broker limit.
- **Broker:** The broker is a third party. It can be slow, it can fail, and its reply can get lost.
- **Practice numbers (ours):** The service takes 500,000 orders per trading day and has up to 50,000 open orders. As many as 10,000 orders can share one deadline. The broker allows 1,000 requests per second for our whole service.
- **Practice targets (ours):** On a normal day, 99% of cancel requests leave within 1 second after the deadline. A fill is visible to the client within about 6 seconds.

## Variants

The source reports no variants. These four are ours, and answer.md works through each one.

1. **Native expiry:** The broker accepts an expiry time on the order.
2. **Push updates:** The broker sends fills by webhook or stream, so polling is only a backup.
3. **No idempotency key:** The broker does not accept an order ID from us, so a repeated submit can create a second order.
4. **Hard deadline:** The client wants no fill after the deadline, even when that means canceling early.

## Follow-ups

The source reports no follow-ups. These are the likely ones, and all of them are ours.

1. Ten thousand orders expire at the same second. What happens?
2. The scheduler crashes just before a deadline. Who sends the cancel?
3. A cancel and a fill race. What does the client see?
4. The broker is down at the deadline. What do you tell the client?
5. The submit call times out, and then the deadline passes. What do you do?
6. The broker has no batch status call. How do you poll 50,000 orders?
7. How do you grow to 100 times more open orders?
8. How do you add a second broker?
9. How do you prove at the end of the day that your records match the broker's?

## Assumptions

- **Meaning of the deadline:** The deadline is the time when the service starts to cancel. An order may fill until the broker confirms the cancel, so a late fill still belongs to the client.
- **Partial fills:** The filled shares stay with the client, and only the rest is canceled.
- **Cancel against fill:** The broker's final answer decides. We never report a result that the broker has not confirmed.
- **Broker API:** It has submit, cancel, a status call for up to 100 orders, a lookup by our order ID, and a list of open orders. It refuses a repeated order ID. It has no expiry time and no push updates in the base design.
- **Broker limit:** The limit of 1,000 requests per second covers all call types together.
- **Client cancel:** A client may cancel before the deadline. It uses the same path as the deadline cancel.
- **Order types:** Orders are market or limit orders in whole shares. The service does not change a price or split an order.
- **Funds and shares:** The broker checks cash and holdings, and it rejects a bad order. We only apply simple size limits.
- **Broker accounts:** Each client has a linked account at the broker. Login keys live in a secret store.
- **Time:** Deadlines are absolute UTC times. The deadline must be at least 5 seconds away and before the market closes.
- **Region:** The service runs in one region with three availability zones.
- **Out of scope:** We leave out matching buyers with sellers, trading advice, tax records and market data. For a full exchange with matching, use a separate question.
