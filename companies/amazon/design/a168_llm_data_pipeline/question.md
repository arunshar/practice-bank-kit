# a168: Distributed preprocessing pipeline for LLM training data

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE, RE (research engineer), Infra Eng | **Level:** staff-level, as the listing labels the round | **Round:** onsite system design, 60 minutes | **Reported month:** not stated | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** single report

**Source:** a reported Amazon interview (month not stated). The listing names the team only by the acronym FAR. A different listing in the same source expands FAR as Foundational AI Research. It marks the question as a single report with one related discussion. Only a short summary was available, so the source gives no examples, numbers or follow-ups.

## Problem

Design a distributed system that turns raw text into training data for a large language model (LLM). The pipeline must do five things.

1. **Ingest:** Read input from objects in Amazon S3 and from streams that keep delivering new data.
2. **Tokenize:** Turn each kept document into token ids with a fixed tokenizer.
3. **Deduplicate:** Remove documents that repeat other documents, both exact copies and near copies.
4. **Filter by quality:** Drop documents that are low in quality, such as spam, boilerplate or broken text.
5. **Write sharded corpora:** Write the result as many shard files that a large training job can read in parallel.

The listing tags the round with system design, storage, scaling and deduplication, plus one more tag that was hidden. The interviewer expects a staff-level design, so the candidate should drive the scope, the numbers and the trade-offs without being asked.

## Examples

The source shows no examples. The small example below is for private practice and is not from the source.

The dots stand for long text that is the same in `d1`, `d2` and `d3`. The visible words alone would not reach a similarity of 0.8.

```text
Input batch (document id, text):
  d1  "How to repot a fern. Step 1: pick a pot two inches wider..."
  d2  "How to repot a fern. Step 1: pick a pot two inches wider..."   (same bytes as d1)
  d3  "How to repot a fern! Step 1: choose a pot 2 inches wider..."  (near copy of d1)
  d4  "BUY CHEAP WATCHES BUY CHEAP WATCHES BUY CHEAP WATCHES"
  d5  "Click here to accept cookies. Home | About | Contact"
  d6  "The mitochondrion is the site of oxidative phosphorylation..."

Stage results:
  heuristics       d4 dropped (one phrase repeated), d5 dropped (too short, menu text)
  exact dedup      d2 dropped (same content hash as d1)
  near dedup       d3 dropped (estimated Jaccard similarity with d1 above 0.8)
  quality model    d1 score 0.71 kept, d6 score 0.93 kept

Output:
  shard 00000 holds the token ids of d1 and d6, each followed by an end-of-document token,
  plus an index of document offsets and a manifest entry with the token count and checksum.
```

## Constraints

- The time box is 60 minutes. Amazon rounds often give 20 to 30 minutes to Leadership Principles, so the design may get only half of the hour.
- Input comes from S3 and from streams. Output is a set of sharded training corpora.
- The source gives no data volume, no latency target, no tokenizer and no definition of quality. The candidate must ask for them or state them.

## Variants

The source lists no variants. These are likely variants for practice, and they were not reported.

1. The corpus is code from repositories, so deduplication works on files and licenses matter.
2. The corpus is multilingual, so language identification and per-language thresholds matter.
3. The corpus is a fine-tuning set of prompts and answers, so the volume is small and quality matters more than throughput.

## Follow-ups

The source lists no follow-ups. The questions below are likely extensions for practice, and they were not reported.

1. How does near-duplicate detection scale to billions of documents?
2. How do you add a new crawl snapshot without reprocessing everything?
3. How do you make a rerun produce exactly the same shards?
4. How do you build and validate the quality classifier, and how do you choose its threshold?
5. How do you keep benchmark test sets out of the training data?
6. How do you remove personal data, and how do you honor a deletion request after training data is published?
7. How do the shards support a global shuffle and a data mixture across sources?
8. What breaks first when the data grows ten times?
9. How do you know that a filter change made the model better?

## Assumptions

Each item settles a point that the source leaves open. State these choices aloud and let the interviewer change them.

1. **Data volume:** One batch snapshot holds 20 billion web documents with about 5 KB of extracted text each, so about 100 TB of text.
2. **Stream volume:** Streams add about 200 million new documents per day, which is about 1% of the corpus.
3. **Freshness:** A full snapshot must finish within 24 hours. Streamed data must reach a published shard version within one day.
4. **Tokenizer:** The tokenizer is fixed for the run and has a vocabulary larger than 65,536 tokens, so each token id takes 4 bytes. English text averages about 4 bytes per token.
5. **Duplicate definition:** Exact copies share a content hash after text normalization. Near copies have an estimated Jaccard similarity of at least 0.8 over word 5-gram shingles.
6. **Quality definition:** Quality means text that resembles a curated reference set and passes simple heuristic rules. The research team owns the final definition.
7. **Output format:** Each shard is about 1 GB of token ids plus an offset index, and a manifest lists every shard with its token count and checksum.
8. **Compute:** The pipeline runs on a CPU cluster of about 2,000 cores, and a small GPU pool is available for model scoring.
9. **Safety:** The pipeline removes personal data such as emails and phone numbers, honors opt-out lists, and removes overlap with evaluation sets.
10. **Reproducibility:** The same inputs, config, code version and seed must produce byte-identical shards.
