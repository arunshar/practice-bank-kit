# a136: Pizza ordering and fulfillment system, answer

The numbers below are stated assumptions, because the source gives none. The central idea is one order state machine in one database, driven by named events from payment, the kitchen and the driver.

**Plan for the round:** About 25 minutes remain for design after the Leadership Principles half. Spend 3 minutes on questions, 5 on customer classes, 5 on the kitchen and the state machine, 5 on delivery, and 7 on many stores and failures.

**Clarify:**

- **Scope:** I ask whether the interviewer wants classes, services or both. I start with classes for one store and then grow the design to many stores.
- **Order type:** I assume delivery. Pickup would go from Ready to Delivered on a counter scan.
- **Cancel:** I ask when a customer loses the right to cancel. I assume that the first pizza in the oven is the limit.
- **Payment:** I assume an outside provider, so we store a payment token and never a card number.
- **Priorities:** An accepted order must never be lost, charged twice or cooked twice. A location that is a few seconds old is acceptable.
- **Targets:** Order placement takes under 1 second at p99, excluding the payment provider. A status change reaches the customer within 2 seconds. Ordering has 99.95% availability.

**Scale:**

| Quantity | Arithmetic | Result |
|---|---|---|
| Orders per day | 5,000 stores x 200 orders | 1,000,000 |
| Average order rate | 1,000,000 / 86,400 s | about 12 per second |
| Peak order rate | 20% of orders in one hour: 200,000 / 3,600 s | about 56 per second |
| Event-day demand | 5 x 56 | about 280 per second |
| Status writes at peak | 56 orders x about 8 writes | about 450 per second |
| Active orders at peak | 56 per second x 2,400 s (40 minutes) | about 133,000 |
| Status reads with polling | 133,000 / 10 s | about 13,000 per second |
| Drivers at peak | 5,000 stores x 14 | 70,000 |
| Location updates | 70,000 / 5 s | 14,000 per second |
| Order storage | 1,000,000 x 5 KB (order and events) | 5 GB per day, about 1.8 TB per year |

The kitchen of one store matters more than the server count. The peak hour brings 200 x 20% = 40 orders, which is 80 pizzas.

| Station | Time per pizza | Load at 80 pizzas per hour | Installed | Limit |
|---|---|---|---|---|
| Prep | 2.5 minutes | 80 x 2.5 / 60 = 3.3 cooks | 4 cooks | 4 x 60 / 2.5 = 96 pizzas per hour |
| Bake | 8 minutes | 80 x 8 / 60 = 10.7 slots | 16 slots | 16 x 60 / 8 = 120 pizzas per hour |

Prep is the bottleneck, and it runs at 83% of its limit. One store can finish at most 48 orders per hour, so the chain can finish 5,000 x 48 / 3,600 = 67 orders per second. Event-day demand of 280 per second is about four times that limit. More servers cannot fix this, so the system must limit what it accepts and quote honest times.

One driver trip takes about 30 minutes. If 70% of 40 orders are deliveries, then 28 x 0.5 = 14 drivers are needed with one order per trip.

This traffic is modest. A few regional databases can hold it, and the main difficulty is correctness under retries and races.

**API:**

```text
GET  /stores/{store}/menu                      cached, returns menu_version and availability
POST /quotes          {address, pizzas, promo} -> {quote_id, store, total_cents, eta, expires_at}
POST /orders          {quote_id, payment_token}  Idempotency-Key header -> {order_id, PLACED}
GET  /orders/{id}                              -> {status, version, eta, hold_reason}
GET  /orders/{id}/stream                       server-sent events: status, eta, driver location
POST /orders/{id}/cancel                       -> 200, or 409 if a pizza is in the oven

POST /stores/{store}/stations/{stage}/claim    -> next pizza task, or 204
POST /pizza-tasks/{id}/events {event_id, type, expected_version}   prepped, in_oven, remake
POST /delivery-tasks/{id}/events {event_id, type}   accept, arrive, scan, dropoff, fail
POST /drivers/{id}/location   {seq, lat, lon, ts}
```

A quote fixes the price and the store for 5 minutes. The server recomputes the total, so a client cannot submit its own price. The oven timer is a server event, so it has no client endpoint.

**Data model:**

*Classes for the object-oriented half:*

| Class | Holds | Main duty |
|---|---|---|
| `Customer` | contact, addresses | places orders |
| `MenuItem`, `Topping` | id, price, allergens, stock key | describe what a store sells |
| `Pizza` | size, crust, sauce, set of toppings | immutable value object made by `PizzaBuilder` |
| `Order` | pizzas, state, version, price snapshot | owns the legal transitions |
| `PricingStrategy` | rules | returns the total for a list of pizzas |
| `KitchenStation`, `OrderQueue` | workers, bounded queue | limit throughput for one stage |
| `DeliveryDriver`, `Dispatcher` | position, load | match ready orders with drivers |

`Topping` is an entity with an id. A plain string could not carry stock, allergens or a store price. The Builder checks the whole pizza once in `build()`, so no invalid pizza can exist.

*Tables:*

```text
orders(order_id PK, store_id, customer_id, quote_id, state, version, hold_reason,
       total_cents, price_lines, promised_at, eta, idempotency_key)
       UNIQUE (customer_id, idempotency_key)
pizza_tasks(task_id PK, order_id, store_id, spec, stage, station_id, start_by,
            bake_ends_at, replaces_task_id, version)
delivery_tasks(task_id PK, order_id, driver_id, state, version)
order_events(order_id, version, event_id UNIQUE, type, actor, at)    append only
outbox(event_id PK, payload, published_at)
capacity_windows(store_id, window_start, limit_pizzas, used_pizzas)
capacity_holds(order_id, window_start, pizzas, expires_at)
menu_items / toppings(store_id, item_id, price_cents, allergens, available, menu_version)
payments(order_id, provider_ref, state, amount_cents)
```

Money is stored in integer cents. The order keeps a copy of its price lines, so a later menu change cannot alter an old order.

I choose a relational database because one step often changes a pizza, its order, the event log and the outbox together. Rows are partitioned by regional cell, and the order id carries the cell id. One order therefore stays in one partition. A stream fills a separate table for "my past orders".

**Architecture:**

```text
 Customer app          Kitchen tablets          Driver app
      |                       |                  |       |
      v                       v                  |       | location
 +---------------------- API gateway -----------------+  |
      |            |                |            |       v
   Menu and     Order service    Kitchen     Dispatch  Location
   pricing      (state machine)  service     service   service
   (cache)         |    ^          |            |        |
                   |    +--- validated events --+        v
        +----------+-----------+                     latest position
        |          |           |                     (in-memory store)
   Payment      Regional    Capacity and                 |
   provider     database    store routing                |
                   |                                     |
                 outbox -> event stream -> notifications, ETA,
                              |            tracking push <-+
                              +----------> analytics
```

The order path has six steps.

1. The customer gets a quote. Pricing and store routing run here.
2. `POST /orders` reserves kitchen capacity and writes the order as Placed in one transaction.
3. The payment provider captures the money, with the order id as the idempotency key.
4. The capture event moves the order to Confirmed and creates one queued task for each pizza.
5. Stations claim tasks. The last finished pizza makes the order Ready.
6. Dispatch assigns a driver before the food is ready. The driver's scan and drop-off finish the order.

These services can start as modules in one program. The boundaries matter more than separate deployments at 56 orders per second.

**Deep dives:**

*1. The state machine*

This table is the part to know from memory.

| From | Event | To | Guard |
|---|---|---|---|
| (new) | order submitted | Placed | quote valid, capacity reserved |
| Placed | payment captured | Confirmed | amount matches |
| Confirmed | kitchen acknowledgment (first claim) | Prepping | store is the assigned store |
| Prepping | first pizza enters an oven | Baking | the cancel right ends here |
| Baking | oven timer ends for the last pizza | Ready | every pizza is ready, no hold |
| Ready | driver scans the boxes | OutForDelivery | right driver, all box labels present, no hold |
| OutForDelivery | drop-off confirmed | Delivered | right driver |
| Placed, Confirmed, Prepping | cancel, or payment failure in Placed | Cancelled | no pizza has entered an oven |
| Baking, Ready, OutForDelivery | food cannot be delivered | Failed (my extension) | support or a manager confirms |

There are three machines, and the order machine is the only one that the customer sees.

| Customer status | Kitchen state of the pizzas | Delivery task |
|---|---|---|
| Placed | no tasks yet | none |
| Confirmed | all queued | none |
| Prepping | at least one in prep, none in an oven | none, or being planned |
| Baking | at least one has entered an oven | offered or assigned |
| Ready | all ready | assigned or driver at store |
| OutForDelivery | all ready and handed over | picked up |
| Delivered | closed | delivered |

Kitchen and dispatch report facts, such as "this pizza entered the oven". They never write the customer status. The order service applies each fact through the table, in one transaction:

```sql
BEGIN;
SELECT state, version FROM orders WHERE order_id = :o FOR UPDATE;
-- the service checks the table here: a CANCELLED order rolls back and changes no pizza
INSERT INTO order_events (...);      -- a duplicate event_id stops here and returns success
UPDATE pizza_tasks SET stage = 'bake', bake_ends_at = :t
  WHERE task_id = :p AND stage = 'prep';
UPDATE orders SET state = 'BAKING', version = version + 1
  WHERE order_id = :o AND state = 'PREPPING';   -- no change for the second pizza
INSERT INTO outbox (...);
COMMIT;
```

The row lock settles the race between "cancel" and "pizza enters the oven". The first transaction to get the lock wins. If cancel loses, the customer gets a 409 with a clear reason. If the oven loses, the tablet tells the cook to stop.

*2. The kitchen as worker pools*

Each stage has a pool and a bounded queue. A station claims the pizza with the earliest `start_by`, which is the promised time minus travel, bake and prep time. Claims use `FOR UPDATE SKIP LOCKED`, so two cooks never get the same pizza. Pizzas from one order get close `start_by` values, so the first one does not go cold.

The buffer between prep and bake is small. When it is full, prep stops claiming work. This back pressure keeps raw pizzas from piling up, and the wait then shows up in the queue and in the quoted time.

The oven timer is stored as `bake_ends_at`. A scheduler reads due rows and sends the event. A restart loses nothing, and a repeated timer event changes nothing. The tablet also counts down locally.

A burned pizza creates a replacement task and sets `hold_reason`. The customer status stays where it is, and the customer sees a delay notice with a new time.

*3. Capacity and payment*

Capacity is counted in pizzas for each 10-minute window. One store can prepare 96 / 6 = 16 pizzas per window. A single conditional update reserves space:

```sql
UPDATE capacity_windows SET used_pizzas = used_pizzas + :n
 WHERE store_id = :s AND window_start = :w AND used_pizzas + :n <= limit_pizzas;
```

Zero changed rows means that the window is full, so the system tries the next window and quotes a later time. A large order takes space in several windows, always in time order to avoid deadlock. A hold expires after 5 minutes if payment does not finish. The expiry counts as a payment failure, so the order moves from Placed to Cancelled. A cancel releases the hold at once.

A payment timeout has an unknown result. The service asks the provider again with the same idempotency key, so a retry does not charge the customer twice. This relies on the provider remembering the key for longer than our retry period. If a capture arrives after the hold expired or the order was cancelled, the service refunds it automatically.

*4. Dispatch and tracking*

Dispatch plans at the start of baking, because the ready time is then known within a few minutes. It picks the driver with the lowest added delivery time and tries to bring that driver to the store when the food is ready. It may join two orders if their addresses are close and both promises still hold. A conditional update on the driver row prevents a double assignment.

Location updates are frequent and can be lost. The service keeps only the newest position per driver in memory with a short expiry, and drops an update whose `seq` is old. At about 100 bytes each, 14,000 updates per second is 1.4 MB per second. These updates never touch the order database. The tracking stream sends a position only for an order in OutForDelivery, which protects the driver's privacy.

*5. Pricing*

`Pizza` holds no price. `ListPrice` adds the base price and the topping prices for the store. Other strategies wrap it, such as a percentage discount or a loyalty rule. The rules run in a fixed order, and the quote records each line, so support can explain any total.

**Trade-offs:**

| Choice | Alternative | Why I choose it | Cost |
|---|---|---|---|
| One authoritative order state | Compute the status from kitchen and delivery on each read | One lock settles races, and history is clear | The order service sits on every main event |
| Relational database per region | Key-value store | Several rows change together | We must manage partitions |
| Capture payment before cooking | Authorize first and capture at the handoff | No food is made without payment, and the trigger is simple | Cancelled orders need refunds |
| Baking starts at the first pizza | Baking starts at the last pizza | The cancel limit matches real waste | The status looks early for a large order |
| Topping prices as data | A Decorator class for each topping | A new topping needs a data row and no code | Less flexible for unusual rules |
| Server push for tracking | Polling every 10 seconds | It avoids about 13,000 reads per second | The gateway holds about 133,000 connections |

A Decorator is still a valid answer if the interviewer wants it. I would name it, and then explain why a sum over topping rows is simpler. Polling stays as the fallback when a push connection fails.

**Failure modes and monitoring:**

| Failure | Response |
|---|---|
| Client retries `POST /orders` | The unique idempotency key returns the first order. |
| Event delivered twice or late | A unique `event_id` and the transition table make it harmless. |
| Service stops after commit | The outbox row is still there, and the publisher sends it later. |
| Store loses its internet connection | A small server in the store keeps the current tasks and buffers events. Routing stops sending orders after 30 seconds without a heartbeat. A cancel becomes a request until the store reconnects. |
| Oven breaks | The manager lowers the capacity limit. Orders that are not in prep can move to another store. Others get a new time. |
| Topping runs out | Staff mark it unavailable. The system contacts customers with queued orders and offers a swap or a refund. |
| Driver disappears | A missed heartbeat alerts the store before pickup, and dispatch assigns someone else. After pickup, a person decides on a remake or a refund. |
| Payment provider is down | New orders stop with a clear message. Orders that are already Confirmed continue. |
| Location store is lost | Tracking shows the last estimate, and new positions refill the store within seconds. |

I would watch these measures:

- **Customer results:** I track on-time delivery rate, promise error at p50 and p90, cancel rate and refund rate.
- **Stuck orders:** I alert on any order that stays in one state for longer than twice its expected time. This is the most useful alarm, because it catches faults that no service reports.
- **Kitchen:** I track queue age, station use and remake rate for each store.
- **Correctness:** A regular job compares captured payments with orders. It also counts rejected transitions and expired holds.
- **Platform:** I track API latency, outbox lag, timer lag and the age of each store's heartbeat.

**Follow-ups:**

*1. Many stores with geographic routing.* Each store has a delivery area. A grid index over the map returns the stores whose area contains the address. Each store publishes `freeCapacity` for its next windows every 2 seconds, which is 5,000 / 2 = 2,500 small updates per second. The router keeps open stores with a fresh signal and enough free capacity, then takes the nearest one.

The published value may be stale, so it only makes the short list. The conditional update in the capacity table makes the decision. If it fails, the router tries the next store, up to three. If all fail, the quote offers a later time.

A better rule compares total time, which is queue wait plus preparation plus travel. The nearest store may have a 40-minute queue while a slightly farther one has none. A small preference for the nearest store stops orders from switching back and forth.

*2. Very high demand.* The capacity windows already limit accepted orders. I would show longer times first, then reduce the delivery area, and then pause new orders at that store. The menu comes from a cache, so browsing keeps working.

*3. Promotions and loyalty.* These are new strategies. A limited promotion code also needs a counter with a conditional update, and the order releases it on cancel.

*4. Moving an order between stores.* A move is safe only in Confirmed, while every pizza is queued. The system reserves space at the new store, changes the store and the tasks in one transaction, and then releases the old space.

*5. The coding variant.* The simulation below covers the classes, the state machine and two worker pools. An event heap makes time deterministic, so it can be checked by hand.

```python
import heapq
from collections import deque
from dataclasses import dataclass, field
from enum import Enum
from typing import Protocol

@dataclass(frozen=True)
class Topping:                    # an entity with an id, never a bare string
    id: str
    price_cents: int
    allergens: frozenset[str] = frozenset()

@dataclass(frozen=True)
class Pizza:                      # an immutable value object
    size: str
    crust: str
    sauce: str
    toppings: frozenset[Topping]

class PizzaBuilder:
    MAX_TOPPINGS = 8
    def __init__(self, size: str):
        self.size, self.crust, self.sauce = size, "regular", "tomato"
        self.toppings: set[Topping] = set()
    def with_crust(self, crust: str): self.crust = crust; return self
    def with_sauce(self, sauce: str): self.sauce = sauce; return self
    def add(self, topping: Topping): self.toppings.add(topping); return self
    def build(self) -> Pizza:
        if self.size not in ("S", "M", "L"):
            raise ValueError("unknown size")
        if len(self.toppings) > self.MAX_TOPPINGS:
            raise ValueError("too many toppings")
        return Pizza(self.size, self.crust, self.sauce, frozenset(self.toppings))

class PricingStrategy(Protocol):
    def total(self, pizzas: list[Pizza]) -> int: ...

class ListPrice:
    BASE = {"S": 900, "M": 1200, "L": 1500}
    def total(self, pizzas):
        return sum(self.BASE[p.size] + sum(t.price_cents for t in p.toppings)
                   for p in pizzas)

class PercentOff:                 # wraps any other strategy
    def __init__(self, inner: PricingStrategy, percent: int):
        if not 0 <= percent <= 100:
            raise ValueError("percent must be from 0 to 100")
        self.inner, self.percent = inner, percent
    def total(self, pizzas):
        return self.inner.total(pizzas) * (100 - self.percent) // 100

S = Enum("S", "PLACED CONFIRMED PREPPING BAKING READY OUT_FOR_DELIVERY DELIVERED CANCELLED")

TRANSITIONS = {
    (S.PLACED, "payment_captured"): S.CONFIRMED,
    (S.CONFIRMED, "kitchen_ack"): S.PREPPING,
    (S.PREPPING, "first_pizza_in_oven"): S.BAKING,
    (S.BAKING, "last_oven_timer_expired"): S.READY,
    (S.READY, "driver_scan"): S.OUT_FOR_DELIVERY,
    (S.OUT_FOR_DELIVERY, "dropoff_confirmed"): S.DELIVERED,
    (S.PLACED, "cancel"): S.CANCELLED,
    (S.CONFIRMED, "cancel"): S.CANCELLED,
    (S.PREPPING, "cancel"): S.CANCELLED,
}

@dataclass
class Order:
    id: str
    pizzas: list[Pizza]
    state: S = S.PLACED
    baked: int = 0
    history: list[tuple[int, S]] = field(default_factory=list)
    def __post_init__(self):
        if not self.pizzas:
            raise ValueError("an order needs at least one pizza")
    def apply(self, event: str, now: int) -> None:
        nxt = TRANSITIONS.get((self.state, event))
        if nxt is None:
            raise ValueError(f"{event} is illegal in {self.state.name}")
        self.state = nxt
        self.history.append((now, nxt))

class Kitchen:
    """Two worker pools in series. Each pool has a FIFO queue."""
    def __init__(self, cooks: int, oven_slots: int, prep_min: int = 3, bake_min: int = 8):
        self.free = {"prep": cooks, "bake": oven_slots}
        self.minutes = {"prep": prep_min, "bake": bake_min}
        self.queue = {"prep": deque(), "bake": deque()}
        self.events: list = []     # (time, sequence, kind, order)
        self.seq = 0

    def _push(self, time, kind, order):
        self.seq += 1
        heapq.heappush(self.events, (time, self.seq, kind, order))

    def submit(self, order: Order, at: int): self._push(at, "submit", order)
    def cancel(self, order: Order, at: int): self._push(at, "cancel", order)

    def _start(self, stage: str, now: int):
        while self.free[stage] and self.queue[stage]:
            order = self.queue[stage].popleft()
            if order.state is S.CANCELLED:
                continue           # lazy removal of cancelled work
            if stage == "prep" and order.state is S.CONFIRMED:
                order.apply("kitchen_ack", now)
            if stage == "bake" and order.state is S.PREPPING:
                order.apply("first_pizza_in_oven", now)
            self.free[stage] -= 1
            self._push(now + self.minutes[stage], stage + "_done", order)

    def run(self):
        while self.events:
            now, _, kind, order = heapq.heappop(self.events)
            if kind == "submit":
                if order.state is S.PLACED:    # a late capture is refunded, not cooked
                    order.apply("payment_captured", now)
                    self.queue["prep"].extend([order] * len(order.pizzas))
            elif kind == "cancel":
                if (order.state, "cancel") in TRANSITIONS:
                    order.apply("cancel", now)
            elif kind == "prep_done":
                self.free["prep"] += 1
                self.queue["bake"].append(order)
            elif kind == "bake_done":
                self.free["bake"] += 1
                order.baked += 1
                if order.baked == len(order.pizzas):
                    order.apply("last_oven_timer_expired", now)
            self._start("prep", now)
            self._start("bake", now)
```

A dry run uses one cook, two oven slots, 3 minutes of prep and 8 minutes of baking. Order A has two pizzas at minute 0, and order B has one pizza at minute 1.

| Order | Confirmed | Prepping | Baking | Ready |
|---|---|---|---|---|
| A | 0 | 0 | 3 | 14 |
| B | 1 | 6 | 11 | 19 |

Order B leaves prep at minute 9 but waits until minute 11 for an oven slot. If A is cancelled at minute 2, B starts prep at minute 3 and is ready at minute 14. A cancel at minute 4 is refused, because the first pizza is already in the oven. A cancel at minute 3 ties with the end of prep. Ties run in the order in which events were added, so a cancel that was added before the run starts wins. A cancel that arrives before the payment capture also wins, and the order is never cooked.

With P pizzas and at most one cancel per order, the run takes O(P log P) time and O(P) space. The queue between the pools is unbounded in this version. A bounded queue would make a cook wait until an oven slot opens. I would next add a driver pool as a third stage, with the `driver_scan` and `dropoff_confirmed` events.

**What a strong answer shows at each level:**

The source does not state a level, so this table is coaching advice.

| Level | What the interviewer should see |
|---|---|
| SDE I | Clean classes, `Topping` as an entity, a Builder with checks, and the full happy path with a named event for each step. |
| SDE II | All of the above, plus the cancel race, idempotent payment, a bounded station queue, the outbox, and store capacity with a conditional update. |
| Senior SDE | All of the above, plus the finding that prep limits throughput, admission control for peak demand, offline stores, a promise-time measure, and a clear order for shipping the parts. |

Three weak signs appear at every level. The first is a vague transition such as "then it becomes ready". The second is a status field that several services can write. The third is a design that uses the whole slot and leaves no time for the Leadership Principles half. The source warns that a strong design with a weak story can end as a lean no hire.
