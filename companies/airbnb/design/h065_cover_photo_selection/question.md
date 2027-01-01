# h065: Choose the cover photo that improves booking

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** untagged
- **Round:** onsite system design, 60 minutes
- **Reported:** Apr 2026 (last asked 17 Apr 2026), with a related report from Mar 2026
- **Difficulty:** medium
- **Frequency:** single report
- **Mentions:** 1. Recent reports say that MLE design questions have moved away from this prompt toward home search ranking and retrieval-augmented generation.
- **Source:** a reported Airbnb interview (Apr 2026). The requirements in the Problem section and the first follow-up come from the source. The traffic numbers, the examples and the other follow-ups were written for this bank.
- **Related entries:** h061 covers home search ranking, h063 covers ranking for experiences, and h064 covers listing lifetime value.

## Problem

A listing has many photos, and one of them appears as its cover on the search results page. Design a machine learning system that picks the cover for each listing. The prompt is open on purpose, and you are expected to set the framing yourself.

**What the source requires:**

- The system covers each listing that has at least 5 photos.
- The main goal is click-through from the search page to the listing page. Booking conversion is the second goal.
- Scoring in batches is acceptable, with a new run every day or every week.
- Latency at serving time does not matter much, because the chosen cover is stored in the listing record.

**A complete answer covers these areas:**

1. **Framing:** State what the system decides, for whom, and which outcome it optimizes.
2. **Data and labels:** Explain what you learn from when each listing has mostly shown a single cover. The source calls this the hardest part.
3. **Features and model:** Choose the signals, a baseline and a model that ranks the photos of one listing.
4. **Evaluation:** Explain the offline check, and the A/B test with its primary and guard metrics.
5. **Serving and learning loop:** Explain how the chosen cover reaches the search page and how the system keeps learning.
6. **Cold start and failures:** Say what a new listing shows, and name the ways in which the model can go wrong.

## Examples

The source gives no example. These cases were written for this bank, and all rates in them are invented.

| Situation | Expected behavior |
|---|---|
| Photo A gets a 5.0% click rate, and 0.25% of its clicks become bookings. Photo B gets 6.0% and 0.19%. | A wins, because it gives 1.25 bookings per 10,000 impressions and B gives 1.14. |
| A listing is new and has 12 photos with no impressions. | It keeps the first uploaded photo until the model is confident. |
| A listing has 4 photos. | It is out of scope, so it keeps the first photo. |
| The most attractive photo shows a beach that is a 20 minute drive away. | The photo is not eligible as a cover, because it does not show the home. |
| The host has locked a cover. | The system never replaces it. |
| The lookup for a guest in an experiment times out. | The card shows the cover stored in the listing record. |

## Constraints

- The source gives no traffic and no catalog size. State your own numbers before you design.
- The source names two goals in a fixed order, clicks first and bookings second. Say what happens when they disagree.
- The source tags are ML system design, ranking, A/B testing, evaluation and vision-language models, so expect depth there.
- The round lasts 60 minutes.

## Variants

The source reports no variant. These two were written for this bank:

- **Per-viewer cover:** Different guests can see different covers of the same listing.
- **Whole gallery order:** The system orders the first five photos of the listing page, and the cover is only the first slot.

## Follow-ups

The source tells candidates to be ready for the first one. The others were written for this bank as practice:

1. What do you do when there is no clickstream data at all?
2. Clicks rise by 3% in the test, and bookings stay flat. Do you launch?
3. Why can you not train on the logged click rate of each current cover?
4. How long would a separate A/B test for one listing take?
5. A listing gains bookings after its cover changes. How do you know that the marketplace gained, and not only that listing?
6. How do you handle a new listing or a newly uploaded photo?
7. When is a per-viewer cover worth its cost?
8. How do hosts keep control, and what do you tell them?
9. The search ranker uses the listing's past click rate as a feature. What goes wrong?
10. How do you stop the model from choosing misleading photos?
11. Would you generate or edit photos with a generative model?

## Assumptions

Every number except the 5 photo minimum is a choice made for this bank. None of them describes Airbnb's real traffic.

1. **Decision:** The first version picks one cover per listing for all guests. A per-viewer cover is a later step.
2. **Host control:** The first uploaded photo is the default, and the host can reorder the photos. A host can lock a cover or turn the feature off at any time.
3. **Surface:** The decision covers the search results card. The listing page keeps the host's gallery order.
4. **Catalog:** There are 8 million active listings with 25 photos on average, and all counts below treat them as eligible. A listing with fewer than 5 photos keeps its first photo. Each day 2% of photos are new or changed.
5. **Traffic:** Guests run 50 million searches a day and see 18 cards per search. Peak traffic is 3 times the average.
6. **Rates:** The click rate per impression is 5%, and 0.25% of clicks lead to a booking.
7. **Guests:** About 40 million different guests search in a 14 day period.
8. **Goal metrics:** The reported order is click-through first and bookings second. The answer trains mostly on clicks and proposes that bookings decide a launch. It also gives the rule for an interviewer who keeps the reported order.
9. **Conflict rule:** When clicks rise and bookings fall, the cover change is not launched.
10. **Attribution:** A booking counts for a cover when the guest saw that cover in the 7 days before booking.
11. **Exploration:** The product allows 5% of guests to see randomized covers from a safe shortlist.
12. **Freshness:** A new photo can become a candidate within a day. A host lock or a photo deletion takes effect within one minute.
13. **Latency:** The chosen cover sits in the listing record, so it adds no call to search. Only guests in an experiment need a second lookup, which may add at most 5 ms at p99.
14. **Out of scope:** Photo upload, image resizing and the search ranker itself already exist.
