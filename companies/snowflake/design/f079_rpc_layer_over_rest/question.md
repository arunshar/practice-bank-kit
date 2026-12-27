# f079: RPC abstraction over hand-written REST calls

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** not stated | **Round:** onsite system design | **Reported:** May 2026 | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Snowflake interview (May 2026). The November 2026 trend guide also counts this question once.

## Problem

A company runs a large set of backend services, and its engineers reach each one by writing REST code by hand. Every place that makes a call repeats the same steps:

1. Build the HTTP request.
2. Serialize the inputs.
3. Set the headers.
4. Send the request to an application server.
5. Read the response and deal with the error cases.
6. Use the client library that belongs to the target service.

Each caller must therefore know how the other service implements REST, along with all of its special integration details. This approach has stopped scaling as the company has grown.

Design a layer that lets application code call an ordinary-looking method. The caller should never assemble a `POST` request. The remote details stay behind a stable service interface, and the layer still has to deal with these concerns:

- serialization
- routing and binding (finding the server that handles a given method)
- retries
- duplicate requests
- errors
- versioning of the interface

## Examples

The report gives one example of the call that application code should be able to write:

```
exampleService.processSomething([some, data]);
```

It gives no example request, response or error.

## Constraints

- The report states no target for performance, availability, throughput or latency. You are expected to ask for them at the start.
- Services with REST interfaces already exist, and they are in use today.
- Application code must not see HTTP.
- The report does not name a programming language, a wire format or a round length.

## Variants

The report describes no variants.

## Follow-ups

The report shows no follow-up questions. It does say that candidates most often leave out two parts, which are binding and versioning.

The questions below are practice questions written for this bank. They were not reported.

1. A call times out. Did the server run it, and may the client retry?
2. What happens when two copies of the same request arrive at the same moment?
3. The calling process crashes and restarts. Does your duplicate filter still work?
4. The service registry goes down. Which calls fail?
5. A team wants to rename a field or delete a method. What must it do first?
6. How do you move hundreds of existing call sites without a risky switch on one day?
7. Why not put all of this in a gateway or a sidecar proxy?
8. Why not adopt gRPC and stop there?
9. Where does the "local method" picture break down?

## Assumptions

The report leaves these points open. The model answer uses the choices below.

| Open point | Choice |
|---|---|
| Fleet size | 300 services, 10,000 server instances and 5,000 calling instances |
| Traffic | 500,000 calls per second at peak across the fleet, and half of that on average |
| Payload | 2 KB per request and 6 KB per response on average, with a 4 MB limit per message |
| Added latency | The layer adds less than 1 ms at p99 to a call, outside network and handler time |
| Availability | A failure of the control plane must not stop calls between services that are already running |
| Scope | Internal service-to-service calls in one region across three zones. Public APIs stay on the existing gateway. |
| Call style | One request and one reply. Streaming and long jobs are later additions. |
| Languages | Two at launch, from the same contract files |
| First transport | JSON over HTTP, so existing services work unchanged. gRPC follows for each service when it is ready. |
| Default retry rule | A method is not retried after an ambiguous failure unless its contract says that a repeat is safe |
| Delivery promise | Each attempt may arrive more than once. A keyed method applies its database effect at most once within 24 hours. |
| Ordering | Calls have no order between them |
| Interface age | Old clients may stay in use for 12 months, so servers must support them |
| Round length | 60 minutes, which is the usual length in the reports |
