# x025: Create one shared object lazily and safely

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** Software Engineer, Data Platform
- **Level:** not stated
- **Round:** onsite multithreading round
- **Reported month:** Mar 2026. The report places the interviews in Oct to Dec 2025.
- **Mentions:** 1 full report. The trend guide counts 2 for a joint row on concurrency basics.
- **Source:** a reported Netflix interview (Mar 2026)

Only a short summary was available. The candidate had forgotten the exact question, so the wording in the real round may differ. The candidate also reported trouble writing the code on the spot, so practice this one by hand.

## Problem

Many threads in one process share a single object, such as a client or a configuration table. Write the code that sets it up, or repair a version that is not safe.

- `getInstance()` creates the object on the first call.
- Every later call returns that same object.
- The code must be correct when many threads call it at the same time.
- It should spend as little as possible on locking.

Be ready to explain how a careless version can let one thread see an object that another thread has only partly built.

In this bank the Python version takes the creation step as a function, so that tests can watch it.

| Python name | Task |
|---|---|
| `LazyShared(factory)` | Store `factory`, a function with no arguments. Do not call it yet. |
| `get_instance()` | Return the shared object. Call `factory` to create it if it does not exist. |

## Examples

The source shows no examples. These three are mine.

**Example 1:** The object appears on the first call.

```text
shared = LazyShared(factory)      factory has run 0 times
a = shared.get_instance()         factory has run 1 time
b = shared.get_instance()         factory has run 1 time, and b is a
```

**Example 2:** Eight threads make the first call together, and `factory` takes 30 ms.

```text
factory runs 1 time
all 8 threads receive the same, fully built object
```

**Example 3:** The first run of `factory` raises `OSError`, and the second run works.

```text
shared.get_instance()             raises OSError
a = shared.get_instance()         returns the object, factory has run 2 times
b = shared.get_instance()         b is a
```

## Constraints

- The source gives no sizes and no thread count.
- `factory` succeeds at most once in the base version.
- A call that starts after the object exists must not acquire a lock.
- No caller may receive an object before `factory` has returned it.
- The tests count locks, so create any lock through the module, as in `threading.Lock()`, inside the constructor.

## Variants

The source lists no variants. It names three alternatives, and two of them become Python classes here.

- **Eager creation:** `EagerShared(factory)` builds the object at construction time, and `get_instance()` only returns it.
- **Compare-and-swap:** `FirstPublishedShared(factory, on_discard=None)` lets several threads build at the same time. One result is kept, every caller receives it, and `on_discard` is called with each extra object.
- **Simple version:** `SimpleShared(factory)` has the base behavior with no limit on locking. I added it as a starting point.

## Follow-ups

1. What are the known faults of double-checked locking, and how does reordering expose a partly built object?
2. What is a correct version under the memory model of your language, such as Java or C++?
3. What are the alternatives? The source names static initialization, the initialization-on-demand holder idiom and compare-and-swap (CAS).
4. (Mine) What happens when creation fails?
5. (Mine) What happens when the creation code asks for the same object?
6. (Mine) How would you test this?

## Assumptions

- **Language:** The source names Java and C++ as examples. The tested code is Python, `shared_instance.cpp` holds tested C++, and `solution.md` holds the Java.
- **Scope:** There is one object per holder, inside one process. Two holders are independent.
- **Failure:** An exception from `factory` reaches the caller that ran it. Nothing is stored, and the next caller tries again. Threads that were waiting go on to try as well.
- **Discarding:** `on_discard` never receives the kept object, even when `factory` returns that same object twice. An exception from `on_discard` reaches the caller whose object was discarded.
- **None and other falsy results:** `factory` may return `None`, `0` or an empty string. That result counts as created.
- **Self-request:** `factory` may not call `get_instance()` on the same holder. That call raises `RuntimeError`, and the holder stays usable.
- **Overlap rule:** A call that overlaps the creation may take a lock and wait. Only a call that starts after the creating call has returned must be free of locks.
- **Bad input:** A `factory` or `on_discard` that is not callable raises `TypeError`.
- **After creation:** The holder protects creation only. The object must handle its own thread safety when threads change it later.
- **Lifetime:** The object is never reset or replaced.
