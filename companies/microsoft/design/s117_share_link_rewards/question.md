# s117: Product pages with tracked share links and click rewards

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite system design | **Reported month:** Oct 2026, for an interview held between Jul and Sep 2026 | **Mentions:** 1 | **Frequency:** one report between May and Nov 2026 | **Difficulty:** untagged

**Source:** a reported Microsoft interview (Oct 2026). A reply there says that the round was plain system design with no AI coding. Another reply from Nov 2026 says that its author got the same question, and it guesses that the round belonged to a security hiring event. Neither reply is confirmed.

## Problem

Companies want to show their products on public pages and spread those pages through links on social sites such as Facebook. Design the platform that hosts the pages, makes the links, counts the visits and gives prizes to some visitors.

The platform has four jobs:

1. **Product pages:** A company creates and edits a page for each product. The page holds at least a name, a text description and images, and anyone can open it.
2. **Share links:** A company makes unique links to a product page and pastes them on outside sites. Opening a link redirects to the product page or shows it directly. Each visit is recorded, so the company can tell the traffic of one link from another.
3. **Rewards:** The platform counts valid visits that come from share links. It gives a prize to chosen visitors, such as every 100th or every 1000th eligible visitor. The prizes should encourage people to keep sharing.
4. **Reports:** A company sees the reach, clicks, engagement and results of its links, split by link or by channel.

The interviewer added one fact during the round: visitors are anonymous and never log in. The design must therefore explain how it removes duplicate visitors, how it picks a winner, and how an anonymous winner claims the prize.

The answer should cover the APIs, the data model, link creation and lookup, click collection and counting, prize allocation, abuse protection, report queries, scaling and failure handling.

## Examples

The source gives one example:

```text
Company A creates the short link /s/xYz12 for product P.
A visitor who is not logged in opens the link and lands on the page of P.
The visit is recorded.
If this is eligible unique visitor number 100 under the rule, a pending reward is created for the visitor.
Company A can later see visits, unique visitors and reward numbers for the link.
```

The next case was made up for practice. The rule is one prize for every 3rd eligible visitor, and all visits belong to one campaign.

| Order | Visitor | Link | What happened | Counted number | Result |
|---|---|---|---|---|---|
| 1 | A | facebook | first visit | 1 | no prize |
| 2 | A | facebook | page refresh | none | duplicate |
| 3 | preview crawler | facebook | fetches the page title and image | none | not eligible |
| 4 | B | x | first visit | 2 | no prize |
| 5 | A | x | same person, other link | none | duplicate in this campaign |
| 6 | C | x | first visit | 3 | pending prize |
| 7 | C | x | the same event is delivered again | none | the prize stays single |

## Constraints

- Looking up a link and redirecting must be fast and highly available.
- Reports may lag behind the real numbers.
- The platform serves many companies, pages and links.
- One link can go viral on a social site and bring a sudden spike.
- One anonymous person must not collect several prizes by refreshing the page or by scripting visits.
- The design must consider unique links, expiry, revocation, fraud, privacy, and the balance between exact numbers and cost.
- The source gives no traffic, latency or storage figures. The candidate must propose them.

## Variants

1. **Reward interval:** The rule can pick every 100th or every 1000th eligible visitor.
2. **Opening a link:** The service may redirect to the product page, or it may render the page itself.

## Follow-ups

The source reports no follow-up questions. These were written for practice.

1. How do you find the exact 100th visitor when 20,000 clicks arrive each second?
2. What happens if the reward worker crashes halfway through a batch?
3. How does an anonymous winner learn about the prize, and how do they prove that it is theirs?
4. A script opens the link with 10,000 fresh cookies. How many prizes does it win?
5. A company turns off a link that points to a recalled product. How soon does it stop working?
6. Why do unique visitors per day not add up to unique visitors per week?
7. You find after a week that 300 counted visitors were bots. Do you renumber the others?
8. How would the design change if the person who shares the link should win the prize?
9. What do you do for a visitor who refuses cookies?
10. Which parts would you leave out of the first version?

## Assumptions

These choices settle the points that the source leaves open. State them aloud, because the interviewer may change them.

1. **Scale:** There are 100,000 companies, 2 million products, 20 million links and 50 million clicks per day. One viral link peaks at 20,000 clicks per second.
2. **Targets:** The redirect has a p99 of 50 ms at the edge and 99.99% availability. Reports are at most one minute behind.
3. **Who wins:** The visitor who opens the link wins. Follow-up 8 covers rewards for the sharer.
4. **What is counted:** The count runs over one campaign, across all its links. A campaign belongs to one product.
5. **Eligible visitor:** This is a browser with a valid first-party ID that loaded the page, passed the bot checks, and was not counted before in the campaign.
6. **Order:** The Nth visitor is the Nth one that the reward worker accepts. It may differ slightly from the order of the clicks.
7. **Limit on uniqueness:** Without a login, the platform cannot prove that two browsers belong to two people. The prize rule is best effort, and the claim step adds a stronger check.
8. **Rule changes:** The interval and prize limit are fixed once a campaign starts. A new rule needs a new campaign.
9. **Prize limit:** A campaign gives at most 1,000 prizes unless the company sets another limit.
10. **Claim time:** A winner has 14 days to claim. An unclaimed or cancelled prize is not passed on to another visitor.
11. **Revocation:** A disabled link stops working worldwide within 60 seconds.
12. **Delivery of prizes:** A partner or the company ships the prize. The platform only records the claim and hands it over.
