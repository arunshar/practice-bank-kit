# f015: Encode and decode a list of strings (solution)

**Clarifying questions:**

- Can a string hold any character, and can it be empty? The source says yes to both.
- Must the empty list come back as the empty list? The source says yes.
- May I choose the format, and must the output be printable text? I choose the format. The source leaves printable output open, so I assume that any string is allowed.
- Can the input to `decode` be malformed? The source does not say. I check it and raise `ValueError`.
- Will a program in another language read the output? If so, I count UTF-8 bytes. Otherwise I count characters.

**Brute force:** The first idea is to join the strings with a separator, such as a comma. This is wrong, because `["a,b"]` and `["a", "b"]` both become `a,b`. The empty list and `[""]` also both become the empty string. A rarer separator only makes the failure rarer, since the content can hold any character.

A correct but slow version writes the length of each string and then cuts the front off the text after each piece, as in `s = s[k:]`. Each cut copies the rest of the text. With $n$ strings and an encoded length of $L$, the decoder then costs $O(nL)$ time.

**Optimal approach:** Write each string as its length, then `#`, then its characters. Move one position index through the text when decoding.

The key insight is that the decoder knows where a string ends before it looks at the content. It reads digits up to the next `#`, which gives a length $k$. It then takes exactly $k$ characters. A `#` or a digit inside those characters is never examined, so the content needs no special treatment.

For example, `["snow", "", "3#abc"]` becomes `4#snow0#5#3#abc`.

| Position | Read | Meaning |
|---|---|---|
| 0 | `4#snow` | The first string is `snow`. |
| 6 | `0#` | The second string is empty. |
| 8 | `5#3#abc` | The third string is `3#abc`. Its own `#` is content. |
| 15 | end | The position equals the length, so the input is valid. |

The empty list becomes the empty string, and `[""]` becomes `0#`. The two cases stay different with no extra rule.

**Why the round trip is exact:** The encoder and the decoder both start at position 0. Suppose that they agree on the position before some string. The digits end at the first `#`, because a number holds no `#`, so the decoder reads the length $k$ that the encoder wrote. The next $k$ characters are the content, and both then agree on the next position. By induction, the decoder recovers every string in order.

**Why it is optimal:** Let $T$ be the total number of characters in the list, and let $n$ be the number of strings.

- The encoder must read all $T$ characters. If it skipped one, two lists that differ only there would get the same output, and no decoder could tell them apart. It must also look at each of the $n$ strings, because an empty string changes the answer. Encoding therefore takes $\Omega(T + n)$ time.
- The decoder must build a list of $n$ strings whose content it learns only from the text. By the same argument, it must read every content character, and it must produce $n$ items. Decoding therefore takes $\Omega(T + n)$ time.
- For this format, a string of length $k$ adds one mark and the digits of $k$. The number of digits is at most $k$ for $k \ge 1$ and is 1 for $k = 0$. So $L \le 2T + 2n$, and the $O(L)$ time below matches the lower bound.

**Complexity:** Here $L$ is the encoded length. Every format adds at least 1 character or byte for each string, so $n \le L$ and the bounds need no separate term for $n$.

| Function | Time | Space |
|---|---|---|
| `encode` | $O(L)$ | $O(L)$ |
| `decode` | $O(L)$ | $O(L)$ |
| `encode_scheme_2`, `decode_scheme_2` | $O(L)$ | $O(L)$ |
| `encode_scheme_3`, `decode_scheme_3` | $O(L)$ | $O(L)$ |
| `encode_bytes`, `decode_bytes` | $O(L)$ | $O(L)$ |
| `iter_decode` | $O(L + c)$ for $c$ chunks | one chunk and one string |

**Variants:**

1. **Scheme 2 (separator with escaping):** Every string ends with `;`. A real `\` becomes `\\` and a real `;` becomes `\;`. The encoder must escape the backslash first. The other order would double the backslashes that it has just added. The `;` ends each string and does not only sit between strings, so `[]` and `[""]` stay different.
2. **Scheme 3 (fixed-width header):** The header has exactly `width` digits, so it needs no mark. The decoder reads `width` characters, then that many characters of content. The encoder must refuse a string whose length does not fit, because `zfill` does not shorten a longer number. The decoder strips the zeros before it calls `int()`, because Python refuses by default to convert text with more than 4300 digits, and zeros count too.
3. **Byte format:** Each string is turned into UTF-8 first, and the size counts those bytes. The parser is the same code as in the base problem, because Python slices text and bytes in the same way. A size that cuts a character in half raises `ValueError`.
4. **Streaming decoder:** The state between chunks is the number read so far, the count of missing characters, and the pieces of the current string. A zero length completes a string with no more input, so the code checks for completion right after it reads the mark.

**Follow-ups:**

1. **Comparison of the formats:** All three are correct for any content when they are written with care. Let $T$ be the total number of characters, $n$ the number of strings, $d_i$ the digit count of length $i$, $S$ the number of special characters in the content, and $w$ the header width.

   | Question | Length prefix with a mark | Separator with escaping | Fixed-width header |
   |---|---|---|---|
   | Correct for any content | Yes | Yes, if the escape character is escaped too | Yes, up to the largest length that fits |
   | Encoded size | $T + \sum_i (d_i + 1)$ | $T + n + S$ | $T + wn$ |
   | Writer in a stream | It needs the length of a string before it writes it. | It can write a string whose length is not known yet. | It needs the length first, or a file where it can go back and fill in the header. |
   | Reader in a stream | It reads a short number, then copies a block. | It must look at every character. | It reads exactly $w$ characters, then copies a block. |
   | Debugging | It is readable, but a person must count characters. | It is the easiest to read when special characters are rare. | Decimal digits are readable. A binary header needs a hex viewer. |
   | After damage | A wrong length ruins everything after it. | A reader can often start again at a later separator. | A wrong length ruins everything after it. |

   These sizes come from running the three encoders, with a width of 8 for the third one.

   | Input | Length prefix | Escaping | Fixed width |
   |---|---|---|---|
   | `["id", "name"]` | 10 | 8 | 22 |
   | one string of 8 semicolons | 10 | 17 | 16 |
   | one string of $10^7$ letters `x` | 10,000,009 | 10,000,001 | 10,000,008 |

   - **Length prefix wins** for general content of any length. It adds little, has no size limit in the format, and never inspects the content. I pick it for this question.
   - **Escaping wins** for short text that people read and edit, such as log lines, and for a writer that produces a string bit by bit.
   - **Fixed width wins** for binary protocols and files. The reader knows the size of the header in advance and needs no digit loop. A 4-byte binary header is also smaller than a decimal prefix with a mark once a string has at least 1,000 characters.

2. **Untrusted input:** I check that each length has only ASCII digits and no leading zero, and that the content fits in the remaining text. I never reserve memory from a claimed length, because `999999999#a` is a short message with a huge claim. I also set limits on the total size, on the length of one string and on the number of strings.
3. **Java or C++ reader:** I switch to the byte format. Java's `length()` counts UTF-16 units, so an emoji can count as 2 there and as 1 in Python. A `std::string` in C++ counts bytes. A byte count in a stated encoding has one meaning everywhere.
4. **List larger than memory:** The encoder writes each string to the output as it goes, because no string depends on a later one. The decoder is `iter_decode`, which holds one string at a time. One very large string can still exceed memory, and then I would pass its content on in pieces.
5. **Cut or damaged messages:** The decoder notices a cut inside a string. It does not notice a cut between two strings, because the shorter text is also a valid encoding. For example, `1#a1#b` cut after three characters decodes to `["a"]`. I add the number of strings or the total size at the front. For damage inside the content I add a checksum such as CRC32. A CRC is meant for accidents, so a hostile sender calls for a keyed hash such as HMAC.
6. **Printable ASCII only:** I turn each string into UTF-8, write those bytes in base64, and put a separator after each piece. Base64 uses no `;`, so no escaping is needed. The content grows by about one third. The length prefix alone does not solve this, because it copies the content as it is.
7. **Reading string $i$ directly:** The base format needs a scan over the first $i$ headers, but it can jump over their content. For direct access I write a table of $n + 1$ fixed-width offsets before the content. String $i$ then lies between offsets $i$ and $i + 1$, and finding it takes two reads.

**Pitfalls:**

- Splitting the text on the mark breaks as soon as a string holds the mark.
- `",".join([])` and `",".join([""])` are equal, so a separator between strings loses the empty list.
- A Python slice that runs past the end gives a shorter string and raises no error. The decoder must check the bounds.
- `int()` accepts `+1`, ` 1`, `1_0` and digits from other scripts. `str.isdigit` also accepts other scripts, so compare with the ten ASCII digits.
- Lengths in characters and sizes in bytes differ outside ASCII. Mixing them passes simple tests and fails on the first accented letter.
- A streaming decoder that waits for the next character before it yields an empty string can wait forever on an open connection.
- In Python, an f-string can print a `str` subclass differently from its characters. Append the string itself.
- Cutting the front off the text after each string costs quadratic time in the worst case.

**How to say it in the interview:**

1. "I want to confirm that the strings can hold any character, that they can be empty, and that I can choose the format."
2. "A plain separator fails on `["a,b"]`, because the content can hold the separator. I will write the length before each string, so the decoder never searches inside the content."
3. "The format is the length, a hash mark, and then the characters. The decoder keeps one index, reads a number up to the mark, and takes that many characters." Then write the code.
4. "I will test the empty list, a list with one empty string, a string that looks like my own encoding, a string that starts with digits, and an emoji."
5. "Both functions are linear in the size of the text, and they must read every character, so this is the best possible growth rate."
6. "For the comparison, I choose a length prefix for general content, escaping for text that people read or for a writer that does not know the length, and a fixed-width header for binary protocols."

**Reuse note:** This entry adapts an entry on a string key-value store from the ByteDance bank (b056). The parser is the same idea. The list version drops the sorting, the entry count and the repeated-key check.
