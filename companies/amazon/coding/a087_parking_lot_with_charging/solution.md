# a087 solution: Parking lot with EV charging

**Clarifying questions:**

- What are the three vehicle types and spot sizes, and which type fits in which size?
- Can a vehicle use a larger spot when its own size is full? The phrase "smallest fitting spot" suggests that it can.
- What should `park` do when nothing fits? I return `None` and keep no waiting line.
- Does it matter which spot wins among equal spots? I choose the lowest id, so results are repeatable.
- For the charging follow-up, does the charger match count before the size, or after it?
- Do several gates call the lot at the same time?

**Brute force:** Keep one list of all spots. For each `park` call, scan every free spot that fits and keep the best one. With $n$ spots, `park` takes $O(n)$ time. If each parked plate maps to its spot, `leave` takes $O(1)$ expected time. This is correct, and the randomized test uses the same idea as its reference.

**Optimal approach:** Spots with the same size and the same charger flag differ only by id. I therefore put the free spots into groups, and a vehicle needs to look only at the best spot of each group. Three sizes and two charger values give six groups.

1. Each group keeps a min-heap of its free spot ids.
2. `park` lists the groups that fit, in order of preference. It takes the lowest id from the first group that is not empty.
3. A dictionary maps each parked plate to its spot, including the size and the charger flag.
4. `leave` removes the plate from the dictionary and pushes the id back into the heap of its group.

Every spot is in exactly one place at any time. It is either in one heap or held by one plate. The heaps therefore never contain stale entries.

The classes stay small. `Spot` and `Vehicle` are immutable data, and `ParkingLot` owns all the changing state. One private method holds the preference order, so the charging follow-up changes only that method and the group key.

**Why it is optimal:** The group order lists every fitting combination from best to worst, so the first non-empty group holds the best spot. The heap then gives the lowest id in that group.

The logarithm is needed when ids are only compared and the lowest id must win. Build a lot of $n$ equal spots and park $n$ vehicles. The returned ids come out in sorted order, so the constructor and the $n$ calls together sort the ids. Comparison sorting needs $\Omega(n \log n)$ comparisons. The constructor uses only $O(n)$, so the `park` calls must average $\Omega(\log n)$ comparisons. If any equal spot is acceptable, this argument no longer applies. A stack per group then makes both operations $O(1)$ expected.

The smallest-fit rule also has a useful guarantee. Suppose that vehicles only arrive and that some assignment can hold all of them. Then smallest fit parks all of them too. To see this, let the rule give vehicle $v$ the spot $s$ while a valid assignment gives it a spot $t$. Spot $s$ is the smallest free spot that fits, so $t$ is at least as large as $s$. If the valid assignment gave $s$ to a later vehicle $w$, then $w$ can take $t$ instead. The changed assignment is still valid, and the argument repeats for the next arrival. The guarantee fails once vehicles leave, as the pitfalls show.

**Complexity:** Let $n$ be the number of spots and $g = 6$ the number of groups.

- The constructor takes $O(n)$ time, because it builds each heap in linear time.
- `park` takes $O(g + \log n)$ time, which is $O(\log n)$ here. `leave` takes $O(\log n)$ time.
- `spot_of` and `free_count` take $O(1)$ time. The dictionary bounds are expected time.
- The memory is $O(n)$, because each spot is stored once.

**Variants:**

- **Size before charger:** `Priority.SIZE_FIRST` swaps the two loops that list the groups. The default loops over charger values on the outside and sizes on the inside. The variant puts sizes on the outside.
- **What the choice costs:** Take a medium regular spot and a large charging spot. An electric car arrives, and then a truck arrives. With the charger first, the car takes the large spot and the truck is refused. With the size first, both vehicles park, but the car cannot charge. Size first keeps the arrival guarantee above, because only size decides whether a vehicle fits. I would ask the interviewer which result the business wants.

**Follow-ups:**

1. **EV charging:** I add `has_charger` to the spot and `is_electric` to the vehicle. The group key becomes size plus charger flag. An electric vehicle tries the charging groups first, and any other vehicle tries the regular groups first. The other kind follows in the same list, so the fallback needs no special case. I do not create an `ElectricCar` subclass, because that would need one more class for every vehicle type.
2. **Several gates at once:** The search and the update in `park` must happen as one step. Otherwise two gates could pick the same spot. One lock around `park` and `leave` is a good start, because each call is short. With several servers, I would store the spots in a database. A conditional update that succeeds only if the spot is still free then prevents a double assignment.
3. **New types or rules:** A new vehicle type needs one enum value and one entry in the minimum-size table. For many preference rules, I would pass in a strategy object that returns the ordered groups for a vehicle. I would not add it for two rules, because the enum is easier to read.
4. **A gas car on the last charger:** The stated rule allows this. A lot could keep a few chargers for electric vehicles only, and refuse the fallback below that number. It could also charge a fee for using a charger without charging. Both options leave some spots empty more often, so the right number depends on measured demand.
5. **Nearest spot to the gate:** With one gate, the heap key becomes the pair (distance, id). With several gates, each group needs an ordering per gate. I would keep one heap per gate and mark a spot as taken when any gate uses it. Each heap skips taken spots when they reach the top. The code must also avoid duplicate entries when a spot is freed, for example with a version number per spot.

**Pitfalls:**

- Coding only the exact size and forgetting the larger sizes refuses vehicles that fit.
- Losing the charger flag on `leave` would put a charging spot back into the regular group. I store the whole spot with the plate for this reason.
- A second `park` for the same plate would overwrite the record and lose a spot. The code rejects it before it changes anything.
- A free spot does not mean that the next vehicle fits. With one small and one medium spot, motorcycles A and B take both. After A leaves, a car is refused, because B stays in the medium spot.
- The fallback applies to the charger and never to the minimum size. An electric truck cannot use a medium charging spot.
- `True` counts as the integer 1 in Python, so the id check rejects booleans explicitly.

**How to say it in the interview:**

1. "I will confirm the fit rules first. A motorcycle fits anywhere, a car needs medium or larger, and a truck needs large."
2. "The simple version scans all the spots for each arrival. That costs $O(n)$ per call."
3. "Spots of the same size are interchangeable except for the id, so I group free spots by size and keep a min-heap in each group."
4. "Park tries the groups from smallest to largest. Leave uses a dictionary from plate to spot and puts the spot back. Both take $O(\log n)$ time."
5. "For charging, I add a flag to the group key and change only the order of the groups. I want to confirm whether the charger or the size counts first, because it can decide whether a later truck fits."
6. "I will trace one full lot, one leave and one fallback. Then I will discuss a lock for several gates."
