# p072: Transform a 300 GB JSON array on one small machine

**Kind:** system-design | **Topic:** ML system design | **Roles:** Software Engineer on an ASE Data team, also filed under Data Engineer | **Level:** not stated | **Round:** technical phone screen, one hour, shared with a coding task | **Difficulty:** untagged, but the candidate found the hour very hard | **Reported month:** Jul 2026 | **Mentions:** 1 in the trend table, and other candidates replied that they had the same round

**Source:** a reported Apple interview (Jul 2026).

## Problem

You have one machine and one very large file. The file contains a single JSON array, and the elements are not separated by newlines. Design a system that applies a transformation to this data on that machine.

Your design should cover four parts.

1. Explain how the machine transforms the JSON.
2. Explain how a user submits the work as a job.
3. Define the interface of the service that runs the job.
4. Say what you would monitor.

## Examples

The report gives no example. The small case below was made for this bank, and it only shows the shape of the data.

Input file, all on one line:

```json
[{"id":1,"user":{"name":"Ana"},"tags":["a","b"]},{"id":2,"user":{"name":"Bo"},"tags":[]}]
```

A sample transformation keeps `id`, lifts `user.name` to the top level, and replaces `tags` with its length:

```json
{"id":1,"name":"Ana","tag_count":2}
{"id":2,"name":"Bo","tag_count":0}
```

## Constraints

- The machine has 16 GiB of RAM.
- The machine has 8 CPU cores.
- The input file is 300 GB.
- The top-level value is one JSON array with no newline between elements.
- The report does not give the disk type, the element size, the transformation, the output format or a deadline.

## Variants

The reports describe one version of the problem. They differ only in how the hour was split.

- **Coding first:** The candidate spent about 35 minutes on the word lookup task (p037). About 20 minutes went to this design, and the last five minutes were for questions.
- **Design first:** The candidate finished the design and had about 10 minutes left for the coding task.

These extra variants were written for this bank and were not reported.

- The transformation needs a sort, a group-by or a removal of duplicates.
- The input is compressed with gzip.
- The input is in object storage and not on the local disk.
- One element is larger than memory.
- The output must be one JSON array in the original order.

## Follow-ups

The reported follow-ups are the last three parts of the prompt.

1. How does a user submit the job?
2. What does the service interface look like?
3. Which signals do you monitor?

These likely follow-ups were written for this bank.

4. How do you use all 8 cores when the file has no line breaks?
5. What happens if the process dies after 200 GB?
6. What happens when one element is malformed?
7. How do you prove that no element was lost or repeated?
8. What changes if you get ten machines, or 100 files a day?

## Assumptions

- **File size:** The report writes the size as "300G". This entry uses 300 GB, which is 300 x 10^9 bytes.
- **Transformation:** It is a pure function of one element. It returns zero, one or many output records. The answer treats sorts and group-bys as a follow-up.
- **Element size:** The average is 1 KB, so the array holds about 300 million elements. The configured limit for one element is 256 MiB.
- **Output format:** The output is a set of compressed files with one JSON record per line. The file numbers keep the input order.
- **Disk:** The input is on a local NVMe disk that reads at 2 GB/s and writes at 1 GB/s. The disk has room for the output. The answer also gives times for slower disks.
- **Encoding:** The file is valid UTF-8 JSON and is not compressed.
- **Input changes:** Nobody modifies the file while the job runs. The service checks this.
- **Deadline:** The job is a batch job. Finishing within one hour is good enough.
- **Load:** The machine runs one transform job at a time, and other jobs wait in a queue.
- **Users:** The callers are internal engineers. They choose a reviewed transform by name and version, and they do not upload code.
