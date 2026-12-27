# w036: Fleet that collects map data

**Kind:** system-design | **Topic:** general system design | **Roles:** software engineer | **Level:** not stated | **Round:** onsite system design | **Reported month:** Sep 2026 (both interviews took place between Apr and Jun 2026) | **Mentions:** 2 | **Source:** a reported Waymo interview (Sep 2026)

## Problem

The interviewer gives one sentence: design a fleet that collects map information.

A fuller version of the prompt reads as follows. Many vehicles carry cameras, LiDAR, GNSS/IMU and other sensors. Each vehicle is sent to collect data in an assigned area. The recorded data must arrive reliably in a pipeline that builds high-definition (HD) maps. Design the system that runs this fleet and moves this data.

Your design should cover these areas:

1. **Entities:** Define the data models for vehicles, tasks, regions, routes and sensor data.
2. **Planning and dispatch:** Explain how a task is created, how an area is divided, how vehicles are chosen, and how work reaches them.
3. **Unreliable vehicles:** Handle vehicles that are offline, weakly connected, interrupted or broken, and handle data that is uploaded twice.
4. **Bulk upload:** Move very large raw recordings with resume, integrity checks, deduplication and traceability.
5. **Live state:** Process vehicle position, vehicle health, task progress and upload progress.
6. **Map pipeline:** Cover quality checks, annotation or fusion, versions and rollback.
7. **Security:** Cover access isolation, audit records and reliable command delivery to vehicles.
8. **Operations:** Cover scaling, observability and the metrics that matter most.

Spend most of the time on service boundaries, storage choices, messaging, recovery from failure and consistency.

## Examples

The source gives no example inputs or outputs.

## Constraints

The source gives no numbers. Fleet size, data volume per vehicle, network quality and freshness goals are all open. Ask about them, or state your own values and continue.

## Variants

No variants are reported. The two reports differ only in detail:

- One report gives the topic in a single sentence.
- The other report says that the interviewer was a specialist and asked only about the team's internal scenarios. The candidate had no background in autonomous vehicles and gave a conventional design, which drew little reaction. The candidate was rejected a week later without feedback and wished they had studied design topics about driving.

The long list under Problem comes from the source page's expanded prompt. Neither candidate wrote that list.

## Follow-ups

The source lists no follow-up questions. The questions below were written for this bank as practice for a specialist interviewer. They are not reported questions.

1. A vehicle has been silent for three hours in the middle of a task. What do you do with the task?
2. How do you know that an area is really covered?
3. A calibration error is found two weeks after the data was used. What do you do?
4. A road closes today. How fast can the map show it?
5. How do you publish a new map while vehicles are driving on the old one?
6. What changes when the robotaxis themselves collect the data?
7. The fleet grows ten times. What breaks first?
8. How do you handle faces and license plates in the images?

## Assumptions

Each open point is resolved here by a choice made for practice. None of these values come from the source or from Waymo.

1. **Fleet size:** The fleet has 1,000 vehicles in about 20 depots, and the design should allow for 10,000 vehicles.
2. **Driving time:** Each vehicle records for 5 hours per day.
3. **Sensor rate:** A vehicle records 50 MB/s after onboard compression.
4. **Drivers:** A trained person is in every collection vehicle. The system assigns work and never controls steering or braking.
5. **Network:** Cellular service averages 20 Mbps and has gaps. Depots have wired networks.
6. **Freshness:** A normal survey should reach a candidate map within 48 hours. A closed road should reach a reviewed alert layer within 15 minutes when the vehicle is connected.
7. **Durability:** No sealed recording may be lost after the vehicle receives a durable receipt.
8. **Accuracy of duplicates:** Two vehicles may collect the same road. The waste is acceptable, and the map must stay correct.
9. **Scope:** The design covers collection, upload, pipeline orchestration and map release. It treats the fusion algorithms as pipeline stages.
10. **Round length:** The reports do not give one. Plan for 45 to 60 minutes.
