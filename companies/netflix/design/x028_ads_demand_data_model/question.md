# x028: Data model for advertiser demand

**Metadata:** kind system-design | topic ML system design | roles Software Engineer, Ads | level L5 in two reports, otherwise not stated | round onsite data modeling round, used only by Ads | difficulty tricky, in one candidate's words | reported Feb 2026, Mar 2026 and Apr 2026 | mentions 9, the highest count of any topic in the trend guide

**Source:** a reported Netflix interview (Feb 2026), a reported Netflix interview (Mar 2026) and a reported Netflix interview (Apr 2026).

## Problem

An ads platform has a demand side, where advertisers and their agencies set up what they want to buy. Design the data model for that side. Follow the chain from the advertiser's account to the campaign, the ad group, the creative, the ad and finally the impression. The setup data must feed the systems that bid and deliver.

The spoken prompt is short, and candidates remember only its topic. The list below merges the detail that the report pages attach to it.

1. **Entities:** Model the agency, account and advertiser levels. Then model the campaign, the ad group (also called a line item), the creative and the ad. Decide which level holds the budget, the schedule, the pacing and the frequency caps.
2. **Fields and keys:** Name the main columns, such as id, status, budget, bid, targeting, start time and end time. Give the primary, foreign and partition keys.
3. **Bidding:** Support prices per click (CPC), per thousand impressions (CPM) and per conversion (CPA). Support manual and automatic strategies. Allow bid modifiers by location, device and audience.
4. **Targeting:** Support location, device, content context, interests, audiences, allow and deny lists, and time of day. New kinds of targeting must be easy to add.
5. **Change control:** Targeting and bid rules need versions, an approval step and a way to roll back.
6. **Delivery:** Map demand to placements and inventory, and say what makes an ad eligible. Cover creative review status, several renditions of one creative, and A/B tests.
7. **Events:** Record impressions, clicks and conversions for reporting and reconciliation.
8. **Storage:** Compare relational, document, wide table and event sourcing designs. Cover indexes, partitions or shards, tenant separation, heavy event writes, hot and cold storage, and streaming rollups.
9. **Result:** Produce an entity diagram in text, with keys, join tables and sample fields.

## Examples

The source shows no sample data. It names these reads, which the model must serve well.

| Read | Input | Output |
|---|---|---|
| Q1 | an advertiser id | the campaigns that are running now |
| Q2 | a campaign id | its line items and their eligible creatives |
| Q3 | an advertiser id and a status filter | the tree of campaigns, ad groups and ads |
| Q4 | a campaign id and a time range | total spend and delivery |

The small case below was made for this bank, so that you can test your tables on real values.

- Agency A1 manages brand B1. Campaign C1 has a lifetime budget of $50,000 and runs from 1 March to 31 March.
- Ad group G1 bids $20 CPM. It raises the bid by 20% on TV and by 10% for audience S1, and it never pays above $25 CPM.
- G1 targets the US and Canada, excludes one US state, and shows only from 18:00 to 23:00 viewer time.
- Creative V1 is a 30-second video. It is approved in the US and still under review in Canada.
- Your model must say what a Canadian viewer sees at 19:00, and what one US impression on TV for a member of S1 can cost at most.

## Constraints

- The interviewer states no business limits, traffic figures or latency goals. The candidate must propose them.
- The model can be relational or NoSQL, but the choice needs a reason.
- The round tests breadth, according to a candidate who passed. It rewards a complete list of entities and relations.
- The interviewer may stay silent about a missing part and still mark it down.

## Variants

1. **Setup version (Feb 2026):** The focus is demand intake, which means that advertisers and agencies create and manage demand. Bidding, targeting and versioning get the most weight.
2. **Table version (Mar 2026):** The focus is the advertiser, campaign, ad group and ad tables, their keys, the walk down the tree with a status filter, the indexes and the reporting sums.
3. **Serving version (Apr 2026):** The focus is budgets, targeting, creatives and flight windows, plus the event tables, their heavy writes and time-range sums.
4. **Analytics version (Feb 2026):** The task is an OLAP model for reporting and operations. The page generated this detail, so no candidate confirmed it.
   - The events are impression, click, conversion, spend, bid_request and bid_response.
   - Propose fact tables, and dimension tables such as advertiser, campaign, location, device and time.
   - Give primary, partition and clustering keys, and explain each one.
   - Handle late events, duplicates, and slowly changing dimensions of Type 1 and Type 2.
   - Report daily spend, impressions, click-through rate and CPM for an advertiser.
   - Report campaign delivery by location and device.
   - Compare pacing before and after a change of budget or bid.
   - Find a sudden jump in spend on one line item.
   - Explain how the partitions and indexes keep these queries fast.

## Follow-ups

The reports list no follow-up questions. They do explain how the round is graded.

- One candidate walked from account to impression and heard no objection. The later feedback said that bidding and targeting lacked depth, although nobody had asked about them.
- A candidate who passed drew the intake, serving and impression tracking flows, and then expanded the intake flow.
- One commenter with 7 years in ads passed the behavioral rounds and failed this one after answering from real practice.
- The trend guide calls the grading subjective. It says that candidates with four or more years in ads failed for a missing key component.

These probes were written for this bank, and they cover the likely gaps.

1. An agency loses a brand to another agency. What changes in your tables?
2. An advertiser halves a budget at noon. How does yesterday's report stay correct?
3. A bad targeting change went live an hour ago. How do you undo it, and which impressions did it touch?
4. Product asks for a new targeting dimension next week. Which tables change?
5. One advertiser holds 30% of all ads. What happens to your shards?
6. How does a paused campaign stop serving within a minute?
7. A conversion arrives five days after the click. Where does it go?

## Assumptions

1. **Meaning of the round:** The reports do not define data modeling. This entry treats it as schema design with keys and joins, plus the flows that read and write the tables. One candidate understood it the same way.
2. **SQL:** One commenter asked whether SQL is needed, and no answer is shown. This entry prepares short SQL for the four named reads.
3. **Account:** An account is an organization that signs in, either an agency or a direct brand. An advertiser is the brand that owns campaigns. The advertiser is the tenant.
4. **Names:** Ad group and line item mean the same table. An ad is one creative placed in one ad group.
5. **Price rule:** Bids are ceilings, and the auction sets the price that is paid. Billing for CPM happens on a valid impression.
6. **Audience size:** The platform has 20,000 advertisers and 30 million daily viewers on the ad tier. Both numbers are invented for sizing and are not Netflix figures.
7. **Freshness:** A pause reaches the ad servers within 60 seconds. Dashboards lag by at most 5 minutes. Billing closes after 72 hours.
8. **Scope:** Ranking models, the auction algorithm and the frequency counter store are named here but not designed. The frequency cap system is x029, and click aggregation is x031.
