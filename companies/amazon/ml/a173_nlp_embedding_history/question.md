# a173: NLP origins and embedding models

**Kind:** ml-fundamentals | **Topic:** attention and Transformers | **Roles:** Applied Scientist (Ads team) | **Level:** L6 | **Round:** onsite round 3, science breadth, paired with the leadership principles Bias for Action and Have Backbone; Disagree and Commit | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not tagged

**Source:** a reported Amazon interview (Sep 2026). The report describes the exchange in a few sentences. It gives the topics and the order of the questions, but it gives no model answer.

## Problem

This is a spoken question with no code. The interviewer walks forward through the history of the field and then tests your judgment.

1. Explain where natural language processing (NLP) began.
2. Name the earliest embedding models and say what each one contributed.
3. Name the latest embedding models that are built on large language models (LLMs).
4. Give the pros and cons of the models that you named.

The reported candidate stumbled on the fourth part, and the report does not say how the earlier parts went. Prepare the fourth part most carefully, and only name a model whose weaknesses you can discuss.

## Examples

**From the source:** The candidate named two models as recent examples, and the interviewer then asked for their pros and cons.

```text
Models named: text-embedding-3-small, text-embedding-3-large
Next question: What are the pros and cons?
```

The report gives no further examples and no expected answer.

## Constraints

- The answer is oral. The report mentions no whiteboard or code for this question.
- The question shares its round with behavioral questions, so the time for it is limited. The report gives no exact number of minutes.
- The interviewer wanted the behavioral stories in this round to contain machine learning content.

## Variants

- **Breadth version (a170):** A related page lists the same prompt inside a broad classical ML round. It asks for a recent LLM embedding model that you have used yourself.
- **Size comparison (a170):** If you mention text-embedding-3-small or text-embedding-3-large, the interviewer may ask you to compare the two.

## Follow-ups

**Reported:**

1. What are the pros and cons of the embedding models you named?
2. How do text-embedding-3-small and text-embedding-3-large compare? (This one comes from the a170 page.)

**Added for this bank as likely next questions:**

3. Why did static word vectors give way to contextual vectors?
4. Why does raw BERT give poor sentence similarity, and what fixes it?
5. How is a modern text embedding model trained?
6. How would you choose an embedding model for a product search or an ads system?
7. What can a single-vector embedding never do well?
8. What does it cost to change the embedding model in production?

## Assumptions

1. **Meaning of "origins":** The report does not say how far back to go. This entry starts with the late 1940s and early 1950s, and it covers rules, statistics, neural models and LLMs in about one minute.
2. **Meaning of "earliest embedding model":** The term has no single agreed first example. This entry names latent semantic analysis (1990) as the first widely used dense text vectors, the neural probabilistic language model (2003) as the first well-known neural word embeddings, and word2vec (2013) as the model that made them popular.
3. **Meaning of "latest":** The answer uses the state of the field as known in late 2026. New models appear every few months, so refresh the list in the week before an interview.
4. **Vendor figures:** Sizes, prices and scores in `answer.md` were written from memory and were not checked against a web page. Items marked "check" need a look at the vendor's page before you quote them.
5. **Which models to name:** The answer keeps the reported pair and adds one open-weight model and one Amazon model, so that the comparison covers cost, control and platform fit.
6. **Answer length:** The report gives no time limit. This entry plans about three minutes for the main answer and then short replies to follow-ups.
