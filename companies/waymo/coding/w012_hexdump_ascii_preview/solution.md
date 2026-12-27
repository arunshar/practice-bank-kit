# w012 solution: Hex dump with ASCII preview

**Clarifying questions:**

- Is the first column a byte offset or a row count? Is it in hexadecimal?
- Does a space separate every byte, or does it separate pairs of bytes?
- Should the preview of a short last row line up with the rows above it?
- Which bytes count as printable? Is the space character (0x20) printable, and is 0x7f excluded?
- What should an empty input print?
- Does the data fit in memory, or does it arrive as a stream?

**Brute force:** Visit the bytes one at a time and append each piece of text to one growing string. The logic is right, but strings are immutable in Python. If each append copies the string so far, the total work is $O(n^2)$. The code also needs special cases for separators at the start and end of a row.

**Optimal approach:** Treat the row as the unit of work.

1. Step the offset through 0, 16, 32 and so on, and slice out up to 16 bytes at each step.
2. Format the offset with `08x`, which gives lowercase hex padded with zeros to 8 digits.
3. Format each byte with `02x` and join the results with one space.
4. Build the preview from the same slice. A byte in [0x20, 0x7e] shows its character, and any other byte shows a period.
5. Join the three parts with two spaces.

The key insight is that a row depends only on its offset and its own slice. A slice that runs past the end is simply shorter, so the short last row needs no special case. `join` puts separators only between items, so no row ends with an extra separator.

**Why it is optimal:** The output contains two hex digits and one preview character for every byte. Any program that writes the output must write at least $3n$ characters, so the time is $\Omega(n)$. The approach does a constant amount of work per byte and per row, so it matches this bound.

**Complexity:** Time is $O(n)$. A row with $k$ bytes has $8 + 2 + (3k - 1) + 2 + k = 4k + 11$ characters. The returned rows therefore take $O(n)$ space. The working space beyond the output is $O(1)$ in `format_hexdump`, because a slice holds at most 16 bytes. `render_input` also stores the $n$ input tokens.

**Variants:**

- **Paired bytes:** `format_hexdump_table` joins the digits inside a group with nothing and joins the groups with one space. With `group_size=2`, bytes 23 23 at offset 16 give `00000010  2323  ##`.
- **Aligned preview:** A full row of $w$ bytes in groups of $g$ has a hex part of $2w + \lceil w/g \rceil - 1$ characters. Left-justify every hex part to that width. For the base layout the width is $32 + 16 - 1 = 47$.
- **The reported sample row:** The candidate's row shows the hex text `2323` and a preview of two double quotes. The byte for a double quote is 0x22, and 0x23 is `#`. The preview in the report does not match its own hex text, and the numbered example in the source shows `##` for the same bytes. The two quote marks may be an empty placeholder for the column, but the source does not say so. The code follows the ASCII rule.
- **The source's own program:** It ignores extra bytes after the first n, accepts fewer than n, and prints one blank line for n = 0. This solution raises ValueError for a wrong count and prints nothing for n = 0.

**Follow-ups:**

1. **Input in chunks:** `iter_hexdump` keeps the bytes that do not yet fill a row and a running offset. It yields every full row as soon as the current chunk supplies it, and it yields the short row only after the input ends. With chunks of at most $c$ bytes, the extra memory is $O(c + 16)$, whatever the file size. The usual mistake is to print a short row at each chunk border.
2. **Recover the bytes:** `parse_hexdump` splits each row at its first two double spaces and reads the middle part. The limit of two splits matters because the preview can contain double spaces itself. The preview cannot supply the bytes, because many values share the period. The function then formats the bytes again and compares the rows, which checks the offsets, the row lengths and the previews.
3. **Files over 4 GiB:** Eight hex digits cover offsets up to 0xffffffff, which is $2^{32} - 1$. The `08x` format sets a minimum width, so the first row at $2^{32}$ gets 9 digits. No digit is lost, but the columns shift. If the size is known, choose the width from the largest offset. For a stream, use 16 digits from the start. In C++, hold the offset in a 64-bit integer so that it does not wrap.
4. **Repeated rows:** Remember the previous row's bytes. When a full row has the same bytes, print one `*` for the whole run and skip the rest. Print the total length as a last line, so that a reader can tell how long a run at the end was. The common `hexdump` tool uses this style. `parse_hexdump` would then need to expand `*` by using the offsets on both sides of it.
5. **C++:** Store data as `std::uint8_t`. Plain `char` may be signed, and then 0xff becomes -1 and can print as `ffffffff`. Compare with 0x20 and 0x7e directly, because `std::isprint` depends on the locale and has undefined behavior for negative values other than EOF. Stream settings such as `std::hex` and `std::setfill` stay on after the row, so two small lookups into `"0123456789abcdef"` are safer. Reserve the output string once to avoid repeated growth. This C++ advice has not been compiled here.

**Pitfalls:**

- Printing the row index (1) where the offset (`00000010`) is required.
- Using `x` without the zero padding, which turns byte 0x00 into `0`.
- Excluding 0x20 or 0x7e, or including 0x7f.
- Using `str.isprintable` for the preview. It returns True for some characters above 0x7f, such as the one with code 0xe9.
- Stripping the finished row. This deletes real spaces at the end of the preview.
- Trusting `int(token, 16)` to validate a byte. It accepts `f`, `+f` and non-ASCII digits.
- Printing an empty extra row when n is a multiple of 16.

**How to say it in the interview:**

1. "I will confirm the format first: a hex byte offset, two-digit bytes with single spaces, and a preview where 0x20 to 0x7e are shown."
2. "I would like to check the short last row. I will print only what exists, and I can pad it if you want the preview aligned."
3. "Each row depends only on its offset and its 16 bytes, so I will write one function that formats a row and a loop that steps by 16."
4. "The output has at least three characters per byte, so linear time is the best possible, and this is linear."
5. "I will test n = 0, 1, 16 and 17, and the bytes 1f, 20, 7e and 7f, because the mistakes happen at those borders."
6. "If the input is a stream, I keep the leftover bytes and the offset between chunks, and the row function does not change."
