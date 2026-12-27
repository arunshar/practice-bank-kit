# i044: ML design: embeddings for users and Pins

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** Ads machine learning engineer | **Level:** E4 | **Round:** onsite, first of two ML design rounds | **Reported:** Jul 2026 | **Mentions:** 1 | **Difficulty:** not tagged

**Source:** a reported Pinterest interview (Jul 2026). The candidate's own account gives the prompt in one sentence. The longer list of discussion points comes from a write-up attached to that report, so the interviewer may give you only the short form.

## Problem

Pinterest holds a very large record of what people did in the past. Design a model that turns this record into two kinds of vectors. One vector describes a user, and the other describes a Pin.

Other systems must be able to use the vectors. A recommendation or ads system should use them in three ways:

1. **Retrieval:** Find a few hundred or a few thousand good Pins for a user out of the full collection.
2. **Early ranking:** Score those candidates cheaply before a heavier model sees them.
3. **Features:** Feed the vectors into other models as inputs.

The interviewer expects you to cover eight areas:

1. **Raw data:** Say which logs and behavior signals you use.
2. **Examples and labels:** Say how you turn the logs into training rows, and what counts as positive or negative.
3. **Architecture:** Choose a model that produces both vectors, and defend it.
4. **Behavior sequences:** Say how the model reads the ordered history of one user.
5. **Cold start:** Handle a new user, a new Pin, and an old Pin that few people have touched.
6. **Evaluation:** Measure the vectors offline, and then with an online A/B test.
7. **Serving:** Deliver the vectors to live recommendation or ads traffic.
8. **Monitoring:** Watch the quality of the vectors, the freshness of the data, and the live results.

## Examples

The source gives no worked example and no numbers. It names these kinds of events in the logs: impressions, clicks, saves, hides, searches, dwell time, and purchases or other conversions.

The rows below were invented for this bank, so that you can talk through a concrete case:

| User | Time | Surface | Action | Pin or query | Dwell |
|---|---|---|---|---|---|
| u1 | day 1, 09:00 | search | search | "small balcony garden" | none |
| u1 | day 1, 09:01 | search | save | p10 (balcony herb planter) | 25 s |
| u1 | day 9, 20:00 | home feed | impression only | p77 (sports car) | 0 s |
| u1 | day 9, 20:01 | home feed | click | p31 (folding balcony table, an ad) | 48 s |
| u1 | day 9, 20:02 | home feed | hide | p55 (weight loss ad) | 1 s |
| u1 | day 10, 08:00 | merchant site | purchase | p31 | none |

Use the rows to answer three questions. Which training rows do they produce? What did the model know about u1 at the moment of each row? What is the user vector on day 11?

## Constraints

- The history is large. The source gives no user count, Pin count, traffic or latency target.
- The same vectors must serve organic recommendations or ads, or both.
- The vectors must work for retrieval, so scoring one user against the whole collection must be cheap.
- New users, new Pins and rare Pins must all get usable vectors.
- The reports list onsite rounds of 45 to 60 minutes. Plan for 45.

## Variants

1. **Long histories:** A trend summary lists this question under a title that stresses users with long histories. The same candidate had an extra design round one week later. That round repeated this problem with a history of up to 160,000 events. The full version is i046, and the answer here gives only the short form.
2. **Ads version:** The role was in Ads, so the interviewer may ask only about ad Pins. Budgets, targeting rules, bids and late conversions then enter the design. Ranking of ads younger than seven days is a separate question, i045.

## Follow-ups

The eight discussion points above are the reported probes. The source names no others.

These extra probes were written for this bank, and nobody reported them:

1. Why do you not use skipped impressions as your only negatives?
2. What goes wrong with in-batch negatives, and how do you correct it?
3. You retrain the model. Why can you not deploy the new user tower by itself?
4. Your offline recall went up by 10 percent and the A/B test is flat. What do you check?
5. A user plans a wedding and also follows motorcycles. Does one vector work?
6. How do you use the dot product in ads early ranking, where the bid matters?
7. How would you handle a user with 160,000 events?
8. A user deletes part of the history. What must change, and how fast?
9. Which part would you build first if you had one quarter?
10. How do you know that the Pin ID embedding helps?

## Assumptions

- **Surface:** The first consumer is home feed retrieval. Ads retrieval and early ranking follow, and later rankers read the vectors as features.
- **Users:** There are 600 million monthly users and 200 million daily users. This is a round number for planning, and it is not a company figure.
- **Pins:** The system stores 5 billion Pins. Quality, policy and freshness rules leave 300 million Pins in the organic index and 10 million in the ads index.
- **Traffic:** A daily user sees 100 Pins and makes 10 feed requests per day. The peak is 3 times the average for requests and 2.5 times for events.
- **Positive rate:** About 3 percent of impressions lead to a click, a save, a long dwell or a conversion.
- **Latency:** Retrieval, from request to candidate list, takes at most 60 ms at the 99th percentile.
- **Freshness:** A strong action changes the user vector within 1 minute. A new Pin can be retrieved within 10 minutes of upload.
- **Vector size:** Both vectors have 256 dimensions and unit length, and they are stored as 8-bit integers for serving.
- **History length:** The model reads the last 100 meaningful events. Longer histories belong to i046.
- **Content encoders:** Trained image and text encoders already exist. This design uses their outputs and does not train them from zero.
- **Conversions:** An attribution service decides which ad gets credit, with a 7-day window. Late conversions arrive as corrections.
- **Goal:** The vectors predict useful actions over the coming days. Clicks alone are not the goal.
- **Privacy:** Users can delete history and opt out of ad personalization. The design must honor both.
