# b056: Serialize and deserialize a string key-value store (solution)

**Clarifying questions:**

- Are all keys and values strings, and can they be empty or hold any character? I assume yes to both.
- May I choose the format, and does it have to be readable by people? The practice version fixes the format, but the report does not.
- Do the lengths count characters or bytes? I count characters for text and bytes for a network format.
- Must equal dictionaries give equal output? I assume yes, so I sort the keys.
- Can the input to the decoder be malformed? The practice version says no. I check it anyway and raise an error.

**Brute force:** The first idea is to join everything with separators, such as `a=x;b=y`. This is wrong, because a value that holds `;` or `=` cannot be told apart from the structure. For example, `{"a": "1;b=2"}` and `{"a": "1", "b": "2"}` both become `a=1;b=2`.

A correct but slow version uses lengths and cuts the front off the string after each piece, as in `encoded = encoded[n:]`. Each cut copies the rest of the string. With $n$ entries and an encoded length of $L$, the decoder then costs $O(nL)$ time.

**Optimal approach:** Write the length of each string before the string itself, and move one position index through the input.

The key insight is that the decoder knows where each string ends before it looks at the content. It reads digits up to the next `#`, which gives a length $k$. It then takes exactly $k$ characters. A `#` or a digit inside those characters is never examined, so the content needs no escaping.

The encoder writes the entry count and then goes through the keys in sorted order. It collects the pieces in a list and joins them once at the end.

The decoder uses three steps.

1. It reads the entry count $n$.
2. It reads a key and a value $n$ times. Each one is a number followed by that many characters.
3. It checks that the position is exactly at the end of the input.

**Trace of Example 2:** The input is `2#1#a2#x#1#b0#`, which has 14 characters.

| Position | Read | Meaning |
|---|---|---|
| 0 | `2#` | There are two entries. |
| 2 | `1#a` | The key is `a`. |
| 5 | `2#x#` | The value is `x#`. The second `#` is content. |
| 9 | `1#b` | The key is `b`. |
| 12 | `0#` | The value is empty. |
| 14 | end | The position equals the length, so the input is valid. |

**Why the round trip is exact:** The decoder and the encoder agree on the position before each piece. At the start both are at position 0. If they agree before a number, then the digits run up to the first `#`, because a number holds no `#`. The decoder therefore reads the same number that the encoder wrote. If the number is a length $k$, the next $k$ characters are the content, and both then agree on the next position. By induction, the decoder recovers every string.

**Why it is optimal:** Let $T$ be the total number of characters in all keys and values.

- The encoder must read all $T$ characters. If it skipped one, two stores that differ only there would get the same output, and the decoder could not tell them apart. So encoding takes $\Omega(T)$ time.
- The decoder must write out or copy the recovered content, and it must read each content character for the same reason. So decoding takes $\Omega(T)$ time.
- The decoder here takes expected $O(L)$ time, where $L$ is the encoded length. Reading all $L$ characters is needed for this format when every malformed input must be rejected.
- The sorting cost comes from the ordering rule. An encoder that learns the key order only by comparing keys needs $\Omega(n \log n)$ comparisons in the worst case. A format without the ordering rule avoids this cost, but equal stores could then give different strings.

**Complexity:** Here $n$ is the number of entries, $K$ is the total length of the keys, and $L$ is the encoded length. Each entry adds at least 4 characters, so $n \le L/4$.

| Operation | Time | Space |
|---|---|---|
| `serialize` | $O(L + (n + K)\log n)$ | $O(L)$ |
| `deserialize` | $O(L)$ expected | $O(L)$ |
| `iter_entries` | $O(L + c)$ for $c$ chunks | one chunk, one entry and one previous key |
| `serialize_escaped` | $O(L + (n + K)\log n)$ | $O(L)$ |
| `deserialize_escaped` | $O(L)$ expected | $O(L)$ |

The sorting term is the cost of a plain merge sort. Comparing two keys costs at most the length of the shorter one plus one. Each of the $O(\log n)$ merge levels therefore costs $O(n + K)$. I use the same term as an estimate for Python's built-in sort. The word "expected" refers to hash table operations.

**Variants:**

1. **Practice wrapper (`run_request`):** It parses the JSON request, calls one of the two functions, and prints the result as JSON. The core code never touches JSON.
2. **Byte format (`serialize_bytes`, `deserialize_bytes`):** Each string is turned into UTF-8 first, and the length counts those bytes. The parser is the same code, because Python slices bytes and text in the same way. UTF-8 keeps code point order, so sorting the text and sorting the bytes give the same key order. A length that cuts a character in half raises `ValueError`.
3. **Streaming decoder (`iter_entries`):** The state between chunks is small. It holds the number read so far, the count of missing content characters, the pieces of the current string, and the current and previous keys. A zero length completes a string with no more input, so the code checks for completion right after it reads the number.
4. **Escaping format (`serialize_escaped`, `deserialize_escaped`):** Each string ends with `;`. A real `\` becomes `\\` and a real `;` becomes `\;`. The encoder must escape the backslash first. The other order would double the backslashes that it has just added.

**Follow-ups:**

1. **Untrusted input:** I check that each number has only ASCII digits and no leading zero, and that each string fits in the remaining input. I also check that no key repeats and that nothing follows the last entry. I never reserve memory from a claimed count, because `999999999#` is a short message with a huge claim. I set limits on the total size, on each length and on the number of entries. For the hash table, a language with predictable string hashing also needs a defense against keys that are chosen to collide.
2. **Java or C++ reader:** I switch to the byte format. Java's `length()` counts UTF-16 units, so an emoji can count as 2 there and as 1 in Python. A `std::string` in C++ counts bytes. A byte length in a stated encoding has one meaning everywhere. Java's default string order also differs from code point order for some characters, so I would define key order as the order of the UTF-8 bytes.
3. **Data larger than memory:** The decoder is `iter_entries`, which holds one entry at a time. The encoder writes each piece straight to the output file. If the keys need sorting, I sort blocks that fit in memory, write them to disk, and merge them. The count must be known at the start, so I count during that first pass. Another choice is an end marker after the last entry, which removes the need for a count. One very large value can still exceed memory, and then I would pass that value on in pieces.
4. **Length prefix or escaping:** With a length prefix, the decoder copies each string as one block and can skip a value without reading it. The extra cost is one mark plus the digits of the length. Escaping makes the decoder look at every character, and it can double the size when the content is full of special characters. Escaping has one real advantage, because the writer does not need to know the length in advance. It also needs a separate count to notice a lost entry at the end, and the tests show this case.
5. **More types:** I put a one-character type tag before each value, for example `s` for a string, `i` for an integer, `n` for null, `l` for a list and `d` for a dictionary. A string keeps its length prefix. A list or a dictionary writes its item count and then its items. The decoder uses its own stack of open containers, so deep nesting cannot exceed Python's default recursion limit of 1000. I also set a maximum depth for untrusted input. The encoder must detect a container that contains itself.
6. **Reading one key:** The current format needs a scan, but the scan can jump over each value by its length. For fast lookup I add an index at the end of the file. It holds the byte offset of each entry in key order, and a fixed-size footer says where the index starts. A binary search over the offsets then needs $O(\log n)$ key reads.
7. **Corruption and versions:** The structure checks catch many damaged inputs, but they miss a changed character inside a value. I add a checksum such as CRC32 over the whole message. A CRC finds accidental damage only, so a hostile sender calls for a keyed hash such as HMAC. For later changes, I start the message with a version number. A reader that meets an unknown version stops with a clear error.

**Pitfalls:**

- Splitting the input on `#` breaks as soon as a key or a value holds `#`.
- A Python slice that runs past the end gives a shorter string and raises no error. The decoder must check the bounds.
- `int()` accepts `+1`, ` 1`, `1_0` and digits from other scripts. `str.isdigit` also accepts other scripts. Compare with the ten ASCII digits.
- Lengths in characters and lengths in bytes differ outside ASCII. Mixing them works in simple tests and fails on the first accented letter.
- A decoder that uses `if value:` to test for completion loses empty strings.
- In Python, an f-string can print a `str` subclass differently from its characters. A string enum member can then get a length that does not match its text. Append the string itself.
- Building the output with repeated `+=`, or cutting the front off the input, can cost quadratic time.
- A decoder that ignores extra text at the end can hide a wrong entry count.

**How to say it in the interview:**

1. "I first want to confirm that keys and values are arbitrary strings, that they can be empty, and that I can choose the format."
2. "A plain separator fails when the data holds the separator. I will write each length before its string, so the decoder never searches inside the content."
3. "My format is the entry count, and then a length-prefixed key and value for each entry. I sort the keys so that equal dictionaries give equal strings."
4. "The decoder keeps one index. It reads a number up to the mark, takes that many characters, and repeats. I will write one helper for that step." Then write the code.
5. "I will trace a value that holds the separator, an empty value and an empty dictionary. Then I will test a truncated string and extra text at the end."
6. "Decoding is linear in the encoded length, and encoding adds the cost of sorting. For another language I would count UTF-8 bytes, and for large data I would decode it as a stream."
