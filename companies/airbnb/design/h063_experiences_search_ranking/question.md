# h063: Design search ranking for Experiences

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** untagged
- **Round:** 60 minutes. The stage is not shown.
- **Reported month:** not shown
- **Mentions:** 1. The listing card shows a single report with 1 related discussion.
- **Difficulty:** untagged
- **Tags:** ML system design, ranking, recommendation, two-tower. The card hides three more tags.
- **Source:** a reported Airbnb interview (month not shown). Only a two-sentence summary is visible, so every detail marked "mine" below is a practice detail.
- **Related entries:** h061 covers a ranker for home results with no text query, h059 covers an A/B testing platform, and h055 covers the home page backend.

## Problem

Airbnb Experiences are activities that a host leads, such as a cooking class or a walking tour. A guest searches for something to do and sees an ordered page of activities. Design the machine learning system that decides the order.

The report names seven areas that your design must cover:

1. **Problem framing:** Say what the system optimizes and what kind of learning problem it is.
2. **Training data:** Say where examples and labels come from, and what makes them misleading.
3. **Features:** Name the signals, their sources and how fresh they must be.
4. **Model architecture:** Choose a baseline and a final model, and say whether you need a retrieval stage.
5. **Evaluation:** Explain how you judge a model before it reaches guests.
6. **Online serving:** Explain how a live search is scored within its latency limit.
7. **A/B test plan:** Give the unit, the metrics, the sample size, the duration and the launch rule.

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

The report gives no limits beyond the 60 minute round. These practice limits are mine, and they are not Airbnb figures.

- The catalog has 100,000 active experiences, and about 5,000 new ones arrive each month.
- Guests run 10 million searches a day, and the peak is 4 times the average.
- A page shows 20 results.
- The search answers within 200 ms at p95.
- A result must have a session with enough seats inside the guest's dates.

## Variants

1. **Main listing search (reported):** The same prompt can ask for the ranker of the main home listings. State what changes in the catalog, availability, labels and serving cost.
2. **No typed query (mine):** Recommend experiences on the home page or after a home booking. The recommendation tag suggests this form.
3. **Typed query (mine):** The guest types "vegetarian cooking with kids", so the system must match text and meaning.

## Follow-ups

The report shows none. These practice follow-ups are mine.

1. Do you need a two-tower model when a city has only a few hundred eligible experiences?
2. How does a new experience with no bookings ever get shown?
3. NDCG rises offline, but bookings do not move in the A/B test. What do you check?
4. Both arms of the test compete for the same seats. How does this bias the result?
5. Clicks rise and bookings stay flat. Do you launch?
6. How do you stop one host or one category from filling the page?
7. What changes when the business asks you to rank by revenue?
8. What happens when the ranking service is down?

## Assumptions

- **Query:** The guest gives a place, dates and a party size. Free text is optional. The prompt does not say this.
- **Retrieval:** It is in scope, because the card carries a two-tower tag. The main design filters by place and availability, and the two-tower model serves broad searches.
- **Ranked item:** The system ranks experiences, not single sessions. Each result shows its best eligible session.
- **Goal:** The main goal is bookings that guests complete and like. Revenue is reported and does not drive the first version.
- **Attribution:** A booking counts for the guest's last search that showed the experience within the previous 7 days.
- **Volume:** Guests make 40,000 experience bookings a day.
- **Test traffic:** About 25 million different guests search in two weeks, and 2% of them book an experience in that time.
- **Randomization:** The team may randomize a small part of the order on 1% of traffic, and it may give new experiences a few slots.
- **Personal data:** The system may use the guest's trip dates, destination and past activity on the site, with consent. It uses no protected traits.
