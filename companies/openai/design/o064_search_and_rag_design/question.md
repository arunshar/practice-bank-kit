# o064: Search and RAG design, spoken round

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** RE, MLE | **Level:** untagged | **Round:** ML design, spoken, 60 minutes (loop stage untagged) | **Reported month:** not shown | **Mentions:** 2 linked discussions

**Source:** a reported OpenAI interview (month not shown). The listing gives it a low frequency label, and it does not appear in the August to October 2026 trend tables.

## Problem

This is an ML design round that you answer by talking. The task is to design a search system, together with retrieval-augmented generation (RAG), where a language model answers from the text that the search finds.

The interviewer often works on search, so expect detailed questions at each step. The report names four areas of depth.

1. **Embedding training:** Explain how you train the model that turns queries and documents into vectors, with contrastive learning as the main method.
2. **Retrieval flow:** Walk through each step from the user's query to the list of candidates.
3. **Hybrid retrieval:** Explain how several retrieval methods, such as keyword search and vector search, work together.
4. **Ranking:** Explain how the candidates get their final order.

## Examples

The report shows no example queries, documents or outputs.

## Constraints

- The round lasts 60 minutes and it is spoken.
- The report gives no corpus, product, traffic, latency target or budget. Ask for them, or state your own.
- The source holds only a summary of the question. The exact wording of the prompt is not known.

## Variants

None are reported. The original title pairs RAG with search, so practice both openings. One opening is a search engine that returns a ranked list, and the other is an assistant that writes a cited answer. This split is this bank's own reading.

## Follow-ups

The report lists no follow-up questions. The questions below are this bank's own practice set, built from the four reported areas.

1. Write the contrastive loss and explain what the temperature does.
2. Where do hard negatives come from, and what goes wrong when some of them are really relevant?
3. Why does a larger batch help, and how do you get one when GPU memory is limited?
4. Recall is low. How do you tell a weak embedding model from a weak approximate index?
5. Why add keyword search when the embedding model is strong, and how do you merge the two lists?
6. Why not use the cross-encoder for every document?
7. How do you train a ranker from clicks when users mostly click the top result?
8. The answer is wrong. How do you find out whether retrieval or generation caused it?
9. How do you replace the embedding model without downtime?
10. When does a long context window remove the need for retrieval?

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
