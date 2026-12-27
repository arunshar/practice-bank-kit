# n024: Key-value store with nested transactions and value counts

**Metadata:** kind coding, topic stacks, queues and monotonic structures, roles not given, level not given, round not given, reported month not given (the list was seen in Dec 2026), difficulty untagged, mentions 1.

**Source:** a reported Anthropic interview (2026). Only a title was available. It names an in-memory key-value store with nested transactions and value counts. The rest of this page restates the usual form of that problem, so the real question may differ.

## Problem

Build an in-memory store that maps keys to values. Callers can group changes into transactions, and one transaction can be opened inside another. The store can also report how many keys hold a given value.

Write this class:

```python
class TransactionStore:
    def set(self, key: Hashable, value: Hashable) -> None: ...
    def get(self, key: Hashable) -> Any: ...
    def delete(self, key: Hashable) -> bool: ...
    def count(self, value: Hashable) -> int: ...
    def begin(self) -> None: ...
    def rollback(self) -> None: ...
    def commit(self) -> None: ...
```

- **set:** It makes the key hold the value and replaces any earlier value.
- **get:** It returns the current value, or `None` when the key is missing.
- **delete:** It removes the key. It returns `True` when the key was present and `False` otherwise.
- **count:** It returns how many keys hold the value now.
- **begin:** It opens a transaction inside the innermost open one.
- **rollback:** It undoes every change made since the innermost open `begin`, and it closes that transaction.
- **commit:** It closes the innermost transaction and keeps its changes. If a parent is open, the changes now belong to the parent, so a rollback of the parent still undoes them.

Every read, including `count`, sees all changes made so far, whether or not they are committed. `rollback` and `commit` raise `NoTransactionError` when no transaction is open.

## Examples

The source shows no examples. All four examples here are mine.

**Example 1:** This example has counts and no transaction.

| Call | Result |
|---|---|
| `set("a", 10)`, `set("b", 10)` | |
| `count(10)` | `2` |
| `count(20)` | `0` |
| `set("b", 30)` | |
| `count(10)` | `1` |
| `delete("a")` | `True` |
| `get("a")` | `None` |
| `count(10)` | `0` |

**Example 2:** Two transactions are rolled back, one after the other.

| Call | Result |
|---|---|
| `set("a", 1)`, `begin()`, `set("a", 2)`, `begin()`, `delete("a")` | the delete returns `True` |
| `get("a")` | `None` |
| `rollback()`, then `get("a")` | `2` |
| `rollback()`, then `get("a")` | `1` |
| `count(1)` and `count(2)` | `1` and `0` |
| `rollback()` | raises `NoTransactionError` |

**Example 3:** The inner transaction commits, and then the outer one rolls back.

| Call | Result |
|---|---|
| `set("a", 1)`, `begin()`, `begin()`, `set("a", 5)`, `set("b", 5)`, `commit()` | |
| `count(5)` | `2` |
| `rollback()`, then `get("a")` | `1` |
| `get("b")` | `None` |
| `count(5)` | `0` |

**Example 4:** This example uses the text commands of variant 2. The input is `SET a 1`, `BEGIN`, `SET a 2`, `BEGIN`, `SET b 2`, `COUNT 2`, `COMMIT`, `ROLLBACK`, `GET a`, `GET b`, `COUNT 2`.

- When `COMMIT` closes one transaction, the output is `2`, `1`, `NULL`, `0`.
- When `COMMIT` closes all transactions, the output is `2`, `NO TRANSACTION`, `2`, `2`, `2`.

## Constraints

The source gives no limits. I chose these limits for practice:

- The store can hold up to about 100,000 keys.
- Transactions can be nested up to about 50,000 levels deep.
- `get`, `set`, `delete`, `count` and `begin` must not slow down as the store grows or as the nesting gets deeper.
- One thread uses the store, and nothing is written to disk.

## Variants

The source shows no variants. These two are common forms of the problem.

1. **Commit closes everything:** Add `commit_all()`. It makes the changes of every open transaction permanent and closes all of them. It raises `NoTransactionError` when none is open.
2. **Text commands:** Write `run_commands(lines, commit_closes_all=False) -> list[str]`. It starts with an empty store and returns the printed lines.
   - The commands are `SET key value`, `GET key`, `DELETE key`, `COUNT value`, `BEGIN`, `ROLLBACK`, `COMMIT` and `END`.
   - `GET` prints the value or `NULL`, and `COUNT` prints a number.
   - `ROLLBACK` and `COMMIT` print `NO TRANSACTION` when nothing is open.
   - The other commands print nothing, and `END` stops the run.

## Follow-ups

The source shows no follow-ups. An interviewer is likely to ask questions like these:

1. What does each operation cost, and what does a transaction cost in memory?
2. What changes if many threads use the store?
3. How would you make committed data survive a crash?
4. How would you let several clients hold separate open transactions at once?
5. How would you list the keys that hold a value, and not only count them?
6. How would you test this class?

## Assumptions

1. `commit` closes only the innermost transaction. The version that closes all of them is variant 1.
2. A missing key gives `None` from `get`. For this reason `None` is not a legal value, and `set` raises `ValueError` for it. `count(None)` returns 0.
3. `delete` on a missing key changes nothing and returns `False`.
4. `commit` and `rollback` with nothing open raise `NoTransactionError` in the class. The text form prints `NO TRANSACTION`.
5. Keys and values must be hashable. `set` raises `TypeError` for others, and the store stays unchanged.
6. Equality follows Python, so `1`, `1.0` and `True` are the same key and count as the same value.
7. A key set twice to the same value counts once.
8. An empty transaction is legal, and closing it changes nothing.
9. Values are replaced through `set`. Nobody changes a stored object in place.
10. Text command names are upper case, and keys and values are words without spaces. Every value is text, so `1` and `1.0` differ there. Blank lines are skipped. An unknown command or a wrong number of arguments raises `ValueError`.
11. In the text form, a stored word `NULL` prints the same as a missing key.
