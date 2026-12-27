# w014: Find and fix a misused lock

**Metadata:** kind coding, topic the nearest topic, because no topic covers concurrency, role Software Engineer (full time), level new grad, phone screen, reported Aug 2026, 1 mention.

**Source:** a reported Waymo interview (Aug 2026). Only a short summary was available. The report says that a pthread lock was passed into the code and was not used correctly. It does not show the code, and it does not name the bug. The program, the function names and the examples below were all written for this bank.

**Round context:** The round lasted 45 minutes and opened with questions about old resume projects. The lock problem and its discussion then took about 30 minutes. A separate counting problem followed. The interviewer passed arrays as raw pointers, so the round needed C++ knowledge.

## Problem

**What the source says:** You receive C++ code that takes a pthread lock as an argument. The code does not use the lock correctly. Find what is wrong, explain it, and fix it.

**Practice program (written for this bank):** A fleet keeps its idle vehicles at several depots. The array `counts` holds the number of vehicles at each depot, and many threads share it. The function below moves `amount` vehicles from one depot to another.

- It returns true when the move happens.
- It returns false and changes nothing when the source has fewer than `amount` vehicles.
- It returns false and changes nothing when the target would exceed `capacity`.

```cpp
bool move_vehicles(int* counts, int size, int capacity,
                   int source, int target, int amount,
                   pthread_mutex_t lock) {
    if (source < 0 || source >= size || target < 0 || target >= size ||
        amount < 0 || capacity < 0) {
        throw std::invalid_argument("bad move");
    }
    if (counts[source] < amount) {
        return false;
    }
    pthread_mutex_lock(&lock);
    if (source != target && counts[target] > capacity - amount) {
        return false;
    }
    counts[source] -= amount;
    counts[target] += amount;
    pthread_mutex_unlock(&lock);
    return true;
}
```

The function gives correct answers when one thread calls it once. In production, some counts become negative, and vehicles disappear from the totals. After one engineer's first attempt at a fix, the whole program sometimes stops making progress.

**Your tasks:**

1. Find every locking mistake. For each one, describe a sequence of steps by two threads that shows the failure.
2. Fix the function. You may change its signature.
3. Write the same correct function in Python for the tests: `move_vehicles(counts, capacity, source, target, amount, lock)`. The lock object offers `acquire()` and `release()`.

## Examples

The source shows no examples. All of these were written for this bank, and each one starts with a free lock.

| Example | counts | capacity | source | target | amount | Result | counts after |
|---|---|---|---|---|---|---|---|
| 1 | [5, 2, 0] | 6 | 0 | 1 | 3 | true | [2, 5, 0] |
| 2 | [5, 2, 0] | 6 | 2 | 1 | 1 | false, the source has too few | [5, 2, 0] |
| 3 | [5, 2, 0] | 6 | 0 | 1 | 5 | false, the target would hold 7 | [5, 2, 0] |
| 4 | [5, 2, 0] | 6 | 0 | 1 | 4 | true, the target is exactly full | [1, 6, 0] |

**Example 5 (two threads):** The counts are [5, 0, 0] and the capacity is 6. One thread moves 5 from depot 0 to depot 1. Another thread moves 5 from depot 0 to depot 2. Exactly one call returns true. The final counts are [0, 5, 0] or [0, 0, 5].

After every example, the lock is free again.

## Constraints

The source gives none. This bank uses the following rules.

- Any number of threads may call the function at the same time, with the same array and the same lock.
- The number of depots does not change while threads are running.
- Every count starts between 0 and `capacity`.
- The lock is not reentrant. A thread that takes it twice blocks itself.
- In C++, `capacity` and all counts fit in an `int`.

## Variants

The source reports no variants. These three were written for this bank.

1. **Any block of work:** Write `run_while_locked(lock, action)`. It calls `action()` while the lock is held and returns the result. The lock must be free afterward, even when `action` raises an exception. The exception must still reach the caller.
2. **A reader:** Write `read_counts(counts, lock)`. It returns a separate list that shows all the counts as they were at one moment.
3. **One lock per depot:** Write `move_vehicles_per_depot(counts, capacity, source, target, amount, locks)`, where `locks[i]` protects `counts[i]`. The rules of the base problem stay the same. Moves that use different depots may run at the same time, and no set of calls may block forever.

## Follow-ups

The source says that the talk moved on to two broad subjects. It gives no exact questions.

1. **Multithreading in general (reported):** What goes wrong when threads share data, and which tools do you use?
2. **Lock design and analysis (reported):** How would you design a lock, and how would you analyze whether it is good? Entry w045 covers the spoken part in more depth.

These extra follow-ups were written for this bank.

3. How would you find this kind of bug in a large code base?
4. When would you use one lock, one lock per depot, or no lock?
5. A thread must wait until a depot has enough vehicles. How do you build that?
6. Can you do the same fix with the C++ standard library?

## Assumptions

- **Unknown code:** The source does not show the code. The practice program contains common lock mistakes, and nobody reported that these exact mistakes appeared.
- **Invalid input:** An index outside 0 to size minus 1, a negative amount or a negative capacity raises `ValueError` in Python and `std::invalid_argument` in C++. A negative index never counts from the end. The function does this check without touching the lock.
- **Full depot:** A target may reach exactly `capacity`. One more vehicle is a failure.
- **Empty source:** A source may reach exactly 0.
- **Zero amount:** A move of 0 returns true and changes nothing, because all counts start within the limits.
- **Same depot:** When source equals target, the result is true if the depot has at least `amount` vehicles. The counts do not change, and the capacity does not matter.
- **Waiting:** A call waits as long as it must for the lock. It has no timeout.
- **Fairness:** When several calls compete, any order is acceptable. The result must match some order in which the calls run one at a time.
- **Lock list:** In variant 3, `locks` has one lock per depot, and no lock object appears twice. A wrong length, or one shared lock for two different depots of the move, raises `ValueError`.
- **Lock object:** The Python code may rely only on `acquire()` and `release()`.
