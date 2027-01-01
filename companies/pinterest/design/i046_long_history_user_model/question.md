# i046: Design a user model for histories of up to 160,000 events

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Ads machine learning engineer | **Level:** E4 | **Round:** an extra ML design round, added one week after the onsite | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Pinterest interview (Jul 2026). The round repeated the theme of the first ML design round (i044, embeddings for users and Pins) and put the weight on very long histories. The candidate did not pass and suspected the design answers, so treat depth here as the deciding signal.

## Problem

Pinterest logs what each person does on the product. The log holds impressions, clicks, saves, searches, hides, purchases or other conversions, and further actions. One person's log can grow to 160,000 events.

Design a model that turns such a history into a representation of the user, together with a matching representation of Pins. A recommendation or ads system must be able to use the result. The ordinary embedding question lets you keep a short recent list. Here the interviewer wants to know what you do with the whole history.

The interviewer expects you to cover eight areas:

1. **History handling:** Say what you store, what you cut, what you sample and what you compress.
2. **Interest horizons:** Decide whether short-term and long-term interests get separate treatment, and explain how.
3. **Encoder:** Describe the user tower or the sequence encoder.
4. **Cost:** Keep the cost of training, and the latency and cost of online serving, under control.
5. **Old interests:** Keep long-term interests alive when recent events outnumber them.
6. **Event meaning:** Account for the type of each event, the time between events and the strength of each action.
7. **Proof:** Show whether modeling the long history improves results at all.
8. **Integration:** Connect the model to retrieval or ranking in an ads or recommendation system.

## Examples

The source gives no sample input or output. It gives these figures as data:

| Item | Value |
|---|---|
| Longest history of one user | 160,000 events |
| Event types named | impression, click, save, search, hide, purchase or conversion, and others |
| History lengths to compare offline | 100, 1,000, 10,000, and 160,000 after compression |

This small case was made for the bank. Compare the two weight columns before you choose how to age old events.

| Interest | Events | Mean age | Action weight | Weight with a 30-day half-life | Weight with a 365-day half-life |
|---|---|---|---|---|---|
| Woodworking | 40 saves | 365 days | 5 | 200 x 2^(-365/30) = 0.04 | 200 x 2^(-1) = 100 |
| Birthday cakes | 30 clicks | 3 days | 1 | 30 x 2^(-0.1) = 28 | 30 x 2^(-3/365) = 29.8 |

Ask yourself which interest each setting ranks first, and what that means for the design.

## Constraints

- **History length:** The design must accept 160,000 events for one user.
- **Online cost:** The work for one request must stay bounded. It must not grow with the length of the history.
- **Training cost:** Training must stay affordable, and heavy users must not dominate it.
- **Long-term interests:** They must survive a burst of recent activity.
- **Not given:** The source states no latency limit, storage budget, traffic, catalog size or number of users. Ask for them, or state your own.

## Variants

- **Variant A, embeddings only:** Produce user and Pin vectors that several teams can reuse. The shorter question i044 is this variant without the pressure on length.
- **Variant B, ranking model:** Use the history inside a ranking model, where the candidate Pin or ad can choose which parts of the history matter.
- **Variant C, ads:** Use the model for ads retrieval and ranking. Calibration, delayed conversions and privacy limits then matter more.

## Follow-ups

The eight areas in the Problem section are the reported discussion points. The source lists no separate follow-ups. These extra questions were written for this bank:

1. Why does linear or sparse attention over all 160,000 events not solve the whole problem?
2. How do you prove that a gain comes from the old events and not from the larger model?
3. A user hides a topic. How fast does the model react, and how does the old memory change?
4. A user asks for deletion of part of the history. What happens to the compressed memory?
5. The Pin encoder gets a new version. What happens to the vectors that you already stored?
6. How do you treat a user with 20 events and a user with 160,000 events in one model?
7. When would you let the candidate search the raw history, and what does that cost?
8. How would you replace the hand-made clusters with a learned memory?
9. How does the system itself bias the history that it learns from?
10. You must cut the serving cost in half. What do you remove first?

## Assumptions

The source leaves all of these points open. Each choice below is ours.

1. **Product:** The first customer is ads on the home feed (Variant C). The same representation also serves organic Pins.
2. **Users:** 500 million profiles have a history, and 200 million people are active each day.
3. **Requests:** An active user makes 10 requests per day. Peak load is 3 times the average.
4. **Events:** An active user creates 80 events per day, with 72 impressions and 8 actions.
5. **Retention:** The log keeps two years, or 730 days. A user reaches 160,000 events at about 219 events per day.
6. **Mix of the 160,000 events:** 144,000 are impressions with no action. The other 16,000 are 12,000 clicks, 3,000 saves, 600 searches, 300 hides and 100 conversions.
7. **Latency:** The ads request has 200 ms at p95. The user model may use 30 ms of it, and the scoring of candidates has its own budget.
8. **Freshness:** A new action changes the next request within 5 seconds. A hide takes effect on the next request.
9. **Candidates:** Ranking scores 500 ads per request after retrieval and an early ranking step.
10. **Pin encoder:** A Pin tower like the one in i044 exists. Here its embedding has 64 dimensions, while i044 uses 256. It is stored as int8, which takes 64 bytes.
11. **Conversions:** Conversion data from outside the product is used only where the user's choices and the law allow it.
12. **Round length:** The plan fits 45 minutes and can stretch to 60, because reports of Pinterest rounds mention both.
