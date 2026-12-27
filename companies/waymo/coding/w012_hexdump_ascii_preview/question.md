# w012: Hex dump with ASCII preview

**Metadata:** kind coding, topic arrays, hashing and prefix sums, role Software Engineer (full time), level not stated, onsite coding round 2, reported Aug 2026, 1 mention.

**Source:** a reported Waymo interview (Aug 2026). The candidate's own report gives only a two-line description and one sample row. The source page adds a cleaned-up full statement, and the Problem section below restates that statement. The candidate said that this round did not go well.

## Problem

You receive a list of bytes. Turn it into a text dump that a person can read while debugging a binary file.

Each output row covers 16 bytes of the input. A row has three parts, in this order, with exactly two spaces between neighboring parts:

1. **Offset:** This is the position of the row's first byte in the input. Write it in lowercase hexadecimal with leading zeros, 8 digits wide.
2. **Hex bytes:** Write each byte as two lowercase hex digits. Put one space between neighboring bytes.
3. **Preview:** Write one character per byte. A byte from 0x20 to 0x7e, both ends included, shows its ASCII character. Every other byte shows a period.

The last row may have fewer than 16 bytes. It then shows only the bytes and preview characters that exist.

**Input format:** The first line holds the integer n. The second line holds n bytes, each written as two hex digits, with spaces between them.

**Output format:** Print the rows of the dump, one per line.

**Functions to write:** `format_hexdump(data)` returns the rows as a list of strings. `render_input(text)` takes the full input text and returns the full output text.

## Examples

**Example 1 (from the source):**

```text
Input:
2
23 23

Output:
00000000  23 23  ##
```

**Example 2 (from the source):**

```text
Input:
5
41 00 20 7e ff

Output:
00000000  41 00 20 7e ff  A. ~.
```

**Example 3 (added for this bank):** There are 18 bytes, so there are two rows.

```text
Input:
18
57 61 79 6d 6f 20 64 72 69 76 65 72 0a 00 7f 80 23 23

Output:
00000000  57 61 79 6d 6f 20 64 72 69 76 65 72 0a 00 7f 80  Waymo driver....
00000010  23 23  ##
```

**Example 4 (added for this bank):** The input has n = 0, and the output is empty.

## Constraints

- The source states 0 <= n <= 100,000.
- The source states that each byte is from 0x00 to 0xff.

## Variants

**Variant 1, paired bytes (from the candidate's report):** The candidate's sample row has the offset `00000010`, the hex text `2323` with no space inside, and then a preview column. This suggests that the interviewer may have grouped two bytes together. Write `format_hexdump_table(data, bytes_per_row, group_size, align)`, where a space appears only between groups of `group_size` bytes.

**Variant 2, aligned preview (added for this bank):** The same function takes `align=True`. The preview of a short last row must then start in the same column as the preview of a full row.

**About the sample row:** The report prints the preview of that row as two double-quote characters. Byte 0x23 is `#`, so the rules above give `##`. The solution notes discuss this mismatch.

## Follow-ups

The source reports no follow-ups. These are likely ones, added for this bank:

1. The input is a file that does not fit in memory, and it arrives in chunks of any size. Write `iter_hexdump(chunks)`.
2. Given the rows of a dump, recover the original bytes. Write `parse_hexdump(lines)`.
3. The file is larger than 4 GiB. What happens to the offset column?
4. Long runs of identical rows make the dump hard to read. How would you shorten them?
5. How would you write this in C++, and what can go wrong there?

## Assumptions

- **Offset or row number:** The report calls the first column a row number. This bank uses the byte offset, as the full statement says, so the second row is `00000010`.
- **Short last row:** The base format adds no padding, because the statement says to print only what exists. Alignment is a separate variant.
- **Range edges:** 0x20 (space) and 0x7e (tilde) are printable. 0x1f and 0x7f show a period.
- **Exact multiple of 16:** The dump ends after the last full row. No empty row follows.
- **Empty data:** n = 0 gives an empty list of rows and an empty output text. The second line may be blank or missing.
- **Trailing spaces:** A preview can end with real space characters, and they stay in the output.
- **Line ends:** `render_input` joins rows with a newline and adds none after the last row.
- **Invalid values:** A value that is not an integer from 0 to 255 raises ValueError.
- **Invalid input text:** A missing n, an n that is not made of ASCII digits, a wrong number of bytes, or a byte that is not exactly two hex digits raises ValueError. Uppercase hex digits are accepted in the input, and the output is lowercase.
- **Table options:** `bytes_per_row` and `group_size` must be at least 1, or the function raises ValueError. The group size does not have to divide the row length, so the last group of a row may be shorter.
- **Chunks:** Chunks may be empty, and chunk borders do not affect the rows.
- **Parsing a dump:** `parse_hexdump` accepts only the exact base format and raises ValueError for anything else.
