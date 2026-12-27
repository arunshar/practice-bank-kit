# i034: Design search typeahead suggestions

**Kind:** system-design | **Topic:** ML system design | **Roles:** software engineer, and the search team design round in MLE loops | **Level:** L4 and SDE2 are mentioned | **Round:** onsite system design, listed at 60 minutes | **Reported:** Sep and Oct 2026 | **Mentions:** 5 | **Difficulty:** medium

**Source:** a reported Pinterest interview (Oct 2026), joined with one onsite report from Sep 2026. Parts of the answer are adapted from the Waymo bank (w041), and the Pinterest variants and follow-ups are new here.

## Problem

A person types in the Pinterest search bar. After every keystroke, the bar shows a short ranked list of full searches that the person may want. Design the service that produces the list. The whole round trip has a budget of tens of milliseconds.

The interviewer expects you to cover six areas:

1. **Ranking:** Say how popularity, recency and the person's own signals set the order.
2. **Storage:** Compare a trie, a finite state transducer (FST) and an inverted index.
3. **Distribution:** Say how you split the index over machines.
4. **Caching:** Compare a shared cache at the edge for common prefixes with a cache for each user.
5. **Updates:** Say how a new search becomes a suggestion, and how often the index changes.
6. **Personalization:** Say when personal ranking applies and what happens when it cannot.

The interviewer then changes the scale or the rules and watches how the design changes. Two starting points are reported, and they are listed under Variants.

## Examples

The source gives these figures as data:

| Item | Value |
|---|---|
| Distinct searches in the index | 100 million |
| Average length | 20 characters |
| Stored suggestions on each trie node | 10 |
| Index size according to the source | several gigabytes |
| Common prefixes that take a large share of traffic | about the top 1,000 |
| Load in the exact-prefix variant | 1 billion users, 10 searches each per day |
| Freshness scenario | a goal is scored in a World Cup match |

The source shows no sample input and output. This table was written for the bank, with K = 3:

| Search | Score |
|---|---|
| kitchen ideas | 900 |
| kitchen island | 700 |
| kids room | 650 |
| kitchen tiles | 400 |
| kite craft | 300 |

| Typed prefix | Result |
|---|---|
| `ki` | kitchen ideas, kitchen island, kids room |
| `kit` | kitchen ideas, kitchen island, kitchen tiles |
| `kite` | kite craft |
| `zz` | an empty list |

## Constraints

- **Latency:** The answer arrives within tens of milliseconds, end to end.
- **Output:** The list holds the top K completions. The exact-prefix variant fixes K at 10.
- **Load:** The load depends on the variant. One variant names 1 billion users with 10 searches a day, and the other starts with light traffic.
- **Tools:** In the low-scale variant, the design must not rely on an outside search service such as Elasticsearch.
- **Not given:** The source states no latency percentile, no availability goal, no peak factor and no number of requests per search.

## Variants

**Variant A, exact prefix at very large scale:** Return the 10 most popular searches that start with exactly the typed text. A search that is suddenly popular must show up at once. Size the service for 1 billion users with 10 searches a day each. Assume at first that one machine can hold the index. Then handle an index that outgrows the machine and, separately, a load that outgrows it. Typo repair and personal ranking are outside this variant unless the interviewer adds them.

**Variant B, in-memory service that starts small:** Traffic is light at first and few people use the service at the same time, but it must be able to grow. One candidate built an in-memory trie for this version and did not use a ready-made completion service. Cover these points:

- the APIs, and the functional and non-functional requirements
- the fields of a trie node, and where keywords, scores and top-K lists live
- the read path for the top K
- the write path that adds a keyword, removes one or changes its score
- the rebuild of the index, and the switch to the new copy without downtime
- growth through sharding, replicas, routing and caching, with no external service added
- the trade-offs among read latency, write amplification, memory, freshness and operating effort

## Follow-ups

1. What do you do about typing mistakes and prefix expansion?
2. Why use a trie, when a key-value map from each prefix to its top 10 also works?
3. How often do you rebuild? A batch build takes hours, so how does the new index keep the live updates that arrived meanwhile?
4. How does a batch pipeline compare with pure streaming, and how accurate must the counts be?
5. Far more searches start with A than with Z. How do you balance the partitions?
6. A small partition suddenly becomes hot. How do you warm a new node and switch the routing?
7. How does the plan differ between an index that is too big for one machine and an index that fits but gets too many requests?
8. How do replicas stay in step with the leader?
9. How exactly do you blend the global list with the person's own signals?
10. How is the trie implemented, and how are keyword scores updated?

## Assumptions

- **Main design:** The answer solves Variant A in full. It then gives Variant B its own section, because the two start from opposite ends.
- **Latency:** The goal is 50 ms at p99, measured at the client on a warm connection close to a region. The server's share is 5 ms.
- **Requests:** One search causes 5 suggestion requests, because the client waits for a short typing pause. Peak load is 3 times the average.
- **Matching:** Text is normalized first, and a suggestion must start with the normalized prefix.
- **Popularity:** Popularity is a count of searches that fades with a half-life of 7 days.
- **Freshness:** "At once" means within 30 seconds for a sudden trend. A blocked suggestion disappears within 30 seconds too.
- **Accuracy:** Small count errors are fine. No accepted update may be lost for good or counted twice through a rebuild.
- **Index:** One locale holds 100 million searches of 20 bytes each. Other locales get their own index.
- **Availability:** The goal is 99.9%. The search bar still accepts text when suggestions fail.
- **Personal signals:** Variant A has none. The broad design adds them as a layer on top of the shared list.
- **Privacy:** A search enters the shared pool only after 50 different people have made it on the same day.
- **External services:** Variant A may use a durable log and object storage. Variant B uses only our own processes and their local disks.
- **Round length:** The plan fits 45 minutes and can stretch to 60, because the reports mention both.
