# r016: In-memory key-value store with transactions

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** not stated | **Reported:** month not stated (the listing was seen in Dec 2026) | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Rippling interview (month not stated). Only a two-line listing summary was available, and its end was cut off. The summary names the six operations and says that the round grows in steps. The first step is a plain store, and the second step is a single isolated transaction. The text of the next step is missing. The class names, the error rules, part 3, the variants, the follow-ups and all examples are mine, so the real question may differ.

## Problem

Build a key-value store that lives in memory and is backed by a hash map. The work comes in parts, and each part extends the one before it.

**Part 1, a plain store:** Write `PlainStore`.

- `set(key: str, value)` stores the value under the key and replaces any earlier value.
- `get(key: str)` returns the value, or `None` when the key is missing.
- `delete(key: str)` removes the key.

**Part 2, one isolated transaction:** Write `SingleTransactionStore`. It has the three methods of part 1 and these four:

- `begin()` opens a transaction. Only one can be open at a time.
- `commit()` makes all changes of the transaction permanent and closes it.
- `rollback()` drops all changes of the transaction and closes it.
- `get_committed(key: str)` returns the permanent value and ignores the open transaction. It lets a test check the isolation.

While a transaction is open, `get` sees its changes, and this includes deletes. The permanent data must not change before `commit()`.

**Part 3, nested transactions (my guess for the missing text):** Write `KeyValueStore`. It has `set`, `get`, `delete`, `begin`, `commit` and `rollback`.

- `begin()` may be called while a transaction is open. The new transaction is then a child of the current one.
- `commit()` closes the innermost transaction and hands its changes to the parent. When there is no parent, the changes become permanent.
- `rollback()` closes the innermost transaction and drops its changes.
- A read sees the changes of every open transaction, and the innermost change of a key wins.

In parts 2 and 3, `commit()` and `rollback()` raise `NoTransactionError` when nothing is open. In part 2, `begin()` raises `TransactionOpenError` when a transaction is already open.

## Examples

The source shows no examples. All four examples are mine.

**Example 1, part 1:**

```text
set("a", 1)
get("a")      -> 1
set("a", 2)
get("a")      -> 2
delete("a")
get("a")      -> None
delete("a")
get("a")      -> None
```

**Example 2, part 2:**

```text
set("a", 1)
begin()
delete("a")
set("b", 2)
get("a")              -> None
get("b")              -> 2
get_committed("a")    -> 1
get_committed("b")    -> None
rollback()
get("a")              -> 1
get("b")              -> None
begin()
delete("a")
commit()
get("a")              -> None
get_committed("a")    -> None
commit()              -> raises NoTransactionError
```

**Example 3, part 3:** The child commits, and then the parent rolls back.

```text
set("a", 1)
begin()
set("a", 2)
begin()
delete("a")
set("b", 5)
get("a")      -> None
commit()
get("a")      -> None
get("b")      -> 5
rollback()
get("a")      -> 1
get("b")      -> None
commit()      -> raises NoTransactionError
```

**Example 4, variant 1:**

```text
set("a", 1)
set("b", 1)
begin()
set("a", 2)
begin()
set("a", 3)
delete("b")
commit_all()
get("a")      -> 3
get("b")      -> None
rollback()    -> raises NoTransactionError
```

## Constraints

The source gives no limits. I chose these limits for practice:

- In parts 1 and 2, `get`, `set`, `delete`, `begin` and `rollback` must not slow down as the number of stored keys grows.
- The cost of `commit()` may depend on what the transaction changed. It must not depend on the size of the whole store.
- Transactions can be nested thousands of levels deep in part 3.
- One thread uses the store in parts 1 to 3, and nothing is written to disk.

## Variants

The source shows no variants. These are common forms of the problem.

1. **One commit closes everything:** Add `commit_all()` to `KeyValueStore`. It makes the changes of every open transaction permanent and closes all of them. It raises `NoTransactionError` when none is open.
2. **Reads under deep nesting:** `get` must not do more work when more transactions are open. Write this as `DeepNestingKeyValueStore` with the methods of part 3.
3. **Many threads:** Each thread has its own nested transactions, and it must not see the open changes of another thread. Write `ThreadSafeKeyValueStore(detect_conflicts=False)` with the methods of part 3. With `detect_conflicts=True`, the outermost `commit()` raises `ConflictError` when another thread has written a key that this transaction read from the shared store.

## Follow-ups

The source shows no follow-ups. An interviewer is likely to ask questions like these:

1. What does each operation cost in time and memory, and how does nesting change that?
2. Why not copy the whole store at `begin()`?
3. Which isolation level does the threaded version give, and which problems remain?
4. How would committed data survive a crash of the process?
5. How would you support a second open transaction from the same thread, for example one for each client?
6. How would you test this class?

## Assumptions

- **Missing part:** The summary stops after the single transaction. I chose nested transactions as part 3, because they are the usual next step.
- **Meaning of "isolated":** Open changes are visible to `get` inside the transaction only. The permanent data stays as it was until `commit()`, and `get_committed` shows it.
- **Second `begin()` in part 2:** It raises `TransactionOpenError`, a subclass of `RuntimeError`. The open transaction stays open and unchanged.
- **Nothing open:** `commit()`, `rollback()` and `commit_all()` raise `NoTransactionError`, a subclass of `RuntimeError`, and change nothing.
- **Empty transaction:** It is legal, and closing it changes nothing.
- **Deleting a missing key:** This has no effect and raises nothing. `delete` returns `None`.
- **Deleted keys and memory:** After the outermost commit of a delete, the store keeps no entry for that key. With `detect_conflicts=True`, the threaded store may keep a version number for it.
- **Storing `None`:** This is allowed. `get` then returns `None`, so a caller cannot tell it from a missing key.
- **Key type:** A key must be a `str`, and the empty string is a legal key. Any other type raises `TypeError`.
- **Values:** The store keeps a reference to the value. It does not undo a change made inside a mutable value.
- **Operations outside a transaction:** They are permanent at once.
- **Child commit:** It is not permanent. A later rollback of the parent also drops the child's changes.
- **Threads, visibility:** A thread sees its own open changes and the committed store. It sees a new commit of another thread at its next read, so two reads in one transaction can differ.
- **Threads, two commits of the same key:** The later commit wins by default. With `detect_conflicts=True`, a transaction that hits a conflict is closed and its changes are dropped. A write without a read cannot cause a conflict.
- **Threads, equal values:** Any write by another thread counts as a change, even when it stores an equal value or deletes a key that was already missing.
