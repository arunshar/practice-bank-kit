# l059: Single-machine key-value store that spills to files

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Engineer | level untagged | round onsite system design, 60 minutes | reported Dec 2025 | mentions 3 | listed frequency Low

**Source:** a reported LinkedIn interview (Dec 2025).

## Problem

Design a key-value store that runs on one machine. It has three operations:

- `get(key)` returns the value.
- `put(key, value)` writes the value.
- `delete(key)` removes the key.

The store holds up to 1 billion live keys, and each value is on the order of megabytes. The data must survive a restart. Memory cannot hold all the values, but the index of keys can fit in memory.

The filesystem lets you create files, delete files and append to files. Each file has a maximum size, and about 1 GB is a fair figure. The store must use fewer than 100,000 files in total. Reads are more frequent than writes, and writes arrive in bursts. A crash may lose the writes of the last few seconds.

The round sits between system design and data structure design. You are expected to cover both, with sizes, a write path, a read path and recovery, and also with what sits in memory and what sits in each file. The report warns that many candidates turn the question into a distributed system and lose credit for it.

## Examples

The source shows no examples. The trace below was written for this bank to fix the expected behavior.

| Step | Call | Result |
|---|---|---|
| 1 | `put("a", 300 KB blob A1)` | ok |
| 2 | `put("b", 20-byte value B1)` | ok |
| 3 | `get("a")` | A1 |
| 4 | `put("a", 1 MB blob A2)` | ok |
| 5 | `get("a")` | A2 |
| 6 | `delete("b")` | ok |
| 7 | `get("b")` | not found |
| 8 | the process is killed and restarted a minute later | the store opens again |
| 9 | `get("a")`, then `get("b")` | A2, then not found |

## Constraints

- The store runs on a single machine.
- It holds up to 1,000,000,000 live keys.
- Each value is on the order of megabytes.
- The data persists across restarts.
- Files can only be created, deleted and appended to.
- A file is at most about 1 GB.
- The total number of files stays below 100,000.
- Memory cannot hold all the values. The key index can fit in memory.
- Reads dominate, and writes are bursty.
- Losing the last few seconds of writes in a crash is acceptable.
- The source gives no key size, request rate, latency goal or memory size. Ask for each one.

## Variants

The first variant was reported. The others are practice variants written for this bank.

1. **Range queries (reported):** Callers also need all keys between two bounds, in order.
2. **Index does not fit:** The whole process gets 16 GB.
3. **Very tight memory:** The whole process gets 2 GB.
4. **Memory first:** The store is an in-memory map that moves cold values to files only when it reaches its limit.
5. **Small values:** The average value is 100 bytes.
6. **Strict durability:** An acknowledged write must survive a power loss.

## Follow-ups

Follow-ups 1 to 3 were reported. The rest are likely probes written for this bank.

1. Estimate the size of the in-memory index as 1 billion x (key length + 16 bytes), and justify whether it fits.
2. Compare size-tiered and leveled compaction in terms of write amplification and read amplification.
3. How would you support range queries?
4. How do you reclaim the space of overwritten and deleted values when files are append-only?
5. The process dies in the middle of a write. What does the next start do, and how long does it take?
6. A cleanup job moves a value while a client overwrites the same key. Which one wins, and why?
7. How can a deleted key come back, and how do you prevent it?
8. Many threads read and write at once. Where are the locks?
9. The disk is almost full. What does the store do?
10. How would you test crash safety?
11. The data outgrows the machine. What changes?

## Assumptions

1. **Operations:** The store offers `put`, `get` and `delete` on single keys. It has no transactions across keys.
2. **Key size:** A key averages 32 bytes and never exceeds 1 KB.
3. **Value size:** A value can be up to 1 MB, and the average is 16 KB. This choice matters because the stated limits conflict. Fewer than 100,000 files of 1 GB hold under 100 TB, while 1 billion values of 1 MB need 1 PB. Raise this with the interviewer.
4. **Memory:** The process gets 128 GB. The source says the index fits and gives no number, so this is our choice.
5. **Disk:** The machine has two local NVMe drives of 15.36 TB each.
6. **Load:** The peak is 5,000 puts and 20,000 gets per second. In steady state most puts overwrite existing keys.
7. **Durability:** A put returns after the bytes reach the operating system. The store calls `fsync` at least once a second. A process crash then loses nothing that was acknowledged, and a power loss loses about one second. A `sync` flag gives strict durability to callers who need it.
8. **Consistency:** Operations on one key are linearizable, which means that a read sees the latest completed write.
9. **Append-only:** The store never edits bytes in place. It deletes whole files. At recovery it ignores a torn record at the end of a log.
10. **Scans:** Range queries are not part of the base design. They are a variant.
11. **Losing the machine:** Replication is out of scope. It appears only as a follow-up.
