# u001 AI review answers

Read this file only after your 30 minutes. The card has three planted bugs. Existing tests catch two of them, and one is silent. Line numbers refer to the original `ai_candidate.py`.

The inputs below use `BIKE = SlotType.BIKE` and `CAR = SlotType.CAR`.

## Bug 1

**Bug 1:** `ParkingLot.park`, lines 191 and 192, searches in the wrong order.

**What is wrong:** The outer loop walks the levels and the inner loop walks the slot types. A motorcycle therefore takes a car slot on a low level while a bike slot is free on a higher level. Assumption 3 says that the better slot type wins first across the whole lot, and the level comes second.

**Minimal input:**

```python
lot = ParkingLot([[("a0", CAR)], [("b0", BIKE)]])
lot.park(Motorcycle("M1"))
```

| Wrong output | Right output |
|---|---|
| `"a0"` | `"b0"` |

**Caught by:** `test_example_2_levels`, `test_motorcycle_in_a_car_slot_breaks_the_run` and `test_random_against_brute_force`.

**Fix:**

```diff
-        for level in self._levels:
-            for slot_type in vehicle.slot_preference:
+        for slot_type in vehicle.slot_preference:
+            for level in self._levels:
```

**Why an LLM makes this mistake:** Most parking lot code asks each level in turn to park the vehicle, and the model repeats that common shape. The order gives the right answer on a lot with one level, so a quick check does not show the problem.

## Bug 2

**Bug 2:** `HourlyRate.fee`, line 309, charges one hour too many at exact hour boundaries.

**What is wrong:** The code computes `minutes // 60 + 1`. That formula is right only when the stay is not a multiple of 60 minutes. Assumption 11 says that 0 minutes cost nothing and that 60 minutes cost one hour.

**Minimal input:**

```python
HourlyRate({Car: 300}).fee(Car("C1"), 60)
```

| Minutes | Wrong output | Right output |
|---|---|---|
| 0 | 300 | 0 |
| 60 | 600 | 300 |
| 120 | 900 | 600 |

The fees for 1 and 61 minutes are correct, which is why Example 4 still passes.

**Caught by:** `test_hourly_rate_boundaries` and `test_other_strategies`.

**Fix:**

```diff
-        started_hours = minutes // 60 + 1
+        started_hours = (minutes + 59) // 60
```

**Why an LLM makes this mistake:** The phrase "every started hour" sounds like "divide, then add one". The example in the statement uses 61 minutes, and the wrong formula agrees with it.

## Bug 3

**Bug 3:** `_Level._find_run`, line 151, looks only at car slots. `_Level.find` calls it on line 123 and does not pass the slot type.

**What is wrong:** `find` receives a slot type and checks the free count for that type. It then drops the type, and `_find_run` always searches for `SlotType.CAR`. The bus works because it uses car slots. Follow-up 5 says that a new vehicle type only needs its own `slot_preference` and `slots_needed`, and that rule fails for any vehicle that needs several bike slots.

**Minimal input:**

```python
class Trike(Vehicle):
    slot_preference = (BIKE,)
    slots_needed = 2

ParkingLot([[("a0", BIKE), ("a1", BIKE)]]).park(Trike("T1"))
```

| Wrong output | Right output |
|---|---|
| `None` | `"a0"` |

A second input shows a worse result. On a level with car slots a0 and a1 and bike slots a2 and a3, the same trike receives `"a0"`. It then holds two car slots that it may not use. The right answer is `"a2"`.

**Caught by:** silent: no existing test catches it. `test_new_vehicle_type_needs_no_change_to_the_lot` adds a van, but the van uses car slots.

**Fix:**

```diff
-        return self._find_run(count)
+        return self._find_run(slot_type, count)
```

```diff
-    def _find_run(self, count: int) -> list[_Slot]:
+    def _find_run(self, slot_type: SlotType, count: int) -> list[_Slot]:
```

```diff
-            if slot.is_free and slot.slot_type is SlotType.CAR:
+            if slot.is_free and slot.slot_type is slot_type:
```

**Test that catches it:** Add this method to `SlotKeyedTests` in `test_solution.py`. It uses the `row` helper from that file.

```python
def test_multi_slot_vehicle_follows_its_slot_preference(self):
    class Trike(Vehicle):
        slot_preference = (SlotType.BIKE, SlotType.CAR)
        slots_needed = 2

    lot = ParkingLot([row("a", "ccbb")])
    self.assertEqual(lot.park(Trike("T1")), "a2")
    self.assertEqual(lot.slots_of("T1"), ("a2", "a3"))
    self.assertEqual(lot.available_slots(0, BIKE), 0)
    self.assertEqual(lot.available_slots(0, CAR), 2)
    self.assertEqual(lot.park(Trike("T2")), "a0")
```

**Why an LLM makes this mistake:** The model writes the run search for the bus, which is the only large vehicle in the prompt. The general signature of `find` hides the fixed type inside the helper, and every named vehicle still works.

## Scoring

**Scoring:** Give one point for each part, for each bug. The maximum is 12 points.

| Part | One point when |
|---|---|
| Find | You name the function and the rule that it breaks. |
| Prove | You give a failing input with the wrong output and the right output. |
| Fix | Your change is small and correct, and it breaks no other test. |
| Test | You name the test that catches the bug, or you write one for the silent bug. |

| Points | Reading |
|---|---|
| 11 to 12 | This is a strong result. You found the silent bug by reading the code against the statement. |
| 8 to 10 | This is a good result. You probably fixed the two failing areas and missed part of the silent bug. |
| 5 to 7 | You followed the failing tests but did not review the code beyond them. |
| 0 to 4 | Repeat the card after you read `solution.md`. |

Take away one point for each reported problem that is not a real one, unless you withdraw it after a check. If all existing tests pass and you stop there, you have found only two of the three bugs.
