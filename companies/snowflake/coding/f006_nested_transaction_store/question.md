# f006: Key-value store with nested transactions

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated for the base problem, senior (IC4 and above) for the disk variant | **Round:** phone screen, onsite coding and onsite system design, 60 minutes | **Reported:** Oct 2026 | **Mentions:** 4

**Source:** a reported Snowflake interview (Oct 2026). The full question page was available. It gives one example. The source rates the question hard and its frequency medium.

## Problem

Write an in-memory store that maps string keys to values. A caller can group changes into a transaction, and then keep all of them or drop all of them. A transaction can be opened inside another transaction, to any depth.

Implement the class `KeyValueStore`:

- `set(key: str, value)` stores the value under the key.
- `get(key: str)` returns the value, or `None` when the key does not exist. It also returns `None` when an open transaction has deleted the key.
- `delete(key: str)` removes the key.
- `begin()` opens a transaction. When one is already open, the new one is its child.
- `commit()` ends the innermost transaction and hands all its changes to the parent in one step. When there is no parent, the changes go into the permanent store.
- `rollback()` ends the innermost transaction and drops its changes.

A read inside a transaction sees the changes of that transaction and of every open transaction around it. When none of them touched the key, the read uses the permanent store. When no transaction is open, `commit()` and `rollback()` raise an error.

## Examples

**Example 1 (from the source):**

```text
set("a", 1)
begin()
set("a", 2)
get("a")      -> 2
begin()
set("a", 3)
rollback()
get("a")      -> 2
commit()
get("a")      -> 2
```

**Example 2 (mine), a delete inside a transaction:**

```text
set("a", 1)
begin()
delete("a")
get("a")      -> None
begin()
get("a")      -> None
rollback()
rollback()
get("a")      -> 1
```

**Example 3 (mine), a parent that rolls back after its child committed:**

```text
begin()
begin()
set("b", 5)
commit()
get("b")      -> 5
rollback()
get("b")      -> None
commit()      -> raises NoTransactionError
```

## Constraints

- With at most one open transaction, `get`, `set` and `delete` should take $O(1)$ time on average.
- With nested transactions, be ready to state what each operation costs.
- The nesting can be very deep.
- The source gives no limits on the number of keys or calls.

## Variants

1. **Reads under deep nesting:** `get` must not do more work when more transactions are open. Write this as `DeepNestingKeyValueStore` with the same methods.
2. **Large values on disk (senior, IC4 and above):** The values are large blobs in files. The talk moves to lock contention. You write pseudocode that takes and releases a lock for one key around the disk write, and you discuss read amplification. This bank asks for running code, `DiskKeyValueStore(directory)`, with these methods:
   - `get(key)`, `set(key, value: bytes)` and `delete(key)`.
   - `update(key, change)` replaces the value by `change(old_value)`, and no other write to that key may come in between. `None` stands for a missing key in both directions.
   - `commit_batch(changes)` applies a dict of changes as one atomic commit. A `None` value deletes the key.

The method names in variant 2 and both variant class names are mine.

## Follow-ups

1. Make the store safe for many threads. The interviewer usually expects each thread to have its own nested transactions, and one lock around everything is not the hoped-for answer. This bank asks for `ThreadSafeKeyValueStore(detect_conflicts=False)`.
2. What does nesting cost for `get` and `commit`, and how can reads stay $O(1)$?
3. Compare one lock per key with one global lock. Why is a lock per key hard for `commit`, and what does taking the locks cost? (senior)
4. A disk write fails in the middle of a commit. What state is left? (senior)
5. How does a write-ahead log help the store recover? (senior)

## Assumptions

- **Error type:** The source only says "an error". `commit()` and `rollback()` raise `NoTransactionError`, a subclass of `RuntimeError`, and change nothing.
- **Deleting a missing key:** This has no effect and raises nothing. `delete` returns `None`.
- **Storing `None`:** This is allowed. `get` then returns `None`, so a caller cannot tell it from a missing key.
- **Key type:** A key must be a `str`, and the empty string is a legal key. Any other type raises `TypeError`.
- **Values:** The store keeps a reference to the value. It does not undo a change made inside a mutable value.
- **Operations outside a transaction:** They are permanent at once.
- **Child commit:** It is not permanent. A later rollback of the parent also drops the child's changes.
- **Threads, visibility:** A thread sees its own open changes and the committed store. It sees a new commit of another thread at its next read, so two reads in one transaction can differ.
- **Threads, two commits of the same key:** The later commit wins by default. With `detect_conflicts=True`, the outermost `commit()` raises `ConflictError` when another thread has written a key that this transaction read from the shared store. The transaction is then closed and its changes are dropped. A write without a read cannot cause a conflict.
- **Threads, commit order:** Any write by another thread counts as a change, even when it stores an equal value.
- **Disk, value type:** A value must be `bytes`, and `b""` is a real value. Any other type raises `TypeError` and changes nothing. An empty batch does nothing.
- **Disk, scope:** One process opens the directory at a time. The disk class has no `begin`, because `commit_batch` is what an outermost commit would call.
- **Disk, failure:** After a failed commit, a new object on the same directory shows all of that commit or none of it. The old object may raise `RuntimeError` until the directory is opened again.
