# g006: Train or flight schedule reachability with timed connections

**Metadata:** kind coding | topic shortest paths and grid search | roles SWE | level L4 onsite, new grad, 2027 summer intern | round phone screen and onsite coding | reported Oct to Dec 2026, last asked Nov 2026 | mentions 3

**Sources:** a reported Google interview (Nov 2026, L4 onsite), plus reports of the same prompt framed as flights in new-grad and 2027 summer intern interviews. In the L4 report this question was one of only two onsite rounds, and the other round was the LLM review-ingestion design question (g086).

## Problem

You are given a timetable of trains. Each train is a record with a starting station, an ending station, a departure time and an arrival time. You are also given a source station and a destination station. A traveler begins at the source and may ride any sequence of trains. The traveler may board a train only when that train leaves from the station where the traveler currently stands, and only when it leaves no earlier than the moment the traveler got there. Return whether the traveler can reach the destination.

The flight version is the same problem. Each flight has an origin, a destination, a departure time and an arrival time, and a connecting flight must leave after the previous flight lands.

The trap is that plain graph reachability over stations is wrong. A route can exist on the map while the timing makes it impossible, so the search must track the time at which the traveler reaches each station.

## Examples

**Example 1:** trains = [("A","Y",1,20), ("A","Y",2,5), ("Y","B",6,9)], source "A", destination "B". The answer is true. The first A to Y train arrives at 20, which is too late for the Y to B train at 6. The second A to Y train arrives at 5, so the traveler can catch the train at 6 and reach B at 9.

**Example 2 (practice-page JSON form):** {"trains": [["A","Y",1,20],["A","Y",2,5],["Y","B",6,9]], "source": "A", "destination": "B", "start_time": 0}. The output is the single line true.

**Example 3 (the trap):** trains = [("A","Y",1,20), ("Y","B",6,9)], source "A", destination "B". Station-level search says yes, but the correct answer is false.

## Constraints

- The number of trains is between 0 and 200000.
- Station names are non-empty strings of at most 100 characters.
- Times are integers with 0 <= departure <= arrival <= 10^9, and 0 <= start_time <= 10^9.
- Duplicate trains and several trains between the same pair of stations are allowed.
- The schedule is not sorted.

## Variants

**Flight framing:** The records are flights with origin, destination, departure and arrival. The algorithm does not change.

**Strict connection rule:** A connecting train must depart strictly after the arrival. With integer times this equals a minimum transfer time of 1.

**Start time:** The traveler is at the source from a given start_time, and trains that leave earlier cannot be used.

**Minimum transfer time (natural extension):** Each connection needs at least c time units between arrival and the next departure.

**Return the answer, not just a yes or no (natural extension):** Report the earliest arrival time at the destination, or the list of trains in one earliest itinerary.

## Follow-ups

**Minimize total waiting:** Among all feasible itineraries, return the smallest total waiting time. Each connection contributes the next departure minus the previous arrival. Explain why the search state needs the arrival time and not only the station.

**Interviewer probes seen in the hints:** Clarify whether a departure equal to the arrival time counts as a valid connection. Explain the choice between a Dijkstra-style earliest-arrival search and a single pass over trains sorted by departure.

## Assumptions

**Equal-time transfers:** The base problem allows a transfer when the departure equals the arrival, which follows the practice version. The strict rule from the original wording is handled as a variant with a minimum transfer time of 1. The two sources disagree here, so ask the interviewer first.

**Start time:** The traveler is at the source from start_time, which defaults to 0. A train from the source is usable when its departure is at least start_time.

**Waiting:** Waiting at any station is unlimited and free for feasibility.

**Trains:** Each train is directed and runs once. A traveler cannot leave the listed trains to walk or take other transport.

**Transfer time:** There is no extra transfer time in the base problem.

**Source equals destination:** The answer is true, the earliest arrival is start_time, and the minimum total wait is 0.

**Waiting at the source:** In the waiting follow-up, time spent at the source before the first train does not count, because only connections contribute waits.

**Input and output:** The practice form takes a JSON object with trains, source, destination and an optional start_time. It prints one lowercase line, true or false.
