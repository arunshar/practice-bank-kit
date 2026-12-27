# p005 AI review answers

The candidate has three planted bugs. Five of the 30 existing tests fail. Bug 1 causes three of the failures, bug 2 causes the other two, and bug 3 causes none.

**Bug 1:** `FlatHashMap.put`, line 258, stores the new entry in the first tombstone that it meets.

- **What is wrong:** The key may still sit further along the same probe run. The code stops before it checks, so it writes a second copy of a key that is already stored. The size is then too high, and a later `remove` deletes one copy and uncovers the old one.
- **Minimal input:** Keys 0 and 16 both start at position 0 in a table of 16.

  ```python
  m = FlatHashMap()
  m.put(0, "a")
  m.put(16, "b")
  m.remove(0)
  m.put(16, "c")
  m.size()            # wrong: 2      right: 1
  m.remove(16)
  m.contains_key(16)  # wrong: True   right: False
  m.get(16)           # wrong: "b"    right: None
  ```

- **Caught by:** `test_removed_slot_does_not_hide_an_existing_key`, `test_all_keys_collide_and_removal_at_each_position` and `test_random_against_brute_force`.
- **Fix:** Remember the first tombstone, finish the search, and use the tombstone only when the key is absent.

  ```diff
           i = _spread(h, len(self._keys))
  +        reusable = -1
           while self._keys[i] is not _EMPTY:
               if self._keys[i] is _DELETED:
  -                self._store(i, key, value, h)
  -                return
  -            if self._matches(i, key, h):
  +                if reusable < 0:
  +                    reusable = i
  +            elif self._matches(i, key, h):
                   self._values[i] = value
                   return
               i = (i + 1) & mask
  +        if reusable >= 0:
  +            self._store(reusable, key, value, h)
  +            return
           if 2 * (self._occupied + 1) > len(self._keys):
  ```

- **Why an LLM makes it:** "An insert may reuse a tombstone" is a common sentence in explanations of open addressing. The condition that the search must first prove the key absent is often left out. The code also works on every example without a remove followed by an overwrite.

**Bug 2:** `SteadyHashMap._advance_resize`, lines 224 to 227, limits the number of buckets per call and not the number of entries.

- **What is wrong:** The loop runs four times, but each pass moves a whole chain. When many keys share a bucket, one call moves all of them. The statement says that no single call moves more than `MAX_MOVED_PER_CALL` = 4 entries.
- **Minimal input:** Multiples of 16 all land in position 0 of a table of 16.

  ```python
  m = SteadyHashMap(16)
  for i in range(14):
      m.put(16 * i, i)
  m.last_moved()  # wrong: 13   right: at most 4 (4 with the fix below)
  ```

- **Caught by:** `test_limit_holds_when_every_key_collides` and `test_removes_at_the_growth_edge`. Example 4 passes, because its keys land in 13 different buckets.
- **Fix:** Let one step move one entry or skip one empty bucket.

  ```diff
           for _ in range(MAX_MOVED_PER_CALL):
  -            for entry in self._old.drain(self._next_bucket):
  -                self._new.insert(entry)
  -                self._last_moved += 1
  +            entry = self._old.heads[self._next_bucket]
  +            if entry is not None:
  +                self._old.heads[self._next_bucket] = entry.next
  +                self._new.insert(entry)
  +                self._last_moved += 1
  +                continue
               self._next_bucket += 1
  ```

  The old head must be read and advanced before `insert`, because `insert` overwrites `entry.next`.

- **Why an LLM makes it:** Incremental rehashing is usually described as moving a few buckets per call. The model repeats that known design and misses that this statement counts entries.

**Bug 3:** `_spread`, line 30, folds the hash only once, by 16 bits.

- **What is wrong:** This mix suits a 32-bit hash. Python hashes have 64 bits on a normal build. For a table of up to 65,536 positions, bits 32 and above never reach the position. Keys that differ only in those bits all share one bucket, so each call takes linear time and `n` puts take quadratic time. The statement asks for $O(1)$ time on average. All four classes use `_spread`, but `MyIntMap` keys are too small to trigger the problem.
- **Minimal input:** Integer ids that keep a shard number in the upper 32 bits have this shape.

  ```python
  [bucket_index(i << 32, 16) for i in (1, 2, 3)]
  # wrong: [0, 0, 0]   right: three different positions ([1, 2, 3] with the fix below)
  ```

  The map still returns correct values, so only the time shows the damage. In one local run, 4,000 puts of `i << 32` into `MyHashMap` took about 0.26 s with the bug and about 0.004 s with the fix.

- **Caught by:** silent: no existing test catches it. Example 3 uses only bits 16 and 17. `test_lookups_stay_cheap_when_high_bits_differ` uses `i << 16` for `i` below 1,000, so its hashes stay below bit 26. That test is also weak for a second reason. It counts calls to `__eq__`, and the code compares the stored hash first, so a long chain of different hashes adds no counted calls.
- **Fix:** Fold the upper half first.

  ```diff
       h = hash_value & _HASH_MASK
  +    h ^= h >> 32
       h ^= h >> 16
       return h & (capacity - 1)
  ```

- **Why an LLM makes it:** The line `h ^ (h >>> 16)` is well known from Java, where a hash has 32 bits. The model copies the line, adds a 64-bit mask for Python, and does not adjust the shift. Example 3 then passes and seems to confirm the code.
- **Missing test:** Add this method to `BucketIndexTests`. It fails on the candidate and passes on the reference solution.

  ```python
  def test_hash_bits_above_32_matter(self):
      self.assertEqual(len({bucket_index(i << 32, 16) for i in (1, 2, 3)}), 3)
      used = {bucket_index(i << 32, 1024) for i in range(1000)}
      self.assertGreaterEqual(len(used), 500)
  ```

**Scoring:** Give up to three points per bug, for a total of nine. Give one point for finding the bug and explaining the cause, one point for a failing input with the wrong and right outputs, and one point for a correct small fix.

- 8 or 9 points is a strong result. It needs all three bugs, including the silent one.
- 6 or 7 points is a pass. It usually means that you solved the two bugs that the tests show.
- 5 points or fewer means that you should repeat the card after a few days.
- Take away one point for each claimed bug that you cannot prove with an input.
- Say the missing test for bug 3 aloud, even if you ran out of time to write it. A reviewer who only turns the tests green stops at two bugs.
