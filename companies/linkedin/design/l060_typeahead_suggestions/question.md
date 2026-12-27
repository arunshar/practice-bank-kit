# l060: Type-ahead suggestions

**Metadata:** kind: system-design | topic: ML system design | roles: SWE, MLE | level: not stated | round: not stated, listed as a 60-minute system design question | reported month: not stated | listed frequency: Low | mentions: 2

**Source:** This is a reported LinkedIn interview question (month not stated). The source shows only a short summary, so every added detail sits under Assumptions.

## Problem

A user types into a search box, and the box offers completions after each keystroke. Design the service behind it. The service receives the text typed so far, called the prefix, and returns the K completions that are most relevant to it. Each answer must arrive in less than 100 ms.

The phrase set holds hundreds of millions of entries. Cover how you store and look up the phrases, how you rank them, what you cache, and how the data stays up to date.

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

- **Latency:** The service answers in under 100 ms. The source does not name a percentile or a measuring point.
- **Corpus:** The index covers hundreds of millions of phrases.
- **Output:** The service returns the top K completions in order of relevance.
- **Not given:** The source states no traffic, no value of K, no freshness target and no availability target. Ask about each one.

## Variants

The source shows no variants.

## Follow-ups

1. How do you personalize the suggestions for each member?
2. How do you keep suggestions fresh when the service runs in several regions?
3. How do you hold the tail latency budget when the trie covers hundreds of millions of phrases?

## Assumptions

1. **Percentile:** The 100 ms limit is a p99 target. It is measured at the client on a warm connection to a nearby region.
2. **Corpus:** The index holds 300 million phrases with an average length of 25 bytes. The phrases mix past queries, job titles, skills, companies and public people names.
3. **K:** The default is 10.
4. **Traffic:** There are 100 million daily searchers. Each runs 4 searches a day, and each search sends 6 requests after the client waits for short typing pauses.
5. **Matching:** A phrase matches when its normalized text starts with the normalized prefix. Matches at later word starts and typo repair are extensions.
6. **Relevance:** A shared popularity score picks candidates. A ranking model then reorders them for the member and the context.
7. **Freshness:** A rising phrase appears in every region within 5 minutes. A blocked phrase disappears within 1 minute. The full index is rebuilt daily.
8. **Consistency:** Two regions may briefly show different orders. Blocked content is the exception, because it has its own deadline.
9. **Availability:** The target is 99.99%. The search box must still accept a plain query when suggestions fail.
10. **Scope:** The service returns suggestions only. The full search results page is a separate system.
