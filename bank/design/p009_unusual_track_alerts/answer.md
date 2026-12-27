# Answer: alert service for unusual vehicle tracks

## Assumptions

These numbers are assumptions for the exercise. I would confirm them with the agency first.

- All 50,000 vehicles can be active at once, and each sends one ping every 5 seconds.
- One stored ping takes about 100 bytes. It holds a vehicle id, a device time, a sequence number, a position, a speed, a heading and an accuracy value.
- Traffic can reach 3 times the normal rate when vehicles reconnect and send stored pings.
- Ten dispatchers work at any time, and one alert takes 3 minutes to handle.

## Estimates

**Traffic:** 50,000 vehicles / 5 seconds = 10,000 pings per second. The peak is 30,000 pings per second. At 100 bytes each, this is 1 MB per second on average and 3 MB per second at the peak.

**Raw storage:** 10,000 pings per second * 86,400 seconds = 864 million pings per day. This is 86.4 GB per day and about 2.6 TB for 30 days, before compression and copies. Three copies need about 7.8 TB.

**Live state:** Detection needs about 10 minutes of history. That is 120 pings per vehicle, or 12 KB. For 50,000 vehicles this is 600 MB, which fits in the memory of a small cluster.

**Dispatcher capacity:** One dispatcher handles 20 alerts per hour. Ten dispatchers handle 200 alerts per hour, or 4,800 per day. I would plan for half of this, 2,400 alerts per day, because dispatchers have other work.

**What this means for false alarms:** Suppose that the service judged each ping separately and was wrong on only 1 ping in 10,000. It would create 86,400 false alerts per day. That is 36 times the planned budget. The service must therefore judge episodes of behavior and must not judge single pings. This estimate shapes the design more than the traffic does.

## Main components

```text
vehicles -> gateway -> durable log (partitioned by vehicle id)
                         |-> archive writer -> raw store (30 days)
                         |-> track processor (state per vehicle)
                               |-> stage 1: simple rules
                               |-> stage 2: model score
                               v
                         alert manager -> alert database -> dispatcher screen
                               ^                               |
                               |------- useful / not useful ---|
```

**Gateway:** It checks the identity of the device and the format of the ping, adds the arrival time, and writes to the log. It confirms the ping to the device only after the log has stored it.

**Durable log:** The key is the vehicle id. All pings of one vehicle go to one partition, so one worker sees them in arrival order. With 60 partitions, the average load is about 167 pings per second per partition. Spare partitions allow growth without a new key layout.

**Track processor:** It keeps the recent track, the planned route and the current episode of each vehicle. It saves its state and its log position together at regular times. After a crash, another worker loads the saved state and replays the log from that position.

**Alert manager:** It joins repeated evidence into one alert, applies priorities and stores the history of each alert.

## Detection logic

**Stage 1, simple rules:** These rules run on every ping, and they are cheap.

- The speed between two pings is higher than any vehicle can reach.
- The vehicle has stayed within 30 meters for more than 5 minutes, it is on a road lane, and it has no planned stop there.
- The distance to the planned route is more than 300 meters.
- No ping has arrived for 2 minutes.

**Stage 2, model score:** The model compares the last 10 minutes with normal tracks for the same vehicle type, road type and hour. It runs once per minute for each vehicle, and at once when a stage 1 rule fires. The scheduled runs need 50,000 / 60 = about 833 scores per second. If one score takes 5 ms of processor time, this needs about 4.2 processor cores. I would provide three times this amount for peaks.

**Persistence:** An alert opens only when the evidence lasts. For example, 3 of the last 4 checks must agree. An impossible jump uses a stricter rule, because one bad satellite reading can cause it. The jump must be confirmed by later pings at the new place.

Persistence adds delay. If checks run each minute, 3 checks need at least 2 minutes of behavior. The 30-second limit starts at the ping that completes the evidence, so this wait is part of the definition of the event. I would explain this to dispatchers in clear words.

## The life of an alert

An alert has the states `open`, `acknowledged`, `resolved` and `expired`. Its key is the vehicle id, the alert type and the start time of the episode. The alert manager writes with this key and updates the same row when the evidence repeats. A replay of the log therefore cannot create a second alert.

After an alert is resolved, the same vehicle and type stay quiet for a set period, unless the severity rises. Each alert shows its reason, a short map of the track, the rule or model version, and the time of the last ping.

## Late, repeated and missing pings

**Repeated pings:** The pair of vehicle id and sequence number identifies a ping. The processor keeps the recent numbers for each vehicle and ignores a number that it has already seen.

**Small disorder:** The processor waits up to 10 seconds of device time before it treats a gap as final. This leaves about 20 seconds of the 30-second limit for scoring and delivery.

**Stored pings after an offline period:** These pings go to the archive and to a separate slow path. The slow path can add a note such as "this vehicle stopped for 40 minutes while it was offline". It does not open an urgent alert for a situation that has already ended. A separate path also keeps the reconnect peak away from live scoring.

**Missing data:** Silence is its own state. The screen shows "no data since 14:05" and never shows "normal" for a silent vehicle. If many vehicles in one area go silent together, the service opens one network alert for the area.

**Wrong device clocks:** The gateway compares the device time with the arrival time. It marks a device whose clock differs by more than a set limit, and rules that depend on time do not trust that device.

## Trade-offs

- **Stream state or a database query per ping:** State in the worker avoids 10,000 database reads per second. The cost is a more careful recovery procedure. I choose worker state because the state is small.
- **Rules or a model:** Rules are easy to explain and quick to change. A model finds unusual combinations and is harder to explain. I would release the rules first, and use their feedback as labels for the model.
- **Early or certain alerts:** A shorter persistence window finds problems earlier and creates more false alarms. I would set it separately for each alert type, based on the cost of a delay.
- **Exactly one alert or no lost alert:** The service delivers updates at least once and makes repeated writes harmless. A repeated update is acceptable, and a lost alert is not.

## Failure cases

- **A worker crashes:** Its partitions move to another worker. If state is saved every 30 seconds, one partition of 167 pings per second has about 5,000 pings to replay. A worker that processes 5,000 pings per second per partition catches up in about 1 second after it loads the state. The time to notice the crash is usually longer, so I would test the full recovery against the 30-second limit.
- **The model service fails:** Stage 1 rules continue, and the screen shows that only the rules are active.
- **The alert database is down:** The processor keeps its place in the log and retries. Alerts arrive late, and none are lost while the log keeps the data.
- **The planned routes are out of date:** Many vehicles leave their "route" at once. A limit on the alert rate per rule catches this, pauses the rule for the screen and warns the engineers.

## Monitoring and release

I would monitor these values:

- the delay from the completing ping to the alert, at the median and the 99th percentile
- the share of vehicles with fresh data
- alerts per hour by type and region
- the share of alerts that dispatchers mark as useful
- the age of the oldest unprocessed ping in each partition

A new model first runs in shadow mode. It reads live data and stores its alerts, and dispatchers do not see them. The team compares its alert count with the budget and reviews a sample of the alerts on which the old and new versions disagree. The model then goes to one region before it goes to all regions. Every stored alert has a version, so a rollback is one configuration change.

Feedback covers only the alerts that were shown. I would also review a random sample of tracks without alerts each week, because otherwise nobody measures the missed problems.

## Follow-up answers

**1. A storm:** The model must compare a vehicle with other vehicles nearby at the same time. If most of them slow down, a slow vehicle is not unusual. The alert manager also groups alerts by area and cause. Dispatchers see one event, "slow traffic in the north region, 10,000 vehicles", and the list behind it. Safety alerts such as a stop in a live lane keep their own priority and are not hidden by the group.

**2. A fleet of 2,000,000 vehicles:** This is 40 times larger. Traffic becomes 400,000 pings per second, raw storage becomes about 104 TB for 30 days before copies, and state becomes 24 GB. The log and the processors scale by adding partitions and workers. People fail first. At the same alert rate, 2,400 alerts per day become 96,000. The larger service needs grouping, automatic handling of simple cases and more dispatchers.

**3. Proof of few misses:** Use three sources that do not depend on the service. Compare alerts with independent records such as repair calls and accident reports. Review a random sample of quiet tracks. Insert recorded problem tracks into the test stream and measure how many are found. Report each result with its sample size and an uncertainty range.

**4. Privacy:** Collect positions only during work shifts. Limit raw track access to roles that need it, and log each access. Delete raw pings after 30 days with an automatic job. Keep only the short track piece that explains an alert for the 2-year period. Do not use the alerts to rate drivers without a separate decision that involves the drivers and the legal team.

## Pitfalls

- Reporting accuracy per ping hides the number of false alerts per day.
- Partitioning by region moves a vehicle between workers at each border and breaks its state.
- Using the arrival time for speed calculations creates false jumps when a network delay ends.
- Treating silence as normal behavior hides the most serious cases.
