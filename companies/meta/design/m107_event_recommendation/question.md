# m107: Event recommendation system

**Metadata:** kind ml-system-design | topic ML system design | roles MLE | level target E6 in one report | round first of two onsite design rounds, 45 minutes | reported months May 2026 and Jun 2026 | mentions 2 | difficulty medium (bank estimate)

**Source:** a reported Meta interview (May 2026, with a second mention in Jun 2026). The Jun 2026 mention gives only a title and the keywords recommendation, events and ranking. The detail below comes from the May 2026 report and the topic list that accompanies it.

## Problem

Design a system that recommends events to people. An event is something a person attends at a set time, such as a concert, a class or a local meetup. Your design should run from the logged data through the models to the service that answers live requests.

The topic list asks you to cover these areas:

1. **Goals and metrics:** Choose what to improve among clicks, conversions, attendance and gross merchandise value (ticket sales). Name offline metrics, online metrics, latency and coverage.
2. **Data and features:** Use the user profile, recent and long-term behavior, and preferences for place and time. Use event metadata with text and image embeddings. Use the logs of impressions, clicks, signups and cancellations.
3. **Retrieval:** Combine several candidate sources, for example collaborative filtering, embedding similarity, nearby events, trending events and followed organizers. Explain how you remove duplicates, set quotas and blend the sources.
4. **Ranking:** Pick a model family, such as a two-tower model, a deep network, a transformer over the user's history, or boosted trees with logistic regression. Explain its inputs, training samples, loss and calibration.
5. **Re-ranking and rules:** Handle diversity, novelty, events that are over, distance limits, abuse and how often a person sees the same event.
6. **Training and release:** Describe the pipelines, consistency between training and serving, versioning and A/B tests.
7. **Online architecture:** Describe the feature store, approximate nearest neighbor (ANN) search, caches, the latency budget and the fallbacks.
8. **Cold start:** Handle new users and new events.
9. **Privacy and compliance:** Say what data you may use and how you protect it.

You must also say what you would cover first in 45 minutes and which assumptions you would confirm with the interviewer.

## Examples

The source shows no examples. This request was written for practice, and it shows the behavior that a correct design must have.

**Context:** A user opens the Events tab in Minneapolis on Friday at 17:00. She usually travels up to 15 km, attends concerts, and follows one organizer.

| Event | Starts | Distance | Other facts | Expected treatment |
|---|---|---|---|---|
| A: indie concert | Fri 20:00 | 6 km | Two friends are going, and she can see their replies | Eligible, and it should rank high |
| B: jazz concert | Fri 16:00 | 3 km | It is a two-hour show that already started | Removed by the time rule |
| C: book club | Sat 10:00 | 4 km | Created 20 minutes ago, with no interactions | Eligible through content features or an exploration slot |
| D: indie concert | Fri 20:00 | 6 km | A second listing of event A | Merged with A |
| E: food festival | Sat 12:00 | 9 km | Canceled by the organizer one minute ago | Removed, even if a cached list holds it |
| F: online talk | Tue 18:00 | none | Hosted by the organizer she follows | Eligible, because distance does not apply |
| G: private party | Sat 19:00 | 2 km | She is not invited | Never retrieved, shown or used in an explanation |

## Constraints

The report gives one constraint, which is the 45-minute round. It gives no traffic, catalog size or latency target. The report adds that a late start or introductions can leave about 30 minutes of useful time.

Ask for these values, or state your own:

- the number of daily users and the number of live events
- the surface, such as an Events tab, a feed unit or a notification
- the latency target and the number of events per page
- whether events are free, ticketed or both
- which attendance signals exist and what consent covers them

## Variants

The source reports no variants. These changes were written for this bank:

- **Notification surface:** The system sends at most a few events per week, so precision and timing matter more than breadth.
- **Ticketed marketplace:** Revenue enters the objective, so the calibration of the purchase probability matters more.
- **Online events only:** Distance disappears, the eligible set becomes global, and ANN search becomes necessary.
- **Group recommendation:** The system suggests one event to several friends at once.

## Follow-ups

**Reported:** The interviewer asked very detailed questions, and they reached how to implement the model architecture. The report does not list the individual questions.

**Likely probes, written for this bank:**

1. Draw the ranking model with tensor shapes. What runs once per request, and what runs once per candidate?
2. Why not use an embedding for each event id?
3. Attendance is known only after the event ends. How do you train on it?
4. What are the negatives for retrieval, and what goes wrong with random ones?
5. Do you need ANN search here at all?
6. How do you keep canceled and expired events out of the results?
7. How do you stop popular events from taking all the impressions?
8. Why can a normal A/B test give the wrong answer for events?
9. How do you use friends' plans without leaking them?
10. Your offline metric rose and online attendance did not. What do you check?

## Assumptions

The source leaves these points open. The answer uses the choices below, and every number is a planning assumption and does not describe Meta.

1. **Surface:** The system fills an Events tab with 20 events per page.
2. **Scale:** There are 50 million daily users of the surface, 4 requests per user per day, and 500 million accounts with stored features.
3. **Catalog:** Organizers create 1 million public events per day, and an event stays live for 10 days on average.
4. **Latency:** The ranked list returns within 200 ms at the 99th percentile.
5. **Goal:** The main goal is attended events per user. Signups that are not canceled act as the faster proxy, because attendance arrives late and is only partly observed.
6. **Gross merchandise value:** Paid tickets are a small share, so revenue is a secondary term in the value formula.
7. **Attendance signal:** It comes from ticket scans, check-ins and post-event answers. Location history is used only with explicit consent.
8. **Time validity:** An event stays eligible until it starts. Festivals and exhibitions with open entry stay eligible until entry closes.
9. **Private events:** They never enter this system. Invitations are a separate product.
10. **AI use:** Prepare to design without an assistant. The report says that the round was labeled AI-enabled, but the interviewer did not turn the tool on.
11. **Reported months:** The two mentions may overlap, because the listing that counts two mentions also cites a May 2026 report.
