# c060 answer bank: Sorting costs, Linux basics and reading the end of a huge file

The report names four topics: sorting costs, the quicksort worst case, shared memory and interrupts, and the `tail -n` design. Concepts marked "(supporting)" were not named in the report. They are the natural next questions. Latency figures are typical orders of magnitude, so say "roughly" when you use them.

## How to run the hour

- **Lead with the result:** Give the bound first, then the reason, then the case where it fails.
- **Name the case:** Always say worst, average or expected. "Quicksort is $n \log n$" is an incomplete answer.
- **State assumptions for the design:** Ask about file size, line length, the range of $n$, and whether the file is still growing.
- **Tie answers to trading systems:** The team is HFT, so tail latency and predictable cost matter as much as the average.

## Part A: Sorting

### A1. Sorting algorithms compared

**One breath:** Merge sort and heapsort are $O(n \log n)$ in every case, and quicksort is $O(n \log n)$ on average but $O(n^2)$ in the worst case. Merge sort is stable but needs $O(n)$ extra space, while heapsort needs $O(1)$ space but uses the cache poorly.

| Algorithm | Best | Average | Worst | Extra space | Stable |
|---|---|---|---|---|---|
| Insertion sort | $n$ | $n^2$ | $n^2$ | $1$ | yes |
| Merge sort | $n \log n$ | $n \log n$ | $n \log n$ | $n$ | yes |
| Heapsort | $n \log n$ | $n \log n$ | $n \log n$ | $1$ | no |
| Quicksort | $n \log n$ | $n \log n$ | $n^2$ | $\log n$ stack | no |
| Introsort | $n \log n$ | $n \log n$ | $n \log n$ | $\log n$ stack | no |
| Timsort | $n$ | $n \log n$ | $n \log n$ | $n$ | yes |
| Radix sort (LSD) | $d(n+b)$ | $d(n+b)$ | $d(n+b)$ | $n+b$ | yes |

The table assumes distinct keys for the best case of heapsort. The quicksort space figure is the expected stack depth, and the textbook version can reach $n$ in the worst case unless it recurses only into the smaller side. In the last row, $d$ is the number of digits and $b$ is the base.

**Math:** Merge sort splits the input in half and does linear work to merge.

$$T(n) = 2\,T(n/2) + \Theta(n) \quad\Rightarrow\quad T(n) = \Theta(n \log n)$$

**Intuition:** The recursion has about $\log_2 n$ levels, and each level touches every element once.

**Next follow-up:** Why is quicksort often faster in practice than heapsort? Quicksort scans memory in order, so the hardware prefetcher helps it. Heapsort jumps between a parent and its children, so it misses the cache often on large arrays.

### A2. Quicksort worst case

**One breath:** Quicksort becomes quadratic when the pivot is almost always the smallest or largest key, because each partition then removes only one element. The classic trigger is sorted input with the first or last element as the pivot.

**Math:** A bad split leaves one side empty.

$$T(n) = T(n-1) + (n-1) = \frac{n(n-1)}{2} = \Theta(n^2)$$

For $n = 10^6$ this is about $5 \times 10^{11}$ comparisons. At $10^9$ comparisons per second it takes about 500 seconds. The average case needs about $2.5 \times 10^7$ comparisons.

**Intuition:** A good pivot halves the problem. A terrible pivot peels off one item, so the recursion tree becomes a chain of length $n$.

**Next follow-up:** What else goes wrong besides time? The recursion depth also reaches $n$, so the program can overflow its stack. The fix is to recurse into the smaller side and loop on the larger side. The depth is then at most $\log_2 n$, although the time can still be quadratic.

### A3. Quicksort average case and random pivots

**One breath:** With a uniformly random pivot, the expected cost is about $1.39\, n \log_2 n$ comparisons on every input of distinct keys. The worst case still exists, but no fixed input can cause it reliably.

**Math:** Let $z_i$ be the $i$-th smallest key. Keys $z_i$ and $z_j$ are compared only if one of them is the first pivot chosen from $z_i, \dots, z_j$.

$$E[C_n] = \sum_{i<j} \frac{2}{j-i+1} = 2(n+1)H_n - 4n \approx 2n \ln n \approx 1.39\, n \log_2 n$$

The lower-order term matters for real sizes. At $n = 10^6$ the exact ratio to $n \log_2 n$ is about 1.24.

**Intuition:** A split of 10% and 90% still gives logarithmic depth, because $\log_{10/9} n$ is only a constant factor larger than $\log_2 n$. Most random pivots land in the middle 80%.

**Next follow-up:** Does the median of three remove the worst case? It fixes sorted and reversed input, but an adversary can still build an input that makes it quadratic. A true median from median-of-medians guarantees $O(n \log n)$, but its constant is too large for normal use.

### A4. Many equal keys

**One breath:** The simple Lomuto partition becomes quadratic when all keys are equal, even with a random pivot, because every element goes to the same side. Three-way partitioning fixes this by placing all keys equal to the pivot in one pass.

**Math:** With all keys equal, Lomuto gives $T(n) = T(n-1) + \Theta(n) = \Theta(n^2)$. Three-way partitioning takes $\Theta(n)$ on that input. If distinct value $i$ makes up a share $p_i$ of the input, the expected cost of three-way quicksort is

$$O\big(n(1 + H)\big), \qquad H = -\sum_i p_i \log_2 p_i$$

**Intuition:** Copies of the pivot are already in their final block, so sorting them again is wasted work.

**Next follow-up:** Does Hoare partitioning have the same problem? The usual Hoare version stops both pointers on equal keys and swaps them. This does extra swaps, but the split stays balanced and the cost stays $O(n \log n)$.

### A5. Introsort and library sorts

**One breath:** Introsort starts as quicksort, switches to heapsort when the recursion gets too deep, and finishes small ranges with insertion sort. It keeps the speed of quicksort and guarantees $O(n \log n)$, so common `std::sort` implementations are built this way.

**Math:** A common depth limit is $2 \lfloor \log_2 n \rfloor$, which is 38 for $n = 10^6$. Each quicksort level costs at most $O(n)$, and heapsort on the leftover ranges costs $O(n \log n)$ in total.

$$O(n) \cdot 2\log_2 n + O(n \log n) = O(n \log n)$$

**Intuition:** The depth counter detects bad pivots. The program stops trusting quicksort after too many of them.

**Next follow-up:** When do you choose `std::stable_sort`? Choose it when ties must keep their arrival order, such as orders at one price that are already in time order. It usually allocates a buffer, and without one it costs $O(n \log^2 n)$. Another choice is to add a sequence number to the key and use `std::sort`.

### A6. The comparison lower bound and radix sort

**One breath:** Every comparison sort needs at least $\log_2(n!)$ comparisons in the worst case, which is $\Omega(n \log n)$. Radix sort avoids the bound because it reads the digits of the key and does not compare whole keys.

**Math:** A decision tree must have at least $n!$ leaves, and a binary tree of height $h$ has at most $2^h$ leaves.

$$h \ge \log_2(n!) \approx n \log_2 n - 1.44\,n$$

Radix sort costs $\Theta(d(n+b))$. A 32-bit key in base 256 needs $d = 4$ passes.

**Intuition:** A comparison gives one bit of information, and you need enough bits to name one ordering out of $n!$.

**Next follow-up:** When does radix sort lose? It loses on long or variable-length keys, on small inputs, and when scattered writes to 256 buckets hurt the cache and the TLB. It also needs a second buffer.

### A7. Data larger than memory (supporting)

**One breath:** External merge sort sorts chunks that fit in memory, writes them as sorted runs, and merges the runs with a heap. The number of disk passes sets the cost.

**Math:** Take $N$ bytes of data, $M$ bytes of memory and a merge of $k$ runs at once.

$$\text{passes} = 1 + \lceil \log_k \lceil N/M \rceil \rceil, \qquad \text{I/O} = 2N \cdot \text{passes}$$

For 1 TB of data and 10 GB of memory there are 100 runs. One 100-way merge finishes the job, so the total is 2 passes and 4 TB of I/O.

**Intuition:** Disk is fast in sequential order, and merging reads each run in order.

**Next follow-up:** What limits $k$? Each run needs its own read buffer. A very large $k$ makes the buffers small, so the disk does many short reads. Entry c026 covers this topic as a coding problem.

## Part B: Linux basics

### B1. Shared memory

**One breath:** Shared memory maps the same physical pages into two or more processes, so one process can read what another wrote with no copy and no system call per message. It is the fastest form of communication between processes on one host, but the kernel gives you no synchronization for free.

**How it is set up:** With the POSIX interface, call `shm_open`, set the size with `ftruncate`, and call `mmap` with `MAP_SHARED`. The object appears under `/dev/shm`, which is a memory-backed file system. Its memory is freed only after `shm_unlink` removes the name and every process has unmapped it and closed its descriptor. System V uses `shmget` and `shmat`. Related processes can also share an anonymous `MAP_SHARED` mapping across `fork`.

**Math:** A pipe copies each message of $s$ bytes twice and needs at least two system calls.

$$t_{\text{pipe}} \approx 2\,t_{\text{syscall}} + \frac{2s}{\text{copy bandwidth}} + t_{\text{wakeup}}, \qquad t_{\text{shm}} \approx t_{\text{cache line transfer}}$$

The shared memory figure is for a small message and a reader that spins. Moving a cache line between cores takes roughly 100 ns. A pipe with a sleeping reader takes roughly several microseconds.

**Intuition:** A pipe is like handing letters to a clerk. Shared memory is one whiteboard that both processes can see, so they must agree on who writes and when.

**Next follow-up:** Can you store pointers in shared memory? Raw pointers are unsafe, because each process may map the region at a different address. Store offsets from the start of the region.

### B2. Synchronizing inside shared memory

**One breath:** One producer and one consumer can use a lock-free ring buffer with an atomic head and tail. For general sharing, use a mutex marked `PTHREAD_PROCESS_SHARED`, and mark it robust so that a crash does not leave it locked forever.

**Math:** Let `head` count the messages written and `tail` count the messages read, with capacity $C$.

$$0 \le \text{head} - \text{tail} \le C, \qquad \text{slot} = \text{index} \bmod C$$

The producer writes the slot and then stores `head` with release order. The consumer loads `head` with acquire order and then reads the slot. This pairing guarantees that the consumer sees a complete message. The other direction needs the same pairing. The consumer stores `tail` with release order after it has read the slot, and the producer loads `tail` with acquire order before it reuses that slot.

**Intuition:** The atomic index works like a flag that says "everything before this point is ready". Release and acquire stop the compiler and the CPU from moving the data past the flag.

**Next follow-up:** What happens if a process dies while it holds the lock? A normal mutex stays locked. With a robust mutex, the next caller gets `EOWNERDEAD`. It must repair the shared data and call `pthread_mutex_consistent` before it unlocks.

### B3. False sharing

**One breath:** False sharing happens when two cores write different variables that sit on the same cache line. The line moves back and forth between the cores, so both slow down although they share no data.

**Math:** Two variables at addresses $a$ and $b$ collide when

$$\lfloor a / 64 \rfloor = \lfloor b / 64 \rfloor$$

**Intuition:** The hardware tracks ownership per 64-byte line and not per variable.

**Next follow-up:** How do you fix it in the ring buffer? Align `head` and `tail` to separate cache lines with `alignas(64)`. Some teams use 128 bytes, because Intel hardware may prefetch lines in pairs. Each side should also cache the other side's index and reload it only when the ring looks full or empty.

### B4. Interrupts

**One breath:** An interrupt is a signal from hardware that makes the CPU pause its current work, save state and run a kernel handler. It lets a device announce an event, so the CPU does not have to keep asking.

**The path for a network packet:** The network card writes the packet into memory by DMA and raises an interrupt. The CPU uses the vector number to find the handler in the interrupt descriptor table. The handler acknowledges the device, schedules the rest of the work and returns. The kernel then processes the packet through the network stack and wakes the waiting thread.

**Math:** If interrupts arrive at rate $\lambda$ and each costs $c$ seconds, the share of one core they use is

$$U = \lambda c$$

At $10^6$ interrupts per second and 2 microseconds each, $U = 2$, so one core cannot keep up. Minimum-size frames on 10 Gb Ethernet arrive at up to 14.88 million per second, which leaves about 67 ns per packet.

**Intuition:** An interrupt is a doorbell and polling is checking the door repeatedly. The doorbell is better when visitors are rare, and checking is better when they never stop coming.

**Next follow-up:** How does Linux handle a high packet rate? The NAPI mechanism takes one interrupt, turns off further interrupts for that queue, and polls for packets in batches. It turns interrupts back on when the queue is empty. Cards can also group interrupts, which saves CPU time but adds latency.

### B5. Top half and bottom half

**One breath:** The top half is the short handler that acknowledges the device, and the bottom half does the longer work later. The split keeps the time with interrupts blocked very short.

**Math:** With a longest blocked section of $t_{\text{off}}$, a new interrupt on that core is fully handled within

$$t_{\text{response}} \le t_{\text{off}} + t_{\text{entry}} + t_{\text{handler}}$$

**Intuition:** A receptionist takes the message quickly and passes it to a colleague, so the phone line stays free.

**Next follow-up:** Why must a hard interrupt handler never sleep? It runs in no process context, so the scheduler has no task that it could suspend and resume. It must not take a mutex or do an allocation that can block. Softirqs also cannot sleep. Workqueues and threaded handlers run in kernel threads, so they can.

### B6. Interrupts, exceptions, system calls and signals

**One breath:** An interrupt comes from hardware and is not tied to the current instruction. An exception, such as a page fault, is caused by the current instruction. A system call is a deliberate request to enter the kernel. A signal is a software notice that the kernel delivers to a process.

**Math:** System calls add a fixed cost to each operation, so batching spreads it. For $k$ operations per call,

$$t_{\text{per op}} = \frac{t_{\text{syscall}}}{k} + t_{\text{work}}$$

A simple system call costs roughly 100 ns or more, depending on the security mitigations in use.

**Intuition:** Ask two questions: did the current instruction cause it, and does the kernel or the process handle it?

**Next follow-up:** What may a signal handler do? It may call only async-signal-safe functions. `malloc` and `printf` are unsafe, because the signal may have stopped the program inside them. The common pattern sets a `volatile sig_atomic_t` flag or uses `signalfd`.

### B7. Keeping interrupts away from a trading thread

**One breath:** Pin the hot thread to its own core, move device interrupts to other cores, and stop the scheduler and the timer tick from using that core. Then let the thread spin on its input so that it never sleeps.

**The usual settings:** Set the interrupt affinity in `/proc/irq/N/smp_affinity`. Isolate cores with `isolcpus` or cpusets, and use `nohz_full` and `rcu_nocbs` to reduce kernel noise. Lock memory with `mlockall` and touch every page early to avoid page faults. Kernel-bypass networking lets the thread read the network card queue from user space.

**Math:** If disturbances arrive at rate $\lambda$ as a Poisson process, a task of length $t$ is hit with probability

$$P = 1 - e^{-\lambda t}$$

With 1,000 timer ticks per second and a 10 microsecond task, $P \approx 1\%$. Real ticks are periodic, but the estimate is the same. The noise therefore appears directly in the 99th percentile.

**Intuition:** The average barely changes, but the slowest one percent does, and that slowest part can lose the trade.

**Next follow-up:** How do you check that it worked? Read `/proc/interrupts` before and after a run and confirm that the count for the isolated core hardly moves. Then compare latency percentiles, not averages. A spinning thread costs a full core and its power, so use it only on the hot path.

### B8. Processes, threads and context switches (supporting)

**One breath:** Threads of one process share an address space, while processes have separate ones. A context switch saves one task's registers and loads another's, and a switch between processes also changes the page tables.

**Math:** The direct cost is roughly 1 to 2 microseconds, and the refill of cold caches often costs more.

$$t_{\text{switch}} = t_{\text{save/restore}} + t_{\text{scheduler}} + t_{\text{cache and TLB refill}}$$

**Intuition:** The slow part is getting back to full speed, because the caches now hold another task's data.

**Next follow-up:** Does an interrupt cause a context switch? It does not by itself. The CPU enters the kernel on the current task's behalf and can return to the same task. A switch follows only if the interrupt wakes a task that the scheduler prefers.

### B9. Virtual memory, page faults and huge pages (supporting)

**One breath:** Each process sees virtual addresses, and page tables map them to physical pages. The TLB caches recent translations. A minor fault only needs a new mapping, while a major fault must read from disk.

**Math:** The memory that the TLB can cover is its entry count times the page size. For an example with 1,536 entries,

$$1536 \times 4\text{ KB} = 6\text{ MB}, \qquad 1536 \times 2\text{ MB} = 3\text{ GB}$$

**Intuition:** Huge pages let each TLB entry cover 512 times more memory, so random access over a large table misses the TLB less often.

**Next follow-up:** How does this connect to shared memory? Two processes have different page tables that point to the same physical pages. The first touch in each process causes a minor fault, so a low-latency program touches every page during startup.

## Part C: The end of a huge file

### C1. The core design

**One breath:** Start at the end of the file, read fixed-size blocks backward, and count newline bytes until you find where the last $n$ lines begin. Then copy from that offset to the end. The cost depends on the size of the output and not on the size of the file.

**Steps:**

1. Open the file and read its size $S$ with `fstat`. Treat $S$ as a fixed end point.
2. Check the last byte. If it is `\n`, that byte closes the last line, so look for $n + 1$ newlines. Otherwise look for $n$.
3. Read blocks backward with `pread` at aligned offsets, and scan each block from right to left.
4. When the count reaches the target, the output starts one byte after that newline. If the start of the file comes first, the output starts at 0.
5. Copy forward from that offset to $S$ in blocks.

**Math:** Let $b$ be the number of bytes in the last $n$ lines and $B$ the block size.

$$\text{time} = O(b + B), \qquad \text{backward reads} \approx \lceil b/B \rceil + 1, \qquad \text{memory} = O(B)$$

Take a 1 TB file with 100-byte lines and $n = 1000$. Then $b$ is 100 KB, so 64 KB blocks need two or three block reads, plus the one-byte check of the last byte. A full scan at 2 GB/s would take 500 seconds.

**Intuition:** To read the last page of a book, you open it from the back.

**Next follow-up:** Why not read one byte at a time backward? That needs one system call per byte. At 100 KB it is 100,000 calls, compared with three or four.

This function makes the design exact.

```python
import os

def read_exact(fd, offset, size):
    parts = []
    while size > 0:
        part = os.pread(fd, size, offset)
        if not part:
            raise OSError("the file shrank while it was being read")
        parts.append(part)
        offset += len(part)
        size -= len(part)
    return b"".join(parts)

def find_start(fd, end, n, block):
    """Return the offset where the last n lines begin."""
    if n <= 0 or end == 0:
        return end
    need = n + (read_exact(fd, end - 1, 1) == b"\n")
    pos = end
    while pos > 0:
        low = (pos - 1) // block * block  # aligned start of the block
        chunk = read_exact(fd, low, pos - low)
        i = chunk.rfind(b"\n")
        while i != -1:
            need -= 1
            if need == 0:
                return low + i + 1
            i = chunk.rfind(b"\n", 0, i)
        pos = low
    return 0

def tail(path, n, out, block=1 << 16):
    fd = os.open(path, os.O_RDONLY)
    try:
        end = os.fstat(fd).st_size
        pos = find_start(fd, end, n, block)
        while pos < end:
            size = min(block, end - pos)
            out.write(read_exact(fd, pos, size))
            pos += size
    finally:
        os.close(fd)
```

### C2. Block size, page cache and `mmap`

**One breath:** Use aligned blocks of about 64 KB to 1 MB. Larger blocks reduce the number of disk requests, but the last one may read data that you do not need.

**Math:** With latency $L$ per request and bandwidth $W$, the backward scan takes about

$$t \approx \left\lceil \frac{b}{B} \right\rceil \left( L + \frac{B}{W} \right)$$

Latency and transfer time are equal at $B = LW$. An SSD with $L = 100$ microseconds and $W = 2$ GB/s gives $B = 200$ KB.

**Intuition:** Each trip to the disk has a fixed price, so carry a useful amount on each trip.

**Next follow-up:** Would `mmap` be better? It makes the code simpler and avoids a copy into user space. However, each new page can fault, and another process that truncates the file can trigger `SIGBUS`. Backward access may also get less help from kernel readahead, so explicit blocks are more predictable.

### C3. Hard cases: huge $n$, huge lines and pipes

**One breath:** The two-step design handles huge $n$ and huge lines in $O(B)$ memory, because it stores only an offset. A pipe cannot seek, so there you must read everything and keep the last $n$ lines in a ring buffer.

**Math:** For a pipe of $S$ bytes, the time is $O(S)$ and the memory is $O(b_{\max})$, where $b_{\max}$ is the largest size that any window of $n$ consecutive lines reaches.

**Intuition:** With a file you can go back and read the lines again. With a pipe you must keep every line that might still be in the answer.

**Next follow-up:** What if the ring does not fit in memory? Write the stream to a temporary file and run the seekable version on it. That costs $O(S)$ disk space, but memory falls to $O(B)$.

### C4. Growing files and rotation

**One breath:** Print the last $n$ lines up to the recorded size, then wait for changes and print new bytes from that offset. On Linux, `inotify` reports changes without constant polling.

**Math:** With offset $p$ and current size $S'$, there are three cases.

$$S' > p:\ \text{read } [p, S'), \qquad S' = p:\ \text{wait}, \qquad S' < p:\ \text{the file was truncated, so restart at } 0$$

**Intuition:** The offset is a bookmark, and everything after it is new.

**Next follow-up:** What happens when a log is rotated? The open descriptor still points to the old, renamed file. Compare the device and inode of the path with those of the descriptor. If they differ, finish the old file and open the new one. The size test alone can miss a truncation, because the file may grow past the old offset before the next check. `tail -F` follows the name in this way, while `tail -f` follows the descriptor by default.

### C5. Many queries, encodings and compressed files

**One breath:** For repeated queries, keep a sparse index with the byte offset of every $k$-th line. For encodings, scanning bytes is safe in UTF-8 but not in UTF-16. An ordinary gzip file cannot be read from the end.

**Math:** An index over $m$ lines with 8-byte offsets needs $8m/k$ bytes. For $m = 10^{10}$ and $k = 1000$ it needs 80 MB. A lookup is $O(1)$ and then scans at most $k$ lines.

**Intuition:** In UTF-8, every byte of a multi-byte character is at least `0x80`, so `0x0A` can only be a newline. In UTF-16, the byte `0x0A` can be half of another character.

**Next follow-up:** How would you make compressed logs seekable? Compress them in independent blocks and store a small table of block offsets. The reader then decompresses only the last few blocks.

## Rapid fire

1. **What is the worst case of quicksort?** It is $\Theta(n^2)$, and it happens when every pivot is an extreme key.
2. **Does a random pivot remove the worst case?** It does not remove it, but it makes it extremely unlikely for any fixed input of distinct keys.
3. **How do you bound the quicksort stack?** Recurse into the smaller side and loop on the larger one, which gives $O(\log n)$ depth.
4. **Which common sorts are stable?** Insertion sort, merge sort, Timsort and LSD radix sort are stable.
5. **How long does it take to build a heap?** Building a heap bottom-up takes $O(n)$.
6. **Which sort suits nearly sorted data?** Insertion sort costs $O(n + I)$ for $I$ inversions, and Timsort uses existing runs.
7. **How do you find only the $k$ smallest items?** Quickselect takes $O(n)$ on average, and a heap of size $k$ takes $O(n \log k)$ on a stream.
8. **Which sort suits a linked list?** Merge sort fits well, because it needs only sequential access and can relink nodes in place.
9. **What does C++ promise for `std::sort`?** It has promised $O(n \log n)$ comparisons since C++11, and it does not promise stability.
10. **What is the fastest way to share data between two processes on one host?** Shared memory is the fastest, because data moves with no kernel copy.
11. **What does `MAP_PRIVATE` do?** It creates a copy-on-write mapping, so writes stay private to the process.
12. **What is copy-on-write in `fork`?** The parent and child share pages until one writes, and then the kernel copies that page.
13. **What is a futex?** It is a lock primitive that stays in user space when there is no contention and enters the kernel only to sleep or wake.
14. **When is a spinlock better than a mutex?** A spinlock is better when the wait is shorter than a context switch and the holder keeps running on another core.
15. **Can an interrupt handler take a mutex?** It cannot, because a mutex may sleep. It uses a spinlock.
16. **Why does kernel code use `spin_lock_irqsave`?** It blocks local interrupts, so a handler on the same core cannot spin forever on a lock that the interrupted code holds.
17. **Where do you see interrupt counts?** The file `/proc/interrupts` lists them per CPU and per source.
18. **What is an inter-processor interrupt?** One core sends it to another, for example to flush stale TLB entries after an unmap.
19. **Why use `pread` instead of `lseek` and `read`?** It needs one call, and it does not change the shared file offset, so threads can use one descriptor safely.
20. **What does `tail -n 1` print for a file that ends with `\n`?** It prints the last line with its newline, and it does not print an empty line.
21. **What is the time to print the last $n$ lines of a seekable file?** It is proportional to the bytes in those lines plus one block, whatever the file size.
22. **Does a successful `write` mean that the data is on disk?** It usually means that the data is in the page cache. Call `fsync` when it must survive a power loss.

## Mistakes to avoid

- Do not say that quicksort is fast "because it is $n \log n$". Merge sort and heapsort have a better worst case, and quicksort wins on constants and cache use.
- Do not say that shared memory is thread-safe. It provides the memory only.
- Do not mix up interrupts and signals. The CPU handles the first in the kernel, and a process handles the second.
- Do not load the whole file for `tail`, and do not forget the final newline.
- Do not guess at a kernel detail. Say what you know, then say how you would check it with `/proc`, `perf` or `strace`.
