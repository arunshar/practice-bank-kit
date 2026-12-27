# k025: Design blob storage on the Moon

**Kind:** system-design | **Topic:** ML system design | **Roles:** untagged, treated as SWE | **Level:** untagged | **Round:** system design | **Difficulty:** untagged | **Reported month:** May 2026 | **Mentions:** 1

**Source:** a reported Coinbase interview (May 2026). The source gives only a title, a count of 1 and two keywords, which are distributed storage and latency. It also puts a question mark after the title, so the topic itself is not confirmed. Everything beyond that is this bank's reading of the task, and the text below marks it as such.

## Problem

Design a service that stores blobs, and place the storage on the Moon. A blob is an opaque file, such as an image, a backup or a ledger archive. The service does not look inside it.

The source states nothing more. This bank fills in the standard blob storage task:

1. **Upload:** A client sends bytes under a name, and the service keeps them.
2. **Download:** A client gives the name and gets the same bytes back.
3. **Delete:** A client removes the blob, and later downloads no longer find it.

The two keywords point at the hard parts. The storage must be distributed so that it survives hardware loss, and every exchange between Earth and the Moon has a delay that no engineering can remove. You are designing the storage service itself, so an existing object store is not a building block on the Moon.

## Examples

The source shows no example. These cases were constructed for this bank, and they fix the expected behavior. Bucket `archive` has its home on Earth, and bucket `rover` has its home on the Moon.

| Case | Request | Expected result |
|---|---|---|
| Upload from Earth | `PUT /archive/a.bin`, 1 MB | 200 in about 100 ms with `placement: IN_TRANSIT`, after three copies are safe on Earth |
| Upload that waits for the Moon | The same call with `x-wait: moon` | 200 with `placement: MOON` after about 3 s on an idle link, or 202 if the link is slow or down |
| Read after write | `GET /archive/a.bin` from Earth right after the first reply | 200 with exactly those bytes, served from Earth |
| Cold read | `GET` from Earth for an object that is only on the Moon | 200, with the first byte after about 2.7 s |
| Cold read in an outage | The same call while the link is down | 503 with `Retry-After`, or 202 if the client asked for a background restore |
| Local read | `GET /rover/scan7` from a lunar client | 200 in milliseconds, even while the link is down |
| Delete | `DELETE /archive/a.bin`, then `GET` from Earth | 204, then 404 |
| Delete seen from the Moon | A lunar `GET` 1 s after that delete | It may still return the old bytes, and the reply states how old its view is |

## Constraints

The source shows no numeric limits. The physical limits below are facts, and the workload limits are in Assumptions.

- The mean distance is about 384,400 km. Light needs about 1.28 s one way and 2.56 s for a round trip.
- The distance changes, so the round trip varies from about 2.4 s to 2.7 s.
- One lunar night lasts about 14.75 Earth days, or 354 hours. Solar panels give no power during that time at most sites.
- The Moon has no thick atmosphere, so electronics see more radiation and heat can leave only through radiators.
- Nobody can swap a failed disk between supply missions.

## Variants

The source reports no variants. These are readings that an interviewer could intend, written for this bank.

1. **Remote archive:** All clients are on Earth, and the Moon is an off-planet backup. Reads are rare, so the latency matters less.
2. **Local store:** All clients are on the Moon. The task becomes a normal blob store with harsh limits on power, mass and repair.
3. **Both sides:** Clients on Earth and on the Moon share data. This is the hardest reading, and the answer file uses it.
4. **Plain blob store:** The Moon is only a story, and the interviewer wants the standard design with one very slow link.

## Follow-ups

The source reports no follow-ups. These are likely ones, written for this bank.

1. Why not run one consensus group across Earth and the Moon?
2. How do you make a cold read feel faster?
3. What happens when the link is down for a day?
4. Two clients, one on each side, write the same key. Who wins?
5. How do you handle a 100 GB upload?
6. How does the design change if the site has only solar power?
7. A storage site on the Moon is destroyed. What do you do?
8. How do you load the first few petabytes?
9. How do you know that the bytes on the Moon are correct?
10. How would the design change for Mars?
11. How would you test this before launch?

## Assumptions

Each value was chosen for this bank, because the source leaves it open.

1. **Clients:** Most clients are on Earth. A lunar base, rovers and instruments also read and write.
2. **Purpose:** The Moon holds the main copy of the bytes. Earth holds a cache and a copy of the metadata. A bucket can also ask for a full second copy on Earth.
3. **Object size:** The mean is 1 MB. The largest object is 5 TB.
4. **Traffic:** Earth uploads 10M objects per day, and lunar clients upload 5M. Earth clients read 100M objects per day. The peak is 3 times the average and lasts 4 hours.
5. **Link:** The planned link carries 10 Gbps down to Earth and 2 Gbps up to the Moon. Weather, coding and control traffic leave 70% of that for data. This is an ambitious number. A 2013 laser test from lunar orbit reached 622 Mbps down and 20 Mbps up.
6. **Site:** The store sits on the near side, away from the poles, so Earth is always in the sky. At least three ground stations are spread around the Earth.
7. **Power:** The base supplies continuous power, for example from a fission reactor. Follow-up 6 covers solar power.
8. **Supply:** A mission arrives about every 6 months.
9. **Mutability:** Stored bytes never change. An overwrite creates a new version.
10. **Ownership:** Each bucket has one home, Earth or the Moon. The home orders all writes to that bucket.
11. **Consistency:** A client on the home side always reads its own finished writes. The other side sees them after at least 1.28 s, and later during an outage.
12. **Durability:** The design target is 11 nines per object per year against independent disk failures.
13. **Delete:** The object disappears at the home at once. Its bytes become unreadable within 30 days.
14. **Out of scope:** The rocket, the radio hardware, billing and a file sync client are out of scope.
