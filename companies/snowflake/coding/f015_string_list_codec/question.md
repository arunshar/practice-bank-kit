# f015: Encode and decode a list of strings

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE
- **Level:** untagged
- **Round:** phone screen
- **Reported month:** Sep 2026
- **Mentions:** 2
- **Difficulty:** medium
- **Source:** a reported Snowflake interview (Sep 2026)

**Source coverage:** The full question page was available. It gives the two signatures, the rules and the follow-up topic. It shows no worked example and no size limits. It says that candidates recognized the question as the standard LeetCode 271 problem.

## Problem

You have a list of strings and a channel that carries only one string. Write two functions.

- `encode(strs: list[str]) -> str` packs the whole list into a single string.
- `decode(s: str) -> list[str]` takes that string and gives back the original list.

The result must equal the input exactly, with the same strings in the same order and the same number of them. A string may be empty. It may hold any character at all, including every character that your format treats as special. The empty list must also come back as the empty list.

You choose the format. Both functions are yours, so they only have to agree with each other. Write the core logic yourself, without JSON, pickle or a similar serializer.

## Examples

The source shows no examples, so all of these are mine. Examples 2 to 6 cover the kinds of test that the source suggests. Only the round trip is shown, because the encoded text depends on your format.

| # | Input list | `decode(encode(input))` | What it checks |
|---|---|---|---|
| 1 | `["snow", "flake"]` | `["snow", "flake"]` | plain text |
| 2 | `[]` | `[]` | the empty list |
| 3 | `[""]` and `["", ""]` | `[""]` and `["", ""]` | empty strings, which differ from the empty list |
| 4 | `["a,b", "#", ";;", "\\"]` | the same list | characters that a format may treat as special |
| 5 | `["12", "3#abc", "0"]` | the same list | strings that start with digits |
| 6 | `["é", "雪", "😀"]` | the same list | text outside ASCII |

## Constraints

The source states no limits. These are practice values.

- There are at most $10^5$ strings.
- All strings together have at most $10^6$ characters.
- Both functions should finish in well under a second at that size.

## Variants

The source reports no coding variant. It expects a spoken comparison of formats. I added these four variants for practice, so that you have written each format before you compare them.

1. **Scheme 2 (`encode_scheme_2`, `decode_scheme_2`):** Use a separator with escaping. End every string with `;`. Put a `\` in front of each real `;` or `\` in the content. For example, `["a;b", ""]` becomes `a\;b;;`.
2. **Scheme 3 (`encode_scheme_3`, `decode_scheme_3`):** Use a fixed-width length header. Write the number of characters as exactly `width` decimal digits with zeros in front, and then write the characters. The default width is 8. With `width=3`, the list `["ab", ""]` becomes `002ab000`.
3. **Byte format (`encode_bytes`, `decode_bytes`):** Produce `bytes` that a program in another language can read. Before each string, write its size in UTF-8 bytes as a plain decimal number and then `#`. For example, `["é"]` becomes the bytes `2#` followed by `C3 A9`.
4. **Streaming decoder (`iter_decode`):** The output of `encode` arrives in chunks that can be cut at any point. Yield each string as soon as it is complete, and do not keep the whole text in memory.

## Follow-ups

Follow-up 1 comes from the source, which describes it as a design talk and not as a second coding task. The others are mine.

1. Compare a length prefix, a separator with escaping, and a fixed-width length header. Judge them on correctness for any content, encoded size, use in a stream, and ease of debugging. Name a case where each one is the best choice.
2. The encoded string comes from an untrusted sender. What do you check?
3. A Java or C++ service must read the same data. What changes?
4. The list does not fit in memory. How do you encode and decode it?
5. The message can be cut off or damaged on the way. How do you notice?
6. The channel accepts only printable ASCII text. What do you change?
7. How would you read string number $i$ without decoding everything before it?

The source also says that the round leaves time to talk about the interviewer's team and the team that is hiring. Prepare a few questions for that part.

## Assumptions

- **Printable output:** The source does not say whether the encoded text must be printable. I assume that any Python string is allowed as output.
- **Format:** The base format is free. The tests for `encode` and `decode` check only behavior and never the exact encoded text. Variants 1 to 3 fix their formats, and the tests check them exactly.
- **Malformed input:** The source does not discuss it. I choose the strict rule. A decoder raises `ValueError` for every input that its own encoder cannot produce.
- **Empty list and empty string:** `[]`, `[""]` and `["", ""]` are three different lists and need three different encodings.
- **Types:** The input must be a `list`, and each item must be a `str`. Anything else raises `ValueError`. This includes a tuple, `None`, `bytes`, and a bare string such as `"abc"`. A `str` subclass, such as a string enum member, is stored by its characters and comes back as a plain `str`.
- **Unicode:** No text is normalized. An accented letter stored as one character and the same letter stored as two characters stay different.
- **Numbers in the formats:** Only the ten ASCII digits count as digits. In the byte format a size has no leading zero, so `0#` is valid while `00#` and `01#` are not.
- **Scheme 3 limits:** `width` must be an `int` of at least 1, and `True` is not accepted. A string whose length needs more than `width` digits raises `ValueError`. A length that needs exactly `width` digits is accepted.
- **Lone surrogates:** A Python string can hold half of a surrogate pair. The text formats keep it. The byte format raises `ValueError`, because UTF-8 cannot express it.
- **Streaming:** Chunks may be empty. An empty string in the list is yielded without waiting for more input. Once the last character of the encoded text has arrived, every string can be taken without asking for another chunk.
- **Streaming limit:** `iter_decode` raises `ValueError` for a string longer than `max_length`, which is $10^6$ by default. A string of exactly that length is accepted.
- **Streaming errors:** Yielded strings are provisional until the iteration ends without an error.
