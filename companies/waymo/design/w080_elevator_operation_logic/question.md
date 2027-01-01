# w080: Elevator operation logic from one car to a tall building with zones

**Metadata:** kind system-design | topic nearest topic, because no topic id covers general system design | roles SWE | level not stated | round onsite system design, 60 minutes | reported month Apr 2026 | mentions 1 | difficulty medium | frequency label: single report

**Source:** a reported Waymo interview (Apr 2026). The source gives three requirements and study notes. It gives no building size, no traffic figures and no example input. Its topic tags are scheduling, concurrency and object design.

## Problem

Design the logic that operates the elevators of a building. The task grows in three steps.

1. **One car:** Model the requests to go up and down, and model the position and direction of the car. Decide where the car stops next.
2. **Several cars:** A building has `N` cars that share the same floors. When a request comes in, decide which car takes it. The goal is a short wait.
3. **Tall building:** This is the reported follow-up. The floors are split into a low, a middle and a high zone, and a transfer floor called a sky lobby connects them. Design the logic that sends a person from one zone to another zone through the sky lobby.

Show the objects, the state of a car, the decision rule and the messages between the parts. Explain what you measure and what an operator sees on a screen.

The source says that the round rewards a candidate who chooses the rule for one car, defends it, and only then moves on to several cars.

## Examples

The source gives no examples of input or output. Both examples below were made for this bank.

**Example 1 (one car):** The car is at floor 5 and moves up. A rider inside pressed 9. People wait at floor 7 to go up, at floor 8 to go down, and at floor 3 to go up. Say in which order your car stops, and why.

**Example 2 (several cars):** A person at floor 12 wants to go up. Moving one floor takes 2 seconds and a stop takes 8 seconds.

| Car | Floor | Direction | Stops that it must still make |
|---|---|---|---|
| A | 10 | up | 11, 18 |
| B | 13 | down | 9, 6, 3 |
| C | 1 | idle | none |

Say which car should take the call, and give each car's estimated arrival time.

## Constraints

The source gives no numeric limits. State your own numbers, or use the assumptions below.

## Variants

The source reports no other version. Related tasks that were written for this bank:

1. **Destination panel:** A person enters the destination floor in the hall, before a car comes.
2. **Morning rush:** Almost everybody starts at the ground floor within 30 minutes.

## Follow-ups

The source names item 1 as the follow-up of the round, and it names items 2 to 4 as topics to raise. The others are ours.

1. Split a tall building into three zones and route a person from the low zone to the high zone.
2. Which special modes does the system need, such as fire, a reserved car, an overloaded car and a car under repair?
3. Which measures tell you that the system works well, and what does the operator's dashboard show?
4. When may the system change its mind about which car takes a call?
5. Can a person wait forever under your rule?
6. What happens when the central dispatcher fails?
7. Where do the transfer floors go, and why there?
8. How would you test a new dispatch rule before it runs in a real building?

## Assumptions

Each number is a choice made for practice. None comes from the source or from a real building, except where it says so.

- **Building:** There are 30 floors, and floor 1 is the ground floor. Each of floors 2 to 30 has 60 people, so 1,740 people work above the ground floor.
- **Zones:** The low zone is floors 1 to 10, the middle zone is floors 10 to 20, and the high zone is floors 20 to 30. The source suggests this split as practice.
- **Peak demand:** 12% of the people arrive within 5 minutes. The source gives this figure as a common target.
- **Car:** A car plans for 12 riders. It needs 1.6 seconds per floor, 8 seconds for a stop, and 1 second for each rider who gets on or off.
- **Calls:** A hall button gives only a floor and a direction. A button inside the car gives a destination floor.
- **Safety:** Brakes, door locks and speed limits belong to a certified controller in each car. Our software asks for stops and never overrides that controller.
- **Wait:** The wait runs from the button press to the moment a car opens its doors for that direction.
