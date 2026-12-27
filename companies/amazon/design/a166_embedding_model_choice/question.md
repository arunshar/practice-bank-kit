# a166: Choose between a small and a large embedding model

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Applied Scientist (Ads) | **Level:** L6 | **Round:** onsite round 3 of 5, science breadth, asked as a follow-up beside Bias for Action and Have Backbone; Disagree and Commit | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** not tagged

**Source:** a reported Amazon interview (Sep 2026). The candidate reported a short oral version. The four-part version below is the fuller write-up that came with the report.

## Problem

You are building a semantic search system or a retrieval-augmented generation (RAG) system, and you must pick the model that turns text into vectors. The two candidates are `text-embedding-3-small` and `text-embedding-3-large`.

1. Compare the two models on retrieval quality, vector size, latency and cost.
2. Say which situations favor the small model and which favor the large one.
3. Explain how you would check the choice. Cover the offline datasets, the offline metrics and the design of the online experiment.
4. Suppose that the large model retrieves better but costs too much. Describe the engineering and modeling steps that would close part of the quality gap.

## Examples

The source gives no worked example and no numbers. It names only the two models:

| Candidate | Name used in the interview |
|---|---|
| Small | `text-embedding-3-small` |
| Large | `text-embedding-3-large` |

## Constraints

- The source gives no corpus size, traffic, latency target or budget. Ask for them, or state your own.
- Prices, vector sizes, input limits and benchmark scores depend on the provider and the model version. Check them in the current documentation before you use them in a real design.
- The live version was a follow-up inside a breadth round, so prepare a two-minute answer as well as the full design.

## Variants

- **Oral version:** The interviewer first asks how NLP began, what the earliest embedding models were and what the newest LLM embedding models are. The interviewer then asks for the pros and cons of whichever models you name. The history part is a173.
- **Semantic search version:** The user reads the ranked results, so the order of the top results matters most.
- **RAG version:** An LLM reads the retrieved passages, so you must also measure the final answer and its citations.

## Follow-ups

The source shows one follow-up:

1. The large model wins on quality but is over budget. How do you narrow the gap?

These extra follow-ups are my own practice questions:

2. Can you embed the documents with the small model and only the hard queries with the large model?
3. Does the large model still cost more after you shorten its vectors?
4. The offline metrics improve but the A/B test is flat. What do you check?
5. How do you move a live index from one model to the other with no downtime?
6. When is a small model with a reranker more expensive than the large model alone?

## Assumptions

- **Product:** I assume one retrieval service that feeds both a search page and a RAG assistant.
- **Corpus:** I assume 100 million chunks with an average of 400 tokens, and 2% of them change each day.
- **Traffic:** I assume 500 queries per second on average and 1,500 at peak, with 20 tokens per query.
- **Latency target:** I assume a p95 of 200 ms for retrieval, before any LLM generation.
- **Vector sizes:** I use defaults of 1,536 dimensions for small and 3,072 for large. These come from memory and not from the source, so check them.
- **Prices:** I use $0.02 per million tokens for small and $0.13 for large. These also come from memory, so check them.
- **Other unit costs:** Memory, disk and GPU prices in the answer are round planning numbers. They are not quotes.
- **Hosting:** I assume that both models are called through an API and that their weights are not available to us.
- **Data policy:** I assume that legal and security teams have approved sending this text to the provider. If they have not, the choice moves to a model hosted inside our own account.
