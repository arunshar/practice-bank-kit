# l075: Spoken systems and Java fundamentals

- **Kind:** ml-fundamentals (the content is computer science fundamentals, and this kind is the closest one in the bank)
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE, Infra Eng
- **Level:** untagged
- **Round:** phone screen, spoken, before the coding part
- **Reported month:** Sep 2026
- **Mentions:** 3
- **Source:** a reported LinkedIn interview (Sep 2026)

## Problem

The phone screen starts with short spoken questions, and you write no code in this part. The interviewer names a concept or a pair of concepts, and you explain it in about one minute. The coding part follows, so a long answer costs you coding time.

Three comparisons form the core of the block.

1. **Heap memory and stack memory:** Explain what a program normally keeps in each one and how space is allocated and freed. Compare how long the data lives, how fast access is and how much space is available. Describe what goes wrong, including stack overflow and memory leaks.
2. **Threads and processes:** Explain which resources belong to each one and what is shared. Contrast sharing between threads of one process with sharing between processes. Compare the cost of creating them, switching between them and passing data. Then compare isolation, stability and the effect of a crash.
3. **Semaphores and mutexes:** Explain the coordination problem that each one solves. Compare how they count and whether they have an owner. Say when you would choose each one. Describe the failures that misuse causes, such as deadlock, a release that never happens and a race condition.

Infrastructure interviews can add three more prompts.

4. **Virtual memory:** Explain what it is.
5. **Objects:** Explain what an object is.
6. **Inner classes:** Explain when you would use one in Java, and give an example.

## Examples

The source gives topics only. It has no sample dialogue. The prompts below were written for this bank, so use them as practice data and not as reported wording.

| Practice prompt | Data |
|---|---|
| How deep can this recursion go? | 1 MiB stack, about 100 bytes per frame |
| How many permits should this pool have? | 200 requests per second, each holds a connection for 50 ms |
| What does a memory access cost on average? | TLB hit rate 98%, TLB lookup 1 ns, memory access 100 ns, 4-level page table |
| What values can the counter have at the end? | Two threads each run `count++` 1,000 times with no lock, starting from 0 |
| Which objects can the collector free? | A method creates an object, stores it in a static list and returns |

## Constraints

- Each answer should take 60 to 90 seconds. It should hold a definition, a rule about ownership or lifetime, and one use case that shows the contrast.
- The answers are spoken in English, without slides or code.
- The mix of topics changes from one interview to the next.
- The coding part takes place in the same phone screen.

## Variants

- **Infra screen:** The interviewer first discusses a past project, then asks the fundamentals, and then moves to coding.
- **General SWE screen:** The interviewer asks the three core comparisons and then gives two coding questions.
- **Java prompts:** Virtual memory, objects and inner classes are reported for Infra screens. The mix of topics varies, so prepare all six for any screen.

## Follow-ups

The source reports no follow-up questions. These were written for this bank, and `answer.md` answers each one.

1. Where do local variables, objects and static fields live in a JVM?
2. How can a Java program leak memory when it has a garbage collector?
3. When would you choose several processes over several threads?
4. Is a binary semaphore the same as a mutex?
5. A worker throws an exception after it acquires a permit. How do you keep the permit count correct?
6. How do you prevent a deadlock when code needs two locks?
7. What happens on a page fault, step by step?
8. Two variables refer to the same object, and one goes out of scope. What happens to the object?
9. Why should a nested helper class be static by default?

**Practice drills:** Three exercises prepare you for this block.

- Record a spoken answer of 60 to 90 seconds for each of the six topics.
- Write and compile a short Java program. One method creates an object and returns it, and the caller reads that object through two references. Add one member inner class and one static nested class. Then say which references are still valid after the method returns.
- Trace two workers that share a limited resource, once with a mutex and once with a semaphore. Include an exception after a successful acquire. Check that each successful acquire has exactly one matching release.

## Assumptions

- **Kind:** The bank has no kind or topic for operating systems. The entry keeps kind ml-fundamentals and topic arrays, hashing and prefix sums as placeholders.
- **Level:** The source gives no level. The answers aim at Senior, and each one can go one step deeper for Staff.
- **Mentions:** The listing page shows 3 related discussions, and the trends report counts 2 reports in the Q4 window. This entry uses 3.
- **Time:** The source gives no length for the block. I assume 5 to 10 minutes for the three comparisons and up to 15 minutes when the Infra prompts are added.
- **Language:** The memory and lock answers begin with general rules and then give the Java behavior. The object and inner class answers use Java only.
- **Platform:** Numbers assume a 64-bit Linux machine with 4 KiB pages and 48-bit virtual addresses, unless the prompt says otherwise.
- **JVM:** Details that the Java specification leaves open describe HotSpot, which is the common JVM.
- **Mutex:** The word means a lock with an owner, such as Java's `ReentrantLock`. Other libraries may not check the owner.
- **Inner class:** In Java, "inner class" strictly means a non-static nested class. I assume the interviewer also wants to hear about the static nested class.
- **Coding part:** The coding questions of the same screen are outside this entry.
