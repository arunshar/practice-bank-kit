# a165: Music recommendation and click-through-rate modeling

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** RS, MLE (the report describes an Applied Scientist screen) | **Level:** not tagged | **Round:** phone screen, as a spoken ML discussion | **Reported:** Sep 2026 | **Mentions:** 1 | **Difficulty:** not tagged | **Frequency:** single report

**Source:** a reported Amazon interview (Sep 2026).

## Problem

A music app shows recommended songs to each listener. You want to predict the chance that a listener clicks a song that the app shows. This chance is the click-through rate (CTR). Talk the interviewer through your approach, without code, and cover these areas:

1. Describe a model that predicts CTR for music recommendation.
2. Compare that model with other algorithms you could have used.
3. Explain how you turn a song into an embedding, which is a dense vector that the model can use.
4. Explain how you handle the features, including features that are extremely sparse.
5. Name your main evaluation metric, the signals you would inspect next to it, and your secondary metrics.

The interviewer then moves to results. The questions about a 2% gain and about a successful launch are under Follow-ups.

## Examples

The source gives no numeric example. It gives three sample prompts, restated here:

| Prompt | What it tests |
|---|---|
| How would you build an embedding for a song? | Song representation and cold start |
| What do you do with a feature that is almost always empty or almost never repeats? | Sparse features |
| Suppose CTR goes up by 2%. What happens next? | Experiment judgment |

## Constraints

- The discussion is spoken, so a clear order matters more than a detailed diagram.
- The source gives no traffic, catalog size, latency target or baseline CTR.
- The source does not say whether the 2% gain is relative or in percentage points.
- The same screen also covered the candidate's doctoral topic, personal contribution and delivery under a tight timeline. The ML discussion therefore gets only part of the screen. The source gives no length.

## Variants

The source shows no variants of the question. It suggests two timed practice drills:

- **Drill 1 (20 minutes):** Outline a CTR baseline for music with its labels, sparse features, song representation and evaluation split. Explain cold start, name two concrete leakage checks and compare one other model.
- **Drill 2 (15 minutes):** Rehearse the 2% question. State both ways to read the number and list the evidence you need. Choose the primary and guardrail metrics. Then describe a staged rollout, or give a reason to hold the launch.

## Follow-ups

1. CTR improves by 2%. What is your next step?
2. The result is a success. What do you do after that?

The source also gives practice advice, which works well as a list of likely probes:

3. How do you define an impression, a click, the prediction horizon and the unit of evaluation?
4. How does a new song get a representation before anyone has played it?
5. How do you avoid building dense one-hot vectors, and what do hash collisions cost you?
6. How much memory do the embedding tables use?
7. How do you know that no feature leaks information from the future?
8. How do you separate a better model from a better product?
9. What do you check beyond CTR, such as position bias, listening engagement and latency?
10. Does a gain in the average mean that every group of listeners gained?

## Assumptions

Each open point gets a stated choice. All numbers are my own practice values, and none came from the source.

- **Surface:** The home page shows a ranked list of song cards. A tap on a card starts the song.
- **Impression:** At least half of the card is visible for one second or more.
- **Click:** The listener taps the card within 30 minutes of the impression. Autoplay does not count as a click.
- **Prediction target:** The model predicts the chance of a click for one listener, one song and one context at request time.
- **Unit of evaluation:** Offline ranking is scored within each request. Online tests assign whole listeners to an arm.
- **2% gain:** I read it as relative first, so a 5.0% CTR becomes 5.1%. I also work out the percentage-point reading, where 5.0% becomes 7.0%.
- **Baseline CTR:** 5% of impressions get a click.
- **Traffic:** The app has 50 million daily listeners, and each makes 4 home requests per day and sees 10 cards per request.
- **Catalog:** The app has 100 million songs and 200 million registered listeners.
- **Latency:** The p99 for one home request is 150 ms.
- **Scope:** The ranking model is the main subject. Candidate retrieval gets a short explanation, because the ranker needs a candidate list.
