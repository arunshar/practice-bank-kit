# s061: Solution

The source names the technique in its title, which is bit-vector storage. It also says that the problem is Jon Bentley's classic. The code, the variants, the follow-ups and the numbers below are mine. I write $n$ for the count of integers in the file and $U = 32001$ for the count of possible values.

**Clarifying questions:**

- Are 0 and 32000 both possible? Yes, so there are 32,001 values.
- Can a value repeat? The source says no.
- How does `getNum()` signal the end of the file? The source does not say. I use `None` in Python and $-1$ in C.
- Can I read the input a second time? I assume one read, and variant 2 covers the other case.
- How much memory do I have? The source only says that it should be minimal, so I would offer about 4 KB and ask whether that is enough.

**Brute force:** Read every number into an array and sort it. Each value fits in 2 bytes, so a full file needs $2 \times 32001 = 64{,}002$ bytes. A comparison sort takes $O(n \log n)$ time. A second simple method uses one byte for each possible value, and it needs 32,001 bytes.

**Optimal approach:** The key insight is that a file of distinct integers is a set. A set over a small range needs only one yes-or-no answer for each possible value, and one bit holds that answer. The order of the input carries nothing that we need.

1. Create $U$ bits, all 0. They fit in $\lceil 32001 / 8 \rceil = 4001$ bytes.
2. For each integer $x$ from `getNum()`, set bit $x$. The bit lives in byte `x >> 3` at position `x & 7`.
3. Walk the bits from 0 to 32000, and call `putNum(i)` for each bit $i$ that is 1.

The walk visits the values in increasing order, so the output is sorted and no two numbers are ever compared.

Here is a dry run on the input 5, 32000, 0, 17:

| Read | Byte | Position | Values marked so far |
|---|---|---|---|
| 5 | 0 | 5 | 5 |
| 32000 | 4000 | 0 | 5, 32000 |
| 0 | 0 | 0 | 0, 5, 32000 |
| 17 | 2 | 1 | 0, 5, 17, 32000 |

The walk then writes 0, 5, 17, 32000.

This is the same method in C, where the memory use is plain to see. I compiled it and ran it on this example, on an empty input and on a full file.

```c
#define MAX_VALUE 32000

int getNum(void);        /* returns -1 at the end of the input */
void putNum(int value);

void sortFile(void) {
    static unsigned char seen[MAX_VALUE / 8 + 1];   /* 4001 bytes, all 0 */
    int x;
    while ((x = getNum()) != -1)
        seen[x >> 3] |= (unsigned char)(1u << (x & 7));
    for (int i = 0; i <= MAX_VALUE; i++)
        if (seen[i >> 3] & (1u << (i & 7)))
            putNum(i);
}
```

The array is `static`, so it starts at 0 and stays off the stack. It would need a `memset` before a second call. This short version trusts its input, and the Python version checks it.

**Why it is optimal:** Consider any deterministic method that reads the input once and has no other storage. Look only at files that do not contain 0.

- Before the input ends, the method cannot write anything. The next number could still be 0, and 0 must come first.
- There are $2^{32000}$ such files if we list each set in one fixed order. Suppose that two different sets leave the memory in the same state just before the end signal. The method then writes the same output for both, and one output is wrong.
- The memory therefore needs at least $2^{32000}$ different states, which means at least 32,000 bits.

The bitmap uses 32,001 bits, so it is within one bit of this bound. For time, the method must read all $n$ values and write all $n$ values, so $\Omega(n)$ is needed. The walk adds $O(U)$, and $U$ is a fixed 32,001 here.

**Complexity:** The time is $O(n + U)$. The space is $U$ bits, which is 4001 bytes. In my Python test the measured peak was about 4.8 KB, because Python adds overhead for objects.

**Variants:**

1. **Any range:** Use bit $x - \text{low}$, and add `low` back on output. The space is $\lceil (\text{high} - \text{low} + 1) / 8 \rceil$ bytes. The base function calls this one.
2. **A hard memory limit:** A buffer of $m$ bytes covers $8m$ consecutive values. Pass 1 marks and writes the values from 0 to $8m - 1$, pass 2 handles the next $8m$ values, and so on. There are $p = \lceil U / (8m) \rceil$ passes, and the time is $O(pn + U)$. The passes cover increasing ranges, so the pieces join in order. With $m = 4000$ the first pass stops at 31999, and a second pass is needed for the single value 32000.
3. **Bounded repeats:** Replace each bit with a counter of $w$ bits, where $w$ is the bit length of `max_repeats`. A limit of 10 needs $w = 4$, so the storage is 16,001 bytes. The code packs the counters without gaps and adds 1 with a binary carry. It checks the limit before adding, so a counter cannot spill into its neighbor. The time is $O((n + U) w)$ plus the output.

**Follow-ups:**

1. **Less memory in one pass:** The bound above says that at most one bit can be saved in the worst case. To go lower, I need something extra, such as a second read of the input (variant 2) or a scratch file.
2. **Only a few hundred numbers:** A sorted list of 2-byte values takes $2n$ bytes, which is below 4001 bytes when $n \le 2000$. With 15 bits for each value the limit is $n \le 2133$. This does not break the bound, because the bound covers files of every size. If the size is unknown, I can start with a list and switch to the bitmap when the list grows past 2,000 entries. The switch needs care, because both structures exist for a moment. Compressed bitmaps such as Roaring make this choice for each block of values.
3. **All 32-bit unsigned integers:** The bitmap needs $2^{32}$ bits, which is 512 MiB. That may fit on a server. If it does not, I use several passes, or I split the input by its high bits into scratch files and sort each file with a small bitmap.
4. **64-bit values or records:** A bitmap of $2^{64}$ bits is too large. I would use an external merge sort. It sorts chunks that fit in memory, writes them as runs, and merges the runs with a heap. A bitmap also cannot hold the data attached to a key, so records need the merge sort or a partition step.
5. **Several threads:** Give each thread its own 4001-byte bitmap and combine them with a bitwise OR at the end. This avoids locks and costs little memory. A shared bitmap needs an atomic OR, because two threads may update different bits of the same byte. To find repeats across threads, check whether the AND of two bitmaps is nonzero before the OR. In this problem, reading the file is likely to be the slow part, so I would measure first.
6. **Crash during the output:** Write to a temporary file, flush it to disk, and then rename it over the final name. On a POSIX file system the rename is atomic, so a reader sees either no new file or a complete one. For full safety, also flush the directory. The input is unchanged, so the job can simply run again.
7. **Library sort:** With plenty of memory and no special limits, I would call it, because it is short and well tested. It must hold all the numbers in memory, and this question rules that out.

**Pitfalls:**

- Sizing the array as $32000 / 8 = 4000$ bytes leaves no room for the value 32000. The range has 32,001 values.
- Writing `while value:` in Python stops at the first 0, because 0 counts as false. Compare with `None`.
- Using a `list` of `bool` in Python spends about 8 bytes on each entry, so it defeats the purpose.
- A negative value silently marks a bit near the end of a Python array. In C it writes outside the array. Check the range first.
- A repeat disappears without a trace in a plain bitmap. Test the bit before setting it if the input may be wrong.
- In variant 2, clear the buffer between passes. Otherwise, bits from one range show up in the next.

**How to say it in the interview:**

1. "The values are distinct and lie from 0 to 32000, so the file is a set over 32,001 possible values. May I read the input only once, and how does `getNum()` tell me that it is done?"
2. "Storing the numbers and sorting them takes about 64 KB for a full file. I can do better because I only need to know whether each value is present."
3. "That is one bit for each value, so 4001 bytes. I set a bit for each number I read, and then I walk the bits in order and write the ones that are set."
4. "The time is $O(n + U)$, and I never compare two numbers. One pass cannot save more than one bit, because almost every subset needs its own memory state."
5. "I test 0, 32000, an empty file and a full file. The value 32000 is the one that breaks a 4000-byte array."
6. "If you give me less memory and let me reread the input, I handle one range of values in each pass. If values can repeat up to 10 times, I use 4 bits for each value."
