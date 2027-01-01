# l060: Type-ahead suggestions

**Metadata:** kind: system-design | topic: ML system design | roles: SWE, MLE | level: not stated | round: onsite system design, listed at 60 minutes | reported month: Apr 2026 (last asked 16 Apr 2026) | frequency: low | mentions: 2 related discussions from Nov 2025 and Apr 2026 | difficulty: medium

**Source:** This is a reported LinkedIn interview question (Apr 2026). The full page was available. It gives the requirements, the expected shape of the design and the follow-ups. Details that it does not give sit under Assumptions.

## Problem

A user types into a search box, and the box offers completions after each keystroke. Design the service behind it. The service receives the text typed so far, called the prefix, and returns the K completions that are most relevant to it. The order comes from a learned score, and the simplest version weights each phrase by its frequency. Each answer must arrive in less than 100 ms.

The phrase set holds hundreds of millions of entries. A stream of phrases and frequencies feeds the index, and each update must reach the index within minutes. When member data is available, the order should also use the member's recent searches, role and region.

Cover how you store and look up the phrases, how you rank them, what you cache, and how the data stays up to date.

## Examples

The source shows no examples. These two were written for this bank, with K = 3 and invented scores.

| Stored phrase | Score |
|---|---|
| data analyst | 90 |
| data engineer | 80 |
| data scientist | 95 |
| database administrator | 40 |
| product manager | 99 |

- Input `data` returns `data scientist`, `data analyst`, `data engineer`.
- Input `datab` returns `database administrator`. The list holds one entry because only one phrase matches.

## Constraints

These come from the source:

- **Latency:** The P99 is less than 100 ms from end to end.
- **Corpus:** The index covers hundreds of millions of phrases worldwide.
- **Output:** The service returns the top K completions in order of relevance.
- **Freshness:** Updates from the stream reach the index within minutes.
- **Regions:** Several regions hold read replicas, and all writes come from one primary region.
- **Personal signals:** Recent searches, role and region are used when they are available.

The source states no traffic and no availability target. It suggests that you prepare capacity numbers with K = 5 or K = 10. Ask about the rest.

## Variants

The source shows no variants.

## Follow-ups

The source reports the first three, and it suggests that you prepare the next three.

1. How do you personalize the suggestions for each member?
2. How do you keep suggestions fresh when the service runs in several regions?
3. How do you hold the tail latency budget when the index covers hundreds of millions of phrases?
4. What happens to the stored answers when the score of one phrase goes up or down? Write the update on paper.
5. How much memory does the index need? Use the average phrase length, the average number of completions per prefix, K = 5 or 10, and a size per node.
6. Do you need strong consistency or exact freshness? Explain the choice.

## Assumptions

1. **Measuring point:** The source says end to end. I measure at the client, on a warm connection to a nearby region.
2. **Corpus:** The index holds 300 million phrases with an average length of 25 bytes. The phrases mix past queries, job titles, skills, companies and public people names.
3. **K:** The default is 10.
4. **Traffic:** There are 100 million daily searchers. Each runs 4 searches a day, and each search sends 6 requests after the client waits for short typing pauses.
5. **Matching:** A phrase matches when its normalized text starts with the normalized prefix. Matches at later word starts and typo repair are extensions.
6. **Relevance:** A shared popularity score picks candidates. A ranking model then reorders them for the member and the context.
7. **Freshness:** The source says minutes. I use 5 minutes for a rising phrase to appear in every region. A blocked phrase disappears within 1 minute. The full index is rebuilt daily.
8. **Consistency:** Two regions may briefly show different orders. Blocked content is the exception, because it has its own deadline.
9. **Availability:** The target is 99.99%. The search box must still accept a plain query when suggestions fail.
10. **Scope:** The service returns suggestions only. The full search results page is a separate system.
