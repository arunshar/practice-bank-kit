# a136: Pizza ordering and fulfillment system

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE, including one AI infrastructure Software Engineer report | **Level:** not stated | **Round:** onsite system design and onsite coding, 50 minutes, shared with Leadership Principles | **Reported month:** Aug 2026 and Sep 2026 | **Mentions:** 5

**Source:** a reported Amazon interview (Sep 2026). The question has medium difficulty and medium frequency.

## Problem

Design the software that runs a pizza business from the first menu view to the drop-off at the customer's door. The round mixes object-oriented design with system design, so be ready to give classes as well as services.

The system has three flows and one topic that joins them.

1. **Customer flow:** A customer looks through the menu and builds a pizza by choosing a size and toppings. The customer then places the order, pays, and follows its progress.
2. **Kitchen flow:** The kitchen gives each order to stations. The work moves through queued, prep, bake and ready. The kitchen then tells the delivery side that the food can leave.
3. **Delivery flow:** The system assigns a driver, follows the driver's location, and records the drop-off.
4. **State machine:** Explain how the status that the customer sees is tied to the state of the kitchen and the state of the delivery. Name every transition and the event that causes it.

The same round also asks Leadership Principles questions about a project that had a deadline. The reported split is about half design and half Leadership Principles.

## Examples

These examples describe the expected model. The source gives no numeric input or output.

| Object | Data | Behavior |
|---|---|---|
| `Order` | A list of `Pizza` value objects | Each pizza has its own size and its own set of toppings. |
| `KitchenStation` | A pool of workers and a queue | The station limits how much food the store can make. |

An example order for private practice follows. It is not from the source.

```text
Order A: [ {size: M, toppings: {basil, mushroom}}, {size: L, toppings: {}} ]
Order B: [ {size: M, toppings: {basil, mushroom}} ]
```

## Constraints

- The time box is 50 minutes, and about half of it goes to Leadership Principles.
- The customer status, the kitchen state and the delivery state must stay consistent.
- Kitchen stations have limited throughput.
- The source gives no traffic numbers, latency targets or store counts. The candidate must ask for them or state them.

## Variants

1. **Coding round:** One AI infrastructure onsite in Sep 2026 used an object-oriented simulation of pizza ordering as one of its three coding rounds. That loop also had one ML round and one system design round. The report lists no requirements for the simulation. The candidate thought that the question is a recurring one.
2. **Design round with Leadership Principles:** The main version covers the menu, order placement, the kitchen workflow and the delivery handoff. A deadline story shares the slot.

## Follow-ups

1. Extend the design to many stores. Send each order to the nearest store that still has capacity. Each store must then publish a live `freeCapacity` value.
2. List every state transition from memory, with its trigger. The suggested path is Placed, Confirmed, Prepping, Baking, Ready, OutForDelivery and Delivered. Cancelled can be reached only from the first three states.
3. Show how a customer builds a pizza from size, crust, sauce and toppings. The source expects a Builder here, and suggests a Decorator for the price of each topping.
4. Add promotion codes, dynamic pricing and loyalty discounts without changing the menu classes. The source suggests a `PricingStrategy`.
5. Support stock, allergen flags and price overrides for each topping. This requires `Topping` to be an entity and not a string.
6. Show what happens when a station is full. The source suggests a worker pool with a bounded queue.

## Assumptions

Each item below settles a point that the source leaves open. State these choices aloud and let the interviewer change them.

1. **Scope:** The core design covers delivery orders. Pickup is a small extension that skips the driver.
2. **Scale:** The chain has 5,000 stores and 1 million orders per day, with 2 pizzas per order.
3. **First version:** The classes start with one store. The services and keys already carry a store identifier, so the multi-store follow-up needs no rewrite.
4. **Payment:** An outside provider handles cards. Capture is the event that confirms an order.
5. **Confirmed and queued:** A confirmed order is queued in the kitchen. The customer sees Confirmed, and the kitchen sees queued.
6. **Cancel rule:** A customer can cancel in Placed, Confirmed and Prepping. The first pizza that enters the oven ends that right.
7. **Partial progress:** Each pizza has its own kitchen state. The order is Baking when the first pizza enters the oven, and Ready when the last pizza is baked.
8. **Late failures:** The suggested path has no state for food that cannot be delivered. The answer adds a `Failed` state and tells the interviewer that it is an extension.
9. **Remakes:** The customer status never moves backward. A remake sets a hold on the order and changes the estimated time.
10. **Drivers:** Each store has its own drivers, and one driver may carry up to 2 orders on a trip.
11. **Location:** Driver phones report every 5 seconds during a shift. A customer sees the location only while the order is out for delivery.
12. **Coding variant:** The simulation runs in one process with integer minutes. It has one pool of cooks and one pool of oven slots, both first in, first out.
