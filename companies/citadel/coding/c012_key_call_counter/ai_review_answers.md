# c012 AI review answers

The candidate has three planted bugs. The existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

## The bugs

**Bug 1:** `ConcurrentKeyCallCounter.count`, line 90, reads its answer after it releases the lock.

- **What is wrong:** The add on line 89 is safe, so no call is lost. The return value comes from a second read, `self.peek(key)`, which takes the lock again. Another thread can count the same key between the two steps. Both calls then return the same number, and a smaller number is never returned. The statement says that N calls on one key must return each of 1 to N exactly once.
- **Minimal input:** Two threads each call `count("hot")` once on a new counter. Thread A adds its call and releases the lock. Thread B then runs its whole call before thread A reads.
- **Wrong output:** Thread A returns 2 and thread B returns 2.
- **Right output:** One thread returns 1 and the other returns 2.
- **Caught by:** `TestConcurrent.test_threads_on_one_hot_key`, `TestConcurrent.test_threads_on_several_keys` and `TestConcurrent.test_threads_race_on_first_insert`. These tests depend on thread timing. All three failed in each of 25 runs when this card was built.

This script forces the bad order without luck. The fourth hash of the key in the candidate happens after the first lock is released, and the script starts the other call there. It prints 2 and then 2 on the candidate. After the fix, the first call hashes the key only three times, so the script prints only 1.

```python
import threading
from ai_candidate import ConcurrentKeyCallCounter

counter = ConcurrentKeyCallCounter(1)

class Key(str):
    hashes = 0

    def __hash__(self):
        Key.hashes += 1
        if Key.hashes == 4:
            other = threading.Thread(target=lambda: print(counter.count(Key("hot"))))
            other.start()
            other.join()
        return str.__hash__(self)

print(counter.count(Key("hot")))
```

**Fix:**

```diff
         with stripe.lock:
-            stripe.totals[key] = stripe.totals.get(key, 0) + 1
-        return self.peek(key)
+            total = stripe.totals.get(key, 0) + 1
+            stripe.totals[key] = total
+            return total
```

**Why an LLM makes this mistake:** The write is inside the lock, so the method looks safe. Reusing `peek` also looks like good style. A model often protects the update and forgets that the returned number belongs to the same critical section.

**Bug 2:** `SharedKeyCallCounter.count`, lines 143 and 157, treats an empty request id as no request id.

- **What is wrong:** Both lines test `if request_id:`. The empty string is false in Python, so the code neither looks up the id `""` nor stores it. The statement says that the empty string is a valid request id.
- **Minimal input:** On a new file, call `count("k", request_id="")` twice, and then call `peek("k")`.
- **Wrong output:** The calls return 1 and 2, and `peek` returns 2.
- **Right output:** The calls return 1 and 1, and `peek` returns 1.
- **Caught by:** `TestShared.test_repeated_request_counts_once`, which reports `4 != 3`.

**Fix:** Change both lines. If only one line changes, the repeat is still counted, or it fails.

```diff
-            if request_id:
+            if request_id is not None:
                 row = self._db.execute(
...
-            if request_id:
+            if request_id is not None:
                 self._db.execute(
```

**Why an LLM makes this mistake:** `if value:` is the most common Python form for an optional argument, and it is right for most objects. The same method checks `is not None` a few lines earlier, so a quick reader assumes that the later checks match.

**Bug 3:** `SharedKeyCallCounter.__init__`, line 112, ignores `timeout_seconds`.

- **What is wrong:** The constructor stores the argument in `self._timeout_seconds`, but nothing reads that attribute. `sqlite3.connect` therefore uses its own default of 5 seconds. The argument should say how long a call may wait for the other applications. The default should be 30 seconds.
- **Minimal input:** Open the counter with `timeout_seconds=0.05`. Let another connection hold the write lock with `BEGIN EXCLUSIVE`, and call `count("k")`.
- **Wrong output:** The call fails after about 5 seconds.
- **Right output:** The call fails after about 0.05 seconds.
- **Second input:** Keep the default of 30 seconds, and let another application hold the lock for 7 seconds. The candidate raises `database is locked` after about 5 seconds. The right code waits 7 seconds and returns 1.
- **Caught by:** silent: no existing test catches it. `test_a_blocked_call_times_out_and_counts_nothing` uses this argument, but it checks only that some exception is raised. It never checks how long the call waited.

**Fix:**

```diff
-        self._db = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
+        self._db = sqlite3.connect(
+            path, timeout=timeout_seconds, isolation_level=None, check_same_thread=False
+        )
```

The two attributes `self._path` and `self._timeout_seconds` are then unused, and you can delete them.

**Missing test:** Add this method to `TestShared`, and add nothing to the imports. It fails on the candidate and passes on the reference solution.

```python
    def test_timeout_argument_limits_the_wait(self):
        path = os.path.join(self.folder.name, "wait.db")
        c = SharedKeyCallCounter(path, timeout_seconds=0.05)
        self.addCleanup(c.close)
        other = sqlite3.connect(path, isolation_level=None)
        self.addCleanup(other.close)
        other.execute("BEGIN EXCLUSIVE")
        start = time.monotonic()
        with self.assertRaises(sqlite3.OperationalError):
            c.count("k")
        waited = time.monotonic() - start
        other.execute("ROLLBACK")
        self.assertLess(waited, 2.0)
```

**Why an LLM makes this mistake:** The model copies the required signature and saves each argument on `self`, so the code looks complete. The library has its own default, so the missing argument causes no error.

## Which fix changes which test

| Fixed bug | Tests that still fail |
|---|---|
| none | the three thread tests of `TestConcurrent`, and `test_repeated_request_counts_once` |
| Bug 1 only | `test_repeated_request_counts_once` |
| Bug 2 only | the three thread tests of `TestConcurrent` |
| Bug 3 only | the same four tests as with no fix |
| Bugs 1 and 2 | no test fails, although bug 3 is still there |

**Scoring:** Give up to 3 points for each of the 3 bugs, for a total of 9.

- **1 point:** You name the function and say what is wrong.
- **1 point:** You prove it with an input, the wrong output and the right output. For bug 1, a clear order of steps for two threads is enough.
- **1 point:** Your fix is small and right, and you name the test that catches the bug or write the missing one.

| Score | Reading |
|---|---|
| 8 to 9 | You found all three bugs, and that includes the silent one. |
| 5 to 7 | You handled the failing tests well. Next time, check each argument against the statement after the tests pass. |
| 0 to 4 | Read variants 2 and 3 in `question.md` again, and then repeat the card on another day. |

Take off 1 point for each correct piece of code that you report as a bug without a failing input.
