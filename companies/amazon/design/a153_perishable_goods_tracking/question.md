# a153: Track and locate perishable goods across stores

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not given | **Round:** phone screen system design, part of a combined round of about 55 minutes | **Reported month:** Jun 2026 (last asked 24 Jun 2026) | **Mentions:** 1 (single report) | **Difficulty:** medium

**Source:** a reported Amazon interview (Jun 2026).

**Detail level:** A full page was available. An earlier version of this entry had only a cut-off listing summary. Every detail that the bank added is marked.

## Problem

A retailer has many stores, many perishable products and many storage areas. Design a service that tracks these products and can say where each one is. When a product expires, it is moved to a storage area.

The service must do these jobs:

1. Track perishable products in all of the stores.
2. Locate any product when it is given an ID.
3. Keep a durable ledger of each product's state and movements.
4. Answer, at the time of the query, which store has which expired products, and where in storage each one now sits.

The round is a high-level design. The interviewer wants the API, the data model and the scaling plan. A detailed schema definition is not expected.

## Examples

The report shows no examples. This small illustration was written for the bank, and it shows one carton of milk over its life.

| Step | Event | State afterwards | Location afterwards |
|---|---|---|---|
| 1 | Received on 28 Apr, sellable through 3 May | `IN_STOCK` | store `S-12`, back room |
| 2 | Moved to the dairy shelf | `IN_STOCK` | store `S-12`, shelf `D-04` |
| 3 | The clock reaches 4 May 00:00 in the store's time zone | `EXPIRED` | store `S-12`, shelf `D-04` |
| 4 | An employee scans it into the storage area at 06:10 | `IN_STORAGE` | store `S-12`, storage area `STG-1`, slot `B-07` |
| 5 | Thrown away | `DISPOSED` | none |

A lookup of the carton at 02:00 on 4 May must say that it is expired and that it is still on shelf `D-04`. The ledger holds all five rows.

A query for the expired products of store `S-12` gives these answers:

| Time on 4 May | Listed for `S-12` |
|---|---|
| 02:00 | the carton, `EXPIRED`, shelf `D-04` |
| 07:00 | the carton, `IN_STORAGE`, area `STG-1`, slot `B-07` |
| after step 5 | nothing for this carton |

## Constraints

- There are many stores, products and storage areas. The report speaks of millions of products and millions of requests. It gives no exact counts.
- Reads are heavy.
- The round lasts about 55 minutes in total and it also holds other parts. Plan for a design that you can present in about 25 to 30 minutes.
- The page tags name databases, schema design, scaling and storage.
- The report gives no latency or retention target.

## Variants

The report shows no variants. The wording allows these readings, so prepare them. The bank wrote them.

- **Serialized items:** Every physical unit has its own ID. A lookup returns one place.
- **Lots:** Units of one product with one expiry date share an ID. A lookup returns several places with a quantity for each.
- **Central storage:** One storage site serves several stores. The record must then keep the store that the product came from as well as the place where it sits.

## Follow-ups

Follow-ups 1 to 6 come from the report.

1. What does the read API look like? An example path is `GET /products/{id}/location`, plus queries by store and by expiry. How do clients reach it?
2. Would you use a relational database (RDS with PostgreSQL or MySQL) or DynamoDB?
3. Is consistency the only reason to choose the relational database?
4. There are millions of products. Scanning the whole table every few minutes for newly expired ones would overload the database. How do you find them?
5. The system takes millions of read requests for locations. What do you change?
6. How do you spread that traffic over servers? Cover load balancing, health checks and autoscaling.

Follow-ups 7 to 16 were written for the bank from the summary and the page tags.

7. A cashier sells an item at the same moment that it expires. What happens?
8. What if the expiry job is late or down? Can a customer buy spoiled food?
9. A million items expire at the same midnight. How does the system cope?
10. How do you shard, and what does that choice make harder?
11. A scanner was offline for an hour and then sends its events late and out of order. What do you do?
12. Why keep both a ledger and a current-state table? Can you rebuild one from the other?
13. The interviewer changes the ID from a unit to a lot with a quantity. What changes in the schema?
14. How do you find every store that holds a product, for example during a recall?
15. The system says that an item is on a shelf, but nobody can find it. What do you do?
16. The ledger keeps growing. Where does it live after a year?

## Assumptions

Each open point below has a stated choice. The answer uses these choices.

1. **Meaning of the ID:** Each sellable unit has a unique `item_id` on its label. The product type has a separate `product_id`. A request to locate one physical product uses `item_id`. The path `/products/{id}/location` uses `product_id` and returns every place that holds it.
2. **Who moves an expired item:** An employee does. The service blocks the sale at once, creates a task, and changes the location only after a scan in the storage area.
3. **Storage area:** Each store has at least one, and it is a location inside that store. A storage area is divided into labeled slots.
4. **Expiry rule:** The label carries a date. The item can be sold through the end of that date in the store's time zone.
5. **Ledger:** It is an append-only history of every change to an item. It is not a financial book of accounts.
6. **Expired list:** It holds every expired item that is not yet disposed of, including items that are still on a shelf. "Currently" means as of the last scan.
7. **Scale:** There are 1,000 stores, 5,000 perishable products per store and 40 units of each. An average unit stays for 5 days.
8. **Read load:** The estimated device traffic is about 1,700 lookups per second at peak. The design also shows the change for a stress case of 100,000 per second.
9. **Consistency:** Item state, lookup by `item_id` and the expired list read committed data from the primary. A cached lookup may be stale for a short, bounded time. Counts by product may lag by a few seconds.
10. **Retention:** The last 90 days are online. Older ledger rows stay in cheap object storage for 7 years.
11. **Out of scope:** Payment, supplier ordering, demand forecasts and price reductions belong to other systems.
