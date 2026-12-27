# m115: Operating systems: signals, kernel internals and IPC

**Kind:** ml-fundamentals | **Topic:** ML system design | **Roles:** Production Engineer | **Level:** IC4 (one loop report) | **Round:** onsite systems round | **Reported month:** Aug 2026 (the interview took place between Oct and Dec 2025) | **Mentions:** 1 | **Difficulty:** medium

**Source:** a reported Meta interview (Aug 2026).

## Problem

This is the systems round of a Production Engineer onsite. The interviewer asks how Unix and Linux work below the application, and you answer aloud. The report names four areas and gives no exact question:

1. Unix signals
2. Kernel internals
3. Linux commands in a terminal
4. Inter-process communication (IPC)

The questions below were written for this bank to cover those four areas. Answer each one in about a minute, and be ready for one deeper question.

**Signals**

1. What is a signal, and what happens between the `kill` call and the first line of the handler?
2. What may a signal handler safely do, and why is `printf` unsafe there?
3. What do blocked and pending mean, and what happens when the same signal arrives three times while it is blocked?
4. Why does a system call return `EINTR`, and what does `SA_RESTART` change?
5. How do SIGTERM and SIGKILL differ, and how does a server shut down cleanly?
6. What is a zombie process, and how does a parent reap its children?
7. What happens to signal state across threads, `fork` and `exec`?

**Kernel internals**

8. How do a process and a thread differ, and what do `fork` and `exec` do?
9. What happens during a system call?
10. How does the kernel handle a hardware interrupt?
11. How does the scheduler share the CPU, and what does load average count?
12. How does a virtual address become a physical address?
13. What are page faults, the page cache and the OOM killer?
14. What does a file descriptor point to?
15. How do a spinlock, a mutex and a futex differ?
16. Which kernel features make a container?

**IPC**

17. Which IPC mechanisms exist, and how do you choose one?
18. How does a pipe behave when it is full, empty or closed at one end?
19. When do you use a Unix domain socket?
20. Why is shared memory fast, and what does it leave to you?
21. How does one thread wait on thousands of descriptors?

**Terminal**

22. Which commands show how a process treats signals?
23. Which commands show system calls, open files, sockets and shared memory?
24. A process does not respond, and `kill -9` has no effect. What do you check?

## Examples

The report gives no example. The data below was written for this bank.

**Example 1, repeated signal:** A process installs a handler for SIGUSR1 that adds one to a counter. It blocks SIGUSR1, sends itself SIGUSR1 three times, and then unblocks it.

Expected output: the counter is 1.

**Example 2, fork and buffers:** The output of this program goes into `cat`.

```c
printf("A"); fork(); fork(); printf("B\n");
```

Expected output: the line `AB` appears four times.

**Example 3, exit codes:** A shell reports status 143 for one child and 137 for another.

Expected output: signal 15 (SIGTERM) ended the first child, and signal 9 (SIGKILL) ended the second.

**Example 4, signal masks:** `/proc/PID/status` on x86-64 shows these lines.

```text
SigBlk: 0000000000010000
SigIgn: 0000000000001000
SigCgt: 0000000000004002
```

Expected output: the process blocks signal 17 (SIGCHLD), ignores signal 13 (SIGPIPE), and catches signals 2 (SIGINT) and 15 (SIGTERM).

**Example 5, address translation:** The virtual address is `0x7f3a12345678`. Pages are 4 KiB and the page table has four levels.

Expected output: the four indexes are 254, 232, 145 and 325, and the page offset is `0x678`.

**Example 6, shared file offset:** A file holds `abcdef`. A parent opens it and forks. The child reads two bytes and exits, and then the parent reads two bytes.

Expected output: the parent reads `cd`.

## Constraints

- The report describes the round in one line, so it gives no length, scoring rule or allowed tools.
- Practice at about one minute for each answer and 45 minutes for the whole set.
- Assume Linux on x86-64 with 4 KiB pages unless the interviewer says otherwise.
- Practice the terminal questions by typing the commands from memory.

## Variants

No variant is reported. These practice variants were written for this bank:

- **Theory only:** The interviewer asks short definitions in quick order.
- **Terminal first:** The interviewer gives a slow or stuck process, and you reach the theory through command output.
- **Small code task:** You write a SIGCHLD reaper, a clean shutdown loop, or a parent and child that talk over a pipe.

## Follow-ups

No interviewer follow-up is reported. These likely follow-ups were written for this bank, and `answer.md` answers each one:

1. Two different signals are pending. Which one arrives first?
2. How do you handle signals inside an event loop?
3. Why must a SIGCHLD handler call `waitpid` in a loop?
4. Which calls return `EINTR` even with `SA_RESTART`?
5. Why can a container ignore SIGTERM?
6. Why is `fork` risky in a program with many threads?
7. Load average is high but the CPU is idle. What explains it?
8. The disk is full, but `du` cannot find the files. Why?
9. Two processes that use pipes are stuck. How did that happen?
10. A process dies while it holds a lock in shared memory. What do you do?
11. How do level-triggered and edge-triggered `epoll` differ?

## Assumptions

- **Exact questions:** The report gives only topic names. This entry uses the standard questions on those topics, and none of the 24 should be quoted as a real Meta question.
- **Linked reports:** The trend guide lists this topic with one Aug 2026 report. An IC4 Production Engineer loop report from Aug 2026 names the same topics. I treat them as one report, so the mention count stays 1.
- **Level and round:** The trend guide states neither. IC4 and onsite come from the loop report.
- **Terminal work:** The loop report adds Linux commands to the round, so the terminal is a fourth area here.
- **Theory or practice:** The report does not say whether the round was all theory. Prepare for both.
- **Platform:** Signal numbers and `/proc` paths follow Linux on x86-64. Portable behavior follows POSIX.
- **Kernel version:** Answers describe a recent 6.x kernel and name the version where a change matters.
- **Related entries:** The entry m112 covers troubleshooting of a failed web server and a full disk, so this entry covers only the theory behind it.
