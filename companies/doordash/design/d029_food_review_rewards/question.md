# d029: Food reviews with a reward for popular reviews

**Metadata:** kind system-design | topic ML system design | role SWE, with a note for Staff | level not stated | round onsite system design, 75 minutes | difficulty medium | reported Nov 2026 | mentions 17 (the Q4 2026 trend guide counts 10 from May to Oct 2026, up from 5 in the six months before) | reported frequency very high | source: a reported DoorDash interview (Nov 2026)

## Problem

DoorDash wants customers to review the food they ordered. Design the backend for this feature.

1. **Write a review:** After an order is complete, the buyer may leave one review for each item in it. A review has text, a rating from 1 to 5, and optional photos or video.
2. **Show the rating:** Each item displays its mean rating on a 5-point scale, together with its number of reviews.
3. **Read and like reviews:** Each item has a list of reviews, and each review shows its like count. A user can like a review and can later remove that like.
4. **Reward popular authors:** When a review reaches 100 likes, its author receives DoorDash credit.

## Examples

The source gives no examples. The cases below were written for this bank to make the rules concrete.

| Case | Events | Expected result |
|---|---|---|
| Mean rating | Visible ratings are 5, 4 and 3 | The total is 12, the count is 3, and the mean is 4.0 |
| Repeated like | One user sends the same like twice | The like count rises by 1 |
| Reward | Likes go 99, 100, 99, 100 | The author is paid once |
| Pending review | Visible ratings are 5 and 3, and a new 1 awaits moderation | The public mean stays at 4.0 with 2 reviews |
| Vote switch (variant 3) | One user changes an upvote to a downvote | Up falls by 1, down rises by 1, and the net score falls by 2 |

## Constraints

- Rating reads far outnumber writes, because each browse view needs ratings. The design should cache them heavily.
- Writes arrive in bursts. An item that goes viral can receive thousands of reviews.
- The author of a review is paid exactly once for passing 100 likes, even when the like counter counts a like twice.
- A CDN serves the media. Each upload is checked for type and size, and it is moderated.
- The base prompt gives no traffic numbers. Variant 4 gives some daily volumes.

## Variants

1. **Driver payout:** The same prompt may add a second system that pays drivers at the end of each month from their delivery records.
2. **Cashback wording:** The reward is called cashback, or credit for reviews with many upvotes. The mechanics stay the same.
3. **Upvotes and downvotes:** Votes replace likes, and authors with many upvotes earn the reward. The interviewer checks two points. The schema must separate writing a review from voting on it, and each user may hold only one vote per review.
4. **P0 menu item reviews (a minority version):**
   - The scope starts with one restaurant that has one menu and several items.
   - The page shows item names, pictures, mean ratings, reviews and vote counts.
   - A rating is a number from 0 to 5, and each user has one review per item. Drawing the stars is out of scope.
   - Buyers can write reviews and vote on reviews by other people. A user has one current vote and may switch it.
   - An item rating and a vote on a review are different things, and the data model must keep them apart.
   - Payment for votes comes later. This version needs no amount, threshold or payment design.
   - The volume is about 10,000 reviews a day. Votes and ratings are each in the millions of requests a day. These are daily figures and not rates per second.
   - Reviews are mostly read. The interviewer treats ratings as about half reads and half writes.

## Follow-ups

**Base version:**

1. A client repeats a like request and the counter rises twice. What happens?
2. What rating do people see while a review is waiting for moderation?
3. How would you compute a personalized rating that gives spam less weight?
4. How do the totals stay fresh during a burst of writes?
5. How do you scale photo storage and delivery?

**P0 version:**

6. How do you sort and page through reviews when the page first shows only five?
7. Does a new review also change the item's rating?
8. Which exact Redis command changes the counter, and what does it do?
9. What are the read and write paths through the cache and the database?
10. Which eviction policy applies under load? What is lost if a counter is evicted before it was saved?
11. Would you use a relational or a nonrelational store for each table?
12. How do you find the votes for one review in a huge table without a bad scan?
13. Redis combines many counter changes, but some writes remain. How does the database handle them?
14. Draw every path from start to end, and name the stores that each operation changes.

## Assumptions

The source leaves these points open. This bank makes the following choices.

1. **Rating scale:** The base version uses whole numbers from 1 to 5. The P0 version uses whole numbers from 0 to 5, so only a check constraint changes. Decimal ratings would need a decimal column, so ask.
2. **Review limit:** The base version allows one review for each pair of order and item. The P0 version allows one for each pair of user and item.
3. **Likes or votes:** The vote table stores +1, 0 or -1. The base version uses only +1 and 0, so one schema covers both.
4. **Reward threshold:** The reward is due when a review has at least 100 counted likes. In the vote version it needs 100 upvotes, and downvotes do not reduce that number.
5. **Falling below 100:** The author keeps the credit after ordinary unlikes. A confirmed fraud case goes to a separate reversal process.
6. **Credit amount:** The amount is a configuration value, and it is saved with each grant.
7. **Self-likes:** Authors cannot vote on their own reviews.
8. **Who may vote:** Any signed-in user may like in the base version. The P0 version requires at least one completed order.
9. **Pending reviews:** Only the author sees a pending review. It does not count in the public mean or the review count.
10. **Freshness:** Public counts and ratings may lag by up to 5 seconds. A user sees their own vote at once.
11. **Traffic:** The answer reads "millions a day" as 5 million a day and uses a peak of 10 times the average. Confirm both with the interviewer.
12. **Edits:** An author may edit a review. The new version goes through moderation again, and the old one stays public until approval.
