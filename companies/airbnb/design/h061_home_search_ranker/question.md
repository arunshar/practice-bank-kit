# h061: Design a ranker for home search results with no text query

**Metadata:** kind ml-system-design | topic ML system design | roles MLE | level G8 | round onsite, first of two practical ML design rounds | reported month Sep 2026 | mentions 1 | difficulty untagged | frequency untagged

**Source:** a reported Airbnb interview (Sep 2026). The structure of the answer started from the LinkedIn bank entry l071, which ranks results for a typed query. The content was rewritten for home listings with no typed query.

**Related entries:** h063 covers ranking for experiences search, and h062 covers the support policy assistant from the second practical round of the same loop.

## Problem

A guest opens the Airbnb home page and sees a page of homes. The guest has typed nothing. Earlier filters for inventory, eligibility and policy have already produced the candidate listings. Design the machine learning system that decides the order of those listings. The order must be good for the guest and good for the business.

Your design must cover six areas:

1. **Objective:** Say what the ranker optimizes. Clicks, saves, bookings, cancellations and long-term satisfaction can disagree, so explain how you balance them.
2. **Data and labels:** Say which impression, click, booking and post-booking events you log, and how they become training examples. Deal with position bias, selection bias, late outcomes and cold start.
3. **Features:** Name the features for the user, the listing, the context and the user-listing pair, given that no query text exists.
4. **Model:** Choose a ranking model and decide which stages you need, such as pre-ranking, ranking and re-ranking. Show that the design meets its latency and throughput needs.
5. **Evaluation:** Choose offline metrics, design the A/B test, and set guardrail metrics.
6. **Launch and monitoring:** Explain how you release the model, how you watch for drift in data, features and the model, and how you find the cause of a quality drop.

You may make assumptions, but say how each one changes the design.

## Examples

The source gives no worked example. The interviewer showed a picture of a home search results page and asked for a ranker for the listings on it. The cases below were written for this bank.

| Situation | Expected behavior |
|---|---|
| A returning guest opened four beach homes in one town yesterday. | Similar homes in and near that town rank high, and a few other options still appear. |
| A first-time visitor has no history. | The page shows well-reviewed homes that suit the visitor's rough location, the season and the locale. |
| Listing A gets more bookings than listing B, but guests or hosts cancel A far more often. | B can rank above A. |
| One host owns 12 near-identical flats among the candidates. | The first page shows only a few of them. |
| A listing went live this morning and has no reviews. | It has a fair chance to be shown, but only above a quality floor. |
| The main model times out. | The page still shows a sensible order from a simpler ranker. |

## Constraints

- There is no text query.
- The candidates are given and are already eligible, so this system owns only their order.
- The source gives no traffic, latency or catalog numbers. State your own before you size the design.
- The report does not give the length of this round. Other Airbnb design rounds are usually 60 minutes.

## Variants

- **Short form:** The interviewer's version is about one line plus a picture of the page. The six areas in the Problem section come from a detailed card on the source page, and they are not confirmed as the interviewer's words.
- **Experiences ranking:** h063 is a separate question about ranking experiences. It is not a second version of this one.
- **Other variants:** The source reports none.

## Follow-ups

The candidate reported these three questions:

1. How do you define a session?
2. How do you build embedding features for users and listings?
3. Do embedding features work with a tree model?

A reader raised this one, and the page shows no answer:

4. If there is no query, what triggers the ranking?

The next questions were written for this bank as practice:

5. Clicks and saves rise by 3% in the test, but bookings stay flat. Do you launch?
6. Offline NDCG improves, but the online test shows no gain. What do you check?
7. Both test arms compete for the same homes. How does that affect your A/B test?
8. Bookings per visitor fell by 5% this week. How do you find the cause?
9. When do you replace the tree model with a neural model?
10. Should the ranker optimize revenue?

## Assumptions

Every number here is a choice made for this bank. None comes from the source or describes Airbnb's real traffic.

1. **Trigger:** The page load triggers the ranking. A changed filter, a refresh or a return to the page triggers it again.
2. **Known context:** The request carries locale, device, rough location and time. Dates, guest count and a map area may be present from filters or an earlier visit, and each can be missing.
3. **Meaning of "query":** The structured fields above act as the query. Query features are therefore still possible without text.
4. **Traffic:** The page loads 50 million times a day in 25 million sessions. Peak traffic is 3 times the average.
5. **Catalog:** There are 8 million active listings. The candidate step sends up to 2,000 for each request.
6. **Page:** One page shows 20 listings.
7. **Latency:** Ranking gets 100 ms at p95, measured inside the ranking service.
8. **Bookings:** About 0.4% of sessions lead to a booking that is credited to this page, which is 100,000 a day.
9. **Goal:** The main goal is a completed stay without a serious problem. A booked stay counts the same at every price in the first version.
10. **Attribution:** A booking is credited to a page when the guest opened the listing from that page and booked it within 7 days.
11. **Session:** A session ends after 30 minutes without activity. A longer unit, the trip journey, joins sessions about the same trip.
12. **Exploration:** The product allows small random order changes on 1% of traffic, and one exploration slot on each page.
13. **Availability:** The earlier filters check availability. The ranker rechecks it just before the response, because homes sell out.
14. **First model:** Training data is limited and feedback is sparse at first, as the candidate also assumed. More data arrives after launch.
15. **Out of scope:** Candidate generation, price setting, ads and the booking flow are left out. I still measure whether good listings are missing from the candidates.
