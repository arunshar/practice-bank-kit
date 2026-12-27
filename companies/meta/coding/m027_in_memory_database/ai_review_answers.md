# m027 AI review answers

This is the answer key for `ai_candidate.py`. Line numbers refer to the original file. Read it only after your own attempt.

**Bug 1:** `TimedDatabase.delete`, line 158. A delete of an expired field reports success.

- **What is wrong:** Expired values stay in memory until a scan or a backup removes them. The method only asks whether the field is stored, and it never checks the expiry. Assumption 2 says that `delete` returns `True` only when a visible field was removed. `HistoryDatabase` also records a deletion that never happened.
- **Minimal input:**

```python
db = TimedDatabase()
db.set_with_ttl(1, "k", "f", "v", 3)   # gone at 4
db.delete(4, "k", "f")
```

- **Wrong output:** `True`
- **Right output:** `False`
- **Caught by:** `test_delete_at_the_expiry_time` is the direct test. `test_delete_of_an_expired_field_adds_no_history` and `test_against_replay` also fail. `test_example_2_expiry` passes, because its scan at time 7 removes the expired field before the delete at time 8.
- **Fix:**

```diff
         self._advance(timestamp)
         fields = self._records.get(key)
-        if fields is None or field not in fields:
+        if fields is None or field not in fields or not fields[field].visible_at(timestamp):
             return False
```

- **Why an LLM makes this mistake:** The body is a copy of the level 1 method with a timestamp added. The model remembers expiry in the read methods and forgets that `delete` also reads, because its return value depends on what is visible.

**Bug 2:** `SnapshotDatabase.backup`, line 204. The backup shares its field dictionaries with the live database.

- **What is wrong:** `self._records.copy()` copies only the outer dictionary. The inner dictionary of each key is still the live one. A later write, delete or cleanup of expired fields on that key therefore changes the backup too.
- **Minimal input:**

```python
db = SnapshotDatabase()
db.set(1, "k", "f", "old")
db.backup(2)
db.set(3, "k", "f", "new")
db.restore(4, 2)
db.get(4, "k", "f")
```

- **Wrong output:** `"new"`
- **Right output:** `"old"`
- **Caught by:** `test_example_3_backup_and_restore`, `test_restore_picks_the_latest_backup_and_ties_go_to_the_last_call`, `test_restore_brings_back_expired_and_deleted_fields` and `test_against_replay`. The test named `test_a_snapshot_is_independent_of_later_writes_and_can_be_reused` passes, because it restores before it writes, and `restore` does build new dictionaries.
- **Fix:**

```diff
-        self._backups.append(self._records.copy())
+        self._backups.append({key: dict(fields) for key, fields in self._records.items()})
```

- **Why an LLM makes this mistake:** `.copy()` reads like a full copy, and it is one for the flat dictionaries in most example code. A new key added after the backup stays out of it, so a quick check with a new key looks right. Copying the cells is not needed, because they are immutable tuples.

**Bug 3:** `HistoryDatabase.get_when`, line 252. A stored empty string is reported as missing.

- **What is wrong:** A deletion is stored as `None`, but the code tests `not value`, which is also true for `""`. Assumption 1 says that the empty string is a normal value and is never used for "missing". `get` returns `""` for the same field at the same time, so the two methods disagree.
- **Minimal input:**

```python
db = HistoryDatabase()
db.set(1, "k", "f", "")
db.get_when("k", "f", 1)
```

- **Wrong output:** `None`
- **Right output:** `""`
- **Caught by:** silent: no existing test catches it. `test_empty_value_is_a_value` calls `get_when` only after the empty value was deleted, so it expects `None`. The randomized test never writes an empty string.
- **Fix:**

```diff
-        if not value or (expires_at is not None and expires_at <= at):
+        if value is None or (expires_at is not None and expires_at <= at):
             return None
```

- **Why an LLM makes this mistake:** `if not value` is a very common Python habit for "there is nothing here". It is correct for every value except the empty one, and examples almost never use an empty value.
- **Missing test:** Add this method to `EdgeCases`. It fails on the candidate and passes after the fix.

```python
def test_get_when_returns_an_empty_value(self):
    db = HistoryDatabase()
    db.set(1, "k", "f", "")
    db.set_with_ttl(5, "k", "f", "", 2)
    db.set(9, "k", "f", "x")
    db.delete(10, "k", "f")
    for at, value in ((0, None), (1, ""), (6, ""), (7, None), (9, "x"), (10, None)):
        with self.subTest(at=at):
            self.assertEqual(db.get_when("k", "f", at), value)
```

**Scoring:** There are 3 bugs. Give each bug up to 3 points, for a total of 9.

- Give 1 point for naming the function and the reason for the error.
- Give 1 point for a failing input with both the wrong and the right output.
- Give 1 point for a correct small fix, together with the name of the test that catches it or a new test.

| Points | Meaning |
|---|---|
| 8 to 9 | This is a strong review. You found the silent bug and proved it. |
| 6 to 7 | This is a solid review. You handled both bugs that the tests show, and you may have seen the third. |
| 3 to 5 | You relied on the test output. Practice reading the code against the assumptions first. |
| 0 to 2 | Work through the reference solution again, and then repeat the card. |

Take away 1 point for each reported problem that is not a real bug and that you did not test. A comment on style is fine when you label it as style.
