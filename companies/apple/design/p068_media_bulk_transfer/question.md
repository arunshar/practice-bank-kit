# p068: Bulk transfer of images and video to a GPU cluster

- **Kind:** system-design
- **Topic:** ML system design
- **Roles:** software engineer, machine learning engineer, infrastructure engineer
- **Level:** not tagged
- **Round:** technical screen
- **Reported month:** Aug 2026
- **Mentions:** 1
- **Difficulty:** hard
- **Source:** a reported Apple interview (Aug 2026)

## Problem

A company keeps 200 TB of pictures and video in its own data center. A GPU cluster in the cloud needs that data for training. The move happens once, and it has a deadline of a few days.

Design the move from end to end. Your answer should cover these six points:

1. Ask the questions that could change the design. They concern how often the move happens, where the data sits, what receives it, which links exist and how much time is allowed.
2. Work out whether a link of 1, 10 or 100 Gbps can meet the deadline. Give the time at line rate and the time at a realistic efficiency.
3. Choose between sending the data over a network and shipping a physical storage appliance. Compare the money, the elapsed time and the effect on the production network.
4. Handle two file shapes, because the data holds a few very large videos and also millions of small images. Explain what each shape does to metadata work and to I/O.
5. Make the transfer safe and restartable. Cover encryption, checksums, resuming after a failure and chunks that can be sent twice without harm.
6. Land the data in object storage, so that preprocessing, inference and training can each read it without depending on the transfer. No single compute machine may be the lasting home of the data.

Then extend the design in two directions. The first is a pipeline that keeps bringing in new data. The second is an input pipeline that feeds the GPUs.

## Examples

The data size converts to bits as 200 TB = 1.6 x 10^15 bits. The report gives these rounded transfer times:

| Link | Time at line rate | Time at about 70% of line rate |
|---|---|---|
| 1 Gbps | 18.5 days | 26 days |
| 10 Gbps | 1.85 days | 2.6 days |
| 100 Gbps | 4.4 hours | 6.3 hours |

For a harder drill, cover the table and derive the six times yourself.

## Constraints

- The corpus is 200 TB of mixed images and video.
- The source is on premises, and the consumer is a GPU training cluster in the cloud.
- The base problem is a single move that must finish within a few days.
- The landing place is object storage.
- The data must be encrypted while it moves and while it is stored, and it must stay inside a private network boundary.
- Integrity must be checked, and a failed transfer must resume without starting again.
- The prompt does not fix the link speed, the exact deadline, the file counts or the GPU count.

## Variants

- **One-time move:** This is the base problem above.
- **Recurring ingestion:** New media keeps arriving. Put an event notification or a queue between object storage and the workers, so that processing can retry and scale by itself.
- **Slow link:** The available network would take longer than shipping. Draw the path that uses encrypted appliances.
- **Fast dedicated link:** The bandwidth is enough. Draw the path that uses parallel multipart upload.

## Follow-ups

The source reports one follow-up topic, which has two parts:

1. The data has landed. How do you keep the GPUs busy? Cover offline preprocessing, sharded training formats, streaming reads, prefetch, parallel decoding and shuffling.
2. Training is slower than expected. How do you tell whether the network, the CPU or the GPU is the bottleneck?

The questions below are practice follow-ups written for this bank:

3. The measured rate is only 4 Gbps after the first six hours. What do you do?
4. The 10 Gbps link also carries production traffic. How does the plan change?
5. A source file is edited while the copy is running. What ends up in the cloud?
6. How do you prove to an auditor that all 200 TB arrived intact?
7. The link is 100 Gbps, but the copy is still slow. Where do you look?
8. One person asks for their images to be deleted after the shards are built. What happens?

## Assumptions

The source leaves these points open, so the choices below belong to this bank.

1. **Units:** TB, GB and MB are decimal, and a byte is 8 bits.
2. **Deadline:** "A few days" means 4 days, or 96 hours, from the start of the copy to a verified landing.
3. **Link:** A dedicated 10 Gbps private link already exists. The other two speeds are analyzed as well.
4. **Efficiency:** About 70% of line rate is a planning value. A rehearsal replaces it with a measured value.
5. **Data mix:** Video is 140 TB in 70,000 files of about 2 GB each. Images are 60 TB in 20 million files of about 3 MB each.
6. **Round trip:** The network round trip between the source and the cloud region is 50 ms.
7. **Source state:** The source can serve a read-only snapshot, so files do not change during the copy.
8. **Appliances:** No appliance is on site. Each unit holds about 80 TB of usable data, and the full cycle takes about 5 to 9 days.
9. **Cluster:** The training cluster has 256 GPUs in 32 machines, and it sits in the same region as the bucket.
10. **Finish line:** The deadline covers landing and verification. Preprocessing starts early on verified data, but it may finish later.
11. **Recurring volume:** The recurring version brings in 2 TB of new media per day.
12. **Source cleanup:** The original stays read-only for 30 days after verification. Its deletion is a separate decision.
