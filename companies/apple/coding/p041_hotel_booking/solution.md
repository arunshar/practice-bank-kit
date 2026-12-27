# Solution p041: Hotel booking classes with concurrent callers

**Clarifying questions:**

- Is the checkout day free for the next guest? I assume yes, so a stay is the half-open range [check_in, check_out).
- Does the caller name a room, or ask for any room of a type? The reported interface names a room.
- What should a failure look like? I return a result object for a taken room and raise an error for an unknown room.
- Does the availability check hold the room? I assume no, so only `book_room` changes anything.
- Does the system run in one process or on many servers? The answer decides whether a lock is enough.

**Brute force:** Keep one list of all bookings and one lock for the hotel. A room is free when none of its bookings overlaps the new stay. Two stays $a$ and $b$ overlap exactly when $a.in < b.out$ and $b.in < a.out$. With $N$ bookings in total and $R$ rooms, `book_room` costs $O(N)$ and `check_availability` costs $O(RN)$. `SimpleHotelBookingSystem` is this build, and it is correct with many threads. It is a good first version in a 45 minute round.

**Optimal approach:** There are two insights. The first one makes the check fast, and the second one makes it safe.

1. Bookings of one room never overlap each other. If they are sorted by check-in, they are also sorted by check-out. Only two neighbors can clash with a new stay.
2. Binary search finds the first booking that starts on or after the new check-in. That booking clashes if it starts before the new check-out.
3. The booking just before it starts earlier than the new stay. It clashes if it ends after the new check-in.
4. Every booking further left ends before the left neighbor starts or on that day, so it cannot clash. Every booking further right starts even later than the right neighbor. Two comparisons are therefore enough after the search.
5. The check and the insert must be one step that no other booking of the same room can split. Each room has its own lock, and `book_room` holds it from the check to the insert.
6. `check_availability` takes each room's lock for a moment. Its answer can be out of date when the caller reads it, so `book_room` checks again.

**Why it is correct with threads:** All changes to one room happen while its lock is held, so the bookings of that room happen in some single order. Each booking sees every earlier one and is inserted only if it overlaps none of them. By induction, no two stored stays of a room overlap. A second small lock protects the id counter and the map of active bookings. The room lock is taken first and the small lock second in every method, and no method holds two room locks. A cycle of waiting threads therefore cannot form.

**Why it is optimal:** Consider methods that learn about dates only by comparing them. Let a room have $n$ one-night bookings, with a free night between each pair. Ask whether a given single night is free. Comparing the night with fixed dates splits the calendar into ranges, so each path of comparisons ends with one range of nights that all get the same answer. The $n$ booked nights are separated by free nights, so they need $n$ different paths. A tree of yes or no comparisons with $n$ leaves has depth at least $\log_2 n$. The $O(\log n)$ check matches this bound.

A hash set of booked nights is outside this model. It checks a stay of $L$ nights in $O(L)$ expected time, which is better for short stays. It costs more for stays of many years, and it stores every night.

**Complexity:** Let $n$ be the bookings of one room, $N$ all bookings, $R$ the rooms and $L$ the nights in a stay.

| Build | Check one room | Check all rooms | Book | Memory |
|---|---|---|---|---|
| `HotelBookingSystem` | $O(\log n)$ | $O(R \log n)$ | $O(\log n)$ search plus an $O(n)$ list shift | $O(N + R)$ |
| `SimpleHotelBookingSystem` | $O(N)$ | $O(RN)$ | $O(N)$ | $O(N + R)$ |
| `NoWaitHotelBookingSystem` | $O(n)$ | $O(N + R)$ | $O(n)$ per attempt | $O(N + R)$ |
| `SqliteHotelBookingSystem` | $O(N \log R + R)$ | $O(N \log R + R)$ | $O(L \log M)$, with $M$ stored nights | $O(N + M)$ on disk |

Waiting for locks is not counted. The list shift moves pointers in one block, so it is fast for tens of thousands of bookings. A balanced tree would make the insert $O(\log n)$, but Python has none in its standard library.

**Variants:**

- **Shortest build:** This is the brute force above. The code to remember is the `overlaps` line and one `with lock:` around both the check and the append.
- **Any room from a list:** `book_any_room` calls `book_room` on each candidate in turn. Each attempt is one safe step, so a lost race only means that the loop tries the next room. Calling `check_availability` first and booking the first answer would need a retry anyway.
- **Cancellation:** `cancel_booking` finds the room through the map of active bookings and then takes the room lock. It removes the id from the map under both locks, so only one of two callers can win. Check-in dates in one room are all different, so binary search finds the exact entry. The remove costs $O(n)$ for the list shift.
- **No waiting behind a slow caller:** This is optimistic concurrency. Each room holds an immutable tuple. The caller reads the tuple, checks it and builds a new one with no lock held. It then takes a lock for a moment and swaps the tuple only if the room still holds the one it read. If not, it starts again. A failed swap means that another booking of that room succeeded, so the system as a whole keeps moving. One unlucky caller can retry many times on a busy room.
- **Shared SQLite file:** The table `room_nights` has one row per booked night, and its primary key is (room, night). Two bookings that share a night need the same row, so the database refuses the second one. The insert of all nights is one transaction, and a refusal rolls back everything. `BEGIN IMMEDIATE` takes the write lock at the start. The availability query scans the bookings table, and an index on the dates would be the next step.

**What differs in PostgreSQL:** The table with one row per night works there too. PostgreSQL can also refuse overlapping ranges directly with an exclusion constraint. I did not run this snippet.

```sql
CREATE EXTENSION IF NOT EXISTS btree_gist;
CREATE TABLE bookings (
    booking_id    BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_name TEXT NOT NULL,
    room_id       TEXT NOT NULL,
    stay          DATERANGE NOT NULL CHECK (NOT isempty(stay)),
    EXCLUDE USING gist (room_id WITH =, stay WITH &&)
);
INSERT INTO bookings (customer_name, room_id, stay)
VALUES ('Ada', '101', daterange('2026-07-10', '2026-07-13', '[)'));
```

An overlapping insert fails with an exclusion violation, and the service turns that error into `ROOM_TAKEN`. PostgreSQL locks rows and lets writers work on different rooms at once, while SQLite allows one writer at a time for the whole file.

**Follow-ups:**

1. **Many threads and one room:** The bug is a gap between the check and the insert. Both callers check, both see a free room, and both insert. I close the gap with one lock per room that covers both steps. The loser waits, checks again under the lock and gets `ROOM_TAKEN`. Python's global interpreter lock does not close this gap, because threads can switch between the check and the insert.
2. **One lock for the hotel:** It is simple and correct, and a small hotel with fast in-memory checks may never notice it. It makes bookings of unrelated rooms wait for each other, and that hurts most when a call does slow work under the lock. Per-room locks let different rooms move at the same time. The cost is more objects and a lock order to respect when one call needs two rooms.
3. **Many servers:** A lock in one process does not protect another process. I move the rule into the shared database, with an exclusion constraint or a unique (room, night) key. Another choice is to lock the room's row with `SELECT ... FOR UPDATE`, check, insert and commit. A plain check followed by an insert is not safe at the default isolation level, because neither transaction sees the other's uncommitted row. Serializable isolation also works if the service retries failed transactions.
4. **Five minutes to pay:** I add a hold, which is a booking with the status "held" and an expiry time. It blocks the dates like a real booking. Payment changes it to "confirmed" only if the hold is still valid, in one atomic update. A cleanup job releases expired holds, and `book_room` can also release an expired hold that is in its way. I never keep a lock or a transaction open while a person types.
5. **Retry after a timeout:** The client sends a unique request key with each booking. The server stores the key with the result in the same transaction. A second request with the same key returns the first confirmation. Without this, the customer's own booking makes the retry fail.
6. **Two rooms together:** I take both room locks in one fixed order, such as the order of the room ids. I check both rooms, and then I insert both bookings or none. The fixed order prevents a deadlock between two callers who want the same rooms in opposite order. In a database, both inserts go into one transaction.

**Pitfalls:**

- Writing `<=` in the overlap test blocks the checkout day, so guests cannot arrive on the day when another guest leaves.
- Checking only whether the new check-in or check-out falls inside an old stay misses a new stay that covers the old one completely.
- Calling a public `is_available` and then a separate insert leaves the race open, even if each step has its own lock.
- Calling a locked method from inside another locked method blocks forever with a plain `threading.Lock`.
- Looking only at the next booking misses an earlier long stay that is still running.
- A `datetime` passes an `isinstance(x, date)` test, but it cannot be ordered against a plain date. The code rejects it at the door.

**How to say it in the interview:**

1. "I treat a stay as half-open, so the checkout day is free. Two stays overlap when each one starts before the other ends."
2. "I will have a `DateRange`, a `Booking`, a result object and the hotel class. A taken room is a normal failure, and an unknown room is an error."
3. "First I write the simple version with a scan and one lock, and I test touching stays, equal stays and a stay that covers another."
4. "Then I keep each room's bookings sorted. They never overlap, so binary search and two neighbors answer the check in $O(\log n)$."
5. "For threads, the check and the insert are one critical section. One lock per room lets different rooms move in parallel, and the availability list is only a hint."
6. "Across servers, I put the rule in the database with an exclusion constraint or a unique row per night, and I turn the violation into the same failure."
