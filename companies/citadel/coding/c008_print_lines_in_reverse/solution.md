# c008: Print the lines of a file from last to first (solution)

Let $F$ be the file size in bytes and let $C$ be the buffer size in bytes.

**Clarifying questions:**

- Is a line ended only by `\n`, or do I need to handle other separators? I assume only `\n`.
- What should I print when the last line has no newline? I print one anyway, so two lines never run together.
- Is the input a regular file that I can seek in, or can it be a pipe?
- Does $O(1)$ memory have to hold when a single line is very long? I assume that it does.
- Can another process write to the file while I read it?

**Brute force:** Read the whole file, split it on `\n`, drop the empty piece after a final newline, and print the pieces from last to first. This takes $O(F)$ time and $O(F)$ memory. It is the right first answer, because the interviewer asks for the simplest correct version first. It fails when the file is larger than the memory.

**Optimal approach:** Newlines can be found from the end of the file as easily as from the start, so we never need the front of the file in memory.

1. Seek to the end to learn the size. If the last byte is `\n`, exclude it, because it only closes the last line.
2. Read the block of up to $C$ bytes that ends where the previous block started.
3. Search the block from right to left for `\n`. Each newline found at offset $p$ means that a line starts at $p + 1$ and ends at the known `line_end`. Print that line, and then set `line_end = p`.
4. Move to the block before it and repeat.
5. When the block starts at offset 0, print the first line. No newline comes before it, so the search cannot find it.

The key insight concerns a line that crosses a block boundary. The usual answer saves the partial line and joins it to the next block. That memory grows with the longest line. We keep only the offset `line_end` and drop the bytes. When we finally find where the line starts, we read its dropped part from the file again, in pieces of at most $C$ bytes. Two buffers are then enough for any file.

**Why it is optimal:** The output contains every byte of every line, so any correct program must read at least the $F$ bytes of content, apart from a possible final newline. That needs at least about $F / C$ reads when one read returns at most $C$ bytes. Our backward scan reads each byte once. The parts we read again belong to different lines, so they do not overlap and they add at most $F$ bytes. The total is at most $2F + 1$ bytes, where the extra byte is the check of the final newline. At most one line spills out of each block, so the number of reads is at most about $3F / C$ plus a constant. Time and read count are therefore within a constant factor of the lower bound, and memory does not depend on $F$.

**Complexity:**

| Version | Time | Extra memory | Bytes read |
|---|---|---|---|
| `print_reversed_simple` | $O(F)$ | $O(F)$ | $F$ |
| `print_reversed` | $O(F)$ | $O(C)$, so $O(1)$ for a fixed buffer | at most $2F + 1$ |
| `print_reversed_alternative` (mmap) | $O(F)$ | $O(1)$ private memory, $F$ bytes of address space | paged in by the kernel |
| `print_last_lines` | $O(T + C)$ | $O(C)$ | about $2T + C$ |

Here $T$ is the number of bytes in the last $n$ lines.

**Variants:**

- **Last n lines:** Scan backwards in the same way, but only count newlines. After the final newline is excluded, the $n$-th newline from the end sits just before the first line we want. Many people say "count $n + 1$ newlines", and that is the same rule when the final newline is counted too. The $n + 1$ rule prints one line too many when the file has no final newline. If the scan reaches offset 0 first, start at 0. Then copy forward from the start point to the end.
- **What still applies:** Backward block reads and large buffers still help. The front of the file is never read, so the cost depends on the length of the tail and not on $F$. The Python version counts each block first and searches it only when it holds the target. That helps when $n$ is large, because one count call replaces many searches.
- **What changes:** The output is in forward order, so the final copy is a sequential read that the kernel can prefetch. On Linux, `sendfile` or `splice` can also move those bytes without a copy through user space in many cases.

**Follow-ups:**

1. **O(1) memory:** Keep one scan buffer, one copy buffer and a few offsets. Read long lines again from disk as described above. If the interviewer accepts memory equal to the longest line, a saved partial line avoids the second read.
2. **Very large files:** I would measure first and then work in this order.
   - Use a larger buffer, such as 1 MiB, so there are fewer system calls and fewer seeks on a spinning disk.
   - Buffer the output, because writing many short lines one by one can cost more than the reads.
   - Prefetch the previous block in a second thread, or with `posix_fadvise(POSIX_FADV_WILLNEED)` on Linux. Kernel readahead is mainly built for forward reads, so a backward scan may not get much help from it.
   - Search with a vectorized `memrchr`. It is a GNU extension, so check that the target platform has it.
   - Write in parallel when the output is a regular file. In a file that ends with a newline, the line in $[s, e)$, with its newline included, belongs at output offset $F - e$. Workers can take separate regions and use `pread` and `pwrite` without waiting for each other.
3. **Another approach:** Map the file with `mmap` and scan from the last byte. The code has no block boundaries and makes no read call per block. It needs address space equal to the file size, which is a problem for a 32-bit process. Page faults replace the read calls, so it is not free. An I/O error or a file that shrinks shows up as a `SIGBUS` signal, which is harder to handle than a failed read. An empty file cannot be mapped, so check for it first.
4. **seekg and tellg:** `seekg(0, std::ios::end)` moves the read position to 0 bytes from the end of the file. `tellg()` returns the current read position, or -1 on failure. Together they give the file size when the stream is open in binary mode.
5. **Other calls:** `seekg(offset, std::ios::beg)` moves to an absolute offset, and `std::ios::cur` makes the offset relative to the current position. `read(buf, n)` tries to read exactly `n` bytes. `gcount()` says how many bytes that read returned. A short read sets both `eofbit` and `failbit`, so call `clear()` before you use the stream again.
6. **A line longer than the buffer:** The output is still correct and the memory stays fixed. Such a line is read about twice.
7. **Pipes and growing files:** A pipe cannot seek. Copy it to a temporary file and run the same code, or keep it in memory when it is small. For a growing file, we take the size once at the start, so later bytes are ignored. A file that shrinks causes a short read, and the code raises an error.

**Pitfalls:**

- The first line of the file has no newline before it. Forgetting to print it at the end is the classic bug.
- A final newline does not create an extra empty line. The file `\n` holds one empty line, and the empty file holds none.
- Joining a saved partial line to the front of each new block copies it again every time. One line that fills the whole file then costs $O(F^2 / C)$ time. Keep a list of pieces if you choose to save them.
- Python's `splitlines()` on bytes also splits at `\r`, and on `str` it splits at more characters. Use `split(b"\n")`.
- Text mode can translate newlines and decode characters, so offsets no longer match bytes. Open the file in binary mode.
- An unsigned offset in C++ wraps around when you subtract the buffer size near the start of the file. Take the minimum of the two lengths before you subtract.
- GNU `tac` treats the newline as part of the line before it. For the input `a\nb` it prints `ba\n`, while this bank prints `b\na\n`. GNU `tail` also copies the last line as it is and does not add a newline. Ask which behavior is wanted.

**C++ version:** `tac.cpp` holds the `ifstream` version, the last-n version and the `mmap` version. `test_tac.cpp` compares them with a brute force. Both files compiled without warnings under `-Wall -Wextra`, and all checks passed with the address and undefined-behavior sanitizers on. The top of `test_tac.cpp` gives the commands.

**How to say it in the interview:**

1. "I will first settle two rules. Only `\n` ends a line, and I print a newline after every line even if the file lacks the last one."
2. "The simplest version reads all lines into a vector and prints them backwards. It is correct, and it uses memory equal to the file size."
3. "To fix the memory, I seek to the end with `seekg`, get the size with `tellg`, and read fixed blocks backwards. Each newline I find gives me the start of a line, and I already know its end."
4. "When a line crosses a block, I keep only its end offset. I read the rest of it again when I find its start, so memory stays fixed even for one huge line."
5. "I will test the empty file, a lone newline, a missing final newline, and a line longer than the buffer. I also check that the first line is printed."
6. "For speed I would use larger blocks, buffered output and prefetching. I can also map the file. For the last n lines I stop at the n-th newline and copy forward, so I never read the front of the file."
