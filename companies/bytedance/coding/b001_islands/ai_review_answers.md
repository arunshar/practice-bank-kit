# b001 AI review answers

Do not read this file before you finish the review in `ai_review.md`. The line numbers refer to the original `ai_candidate.py`.

**Bug 1:** `merge_block_summaries`, inner function `stitch`, lines 353 to 356. The merge subtracts more joins than really happen.

- **What is wrong:** The function subtracts 1 for every distinct pair of labels that face each other. It ignores the return value of `sets.union`. When a chain of blocks closes a loop, the last pair already belongs to one set, so that contact joins nothing. The set of pairs removes repeats along one side only, and it cannot see a loop through several blocks.
- **Minimal input:** `num_islands_in_blocks([[1, 1], [1, 1]], 1, 1)`
- **Wrong output:** 0. The four blocks have 4 components and 4 contacts.
- **Right output:** 1. Only 3 of the 4 contacts join separate sets.
- **Caught by:** `CountTests.test_all_land_and_all_water`, `test_example_ring_with_center`, `test_nested_rings_cut_by_blocks`, `test_random_against_brute_force` and `test_random_block_sizes`. `BlockTests.test_two_contacts_between_the_same_pair_merge_once` still passes, because the set of pairs handles that case.
- **Fix:**

```diff
-        for a, b in contacts:
-            sets.union(a, b)
-        return len(contacts)
+        return sum(sets.union(a, b) for a, b in contacts)
```

- **Why an LLM makes this mistake:** The model remembers that two blocks can touch in several places, and it removes duplicate pairs. That handles the well-known case, so the code looks careful. The model does not go on to check loops through more than two blocks. A union-find whose result nobody reads is the sign to look for.

**Bug 2:** `_canonical`, line 150. The option `allow_turns` ignores mirror images.

- **What is wrong:** The variable `mirrored` holds `(-r, -c)`. Changing both signs is a half turn, which is already one of the four rotations. A mirror image changes one sign only. The function therefore builds each rotation twice and never builds a reflection.
- **Minimal input:** `count_distinct_shapes(grid, allow_turns=True)` on the grid `0110110`, `1100011`, which holds an S shape and a Z shape.
- **Wrong output:** 2. For the same grid, `count_islands_sharing_shape(grid, allow_turns=True)` returns 0.
- **Right output:** 1, and `count_islands_sharing_shape` returns 2.
- **Caught by:** `ShapeTests.test_mirror_image_that_no_rotation_gives`. `ShapeTests.test_turns_allowed` still passes, because a corner of three cells equals one of its own rotations after a mirror. `ShapeTests.test_random` also passes with its fixed seed, so only one test protects this rule.
- **Fix:**

```diff
-        mirrored = [(-r, -c) for r, c in rotated]
+        mirrored = [(r, -c) for r, c in rotated]
```

- **Why an LLM makes this mistake:** Sign changes on coordinates look alike, and the model names the variable for what it intends. The name and the docstring then make the line look correct. The code also has the expected structure of eight keys, so a quick reader counts eight and moves on.

**Bug 3:** `island_perimeters`, line 184. The function takes quadratic time on a large island.

- **What is wrong:** `island` is a list, so `not in island` scans it from the start. An island of $k$ cells needs $4k$ lookups of up to $k$ steps each, which is $O(k^2)$ time. The module docstring promises linear time.
- **Minimal input:** There is no small input with a wrong answer, because the returned numbers are correct. Use an all-land square and double its side: `island_perimeters([[1] * n for _ in range(n)])`.
- **Wrong output:** The time grows about 16 times when the side doubles. One run took 0.32 seconds for `n = 60` and 4.96 seconds for `n = 120`.
- **Right output:** The time should grow about 4 times, because the number of cells grows 4 times. With the fix, the same run took 0.003 seconds and 0.011 seconds. The answers are `[240]` and `[480]` in both versions.
- **Caught by:** silent: no existing test catches it. The perimeter tests use grids of at most 7 by 7 cells.
- **Fix:**

```diff
     for island in _islands(grid):
         exposed = 0
+        members = set(island)
         for r, c in island:
             for dr, dc in DIRECTIONS:
-                if (r + dr, c + dc) not in island:
+                if (r + dr, c + dc) not in members:
                     exposed += 1
```

- **Test that catches it:** Add this method to `PerimeterTests`, and add `import time` at the top of the test file. The time limit is far above the fixed version and far below the buggy one.

```python
    def test_large_island_takes_linear_time(self):
        size = 120
        grid = [[1] * size for _ in range(size)]
        start = time.perf_counter()
        self.assertEqual(island_perimeters(grid), [4 * size])
        self.assertLess(time.perf_counter() - start, 1.0)
```

- **Why an LLM makes this mistake:** The expression `x not in island` reads like plain English and works for lists and sets alike. The helper returns a list because the shape and area functions need one, and the model reuses it without asking what the lookup costs. Small tests cannot show the difference.

**Scoring:** Give up to 3 points for each bug, for a total of 9.

- **1 point:** The reviewer names the right line and says what is wrong.
- **1 point:** The reviewer proves it with a concrete input, the actual output and the expected output. For Bug 3, a measured growth rate or a clear $O(k^2)$ argument counts.
- **1 point:** The fix is small and correct, and the other tests stay green.

| Points | Reading |
|---|---|
| 8 to 9 | This is a strong review. It includes the silent bug and a test for it. |
| 5 to 7 | This is a passing review. Usually the two bugs that fail tests were explained well, and the quadratic step was missed. |
| 3 to 4 | The reviewer followed the red tests but did not read the code closely. |
| 0 to 2 | Repeat the card after you review the block merge and the shape key in `solution.md`. |

Subtract 1 point for each correct piece of code that the reviewer reports as a bug and changes without proof.
