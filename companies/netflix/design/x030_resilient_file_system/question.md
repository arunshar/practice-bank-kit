# x030: File system that recovers after a crash

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer (the guide places it with Member, Commerce and Games, and the report does not name its team, although one commenter guessed Data Platform) | **Level:** not stated | **Round:** technical phone screen, discussion only (the guide lists it as a 60-minute problem solving round) | **Difficulty:** untagged | **Reported month:** Dec 2025, Apr 2026 (guide) | **Mentions:** 2 (the guide counts crash recovery and versioned file systems together, so this count may overlap with x009)

**Source:** a reported Netflix interview (Dec 2025) and the trend guide (Apr 2026). The candidate reported a very broad prompt, a talk with no code and two follow-up themes. The candidate loosely based the answer on the public snapshot array problem. The candidate passed and heard the next day. A manager interview came next.

## Problem

Design a file system that does not lose file contents when the system crashes. After a restart, users must be able to get their files back.

Your answer should cover these parts:

1. Describe the architecture, and explain what each component does.
2. Explain how a write becomes safe, and explain what recovery does after a crash.
3. Find the bottlenecks, and say how you would remove them.
4. Say what must change before the design can run in production.

The prompt is vague on purpose, and nobody asks for code. You must supply the meaning of "crash", the promise made to a writer and the scale. Confirm each one with a small example before you draw anything.

## Examples

The source gives no example. These cases were written for this bank, and they use the rules in the Assumptions list.

| Case | What happens | Expected state after restart |
|---|---|---|
| Acknowledged write | A client writes `"v1"` to `/a.txt` and gets a success reply. The power then fails. | `/a.txt` holds `"v1"`. |
| Write with no reply | `/a.txt` holds `"v1"`. A client writes `"v2"`, and the power fails before the reply. | `/a.txt` holds all of `"v1"` or all of `"v2"`. It never holds a mix. |
| Retry after a crash | The client above sends the same request again with the same request id. | `/a.txt` holds `"v2"`, and exactly one new version exists. |
| Rename | A client renames `/tmp` to `/final`, and the power fails before the reply. | Exactly one of the two names exists, and it has the full contents. |
| Old version | `/a.txt` has versions 5 (`"v1"`) and 9 (`"v2"`). A client reads it as of version 7. | The read returns `"v1"`, because 5 is the newest version that is not after 7. |
| Crash during recovery | The machine fails again while it replays its log. | The next recovery reaches the same final state. |

## Constraints

- The source gives no scale, latency target or durability target.
- File contents must be recoverable after a system crash.
- The round is a discussion, so the design must be explained clearly without code.
- The working numbers for this bank are in the Assumptions list.

## Variants

- **Reported prompt:** The candidate was asked for crash recovery of file contents and nothing more specific.
- **Guide title:** The guide groups the question with versioned file systems. Its keywords are the snapshot array idea and crash recovery. Prepare to keep old versions and to read a file as of an earlier point.
- **Coding form:** x009 (versioned_file_system) asks for an in-memory file system with versions, and its follow-ups can move to persistence and scale. This question is the design side of that talk.

## Follow-ups

These two come from the source:

1. Where are the bottlenecks, and how do you remove each one? The interviewer asked many questions on this theme.
2. How does the design change for a production deployment?

These practice follow-ups cover gaps that the source leaves open:

3. What exactly does the disk promise when a write returns, and when a flush returns?
4. What happens if the machine crashes at each step of a write?
5. How does recovery tell a half-written log tail from damage to old log records?
6. How do you keep versions, take a snapshot and delete old data safely?
7. Is RAID enough? How does it differ from replication and from a backup?
8. How do you survive the loss of a whole machine or data center?
9. What do you do when a flush call returns an error?
10. How do you prove that recovery works?
11. How would you support many small random writes?

## Assumptions

1. **Crash:** A crash means a process failure, a kernel failure or a power loss. The disk survives in the first design. The production design also survives the loss of a disk, a machine or one zone.
2. **Promise:** A success reply means that the write is durable. An acknowledged write is never lost in a crash.
3. **Atomicity:** Each write, rename or delete happens completely or not at all. A write may cover several ranges of one file.
4. **Buffered mode:** A client may ask for a faster mode that replies from memory. A crash can then remove any write made after the last successful `sync` call.
5. **Scale of one volume:** A volume holds 4 TB of live data in files of 1 MB on average, which is 4 million files.
6. **Traffic of one volume:** Writes average 200 per second and peak at 2,000 per second. Reads peak at 10,000 per second. Each request moves 64 KB on average.
7. **Production scale:** The full service holds 1 PB of live data in 250 volumes.
8. **Versions:** Every write makes a new version. The system keeps 7 days of history, and it also keeps named snapshots until a user deletes them.
9. **Latency targets:** A durable write takes under 10 ms at the median in production.
10. **Recovery targets:** One machine is ready within 60 seconds after a restart. In production, another replica takes over within 15 seconds, and no acknowledged write is lost.
11. **Access:** Users call a library or a service API. Full POSIX behavior, such as shared memory maps and byte-range locks, is out of scope.
12. **Hardware:** Storage is NVMe flash. A flush takes about 1 ms, which is a cautious planning number that should be measured.
13. **Rename:** A rename is atomic inside one volume. A move between volumes is a copy followed by a delete.
