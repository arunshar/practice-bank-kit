# p155: Search and ranking for an app store

**Kind:** ml-system-design | **Topic:** ML system design | **Roles:** MLE | **Level:** not stated | **Round:** onsite in the report, and the source tags the question for both the phone screen and the onsite system design round | **Difficulty:** untagged | **Frequency:** single report | **Reported month:** Apr 2026 (last asked 8 Apr 2026) | **Mentions:** 1

**Source:** a reported Apple interview (Apr 2026). Parts of the answer are reused from the LinkedIn bank (l071), which ranks people for a typed query.

## Problem

Design the search feature of the App Store. People type a few words, and the system returns a ranked list of apps.

The order must serve two goals at once:

1. **Relevance:** The apps fit what the user asked for.
2. **Business results:** The apps get downloaded, people keep using them after the download, and they bring in revenue.

The system needs these functions:

1. It returns a ranked list with about 20 apps per page for a text query.
2. It serves two kinds of query. A brand query such as "instagram" has one right answer. An open query such as "meditation app" or "photo editor" has many good ones.
3. It uses personal signals when they help, as for open queries or returning users. It leaves them out when they hurt, as for brand names.
4. Editors can feature an app, and policy teams can hide one, without training a model again.
5. A new app can be found within hours of its launch.

**What the interviewer pressed on:** The report names five subjects.

- how you frame the task as a machine learning system
- how finding candidates and ordering them work together
- which signals become inputs of the model
- how the model is trained and how you measure its quality
- how you run it in production

## Examples

The queries come from the source. The expected behavior for each one was written for this bank.

| Query | Expected behavior |
|---|---|
| "instagram" | The Instagram app is first for every user, whatever they installed before. |
| "tiktok" | One right answer. An app that only mentions the name in its description ranks below it. |
| "best running app" | Several good running apps. A user who has installed fitness apps may see a different order. |
| "meditation app" | Apps about mindfulness or sleep can appear even when they never use the word "meditation". |
| A query that fits an app launched this morning | The new app can appear the same day. |

## Constraints

The source gives these planning figures:

| Item | Figure |
|---|---|
| Apps in the catalog | about 2 million |
| Languages and regions (locales) | about 40 |
| Queries per day | about 1 billion, from hundreds of millions of daily users |
| Average load | about 12,000 queries per second |
| Peak load | about 50,000 queries per second |
| Response time | under about 300 ms at p99, end to end |
| Availability | 99.95% or better |

- **Privacy:** Apple limits which user signals may be used. Signals that stay on the phone, or that describe a group of users, are preferred over raw personal logs.
- **Fairness:** Small and new developers must not be held back by the design itself.
- **Hostile input:** Some developers try to trick the ranking with stuffed keywords, fake reviews or paid installs.
- **Skewed traffic:** A few queries make up much of the traffic, but rare queries also shape how much users trust the search.

## Variants

The source describes no variant.

## Follow-ups

The source gives subjects and no exact follow-up list. These practice questions were written for this bank from those subjects.

1. Why not score all 2 million apps with one good model?
2. Would you choose keyword search or embedding search?
3. Clicks rise in an experiment, but 30-day retention falls. Do you launch?
4. An app launched today has no history. How does anyone see it in the results?
5. How do you test a new ranker on logs that the old ranker produced?
6. Offline scores improve, but the online test is flat. What do you check?
7. How do you decide that a query is a brand query, and what if you are wrong?
8. How do you personalize without sending a user's history to the server?
9. A developer buys 50,000 fake installs. What happens to the ranking?
10. The ranking service is down during a product launch. What does the user see?
11. What changes for Japanese or Arabic?

## Assumptions

The source leaves these points open. Each choice was made for this bank, and nothing here describes Apple's real system.

1. **Documents:** An app has text in 5 locales on average, so the index holds 10 million documents.
2. **Repeated queries:** A shared cache answers 30% of requests. The source gives the same order of size, with 1% of queries making up about 30% of traffic.
3. **Brand queries:** 30% of the requests that miss the cache are brand queries.
4. **Outcome data:** The store sees taps and installs. Later use of an app is known only for people who agreed to share analytics.
5. **Installing without a tap:** A user can install from the result list without opening the app's page.
6. **Revenue:** Revenue may decide between apps of similar relevance. It may not lift an irrelevant app.
7. **Ads:** Paid results are a separate system and are out of scope.
8. **Other parts left out:** Typing suggestions, spelling correction in depth and the app's own page are out of scope.
9. **Round length:** The source gives no length, so the plan in the answer assumes 45 minutes.
