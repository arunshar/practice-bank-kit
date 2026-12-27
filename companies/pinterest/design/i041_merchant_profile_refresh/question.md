# i041: Design a merchant profile system fed by outside sources

**Kind:** system-design | **Topic:** ML system design | **Roles:** SWE | **Level:** untagged | **Round:** onsite, second system design round | **Difficulty:** untagged | **Reported month:** Sep 2026 | **Mentions:** 1

**Source:** a reported Pinterest interview (Sep 2026). The answer was written from scratch, because the cache held no matching question.

## Problem

Pinterest keeps a profile for each merchant. Design the system that keeps these profiles current and serves them to other teams. A profile holds four kinds of data:

1. The merchant's address.
2. The follower count on each social platform, such as Instagram, Facebook and TikTok.
3. The year when the business started.
4. The country of the business.

Pinterest does not own most of this data. The system must collect it from outside sources, and an update can arrive or be requested at any time.

Every merchant has the same set of fields. Each field is optional, because a source may have no data for that merchant.

The outside sources behave differently. Each one has its own call limit, and each one deserves a different refresh frequency. The candidate who reported this question said that the main test is how you schedule these asynchronous fetches.

## Examples

The report gives no worked example. Both examples below were constructed for this bank.

**A profile with missing data:**

| Field | Value | Where it came from | Last checked |
|---|---|---|---|
| address | 12 Main St, Austin | places API | 9 days ago |
| country | US | wiki page | 3 days ago |
| start_year | 2011 | wiki page | 3 days ago |
| followers.instagram | 48,210 | Instagram API | 5 hours ago |
| followers.facebook | none | the merchant has no linked page | not applicable |
| followers.tiktok | 9,100 | TikTok API | 2 days ago |

**Two sources with different limits:** Source A allows 2 calls per minute, and source B allows 10. At minute 0, five fetches are due.

| Fetch | Source | Merchant importance | Acceptable start |
|---|---|---|---|
| m1 | A | high | minute 0 |
| m2 | A | low | minute 1 |
| m3 | A | high | minute 0 |
| m1 | B | high | minute 0 |
| m4 | B | low | minute 0 |

Source A has a waiting fetch, and that wait must not delay source B.

## Constraints

- Each outside source sets its own limits, and the system must stay within them.
- Outside calls can be slow, fail or return wrong data.
- A missing field is normal and must not block the rest of the profile.
- Profile reads must keep working when a source is down.
- The report gives no merchant count, read rate, call limit or freshness target. Ask for them, or state your own.

## Variants

- **Single wiki source:** The original report says that the information comes from a wiki page. This version puts more weight on fetching and parsing pages.
- **Third-party APIs:** A later reply from the same candidate says that all the data comes from third-party APIs with different call frequencies. This version is the main one here.
- **Refresh for ads:** The trend list names the topic as merchant profile refresh and gives the keywords "refresh" and "ads". It adds no other detail.
- **Expanded version:** The question page adds five design areas. They are a reconstruction by the source, and no candidate confirmed them.
  1. Define the read and write APIs and the data model.
  2. Decide which source wins when two disagree, how confidence is used, and how a person can override a value.
  3. Design wiki ingestion, with fetching, parsing, refresh, rate limits, retries and quality checks.
  4. Store follower counts with their history, and make the queries fast.
  5. Send changes to search, recommendation and analytics, and handle deletion, expiry and rollback.

## Follow-ups

The first two points were clarified in replies to the report. The others were written for this bank as likely probes.

1. Do all merchants have the same fields? They do, but each field may be empty.
2. How do you arrange asynchronous fetches when each API has a different call frequency?
3. One provider cuts your quota in half overnight. What happens?
4. A worker dies in the middle of a fetch. Is the fetch lost or repeated?
5. A merchant asks for a refresh right now. How do you serve it without breaking the quota?
6. The wiki page and the merchant give different start years. Which value do you show?
7. A parser release wrote wrong countries for six hours. How do you undo it?
8. A merchant is deleted while a fetch is running. What happens to the result?
9. How do you add a fourth social platform?
10. What changes at 100 million merchants?

## Assumptions

- **Source type:** The report mentions a wiki page and later third-party APIs. I treat the wiki as one more source with its own adapter.
- **Scale:** I assume 10 million merchants and 20,000 profile reads per second at peak.
- **Linked accounts:** I assume that 60% of merchants link Instagram, 50% link Facebook, 30% link TikTok and 5% have a wiki page.
- **Provider limits:** All quota numbers in the answer are invented for the arithmetic. Real limits come from each provider's contract.
- **Freshness:** Follower counts refresh about every 6 to 12 hours for active advertisers, daily for standard merchants and weekly for the long tail. An address refreshes monthly, and a wiki page weekly.
- **Precedence:** The source's suggested solution contradicts itself on whether merchant input or a human override wins. I use one order: active staff override, verified merchant input, structured provider, parsed wiki value.
- **Consistency:** Readers may see a value that is a few seconds behind the latest commit. They always see when the value was last checked.
- **Access:** The system uses official APIs and permitted pages, and it follows each provider's storage and deletion terms.
- **Entity matching:** A merchant links its social accounts by signing in. Matching a merchant to a wiki page is a separate offline job with human review of weak matches.
- **Round length:** I plan for 45 minutes, because Pinterest onsite rounds are often that long.
