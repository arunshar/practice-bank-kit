# u010 AI review answers

Read this only after your own attempt. Line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `RuleBasedLimiter.allow`, lines 290 to 295. The slot expiry times sit in a deque, and the code removes expired slots only from the front.

- **What is wrong:** The deque is sorted by expiry only while the window stays the same. After a change to a shorter window, a later request can expire before an earlier one. The expired slot is then stuck behind a live one and still counts, so the limiter denies requests that it should accept.
- **Minimal input:**

  ```python
  limiter = RuleBasedLimiter(Rule(2, 10))
  limiter.allow("a", "/x", 0)      # True, holds its slot until 10
  limiter.set_rule(Rule(2, 3))
  limiter.allow("a", "/x", 1)      # True, holds its slot until 4
  limiter.allow("a", "/x", 4)      # wrong output: False, right output: True
  ```

- **Caught by:** `TestRules.test_change_at_run_time` and `TestRules.test_random_against_brute`.
- **Fix:** Keep the expiry times in a min-heap. Also add `import heapq` and change the type of `_slots` to `dict[tuple[str, str], list[int]]`.

  ```diff
  -        slots = self._slots.setdefault((user_id, endpoint), deque())
  +        slots = self._slots.setdefault((user_id, endpoint), [])
           while slots and slots[0] <= timestamp:
  -            slots.popleft()
  +            heapq.heappop(slots)
           if len(slots) >= rule.limit:
               return False
  -        slots.append(timestamp + rule.window)
  +        heapq.heappush(slots, timestamp + rule.window)
  ```

- **Why an LLM makes this mistake:** The deque is the standard answer for the base limiter, and the same pattern is copied into the follow-up. The new rule breaks the sorted order that the pattern needs, and nothing in the copied lines shows that.

**Bug 2:** `UserTokenBuckets.allow`, lines 160 to 164. Two threads can create two buckets for the same new user.

- **What is wrong:** The code looks for the bucket without the lock and then stores a new one under the lock, but it does not look again. Two threads can both find nothing. Each one then stores and uses its own full bucket, so the user gets more tokens than `capacity`. The lock protects the write alone, and the check and the write must be one step.
- **Minimal input:** Use `UserTokenBuckets(1, 1)`, where two threads both call `allow("u", 0)` for the first time.

  | Step | Thread A | Thread B |
  |---|---|---|
  | 1 | `get("u")` returns `None` | |
  | 2 | | `get("u")` returns `None` |
  | 3 | stores bucket A and takes its token | |
  | 4 | | stores bucket B and takes its token |

  The wrong output is `True` and `True`. The right output is one `True` and one `False`. A single thread never shows the bug. To force this order in a test, use a `str` subclass whose `__hash__` sleeps, such as `SlowKey` in the test file.
- **Caught by:** `TestThreads.test_new_user_gets_one_bucket`.
- **Fix:** Look again while holding the lock.

  ```diff
           if bucket is None:
  -            bucket = TokenBucket(self._capacity, self._refill_rate)
               with self._buckets_lock:
  -                self._buckets[user_id] = bucket
  +                bucket = self._buckets.get(user_id)
  +                if bucket is None:
  +                    bucket = TokenBucket(self._capacity, self._refill_rate)
  +                    self._buckets[user_id] = bucket
  ```

  `setdefault` inside the lock is a shorter fix with the same effect.
- **Why an LLM makes this mistake:** The code has a lock, a fast path and a slow path, so it looks like double-checked locking. The second check is the one part that has no visible effect in a single-threaded example, so it is easy to leave out.

**Bug 3:** `LeakyBucketQueue.schedule`, lines 181 and 182. The clock moves before the user id is checked.

- **What is wrong:** `question.md` says that an invalid call changes no state. Here a call with a bad `user_id` raises `ValueError`, but it has already stored its timestamp. All users share this clock, so one rejected call with a late timestamp makes later valid calls from every user fail. The other classes check the id first.
- **Minimal input:**

  ```python
  queue = LeakyBucketQueue(5, 10)
  queue.schedule("", 50)           # raises ValueError, as it should
  queue.schedule("u", 3)           # wrong output: ValueError, right output: 3
  ```

- **Caught by:** silent: no existing test catches it. `TestValidation.test_bad_calls_change_nothing` covers three limiters and leaves this class out. `TestLeakyBucket.test_invalid_calls` sends an empty id at time 4, but its next valid call is at time 7, so the moved clock does no harm there.
- **Fix:** Check all arguments first, and change state after that.

  ```diff
  -        self._timeline.advance(timestamp)
           _require_text("user_id", user_id)
  +        self._timeline.advance(timestamp)
  ```

- **Missing test:** Add this method to `TestLeakyBucket`.

  ```python
  def test_rejected_call_does_not_move_the_clock(self):
      queue = LeakyBucketQueue(5, 10)
      with self.assertRaises(ValueError):
          queue.schedule("", 50)
      self.assertEqual(queue.schedule("u", 3), 3)
  ```

- **Why an LLM makes this mistake:** `advance` looks like one more input check, because it raises `ValueError` too. The order of two checks seems harmless until you notice that one of them also writes state.

**Scoring:** There are 3 bugs. Give yourself up to 3 points for each one, and 1 more for the missing test.

- **Find (1 point):** You named the function and the rule that it breaks.
- **Prove (1 point):** You gave a small input with the wrong output and the right output. For bug 2, a clear order of thread steps counts.
- **Fix (1 point):** Your change repairs the bug and breaks no other test.
- **Missing test (1 point):** You wrote a test for bug 3 that fails before the fix and passes after it.

| Points | Reading |
|---|---|
| 9 to 10 | Strong. You checked the code against the statement and did not stop at the failing tests. |
| 6 to 8 | Good. You probably fixed what the tests showed and missed the silent bug or a proof. |
| 3 to 5 | Practice again. Read each class against the assumptions in `question.md` before you run anything. |
| 0 to 2 | Solve `exercise.py` first, and then return to this card. |

Take away 1 point for each correct piece of code that you reported as a bug without a failing input.
