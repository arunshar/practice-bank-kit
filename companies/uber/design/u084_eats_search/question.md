# u084: Food delivery search for restaurants and dishes

**Metadata:** kind ml-system-design | topic ML system design | roles MLE | level not stated | round onsite system design | reported Mar 2026 on the question page and May 2026 in the trend guide | mentions 1 (May to Oct 2026) | frequency low | difficulty not tagged

**Source:** a reported Uber interview (Mar 2026). The trend guide lists the same question once, with a May 2026 report.

## Problem

Design search for a food delivery app such as Uber Eats. A hungry user types a few words and expects good nearby choices in a fraction of a second. The results can be restaurants, dishes or both.

The system must do five things:

1. **Take free text:** The user may type a cuisine, a dish, a restaurant name or a vague wish.
2. **Return options that can be ordered:** Each result must be able to reach this user now. That depends on the delivery area, the opening state and the availability of the dish.
3. **Rank with machine learning:** The order should reflect the query, the user, the place and time, and the state of the marketplace.
4. **Record behavior:** The system logs what it showed, and then the clicks, the cart additions and the completed orders.
5. **Stay current:** Menus, availability, opening hours and restaurant details change all day, and search must follow them.

Cover the whole loop. That means how you read the query, how you find candidates, how you filter and rank them, how you serve the answer, and how logged behavior trains the next model. The goal is completed orders.

Autocomplete, mixing in ads, and support for several languages are out of scope unless the interviewer brings them up.

## Examples

**Queries to handle:**

| Query | What makes it interesting |
|---|---|
| `pizza` | It is a broad dish query with many matches. |
| `boba` | It means the same thing as `bubble tea`. |
| `shwarma` | It is a misspelling of `shawarma`. |
| `chipotle`, `chipotle bowl` | The word can name a brand or a flavor. |
| `cheap sushi near me` | It joins a cuisine, a price wish and a location. |
| `late night burger`, `late night snack` | The time of day matters. |
| `healthy lunch`, `healthy bowl` | The wish is vague, and few menus use the exact words. |

**Search request and response:**

```text
GET /v1/eats/search?q=pizza&lat=37.77&lng=-122.42&limit=20

{
  "request_id": "srch_123",
  "query_understanding": {"intent": "dish", "normalized_query": "pizza"},
  "results": [
    {"entity_type": "merchant", "entity_id": "m_101", "name": "Tony's Pizza",
     "eta_minutes": 24, "delivery_fee_cents": 199, "score": 0.93}
  ]
}
```

**Menu update event:**

```json
{"event_type": "menu_item_updated", "merchant_id": "m_101", "item_id": "i_77",
 "available": true, "name": "Pepperoni Pizza", "updated_at": "2025-11-14T19:22:00Z"}
```

**Feedback event:**

```json
{"request_id": "srch_123", "user_id": "u_55", "result_id": "m_101", "rank": 2,
 "event_type": "order", "event_ts": "2025-11-14T19:23:08Z"}
```

## Constraints

| Requirement | Target |
|---|---|
| Latency | P95 below 300 ms, end to end |
| Peak traffic | 20,000 searches a second worldwide, with spikes at meal times |
| Freshness | Menu and opening changes appear in search within 1 to 5 minutes |
| Availability | At least 99.9% |
| Ranking goal | Order rate and long-term satisfaction, and not click rate alone |
| Observability | A trace for each request and metrics for each stage |

**Suggested pacing:** Spend about 5 minutes on requirements, 5 on the data model and 5 on the API. Then spend 15 to 25 minutes on the main design, and 15 to 20 on scaling and trade-offs. These add up to 45 to 60 minutes.

## Variants

The sources show one form of this question. The trend guide row has only a title and the keywords mlsd, search and retrieval, so it adds no new requirement.

Two neighbors in this bank are separate questions. u082 is about the restaurant listing flow, and u083 is about the shopping cart.

## Follow-ups

**Scope questions from the report:** The candidate is expected to raise these before drawing.

1. Does search cover restaurants, dishes or both?
2. What event counts as success?
3. How strongly should results be personalized?
4. How fresh must the index be?
5. Is keyword matching enough, or do you also need semantic search?

**Design topics from the report:** The page expects each of these in the last part of the round.

6. How do you keep availability fresh without rebuilding the index all the time?
7. What do you gain and lose with lexical, semantic and hybrid retrieval?
8. Should you train on clicks or on orders?
9. How do you treat a new user, a new restaurant and a new dish?
10. What does the user see when vector search, personalization or the feature store fails?
11. How do you stop the ranker from giving all exposure to restaurants that are already popular?

**Scope extensions named in the report:** The page leaves these out unless the interviewer asks.

12. How would you add autocomplete, ads or several languages?

**Extra practice, added by this bank:** The report does not contain these two.

13. Late at night, 90% of nearby restaurants are closed. What happens to your candidate list?
14. Your A/B test sends more orders to the same busy kitchens. Can you trust its result?

## Assumptions

- **Reported month:** The question page gives 6 Mar 2026, and the trend guide gives May 2026. This entry keeps both dates and treats them as separate sightings of one question.
- **Search scope:** Both restaurants and dishes are searched, as the report suggests. The page shows restaurant cards, and each card can carry up to 3 matching dishes.
- **Success:** Success is a completed order that came from the search. Clicks and cart additions are intermediate signals.
- **Completed order:** The sample feedback event says `order`, which marks placement. This bank adds an `order_completed` event for a delivery that was not canceled or fully refunded.
- **Personalization:** It is modest. It never overrides the query or a hard constraint.
- **Freshness:** Opening state and availability are nearly real time. Models retrain on a slower schedule.
- **Retrieval:** It is hybrid, with lexical and embedding search together.
- **Capacity figures from the report:** Each query uses 3 candidate sources with 200 results each, and the ranker scores 300. Each search creates 5 events. There are 1 million active restaurants and 100 million indexed documents.
- **Average traffic:** The report gives only the peak. This bank assumes an average of 5,000 searches a second, which is one quarter of the peak.
- **Region model:** Each search is answered by one home region, because delivery is local.
- **Identity:** `user_id` can be empty, so search must work for a signed-out user.
