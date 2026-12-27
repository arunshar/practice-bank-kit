# p031: Debug a key-value store scan iterator

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** Software Engineer | **Level:** ICT4 | **Round:** onsite 1 | **Difficulty:** untagged | **Reported:** Aug 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Aug 2026). Only a short summary was available. It says that the candidate got Java code for a scan iterator over a key-value store and had to read it, find the bugs and fix them. It lists four focus points, and it does not show the code. The class below, its bugs, the examples and the limits are practice material that I wrote in Python.

## Problem

You receive a class that scans a range of keys in a key-value store. Read it, find the bugs and fix them. The report says to look at these points:

- the start and the end of the scan range
- boundary conditions
- data that is skipped or returned twice
- what the iterator does after it has finished

**The store:** The store below is correct, so do not change it. A record is a `(key, value)` pair, and the value `None` marks a deleted key. `read_page` returns at most `limit` records in ascending key order, starting at `key`. A `key` of `None` means the smallest key. A page can be shorter than `limit` even when more records exist, and only an empty page means that nothing is left.

```python
from bisect import bisect_left, bisect_right

class MemoryStore:
    def __init__(self, records=(), cap=1000):
        self.data = dict(records)
        self.cap = cap                      # the server's own page limit

    def read_page(self, key, inclusive, limit):
        keys = sorted(self.data)
        if key is None:
            i = 0
        else:
            i = bisect_left(keys, key) if inclusive else bisect_right(keys, key)
        return [(k, self.data[k]) for k in keys[i:i + min(limit, self.cap)]]
```

**The contract:** `ScanIterator(store, start=None, end=None, page_size=100)` must behave as follows.

- It returns every live entry with `start <= key < end`, once each, in ascending key order. A bound of `None` means that side is open.
- It never returns a deleted key. An empty string is a normal value.
- `has_next()` says whether another entry is left. Any number of calls in a row changes nothing.
- `next(it)` returns the next `(key, value)` pair, and it works without a call to `has_next()` first.
- After the last entry, `has_next()` returns `False` and `next(it)` raises `StopIteration`, on every later call.
- A `page_size` that is not a positive integer raises `ValueError`.

**The code to debug:**

```python
class ScanIterator:
    def __init__(self, store, start=None, end=None, page_size=100):
        self._store = store
        self._end = end
        self._page_size = page_size
        self._cursor = start
        self._first_page = True
        self._page = []
        self._pos = 0
        self._current = None
        self._done = False

    def __iter__(self):
        return self

    def has_next(self):
        if self._done:
            return False
        if self._pos >= len(self._page):
            self._load_page()
            if not self._page:
                self._done = True
                return False
        entry = self._page[self._pos]
        if self._end and entry[0] > self._end:
            self._done = True
            return False
        self._current = entry
        self._pos += 1
        return True

    def __next__(self):
        self.has_next()
        return self._current

    def _load_page(self):
        inclusive = not self._first_page
        raw = self._store.read_page(self._cursor, inclusive, self._page_size)
        self._first_page = False
        self._page = [(k, v) for k, v in raw if v]
        self._pos = 0
        if self._page:
            self._cursor = self._page[-1][0]
```

## Examples

The source shows no example. All of these are mine, and they show the correct behavior. They use this store:

| Key | apple | banana | cherry | date | elder | fig | grape |
|---|---|---|---|---|---|---|---|
| Value | "1" | "" | deleted | deleted | "5" | "6" | "7" |

**Example 1:** The scan from "banana" to "grape" with page size 2 returns ("banana", ""), ("elder", "5"), ("fig", "6").

**Example 2:** The scan with no bounds returns apple, banana, elder, fig, grape for every page size from 1 to 9.

**Example 3:** On a scan from "elder" with no end, three `has_next()` calls in a row all return `True`. Then `next(it)` returns ("elder", "5"), and the next call returns ("fig", "6").

**Example 4:** On a scan from "fig" to "grape", `next(it)` returns ("fig", "6"). After that, `has_next()` returns `False` and `next(it)` raises `StopIteration`, however often they are called.

**Example 5:** The scan with start `None` and end "" returns nothing, because no key is smaller than the empty string. The scan with start "" and end `None` returns all five live entries.

## Constraints

The report gives no limits. I chose these.

- Keys and values are strings, and keys compare in Python string order.
- The store can hold far more records than fit in memory, so the iterator may hold only one page at a time.
- Each `read_page` call is a slow remote call. Aim for no more than about two calls beyond the minimum.
- `start` may be equal to or greater than `end`. That range is empty.

## Variants

The report names no variant. I added both for practice.

- **Descending scan:** Write `DescendingScanIterator(store, start, end, page_size)`. It covers the same range `start <= key < end` and returns the entries from the largest key down. The store offers `read_page_desc(key, inclusive, limit)` for it. This call works like `read_page` in descending order, and a `key` of `None` means the largest key. On the example store, the range from "banana" to "grape" gives fig, elder, banana.
- **Several layers:** Write `LayeredScanIterator(stores, start, end, page_size)`. The stores are listed newest first. For each key, the newest store that has a record decides the result, and a deleted record hides older values. For example, the newest store holds b deleted and c = "new". The oldest store holds a = "1", b = "2", c = "old" and d = "4". The scan returns a = "1", c = "new", d = "4".

## Follow-ups

The report names no follow-up. An interviewer could reasonably ask these, and I wrote them.

1. How would you find these bugs in a fixed order instead of by luck?
2. Which tests would you add so that the bugs do not come back?
3. What should the scan do when other clients write to the store while it runs?
4. What happens when a page read fails in the middle of a scan?
5. How would a client continue a scan after its process restarts?
6. How would you scan all keys that begin with a given prefix?
7. Can two threads share one iterator?
8. What changes when you write this in Java?

## Assumptions

- **Range ends:** The report does not say whether the end key belongs to the range. I include `start` and exclude `end`, so that neighboring ranges join with no gap and no overlap.
- **Empty range:** `start >= end` gives an empty scan with no error and no store call.
- **Empty string bound:** "" is a real bound, and only `None` means open.
- **Deleted and empty values:** Only `None` means deleted. The value "" is live.
- **End of the store:** Only an empty page means the end. A short page does not.
- **When reads happen:** Creating the iterator reads nothing. The first `has_next()` or `next(it)` call makes the first read.
- **After the end:** A finished iterator stays finished, even if new keys appear in the range later.
- **Writes during the scan:** A key that is live for the whole scan is returned exactly once. A key that is added or deleted during the scan may or may not appear, and no key appears twice.
- **Failed reads:** An error from the store reaches the caller, and calling again continues with nothing lost.
- **Bad page size:** `True` and `2.0` are rejected, along with zero and negative numbers.
- **Language:** The interview used Java. This bank uses Python, and `solution.md` lists the differences.
