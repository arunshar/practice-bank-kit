# w081: Robotaxi depot with charging, maintenance and rider dispatch

**Metadata:** kind system-design | topic nearest topic, because no topic id covers general system design | roles SWE | level not stated | round onsite system design, 60 minutes | reported month Sep 2025 | mentions 1 | difficulty hard | frequency label: single report

**Source:** a reported Waymo interview (Sep 2025). The source gives four requirements and study notes. It gives no fleet size, no demand figures and no example input. Its topic tags are scheduling, queueing and data modeling.

## Problem

A fleet of self-driving taxis uses one parking depot. The depot has `N` spots. Some have a charger, some are bays for maintenance work, and all others are plain parking spots.

Vehicles leave for trips and come back. Between trips a vehicle may wait, charge or get maintenance. Riders walk up to the exit of the depot, and the system gives each rider the next suitable vehicle.

Design the system that runs this depot. Cover these parts:

1. **Model:** Define the spots, the vehicles and the states that a vehicle can be in. The reported cycle is in service, idle, charging, maintenance and idle again. Each state has limits on how long it lasts and on which resources it needs.
2. **Parking:** Decide which spot a vehicle gets when it returns, and what happens when that kind of spot is full.
3. **Dispatch:** Match a rider with a vehicle. The rider should wait as little as possible, and the fleet must stay charged and maintained.
4. **Metrics:** Define the measures that should steer the policy, and rank them. Cover the rider's experience and the use of the fleet.

## Examples

The source gives no examples. This one was made for this bank.

**Example (one rider arrives):** The trip and the way back together need 5 points of battery. A vehicle must never fall below 20% on the road.

| Vehicle | Where it is | Battery | Time to the exit | Open maintenance flag |
|---|---|---|---|---|
| A | Waiting at the exit | 35% | 0 s | none |
| B | Waiting at the exit | 78% | 0 s | urgent |
| C | Plain spot | 85% | 90 s | none |
| D | Charging for 4 minutes | 45% | 120 s | none |

Say which vehicle you send and why. Then say what changes when the next rider's trip needs 18 points of battery.

## Constraints

- The source gives no numbers. Ask for them, or state your own.
- A spot holds one vehicle, and a vehicle serves one rider group at a time.

## Variants

The source reports no other version. Two practice versions were written for this bank:

1. **Two depots:** A second depot is 10 minutes away.
2. **Riders book ahead:** Half of the riders announce their arrival time 15 minutes before they come.

## Follow-ups

The source says that interviewers often ask item 1. It names items 2 to 4 as cases to cover. The others are ours.

1. Which metric do you optimize first?
2. A vehicle stays in maintenance much longer than planned. What happens?
3. A charging spot stops working. What happens?
4. A rider arrives and no vehicle is suitable. What does the rider see?
5. How many vehicles should stay ready during the peak?
6. What can go wrong when the depot is almost full?
7. How would you test a new dispatch policy?
8. Who plugs the vehicle in, and how does that change the design?

## Assumptions

Each number is a choice made for practice. None comes from the source or from Waymo.

- **Fleet and depot:** There are 130 vehicles and 140 spots: 16 with chargers, 4 maintenance bays and 120 plain spots.
- **Demand:** Riders arrive at random times. The rate is 120 per hour in a 3-hour peak, 60 per hour on average over the day and 10 per hour at night.
- **Trips:** A vehicle needs 40 minutes on average from leaving the exit until it is back. It drives 12 miles in that time and uses 0.4 kWh per mile.
- **Battery:** A battery holds 90 kWh. A session usually runs from 20% to 80%. A charger delivers 100 kW on average in that range, and its maximum is 150 kW. Parking, plugging in and leaving add 5 minutes.
- **Battery floor:** A vehicle must return with at least 20%.
- **Maintenance:** A planned check is due every 5,000 miles and takes 4 hours. Each day, 2% of the vehicles get a sudden flag, and the repair takes 3 hours.
- **Target:** 95% of the riders get a vehicle within 60 seconds during the peak.
- **Order of riders:** The rider who waits longest is served first.
- **Scope:** The system picks vehicles and spots. The vehicle drives itself, and its own software keeps it safe.
