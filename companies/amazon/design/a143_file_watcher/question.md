# a143: File watcher for millions of files

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer, full time | **Level:** not stated | **Round:** technical phone screen (first round) | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Sep 2026). The trend guide lists the same Sep 2026 report. The report also carries an "Oct to Dec 2026" season label, which conflicts with its September posting date, so this entry uses September.

**Round context:** The technical part came first and had three questions. The first was easy, the second was a vague design about coordinating robots in a restaurant, and this was the third. The candidate described it as related to Kafka. Two Leadership Principle questions followed, one about a tight deadline and one about finding a root cause. Expect limited time for this design.

## Problem

Design a system that watches millions of files and notices every kind of change to them. The changes are a new file, an edit, a removal, and a rename or move. The system runs all the time, and other services must be able to rely on it for the resulting change events.

Your design should explain five areas:

1. **Collection:** Say how events are gathered when the files are spread over many directories or many machines.
2. **Event contract:** Define the fields of an event, how a file is identified, and what delivery guarantee consumers get.
3. **Imperfect delivery:** Cover lost events, duplicates, events out of order, consumers that fail, and a file that is written again and again in a short time.
4. **Scale:** Show that the design holds for millions of files, a large number of directories and a high rate of change.
5. **Consumer progress:** Show how a consumer knows where it is, continues after an interruption, and reads old events again.

## Examples

The report gives no input and output pairs. The solution published with it suggests this event shape:

```json
{
  "event_id": "uuid",
  "event_type": "CREATE | MODIFY | DELETE | RENAME",
  "file_key": {"filesystem_id": "fs-1", "inode": "12345"},
  "path": "/root/a.txt",
  "old_path": "/root/old-a.txt",
  "version": 42,
  "observed_at": "timestamp",
  "host_id": "host-17",
  "source": "native_watch | reconciliation"
}
```

These small cases were written for this bank and were not in the report. Use them to test a design by hand.

| Case | What happens on disk | What a consumer should conclude |
|---|---|---|
| 1 | `a.txt` is renamed to `b.txt` | The same file has a new path |
| 2 | `a.txt` is written 500 times in one second | The file changed, and the latest state is known |
| 3 | `a.txt` is deleted, then a new `a.txt` is created | The path exists and now belongs to a different file |
| 4 | The network fails for one hour while files change | All final states arrive after the network returns |
| 5 | The watcher process is down while `c.txt` is deleted | The deletion is still reported later |

## Constraints

- The system covers millions of files in many directories, possibly on many machines.
- Change rates can be high, and one file can change many times in a short period.
- Detection is continuous, and consumers must receive the events reliably.
- Consumers need saved progress, recovery and replay of past events.
- The prompt gives no numbers. The candidate may state assumptions about the file system, the deployment, the latency target and the consistency needs.

## Variants

- **Interview report:** The candidate remembered only a short prompt, which was a file watcher that handles millions of files, linked to Kafka. The five areas above come from the fuller version of the question on the same page.
- **Trend guide:** The guide lists only a title about watching files at million-file scale. Its keywords are the file scale and change watching.

No other variant was reported.

## Follow-ups

No follow-up was reported. These practice follow-ups were written for this bank, and answer.md covers each one:

1. How does the design change when the files are on a shared network drive?
2. How does it change when the files are objects in Amazon S3?
3. What happens when someone renames a directory that holds one million files?
4. A security scanner needs every single write. Can you promise that?
5. How does a new consumer start when it has never read any events?
6. Can you give exactly-once delivery?
7. How do you roll out a new agent version to every host?

## Assumptions

- **Deployment:** There are 1,000 managed Linux hosts, and an agent may be installed on each one. Each watched root is on a local disk and belongs to one host.
- **Size:** There are 50 million files in total. The average host has 50,000 files, and the largest has 5 million.
- **Change rate:** The peak is 50,000 raw notifications per second across the fleet, which merge into 10,000 published events per second.
- **Latency:** The p99 target is 2 seconds for create, delete and rename events. It is 10 seconds for edits, because edits wait in a merge window.
- **Delivery:** Delivery to consumers is at least once, and processing is idempotent. Events for one file have a version, so consumers can reject old ones.
- **Consistency:** Consumers converge to the true state of each file. A missed notification is repaired by a scan within about 6.5 hours, and usually sooner.
- **Meaning of an edit:** The main stream reports that a file reached a new state. It does not promise one event per write call.
- **Content:** Events carry metadata only. Consumers read the file content separately if they need it.
- **Replay:** The live log keeps 14 days. An archive keeps older events, and a state snapshot lets a new consumer start without the full history.
- **Identity:** A file is identified by file system, inode and birth time. The path is an attribute that can change.
