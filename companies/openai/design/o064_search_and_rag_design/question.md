# o064: Search and RAG design, spoken round

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** RE, MLE | **Level:** untagged | **Round:** onsite system design, a spoken ML design round of 60 minutes | **Last asked:** Mar 2026 | **Mentions:** 2 linked discussions (the title of one of them names another company) | **Difficulty:** untagged | **Frequency label:** low

**Source:** a reported OpenAI interview (Mar 2026). The full source page lists the questions that the interviewer asked.

## Problem

This is an ML design round that you answer by talking. The task is to design a search system, together with retrieval-augmented generation (RAG), where a language model answers from the text that the search finds.

The interviewer often works on search, so expect detailed questions at each step. The report names four areas of depth.

1. **Embedding training:** Explain how you train the model that turns queries and documents into vectors, with contrastive learning as the main method.
2. **Retrieval flow:** Walk through each step from the user's query to the list of candidates.
3. **Hybrid retrieval:** Explain how several retrieval methods, such as keyword search and vector search, work together.
4. **Ranking:** Explain how the candidates get their final order.

## Examples

The page shows no example queries, documents or outputs. It lists these questions from the round:

1. How do you train the text embedding model?
2. Which loss do you use?
3. How do you choose the positive and the negative examples, and how many do you use?
4. How does retrieval work from start to end, how do you combine retrieval methods, and how do you rank?

**Whiteboard task:** Write the InfoNCE loss. Then say which term changes when you double the batch size, and which term changes when you add mined hard negatives.

## Constraints

- The round lasts 60 minutes and it is spoken.
- The report gives no corpus, product, traffic, latency target or budget. Ask for them, or state your own.
- The page lists questions and study notes. The exact opening prompt is not known.
- Long earlier experience with RAG is not required, according to the page. A focused review of contrastive training and retrieval is enough.

## Variants

None are reported. The original title pairs RAG with search, so practice both openings. One opening is a search engine that returns a ranked list, and the other is an assistant that writes a cited answer. This split is this bank's own reading.

## Follow-ups

**Reported:** The four questions and the whiteboard task in the Examples section are the reported probes. The page also names the triplet loss as preparation, and it suggests reading how SimCSE, DPR and ColBERT were trained.

**Written for this bank:**

1. What does the temperature do, and what happens when it is too low or too high?
2. You have no labels at all. Where do positive pairs come from?
3. How does the triplet loss compare with InfoNCE?
4. Where do hard negatives come from, and what goes wrong when some of them are really relevant?
5. Why does a larger batch help, and how do you get one when GPU memory is limited?
6. Recall is low. How do you tell a weak embedding model from a weak approximate index?
7. Why add keyword search when the embedding model is strong, and how do you merge the two lists?
8. Why not use the cross-encoder for every document?
9. How do you train a ranker from clicks when users mostly click the top result?
10. The answer is wrong. How do you find out whether retrieval or generation caused it?
11. How do you replace the embedding model without downtime?
12. When does a long context window remove the need for retrieval?

## Assumptions

The report leaves the points below open. Each choice is this bank's own, and every number is a planning figure.

1. **Product:** One search service feeds two surfaces. The first is a page of ranked results, and the second is an assistant that writes an answer with citations.
2. **Corpus:** The corpus holds 200 million text documents. Each one splits into about 5 chunks of 300 tokens, so the index holds 1 billion chunks.
3. **Traffic:** Users send 50 million searches a day. The peak is 4 times the average, and I design for 2,400 a second. The assistant writes an answer for 60% of searches.
4. **Latency:** Ranked results arrive within 250 ms at p95. The first checked sentence of an answer arrives within 1.5 s at p95.
5. **Freshness:** About 2% of chunks change each day. An edit is searchable within 15 minutes, and a deletion takes effect within 1 minute.
6. **Access:** Most documents are public. Some carry access labels, and the search must respect them.
7. **Language:** The first release is English, and the encoder is multilingual so that other languages can follow.
8. **Training data:** Query logs with clicks exist from an older keyword search, and the team may use them with user consent. A small expert-labeled set can be paid for.
9. **Models:** The team starts from a pretrained text encoder and a hosted instruction-tuned language model. Pretraining either one is out of scope.
10. **Weak evidence:** The assistant says that it cannot answer when the evidence is weak, and it still shows the search results.
11. **Format:** The interviewer may offer no drawing board, so the answer must work when it is only spoken.
