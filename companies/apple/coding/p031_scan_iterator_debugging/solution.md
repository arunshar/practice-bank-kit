# Solution p031: Debug a key-value store scan iterator

The report shows no code, so the bugs below are the ones that I planted in `question.md`. They cover the four focus points that the report names.

**Clarifying questions:**

- Does the range include the end key? I assume that it includes the start and excludes the end.
- How does the store mark a deleted key, and can a value be empty? Here `None` means deleted and "" is a real value.
- Can a page be shorter than I asked for when more data exists? Here it can, so only an empty page means the end.
- Must `has_next()` be safe to call many times? Yes, that is the normal iterator contract.
- What should `next` do after the end? It raises `StopIteration` in Python and `NoSuchElementException` in Java.
- Can the store change during the scan? This decides what "skipped" and "repeated" mean.

**Brute force:** Read the whole store, drop the deleted records, keep the keys in the range and return the list. This takes $O(N)$ time and $O(N)$ memory for $N$ stored records, even for a tiny range. It is still useful, because it gives the correct answer to test the iterator against.

**Optimal approach:** The key insight is that the iterator must keep two positions apart. One position says where the next page read starts. The other says which entry the caller gets next. Most of the bugs come from moving one of them at the wrong time.

The fixed loop follows four rules.

1. The first read starts at `start` and includes it. Every later read starts after the last record of the previous page and excludes that record.
2. The resume key comes from the raw page, before deleted records are dropped. The scan therefore moves forward even when a whole page is deleted.
3. `has_next()` looks for the next live entry and stores it in `_pending`. If an entry is already waiting there, it does nothing. Only `next` removes the entry.
4. The scan ends when the store returns an empty page or when a key reaches `end`. The `_done` flag then stays set.

**The bugs:** I ran the first seven rows with every other fault already fixed. I ran the last row with only that fault put back into the fixed code.

| Fault in the code | Symptom | Small input | Fix |
|---|---|---|---|
| `inclusive = not self._first_page` is the wrong way round | A given start key is missing, and the last key of each page comes back again. The scan never ends if it reaches the end of the store. | keys a, b, c, page size 2. With start "a" it returns b, c, c, c and so on. With no bounds it returns a, b, b, c, c and so on. | `inclusive = self._first_page` |
| `entry[0] > self._end` | The end key is returned. | keys a, b, c, end "c" | Use `>=`. |
| `if self._end and ...` treats "" as no bound | The scan returns everything when `end` is "". | end "" | Compare with `None`. |
| `if v` drops the value "" | A live entry is missing. | a = "", b = "2" | Compare with `None`. |
| An empty filtered page is taken as the end of the store | All data after a fully deleted page is missing. | a, b deleted, c deleted, d, page size 2 | Test the raw page. |
| `has_next()` moves `_pos` | Two calls in a row skip an entry. | keys a, b, c with extra `has_next()` calls | Keep the entry in `_pending`. |
| `__next__` ignores the result of `has_next()` | The last entry comes back forever, or `None` does. | any scan | Raise `StopIteration`. |
| `_cursor` comes from the filtered page | The scan reads the same deleted page forever, once the empty-page fault is fixed. | the same input as for the deleted page | Take the key from the raw page. |

The last fault is hidden by an earlier one. It only shows after the empty-page fault is fixed, so rerun every test after each fix. The code also misses two smaller points of `question.md`. It does not check `page_size`, and it reads a page even when `start >= end`.

**Why it is optimal:** Let the range hold $m$ records, counting the deleted ones. Any correct scan must receive every one of them, because a record that was never read could be live. If each page holds at most $c$ records, then at least $\lceil m/c \rceil$ reads are needed.

The fixed scan makes at most $\lfloor m/c \rfloor + 2$ reads when every page except the last nonempty one holds exactly $c$ records. The first $\lfloor m/c \rfloor$ reads can be full of records in the range. The next read holds fewer than $c$ of them. It is therefore empty, or shows a key at or past the end, or is the last short page. In the third case, one more read finds the empty page. The test `test_read_count` checks this limit.

**Complexity:** The scan does $O(m + c)$ work outside the store. One call to `next` can take many reads when many deleted records sit together. Memory is $O(c)$ for the current page. The store does its own work for each read, and a real store would seek to the key in an index. The `MemoryStore` in the question sorts all its keys on every read, which is fine only for tests.

**Variants:**

- **Descending scan:** The same loop works in the other direction. The first read starts at `end` and excludes it, and the scan stops when a key is less than `start`. The two ends swap roles, so the inclusive flag of the first read changes too. Both public classes pass their calls to a private scan object. The two scan objects share one base class, so the loop is written once.
- **Several layers:** This is a merge of $L$ sorted scans. A min-heap holds one record per layer, ordered by key and then by layer age. The first record for a key comes from the newest layer, so it decides the result, and later records with the same key are ignored. The layer scans must keep deleted records, because a deletion in a new layer hides an old value. For $R$ records in all layers, the merge takes $O(R \log L)$ time and $O(Lc)$ memory.

**Follow-ups:**

1. **A fixed order for the search:** Write the contract first, and then check one point at a time. I check the first read, the join between two pages, the last key, a page with nothing useful in it, repeated `has_next()`, and calls after the end. For each point I trace a store with three keys and page size 2 by hand. I say the expected and the actual output aloud before I change a line.
2. **Tests to add:** I add one small test per bug. I also compare the iterator with the brute force on random stores, random bounds and random page sizes, and I mix in extra `has_next()` calls. Page sizes 1 and 2 matter most, because they put a page join next to almost every key. The test helper stops after a fixed number of entries, so an endless scan fails instead of hanging.
3. **Writes during the scan:** This iterator resumes by key and not by offset. A key that stays live is returned once, even when its neighbors change. The scan is still not one consistent picture, because early pages can be older than later pages. If the caller needs that, the store must offer a snapshot or a version number, and every page read must use the same one. The cost is that the store has to keep old versions until the scan ends.
4. **A failed read:** The state changes only after a read succeeds, so the caller can call `next` again and lose nothing. Retries belong in the store client, with a limit, growing waits and some random delay. The iterator must never treat an error as the end of the data, because that silently drops records.
5. **Continue after a restart:** Save the last key that was fully processed, and later start a new scan just after it. The constructor always includes `start`, so either add an exclusive start option or skip the first entry when its key equals the saved key. Save the key after the work on the entry is done. A crash can then repeat one entry but not lose one, so the work should be safe to repeat. Tokens given to outside clients should also carry the range and the snapshot version, and should be signed.
6. **Prefix scan:** Start at the prefix and stop at the first key that does not begin with it. The matching keys are next to each other in sorted order, so this is correct. It also avoids computing an end key, which goes wrong when the last character is already the largest one.
7. **Two threads:** They cannot safely share it as written. The check and the removal of `_pending` are separate steps, so two threads could get the same entry. A lock around `next` fixes that. A separate `has_next()` call followed by `next` is still a race, so threads should only call `next` and handle the end. It is usually better to give each thread its own key range.
8. **Java:** `hasNext()` must have no visible effect, and `next()` throws `NoSuchElementException` after the end. Compare strings with `equals` and `compareTo`, never with `==`. Java's `compareTo` orders strings by UTF-16 code units and Python orders them by code points, so the two can disagree on rare characters. The iterator and the store must use the same order.

The Java version of the fixed loop is below. I did not compile or run it.

```java
import java.util.*;

record Rec(String key, String value) {}          // a null value marks a deleted key

interface PagedStore {
    List<Rec> readPage(String key, boolean inclusive, int limit);
}

final class ScanIterator implements Iterator<Rec> {
    private final PagedStore store;
    private final String end;
    private final int pageSize;
    private List<Rec> page = List.of();
    private int pos = 0;
    private String resumeKey;
    private boolean resumeInclusive = true;
    private Rec pending = null;
    private boolean done;

    ScanIterator(PagedStore store, String start, String end, int pageSize) {
        if (pageSize < 1) throw new IllegalArgumentException("pageSize must be positive");
        this.store = store;
        this.end = end;
        this.pageSize = pageSize;
        this.resumeKey = start;
        this.done = start != null && end != null && start.compareTo(end) >= 0;
    }

    @Override public boolean hasNext() {
        while (pending == null && !done) {
            if (pos == page.size()) {
                List<Rec> next = store.readPage(resumeKey, resumeInclusive, pageSize);
                if (next.isEmpty()) { done = true; continue; }
                page = next;
                pos = 0;
                resumeKey = next.get(next.size() - 1).key();
                resumeInclusive = false;
                continue;
            }
            Rec rec = page.get(pos);
            if (end != null && rec.key().compareTo(end) >= 0) { done = true; continue; }
            pos++;
            if (rec.value() != null) pending = rec;
        }
        return pending != null;
    }

    @Override public Rec next() {
        if (!hasNext()) throw new NoSuchElementException();
        Rec out = pending;
        pending = null;
        return out;
    }
}
```

**Pitfalls:**

- Do not stop at the first bug. The interviewer planted more than one, and one fix can expose the next.
- Do not rewrite the class at once. Make one small fix, say why, and rerun the tests.
- Do not treat a short page as the last page.
- Do not resume by adding a character to the last key. An exclusive read is simpler and correct.
- Do not test for a missing bound or value with plain truth, because "" is false in Python.
- Do not test only with a `for` loop. It never calls `has_next()` twice, so it hides that bug.

**How to say it in the interview:**

1. "First I will state the contract: the start is included, the end is excluded, deleted keys are hidden, and `hasNext` changes nothing. Is that right?"
2. "I will read the class once and name what each field means. The cursor is for the next read, and the position is for the next entry."
3. "Now I trace keys a, b, c with start a and page size 2. Key a is missing and key c repeats, so the inclusive flag is the wrong way round."
4. "Next I check the last key, an empty string, a page of deleted keys, two `hasNext` calls in a row, and `next` after the end."
5. "I fix one fault at a time and rerun all the tests, because a fix can reveal a hidden fault."
6. "Finally I compare it with a simple filter over random data, and I explain what happens when other clients write during the scan."
