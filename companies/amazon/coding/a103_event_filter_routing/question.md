# a103: Filter JSON events and route them to queues

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not given (an AWS round) | **Round:** phone screen, implementation round, 25 minutes, medium | **Reported month:** Jun 2026 | **Mentions:** 1

**Source:** a reported Amazon interview (Jun 2026). It is a single report. The page gives the pipeline, the stored filter expressions, the matching output queues, the Java JSON helper and two extension points. It gives no interface, no expression syntax, no limits and no examples. Every name, example and rule below that goes beyond that is mine.

## Problem

A pipeline emits events without stopping, and each event is a JSON object. Build a service that holds a set of filter expressions, checks each incoming event against them and sends it to the matching output queue. You are given one helper that parses JSON. You design the service, the way a filter expression is written and the routing.

In the reported round the language was Java, and the helper used the Jackson library to turn a text into a tree of nodes. The code did not have to run, but it had to be Java that would compile.

For practice with tests I use Python and this interface:

- `parse_json(text)` is the provided helper. It returns the Python value or raises `ValueError`.
- `filter_matches(expression, event_text)` returns true when one event satisfies one expression.
- `EventRouter()` is the service.
  - `add_filter(filter_id, expression, queue)` stores a filter and creates its queue if the queue is new.
  - `remove_filter(filter_id)` forgets a filter.
  - `route(event_text)` delivers one event and returns the names of the queues that received it.
  - `receive(queue)` removes and returns the oldest event of a queue, or returns `None` when the queue is empty.
  - `pending(queue)` returns the waiting events, oldest first.
  - `filters_checked` is the number of filter tests that `route` has run so far. Only Variant 3 needs it.

The source does not define the expression format. Only a JSON parser is given, so I write an expression as JSON too. It has two forms:

- A test is `{"field": F, "op": O, "value": V}`. A dot in `F` steps into a nested object, so `user.country` reads `country` inside `user`.
- A combination is `{"and": [...]}`, `{"or": [...]}` or `{"not": ...}`, and its parts are expressions.

| Operator | The test is true when |
|---|---|
| `eq`, `ne` | the field equals, or does not equal, the value |
| `lt`, `le`, `gt`, `ge` | the field is $<$, $\le$, $>$ or $\ge$ the value |
| `in` | the field equals one item of the list `V` |
| `exists` | the field is present and `V` is true, or it is absent and `V` is false |

## Examples

The source shows no examples, so all of these are mine. Three filters are added in this order:

| Filter id | Expression | Queue |
|---|---|---|
| `big-orders` | `{"and": [{"field": "type", "op": "eq", "value": "order"}, {"field": "amount", "op": "ge", "value": 100}]}` | `orders-high` |
| `us-users` | `{"field": "user.country", "op": "eq", "value": "US"}` | `us` |
| `clicks` | `{"field": "type", "op": "in", "value": ["click", "view"]}` | `web` |

Then four events arrive:

| Event | `route` returns |
|---|---|
| `{"id": 1, "type": "order", "amount": 250, "user": {"country": "US"}}` | `["orders-high", "us"]` |
| `{"id": 2, "type": "order", "amount": 30, "user": {"country": "DE"}}` | `[]` |
| `{"id": 3, "type": "click", "user": {"country": "US"}}` | `["us", "web"]` |
| `{"id": 4, "type": "login"}` | `[]` |

Afterwards `us` holds events 1 and 3 in that order, `orders-high` holds event 1, and `web` holds event 3.

## Constraints

- The source gives no limits on the number of filters, the event size or the event rate.
- The round is only 25 minutes long, so agree on a small set of operators first.
- The reported round asked for compilable Java and did not run it.
- An expression may be nested at most `MAX_DEPTH = 100` levels deep. This limit is mine. A single test has depth 1, and each `and`, `or` or `not` around it adds one level.

## Variants

The source names a default queue and a dead-letter queue as extension points. The exact behaviour below is mine, and Variants 1 and 3 are fully mine. The Python code covers all four.

1. **Text expressions:** The filters are written as text, for example `type == "order" AND amount >= 100`. The text also allows `!=`, `<`, `<=`, `>`, `field IN (1, "x")`, `EXISTS field`, `NOT`, `OR` and parentheses. `NOT` binds tighter than `AND`, and `AND` binds tighter than `OR`. Values are written as JSON scalars. Use `filter_matches(expression, event_text, syntax="text")` and `EventRouter(syntax="text")`.
2. **One destination or a fallback:** `EventRouter(first_match_only=True)` delivers only to the queue of the earliest matching filter. `EventRouter(default_queue="unmatched")` sends events that match nothing to that queue. The two options can be used together.
3. **Very many filters:** `LargeScaleEventRouter` has the same interface and the same results. Most of its filters demand one exact value of some field, and `route` should not test every stored filter. Many filters may share one demand, such as `type` equal to `order`, and differ in another, such as the customer.
4. **Dead-letter queue:** `EventRouter(dead_letter_queue="dead")` keeps an event that cannot be processed. A string that is not a JSON object goes to that queue unchanged, and `route` returns `["dead"]`. `LargeScaleEventRouter` takes the same argument.

## Follow-ups

The first one comes from the source. The others are mine.

1. Which extension points does your design have? Explain how you would add composite filters and a default or dead-letter queue.
2. How would you add a new operator, such as "starts with"?
3. How do you handle a malformed event or a malformed filter in production?
4. Filters change while events are flowing, and several threads call `route`. What do you change?
5. One output queue is slow or down. How do you keep the other queues moving, and what delivery guarantee do you give?
6. How would you support arrays inside events?
7. How would you test this service?

## Assumptions

- **Several matches:** The event goes to the queue of every matching filter. The returned names follow the order in which the first matching filter of each queue was added.
- **Shared queue:** A queue receives an event once, even when several of its filters match.
- **No match:** The event is dropped and `route` returns an empty list, unless a default queue is set.
- **Dead letters:** Without a dead-letter queue, a bad event raises `ValueError`. With one, only string events are kept, and any other input still raises. A valid event that matches nothing is not a dead letter. The dead-letter queue may share its name with a filter queue or the default queue. A dead letter runs no filter tests.
- **What is delivered:** The queue holds the original event text, unchanged.
- **Boundaries:** `le` and `ge` are true when the two sides are equal, and `lt` and `gt` are false.
- **Missing field:** Every test except `exists` is false when the field is absent, and this includes `ne`. As a result `{"not": {... "eq" ...}}` is true for an absent field.
- **Null:** A JSON null is a present value. It equals null only.
- **Types:** Number, string, boolean and null are separate types, so `1`, `"1"` and `true` all differ. `1` and `1.0` are equal numbers. An ordering test between different types is false.
- **String order:** Strings are compared by code point and case matters.
- **Objects and arrays in an event:** They equal no filter value, so `eq` and `in` are false and `ne` is true. A path cannot step into an array. A key that contains a dot cannot be reached.
- **Allowed filter values:** `eq`, `ne` and the items of `in` are scalars. Ordering tests take a number or a string. `exists` takes true or false. The lists of `and`, `or` and `in` are not empty.
- **Bad input:** A malformed expression, an event that is not a JSON object (see Dead letters), an empty name, a repeated filter id, and an unknown filter id or queue all raise `ValueError`. A failed call changes nothing. `NaN`, infinities and numbers too large for a float such as `1e999` count as malformed. Integers with more than 4,300 digits do too, because Python refuses to convert them by default.
- **Repeated key in one object:** The last value wins, which is what Python's parser does.
- **Removing a filter:** Its queue stays, with the events in it. A filter that is added again goes to the end of the order.
- **Text syntax:** The words `AND`, `OR`, `NOT`, `IN` and `EXISTS` are uppercase and cannot be field names. A field name cannot contain spaces, quotes, commas, parentheses or the characters `<>=!`. Each open parenthesis or `NOT` around a test also counts as one level toward `MAX_DEPTH`.
- **Threads:** The base service is used by one thread and keeps everything in memory.
