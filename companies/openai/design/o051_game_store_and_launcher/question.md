# o051: PC game store and launcher backend (Steam-like)

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** phone screen, 60 minutes | **Reported month:** Oct 2026 (an earlier report is from Aug 2026) | **Mentions:** 3

**Frequency label:** low

**Tags:** cdn, storage, flash sale, access control

**Source:** a reported OpenAI interview (Oct 2026)

## Problem

You own the backend of an online shop for PC games and of the desktop launcher that goes with it. The product joins four systems.

1. **Store:** People browse the catalog and buy games.
2. **Entitlement:** The backend records which games each person owns.
3. **Distribution:** The backend delivers very large game files and their updates.
4. **Runtime access:** The launcher confirms ownership before it starts a game.

Design the whole backend. You may choose one or two areas among commerce, entitlement and content distribution for the detailed part of the discussion.

You may assume that users are already signed in. The payment provider, tax, the full social graph, chat, the inside of anti-cheat, and the game engine are all out of scope.

## Examples

The reports give no worked example.

## Constraints

**From the question page:**

- There are more than 100 million registered users and 10 million daily active users.
- A big seasonal sale multiplies browse and checkout traffic by 50 to 100.
- A popular release can make millions of users download a build of 50 to 100 GB in a short window.

**From a longer question card attached to an earlier report:** The source site may have expanded this card beyond the live prompt, so treat these numbers as unconfirmed.

- There are 100 million registered users, 20 million daily active users and 100,000 games.
- Download starts reach 100,000 per second at a normal peak, and 10 times that during a major sale.
- One package can be a few GB or several hundred GB.
- Reads of the store, the library and prices have a P99 latency below 200 ms.
- A short cache mismatch must never deny a download to a real owner.
- Purchases, payments and refunds must be auditable. Nobody may be charged twice or refunded twice.

## Variants

**Short version in the Aug 2026 report:** The candidate designed a similar platform. The topics were management of games and user libraries, caching for promotions, faster downloads, quick patches, game authentication and refunds.

**Longer card from the same report:** This version spells out the following requirements.

- **Catalog and library:** Developers publish games, and each game has many versions. A bought game appears in the library unless it was refunded or revoked. Users see what they own, which version is installed and which updates exist. A game can have many files, add-on content (DLC) and a separate build per platform.
- **Download:** A client asks for one version of a game that it owns. CDN or edge locations serve the large files. The client can resume, retry and check each chunk, and many downloads run at once.
- **Updates:** Clients learn about a new version quickly and fetch only what changed when they can. The candidate compares three patch types: a full package, changed files only, and a binary delta.
- **Promotions:** The store has discounts with a start and an end, campaign pages and displayed prices. A wrong price must not stay visible for long after a sale starts or ends.
- **Authorization:** Download and launch both need a valid purchase or subscription entitlement. Download links must be hard to share, forge or reuse for long. The candidate designs the license check at launch and explains offline play.
- **Refunds:** A successful refund takes the entitlement away. The refund, the payment record, the library and the download right must stay consistent.

## Follow-ups

**Reported:**

1. Walk through the whole flow, from browsing to purchase, entitlement grant, download and the ownership check at launch.
2. How do you manage the catalog and each user's library?
3. How do you cache promotions and survive sale traffic?
4. How do you speed up downloads and ship patches fast?
5. How does the ownership check work when a game starts?
6. How do refunds work?

**From the longer card:**

7. Where are the service boundaries, and what is the data model? Cover game metadata, versions with their manifests, ownership, orders and refunds.
8. How do cached prices stay correct at the moment a sale starts or ends?
9. Which steps of purchase and refund are transactional, and which are asynchronous?
10. How do tokens, signed URLs and offline licenses work, and where are the security boundaries?
11. How do you handle availability, scaling, failures and monitoring, and what are the main trade-offs?

**What went wrong for candidates:**

- Permission to focus on one or two areas applies to the deep dive only. One candidate covered only distribution. The interviewer first requested entitlement as well, and finally requested the complete walk through the system.
- An interviewer may say that time is too short for everything. That limits the depth, and the end-to-end picture is still expected.
- The trend report says that candidates lose this broad prompt most often by misjudging its scope.

**Suggested preparation:**

- List the entities and APIs of all four systems and draw one end-to-end diagram within 10 minutes.
- Estimate the outgoing traffic on release day, and explain how edge caching and a staged rollout absorb it.
- Plan for the sale spike. Say what is cached, what stays strongly consistent, and how checkout is protected.

## Assumptions

1. **Daily active users:** The question page says 10 million and the longer card says 20 million. The answer uses 10 million, and doubling it changes no design choice.
2. **Sale multiplier:** The answer sizes for 100 times the normal daily peak.
3. **Release size:** Five million users download a 75 GB build. The prompt says only "millions" and 50 to 100 GB.
4. **Download starts:** The card's 1 million starts per second is treated as a peak of authorization calls. It cannot be a rate of full downloads, and the answer shows why.
5. **Stock:** Digital copies are unlimited, so there is no overselling problem. Limited key giveaways are out of scope.
6. **Refund policy:** A purchase can be refunded within 14 days if play time is under 2 hours. The reports give no policy, so confirm it.
7. **Offline play after a refund:** An offline license lasts 3 days while a purchase is still refundable, and 14 days later on. A refunded user may therefore play offline for at most 3 more days.
8. **Payment provider:** It accepts an idempotency key, sends callbacks at least once, and lets us query the state of a payment or refund.
9. **Quoted price:** An order keeps its price for 15 minutes while the user pays, even when the sale ends in that time.
10. **Deep dives:** The answer goes deep on entitlement and distribution, and it covers the sale spike and refunds more briefly.
