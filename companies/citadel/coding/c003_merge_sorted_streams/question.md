# c003: Merge k sorted streams, with class design and price feed versions

**Metadata:** kind: coding | topic: heaps, top-k, intervals and sweep line | roles: SWE, C++ SWE, SWE intern | level: not stated (intern for the price version) | round: phone screen, 45 min (third technical round for the price version) | reported: Sep 2026 | mentions: 3

**Source:** a reported Citadel interview (Sep 2026). The source describes the versions in prose. It shows neither the C++ scaffold nor any example data, so the scaffold and every example below are mine.

## Problem

You receive k inputs. Each input is already sorted in ascending order. Produce one output that holds everything from all inputs in ascending order. The interviewer picks one of two core versions.

**Version A, class design in C++:** You receive a partly written codebase and fill in what is missing. An abstract base class declares methods such as `hasNext()`, `peek()` and `next()`. A container class wraps the input streams, and some of its methods are empty. Type aliases put every input array and every object inside a `std::shared_ptr`. After your work, iterating the container must give all values of all streams in ascending order. This scaffold is my reconstruction, written for practice:

```cpp
using Value = long long;
using Array = std::vector<Value>;
using ArrayPtr = std::shared_ptr<const Array>;

class Stream {
public:
    virtual ~Stream() = default;
    virtual bool hasNext() const = 0;
    virtual Value peek() const = 0;
    virtual Value next() = 0;
};
using StreamPtr = std::shared_ptr<Stream>;

class ArrayStream : public Stream {
public:
    explicit ArrayStream(ArrayPtr data);   // TODO, plus the three overrides
};

class MergedStream : public Stream {
public:
    explicit MergedStream(std::vector<StreamPtr> streams);   // TODO
    bool hasNext() const override;                           // TODO
    Value peek() const override;                             // TODO
    Value next() override;                                   // TODO

private:
    Value takeFrom(std::size_t i) { return streams_[i]->next(); }   // supplied

    std::vector<StreamPtr> streams_;
};
```

The Python tests use the same design with the names `Stream`, `ListStream` and `MergedStream`, and the methods `has_next()`, `peek()` and `next()`. The function `merge_sorted(lists)` returns the merged list directly.

**Version B, algorithm with a timestamp rule:** You merge k sorted lists and choose the interface yourself. Each element carries a timestamp, and the lists are sorted by it. When several lists have the same timestamp at the front, those elements must be combined into one output, for example by adding them or by grouping them. In Python this is `merge_by_timestamp(feeds, combine=sum)`. Each feed holds `(timestamp, value)` pairs. A feed can be a list or an iterator that allows only one pass, and so can the collection `feeds` itself. The same holds for `absolute_prices` in Variant 1. The result has one `(timestamp, combined value)` pair for each distinct timestamp.

## Examples

All of these examples are mine, because the source shows none.

**Example 1, version A:**

```text
streams = [[1, 4, 9], [2, 4], [], [0, 10]]
output  = [0, 1, 2, 4, 4, 9, 10]
```

**Example 2, version B:**

```text
feeds = [[(1, 5), (3, 2)], [(1, -1), (2, 7)], [(3, 4)]]

combine by sum  : [(1, 4), (2, 7), (3, 6)]
combine by list : [(1, [5, -1]), (2, [7]), (3, [2, 4])]
```

## Constraints

- The source gives no numeric limits. Let N be the total number of elements over all k inputs.
- Any input may be empty, and k may be 0.
- Values may be negative and may repeat, both inside one input and across inputs.
- Expect to state the time and the extra space of your method at the end.

## Variants

1. **Price feeds with a running price:** This version comes from a third technical round for SWE interns. There are K feeds, and each feed is sorted by ascending timestamp. An event is a pair of a timestamp and a price change. Process every event from earliest to latest. The absolute price starts at 0. Add each change and append the new price to the output after every event. When feeds share a timestamp, the lower feed index goes first. Events of one feed keep their original order. Changes and the running price may both be negative. Empty feeds are skipped. Events with equal timestamps stay separate, so the output has exactly one price for each event. In Python this is `absolute_prices(feeds)`.

   **Example 3 (mine):**

   ```text
   feeds  = [[(1, 10), (5, -3), (5, -4)], [(2, -12), (5, 6)], []]
   output = [10, -2, -5, -9, -3]
   ```

   At timestamp 5, feed 0 plays both of its events before feed 1 plays its event.

2. **Related titles without a statement:** The source also lists three coding titles about merging streams of prices, merging k sorted streams of prices, and merging feeds of timestamped price changes. Only the titles were available, and they appear to match the versions above.

## Follow-ups

The first three come from the source.

1. What are the time and space costs?
2. Which edge cases do you want to settle before coding? The interviewer stresses equal timestamps, negative changes and empty inputs.
3. In the C++ version, what does `std::shared_ptr` ownership mean when you copy or move a wrapped object?

The next four are mine, for extra practice.

4. The feeds are live and one feed goes quiet. When may you emit an event?
5. The prices are decimals. What changes in the running price?
6. The same stream object is passed twice. What happens?
7. How would you make the merge faster when latency matters?

## Assumptions

- **Order:** Every input is ascending, and repeats are allowed. A step backward raises `ValueError` in Python and `std::invalid_argument` in C++. The check runs while the input is consumed, so some output may already have left a lazy stream. A stream that raised this error must not be used again.
- **Ties in version A:** All equal values are emitted. The value from the lower stream index comes first.
- **Ties in version B:** One output covers all elements with that timestamp, including repeats inside one feed. The combining function receives the values by feed index, then by position in the feed. The default is the sum, and a sum of zero is still an output.
- **Ties in the price version:** The order is timestamp, then feed index, then position in the feed. Nothing is grouped, and a change of zero still gives an output.
- **Empty inputs:** Empty inputs are skipped. With no elements at all, the result is an empty list.
- **Reading past the end:** `peek()` and `next()` raise `IndexError` in Python and `std::out_of_range` in C++.
- **Same stream object twice:** The container rejects it with `ValueError`, or `std::invalid_argument` in C++. Two separate stream objects may share one array.
- **Null pointers in C++:** A null array or a null stream raises `std::invalid_argument`.
- **Sole reader:** After a stream is wrapped, only the container advances it. Building the container advances no input, and each successful call to its `next()` advances exactly one input by one value. The arrays do not change during the merge.
- **Numbers:** Timestamps and price changes are integers, so prices are in ticks. A timestamp may be zero or negative.
