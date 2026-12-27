# m115 answer bank: signals, kernel internals and IPC

**How to use this file:** Say each one-breath answer aloud, and then write the formula or draw the structure from memory. Read the intuition only when you are stuck. The follow-up is the question that an interviewer is likely to ask next.

**Answer shape:** Give the definition, the mechanism, one failure case, and the command that shows it. Stop after about 45 seconds.

**What was checked:** The POSIX examples (signal merging, `EINTR`, the reaper, the shutdown loop, fork buffers, file offsets and exit codes) were compiled and run on macOS. The Linux-only commands and the `signalfd` advice were not run for this entry.

## Part A: Signals

### 1. What a signal is

**One breath:** A signal is a small asynchronous notice that the kernel delivers to a process or a thread. It comes from `kill`, from the terminal, from a hardware fault or from a kernel event such as a child exit. The kernel marks it as pending, and it acts when the target is about to return to user mode. The action is the default, ignore, or a handler.

**Path of `kill(pid, SIGTERM)`:**

1. The kernel checks permission and adds the signal to the pending set of the target.
2. It wakes the target if the target is in an interruptible sleep.
3. Before the target returns to user mode, the kernel picks a signal that is pending and not blocked.
4. The kernel saves the registers in a frame on the user stack and jumps to the handler.
5. The handler returns through the `sigreturn` system call, which restores the registers.

**Math:** The pending set and the blocked set are bit masks. The signals that can be delivered now are:

$$
D = (P_{\text{thread}} \cup P_{\text{process}}) \setminus B
$$

**Intuition:** A signal is a flag that the target checks at the kernel exit. A busy process on a CPU gets an interrupt so that it reaches that exit soon.

**Follow-up:** Two different signals are pending. Which one arrives first?

**Answer:** POSIX does not fix the order for standard signals. Linux handles synchronous faults such as SIGSEGV first, and then it takes the lowest number. Real-time signals are delivered from the lowest number up, and equal ones keep their sending order.

### 2. What a handler may do

**One breath:** A handler can interrupt the program at any instruction, so it may call only async-signal-safe functions. `write`, `_exit` and `waitpid` are on that list. `printf` and `malloc` are not, because the interrupted code may hold their internal lock. The safe pattern sets a `volatile sig_atomic_t` flag, saves and restores `errno`, and returns.

**Math:** Let the program spend a fraction $f$ of its time inside `malloc`, and let an unsafe handler run $n$ times at independent random moments. The chance of at least one collision is:

$$
P = 1 - (1 - f)^n
$$

With $f = 0.01$ and $n = 100$, this gives $P \approx 0.63$. A rare bug therefore becomes likely on a busy server.

**Intuition:** The handler runs on the same thread as the code it interrupted. If that code holds a lock, the handler waits for a thread that cannot continue.

**Follow-up:** How do you handle signals inside an event loop?

**Answer:** I block the signals and read them from a `signalfd` on Linux, so they become ordinary readable events in `epoll`. The portable form is the self-pipe trick, where the handler writes one byte to a nonblocking pipe that the loop watches. In both cases the real work runs outside the handler.

### 3. Blocked, pending and merged signals

**One breath:** A blocked signal stays pending until the thread unblocks it. Standard signals have one pending bit each, so several copies merge into one delivery. Real-time signals, from SIGRTMIN to SIGRTMAX, are queued and can carry a value. SIGKILL and SIGSTOP cannot be blocked, caught or ignored.

**Math:** If $k$ copies arrive while the signal is blocked, the number of deliveries after unblocking is:

$$
\text{standard: } \min(k, 1), \qquad \text{real-time: } k \ \text{(up to the queue limit)}
$$

**Intuition:** A standard signal says that something happened. It does not say how many times it happened.

**Follow-up:** How do you wait for a signal without a race?

**Answer:** Checking a flag and then calling `pause` has a gap, and a signal in that gap is lost. I block the signal, check the flag, and call `sigsuspend`, which swaps the mask and sleeps in one atomic step. `ppoll`, `pselect` and `epoll_pwait` give the same guarantee for descriptors.

### 4. EINTR and SA_RESTART

**One breath:** When a handler runs during a blocking call, the kernel must leave that call first. The call then fails with `EINTR`, or the kernel restarts it if the handler was installed with `SA_RESTART`. If some bytes were already moved, `read` or `write` returns that short count. Correct code handles both the error and the short count.

```c
ssize_t write_all(int fd, const char *buf, size_t len) {
    size_t done = 0;
    while (done < len) {
        ssize_t n = write(fd, buf + done, len - done);
        if (n < 0) {
            if (errno == EINTR) continue;
            return -1;
        }
        done += (size_t)n;
    }
    return (ssize_t)done;
}
```

**Math:** The loop keeps the invariant $0 \le \text{done} \le \text{len}$, and each success moves $\text{done}$ up by $n_i$. It ends when

$$
\sum_i n_i = \text{len}
$$

**Intuition:** The kernel cannot run user code while the thread sleeps inside the kernel. It has to unwind the call, run the handler, and then decide what the call returns.

**Follow-up:** Which calls return `EINTR` even with `SA_RESTART`?

**Answer:** `poll`, `select`, `epoll_wait`, `nanosleep`, `pause` and `sigsuspend` always do on Linux. Socket calls with a timeout set by `SO_RCVTIMEO` or `SO_SNDTIMEO` also do. A loop with a timeout should compute the remaining time from a monotonic clock before it retries.

### 5. SIGTERM, SIGKILL and clean shutdown

**One breath:** SIGTERM asks a process to stop, and the process can catch it and clean up. SIGKILL is handled by the kernel, so the process runs no more of its own code. I send SIGTERM first, wait for a grace period, and send SIGKILL only if the process is still alive. On SIGTERM a server stops accepting work, finishes current requests, flushes its data and exits.

```c
static volatile sig_atomic_t stop;
static void on_term(int s) { (void)s; stop = 1; }

int main(void) {
    struct sigaction sa = {0};
    sigset_t block, old;
    sigemptyset(&sa.sa_mask);
    sa.sa_handler = on_term;
    sigaction(SIGTERM, &sa, NULL);
    sigemptyset(&block);
    sigaddset(&block, SIGTERM);
    sigprocmask(SIG_BLOCK, &block, &old);
    while (!stop) sigsuspend(&old);   /* atomic unblock and sleep */
    /* drain requests, flush, close */
    return 0;
}
```

**Math:** A shell reports a child killed by signal $s$ with the status

$$
\text{status} = 128 + s
$$

So 143 means SIGTERM and 137 means SIGKILL. The grace period $G$ should cover the longest drain, so $G \ge T_{\text{stop accepting}} + T_{\text{longest request}} + T_{\text{flush}}$.

**Intuition:** SIGTERM is a message to the program. SIGKILL is an instruction to the kernel about the program.

**Follow-up:** Why can a container ignore SIGTERM?

**Answer:** The main program is PID 1 in its PID namespace. The kernel drops a signal to PID 1 if PID 1 has no handler for it, so the default action of SIGTERM does not apply. A shell wrapper can cause the same symptom when it does not forward the signal. The fix is a handler, `exec` in the wrapper script, or a small init program that forwards signals and reaps children. SIGKILL from the parent namespace still works.

### 6. SIGCHLD, zombies and orphans

**One breath:** A zombie is a process that has exited but whose parent has not yet read its status. It holds a PID and a small kernel record, and almost no memory. The parent clears it with `wait` or `waitpid`. An orphan is a live process whose parent died, and it is adopted by PID 1 or by a subreaper, which later reaps it.

```c
static void on_chld(int s) {
    (void)s;
    int saved = errno;
    while (waitpid(-1, NULL, WNOHANG) > 0) { }
    errno = saved;
}
```

**Math:** Suppose a parent leaks $r$ zombies per second, and $N$ PIDs are free. New forks begin to fail after about

$$
t = \frac{N}{r}
$$

With $N = 32768$ and $r = 1$, this is about 9.1 hours. The limit can also come from a cgroup or a user limit.

**Intuition:** The exit status needs a place to stay until the parent asks for it. The zombie entry is that place.

**Follow-up:** Why must the handler call `waitpid` in a loop?

**Answer:** SIGCHLD is a standard signal, so several exits can merge into one delivery. One call per signal would leave zombies behind. The loop stops when `waitpid` returns 0 because the other children still run, or -1 because no children remain.

**Follow-up:** Can you kill a zombie?

**Answer:** You cannot, because it is already dead. You fix the parent or end the parent, and then the adopter reaps the zombie.

### 7. Threads, fork and exec

**One breath:** Handlers belong to the whole process, and each thread has its own mask. A signal sent to the process goes to any one thread that does not block it, while a fault goes to the thread that caused it. `fork` copies handlers and the mask, and the child starts with no pending signals. `exec` resets caught signals to the default, but ignored signals stay ignored and the mask stays the same.

**Math:** For threads $i$ with blocked sets $B_i$, a process signal $s$ can go to any thread in

$$
E(s) = \{\, i : s \notin B_i \,\}
$$

If $E(s)$ is empty, the signal stays pending on the process.

**Intuition:** `exec` replaces the program code, so the old handler address means nothing. Ignore needs no address, so it can survive.

**Follow-up:** Why is `fork` risky in a program with many threads?

**Answer:** The child gets only the thread that called `fork`, but it copies the memory with all lock states. If another thread held a library or application lock, no thread in the child will release it. The GNU C library repairs its own `malloc` locks in the child, but POSIX does not promise this and other locks stay broken. The child should call only async-signal-safe functions until `exec`, or the parent should use `posix_spawn`.

**Common pattern:** Block all handled signals in the main thread before you create workers. The workers inherit the mask, and one dedicated thread calls `sigwait`.

## Part B: Kernel internals

### 8. Processes, threads, fork and exec

**One breath:** A process has its own address space, descriptor table and credentials. Threads of one process share those, but each has its own stack, registers and thread ID. Linux represents both as a `task_struct`, and the flags of `clone` decide what is shared. `fork` makes a child with copy-on-write memory, and `exec` replaces the program inside the current process.

**Math:** After $n$ calls to `fork` that every process runs, the number of processes is $2^n$. The memory cost right after `fork` is close to the page tables alone. Later it grows with the number $w$ of written pages:

$$
M_{\text{extra}} \approx M_{\text{page tables}} + w \cdot 4\,\text{KiB}
$$

**Intuition:** `fork` shares every page as read-only. The first write to a page faults, and the kernel then copies only that page.

**Follow-up:** Why does Example 2 print `AB` four times?

**Answer:** `printf("A")` leaves the letter in a user-space buffer. Each `fork` copies that buffer, so all four processes print their own `A`. A call to `fflush` before the first `fork` would leave one `A` in the output.

### 9. System calls

**One breath:** A system call is a controlled entry into the kernel. On x86-64 the program puts the call number in `rax` and the arguments in registers, and it runs the `syscall` instruction. The CPU switches to kernel mode, and the kernel looks up the function in a table, checks the arguments and runs it. The result returns in `rax`, and a small negative value becomes `errno` in the C library.

**Math:** If each call has a fixed cost $c$ and copies at bandwidth $\beta$, then moving $S$ bytes with buffer size $b$ takes

$$
T(b) = \left\lceil \frac{S}{b} \right\rceil c + \frac{S}{\beta}
$$

A larger buffer lowers the first term until the copy cost dominates.

**Intuition:** The mode switch costs much less than a context switch, because the same thread keeps running. It still adds up when a program reads one byte at a time.

**Follow-up:** Does `gettimeofday` enter the kernel?

**Answer:** It usually does not. The kernel maps a small library called the vDSO into each process, and it reads the time from a shared page. `strace` therefore often shows no call for it. Blocking calls, `futex` and I/O still enter the kernel.

### 10. Interrupts and deferred work

**One breath:** A device interrupt makes the CPU stop its current work and run a kernel handler. The first part, called the top half, is short and cannot sleep. It acknowledges the device and schedules the rest. The rest runs later as a softirq, a threaded handler or a workqueue item, and only code in process context may sleep.

**Math:** If interrupts arrive at rate $\lambda$ and each costs $s$ seconds, the CPU share is

$$
U = \lambda s
$$

At $\lambda = 200{,}000$ per second and $s = 2\,\mu s$, one core spends 40% of its time there. Networking therefore uses NAPI, which switches from interrupts to polling under load.

**Intuition:** The kernel records the urgent fact quickly and postpones the long work, so other interrupts do not wait.

**Follow-up:** How do you see an interrupt problem?

**Answer:** I check `%irq` and `%soft` per core with `mpstat -P ALL 1`. I then compare counts in `/proc/interrupts` and `/proc/softirqs`. One hot core suggests that receive queues are not spread across cores.

### 11. Scheduling and load average

**One breath:** The scheduler gives each runnable task a share of CPU time by weight. Linux used CFS for many years, and since version 6.6 the default fair policy uses EEVDF, which also considers a virtual deadline. Real-time policies run before the fair class. A context switch happens when a task blocks, uses up its slice, or is preempted.

**Math:** Task $i$ with weight $w_i$ gets this long-run share on one busy CPU:

$$
\text{share}_i = \frac{w_i}{\sum_j w_j}
$$

Nice 0 has weight 1024 and nice 5 has weight 335, so the two tasks get 75.3% and 24.7%. The one-minute load average is an exponential average of the active task count $n$, updated about every 5 seconds:

$$
L_{t+5} = L_t\, e^{-5/60} + n\,(1 - e^{-5/60})
$$

From $L = 0$ with $n = 4$, the value after one minute is $4(1 - e^{-1}) \approx 2.53$.

**Intuition:** Load average measures demand and has no fixed maximum. Compare it with the number of cores.

**Follow-up:** Load average is high but the CPU is idle. What explains it?

**Answer:** Linux also counts tasks in uninterruptible sleep, which is state `D`. Many tasks waiting on a slow disk or a dead NFS server raise the load without using CPU. I list them with `ps -eo pid,stat,wchan:32,cmd` and look for `D`, and then I check `iostat -x 1`.

### 12. Virtual memory

**One breath:** Each process sees its own virtual address space. The CPU translates each address through page tables, and the TLB caches recent translations. On x86-64 with 4 KiB pages and 48-bit addresses, the walk has four levels with 9 bits each and a 12-bit offset. The page table entry also holds the permission bits, so this mechanism isolates processes.

**Math:** The address splits as

$$
48 = 9 + 9 + 9 + 9 + 12
$$

A flat table would need $2^{36} \times 8\,\text{B} = 512\,\text{GiB}$ per process, and the tree allocates only the parts in use. With TLB hit rate $h$, TLB time $t$, memory time $m$ and a four-level walk with no page-walk cache, the average access time is

$$
T = h\,(t + m) + (1-h)\,(t + 5m)
$$

With $h = 0.99$, $t = 1$ ns and $m = 100$ ns, this gives $T = 105$ ns.

**Intuition:** The page table works like a tree of directories. Each 9-bit field picks one of 512 entries at its level.

**Follow-up:** Why do huge pages help, and what do they cost?

**Answer:** One 2 MiB entry covers 512 small pages, so the TLB reaches more memory and the walk is one level shorter. The cost is wasted memory inside large pages, slower copy-on-write, and possible stalls while the kernel compacts memory.

### 13. Page faults, page cache and the OOM killer

**One breath:** A page fault occurs when a translation is missing or not permitted. A minor fault is fixed from memory, and a major fault needs disk I/O. An invalid access becomes SIGSEGV. The page cache keeps file data in free memory, so low free memory is normal. If reclaim fails, the OOM killer picks a process and sends it SIGKILL.

**Math:** With major fault rate $p$ and fault time $F$, the average access time grows to

$$
T' \approx T + p\,F
$$

With $T = 105$ ns, $F = 8$ ms and $p = 10^{-6}$, the fault term is 8 ns, and at $p = 10^{-4}$ it is 800 ns. The OOM score in pages is roughly

$$
\text{score} = \text{rss} + \text{swap} + \text{page tables} + \frac{\text{oom\_score\_adj}}{1000}\cdot \text{total pages}
$$

**Intuition:** Linux promises more memory than it has, because most programs never touch all of it. The OOM killer acts when too many promises come due.

**Follow-up:** Is data on disk after `write` returns?

**Answer:** It is usually only in the page cache as a dirty page. Background writeback stores it later. `fsync` waits for the device, and a new file also needs an `fsync` on its directory. `/proc/meminfo` shows the waiting amount in `Dirty` and `Writeback`.

**Follow-up:** How do you prove an OOM kill?

**Answer:** I search `dmesg -T` or `journalctl -k` for the OOM message. For a container I read `memory.events` in its cgroup, because the cgroup limit can trigger a kill while the host has free memory.

### 14. File descriptors

**One breath:** A descriptor is a small integer that indexes a table in the process. The entry points to an open file description, which holds the offset and the status flags. That object points to an inode through the VFS layer. `dup` and `fork` share the open file description, while a second `open` creates a new one.

```text
process A: fd 3 --+
                  +--> open file description (offset, flags) --> inode
process B: fd 3 --+
separate open() -----> another description (own offset) -------> same inode
```

**Math:** An inode and its blocks are freed only when both counts reach zero:

$$
\text{links} = 0 \ \text{ and } \ \text{open references} = 0
$$

**Intuition:** The shared offset lets a parent and a child append to one log without writing over each other. It also explains Example 6.

**Follow-up:** The disk is full, but `du` cannot find the files. Why?

**Answer:** A process still holds a deleted file open. `du` walks names and the file has no name, while `df` counts blocks. `lsof +L1` lists such files. Restarting the process frees the space, and truncating through `/proc/PID/fd/N` frees it without a restart.

### 15. Spinlock, mutex, futex and RCU

**One breath:** A spinlock waits in a loop, so it suits very short sections and code that cannot sleep. A mutex puts the waiter to sleep, so it suits longer sections. User-space locks use a futex, where the uncontended path is one atomic instruction and only a contended path enters the kernel. RCU lets readers run without a lock, and a writer waits until old readers finish before it frees data.

**Math:** Spinning costs less than sleeping when the expected wait is shorter than two context switches:

$$
\mathbb{E}[W] < 2\,t_{\text{switch}}
$$

A serial fraction $q$ under one lock limits the speedup on $n$ cores by Amdahl's law:

$$
S(n) = \frac{1}{q + (1-q)/n} \le \frac{1}{q}
$$

**Intuition:** Going to sleep has a fixed price. It pays off only when the wait is longer than that price.

**Follow-up:** What conditions create a deadlock, and how do you prevent it?

**Answer:** Mutual exclusion, hold and wait, no preemption, and a circular wait must all hold. I break the circular wait with one global lock order. For a stuck user program I dump all stacks with `gdb -p PID -batch -ex "thread apply all bt"`.

### 16. Containers

**One breath:** A container is a normal group of processes with restricted views and limits. Namespaces limit what they see, such as PIDs, mounts, network and users. Cgroups limit what they use, such as CPU, memory, I/O and process count. Capabilities and seccomp limit which privileged actions and system calls are allowed. All containers on a host share one kernel.

**Math:** A cgroup v2 CPU limit with quota $Q$ in each period $T$ allows this many cores on average:

$$
\text{cores} = \frac{Q}{T}
$$

A quota of 50 ms in a 100 ms period gives 0.5 cores. Four busy threads use that quota in 12.5 ms, and then they wait 87.5 ms.

**Intuition:** Namespaces answer what a process can see. Cgroups answer how much it can use.

**Follow-up:** Why is latency high when average CPU use is below the limit?

**Answer:** The group can be throttled inside single periods, as in the example above. `cpu.stat` shows this in `nr_throttled` and `throttled_usec`. The fixes are fewer threads, a higher quota, or a weight without a hard quota.

## Part C: Inter-process communication

### 17. Choosing a mechanism

**One breath:** I choose by data size, direction, whether the processes are related, and whether they may later run on different hosts. Pipes suit a simple one-way byte stream. Unix sockets suit local request and reply. Shared memory suits large data at high rates. TCP suits work that may cross machines.

| Mechanism | Direction | Message boundaries | Unrelated processes | Main limit |
|---|---|---|---|---|
| Pipe | One way | No | No, it is inherited | 64 KiB default buffer |
| FIFO | One way | No | Yes, by path | Same as a pipe |
| Unix socket | Two way | Yes with datagram or seqpacket | Yes, by path | Same host |
| POSIX message queue | Either way | Yes, with priority | Yes, by name | Small size limits by default |
| Shared memory | Any | You define them | Yes, by name or passed descriptor | You must synchronize |
| Signal | One way | One event | Yes, with permission | Almost no data, and copies merge |
| TCP on loopback | Two way | No | Yes | More protocol work |

**Math:** A pipe or socket copies data into the kernel and out again. For $S$ bytes in chunks of $C$, copy bandwidth $\beta$ and call cost $c$:

$$
T_{\text{pipe}} \approx \frac{2S}{\beta} + 2\left\lceil \frac{S}{C} \right\rceil c
$$

For $S = 1$ GiB, $C = 64$ KiB, $\beta = 10$ GB/s and $c = 1\,\mu s$, this is about $0.215 + 0.033 = 0.248$ s. These rates are assumed for practice. Shared memory removes both copies when the producer builds the data in place.

**Intuition:** The kernel copy gives safety and ordering for free. Shared memory removes that cost and also removes that help.

**Follow-up:** Which one would you try first for two services on one host?

**Answer:** I would use a Unix stream socket with length-prefixed messages. It supports both directions, file permissions and peer credentials, and moving to TCP later is easy. I would change to shared memory only after a profile shows that copying dominates.

### 18. Pipes

**One breath:** A pipe is a kernel buffer with a read end and a write end. A read from an empty pipe blocks, and a write to a full pipe blocks. When every write end is closed, a read returns 0, which means end of file. When every read end is closed, a write raises SIGPIPE, or fails with `EPIPE` if that signal is ignored.

**Math:** On Linux the default capacity is 65,536 bytes, and `PIPE_BUF` is 4,096 bytes. A write of $n$ bytes is atomic when

$$
n \le \text{PIPE\_BUF}
$$

Larger writes from several processes can mix. A producer at rate $r_p$ and a slower consumer at rate $r_c$ fill the pipe after $t = 65536 / (r_p - r_c)$ seconds, and then the producer is slowed to $r_c$.

**Intuition:** The limited buffer gives automatic backpressure. The command `yes | head -1` ends because `yes` gets SIGPIPE, and its status is 141, which is $128 + 13$. Bash shows this in `PIPESTATUS`, because the pipeline itself reports the status of `head`.

**Follow-up:** Two processes that use pipes are stuck. How did that happen?

**Answer:** The usual case is a parent that writes a large input before it reads any output. The child fills its output pipe and stops reading, and then both wait on full pipes. The fix is to read and write together with `poll`, threads, or `communicate()` in Python. The second common case is a copy of the write end that nobody closed after `fork`, so the reader never sees end of file.

### 19. Unix domain sockets

**One breath:** A Unix domain socket uses the socket API between processes on one host. It skips the TCP and IP layers, so it needs no checksums or congestion control. File permissions control who can connect. It can also report the peer PID and user, and it can pass open descriptors to another process.

**Math:** For a request and reply, the round-trip time is about

$$
T_{\text{rt}} \approx 2\,(t_{\text{send}} + t_{\text{wake}} + t_{\text{recv}}) + t_{\text{work}}
$$

For small messages the wake-up often costs more than the copy, so batching helps more than a faster copy.

**Intuition:** It is a two-way pipe with an address and an identity check.

**Follow-up:** Why would you pass a descriptor?

**Answer:** A new server process can receive the listening socket from the old one through `SCM_RIGHTS`. The kernel installs a new descriptor for the same open file description. Connections keep arriving during the restart because the listening socket never closes.

### 20. Shared memory

**One breath:** Shared memory maps the same physical pages into two address spaces. After setup, a write by one process is visible to the other without a system call or a kernel copy. The kernel gives no ordering or locking, so the program needs a process-shared mutex, a semaphore or atomic operations. The usual calls are `shm_open`, `ftruncate` and `mmap` with `MAP_SHARED`.

**Math:** A ring buffer with one producer and one consumer uses a head $h$, a tail $t$ and capacity $N$. Its rules are

$$
0 \le h - t \le N, \qquad \text{empty: } h = t, \qquad \text{full: } h - t = N
$$

The producer writes the slot and then publishes $h$ with a release store. The consumer reads $h$ with an acquire load before it reads the slot.

**Intuition:** Both processes write on the same board. They still need a rule about who writes and when the text is complete.

**Follow-up:** A process dies while it holds a lock in shared memory. What do you do?

**Answer:** I create the mutex with both `PTHREAD_PROCESS_SHARED` and `PTHREAD_MUTEX_ROBUST`. The next locker gets `EOWNERDEAD`, repairs the data, and calls `pthread_mutex_consistent`. I also store offsets in place of pointers, because each process may map the region at a different address.

### 21. Waiting on many descriptors

**One breath:** `select` and `poll` pass the full descriptor list on every call, and the kernel scans all of it. `epoll` keeps the list in the kernel and returns only the ready entries. One thread can therefore watch many mostly idle connections. The descriptors should be nonblocking so that one slow peer cannot stop the loop.

**Math:** For $n$ watched descriptors and $r$ ready ones, the work per wait is

$$
\text{poll: } O(n), \qquad \text{epoll: } O(r)
$$

**Intuition:** `poll` asks every connection whether it has data. With `epoll`, each connection adds itself to a ready list.

**Follow-up:** How do level-triggered and edge-triggered `epoll` differ?

**Answer:** Level-triggered mode reports a descriptor on every wait while data remains. Edge-triggered mode reports only when new data arrives, so the program must read until `EAGAIN`. Stopping early in edge-triggered mode can leave data unread with no new event. I start with level-triggered mode because it is easier to get right.

## Part D: Terminal

### 22. Commands for signals

**One breath:** `kill -l` lists signal names, and `kill -TERM PID` sends one. `/proc/PID/status` shows the masks in `SigPnd`, `ShdPnd`, `SigBlk`, `SigIgn` and `SigCgt`. `strace -p PID -e trace=signal` shows signals and signal calls as they happen. `kill -0 PID` sends nothing and only checks that the process exists and that I may signal it.

**Math:** Signal $s$ is set in a mask $M$ when

$$
\left\lfloor \frac{M}{2^{\,s-1}} \right\rfloor \bmod 2 = 1
$$

For `0x4002`, bits 1 and 14 are set, so the signals are 2 and 15.

**Intuition:** The mask starts at bit 0 for signal 1, so the signal number is the bit position plus one.

**Follow-up:** A service ignores SIGTERM. How do you find out why?

**Answer:** I check bit 14 in `SigIgn`, `SigBlk` and `SigCgt`. An ignored signal may be inherited from the program that started it. A blocked signal shows up in `ShdPnd` after I send it. A caught signal means the handler ran or is stuck, so I look at the stacks next.

### 23. Commands for calls, files, sockets and memory

**One breath:** I start with cheap, read-only commands and use tracing last, because `strace` can slow a busy process a lot.

| Question | Command |
|---|---|
| Which system calls dominate? | `strace -c -f -p PID` |
| What does it wait on right now? | `strace -f -tt -T -p PID` |
| Which files and sockets are open? | `ls -l /proc/PID/fd` and `lsof -p PID` |
| Which deleted files are still open? | `lsof +L1` |
| Which TCP ports listen, and who owns them? | `ss -ltnp` |
| Which Unix sockets exist? | `ss -xp` |
| Which System V IPC objects exist? | `ipcs -a` |
| Which POSIX shared memory exists? | `ls -l /dev/shm` |
| How is memory mapped? | `pmap -x PID` and `/proc/PID/smaps_rollup` |
| Is the host short of CPU, memory or I/O? | `vmstat 1`, `mpstat -P ALL 1`, `iostat -x 1` |
| What did the kernel report? | `dmesg -T` |
| Where is CPU time spent? | `perf top -p PID` |

**Math:** Shared pages are counted once in every RSS value, so a sum of RSS is too large. PSS divides each page by its number of users:

$$
\text{PSS} = \sum_{\text{pages}} \frac{4\,\text{KiB}}{\text{number of processes that map the page}}
$$

**Intuition:** `/proc` is a view of live kernel structures. Many tools only format what it already shows.

**Follow-up:** What do `r`, `b`, `si`, `so` and `wa` mean in `vmstat`?

**Answer:** `r` counts runnable tasks, and `b` counts tasks in uninterruptible sleep. `si` and `so` are memory swapped in and out per second. `wa` is idle CPU time while I/O is outstanding. The first line is an average since boot, so I read the later lines.

### 24. A process that `kill -9` cannot stop

**One breath:** I first read the process state. `Z` means it is already dead and its parent has not reaped it. `D` means it is inside the kernel in a sleep that signals cannot interrupt, usually for storage or NFS. The kill stays pending, and it takes effect when that wait ends.

**Steps:**

1. Run `ps -o pid,ppid,stat,wchan:32,cmd -p PID` to get the state and the wait point.
2. For `Z`, inspect the parent PID and fix or restart the parent.
3. For `D`, read `/proc/PID/stack` as root and check `dmesg -T` for storage or hung-task messages.
4. Check the device with `iostat -x 1` and the mounts with `findmnt`.
5. Repair the storage path. If the driver never returns, a reboot is the remaining option.
6. For `T`, the process is stopped. `kill -CONT PID` resumes it, and SIGKILL does work in this state.

**Math:** By Little's law, the number of tasks stuck in I/O is the arrival rate times the wait:

$$
L = \lambda W
$$

At 200 requests per second, a rise in disk wait from 5 ms to 2 s moves the count from 1 to 400. The load average rises by about the same amount.

**Intuition:** The kernel ends a process only at a safe point. A task in the middle of a device operation has not reached one.

**Follow-up:** Are all kernel I/O waits immune to SIGKILL?

**Answer:** They are not. The kernel also has a killable sleep, which only a fatal signal can end, and many NFS and page waits use it. The plain uninterruptible sleep is the one that ignores SIGKILL.

## Rapid-fire questions

1. **Which signals cannot be caught, blocked or ignored?** They are SIGKILL and SIGSTOP.
2. **What does Ctrl-C send, and to whom?** It sends SIGINT to the foreground process group of the terminal.
3. **What does Ctrl-Z send?** It sends SIGTSTP, which a program can catch, unlike SIGSTOP.
4. **What does SIGHUP mean for a daemon?** By convention it means reload the configuration. Its default action ends the process.
5. **What is the default action of SIGCHLD?** The default is to ignore it, but children still become zombies until the parent waits.
6. **What happens if SIGCHLD is set to `SIG_IGN` explicitly?** On Linux the children are reaped automatically, and no zombies remain.
7. **Why use `sigaction` over `signal`?** Its behavior is the same on every POSIX system, and it controls the mask and the flags.
8. **Which signal comes from a bad memory access?** An unmapped or forbidden address gives SIGSEGV. Access past the end of a mapped file gives SIGBUS.
9. **What does `exec` keep?** It keeps the PID, the open descriptors without the close-on-exec flag, the working directory and the signal mask.
10. **Why set `O_CLOEXEC` in `open`?** It closes the descriptor on `exec` and leaves no gap for a `fork` in another thread.
11. **What is a context switch?** The CPU saves one task's registers and loads another's. A switch between processes also changes the page tables.
12. **What are voluntary and involuntary switches?** A task that blocks makes a voluntary switch. A preempted task makes an involuntary one.
13. **What is the difference between VIRT and RES?** VIRT is all mapped address space. RES is the part that is in physical memory now.
14. **What does an inode not store?** It does not store the file name, which lives in the directory entry.
15. **How can a disk with free bytes refuse new files?** It may have no free inodes, and `df -i` shows that.
16. **How do hard links and symbolic links differ?** A hard link is another name for the same inode. A symbolic link stores a path and can cross file systems.
17. **What is the difference between a named and an unnamed pipe?** A FIFO has a path, so unrelated processes can open it. An unnamed pipe is passed through inheritance.
18. **What does a read return when all writers have closed the pipe?** It returns the remaining data first, and then 0.
19. **What is a futex?** It is a kernel wait queue tied to a user-space integer, and it is used only under contention.
20. **What is priority inversion?** A low-priority task holds a lock that a high-priority task needs. Priority inheritance is the usual fix.
21. **What is thrashing?** The working sets do not fit in memory, so the system spends most of its time on page faults.
22. **What does status 139 mean?** It means SIGSEGV, because $139 = 128 + 11$.
23. **Can kernel code sleep in an interrupt handler?** It cannot, because an interrupt handler has no process context to put to sleep.
24. **What does `available` in `free -h` mean?** It estimates the memory that new programs can use without swapping, and it includes cache that can be reclaimed.
25. **How do you choose a grace period before SIGKILL?** I set it above the longest normal drain time and record how often it expires.

## What a strong answer shows

- **Mechanism:** You name the kernel object involved, such as the pending mask, the open file description or the page table.
- **Failure case:** You give the bug that follows, such as merged SIGCHLD signals or a pipe deadlock.
- **Evidence:** You name the command that proves your claim on a live host.
- **Limits:** You say when you are unsure, and you say how you would check it.
