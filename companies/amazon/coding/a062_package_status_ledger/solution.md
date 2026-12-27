# a062: solution

Here $n$ is the number of event lines and $p$ is the number of shipments. The costs treat each line, ID and location as having constant length.

The source does not give the file schemas or the lateness rule, so a real assessment will use other field names. The structure below stays the same.

**Clarifying questions:**

- Which field orders the scans, the scan time or the arrival time? What breaks a tie?
- Is `event_id` unique, and can a repeated id carry different data?
- Is a delivery exactly at the deadline on time? Are there grace periods or business days?
- Is an undelivered package `LATE` after its deadline passes, or is it still `PENDING`?
- Can a package be scanned after delivery, and does that change its location?
- Should a bad line be skipped, counted or treated as an error? What about an unknown tracking ID?
- Are timestamps integers or ISO strings with time zones?

**Brute force:** Store every valid event. For each ledger, collect the events of each package by scanning the full list, sort them by time, and replay them. This takes $O(p n + n \log n)$ time and $O(n)$ memory. The memory is the bigger problem, because the stream has no known end. The test file uses this method as its check.

**Optimal approach:** The key insight is that a ledger row depends on at most two events per package. They are the latest scan and the earliest delivery scan. One is a maximum and the other is a minimum, and neither depends on arrival order or on exact repeats.

1. Parse the master file into a map from tracking ID to shipment. Reject the whole file if it is bad.
2. Parse one line. Count it and move on if it is damaged or if its package is unknown.
3. Compare the event with the stored latest scan by the key `(timestamp, event_id, location)`. Keep the larger one.
4. If the event is a delivery, compare it with the stored delivery by the same key. Keep the smaller one.
5. For a ledger, go through the tracking IDs in sorted order. Use the delivery scan if there is one, and otherwise the latest scan. Pass the delivery time to `classify`.

A repeated scan compares equal to the stored one or loses to a better one, so the engine needs no set of seen ids. Such a set would grow with the stream.

Two different events can share the full key only if they also share the location. The row is then the same whichever event is kept.

In Example 1, `e4` arrives before `e2`. The scan `e2` has timestamp 50, so it does not replace `e4` at 90. The second copy of `e4` changes nothing.

**Why it is optimal:** Any correct algorithm must read every event line on some inputs. Suppose that a shipment exists and that all lines are scans of it with no delivery. If the algorithm skips one line, that line could be a delivery, and the status would change from `PENDING`. The algorithm gives the same answer in both cases, so it is wrong in one. It must also write $p$ rows. This gives $\Omega(n + p)$, and ingestion plus row building meets it in expected time.

The sort adds $O(p \log p)$. A sort that only compares IDs needs that many comparisons in the worst case, because the master file can list the IDs in any of $p!$ orders. A radix sort on the characters avoids that bound when IDs are short, but it is not worth the code here.

**Complexity:**

| Step | Time | Extra memory |
|---|---|---|
| Load the master file | $O(p)$ expected | $O(p)$ |
| Take in one event | $O(1)$ expected | none beyond two events per package |
| Produce one ledger | $O(p \log p)$ | $O(p)$ |
| Merge two trackers | $O(p)$ expected | $O(p)$ |

The total for one run is $O(n + p \log p)$ time and $O(p)$ memory. If ledgers are requested often, sort the IDs once at the start, because the set of shipments does not change. Each ledger then takes $O(p)$.

**Variants:**

1. **Report time:** Only `classify` changes. An undelivered package is `LATE` when `as_of > deadline + grace`. The stored state stays the same, so one tracker can answer for any report time. This answers "is it late by now", and it does not rebuild the past. A true past view would need the event history.
2. **Several readers:** Each tracker holds a maximum and a minimum per package. The maximum of two maxima is the maximum of all their events, and the same holds for the minimum. `merge` therefore feeds the other tracker's stored events through the same update. The ledger is safe if the same scan reached both trackers. The counts are plain sums, so they do count it twice.

**Follow-ups:**

1. **Testing and the AI assistant:** I test each part alone: the parser with damaged lines, the state update with shuffled and repeated scans, the status rule at the limit, and the output order. One failing test then points to one part. I give the assistant that test and ask which function breaks the rule. I check its claim against the code, write the fix myself, and run all the tests again. The process guide allows AI only in the repository bug-fix part of the assessment, through the assistant built into the page. This report also mentions an assistant, so I read the rules of the actual page first.
2. **Restart:** I save the state and the stream position together in one atomic step, and I continue from that position. If the position is saved after the state, some events are read twice after a crash. The ledger is still right because exact repeats change nothing, but the counts can be too high. The reverse order can lose events.
3. **Scale:** I partition the stream by tracking ID, so one worker owns each package. Each worker writes a sorted part, and a $w$-way merge joins the parts of $w$ workers in $O(p \log w)$ time. If the stream cannot be partitioned, each worker keeps partial state for any package and variant 2 combines them.
4. **Corrections:** The minimum forgets the other deliveries, so it cannot undo one. I would keep all delivery scans of a package by `event_id`, and I would store cancelled ids so that a cancellation may arrive before its scan. If any scan can be cancelled, I need the full history of each open package. I can drop it after an agreed waiting time.
5. **Wrong clocks:** One scan dated far in the future would stay the latest scan and hide real ones. I add a receive time to each event and send scans that are too far ahead of it to a review list. The allowed gap is a business choice. I do not silently rewrite the scan time, because it decides `ON_TIME` or `LATE`.
6. **Web backend:** The core has no framework code, so a Django command or view only calls it. In production I store one row per package. The database update uses the same key comparison in its condition, so two workers cannot overwrite newer data with older data. The ledger page reads rows in primary key order with a cursor. The database collation must match the required text order.

This is a thin Django command around the core. I did not run it, because Django is not part of the standard library.

```python
# tracking/management/commands/build_ledger.py
from pathlib import Path

from django.core.management.base import BaseCommand, CommandError

from tracking.solution import build_ledger, ledger_to_jsonl

class Command(BaseCommand):
    help = "Print the delivery ledger for a master file and a JSONL event file."

    def add_arguments(self, parser):
        parser.add_argument("master")
        parser.add_argument("events")

    def handle(self, *args, **options):
        try:
            master = Path(options["master"]).read_text(encoding="utf-8")
            with open(options["events"], "rb") as events:  # one bad byte costs one line
                rows = build_ledger(master, events)  # reads one line at a time
        except (OSError, ValueError) as error:
            raise CommandError(str(error)) from error
        self.stdout.write(ledger_to_jsonl(rows), ending="")
```

**Pitfalls:**

- Overwriting the location with each arriving event is wrong, because an old scan can arrive late.
- `<` in place of `<=` at the deadline marks an exact delivery as late.
- Packages with no events disappear if the ledger loops over events. It must loop over the master file.
- Python treats `True` as the integer 1, so JSON `true` needs its own check.
- `json.loads` raises `RecursionError` on a very deeply nested line, and that is not a `ValueError`. The parser catches both.
- A file opened as text raises `UnicodeDecodeError` at the first bad byte, and that stops the whole stream. Read the events as bytes and decode one line at a time.
- Python's `json.loads` accepts `NaN`. The whole number check rejects it.
- Text order differs between stacks. Python compares code points, Java and the default JavaScript sort compare UTF-16 units, and `localeCompare` follows language rules. They agree on plain ASCII IDs except for `localeCompare`.
- If timestamps are ISO strings, parse them into moments in UTC. Comparing the raw text fails when offsets differ.

**How to say it in the interview:**

1. "I will first fix four rules: which time orders scans, what a repeat is, what happens at exactly the deadline, and what an undelivered package shows."
2. "A simple version stores all events and replays them. Its memory grows with the stream."
3. "A row needs only the latest scan and the earliest delivery, so I keep two events per package. Arrival order and exact repeats then do not matter."
4. "I will write four separate parts: parsing, state update, status rule and sorted output. Each one gets its own tests."
5. "Taking in an event is constant expected time, and a ledger costs a sort of the tracking IDs."
6. "I will now run a damaged line, a repeated scan, a late arrival, an exact deadline and a package with no scans."
