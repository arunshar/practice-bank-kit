# n006: Fix a cache key bug, then make an LRU cache survive crashes

**Kind:** coding | **Topic:** trees, tries and linked lists | **Roles:** SWE, MLE | **Level:** not stated | **Round:** phone screen and onsite coding (55 min), coding question 2 | **Reported month:** Oct 2026 (last asked 14 Oct) | **Difficulty:** medium | **Frequency:** high | **Mentions:** 10

**Source:** a reported Anthropic interview (Oct 2026). The source gives the two method names, the rules of both parts, one variant and three follow-up topics. It hides the body of the starter code and its approach notes, and one follow-up shows only its title. The listing card counts 10 related discussions.

## Problem

You are given a class `LRU` that wraps any function and remembers its results. It has two methods.

- `generate_key(self, *args, **kwargs)` builds the lookup key for one set of arguments. The version you receive has a bug.
- `call(self, func, *args, **kwargs)` looks the key up. On a hit it returns the remembered result. On a miss it runs `func`, remembers the result, and removes the entry that has gone unused for the longest time when the cache is over its capacity.

**Part 1, the bug hunt:** Repair `generate_key`. It has to accept any positional and keyword arguments. The key has to be hashable, and equal arguments have to give an equal key. The order in which the caller writes the keyword arguments must not matter.

The source does not show the faulty body. This stand-in was written for practice:

```python
def generate_key(self, *args, **kwargs):
    return (args, tuple(kwargs.items()))
```

**Part 2, the durable cache:** The cache must now survive a crash of its process.

- The constructor also receives a `file_path`.
- Every new result has to be on disk before `call` returns. Each write opens the file in append mode and adds one record.
- At startup the cache reads the same file, splits it back into records and rebuilds its memory. You decide how one record is separated from the next. Assumption 10 states the choice that the tests use, so make your own choice before you read it.
- The recovered cache must hold exactly the entries that were in memory at the crash. It must also hold them in the same order of use, so that the next removal is the one that would have happened without the crash.

Write these names, so that the tests can find them:

- `LRU(capacity)` for Part 1, with `generate_key`, `call`, `items()` and `len()`. The method `items()` returns `(key, value)` pairs with the least recently used pair first.
- `DurableLRU(capacity, file_path, sync=True)` for Part 2, with the same methods.

## Examples

**Example 1 (from the source):** `f(a=1, b=2)` and `f(b=2, a=1)` must produce the same key. This is the only example that the source gives.

**Example 2 (written for this bank):** The capacity is 2, and `same(x)` returns `x`.

| Step | Action | Does `same` run? | Values afterward, oldest first |
|---|---|---|---|
| 1 | `call(same, "A")` | yes | A |
| 2 | `call(same, "B")` | yes | A, B |
| 3 | `call(same, "A")` | no | B, A |
| 4 | the process dies and a new cache opens the file | no | B, A |
| 5 | `call(same, "C")` | yes | A, C |

Step 5 has to remove B. A cache that recovers the order A, B would wrongly remove A.

**Example 3 (written for this bank):** The calls `f([1, 2])`, `f(opts={"p": [1], "q": 2})` and `f(1, b={"x": {"y": 3}})` must all work. The call `f(opts={"q": 2, "p": [1]})` must be a hit after the second one.

## Constraints

- The source gives no size limits. It asks for keys that work on positional arguments, keyword arguments, a mix of both, and keyword values that are lists or dictionaries.
- The function name identifies the function, and the source guarantees that it is unique.
- A useful practice target from the source is to finish the durable part in under 20 minutes.

## Variants

1. **Three-part key (source):** One starter version builds its key from the function name, the JSON text of the positional arguments and the JSON text of the keyword arguments. Write `simple_key(func_name, args, kwargs)`, which returns those three parts as a tuple and passes Example 1.
2. **Append-only log (source):** The work of one write must not grow linearly with the size of the cache, so you may not rewrite the whole dictionary. Add one `{key, value}` record on every access, for hits and for misses. During recovery, the last record of a key decides its place in the order, and its last written value is the value. Write `AccessLogLRU(capacity, file_path, sync=True)`.
3. **A file with a bounded length (the source names the idea, and the interface is mine):** Write `BoundedLogLRU(capacity, file_path, max_records, sync=True)`. After each call the file holds at most `max_records` lines, and recovery still gives the exact contents and order.

## Follow-ups

1. Is the whole system limited by the CPU or by input and output?
2. How should removals from the cache interact with the file? When would you record a removal, and when can you leave it out?
3. How would you make the cache safe when several processes use it? Only the title of this follow-up was visible.
4. How do you keep the file from growing without limit, and how does that interact with the capacity? The source names this as a topic to prepare.

## Assumptions

Each choice below was made for this bank, unless it says otherwise.

1. **Capacity:** It is an `int` of at least 1. Any other value, `True` included, raises `ValueError`.
2. **Function identity:** `call` uses `func.__name__`, because the source says that names are unique. A callable without a `__name__` raises `TypeError`. Two lambdas share one name, so they break the guarantee.
3. **Argument types:** Keys support `None`, `bool`, `int`, `float`, `str`, `bytes`, `list`, `tuple`, `dict`, `set` and `frozenset`, nested in any way. Any other type raises `TypeError` before the function runs. A subclass of these types counts as another type.
4. **Type differences:** `1`, `1.0`, `True` and `"1"` give four different keys. A list and a tuple differ, and so do the dictionary keys `1` and `"1"`. The calls `f(1)` and `f(x=1)` also differ, and so do `f(0.0)` and `f(-0.0)`. The three-part key of Variant 1 merges some of these cases.
5. **Dictionary order:** The order inside a dictionary argument does not matter at any depth.
6. **Same key across runs:** The key of the same arguments is the same in every process, because recovery depends on it.
7. **Results:** `LRU` returns the same object that the function returned. The durable classes support the types of item 3 for results. Another type raises `TypeError` and changes nothing. A result for a durable class may nest containers at most 100 deep, and a deeper one raises `TypeError` in the same way. In the durable classes, changing a returned list must not change the cache. `LRU` hands out the stored object, so a change to that object shows in the cache.
8. **`None` and errors:** `None` is a normal result and is remembered. When the function raises, nothing is stored or written.
9. **What counts as a use:** A hit and a miss both make the entry the newest one. `items()` and `len()` are not uses.
10. **Record format:** Every record ends with a newline byte, and no record contains another newline byte. One call of `DurableLRU` adds at most one record. The tests cut the file at each byte and rely on this rule.
11. **A cut or unreadable last record:** It is dropped, and the file is shortened so that later records start on a clean line. A last record without its newline counts as cut. An unreadable record that has another byte after it raises `ValueError`, and the file is left alone.
12. **Failed write:** When the write or `os.fsync` raises, `call` raises the same error. Memory and the file stay as they were before the write. The rewrite of Variant 3 runs after the access is recorded, so a failed rewrite raises but keeps that access.
13. **`sync`:** With `sync=True` each access calls `os.fsync`. With `sync=False` the data only reaches the operating system.
14. **A new capacity at restart:** The recovered cache holds the most recently used entries of the file, up to the new capacity.
15. **`max_records`:** It is an `int` of at least `2 * capacity`. A smaller or different value raises `ValueError`.
16. **Concurrency:** One thread of one process uses the file at a time. Follow-up 3 discusses the general case.
