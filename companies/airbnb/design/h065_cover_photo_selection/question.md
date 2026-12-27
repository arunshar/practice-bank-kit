# h065: Choose the cover photo that improves booking

- **Kind:** ml-system-design
- **Topic:** ML system design
- **Roles:** MLE
- **Level:** The report gives no level.
- **Round:** A 60 minute design discussion. The report does not name the stage.
- **Reported month:** The report shows no month.
- **Difficulty:** The report gives no tag.
- **Mentions:** 1. The trends report says that MLE design questions have moved away from this prompt toward home search ranking and retrieval-augmented generation.
- **Source:** a reported Airbnb interview (month not shown)
- **Record status:** Only a short summary was visible. The task and the tags come from the source, and this bank wrote the rest as practice.
- **Related entries:** h061 covers home search ranking, h063 covers ranking for experiences, and h064 covers listing lifetime value.

## Problem

A listing has many photos, and one of them appears as its cover on the search card. Design a machine learning system that picks the cover for each listing. The goal is to raise both the click-through rate and the number of bookings.

The prompt is open on purpose, and you are expected to set the framing yourself. A complete answer covers these areas:

1. **Framing:** State what the system decides, for whom, and which outcome it optimizes.
2. **Data and labels:** Explain what you learn from when each listing has mostly shown a single cover.
3. **Features and model:** Choose the signals, a baseline and a model that ranks the photos of one listing.
4. **Evaluation:** Explain the offline check and the A/B test.
5. **Serving and learning loop:** Explain how the chosen cover reaches the search page and how the system keeps learning.

## Examples

The source gives no example. These cases were written for this bank, and all rates in them are invented.

| Situation | Expected behavior |
|---|---|
| Photo A gets a 5.0% click rate, and 0.25% of its clicks become bookings. Photo B gets 6.0% and 0.19%. | A wins, because it gives 1.25 bookings per 10,000 impressions and B gives 1.14. |
| A listing is new and has 12 photos with no impressions. | The system uses photo content, or it keeps the host's choice when it is unsure. |
| The most attractive photo shows a beach that is a 20 minute drive away. | The photo is not eligible as a cover, because it does not show the home. |
| The host has locked a cover. | The system never replaces it. |
| The cover service times out. | The card shows the host's own cover. |

## Constraints

- The source gives no traffic, latency or catalog size. State your own numbers before you design.
- The source names two goals, click-through and booking. Say what happens when they disagree.
- The source tags are ranking, A/B testing and evaluation, so expect depth there. Two more tags were hidden on the page.
- The round lasts 60 minutes.

## Variants

The source reports no variant. These two were written for this bank:

- **Per-viewer cover:** Different guests can see different covers of the same listing.
- **Whole gallery order:** The system orders the first five photos of the listing page, and the cover is only the first slot.

## Follow-ups

The source reports no follow-up. These were written for this bank as practice:

1. Clicks rise by 3% in the test, and bookings stay flat. Do you launch?
2. Why can you not train on the logged click rate of each current cover?
3. How long would a separate A/B test for one listing take?
4. A listing gains bookings after its cover changes. How do you know that the marketplace gained, and not only that listing?
5. How do you handle a new listing or a newly uploaded photo?
6. When is a per-viewer cover worth its cost?
7. How do hosts keep control, and what do you tell them?
8. The search ranker uses the listing's past click rate as a feature. What goes wrong?
9. How do you stop the model from choosing misleading photos?
10. Would you generate or edit photos with a generative model?

## Assumptions

Every number is a choice made for this bank. None comes from the source or describes Airbnb's real traffic.

1. **Decision:** The first version picks one cover per listing for all guests. A per-viewer cover is a later step.
2. **Host control:** The host's own first photo is the default. A host can lock a cover or turn the feature off at any time.
3. **Surface:** The decision covers the search results card. The listing page keeps the host's gallery order.
4. **Catalog:** There are 8 million active listings with 25 photos each, and 2% of photos are new or changed each day.
5. **Traffic:** Guests run 50 million searches a day and see 18 cards per search. Peak traffic is 3 times the average.
6. **Rates:** The click rate per impression is 5%, and 0.25% of clicks lead to a booking.
7. **Guests:** About 40 million different guests search in a 14 day period.
8. **Goal metric:** The primary metric is bookings per guest that are not cancelled early. Click-through is a secondary metric.
9. **Conflict rule:** When clicks and bookings disagree, bookings decide.
10. **Attribution:** A booking counts for a cover when the guest saw that cover in the 7 days before booking.
11. **Exploration:** The product allows 5% of guests to see randomized covers from a safe shortlist.
12. **Freshness:** A new photo can become a candidate within a day. A host lock or a photo deletion takes effect within one minute.
13. **Latency:** The cover lookup adds at most 5 ms at p99 to search.
14. **Out of scope:** Photo upload, image resizing and the search ranker itself already exist.
