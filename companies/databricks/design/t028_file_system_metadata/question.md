# t028: Distributed file system metadata layer with strong consistency

**Metadata:** kind system-design | topic ML system design | roles SWE, Infra Eng | level untagged | round phone screen and onsite system design, length not shown | reported May 2026 (last asked 15 May 2026) | difficulty medium | mentions 1 | frequency single report

**Tags shown:** distributed systems, filesystem, storage, data modeling

**Source:** a reported Databricks interview (May 2026).

## Problem

Design the part of a distributed file system that knows which files and folders exist. The file bytes live in a blob store such as S3, and you may use that store as it is. Your job is the layer above it: the tables, the transactions and the rules that keep every reader's view correct.

The system must support these operations:

1. **Create a directory:** A directory can sit inside another directory, to any depth.
2. **List a directory:** The caller sees the files and folders directly inside it.
3. **Put a file:** The caller uploads a new file or replaces an existing one.
4. **Get a file:** The caller downloads the current content.
5. **Delete:** The caller removes one file, or a directory with everything below it.

The system also has three quality goals:

1. **Strong consistency:** This goal matters most. Once a put or a change has succeeded, the next list must show it. The system must also not settle two competing writes by silently keeping whichever came last.
2. **Large files:** Very large files must upload and download efficiently.
3. **Availability:** The service must keep working when some servers fail.

## Examples

The source gives no examples. The cases below were made for this bank, and they only fix the expected behavior.

| Case | Event | Expected result |
|---|---|---|
| List after put | Ana's put of `/data/a.csv` returns success, and then Ben lists `/data`. | Ben sees `a.csv` on his first try. |
| Competing writers | Ana and Ben both read content ID `f1` of `/data/a.csv`, and both upload a replacement. | The first commit succeeds. The second gets a conflict that names the new content ID. |
| Lost reply | Ana's commit succeeds, but the reply is lost, and her client retries. | The retry returns the same result and creates no second version. |
| Read during update | Ben is downloading content `f1` when Ana commits `f2`. | Ben finishes with all the bytes of `f1`. A new get returns `f2`. |
| Large delete | Ana deletes `/logs`, which holds 10,000 folders and 1,000,000 files. | After the call returns, no path under `/logs` resolves. Storage is reclaimed later. |
| Failed upload | A client uploads 40 of 100 chunks and disappears. | No list ever shows the file, and the 40 chunks are removed later. |

## Constraints

- **Given scope:** The blob store exists. Do not spend the round on disks, replication of file bytes or block placement.
- **Focus:** The interviewer wants the schema, the transactions, the metadata handling and the consistency argument.
- **Reported scale:** The source gives no numbers. State your own and confirm them.
- **Time:** The source does not show a length for this question. The other design questions that show a length are listed at 60 minutes.

## Variants

The source reports no variants.

## Follow-ups

The source groups its follow-up questions under six headings.

1. **Data model:** How is the metadata organized? Which database do you choose, and why? What are the partition key and the indexes?
2. **Consistency and CAP:** What makes a list correct right away? What does the design give up under the CAP theorem? How does it differ from an eventually consistent store, which is how the source describes S3?
3. **Delete:** How do you remove a directory that holds other directories? What changes when there are thousands of them? How do you mark files that will be cleaned up later, which the source calls dirty files?
4. **Large files:** When is a file too big for one piece? How do you cut it into chunks, and where do you record each chunk?
5. **Immutability:** Why is stored content never edited in place? How do you keep several versions? How can one person download a file while another person updates it?
6. **High availability:** What happens when the main control node fails, as with the HDFS namenode? What is the active and standby plan? Do you need ZooKeeper or etcd?

## Assumptions

1. **Scale:** The answer assumes 1 billion files, 100 million directories, an average path depth of 6 and a peak of 50,000 metadata operations per second.
2. **File size:** The largest file is 5 TB, and the chunk size is 64 MiB.
3. **Meaning of strong consistency:** Each operation appears to happen at one instant between its call and its reply. A list page shows every put that succeeded before the page was requested.
4. **Long lists:** A list that spans many pages is not one frozen snapshot. A change made between two pages may or may not appear.
5. **Competing writes:** A put must state which content it replaces, or state that the name is new. A mismatch returns a conflict.
6. **Update:** An update replaces the whole file with new immutable content. Append and in-place edits are out of scope.
7. **Recursive delete:** The whole tree becomes unreachable at one instant. Row and blob cleanup runs in the background.
8. **Visibility of uploads:** A file appears in a list only after its commit, never during the upload.
9. **Rename and move:** The source does not list them, so they are out of scope. The answer explains how the schema would support them.
10. **Regions:** Each namespace has one home region with three availability zones.
11. **Permissions:** The service checks access on the directory path. The permission model itself is out of scope.
12. **Local Secondary Index:** The source credits a DynamoDB Local Secondary Index with strong consistency. This bank disagrees, because the base table already offers strongly consistent reads. The answer uses no such index and explains why.
13. **S3 today:** The source treats S3 as eventually consistent. S3 has offered strong read-after-write and list consistency since December 2020, so the answer compares against the older behavior and says so.
