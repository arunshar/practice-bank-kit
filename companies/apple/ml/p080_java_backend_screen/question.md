# p080: Java and backend fundamentals screen

**Kind:** ml-fundamentals (closest fit for a spoken knowledge quiz) | **Topic:** ML system design | **Roles:** SWE | **Level:** not tagged, with a separate new-grad variant | **Round:** hiring-manager phone screen, 45 minutes | **Reported month:** Nov 2026 (last asked 3 Nov 2026, while the trend table files it under Oct 2026) | **Mentions:** 1 | **Difficulty:** medium | **Frequency:** low, tagged as new

**Source:** a reported Apple interview (Nov 2026).

## Problem

You introduce yourself briefly. The hiring manager then spends the rest of the 45 minutes on spoken questions about Java and backend work. The round has no behavioral part and no algorithm problem.

Answer each prompt out loud:

1. Compare `int` with `Integer`.
2. Compare `char` with `Character`.
3. Say whether `String` is safe to share between threads, and why.
4. Explain how a `Future` works.
5. A service handles a very large number of HTTP requests, and each one takes too long. Say how you would improve it.
6. Name the kinds of garbage collector in the JVM.
7. A JSON payload is too large to send comfortably. Say how you would fix that.
8. Explain how you would decide between a SQL database and a NoSQL database.

The interviewer also asked more questions about Java details. The report does not say what they were.

## Examples

The report gives no example inputs or outputs, because every question is spoken.

## Constraints

- The whole round lasts 45 minutes, including the introduction.
- The prompts switch between short language facts (1, 2, 3, 4 and 6) and open design trade-offs (5, 7 and 8).
- A fact question needs a short, exact answer. A trade-off question needs a clear structure.
- The report gives no traffic figures, payload sizes, latency targets or Java version.

## Variants

**New-grad version:** The fundamentals part covers object-oriented Java in place of the backend trade-offs. A coding problem follows at once in the same block. The report does not name that problem. The prompts are:

1. Explain polymorphism in Java, and explain what a constructor is.
2. Explain what an abstract class is.
3. Explain what an interface is, and how it differs from an abstract class.
4. Explain data encapsulation.
5. Compare overloading with overriding.
6. Compare checked with unchecked exceptions.
7. Say when the `super` keyword can be used.
8. Compare `String` with `StringBuilder`.

## Follow-ups

The report lists no follow-ups. Its preparation advice points at these deeper topics, so expect questions on them:

- Autoboxing, the `Integer` cache, and the null pointer error that unboxing can cause.
- `String` immutability compared with `StringBuilder` and `StringBuffer`.
- `ExecutorService` and `CompletableFuture`, including how a result is handed over, what `get()` waits for, and how cancellation works.
- Serial, Parallel, G1 and ZGC, and when to pick each one.
- Timeouts, asynchronous I/O, pooling, caching and queues for slow HTTP traffic.
- Compression, pagination and Protobuf for a large JSON payload.
- Transactions, query patterns, schema flexibility and scaling for the choice of database.

**Known pitfall:** One candidate expected behavioral questions plus coding. The candidate was not ready for questions about language internals and was rejected. If the job description centers on Java, assume that the hiring manager may test the language itself.

## Assumptions

1. **Java version:** Answers target Java 21, and they name the version when a behavior changed later.
2. **Meaning of "slow HTTP requests":** The prompt does not say whether the service receives the requests or sends them. The answer covers a service that receives them and calls slower dependencies.
3. **Traffic and latency:** The worked numbers use 2,000 requests per second and 500 ms per request. These are study values and do not come from the report.
4. **Payload:** The worked example is a 20 MB JSON response on a 50 Mbps link. These are also study values.
5. **Database default:** The answer starts from a relational database and moves away only when a stated need forces it.
6. **Unlisted Java questions:** The bank adds likely ones (`equals` and `hashCode`, `HashMap`, `volatile`, `synchronized`, thread pool sizing, memory leaks). They are labeled as additions, and nobody reported them.
7. **Month:** The entry uses Nov 2026, because the question page gives an exact date. The trend table says Oct 2026.
8. **Coding part:** The new-grad coding problem is unknown, so this entry contains no code exercise.
