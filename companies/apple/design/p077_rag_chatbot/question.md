# p077: Chatbot with retrieval-augmented generation

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** untagged | **Round:** phone screen and onsite system design | **Reported month:** Jun 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jun 2026).

## Problem

Design a chatbot that answers questions from users. Before it writes an answer, it looks up relevant text in a document collection and gives that text to a large language model. This method is called retrieval-augmented generation, or RAG.

The interviewer wants the design of a whole chat product. A single retrieve-then-generate pipeline covers only part of the task, so the design must also cover what a real conversation service needs around that pipeline.

The report names two goals.

1. **Answer quality:** Each answer is factually correct, addresses the question and shows the sources that support it.
2. **Speed:** Better retrieval usually takes more time. The design must choose a balance between retrieval quality and response time, and the candidate must defend that choice.

## Examples

The report shows no example conversations, inputs or outputs.

## Constraints

The report gives no solution, and it tells candidates to work out their own design. It also gives no traffic, corpus size, latency target or budget. Ask the interviewer for these numbers, or state your own before you design.

- **Correctness:** Answers must be factual and relevant.
- **Attribution:** Answers must cite their sources properly.
- **Performance:** Retrieval quality must be weighed against response time.
- **Scope:** The answer must cover the full chatbot system.

## Variants

1. **Multimodal loop:** The same chatbot design was also the ML system design round in an onsite loop for a multimodal generative AI team. The report does not say how the prompt changed. A sensible practice version adds images to the documents and lets users attach a photo or a screenshot to a question. That practice version is this bank's own reading.

## Follow-ups

The report lists nine topics that the interviewer may raise. They are restated here as questions.

1. How do you turn documents into embeddings, and how do you pick the embedding model?
2. How do vector databases such as Pinecone, Weaviate and Chroma compare for storing and searching the embeddings?
3. How do you split documents into chunks that retrieve well?
4. When do you use semantic search, hybrid search and reranking?
5. How do you build a prompt that uses the retrieved text well?
6. How do you keep track of sources and show them to the user?
7. How do you cache common questions and make retrieval faster?
8. How do you measure the quality of the system, including relevance, accuracy and hallucination?
9. How do you manage context and history across many turns?

## Assumptions

The report leaves every number and most of the scope open. This bank makes the choices below, and all of its numbers are planning figures.

1. **Product:** The chatbot answers questions about products and services from official help articles, manuals and policy pages. It answers in text and takes no actions on an account.
2. **Users:** The service has 1 million daily users, and each user sends 5 turns a day on average.
3. **Peak:** The peak is about 4 times the average, which this bank rounds to 250 turns per second.
4. **Corpus:** The collection has 2 million documents with about 1,500 tokens each. About 1% of them change each day.
5. **Freshness:** A normal edit reaches search within 15 minutes. A deletion or an access change stops being served within 1 minute.
6. **Latency:** The first checked sentence appears within 2 seconds at p95, and a typical full answer finishes within 7 seconds.
7. **Access:** Most documents are public, and some are limited to certain audiences. Search must respect those limits.
8. **Unknown answers:** The bot says that it cannot find an answer when the evidence is weak. It then shows the closest documents or offers a handoff to a person.
9. **Models:** The team hosts an existing instruction-tuned model. Pretraining a model is out of scope, and fine-tuning is optional.
10. **Languages:** The first release supports English. The embedding model is multilingual so that other languages can follow.
11. **Privacy:** Conversations are kept for 30 days by default, and the user can delete them sooner. Training on conversations requires consent.
12. **Region:** The design covers one region with three availability zones.
13. **Round length:** The report gives no length. This bank plans for 45 minutes, which is a common length in the other reports.
