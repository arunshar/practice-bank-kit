# h002: Code review of several pull requests

**Kind:** coding | **Topic:** code review | **Roles:** SWE | **Level:** untagged on the page, with one report from a mid level loop and one from a G9 loop | **Round:** onsite, 60 minutes | **Difficulty:** medium | **Reported month:** Aug 2026 (latest, last asked 2026-08-19), with an earlier report posted in Jun 2026 | **Mentions:** 9

**Source:** a reported Airbnb interview (Aug 2026). The source describes the format, the grading and the usual mistakes in detail. It shows no diff, so the four pull requests below are this bank's own practice material.

## Problem

You get a set of pull requests in Python or Java and 60 minutes to review them. There are usually 2 or 3, and each one is harder than the one before. The first one tends to hold the most visible bugs. The last one expects you to question the design itself.

The interviewer describes the scenario, hands over, and then mostly watches. The silence is deliberate, so you lead the session. Read each diff from the top and write your comments inline in the document or shared editor. Comments that you only say aloud are not enough, because the written review is graded on its content and on its structure.

Your review should cover at least these areas:

- correctness
- concurrency and race conditions
- error handling, including swallowed exceptions and a silent `None`
- input validation
- logging and metrics
- missing tests
- naming and how easy the API is to use
- backward compatibility

**Part 1 (the reported round):** Review the pull requests in the next section. For each one, write a short opening summary and then inline comments with a line number and a priority.

**Part 2 (added by this bank):** After the review, write corrected versions and run the tests. The contract is under Variants. Finish Part 1 before you read it or open `exercise.py`, because the new signatures give some findings away.

## Examples

The source has no example. All four pull requests are this bank's own, and the same code is in this folder as separate files. A comment in the review can look like this made-up one about a different file:

```text
[blocker] cart.py line 12: `total` is reset inside the loop, so only the last item is charged.
Move it above the loop, and add a test with two items.
```

**PR 1: "Add listing search to the host dashboard" (`pr1_dashboard_search.py`):** The description says: "Adds paging, a pager count and a small rating summary. I clicked through the page locally and it looks fine." The web server handles many requests in one process, and the listings come from a JSON API.

```text
  1  """Listing search for the host dashboard. Pages are numbered from 1."""
  2
  3
  4  def search_listings(listings, city, page, page_size=20, seen_ids=[]):
  5      """Return one page of the active listings in a city, without repeats."""
  6      matches = []
  7      for listing in listings:
  8          if listing["city"] is not city:
  9              continue
 10          if listing["status"] == "active" and listing["id"] not in seen_ids:
 11              seen_ids.append(listing["id"])
 12              matches.append(listing)
 13      start = page * page_size
 14      end = start + page_size - 1
 15      return matches[start:end]
 16
 17
 18  def page_count(total, page_size=20):
 19      """Return how many pages the pager should show."""
 20      return total // page_size + 1
 21
 22
 23  def average_rating(listing):
 24      try:
 25          return sum(listing["ratings"]) / len(listing["ratings"])
 26      except Exception:
 27          pass
 28
 29
 30  def dashboard_summary(listings):
 31      """Count the rated listings and name the best one."""
 32      rated = (l for l in listings if average_rating(l) is not None)
 33      return {
 34          "rated_count": len(list(rated)),
 35          "top_listing_id": max(rated, key=average_rating, default={"id": None})["id"],
 36      }
```

**PR 2: "Nightly host payouts" (`pr2_payouts.py`):** The description says: "Runs as a cron job every night. Retries make it reliable. Tested by hand against the sandbox." The provider supports idempotency keys.

```text
  1  """Nightly job that pays hosts 24 hours after check-in."""
  2  import uuid
  3  from datetime import datetime, timedelta
  4
  5  PAYOUT_PATH = "/v1/payouts"
  6
  7
  8  def payout_cents(nightly_rate, nights, fee_percent):
  9      """nightly_rate is in dollars, for example 129.99."""
 10      return int(nightly_rate * nights * (1 - fee_percent / 100) * 100)
 11
 12
 13  def is_payout_due(check_in):
 14      """check_in is stored in UTC."""
 15      return datetime.now() > check_in + timedelta(hours=24)
 16
 17
 18  class PayoutClient:
 19      def __init__(self, http, max_attempts=3):
 20          self.http = http  # a requests session bound to the provider's host
 21          self.max_attempts = max_attempts
 22
 23      def send(self, payout):
 24          """Send one payout and return the provider's id for it."""
 25          for attempt in range(self.max_attempts):
 26              try:
 27                  response = self.http.post(
 28                      PAYOUT_PATH,
 29                      json=payout,
 30                      headers={"Idempotency-Key": str(uuid.uuid4())},
 31                  )
 32                  if response.status_code == 200:
 33                      return response.json()["id"]
 34              except Exception:
 35                  pass
 36          return None
 37
 38
 39  def run_payouts(client, payouts):
 40      for payout in payouts:
 41          print("sending payout", payout)
 42          client.send(payout)
 43          payout["status"] = "paid"
```

**PR 3: "Hold the nights while the guest pays" (`pr3_holds.py`):** The description says: "Prevents double bookings during checkout. It uses a lock, so it is thread safe. Will add tests later." The booking API runs on twelve web servers behind a load balancer.

```text
  1  """Holds the nights of a listing for ten minutes while a guest pays.
  2
  3  The booking API calls this from its request threads. Each web server creates
  4  one HoldService at startup, and a background thread calls sweep() every minute.
  5  """
  6  import asyncio
  7  import threading
  8  import time
  9  from datetime import timedelta
 10
 11
 12  class HoldService:
 13      holds = {}  # (listing_id, night) -> (guest_id, expires_at)
 14
 15      def __init__(self, repo, ttl_seconds=600):
 16          self.repo = repo  # writes bookings to the main database
 17          self.ttl_seconds = ttl_seconds
 18          self.lock = threading.Lock()
 19
 20      def is_free(self, listing_id, night):
 21          hold = self.holds.get((listing_id, night))
 22          return hold is None or hold[1] < time.time()
 23
 24      def place_hold(self, listing_id, guest_id, check_in, check_out):
 25          """Hold every night of the stay. Return False when a night is taken."""
 26          for offset in range((check_out - check_in).days + 1):
 27              night = check_in + timedelta(days=offset)
 28              if not self.is_free(listing_id, night):
 29                  return False
 30              self.holds[(listing_id, night)] = (guest_id, time.time() + self.ttl_seconds)
 31          return True
 32
 33      def confirm(self, listing_id, guest_id, check_in, check_out):
 34          """Turn the hold into a booking after the payment succeeds."""
 35          self.lock.acquire()
 36          self.repo.save_booking(listing_id, guest_id, check_in, check_out)
 37          self.lock.release()
 38
 39      def sweep(self):
 40          for key, (_, expires_at) in self.holds.items():
 41              if expires_at < time.time():
 42                  del self.holds[key]
 43
 44
 45  async def notify_guest(mailer, guest_id):
 46      mailer.send(guest_id)  # send is a coroutine function
 47
 48
 49  async def notify_guests(mailer, guest_ids):
 50      """Tell every waiting guest that the nights are free again."""
 51      for guest_id in guest_ids:
 52          asyncio.create_task(notify_guest(mailer, guest_id))
```

**PR 4, optional, in Java: "Quote service" (`pr4_QuoteService.java`):** The description says: "Prices a stay in the listing's own currency and caches the nightly rate for speed." `RateClient.nightlyMinorUnits` calls another service over the network and returns an `int`. This one is for a candidate who picks Java, or who has time left.

```text
  1  import java.text.SimpleDateFormat;
  2  import java.util.Date;
  3  import java.util.HashMap;
  4  import java.util.Map;
  5
  6  /** Quotes the price of a stay. One instance serves all request threads. */
  7  public class QuoteService {
  8      private static final SimpleDateFormat DAY = new SimpleDateFormat("yyyy-MM-dd");
  9      private final Map<Integer, Integer> nightlyCache = new HashMap<>();
 10      private final RateClient rates;
 11
 12      public QuoteService(RateClient rates) {
 13          this.rates = rates;
 14      }
 15
 16      /** Returns the total in minor units of the listing's currency. */
 17      public Integer quote(Integer listingId, Integer hostId, Integer viewerId,
 18                           String checkIn, String checkOut, int cleaningFee) {
 19          if (viewerId == hostId) {
 20              return 0; // a host who blocks their own dates pays nothing
 21          }
 22          try {
 23              Date from = DAY.parse(checkIn);
 24              Date to = DAY.parse(checkOut);
 25              int nights = (int) ((to.getTime() - from.getTime()) / 86400000);
 26              if (!nightlyCache.containsKey(listingId)) {
 27                  nightlyCache.put(listingId, rates.nightlyMinorUnits(listingId));
 28              }
 29              return nightlyCache.get(listingId) * nights + cleaningFee;
 30          } catch (Exception e) {
 31              return null;
 32          }
 33      }
 34  }
```

## Constraints

- The round lasts 60 minutes.
- You do not have to finish every pull request. Your grade comes from how good your comments are and how many you write.
- You choose Python or Java when the round is scheduled. The diffs and the expectations are almost the same in both.
- The source states no input sizes.

## Variants

1. **Language:** The material can be in Python or in Java. PR 4 covers Java.
2. **One larger diff:** A single bigger pull request can replace the set. To practice it, treat PR 2 and PR 3 as one change.
3. **Up to four pull requests:** One note says that four may appear. Candidates are told that they need not finish all of them.
4. **Three pull requests (mid level report, Aug 2026):** The candidate left comments on three. The report does not say what they contained.
5. **Well-known Python exercise (G9 report, posted Jun 2026):** The candidate ran out of time to read all the code, wrote many comments, and passed the onsite. The report does not name the exercise.
6. **Rewrite (Part 2, this bank's own):** Implement the corrected code with this contract.

| Function or class | Contract |
|---|---|
| `search_listings(listings, city, page, page_size=20)` | It returns one page of active listings in input order. Pages start at 1, the first active listing with an id wins, and a page past the end is `[]`. |
| `page_count(total, page_size=20)` | It returns the number of pages, which is 0 for 0 listings. |
| `average_rating(listing)` | It returns the mean, or `None` for an empty `ratings` list. Bad data raises. |
| `dashboard_summary(listings)` | It returns `rated_count` and `top_listing_id`. |
| `payout_cents(nightly_cents, nights, fee_basis_points)` | It returns the integer number of cents that the host receives. 100 basis points are 1%. |
| `is_payout_due(check_in, now)` | It compares two datetimes that both carry a UTC offset. |
| `PayoutClient(http, max_attempts=3, timeout_seconds=5.0, sleep=time.sleep)` | `send(payout)` returns the provider's id, or raises `PayoutRejected` or `PayoutUncertain`. It posts only `host_id`, `amount_cents` and `currency`. |
| `run_payouts(client, payouts)` | It sends payouts with status `pending` or `uncertain`, sets each `status` to the outcome, and returns the ids under `paid`, `rejected` and `uncertain`. |
| `HoldService(database_path, ttl_seconds=600, clock=time.time)` | It has `place_hold`, `confirm` and `sweep`. Two instances that share a path must agree with each other. |
| `notify_guests(mailer, guest_ids, timeout_seconds=5.0)` | This coroutine returns the ids whose message failed, in input order. |
| `count_nights(check_in, check_out)`, `quote_total(nightly_minor, nights, cleaning_minor)` | They model the date and money rules of the Java class. `quote_total` raises `OverflowError` above the signed 64-bit limit. |

Expected results for the rewrite, also this bank's own:

| Call | Result |
|---|---|
| Five Paris listings with ids 1 to 5, page size 2, pages 1 to 4 | `[1, 2]`, `[3, 4]`, `[5]`, `[]` |
| `page_count` for 0, 1, 20, 21 | 0, 1, 1, 2 |
| `payout_cents(1999, 1, 300)` | 1939 |
| A reply is lost after the provider paid, and the retry succeeds | one payment |
| `quote_total(500_000_000, 5, 0)` | 2500000000 |
| `count_nights("2026-03-07", "2026-03-09")` | 2 |

## Follow-ups

The source lists none. These are likely questions that this bank adds:

1. Which single comment would you keep on PR 3, and why?
2. The author says that the payout bug cannot happen because the provider is reliable. How do you answer?
3. Would you approve, comment, or request changes on each pull request?
4. Which tests would you ask for first?
5. How would you roll out the PR 3 redesign without stopping bookings?
6. The author must ship tonight. What is the smallest safe version?

## Assumptions

**Answers to context questions, if you ask them during Part 1:**

- The dashboard pager is 1-based, as the file header says.
- The payout job runs on machines whose local time zone is not guaranteed. A rerun after a crash is normal.
- The caller is expected to pick the due payouts, but nothing in PR 2 does it.
- A guest leaves on the check-out day, so another guest may arrive on that day.
- PR 3 creates one service per web server process, and each process has many threads.

**Rules for the rewrite:**

- `page`, `page_size`, `nights`, `max_attempts`, `ttl_seconds` and the `timeout_seconds` of `PayoutClient` must be positive. Totals and prices must not be negative, and a fee lies between 0 and 10,000 basis points. Anything else raises `ValueError`. `notify_guests` does not check its own `timeout_seconds`.
- Two listings with the same average rating tie, and the first one in the input wins.
- A fee of exactly half a cent rounds up. The host receives the gross amount minus the rounded fee.
- A payout is due at exactly 24 hours after check-in. The hours are real elapsed hours, even when the clocks change in between.
- Statuses 200 to 299 mean success. A success with an unreadable body raises `PayoutUncertain`.
- Every 4xx status except 408, 409, 425 and 429 raises `PayoutRejected` at once. Those four and all remaining statuses, such as 302 and 503, are tried again. Any `OSError` is tried again too, and that includes timeouts.
- The waits between attempts are 0.5, 1, 2 seconds and so on. There is no wait after the last attempt.
- A hold is live while `now < expires_at`, so it is already over at the exact limit. `sweep` returns the number of expired nights that it removed.
- Stays that touch do not clash: one stay may start on the day when another one ends. A stay of zero nights raises `ValueError`, and so does a `datetime` in place of a `date`.
- `place_hold` takes all the nights or none. A guest who holds the nights already renews the hold. A booked night blocks everyone, including the guest who booked it. `False` means only that a night is taken, so a missing guest id raises an error.
- `confirm` needs a live hold on every night and raises `HoldExpired` otherwise. Repeating a successful `confirm` changes nothing.
- `database_path` names a file. An empty path and `:memory:` raise `ValueError`.
- `count_nights` accepts only `YYYY-MM-DD` in ASCII digits for a day that exists, and check-out must be later than check-in.
