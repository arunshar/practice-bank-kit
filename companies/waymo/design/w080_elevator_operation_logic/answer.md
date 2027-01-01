# w080 answer: Elevator operation logic from one car to a tall building with zones

**The short version:** I build three layers. Each car runs a small state machine that keeps its direction while there is work ahead and turns when there is none. A dispatcher for a group of cars gives each hall call to the car with the lowest added delay, and it may change that choice until the car is committed. A router above the groups splits a trip between zones into two rides that meet at a transfer floor. Safety functions stay in the controller of each car, so the building keeps working when the dispatcher fails.

**How to use 60 minutes:** Spend 5 minutes on questions, 5 on scale, 15 on one car, 15 on several cars, 10 on zones, 5 on failures and 5 on monitoring. The source says that the round rewards a candidate who settles the rule for one car before talking about several cars.

All sizes are practice assumptions from `question.md`.

## **Clarify:**

| Question | Assumed answer | Why it matters |
|---|---|---|
| What does a hall button tell us? | The floor and the direction, without the destination | The dispatcher must guess the trip length |
| What do we optimize? | Average wait, with a limit on the longest wait | Average alone can leave one person waiting very long |
| What traffic do we expect? | Morning rush up, evening rush down, mixed traffic in between | Each pattern prefers a different parking plan |
| Is there a limit on riders per car? | Yes, the plan uses 12 | A full car must skip calls, and that affects fairness |
| Do we control motors and doors? | No, we ask a certified controller for a stop | It keeps our software out of the safety path |
| Are the zones and the sky lobby fixed? | Yes, they are part of the building | They decide the shafts, which cannot change later |

**In scope:** choice of stops, choice of car, routing between zones, modes and monitoring.

**Out of scope:** motor control, brakes, door sensors and the design of the cabin.

## **Scale:**

**Demand:** The peak is 12% of the people in 5 minutes. That is 0.12 x 1,740 = 209 people in 5 minutes, or 0.7 people per second.

**One car in the morning rush:** A car fills at floor 1 with 12 riders, serves `N` floors above and comes back. Assume that each rider picks any of the 29 floors with equal chance.

```
expected stops        S = N x (1 - (1 - 1/N)^12)              = 9.97
expected top floor    H = N - sum of (i/N)^12 for i < N       = 27.2 floors above the lobby
round trip            2 x H x 1.6 s + (S + 1) x 8 s + 2 x 12 x 1 s
                      = 87.1 + 87.8 + 24                      = 198.9 s
riders in 5 minutes   300 x 12 / 198.9                        = 18.1 per car
cars needed           209 / 18.1 = 11.5                       = 12 cars
time between cars     198.9 / 12                              = 16.6 s
```

Stops cost as much time as travel does. That is the reason for zones: fewer floors per car means fewer stops.

**Computing load:** A group of 12 cars sees at most 2 hall calls per floor, so at most 58 at once. One planning pass scores 12 x 58 = 696 pairs. If one score looks at 30 stops, that is about 21,000 simple steps. One pass per second is a tiny load for one processor.

**What the numbers say:** This is a problem of correct state and good rules. It does not need a large distributed system.

## **API:**

The parts talk through small messages. Every message has an id and a sequence number, so a repeated message does no harm.

```
hall panel -> dispatcher   HallCall   {call_id, floor, direction, time}
hall panel -> router       TripRequest {trip_id, from_floor, to_floor}      (destination panel only)
car        -> dispatcher   CarStatus  {car_id, seq, floor, direction, doors, load_kg, stops[], mode}
cabin      -> car          CarCall    {floor, time}
dispatcher -> car          SetHallStops {car_id, plan_version, [(floor, direction), ...]}
car        -> dispatcher   StopServed {car_id, floor, direction, time}
operator   -> dispatcher   SetMode    {car_id or group_id, mode, operator_id, reason}
```

`SetHallStops` carries the full list for the car and a plan version. The car ignores an older version, so a late message cannot bring back an old plan.

## **Data model:**

| Object | Fields | Owner |
|---|---|---|
| `Car` | id, group, floor, direction (up, down, idle), doors, load, mode, set of car calls, set of assigned hall calls | The car's own controller |
| `HallCall` | id, floor, direction, time, assigned car, state | The dispatcher of the group |
| `Group` | id, cars, the set of floors it serves | Configuration |
| `Trip` | id, from, to, legs, state | The router |
| `Leg` | group, board floor, leave floor, expected ready time | The router |
| `StopEvent`, `ModeEvent` | who, what, when, why | Append-only log |

**Two kinds of calls:** A *car call* is a button inside the car. A rider is already on board, so this stop is a promise and no other car can take it. A *hall call* is a button on a floor. Nobody is on board yet, so the dispatcher may move it to another car.

**States of a car:** `IDLE`, `MOVING`, `STOPPING`, `DOORS_OPEN`, `OUT_OF_GROUP`. A hall call moves through `WAITING`, `ASSIGNED`, `COMMITTED` and `SERVED`. It becomes `COMMITTED` when the car can no longer change its mind in time, and only then does the hall lamp show that car.

## **Architecture:**

```
   hall buttons / destination panels             operator console
            |                                       |   ^
            v                                       v   | status, alarms
   +------------------+   legs   +------------------------------+
   |  Trip router     |--------->|  Group dispatcher (one each) |
   |  (zones, sky     |          |  low  |  middle  |  high     |
   |   lobby)         |<---------|  one event loop, one owner   |
   +------------------+  ready   +------------------------------+
                         times       |  SetHallStops     ^ CarStatus
                                     v                   |
                         +--------------------------------------+
                         | Car controller: next-stop rule,      |   one per car,
                         | car calls, local fallback            |   keeps working alone
                         +--------------------------------------+
                                     | request stop      ^ floor, doors, load
                                     v                   |
                         +--------------------------------------+
                         | Certified safety controller          |
                         | brakes, door locks, speed, fire mode |
                         +--------------------------------------+
   all events ------------------------------> append-only log -> metrics, replay
```

## **Deep dives:**

### 1. One car: which stop comes next

| Rule | How it works | Strength | Weakness |
|---|---|---|---|
| First come, first served | It serves requests in the order of arrival | It is easy to explain, and nobody is overtaken | The car passes people it could take along |
| SCAN | It keeps its direction to the end floor and then turns | A call waits at most about two sweeps if the car has room | It runs to empty end floors |
| LOOK | It is SCAN, but it turns when no stop or call is ahead | It skips the empty end runs | A full car can still pass a floor many times |
| Nearest call first | It always goes to the closest request | The next wait is short | Far floors can wait forever |

I choose LOOK with one more rule: people board only when the car goes their way. The rule at each floor has four steps.

```
1. Let out everyone who leaves here.
2. Is there work in my direction? Work is a car call ahead, a hall call ahead,
   or a person on this floor who wants my direction.
   If there is none, turn. If there is no work at all, become idle.
3. Take on the people who want my direction, while there is room.
4. Close the doors and move one floor.
```

Step 2 must come before step 3. At the top of a trip the next person usually wants to go down. If the car boards first, it still points up and leaves that person behind.

**Example 1 from the question:** The car at floor 5 goes up and stops at 7 for the person who wants to go up. It stops at 9 for its rider. If the person from 7 presses a floor above 9, it continues to that floor. Then it turns and stops at 8 for the person who wants to go down. It lets that person out first, and the call at floor 3 comes last. It passes floor 8 on the way up, because that person wants the other direction.

**Measured comparison:** I wrote the small program at the end of this file and ran it. One car serves 20 floors, a floor takes 2 seconds and a stop takes 8 seconds. Half of the trips start or end at the ground floor. Each row covers 20 random runs of 2 hours each.

| Calls per minute | Rule | Mean wait (s) | 95th percentile (s) | Longest (s) |
|---|---|---|---|---|
| 0.5 | First come, first served | 31.4 | 94.5 | 224.1 |
| 0.5 | SCAN | 42.0 | 86.4 | 114.4 |
| 0.5 | LOOK | 22.9 | 64.4 | 105.2 |
| 1.0 | First come, first served | 97.4 | 308.6 | 669.7 |
| 1.0 | SCAN | 49.3 | 100.8 | 146.6 |
| 1.0 | LOOK | 31.6 | 88.2 | 138.6 |
| 1.5 | First come, first served | 682.9 | 1,791.5 | 2,616.6 |
| 1.5 | SCAN | 56.1 | 117.6 | 197.7 |
| 1.5 | LOOK | 42.5 | 106.5 | 169.6 |

- **First come, first served saturates:** The car serves each trip alone, so its queue grows without limit once calls arrive faster than it can finish single trips. That happens between 1.0 and 1.5 calls per minute here.
- **SCAN loses at very light traffic:** At 0.5 calls per minute its mean wait is worse than first come, first served, because it runs to the end floors for nobody.
- **LOOK gains less as traffic grows:** In a busy building there is nearly always a call near the end floor. At 3 calls per minute the same program gives means of 77.8 s for LOOK and 82.2 s for SCAN.

**Fairness:** The promise "nobody waits forever" holds for SCAN and LOOK only while the car has room. With a seat limit, a car that fills at the ground floor can pass floor 2 on every trip. I add an age rule: when a call is older than 90 seconds, the car keeps room for it, or the dispatcher sends another car.

### 2. Several cars: who takes the call

The source suggests a cost with three parts: distance, a penalty for direction and the length of the queue. I keep the idea and put every part in seconds, because then the parts can be added without invented weights.

```
cost(car, call) =  arrival time                 travel along the car's real route
                                                + 8 s for each stop before the call
                +  delay to others              8 s x number of later stops of this car
                +  full-car penalty             expected wait for the next car, if this
                                                car will probably be full at that floor
```

The direction penalty is now part of the arrival time. A car that moves away must finish its trip, turn and come back, and the route already contains that time.

**Example 2 from the question:**

| Car | Arrival time | Delay to others | Cost |
|---|---|---|---|
| A | 2 floors x 2 s + 1 stop x 8 s = 12 s | One later stop, at 18, so 8 s | 20 s |
| B | 10 floors down x 2 s + 3 stops x 8 s + 9 floors up x 2 s = 62 s | none | 62 s |
| C | 11 floors x 2 s = 22 s | none | 22 s |

Car A takes the call. Car B is only one floor away, which shows why the nearest car is a poor rule.

**Ties:** When two costs are equal, the car with fewer riders and stops wins, and then the lower car id. A fixed order makes a replay give the same plan.

**Changing the plan:** New calls change the best choice, so the dispatcher plans again every second and after each new call. The source gives 1 to 5 seconds as the usual range. Two rules keep this calm.

- A hall call moves to another car only if the new cost is at least 5 seconds lower. Without this margin, two cars can trade one call back and forth.
- A call that is `COMMITTED` never moves. The car has started to slow down or the lamp is already on.

**Better than one call at a time:** Greedy choice handles each call alone. A batch step can look at all open hall calls together and try to move or swap pairs of calls while the total cost falls. With at most 58 calls this fits easily into one second. I would start with the greedy rule and add the swaps only if replayed traffic shows a gain.

**Parking:** An idle car goes to a useful floor. In the morning, idle cars return to the ground floor. In mixed traffic, they spread over the building.

### 3. Tall building: zones and the sky lobby

**Why zones help:** A car that serves 10 floors makes about 7 stops on a full trip and turns earlier. The table uses the same formulas as the scale section. Each group has just enough cars for its peak demand, without a spare.

| Plan | Cars | Time between cars | Sum of floors over all shafts |
|---|---|---|---|
| One group for all floors | 12 | 17 s | 12 x 30 = 360 |
| Three groups, all start at the ground floor | 3 + 3 + 4 = 10 | 38 s, 50 s, 45 s | 3 x 10 + 3 x 20 + 4 x 30 = 210 |
| Sky lobby at floor 10 | 3 low + 3 shuttles + 3 middle + 4 high = 13 | 38 s, 26 s, 40 s, 38 s | 3 x 10 + 3 x 10 + 3 x 11 + 4 x 21 = 177 |

- **The gain is space:** The sky lobby plan needs the fewest shaft floors, because the middle and high shafts do not pass through floors 1 to 9.
- **The source adds two gains:** The average trip of a car gets shorter, and its cars are less crowded. The second gain disappears if the building uses the saving to run fewer cars, as the second row of the table does.
- **The cost is time and flexibility:** Cars of one group come less often, and a person may have to change cars. An idle low car cannot help the high zone.
- **My opinion on 30 floors:** I would not build a sky lobby at this height. Three groups that start at the ground floor need fewer cars than the sky lobby plan, and a person who starts at the ground floor never changes cars. Sky lobbies pay off in much taller towers, where shafts eat the lower floors. The 30-floor split is a good size for a whiteboard, and I would say that aloud.

**The shuttle row:** A shuttle runs between floors 1 and 10 with 16 riders. Its round trip is 2 x 9 x 1.6 + 2 x 8 + 2 x 16 x 1 = 76.8 s, so it moves 62.5 people in 5 minutes. The middle and high zones need 0.12 x 1,200 = 144 people in 5 minutes, which takes 3 shuttles.

**Which floors each group serves:**

| Group | Floors |
|---|---|
| Low | 1 to 10 |
| Shuttle | 1 and 10 |
| Middle | 10 to 20 |
| High | 10, then 20 to 30 without stops in between |

**Why 10 and 20:** These floors are the borders of two zones, so cars of both zones already reach them. A transfer floor inside one zone would force the other group to add a stop outside its own range. Equal zones also give each group a similar round trip. The high group stops at 10 as well as 20, so every pair of zones shares a floor. Each trip then needs at most one change of car.

**Routing one trip:** For a trip from `a` to `b`, the router does this:

1. If one group serves both floors, the trip has one leg.
2. Otherwise, it lists each pair of groups where the first serves `a`, the second serves `b`, and both serve a common floor `x`.
3. It picks the option with the smallest total time: wait, ride to `x`, 20 seconds of walking, wait, ride to `b`.

| Trip | Route |
|---|---|
| 4 to 27 (low to high) | Low car to 10, then high car to 27 |
| 15 to 25 (middle to high) | Middle car to 20, then high car to 25 |
| 1 to 15 | Shuttle or low car to 10, then middle car to 15 |
| 27 to 4 | High car to 10, then low car to 4 |

With 4 groups this is a tiny search, so the router can also build a table for all pairs of groups at start.

**The second ride must be ready:** When the first car closes its doors, the router knows when it will reach the transfer floor. It opens a planned hall call at the second group with the expected ready time. The dispatcher treats it as a call that starts in, for example, 35 seconds. A person who does not show up costs one short stop.

**What the router needs to know:** With up and down buttons, nobody knows the destination in the hall. The router therefore needs a destination panel on the floors, or clear signs that send people to the transfer floor. I would put panels at the ground floor and the sky lobbies first.

### 4. Modes that override the plan

The list runs from the highest priority to the lowest.

1. **Fire:** All cars stop taking calls, go to the ground floor and open their doors. If the fire is on that floor, they go to an alternate floor. The safety controller runs this, and our software only stops sending plans.
2. **Repair lockout:** The car leaves the group. Its hall calls go back to `WAITING` and get a new car at once.
3. **Overload:** The load sensor keeps the doors open and the car does not move. A car near its limit still serves car calls and takes no new hall calls.
4. **Reserved car:** An operator takes one car for a visitor or a delivery. The group plans with one car less, and the mode ends by itself after a set time.

### 5. Concurrency

Many events arrive together: buttons, positions, doors, load and operator commands.

- **One owner per group:** One event loop handles all events of a group in order. Only this loop changes the assignment of a hall call, so two cars never own the same call and no locks are needed.
- **One owner per car:** The car controller owns the position, the doors and the car calls. It sends status messages, and the dispatcher keeps a copy.
- **Stale copies are harmless:** The plan uses a copy that is a little old. If the car cannot stop in time, it reports that, and the call returns to `WAITING`.
- **Double presses:** The key of a hall call is (floor, direction). A second press while the call is open changes nothing.
- **Clock:** The rules take the time as an input. Tests can then run a full day in a few seconds.

## **Trade-offs:**

| Choice | Gain | Cost | When I would change it |
|---|---|---|---|
| LOOK for one car | Low wait with little code | It is not the best plan when all trips are known | A destination panel gives enough facts for a stronger plan |
| Cost in seconds | No hand-tuned weights | Stop times must be measured | Never, but I would fit the times per building |
| New plan every second | It reacts to new calls | Plans can flicker | Raise the 5-second margin if calls move too often |
| Show the car late | The dispatcher keeps its freedom | People learn late where to stand | Show it at once with destination panels |
| Zones | Fewer stops, shorter average trips and less shaft space | Less flexibility between groups | Share one middle car between zones at quiet hours |
| One dispatcher per group | Simple and correct order | It can fail | The fallback below covers it |

## **Failure modes and monitoring:**

| Failure | How it is seen | Response |
|---|---|---|
| Dispatcher stops | Cars get no plan for 3 seconds | Each car serves all hall calls of its zone with its own LOOK rule, and a standby dispatcher takes over |
| Car loses contact | No status for 3 seconds | Move its hall calls to other cars, and let the car finish its car calls alone |
| Car stuck or doors blocked | No progress while it has stops | Move its calls, alert the operator and open a repair ticket |
| Hall button stuck | The same call returns right after each stop | Lower its priority and create a ticket |
| Transfer floor crowded | Load sensors and planned calls rise | Send empty cars of the next group there |
| Wrong floor or zone data | A car rejects a stop | Refuse the new configuration and keep the old one |

**Measures, in the order I would use them:**

1. **Wait:** I track the median and the 95th percentile of the hall wait per floor, direction and hour. I also count waits over 60 seconds.
2. **Longest wait:** This is the fairness measure, and the average hides it.
3. **Travel time:** I track the time in the car and the full time of a trip with a change of car.
4. **Capacity:** I track the people moved in the busiest 5 minutes, as a share of the population. The target is 12%.
5. **Energy:** I track floors travelled per trip, and floors travelled empty.

**Dashboard for the operator:** It shows each car with its floor, direction, load and mode. It shows open hall calls by age, the wait of the last 15 minutes against the target, and alarms. An alarm fires when the 95th percentile stays over 60 seconds for 10 minutes or when a car has not moved while it has stops.

**Every decision is logged:** The log keeps the call, the cost of each car and the chosen car. An engineer can then answer why somebody waited three minutes.

## **Follow-ups:**

1. **Low zone to high zone:** "The low car takes the person to floor 10, and a high car waits for them there. The router plans both legs, and the second call is opened early. Deep dive 3 has the full rule."
2. **Special modes:** "Fire, repair, overload and a reserved car are modes of a car. Fire and overload live in the safety controller. When a mode takes a car out of its group, the car's hall calls return to the pool."
3. **Measures:** "I lead with the 95th percentile of the wait, and I keep the longest wait as a guardrail. The dashboard shows waits by floor, because one bad floor disappears in a building average."
4. **When the choice may change:** "A hall call can move until the car is committed. Car calls never move. A change must save at least 5 seconds."
5. **Waiting forever:** "With enough room, LOOK reaches each call within about two sweeps. With a seat limit it can fail, so old calls get priority after 90 seconds."
6. **Dispatcher failure:** "Each car falls back to its own rule and serves all hall calls of its zone. Several cars may come for one person, so service is worse but safe."
7. **Transfer floors:** "They sit on the zone borders, at 10 and 20, because cars of both zones already go there. If people change cars there, the floor also needs space for the crowd."
8. **Testing a new rule:** "I replay logged calls in a simulator and compare both rules on the same calls. Then I run the new rule in shadow mode, where it plans and does not act. Last, I use it in one group and compare days with similar traffic."

**Variant, destination panel:** The dispatcher knows both ends of the trip. It puts people with the same destination into one car, which cuts the number of stops. The price is that the choice is shown at once, so it cannot change later.

**Variant, morning rush:** All empty cars return to the ground floor. A car leaves when it has enough riders or after a short time limit. Groups with fewer floors raise the number of people moved.

## **What a strong answer shows at each level:**

The report does not state a level. This guide is the bank's judgment.

- **Mid level:** The candidate separates car calls from hall calls, writes the LOOK rule correctly and gives a cost for several cars. They name at least one case in which the nearest car is wrong.
- **Senior:** The candidate also defends LOOK with a wait argument, puts the cost in seconds and explains when a plan may change. They give one owner to each piece of state and handle a dead dispatcher.
- **Staff:** The candidate also computes round trips, shows what zones buy and what they cost, and says when a sky lobby is not worth it. They define how a new rule reaches a real building safely.

**Common mistakes:**

- The candidate starts with several cars and has no clear rule for one car.
- People board before the car has chosen its direction.
- The cost uses distance only, so a car that moves away wins the call.
- The candidate claims that SCAN never starves anyone and forgets that cars fill up.
- The fire mode depends on the central dispatcher.

## **Appendix: the program behind the table**

This code was run as shown, with Python 3 and the standard library. It prints the rows of the measured comparison and the rows for 3 calls per minute.

```python
import random
from statistics import mean

MOVE, STOP, TOP, SEATS = 2, 8, 19, 12       # seconds per floor, seconds per stop, top floor, seats

def make_calls(per_minute, hours, seed):
    """Half of the trips start or end at floor 0, and the rest are between random floors."""
    rng, t, calls = random.Random(seed), 0.0, []
    while (t := t + rng.expovariate(per_minute / 60)) < hours * 3600:
        a, b = rng.sample(range(TOP + 1), 2)
        kind = rng.random()
        if kind < 0.25: a, b = 0, rng.randint(1, TOP)
        elif kind < 0.5: a, b = rng.randint(1, TOP), 0
        calls.append((t, a, b))
    return calls

def fcfs(calls):
    """Serve one call at a time in the order of arrival. Return the waits."""
    t, at, waits = 0.0, 0, []
    for called, a, b in calls:
        t = max(t, called) + abs(at - a) * MOVE
        waits.append(t - called)
        t, at = t + STOP + abs(a - b) * MOVE + STOP, b
    return waits

def sweep(calls, early_turn):
    """Keep one direction. Turn at the end floors, or as soon as nothing is ahead."""
    t, at, d, nxt = 0.0, 0, 1, 0
    waiting, riders, waits = [], [], []
    while nxt < len(calls) or waiting or riders:
        while nxt < len(calls) and calls[nxt][0] <= t:
            waiting.append(calls[nxt]); nxt += 1
        if not waiting and not riders:
            t = calls[nxt][0]; continue            # park until the next call
        staying = [b for b in riders if b != at]
        stopped, riders = len(staying) < len(riders), staying
        goals = riders + [a for _, a, _ in waiting]
        here = [c for c in waiting if c[1] == at]
        ahead = any((g - at) * d > 0 for g in goals) or any((b - at) * d > 0 for _, _, b in here)
        if at + d in (-1, TOP + 1) or (early_turn and not ahead): d = -d
        for call in here:
            if (call[2] - at) * d > 0 and len(riders) < SEATS:
                waiting.remove(call); riders.append(call[2]); waits.append(t - call[0]); stopped = True
        if stopped: t += STOP; continue            # look again before the doors close
        if waiting or riders: at, t = at + d, t + MOVE
    return waits

def report(per_minute, seeds=20, hours=2):
    runs = [make_calls(per_minute, hours, seed) for seed in range(seeds)]
    for name, policy in (("FCFS", fcfs), ("SCAN", lambda c: sweep(c, False)), ("LOOK", lambda c: sweep(c, True))):
        waits = sorted(w for calls in runs for w in policy(calls))
        print(f"{per_minute:>4} {name} mean {mean(waits):7.1f}  p95 {waits[int(.95 * len(waits))]:7.1f}  max {waits[-1]:7.1f}  n {len(waits)}")

if __name__ == "__main__":
    for rate in (0.5, 1.0, 1.5, 3.0):
        report(rate)
```
