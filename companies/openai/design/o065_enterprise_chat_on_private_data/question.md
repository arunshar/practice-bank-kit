# o065: ChatGPT Enterprise on customer data

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE, RE | **Level:** untagged | **Round:** onsite system design, 60 minutes | **Reported month:** last asked Mar 2026 | **Mentions:** 1 | **Frequency label:** single report

**Source:** a reported OpenAI interview (Mar 2026). The source gives the framing, the areas that are discussed, one point that was drilled, and a list of common mistakes. It gives no numbers.

## Problem

Design the enterprise version of ChatGPT. People at a company load their own internal material into the product. In return, they get an assistant whose answers are shaped by that company's material.

The report frames this as a business assistant in the style of Glean. It searches the company's data and writes clear answers that name their sources. It uses retrieval-augmented generation, or RAG. In RAG, the system looks up relevant text first and gives it to the language model with the question.

The design must go beyond a basic demo. The report names these goals:

- **Many users and companies:** The product serves several companies, and it controls who can see what.
- **Grounded answers:** Answers rest on the retrieved data, name their sources and avoid invented facts.
- **Speed:** Retrieval is fast, and the answers stay good.
- **Conversation:** The assistant handles many turns and keeps the context of the session.

## Reported discussion areas

The report says that you should be ready to go deep on each of these areas.

1. **Embeddings:** How do you produce text embeddings, and how are such models trained? How do dense and sparse representations compare?
2. **Vector database:** How do you choose a product, such as Pinecone, Weaviate or Chroma, and an index type? Does each company get its own index, or do all companies share one with a filter?
3. **Chunking:** How do you split large documents? What does the chunk size change? Which metadata do you extract for each chunk?
4. **Retrieval:** When is semantic search enough, and when do you combine it with keyword search? How do you treat factual, open-ended and vague questions?
5. **Reranking:** How do pointwise, pairwise and listwise reranking compare? Which models fit, and when is a reranking stage worth adding?
6. **Prompt and citations:** How does the prompt make the model use the evidence? How do you follow a source from the document to the answer?
7. **Caching:** What do you cache for embeddings and for popular questions, and what does that do to latency?
8. **Conversation history:** What is the database schema for the sessions, and how do you limit the use of the context window?
9. **Evaluation:** How do you measure retrieval, answer quality and hallucination, offline and online?
10. **Security:** How do you make sure that users see only permitted documents and that companies stay apart?
11. **Structure:** How are ingestion, retrieval and generation separated, what is the API between them, and how does each part scale to millions of documents?

**The point that was drilled:** Reranking was the hard part of the reported round. The candidate proposed the pointwise method, was pressed on its weaknesses, and then moved into joint optimization of the whole list without a clear scope. The feedback named some gaps. Prepare the comparison before the question comes.

## Examples

The report gives no example data. It names a pipeline with three retrieval stages as an example of a good structure.

## Constraints

- The round lasts 60 minutes.
- The data belongs to the customer and is internal to that company.
- The report gives no numbers for companies, users, documents, traffic, latency or cost. State your own numbers before you design.
- The system must handle millions of documents, many simultaneous searches and a steady stream of new files.
- The report does not mention file types, exact permission rules, freshness or data location. Ask about each one.

## Variants

The report lists no variants. These practice versions are this bank's own.

1. **Connected sources:** The data arrives from company tools such as a wiki or a shared drive, and it changes all the time. Manual upload is only one path.
2. **Customer-tuned model:** The interviewer insists that the model itself must learn from the customer's data.
3. **Acting assistant:** The assistant can also take actions in company tools, such as opening a ticket.

## Follow-ups

The reported probes are the eleven areas above, and the first one below is the drilled point. The others are this bank's own.

1. Your reranker scores each chunk alone. What does it miss, and would you rerank the whole list together?
2. Does "customized" mean retrieval, fine-tuning or both?
3. How do you make sure that one company never sees another company's data?
4. How do you respect permissions inside one company, and what happens when access is removed?
5. How does an uploaded file become searchable, and what breaks on scans, tables and slides?
6. How do you measure quality when you may not read the customer's data?
7. How do you find out whether retrieval or generation caused a wrong answer?
8. How do you defend against instructions hidden inside a document?
9. How do you delete a company's data completely?
10. How do you handle one customer that is 500 times larger than the average?
11. What should the assistant do when the company data holds no answer?
12. Two users ask nearly the same question. When may the second one get a cached answer?

## Common mistakes named in the report

- The design looks like a tutorial, with no sign-in, permissions, session tracking or monitoring.
- It handles one question and forgets the conversation.
- It has no plan to measure retrieval and answers.
- It has no plan for millions of documents, many parallel searches or the speed of ingestion.
- It leaves out privacy, access control and the separation of companies.

## Assumptions

The report names the areas but gives no limits. This bank makes the choices below, and every number is a planning figure.

1. **Meaning of customized:** Retrieval is the main method, together with written instructions for each workspace. Fine-tuning is an optional extra for style and format.
2. **Workspace:** Each company has one workspace, and a workspace is the tenant boundary.
3. **Customers:** There are 5,000 workspaces and 2 million seats. About 40% of the seats are active each day, and each active user sends 10 turns.
4. **Need for company data:** About 70% of turns need retrieval. The rest are general questions.
5. **Corpus:** The average workspace has 40,000 documents, and the largest has 20 million. About 1% of documents change each day.
6. **File types:** The first release supports PDF, office documents, slides, spreadsheets, web pages and plain text. Scanned pages go through text recognition. Audio and video are out of scope.
7. **Permissions:** Each document has a list of users and groups that may read it. An uploaded file is private to the uploader until that person shares it.
8. **Freshness:** An ordinary uploaded file is searchable within 5 minutes at p95. A delete or an access change made in our product applies to the next request. A change made in a connected source applies within 5 minutes.
9. **Latency:** The first token of an answer that uses company data appears within 2 seconds at p95.
10. **Model training:** Customer data does not train shared models. A customer must sign up explicitly for a private tuned model.
11. **Models:** A strong instruction-tuned model already exists and is hosted by us. Pretraining is out of scope.
12. **Actions:** The assistant reads and answers. It does not write to company systems in the first release.
13. **Region:** Each workspace is stored and processed in one chosen region, across several availability zones.
