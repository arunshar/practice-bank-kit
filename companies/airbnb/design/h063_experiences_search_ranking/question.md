# h063: Design search ranking for Experiences

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** untagged
- **Round:** onsite system design, 60 minutes
- **Reported:** May 2026 (last asked 3 May 2026), with a related report from Apr 2026
- **Mentions:** 1. The source shows a single report with 1 related discussion.
- **Difficulty:** medium
- **Frequency:** single report
- **Tags:** ML system design, ranking, recommendation, two-tower, feature engineering, A/B testing
- **Source:** a reported Airbnb interview (May 2026). The source gives the seven areas, the requirements and the first two follow-ups. Every detail marked "mine" below is a practice detail.
- **Related entries:** h061 covers a ranker for home results with no text query, h059 covers an A/B testing platform, and h055 covers the home page backend. h064 asks for the lifetime value of a listing. It is a separate prompt that shares the listing features, and the source says that the two sometimes overlap.

## Problem

Airbnb Experiences are activities that a host leads, such as a cooking class or a walking tour. A guest searches for something to do and sees an ordered page of activities. Design the machine learning system that decides the order.

**What the source requires:**

- The input is a guest, a query and a context, plus the candidates that a retrieval step returns. The output is their order.
- Booking conversion is the primary metric. Clicks and dwell time, which is the time spent on a result, are guard metrics.
- The ranking step has a p99 latency under about 100 ms for a list of 100.
- The model is retrained in a daily or weekly batch.
- The A/B test infrastructure is ready for production and supports several arms.

The report names seven areas that your design must cover:

1. **Problem framing:** Say what the system optimizes and what kind of learning problem it is.
2. **Training data:** Say where examples and labels come from, and what makes them misleading.
3. **Features:** Name the signals, their sources and how fresh they must be.
4. **Model architecture:** Choose a baseline and a final model, and say whether you need a retrieval stage.
5. **Evaluation:** Explain how you judge a model before it reaches guests.
6. **Online serving:** Explain how a live search is scored within its latency limit.
7. **A/B test plan:** Give the unit, the metrics, the sample size, the duration and the launch rule.

The source says that the interviewer pushes on evaluation and on the A/B test. Many candidates spend too much time on the model and too little on the metrics.

## Examples

The report shows no examples. Both examples below are mine.

**Example 1, one search:** A guest looks for activities in Lisbon from 10 to 13 May, for a party of 2 adults and 1 child aged 8.

| Experience | Sessions in the dates | Seats left | Minimum age | Can it be shown? |
|---|---|---|---|---|
| Tile painting class | 11 May 10:00 | 4 | 6 | Yes |
| Evening wine tour | 12 May 18:00 | 6 | 18 | No, because of the child's age |
| Old town walk | 10 May 09:00 | 2 | 0 | No, because the party needs 3 seats |
| Surf lesson | 13 May 14:00 | 5 | 8 | Yes |

**Example 2, three candidates with model outputs:**

| Experience | P(click) | P(book given click) | P(good outcome given book) |
|---|---|---|---|
| A | 0.10 | 0.05 | 0.70 |
| B | 0.06 | 0.10 | 0.95 |
| C | 0.04 | 0.08 | 0.90 |

The click order is A, B, C. The order by the product of all three is B (0.0057), A (0.0035), C (0.0029).

## Constraints

The ranking limit, the retraining schedule and the multi-arm tests in the Problem section are from the source. These further limits are mine, and they are not Airbnb figures.

- The catalog has 100,000 active experiences, and about 5,000 new ones arrive each month.
- Guests run 10 million searches a day, and the peak is 4 times the average.
- A page shows 20 results.
- The whole search answers within 250 ms at p99, and the ranking step gets 100 ms of that.
- A result must have a session with enough seats inside the guest's dates.

## Variants

1. **Main listing search (reported):** The same prompt can ask for the ranker of the main home listings. State what changes in the catalog, availability, labels and serving cost.
2. **No typed query (mine):** Recommend experiences on the home page or after a home booking. The recommendation tag suggests this form.
3. **Typed query (mine):** The guest types "vegetarian cooking with kids", so the system must match text and meaning.

## Follow-ups

**Reported topics:** The source asks candidates to prepare the first two, and it calls the first one the most common follow-up.

1. Which guard metrics do you put in the A/B test, and why? Answer in 30 seconds.
2. Explain in one paragraph how you correct for position bias.

**Practice follow-ups (mine):**

3. Do you need a two-tower model when a city has only a few hundred eligible experiences?
4. How does a new experience with no bookings ever get shown?
5. NDCG rises offline, but bookings do not move in the A/B test. What do you check?
6. Both arms of the test compete for the same seats. How does this bias the result?
7. Clicks rise and bookings stay flat. Do you launch?
8. How do you stop one host or one category from filling the page?
9. What changes when the business asks you to rank by revenue?
10. What happens when the ranking service is down?

## Assumptions

- **Query:** The guest gives a place, dates and a party size. Free text is optional. The prompt does not say this.
- **Retrieval:** The source treats the candidates as an input and expects a two-tower model for retrieval. The answer names that standard design first. It then filters by place and availability, and it uses the two-tower model for broad searches.
- **Candidates:** The source sets its limit for a list of 100. A busy city has about 500 eligible experiences in my sizing, and the design must stay within the limit for all of them.
- **Ranked item:** The system ranks experiences, not single sessions. Each result shows its best eligible session.
- **Goal:** The main goal is bookings that guests complete and like. Revenue is reported and does not drive the first version.
- **Attribution:** A booking counts for the guest's last search that showed the experience within the previous 7 days.
- **Volume:** Guests make 40,000 experience bookings a day.
- **Test traffic:** About 25 million different guests search in two weeks, and 2% of them book an experience in that time.
- **Randomization:** The team may randomize a small part of the order on 1% of traffic, and it may give new experiences a few slots.
- **Personal data:** The system may use the guest's trip dates, destination and past activity on the site, with consent. It uses no protected traits.
