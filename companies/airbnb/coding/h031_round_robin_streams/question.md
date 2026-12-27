# h031: Round-robin iterator over several streams

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE | level untagged | round onsite coding, 45 minutes | reported May 2026 | mentions 1 | difficulty medium

**Source:** a reported Airbnb interview (May 2026). The full question page was available, but it holds only short requirements and notes. It shows no examples and no code.

## Problem

You are given several input streams of bytes or characters. Each stream can only be read in order, one element at a time.

Build one combined iterator that takes turns between the streams. It returns one element from stream 0, then one from stream 1, and so on through the last stream. It then goes back to stream 0. When a stream has no more elements, the iterator skips it in every later round.

The combined iterator offers two methods:

- `has_next()` tells whether at least one stream still has an element.
- `next()` returns the next element in the turn order.

In the reported round, the interviewer handed over a base stream class with fixed method signatures. The solution had to be a subclass of it and had to match those signatures exactly. The candidate could not make up other method names. The source does not show that class, so this bank supplies its own:

```python
class Stream(ABC, Generic[T]):
    def has_next(self) -> bool: ...   # True while an element is left
    def next(self) -> T: ...          # the next element, or StopIteration at the end
```

Write `RoundRobinIterator(streams)` as a subclass of `Stream`. The argument `streams` holds `Stream` objects. Apart from the constructor, the class must add no public method.

To feed the examples and tests, also write `IteratorStream(source)`. It is a `Stream` over the elements of any Python iterable, such as a string, a `bytes` object or a generator. In an interview, the given class would come with something similar.

## Examples

The source shows no examples. All of these were written for this bank.

**Example 1:** The streams have different lengths.

```
streams: "abc", "d", "ef"
output:  a d e b f c
```

**Example 2:** Some streams are empty from the start.

```
streams: "", "xy", "", "z"
output:  x z y
```

**Example 3:** There is a single stream.

```
streams: "abc"
output:  a b c
```

**Example 4:** The elements are bytes, so each element is an integer from 0 to 255.

```
streams: b"\x01\x02", b"\xff"
output:  1 255 2
```

**Example 5:** With no streams, or with only empty streams, `has_next()` is `False` and `next()` raises `StopIteration`.

## Constraints

The source gives no size limits. These limits were chosen for this bank:

- There can be thousands of streams, and a stream can be endless.
- A stream can be read only once and only forward.
- Most streams may finish early while a few go on for a long time. The iterator should stay fast in that case.
- The practice target from the source is a working solution in under 20 minutes.

## Variants

The source shows no variants. The first two come from its advice to ask how a stream reports its end. The third was added for this bank.

1. **The end is an exception:** The inputs are plain Python iterators. They have no `has_next()`, and they raise `StopIteration` at the end. `IteratorStream(source)` must make such an input usable. A call to `has_next()` must not lose an element, and creating the object must not read anything.
2. **The end is a special value:** Each input is a function `read()` that returns one element per call and returns a fixed end value when nothing is left. An example is a file read that returns `b""`. Write `SentinelStream(read, sentinel)`, which is also a `Stream`. After `read` has returned the end value once, it must not be called again.
3. **Unequal shares:** Write `WeightedRoundRobinIterator(streams, weights)`. On its turn, stream `i` gives up to `weights[i]` elements in a row. If it finishes earlier, the turn passes to the next stream at once. For example, the streams `"abcde"`, `"xyz"` with weights `[2, 1]` give `a b x c d y e z`.

## Follow-ups

The source lists no follow-ups. These were added for this bank as likely next questions.

1. The given base class looks different. For example, it has a single method `read()` that returns -1 at the end. What do you change?
2. One stream is a slow network connection. What happens to the others?
3. One stream raises an error in the middle. What should the caller see?
4. A caller wants `read(n)`, which returns up to `n` elements at once. How do you add it?
5. New streams can arrive while the iterator is running. How do you add them?
6. Several threads call the iterator. What breaks, and how do you fix it?
7. How would you return the elements in sorted order when each stream is sorted?

## Assumptions

- **End signal:** `has_next()` of a given stream is the way to learn about its end. Calling it many times has no visible effect. The next element stays the same.
- **Finished is final:** Once a stream reports that it has no more elements, that place in the list is dropped and never asked again, even if the stream later gains data.
- **After the end:** `next()` raises `StopIteration` on every call after the last element, and `has_next()` stays `False`.
- **Calling order:** `next()` works without a call to `has_next()` first.
- **Element type:** Any object is a valid element, including `None`, `0`, `False` and the empty string. An element of a `bytes` stream is an integer.
- **Laziness:** Creating the combined iterator reads nothing. A call to `has_next()` never calls `next()` on a given stream.
- **Same stream twice:** If one stream object is listed twice, it gets two turns per round.
- **Input list:** The iterator does not change the caller's list, and later changes to that list have no effect.
- **Errors in a stream:** An error raised by a stream reaches the caller unchanged, and the turn stays with that stream.
- **Broken streams:** A given stream follows its contract. The behavior is undefined when `has_next()` is `True` and `next()` then raises `StopIteration`.
- **Wrong input type:** An item of `streams` that is not a `Stream` raises `TypeError` in the constructor.
- **End value:** `SentinelStream` stops at a result that is the end value itself or compares equal to it with `==`. An element that equals the end value cannot be told apart from the end.
- **Weights:** There is one weight per stream, and each is an integer of at least 1. A zero, a negative number, a boolean, a float or a wrong number of weights raises `ValueError`.
- **Threads:** One thread uses each object.
