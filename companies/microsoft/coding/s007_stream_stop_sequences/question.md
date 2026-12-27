# s007: Stop a token stream at the first stop sequence, across chunk boundaries

**Kind:** coding | **Topic:** stacks, queues and monotonic structures | **Difficulty:** hard | **Roles:** MLE | **Level:** not reported | **Round:** 60 minutes, stage not reported | **Reported:** month not given (it did not reappear from May to Oct 2026) | **Mentions:** 3

**Source:** a reported Microsoft interview (month not given). Only a two-sentence listing summary was available. The source for s008 adds that both questions often come up in the same interview loop. The function names, the examples and the exact rules below are mine.

## Problem

A language model sends its answer as a stream of small text chunks. The caller also gives a list of stop sequences, which are strings that must end the answer. Your code sits between the model and the user.

Pass the text on to the user as it arrives, and end the output as soon as any stop sequence has appeared in full. A stop sequence may begin in one chunk and finish in a later one. You may not collect the whole stream before you answer.

Write these two pieces:

- `StopSequenceFilter(stop_sequences)` handles one stream. `feed(chunk)` returns the text that can be shown now. `finish()` reports the end of the stream and returns any text not yet returned. The attribute `stopped` says whether a stop sequence has appeared, and `matched` holds that sequence or `None`.
- `stream_until_stop(chunks, stop_sequences)` is a generator that yields the non-empty pieces. It must not read another chunk after the stop.

Two rules define a correct result:

1. The output is all the text before the stop sequence, or all the text when none appears. No character of the stop sequence is shown.
2. Each character is shown as early as possible. It may wait only while some continuation of the stream could still remove it from the output.

## Examples

The source shows no examples. All of these are mine.

| Stop sequences | Chunks | Pieces shown | Reason |
| --- | --- | --- | --- |
| `<end>` | `"Hello <e"`, `"nd> extra"` | `"Hello "` | the stop is split over two chunks |
| `<end>` | `"a<e"`, `"m>b"` | `"a"`, `"<em>b"` | `<e` was a false alarm |
| `abcd`, `bc` | `"x"`, `"a"`, `"b"`, `"c"`, `"d"` | `"x"`, `"a"` | `bc` is complete first |
| `bc`, `abc` | `"xa"`, `"bc"` | `"x"` | both are complete at `c`, and the longer one counts |
| `aab` | `"aa"`, `"ab"`, `"z"` | `"a"` | the stop starts at the second `a` |
| `###` | `"hi #"`, `"#"` | `"hi "`, `"##"` | the stream ended, so `##` is plain text |

## Constraints

- The source gives one constraint, which is that the full stream may not be buffered.
- The source gives no size limits. Plan for a stream of any length, for several stop sequences, and for chunks of any size, including one character and zero characters.

## Variants

The source shows none. These are mine.

1. **Show the stop:** With `include_stop=True`, the output ends with the stop sequence itself.
2. **Token ids:** The stream carries integer ids, and each stop sequence is a list of ids. Write `stream_token_ids_until_stop(token_ids, stop_sequences)`.
3. **Raw bytes:** The chunks are UTF-8 bytes, and a chunk may end in the middle of a character. Write `stream_bytes_until_stop(byte_chunks, stop_sequences)`.

## Follow-ups

The source shows none. These are natural next questions of my own.

1. How long can a character wait, and can you make the wait shorter?
2. What is the simplest version you would ship when there are only a few short stop sequences?
3. Should you match on token ids or on decoded text?
4. A server handles thousands of streams with the same stop list. What do they share?
5. The stop has been found. What must happen on the model side?
6. What changes if the stop that starts first must win, even when another one ends first?
7. How would you support stops that ignore case, or stops given as regular expressions?
8. How do you test this code?

## Assumptions

1. **Input:** Chunks are Python strings, and matching compares code points exactly. There is no case folding and no Unicode normalization.
2. **Stop text:** The stop sequence is left out of the output, and everything after it is dropped, even in the same chunk.
3. **Which stop wins:** The stop sequence that ends first wins. When several end at the same character, the longest one wins.
4. **End of stream:** An unfinished stop at the end of the stream is ordinary text, and `finish()` returns it.
5. **Empty input:** An empty stop list means that nothing stops the stream. An empty chunk is allowed and changes nothing. `stream_until_stop` never yields an empty piece.
6. **After the stop:** `feed` returns `""` and `finish` returns `""`. A second `finish` also returns `""`. Calling `feed` after `finish` raises `ValueError`.
7. **Bad input:** An empty stop sequence, a stop or chunk that is not a string, and a single string given as the stop list raise `ValueError`. A token id must be an integer that is at least 0. Duplicate stops are allowed.
8. **Showing the stop:** With `include_stop=True`, nothing in the text up to the end of the stop is ever removed, so no character waits.
9. **Bytes:** Invalid or unfinished bytes become the replacement character U+FFFD.
