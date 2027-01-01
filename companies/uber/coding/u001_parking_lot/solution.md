# u001 solution: Multi-level parking lot object design

**Clarifying questions:**

- Which key frees a slot: the slot id, the license plate or a ticket id?
- Is the bus in scope? If it is, must its five slots be neighbors on one level?
- Does a full lot return null or raise an error?
- Does it matter which free slot a vehicle gets? The source accepts any deterministic choice, and I use the lowest one.
- Should a motorcycle search every level for a bike slot before it uses a car slot?
- Do you want the design first, or code that runs from the start?
- Do several gates call the lot at the same time?

**Brute force:** Keep one list of slots per level and scan all of it on every call. With $s$ slots, `park`, `unpark` by plate and `available_slots` each take $O(s)$ time. This is correct, and the randomized test uses it as the reference.

**Optimal approach:** Free slots of one type on one level differ only by position. A vehicle that needs one slot can therefore take the first free position of its best type, and no scan is needed.

The classes divide the work like this:

| Class | Holds | Job |
|---|---|---|
| `Vehicle`, with `Motorcycle`, `Car`, `Bus` | plate, slot preference, number of slots | It states what the vehicle needs. |
| `Slot`, with `BikeSlot`, `CarSlot` | id, position, current vehicle | `can_fit(vehicle)` answers the type question. |
| `Level` | slots, free positions and free counts by type | It finds, occupies and releases slots. |
| `ParkingLot` | levels, slot index, held slots by plate | It walks the levels and checks the requests. |
| `ParkingGarage` | a lot, a billing strategy, open tickets, a log | It adds tickets, fees and events. |

The code names the slot and level classes `_Slot`, `_BikeSlot`, `_CarSlot` and `_Level`, because callers never use them. The table leaves out the underscore.

`ParkingLot` owns its levels, and a level owns its slots. `ParkingGarage` has a `ParkingLot` and a `Billing`. A slot refers to its vehicle only while the vehicle is parked.

The park flow has four steps:

1. Reject a plate that is already parked.
2. For each slot type in the order of the vehicle's preference, ask each level for slots.
3. Mark the slots as taken and lower the free count.
4. Record the slots under the plate and return the first id.

The unpark flow looks up the slot, reads its vehicle, takes all slots of that plate and releases them. One call handles a bus and a car in the same way.

Each level keeps a min-heap of free positions for each type. A bus can take a slot from the middle of a heap, and a heap cannot delete there cheaply. The heap entry stays and becomes stale. The next lookup drops stale entries from the top. A set records which positions are in a heap, so a position is never pushed twice and the heaps cannot grow past the number of slots.

The bus uses a scan of the level. The scan collects neighboring free car slots and starts again from zero at a taken slot or a bike slot. A quick check of the free count skips levels with fewer than five free car slots.

**Why it is optimal:** `slots_of`, `available_slots` and the lookups by slot id read one stored value, so they take $O(1)$ expected time, not counting the size of the answer. No method can use less than constant time.

The heap costs $O(\log s)$ because of my rule that the lowest position wins. If any free slot is acceptable, a dictionary of free slots for each type removes the logarithm. `popitem()` then gives a slot in $O(1)$ expected time, and a bus can delete its slots by key. I keep the lowest position because the results are easy to predict and cars stay packed together, which tends to leave longer runs for buses.

I do not claim that the bus scan is optimal. Follow-up 7 gives a faster method.

**Complexity:** Let $s$ be the number of slots, $L$ the number of levels and $v$ the number of parked vehicles.

| Operation | Time |
|---|---|
| Build the lot | $O(s + L)$ |
| `park` for a motorcycle or car | $O(L + \log s)$ amortized |
| `park` for a bus | $O(s + L)$ worst case |
| `unpark` for $k$ slots | $O(k \log s)$ |
| `available_slots`, `check_car` | $O(1)$ expected |
| Space | $O(s + v + L)$ |

The bound for `park` is amortized because each stale entry is pushed once and dropped once. The garage log adds one row for each entry and exit, so it grows with the number of calls.

**Variants:**

1. **License plate as the key:** `PlateParkingLot` wraps a lot with one level and translates its results. In a short round I would write it directly with three dictionaries: spot by id, assignment by plate, and free spots by type. `park` moves a spot from the free group to the assignments, and `unpark` moves it back.
2. **Tickets:** `ParkingGarage` keeps open tickets in a dictionary. `check_out` removes the ticket, so a second use fails. The same car gets a new ticket on its next visit.
3. **Design first, code later:** I name the classes and signatures first, and I write `Level` as a black box with `find_slots`, `occupy` and `release`. The later code then fills in one class at a time.
4. **Design only:** The class table, the two flows and the complexity table above are the answer. I would draw the classes and walk through one car and one bus.

**Follow-ups:**

1. **Hourly rates:** The garage asks a `Billing` for the fee at check-out. `HourlyRate`, `FlatRate` and `MembershipRate` share one method, so a new price rule needs no change to the lot. The fee is computed before the slots are freed. A missing rate then leaves the ticket and the slots as they were.
2. **Entry and exit log:** The garage appends one event after each successful check-in and check-out. A refused check-in writes nothing. In production I would send the events to durable storage, because memory grows and a restart loses them.
3. **Adding the bus:** `Bus` states that it needs five car slots. `Level.find_slots` returns a list, so only the run search is new. The rest of the park and unpark flow stays the same.
4. **From design to running code:** I start with `ParkingLot`, `Level` and the car. I test that, and then I add the motorcycle, the bus and billing in that order.
5. **New vehicle type:** Add a subclass with a slot preference and a slot count. The tests add a van that needs two car slots, and the lot code does not change. A new slot type needs a new `SlotType` member, a new `Slot` subclass and an entry in the dictionary `_SLOT_CLASSES`, which maps each type to its class. Without that entry, creating a lot that has such a slot raises `KeyError`.
6. **Several gates at once:** Finding a slot and taking it must be one atomic step. One lock around `park` and `unpark` is correct and simple, and each call is short. If it becomes a bottleneck, use one lock per level, plus an atomic claim on the plate, so that two gates cannot park the same plate. With several servers, a database transaction or a conditional update on the slot row does this job.
7. **Faster bus parking:** Consider each window of five neighboring car slots. Store how many of its slots are taken. One slot belongs to at most five windows, so each change updates at most five counters. Keep the windows with a count of zero in a heap for each level, with the same stale-entry rule. A bus then takes the first valid window in $O(L + \log s)$ amortized time. The cost is more state to keep correct, so I would add it only when bus traffic needs it. I did not code this method.

If the interviewer asks for one global lot, create a single instance when the program starts and pass it to the callers. A forced singleton makes tests harder, because state leaks from one test to the next.

**Pitfalls:**

- The free group and the record of parked vehicles can disagree. Change both in the same method.
- The bus scan must reset its count at a taken slot and at the end of a level.
- `unpark` for a bus must free five slots, even when the caller names a slot in the middle.
- A level of -1 silently reads the last level of a Python list, so the code checks the range.
- A motorcycle that searches level by level can take a car slot while a bike slot is free on a higher level.
- A failed check-out must not use up the ticket.
- A plate that can change while the vehicle is parked breaks the map from plate to slots. The code makes it read-only.
- A heap without the set of queued positions grows each time a bus parks and leaves.

**Preparation:** The source advises you to practice the class skeleton until you can write it in about five minutes, so that time remains for the bus. It also says to practice the bus scan on its own.

**How to say it in the interview:**

1. "I will first agree on the key for leaving, the result for a full lot, and whether buses are in scope."
2. "My classes are Vehicle, Slot, Level and ParkingLot. The vehicle says what it needs, and the slot says what it can fit."
3. "Each level keeps its free slots by type, so a car does not scan. A map from plate to slots makes leaving direct."
4. "I will write the car path, test it, and then add the motorcycle fallback."
5. "A bus needs five neighbors, so I scan the level and reset at every taken slot. I can make that faster with window counters."
6. "Billing is a strategy that the garage calls at check-out, so a price change never touches the parking code."

**Note on reuse:** The Amazon bank has a related question, a087, with one level, three sizes and chargers. This entry borrows its input checks and its style of brute-force test. The classes and interfaces here are new.
