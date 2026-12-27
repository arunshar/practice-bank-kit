# s089 solution: Parking lot class design

**Clarifying questions:**

- Which vehicle fits in which tier, and may a small vehicle use a larger spot?
- Does the price depend on the spot, on the vehicle, or on both? How are partial hours rounded?
- Does the driver pay at the exit, or at a pay station before the exit?
- What should happen when the lot is full? I return `None` and keep no waiting line.
- Which part do you want in code? I suggest `park`, `leave` and one pricing rule first.
- Do several gates call the lot at the same time?

**Brute force:** Put everything into one `ParkingLot` class. It holds a list of spots, scans all of them on each arrival, and prices a stay with an if-chain over the tiers. With $n$ spots, `park` takes $O(n)$ time. The larger problem is the design, because every new vehicle, price or payment rule edits the same class.

**Optimal approach:** The key insight is to separate the state from the rules. The state is "which vehicle holds which spot", and it needs one owner. The two rules that are likely to change are "which tiers may this vehicle use" and "what does this stay cost". Each rule sits behind a small interface.

| Class | Its one job | Changes over time? |
|---|---|---|
| `Vehicle`, `Spot`, `Ticket`, `Receipt` | hold checked facts | no, they are immutable |
| `SpotPolicy` (interface) | list the usable tiers, best first | no |
| `PricingPolicy` (interface) | turn a ticket and a duration into cents | no |
| `ParkingLot` | own the free spots and the open tickets | yes, it is the only owner of occupancy |
| `PayStation` (variant 4) | own the payments | yes, payments only |

The operations work like this.

1. The lot keeps one min-heap of free spot ids for each tier.
2. `park` asks the spot policy for the tiers. It takes the lowest id from the first tier that has a free spot, and it stores a ticket.
3. `leave` first checks the ticket and computes the fee. Only then does it remove the ticket and return the id to the heap of its tier.

Two invariants are worth saying aloud. Every spot is either in one heap or on one open ticket, and never in both places. Every plate inside the lot has exactly one open ticket.

The lot receives its two rules in the constructor. It depends on the interfaces and never names a concrete price rule. This is why the tests can plug in a flat price without touching the lot.

**Why it is optimal:** The policy lists the usable tiers from best to worst, so the first tier with a free spot is the best tier. The heap gives the lowest id inside that tier.

The logarithm in `park` is needed when ids are only compared. Build a lot of $n$ equal spots and park $n$ vehicles. The returned ids come out sorted, so the constructor and the $n$ calls together sort them. Comparison sorting needs $\Omega(n \log n)$ comparisons, and the constructor uses only $O(n)$. The `park` calls therefore average $\Omega(\log n)$ comparisons. If any free spot of the tier is acceptable, a stack per tier makes both operations $O(1)$ expected.

The smallest-fit rule has a useful guarantee. Suppose that vehicles only arrive, and that some assignment can hold all of them. Then smallest fit parks all of them too. To see this, let the rule give vehicle $v$ the spot $s$ while a valid assignment gives it the spot $t$. Spot $s$ is a smallest free spot that fits, so $t$ is at least as large as $s$. If the valid assignment gave $s$ to a later vehicle $w$, then $w$ can take $t$ instead. The changed assignment is still valid, and the argument repeats for the next arrival. The guarantee fails once vehicles leave, as the pitfalls show.

The design itself has no single best form. I can defend it by listing which classes each new requirement touches, as follow-up 1 does.

**Complexity:** Let $n$ be the number of spots. There are three tiers, which is a constant.

- The constructor takes $O(n)$ time, because it builds each heap in linear time.
- `park` and `leave` take $O(\log n)$ time. `fee_due`, `find_ticket` and `free_count` take $O(1)$ time. The dictionary bounds are expected time.
- The memory is $O(n)$, because each spot is stored once and each open ticket holds one spot.
- `PayStation` adds $O(1)$ time to each call and one small record for each paid ticket that is still open.

**Variants:**

1. **Own tier only:** `OwnTierPolicy` returns a list with one tier. The lot does not change. This rule refuses more vehicles, but it keeps large spots free for trucks.
2. **Price by vehicle type:** `HourlyByVehiclePricing` reads the vehicle type from the ticket. This works because `fee` receives the whole ticket. An interface that received only the tier would need a change here.
3. **Daily maximum:** `DailyCapPricing` holds another pricing rule and limits its result for each 24-hour block. It uses composition, so one class works with every base rule. A subclass would be needed once per base rule. The price can never fall when a stay gets longer, as long as the base rule has the same property and never goes below zero.
4. **Pay before exit:** `PayStation` wraps the lot and keeps the payments. The lot stays unaware of payment. The states are below.

| State | Event | Next state |
|---|---|---|
| unpaid | `pay` | paid |
| unpaid | `leave` | refused |
| paid | `leave` within the exit time | closed, and the spot is free |
| paid | the exit time runs out | unpaid, and only the difference is owed |
| paid | `pay` | refused |

The station does not store the state. It stores the last payment and derives the state from the current minute. No timer job is needed to end the exit time, so the state cannot be out of date.

**Follow-ups:**

1. **A new requirement arrives:** I first say which class the change belongs to, and then I write only that class.

| New requirement | What changes |
|---|---|
| a new price rule, such as a weekend rate | one new `PricingPolicy`, which can read the entry minute from the ticket |
| a new vehicle type, such as a van | one enum value and one entry in the tier table |
| trucks may not use a certain tier | one new `SpotPolicy` |
| prepayment | a wrapper around the lot, as in variant 4 |
| a bus that takes several spots | `Ticket` and the free-spot store change, so I would say openly that this one costs more |

2. **It becomes system design:** The class borders already look like service borders. The lot becomes an occupancy service, which is the only writer of spots and open tickets. Pricing becomes a service without occupancy state, and rate tables get versions. The pay station becomes a payment service. Each lot is independent, so the lot id is a natural partition key. `leave` needs an idempotency key, because a gate may retry after a timeout. The second call must return the first receipt and must not free the spot again. The price should be stored on the receipt, so that a later rate change does not alter it.
3. **No vehicle subclasses:** In this problem, a car and a truck differ only in data. A `Car` class with no behavior of its own adds a file and no value. It also puts the fit rule inside the vehicle, although the rule belongs to the lot. I would add subclasses when types get different behavior. If the interviewer asks for a hierarchy, I would show the real one here, which is the two policy interfaces with their implementations.
4. **Abstract class or interface:** An interface states what a type can do and holds no state. An abstract class can also share fields and finished methods, and in Java or C# a class can extend only one. Here both policies share nothing, so an interface fits. Python has no `interface` keyword, so I use `ABC` with one abstract method. In C# I would write `ISpotPolicy` and `IPricingPolicy`.
5. **Enum or state objects:** With two states and three events, an enum and a few checks are shorter and easier to read. With more states, or with different behavior in every state, I would use state objects. Each one has a `transition(event)` method that returns the next state, so a new state is a new class.
6. **Several gates at once:** The search and the update inside `park` must be one step, or two gates could take the same spot. One lock owned by the lot around `park` and `leave` is a good start, because each call is short. `PayStation` needs its own lock around each call, because it checks a payment and then acts on it. With several servers, a database update that succeeds only if the spot is still free gives the same protection.
7. **Chargers:** `Spot` gets a charger flag and `Vehicle` gets an electric flag. The policy then returns pairs of tier and charger flag, and the heaps use the same pair as their key. I would ask whether the charger or the smaller tier counts first. If the charger comes first, an electric car may take the last large spot and block a truck.
8. **Test plan:** I test each vehicle type against each tier, a full lot, and the reuse of a freed spot. For prices I test 0, 60, 61, 1440 and 1441 minutes. For errors I test that a failed call changes nothing. A random test then compares the lot with a simple scan and with a price that is counted hour by hour.

**Pitfalls:**

- A deep tree such as `Vehicle`, `MotorVehicle`, `Car`, `ElectricCar` copies the real world and does not help `park` or `leave`.
- If both `Spot` and `ParkingLot` store who is parked, the two records can disagree. One owner prevents this.
- Freeing the spot before computing the price is risky. If the price rule fails, the vehicle has lost its ticket and has not paid. The code computes the price first, and a test checks this order.
- Integer division rounds down, so `minutes // 60` gives the first 59 minutes away for free. Adding 1 to it charges two hours for exactly 60 minutes.
- Floats for money cause rounding errors, so the code uses whole cents.
- A call to the system clock inside `park` makes tests slow and unstable. The caller passes the time in.
- A free spot does not mean that the next vehicle fits. With one small and one medium spot, motorcycles A and B take both. After A leaves, a car is refused, because B stays in the medium spot.
- `True` counts as the integer 1 in Python, so the id checks reject booleans.

**Advice from the source for this kind of round:**

- The source finds Java, Kotlin, C# and TypeScript easier here than Python or Go, because their interface support is stronger.
- Senior and Principal loops can include this round too, and they still expect code.
- An interviewer at Principal level may sound positive even when the code has small bugs. Do not wait to be corrected. Say your design, your invariants and your test plan aloud, because they count as part of the answer.
- Keep the model simple, because the round can move on to a function that works on your classes. Keep class borders close to possible service borders.
- Practice each class skeleton in 20 minutes: parking lot, vending machine, snake game and library.
- Have one state pattern ready, which is state objects with a `transition()` method.
- The source also names a 6-step framework, but its steps were not available, so I cannot restate them.

**How to say it in the interview:**

1. "I will confirm the fit rule, the price rule and when the driver pays. Then I will name the classes before I write code."
2. "The lot is the only owner of changing state. Vehicles, spots, tickets and receipts are immutable."
3. "Two rules are likely to change, the tier choice and the price. I put each one behind an interface and pass it to the lot."
4. "I will code `park` and `leave` now. I keep free ids per tier in a heap, so both take $O(\log n)$ time. I compute the fee before I change any state."
5. "My invariant is that each spot is either free or on one open ticket. My tests cover a full lot, minute 60 and 61, and a ticket that is used twice."
6. "For your new requirement, only this class changes. If this grows into a service, occupancy, pricing and payment are the natural borders."
