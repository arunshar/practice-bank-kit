# x025: Create one shared object lazily and safely (solution)

**Clarifying questions:**

- Which language and version should I use? The memory model decides which code is correct.
- Must the creation step run at most once, or is a discarded duplicate acceptable?
- Is creation expensive enough to need lazy setup?
- What should happen when creation fails? I retry on the next call.
- Is the object immutable after creation, or does it need its own locking?

**Brute force:** Take one lock around the whole method. The check and the creation then happen as one step, so this version is correct. Each call costs $O(1)$ time, but every call takes the lock forever. With $C$ calls there are $C$ lock acquisitions, and busy threads queue behind each other for an object that no longer changes. `SimpleShared` holds this version. In an interview I would write it first, because it is a safe base.

**Optimal approach:** The lock matters only while the object does not exist. After that, a call only needs to read a reference. The method therefore checks twice.

1. Read the published reference once into a local variable. If it is set, return it without a lock.
2. Otherwise take the lock.
3. Check again. Another thread may have built the object while this one waited.
4. If it is still missing, build the object completely, and then publish it with one assignment.

The key insight is that the second check gives "at most once", and the publishing rule gives "never half built". The two problems are separate, and each one needs its own fix. The lock alone cannot fix the second problem, because the first check runs outside the lock. In Java the reference must be `volatile`. In C++ it must be a `std::atomic` with an acquire load and a release store.

**Why it is optimal:** Let $T$ be the number of threads and $f$ the number of failed creations.

- A thread that has received the object will find it at the first check on every later call. So each thread takes the lock at most once for a call that succeeds.
- Each failed creation belongs to one lock acquisition. The total is therefore at most $T + f$, no matter how many calls are made. The self-request error is raised before the lock.
- After creation, a call does one read of the reference and one comparison. A call must learn which object to return, so it has to read something. This leaves only constant work to remove.

This argument covers the lock count after creation and the total. I do not claim that no other design takes fewer locks during creation. A hardware compare-and-swap takes none there, but it may build duplicates. The Python class `FirstPublishedShared` models that instruction with a small lock, so each thread that finishes building a candidate takes that lock once.

**Complexity:** Each call takes $O(1)$ time plus the time of `factory` when the object must be built. A caller may also wait while another thread builds. The holder uses $O(1)$ extra space.

**Variants:**

- **Eager creation (`EagerShared`):** The object is built before any thread can ask for it, so the read needs no check. This is the best choice when creation is cheap and always needed. The program pays the cost even when nobody uses the object, and a failure appears at startup. The thread that builds the holder must still hand it to other threads safely, for example by starting them afterwards.
- **Compare-and-swap (`FirstPublishedShared`):** Each early thread builds its own candidate and tries to change the reference from "missing" to its candidate. One thread succeeds. The others discard their candidate and return the winner. No thread waits for another thread's factory. Up to $T$ candidates may be built in a run without failures, so creation must be safe to repeat. A candidate that holds a socket or a file must be closed, which is the job of `on_discard`. The code first checks that the candidate is not the winner itself, because a factory may return one existing object twice. Python's standard library has no public compare-and-set, so the code models it with a small lock.

**Follow-ups:**

1. **Faults of double-checked locking:**
   - **Partly built object:** The statement `instance = new Thing()` has three steps, which are to allocate memory, run the constructor and store the reference. Without an ordering rule, the compiler or the processor may make the store visible before the constructor's writes. A second thread then passes the first check without a lock and reads default field values.
   - **Missing second check:** Two threads both see "missing", and then they take the lock one after the other. Each one builds an object.
   - **Two reads of a plain field:** In Java, the check may see the object while a second racy read for the `return` still gives null. One read into a local variable avoids this.
   - **Early publishing:** The code may assign the shared field first and fill in the object afterwards. This is wrong even without reordering.

2. **Correct version in Java:** This is right from Java 5 on, because a write to a `volatile` field happens before each later read that sees it. This code was not run, because no Java runtime was available.

```java
public final class SharedThing {
    private static volatile SharedThing instance;   // volatile is required

    private SharedThing() { /* expensive setup */ }

    public static SharedThing getInstance() {
        SharedThing local = instance;               // one volatile read on the fast path
        if (local == null) {
            synchronized (SharedThing.class) {
                local = instance;
                if (local == null) {
                    local = new SharedThing();      // build first
                    instance = local;               // publish last
                }
            }
        }
        return local;
    }
}
```

   **Correct version in C++:** Reading a plain pointer in one thread while another thread writes it is a data race, which is undefined behavior. The fix is an atomic pointer. This is the core of `shared_instance.cpp`, which also covers the other forms. That file compiled with no warnings about the code and passed its checks, and it also passed under ThreadSanitizer.

```cpp
T* p = published_.load(std::memory_order_acquire);
if (p == nullptr) {
  std::lock_guard<std::mutex> hold(mutex_);
  p = published_.load(std::memory_order_relaxed);   // the mutex orders this read
  if (p == nullptr) {
    owner_ = factory_();
    p = owner_.get();
    published_.store(p, std::memory_order_release); // pairs with the acquire load
  }
}
return *p;
```

   **Python:** The default CPython build has a global interpreter lock, and one attribute read or write is a single step for other threads. The language does not publish a formal memory model like the ones in Java and C++. The double check works in practice in CPython, and the second check is still needed, because a thread switch can happen between the check and the build. If the interviewer wants the safest claim, use the version with one lock, or create the object at module level. An import runs the module body once under an import lock.

3. **Alternatives:** I would pick from this table.

| Choice | Lazy | Locks after creation | Main limit |
|---|---|---|---|
| Static initialization in Java | partly, because it runs at the first use of the class | none in your code | A failed initializer leaves the class unusable. |
| Holder idiom in Java | yes | none in your code | It takes no runtime arguments, and it has the same failure limit. |
| Function-local static in C++11 | yes | none in the usual case | Destruction order at exit needs care. |
| `std::call_once` in C++11 | yes | depends on the library | It can cost more than a local static. |
| Compare-and-swap | yes | none | It may build duplicates. |
| Double-checked locking | yes | none | It is easy to write wrongly. |

   The holder idiom is my default in Java for a static object. The runtime initializes `Holder` once, on its first use, under a lock that it manages itself. This code was not run either.

```java
public final class SharedThing {
    private SharedThing() { }
    private static final class Holder {
        static final SharedThing INSTANCE = new SharedThing();
    }
    public static SharedThing getInstance() { return Holder.INSTANCE; }
}
```

   The compare-and-swap form in Java uses an `AtomicReference`. It was not run.

```java
private static final AtomicReference<SharedThing> REF = new AtomicReference<>();

public static SharedThing getInstance() {
    SharedThing current = REF.get();
    if (current != null) return current;
    SharedThing candidate = new SharedThing();
    return REF.compareAndSet(null, candidate) ? candidate : REF.get();
}
```

   In C++ the default is one line, `static Thing thing;` inside the function. The standard makes other threads wait until it is ready. If the constructor throws, the next call tries again.

4. **Creation fails:** The exception goes to the caller that ran the factory, and nothing is published. The lock is released, so a waiting thread tries next. A dependency that stays down would then receive one attempt per waiting thread, one after another. I would add a short retry delay in that case. The Java holder idiom cannot retry, because later uses of the class throw `NoClassDefFoundError`. That is a reason to prefer double-checked locking when creation can fail.

5. **Creation asks for itself:** With a plain lock the thread would wait for itself forever. A reentrant lock would let it in again, and it would build again without end. The code records which thread is building and raises an error at once. Two holders whose factories need each other can still deadlock when two threads start from opposite ends, so the dependencies must not form a cycle. The check also misses a factory that starts another thread and waits for it, when that thread asks for the same object. The C++ holder has no such check, so a factory that asks for itself is an error there.

6. **Testing:** Start many threads at a barrier with a slow factory, and check that it ran once and that all results are the same object. Hold the factory open, and check that a second caller does not return early. Count lock acquisitions after creation. These tests find missing checks, but they cannot prove the memory order. For that I would run ThreadSanitizer in C++ or a stress tool such as jcstress in Java, and I would argue from the memory model.

**Pitfalls:**

- Leaving out `volatile` in Java still passes most tests, so passing tests prove little here.
- Using `None` as the "missing" mark breaks a factory that returns `None`. The code uses a private marker object.
- Reading the shared field twice on the fast path is a needless risk in Java. Read it once into a local variable.
- Safe creation does not make the object itself safe. Threads that change it later still need their own rule.
- A global shared object hides a dependency and makes tests harder. Passing the object in is often the better design, and I would say so.
- The object is shared inside one process only. Several processes or machines need a different tool.

**How to say it in the interview:**

1. "I will confirm the rules first. The object is built on first use, at most once, and a failure lets the next caller retry."
2. "I will start with one lock around everything. It is correct, but every call pays for the lock."
3. "The lock is needed only during creation, so I check without it, then lock and check again."
4. "The remaining danger is publishing. The reference must not become visible before the constructor's writes, so in Java I mark it volatile, and in C++ I use an acquire load and a release store."
5. "For a static object in Java I would ship the holder idiom, and in C++ a function-local static. They leave the hard part to the language."
6. "I would test it with a barrier and a slow factory, and I would rely on the memory model for the ordering argument."
