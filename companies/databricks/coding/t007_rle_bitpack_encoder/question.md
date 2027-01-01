# t007: Streaming RLE and bit-packing encoder and decoder

**Metadata:** kind coding | topic stacks, queues and monotonic structures | roles SWE, Infra Eng | level untagged | round phone screen and onsite coding (60 minutes) | reported Aug 2026 | mentions 7 | difficulty medium

**Source:** a reported Databricks interview (Aug 2026). The full problem page was available.

## Problem

You receive signed 32-bit integers one at a time, and you must compress them into a list of runs. A run has one of two types:

- **RLE run (run-length encoding):** It stores one value and how many times that value repeats.
- **BP run (bit-packing):** It stores a group of 8 values, which may differ from each other. In the base problem the group is a plain list of integers.

The encoder follows these rules:

1. The runs keep the input order.
2. An RLE run covers at least 8 equal consecutive values. Only the last run of the output may cover fewer.
3. An RLE run that has started keeps growing for as long as the same value arrives.
4. A BP run holds exactly 8 values. Only the last run of the output may hold fewer.
5. At each point where a new run starts, RLE is the first choice. BP is used only when the values at that point do not qualify for RLE.
6. RLE and BP runs may follow each other in any order.

The input is a stream. The encoder cannot look ahead, and it learns that the data has ended only when `finish()` is called.

Write these parts:

- `RLERun(value, count)` and `BPRun(values)`. Each has a method `encode()` that returns text such as `"RLE[7, 9]"` or `"BP[1, 2, 3]"`.
- `Encoder` with `append(value)` and `finish()`. The second method returns the list of runs.
- `decode(runs)`, which returns the original list of integers.

## Examples

The first eight rows come from the source. Here `1 x8` means eight copies of the value 1.

| Input | Runs |
|---|---|
| `7 x9` | `RLE[7, 9]` |
| `1, 2, 3, 4, 5, 6, 7, 8` | `BP[1, 2, 3, 4, 5, 6, 7, 8]` |
| `1, 1, 1` | `RLE[1, 3]` |
| `1, 1, 1, 1, 2, 3, 4, 5` | `BP[1, 1, 1, 1, 2, 3, 4, 5]` |
| `1 x8, 2, 3, 4, 5` | `RLE[1, 8]`, `BP[2, 3, 4, 5]` |
| `1 x9, 2, 3, 4, 5` | `RLE[1, 9]`, `BP[2, 3, 4, 5]` |
| `5 x10, 1, 2, 1 x8` | `RLE[5, 10]`, `BP[1, 2, 1, 1, 1, 1, 1, 1]`, `RLE[1, 2]` |
| decode `RLE[1, 9]`, `BP[2, 3, 4, 5]` | `1 x9, 2, 3, 4, 5` |

These rows are additions for this bank.

| Input | Runs |
|---|---|
| nothing | no runs |
| `4` | `RLE[4, 1]` |
| `3, 4` | `BP[3, 4]` |
| `1 x7, 2, 2` | `BP[1, 1, 1, 1, 1, 1, 1, 2]`, `RLE[2, 1]` |
| `1 x8, 2 x8` | `RLE[1, 8]`, `RLE[2, 8]` |
| `1, 2, 3, 4, 5, 6, 7, 8 x9` | `BP[1, 2, 3, 4, 5, 6, 7, 8]`, `RLE[8, 8]` |

## Constraints

- Every value is a signed 32-bit integer. The source names negative values and the integer limits as edge cases.
- The encoder must not store the whole input before it makes decisions.
- The source gives no limit on the stream length.
- The source also poses this case: five copies of 3 have arrived, and nobody knows if more will come. Decide what `append` should do with them.

## Variants

1. **Batch encoder (source):** The whole array is available from the start. Write `encode_batch(values, min_rle_size=8)`. The source offers this as an easier first step.
2. **Iterator-style decoder (source, mentioned only in its summary):** Write `DecodingIterator(runs)`, which is a Python iterator that also has the method `has_next()`. A caller can then read values with `next(iterator)` or a `for` loop, without building the full list. The class shape is this bank's choice.

## Follow-ups

The first five come from the source.

1. **Streaming:** Turn the batch version into one with `append(value)` and `finish()`.
2. **Bulk input:** One million calls for the same value are slow. Add `append(value, count)`.
3. **Real bit-packing:** Store each group with as few bits per value as possible. When the largest value is 7, each value needs 3 bits, and 8 values go into a byte array. Write `pack_group(values)` and `unpack_group(packed)`.
4. **Configurable minimum:** Let the caller choose the smallest RLE size, for example `Encoder(min_rle_size=5)`.
5. **Compression ratio:** Return the original size divided by the encoded size. Write `compression_ratio(runs)`, with `serialize(runs)` and `deserialize(data)` to make the encoded size real.

These follow-ups are additions for this bank:

6. Does this rule set give the smallest possible output?
7. The stream never ends, so the list of runs no longer fits in memory. What changes?
8. How would you read the value at position `i` without decoding everything?

## Assumptions

- **Meaning of BP:** The base problem keeps a BP run as a list of up to 8 integers. Follow-up 3 does the real bit work.
- **Last run:** If every value that is left at `finish()` is equal, the last run is RLE, even for one value. Otherwise it is BP.
- **Split of a later repeat:** A BP group takes exactly 8 values, even when it cuts into a long repeat that starts inside it. The seventh source example shows this.
- **Empty stream:** `finish()` returns an empty list.
- **After `finish()`:** A second `finish()` returns an equal list. A later `append` raises `RuntimeError`.
- **Invalid values:** A value that is not an `int` in the range from $-2^{31}$ to $2^{31}-1$ raises `ValueError`.
- **Bulk count:** A count of 0 changes nothing, and a negative count raises `ValueError`. The result must equal the result of the same number of single calls.
- **Size of an RLE count:** The count has no upper limit here. A Java version needs a `long` or a rule that closes a full run.
- **Minimum RLE size:** Any integer from 1 upward is legal, and other values raise `ValueError`. The BP group size stays 8, even when the minimum is larger than 8.
- **Decoder checks:** An RLE count below 1, or a BP size outside 1 to 8, raises `ValueError`. The decoder accepts short runs in any position.
- **Packed group:** `PackedGroup` holds `bit_width`, `has_negative`, `count` and `data`. The first value uses the lowest bits of the first byte. Unused high bits in the last byte are 0 when written and ignored when read.
- **Negative values in a packed group:** If a group has a negative value, every value $v$ in it is stored as $2v$ when $v \ge 0$ and as $-2v-1$ when $v < 0$. A group without negatives stores its values unchanged, so a maximum of 7 needs 3 bits.
- **All-zero group:** The bit width is 0 and the data is empty.
- **Byte format of an RLE run:** It is the tag byte `0x80`, the count, and the value as 4 little-endian bytes in two's complement. The count is written 7 bits per byte with the lowest bits first, and the top bit of a byte is 1 when more bytes follow.
- **Byte format of a BP run:** The first byte is the bit width, plus `0x40` when the group has a negative value. The second byte is the number of values, and the packed data follows.
- **Compression ratio:** The original size is 4 bytes per value. The encoded size is the length of `serialize(runs)`. The ratio of an empty stream is 1.0.
