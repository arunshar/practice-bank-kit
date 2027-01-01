# o025: solution

The source does not give the rules of the parts, so this file solves the rules that `question.md` states. In the interview, read the real rules first and reuse the structure.

**Clarifying questions:**

- What fits into one tick? I ask whether a tick covers a move, a stop, or both.
- Does the elevator stop for people who want to go the other way?
- Is there a seat limit?
- Where does it turn, and what does it do when nobody needs it?
- Will a later part have several elevators? May I add fields to `Elevator`?
- Do the tests check the exact path, or only that everyone arrives?

**Brute force:** The simplest policy serves one person at a time. It drives to the first waiting person, takes that person to the destination, and repeats. It finishes, but each person can cost $2(F-1)$ moves on $F$ floors, so $P$ people can cost about $2P(F-1)$ ticks. It also drives past people who could have shared the trip.

**Optimal approach:** I split a tick into small steps that every part shares: `_let_off`, `_take_on`, `_choose_direction` and `_move`. Each part then changes only one step.

- **Base problem:** The car goes up and down over all floors. The policy needs no search for work, because every floor comes up again.
- **Key insight for the later parts:** The choice of direction depends on one question: is there work ahead? Work is a passenger's destination or a waiting person. The car keeps going while there is work ahead, turns when work is only behind, and stops when there is none.
- **Order matters:** With a rule that people board only in their own direction, the car must choose its direction after people leave and before people board. The top call on an upward trip usually wants to go down. If the car boards first, it still points up and leaves that person behind.

**Why it is optimal:** No online policy here is optimal in general, because the policy does not see future calls. I can prove these weaker claims for one car without a seat limit.

- **Finish time:** After the last call, all three policies that move on every tick deliver everyone within $3(F-1)$ moves. The first trip in the current direction is at most $F-1$ moves, and so is each full trip after it. In the base problem and in variant 1, everyone is on board by the end of the second trip, and anyone still riding wants to go in the direction of the third trip. In variant 2, a person may board only on the third trip, but that trip goes the person's way and reaches the destination.
- **Early turn against full sweep:** Suppose that all calls come at the start and the car starts with direction 1 or -1. Then early turn delivers nobody later than full sweep does. Its route is the full-sweep route with the detours to empty end sections cut out.
- **Early turn against the best plan:** Suppose again that all calls come at the start. Let $L$ be the distance between the lowest and the highest level among the start and all stops. Any plan must visit both ends, so it needs at least $L$ moves. Early turn stays inside this range and needs at most three trips, so it uses at most $3L$ moves. It is therefore within a factor of 3 of the best plan for the last delivery.
- **The factor 3 is close to tight:** Take a car on level 1 going up, with calls `a(0->N)` and `b(N->N-1)`. Early turn needs $3N-1$ moves, and the best plan needs $N+2$. The tests check 29 against 12 for $N=10$.

The work per tick is also close to minimal for this data model. The policy receives plain lists without an index, so finding out that no one is waiting means a look at each floor.

**Complexity:** Let $F$ be the number of floors, $P$ the number of people in the building and $C$ the number of cars.

| Policy | Time per tick | Extra space |
|---|---|---|
| Full sweep | $O(P)$, for the people on the current floor and in the car | $O(P)$ |
| Early turn, seats, doors | $O(F + P)$ | $O(P)$ |
| Several cars | $O(C(F + P))$, plus $O(C + P)$ for each new call | $O(P + C)$ |

**Variants:**

1. **Early turn:** The code lets people off, boards everyone, and then calls `_choose_direction`. Nobody is left on the current floor, so the passengers and the other floors decide.
2. **Limited seats:** Boarding only people who go the car's way saves seats. Without a limit this rule costs nothing: a person who boards on the way up and wants to go down passes the same floor again on the way back. With a limit that person would hold a seat for the whole detour. A full car ignores waiting people when it picks a direction, because it cannot help them until someone leaves.
3. **Several cars:** Each car keeps the ids of its calls in a set named `assigned`, which `_assigned_ids` creates on the car. The estimate is a quick guess at the route. For a moving car it puts the turns at the highest and the lowest floor among the car's own floor, its passengers' destinations, both floors of its assigned calls and the floor of the new call. The real car may turn earlier, so this guess can be too high. For an idle car it is the plain distance, which can be too low when the car got another call in the same tick. The estimate has three cases:
   - The person is ahead and goes the same way, or the car is idle. The cost is the distance.
   - The person goes the other way. The cost is the way to the turning floor and back to the person.
   - The person is behind and goes the same way as the car. The car must turn twice, so the cost has three legs.

   After that, each car runs variant 2 and sees only its own calls. With one car the result is the same as in variant 2, and a random test checks that.
4. **Doors take time:** The code skips `_move` when anyone left or boarded. The direction is chosen again on the next tick, and that is safe because it depends only on the current state.
5. **Research track:** The same code applies.

**Follow-ups:**

1. **Does it finish?** The argument above covers a car without a seat limit. With a limit, assume that calls stop at some point.
   - A car with passengers takes only people who go its way, so it has a destination ahead. It keeps its direction until it delivers someone.
   - An empty car goes to the last stop ahead or turns. It reaches a waiting person who wants its current direction within three trips, and it has a free seat.
   - So the number of undelivered people keeps falling, and it reaches zero.

   In practice I also pass `max_ticks`, so a broken policy raises an error and does not hang.
2. **Is it optimal?** It is not. The example with 29 and 12 moves shows it. When all calls are known, a breadth-first search over (level, who has boarded, who has arrived) finds the best plan. That state space grows exponentially with the number of people, so it serves as a test oracle for small cases.
3. **Can a person wait forever?** Yes, with a seat limit and an endless stream of calls. A car that fills up on level 0 on every trip passes level 1 each time. Variant 4 has this problem even without a seat limit. When a new person boards on the car's floor on every tick, no tick includes a move, so the car never leaves that floor. I would store the waiting time on the person and act when it passes a limit. The car could then keep a seat free, or skip new calls until it has served that person. This raises the average wait to lower the longest wait.
4. **How do I debug a wrong move?** I print one line per tick with the tick, the level, the direction and the passengers. I use a building with 4 to 6 floors and two or three people, and I write the expected path by hand first. Then I look for the first line that differs. The animation shows the same facts, but it hides the history.
5. **How do I compare policies?** I record the call tick, the boarding tick and the delivery tick for each person. I report the mean and the 95th percentile of the waiting time and the total time, plus the number of moves as a proxy for energy. I run each policy on the same seeded call patterns: a morning rush from the lobby, an evening rush to the lobby, and mixed traffic.
6. **Which car answers a call?** I use the lowest estimated pickup time, because it takes the direction and the turns into account. The nearest car can be a poor choice when it is moving away. My version never changes a decision, which is easy to reason about. A better version estimates again on each tick and moves a call only when the gain passes a threshold. The threshold stops two cars from trading a call back and forth.
7. **What changes in a very large building?** The scan over all floors dominates. I would keep a sorted set of stops for each car, or a count of stops per floor in a tree, and update it on each call, boarding and exit. "Is there work ahead?" then takes $O(\log F)$. I could also jump from event to event when nothing happens for many ticks. High towers also give each group of cars its own zone of floors.
8. **What if the hall has a destination panel or only two buttons?** The models give `dst` at the time of the call, which matches a destination panel. The dispatcher can then put people with the same destination into the same car. With up and down buttons the policy may use only the sign of `dst - src` until the person boards. Variant 2 already uses only that sign for waiting people. My estimate in variant 3 uses `dst` of assigned calls, so I would replace it with a guess, such as the end floor in that direction.

**Pitfalls:**

- Removing people from a list while looping over it skips every second match. Build a new list.
- `curr_floor` is a `Floor` object. It must be the same object as the one in `building.floors`, or the car never sees the waiting people.
- The source's loop reads `tick_to_calls[tick]` directly, so its test worlds need an entry for every tick or a `defaultdict(list)`.
- A negative floor picks a floor from the end of a Python list without an error.
- A turn that is checked after the move sends the car past the top floor. Decide first and move last.
- A car that is full and still treats waiting people as work can drive away from its passengers' destinations.
- An idle car with direction 0 needs its own rule, because "ahead" has no meaning for it.
- Two variants can share a path and still board a person at different ticks. In Example 2, variants 1 and 2 visit the same levels, and bob arrives at tick 8 in both. He boards at tick 3 in variant 1 and at tick 5 in variant 2, so a test that checks boarding must know the variant.
- One candidate was still debugging part 2 when the hour ended, and another finished two parts and ran out of time. Write the trace line before the policy.
- As practice, write the one-car policy against the starter classes in 20 minutes, and check that a world built by hand ends.

**How to say it in the interview:**

1. "I will first agree on what one tick does. I let people off, take people on, choose a direction, and move at most one floor."
2. "The run ends only when everyone has arrived, so I will argue that each part finishes, and I will add a tick limit to my tests."
3. "I write four small helpers and one trace line. Part 1 is then a few lines, and I check it on a world that I traced by hand."
4. "For the next part I change only the choice of direction. The car keeps going while there is work ahead, turns when work is only behind, and rests when there is none."
5. "With a seat limit I take only people who go my way, so I choose the direction before boarding."
6. "For several cars I give each call to the car with the lowest estimated pickup time. Each car then runs the same code on its own calls."
