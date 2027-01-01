# e003: Return text before the first stop sequence, then handle a stream

**Kind:** coding | **Topic:** trees, tries and linked lists | **Difficulty:** not tagged | **Roles:** SWE | **Level:** not reported | **Round:** 45 minutes, stage not reported | **Reported:** month not shown | **Mentions:** 4

**Source:** a reported Perplexity interview (month not shown). Only a two-sentence listing summary was available. The summary gives the two parts of the task. The function names, all examples, the exact rules and the variants below are mine.

## Problem

A stop sequence is a string that marks where a text must end. You get a text and a list of stop sequences.

**Part 1:** Write `text_before_stop(text, stop_sequences)`. It returns the part of the text that comes before the first stop sequence. The first stop sequence is the one that begins earliest in the text. When no stop sequence occurs, the function returns the whole text.

**Part 2 (reported as the follow-up):** The text now arrives as a stream of chunks, and the chunks do not all fit in memory together. A stop sequence may begin in one chunk and finish in a later one. The joined output must equal the answer of Part 1 on the joined chunks. Write these two pieces:

- `StopSequenceFilter(stop_sequences)` handles one stream. `feed(chunk)` returns the text that can be shown now. `finish()` reports the end of the stream and returns the text that is still owed. The attribute `stopped` says whether the end of the output has been settled by a stop sequence. The attribute `matched` holds that stop sequence, or `None` before that.
- `stream_before_stop(chunks, stop_sequences)` returns an iterator over the non-empty pieces of output. It must not read another chunk once the end of the output is settled.

Show each character as early as possible. A character may wait only while some continuation of the stream could still remove it from the output.

## Examples

The source shows no examples. All of these are mine.

Part 1:

| Text | Stop sequences | Result |
| --- | --- | --- |
| `"Hello <end> extra"` | `<end>` | `"Hello "` |
| `"one STOP two ###"` | `###`, `STOP` | `"one "` |
| `"xabcd"` | `bc`, `abcd` | `"x"` |
| `"no marker"` | `###` | `"no marker"` |
| `"###"` | `###` | `""` |

Part 2:

| Stop sequences | Chunks | Pieces | Reason |
| --- | --- | --- | --- |
| `<end>` | `"Hello <e"`, `"nd> extra"` | `"Hello "` | The stop is split over two chunks. |
| `<end>` | `"a<e"`, `"m>b"` | `"a"`, `"<em>b"` | The text `<e` was a false alarm. |
| `aab` | `"aa"`, `"ab"`, `"z"` | `"a"` | The stop starts at the second `a`. |
| `###` | `"hi #"`, `"#"` | `"hi "`, `"##"` | The stream ended, so `##` is plain text. |
| `bc`, `abcd` | `"x"`, `"a"`, `"b"`, `"c"`, `"d"` | `"x"` | `abcd` begins before `bc`. |
| `bc`, `abcd` | `"x"`, `"a"`, `"b"`, `"c"`, `"e"` | `"x"`, `"a"` | `abcd` failed at `e`, so `bc` counts. |

## Constraints

- The source gives one constraint, which is that the chunks cannot all be held in memory.
- The source gives no size limits. Plan for a stream of any length, several stop sequences, and chunks of any size, including one character and zero characters.

## Variants

The source shows none. These are mine.

1. **Relaxed delay:** Drop the rule about showing text as early as possible. With $L$ as the length of the longest stop sequence, a character may now wait until $L - 1$ more characters have arrived. Write `stream_before_stop_relaxed(chunks, stop_sequences)`. The joined output stays the same.
2. **First to finish wins:** With `first_to_end=True`, the output ends as soon as any stop sequence is complete. That stop sequence is the one that counts, even when another one began earlier. `StopSequenceFilter` and `stream_before_stop` both take this option.
3. **Raw bytes:** The chunks are UTF-8 bytes, and a chunk may end in the middle of a character. Write `stream_bytes_before_stop(byte_chunks, stop_sequences)`.
4. **Token ids:** The stream carries integer ids, and each stop sequence is a list or tuple of ids. Write `stream_token_ids_before_stop(token_ids, stop_sequences)`.

## Follow-ups

The streaming part is the only follow-up in the source, and it is Part 2 above. These are natural next questions of my own.

1. How much text can be held back at once, and can a smarter program hold back less?
2. Which rule would you choose in a language model server: first to begin or first to finish?
3. Should the server match on token ids or on decoded text?
4. A server handles thousands of streams with the same stop list. What can they share?
5. The stop has been found. What must happen to the model that is still generating?
6. How would you support stop sequences that ignore case, or regular expressions?
7. How do you test the streaming code?

## Assumptions

1. **Input:** Texts and chunks are Python strings, and matching compares code points exactly. There is no case folding and no Unicode normalization. A stop word is plain text, so `end` also matches inside `sending`.
2. **Stop text:** The stop sequence is left out of the output, and everything after it is dropped.
3. **Which stop wins:** The stop sequence that begins earliest wins. When several begin at the same character, the output is the same for each, and `matched` holds the shortest one because it is complete first.
4. **When a stop is settled:** A complete stop sequence is settled once no earlier start can still grow into a stop sequence. Until then `stopped` is `False` and `matched` is `None`.
5. **End of stream:** An unfinished stop sequence at the end of the stream is ordinary text, and `finish()` returns it. When a complete stop sequence was still waiting to be settled, `finish()` settles it.
6. **First to finish (Variant 2):** When several stop sequences end at the same character, the longest one wins.
7. **Empty input:** An empty stop list means that nothing stops the text. An empty chunk is allowed and changes nothing. The iterators never yield an empty piece.
8. **After the end:** After a settled stop, `feed` and `finish` return `""`. A second `finish` also returns `""`. Calling `feed` after `finish` raises `ValueError`.
9. **Bad input:** An empty stop sequence raises `ValueError`, because it would match everywhere. A stop, text or chunk of the wrong type and a single string given as the stop list also raise `ValueError`. A token id must be an integer that is at least 0. Duplicate stop sequences are allowed. A function that returns an iterator raises for a bad stop list at the call itself, before anyone asks for the first piece. A bad chunk or a bad token id in the stream raises when the iterator reaches it.
10. **Bytes:** Invalid or unfinished bytes become the replacement character U+FFFD.
