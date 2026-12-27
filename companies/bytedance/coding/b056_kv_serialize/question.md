# b056: Serialize and deserialize a string key-value store

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE, full time
- **Level:** untagged
- **Round:** onsite coding
- **Reported month:** Oct 2026 (the interview took place between Apr and Jun 2026)
- **Mentions:** 1
- **Difficulty:** untagged
- **Source:** a reported ByteDance interview (Oct 2026)

**Source coverage:** The candidate report confirms only the topic, which is to serialize and deserialize a key-value store. The string types, the exact encoding, the input wrapper and the limits come from a practice version. In a real round, expect to choose the format yourself.

## Problem

You have a dictionary whose keys and values are all strings. Write two functions.

- `serialize(data)` packs the whole dictionary into one string.
- `deserialize(encoded)` takes such a string and gives back an equal dictionary.

The round trip must lose nothing. A key or a value may be empty. It may also hold digits, line breaks, any Unicode character, and the very character that your format uses as a separator. You must write the core logic yourself, so JSON, pickle and similar built-in serializers are not allowed there.

The practice version fixes the format as follows.

1. The string starts with the number of entries, followed by `#`.
2. The entries come next, ordered by key in Python's string order.
3. Each entry is its key followed by its value. Each of the two is written as its number of characters, then `#`, then the characters themselves.

The counts are numbers of Python string characters. They are not numbers of UTF-8 bytes.

The practice program also has a wrapper. It reads one JSON object that names the operation and carries the data, and it prints the result as JSON. JSON is allowed for this wrapper only.

## Examples

Examples 1 and 2 come from the source. Examples 3 to 5 are mine.

**Example 1 (source):** The dictionary has one entry.

```text
serialize({"a": "x"})  ->  1#1#a1#x
```

**Example 2 (source):** The value holds the separator, one value is empty, and the keys arrive out of order.

```text
input:   {"operation":"serialize","data":{"b":"","a":"x#"}}
output:  "2#1#a2#x#1#b0#"
```

**Example 3 (mine):** The dictionary is empty.

```text
serialize({})      ->  0#
deserialize("0#")  ->  {}
```

**Example 4 (mine):** The key is empty, and the value looks like encoded data.

```text
serialize({"": "1#a"})   ->  1#0#3#1#a
deserialize("1#0#3#1#a") ->  {"": "1#a"}
```

**Example 5 (mine):** The wrapper decodes a string.

```text
input:   {"operation":"deserialize","data":"1#2#k\n1#7"}
output:  {"k\n": "7"}
```

## Constraints

- There are at most $10^5$ entries.
- All keys and values together have at most $10^6$ characters.
- In the practice version, every string given to `deserialize` is well formed and repeats no key.
- These limits are practice values. The report does not mention them.

## Variants

The source reports no variant beyond the wrapper. I added variants 2 to 4 for practice.

1. **Practice wrapper (`run_request`):** Take the JSON request as text and return the JSON answer as text.
2. **Byte format (`serialize_bytes`, `deserialize_bytes`):** Produce `bytes` for a file or a network. The layout is the same, but each length counts UTF-8 bytes.
3. **Streaming decoder (`iter_entries`):** The encoded text arrives in chunks that can be cut at any point. Yield each entry as soon as it is complete, and do not keep the whole text in memory.
4. **Escaping format (`serialize_escaped`, `deserialize_escaped`):** Use no lengths at all. End every string with `;`, and mark a real `;` or `\` in the content with a `\` in front.

## Follow-ups

The source reports no follow-up. These are mine.

1. The encoded string comes from an untrusted sender. What do you check?
2. A Java or C++ service must read the same data. What changes?
3. The data does not fit in memory. How do you encode and decode it?
4. Why do you prefer length prefixes to a separator with escaping?
5. How would you support numbers, null, lists and nested dictionaries?
6. How would you read one key without decoding everything?
7. How would you detect corrupted data, and how would you change the format later?

## Assumptions

- **Key order:** Python orders strings by code point, so `"B"` comes before `"a"` and `"10"` comes before `"9"`. A string that is a prefix of another one comes first, and the empty string comes before every other string.
- **Order on input:** `deserialize` and `deserialize_bytes` accept entries in any order. The result keeps the order of the input. Two dictionaries with the same entries are equal in any order.
- **Malformed input:** The practice version promises valid input. My decoders check it anyway and raise `ValueError`. They reject a missing or extra character, a bad number, text after the last entry, and a repeated key.
- **Numbers:** A number uses only the ten ASCII digits. It has no sign, no space and no leading zero, so `0#` is valid while `00#` and `01#` are not.
- **Zero lengths:** An empty string is written as `0#` with nothing after it. An entry with an empty key and an empty value is `0#0#`.
- **Exact end:** The input must end exactly where the last entry ends.
- **Types:** The store must be a `dict`, and each key and value must be a `str`. Anything else raises `ValueError`, and this includes `None`, numbers and `bytes`. A `str` subclass, such as a string enum member, is stored by its characters and comes back as a plain `str`.
- **Unicode:** No text is normalized. An accented letter stored as one character and the same letter stored as two characters are different keys.
- **Lone surrogates:** A Python string can hold half of a surrogate pair. The text formats keep it. The byte format raises `ValueError`, because UTF-8 cannot express it.
- **Streaming:** `iter_entries` requires keys in strictly rising order, which is what `serialize` writes. It can then reject a repeated key by remembering only the previous key. Entries that it yields are provisional until the iteration ends without an error.
- **Streaming limit:** `iter_entries` rejects any count or length above `max_number`, which is $10^6$ by default. A number equal to the limit is accepted.
- **Escaping format:** The empty dictionary is the empty string. The output is also ordered by key.
- **Wrapper:** JSON output uses Python's default style, so characters outside ASCII are printed as `\u` escapes. An unknown operation or a missing field raises `ValueError`.
