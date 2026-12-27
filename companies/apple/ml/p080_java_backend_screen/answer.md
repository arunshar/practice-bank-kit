# p080 answer bank: Java and backend fundamentals screen

The Java snippets here were not compiled. The arithmetic was checked with a short script. All traffic and size figures are study values.

## How to run this round

**Fact questions:** Give the definition, one consequence and one trap, then stop after about 30 seconds. The interviewer will ask for more if they want it.

**Trade-off questions:** Ask one or two clarifying questions, name what you would measure, give options in order of cost, and finish with a recommendation.

---

## Part 1: The eight reported prompts

### 1. `int` versus `Integer`

**One breath:** `int` is a 32-bit primitive that holds a value directly and cannot be null. `Integer` is an immutable object that wraps an `int`, so it can be null and can be used in generics such as `List<Integer>`. The compiler converts between them, which is called autoboxing and unboxing. Use `int` by default, and use `Integer` for collections or when "no value" is a real case.

**Math:** The range is

$$-2^{31} \le x \le 2^{31}-1$$

On a typical 64-bit HotSpot JVM with compressed references, an `Integer` takes 16 bytes and a reference takes 4 bytes. For $n$ distinct boxed values, ignoring array headers:

$$\frac{\text{Integer[] bytes}}{\text{int[] bytes}} \approx \frac{4n + 16n}{4n} = 5$$

**Intuition:** An `int` is a number written on the page. An `Integer` is a note that tells you which box holds the number. The box costs memory and an extra step to open.

**Three traps:**

```java
Integer a = 127, b = 127;    // a == b is true, both come from the cache
Integer c = 128, d = 128;    // c == d is normally false, two objects
Integer n = null;
int x = n;                   // NullPointerException while unboxing
```

- Boxing calls `Integer.valueOf`, which must cache $-128$ to $127$. The `==` operator compares references when both sides are `Integer`, so use `equals`.
- If one side is an `int`, the other side is unboxed, and `==` compares values.
- A loop that does `sum += i` on a `Long` creates a new object for most values.

**Next follow-up:** Why does `list.remove(1)` surprise people on a `List<Integer>`?
**Answer:** The call matches `remove(int index)` without boxing, so it removes the element at index 1. Write `list.remove(Integer.valueOf(1))` to remove the value 1.

### 2. `char` versus `Character`

**One breath:** `char` is a 16-bit unsigned primitive that holds one UTF-16 code unit. `Character` is its immutable wrapper object, and it also holds helper methods such as `isDigit` and `isLetter`. The trap is that one `char` is not always one full character of text.

**Math:** A `char` covers $0$ to $2^{16}-1 = 65535$. Unicode code points go up to `0x10FFFF`, so larger ones need two `char` values, called a surrogate pair:

$$c = \texttt{0x10000} + (h - \texttt{0xD800}) \cdot 2^{10} + (l - \texttt{0xDC00})$$

For $h=\texttt{0xD83D}$ and $l=\texttt{0xDE00}$, the result is $c=\texttt{0x1F600}$.

**Intuition:** A `char` is a fixed-size slot. Most letters fit in one slot, and emoji need two.

**More traps:** `Character.valueOf` caches 0 to 127, so `==` on larger boxed values can fail in the same way as `Integer`. Arithmetic on a `char` gives an `int`, so `'a' + 1` is 98 and `(char)('a' + 1)` is `'b'`.

**Next follow-up:** How do you count the characters in a string correctly?
**Answer:** `s.length()` counts UTF-16 code units. `s.codePointCount(0, s.length())` counts code points. What a user sees as one character can still span several code points, so use a grapheme-aware tool such as `BreakIterator` for display limits.

### 3. Is `String` thread-safe?

**One breath:** Yes. A `String` object is immutable, so many threads can read it without locks. Its internal array is private and final and is never changed after construction. Final fields also have a safe publication guarantee in the Java memory model. A shared variable that points to a `String` is a separate matter, because two threads can still race when they reassign it.

**Math:** The hash code is

$$h(s) = \sum_{i=0}^{n-1} s_i \cdot 31^{\,n-1-i} \pmod{2^{32}}$$

The result is read as a signed `int`. It depends only on the characters, and they never change. `String` computes it lazily and stores it without a lock. Two threads may both compute it, but they write the same value, so the race is harmless.

**Intuition:** A printed page is safe to share, because nobody can edit it. The sign that says which page to read can still be swapped.

```java
private String status = "";
void add(String s) { status = status + s; }   // lost updates are possible
```

**Next follow-up:** How would you fix that `add` method?
**Answer:** The read, the concatenation and the write must be one atomic step. Use a `synchronized` method, or use `AtomicReference<String>` with `updateAndGet`. Marking the field `volatile` makes writes visible, but it does not make the three steps atomic.

### 4. How does `Future` work?

**One breath:** A `Future` is a handle for a result that may not be ready yet. You submit a `Callable` to an `ExecutorService`, a pool thread runs it, and you get the `Future` back at once. `get()` blocks until the task completes, fails or is cancelled. A failure arrives as an `ExecutionException` that wraps the original cause.

**What happens inside:** `submit` wraps the task in a `FutureTask`, which holds a state, a result slot and a list of waiting threads. The worker stores the result, changes the state and wakes the waiters. Everything the task did before it finished is visible to the thread that returns from `get()`.

**Math:** If $k$ independent tasks take $t_1,\dots,t_k$ and there are at least $k$ free threads, then

$$T_{\text{serial}} = \sum_i t_i, \qquad T_{\text{parallel}} \approx \max_i t_i$$

Three calls of 100, 200 and 300 ms take 600 ms in order and about 300 ms together. This holds only if you submit all of them before the first `get()`.

**Intuition:** A `Future` is a claim ticket. You can do other work, and you wait at the counter only when you need the item.

**Cancellation:** `cancel(true)` marks the future as cancelled and interrupts the worker thread. The interrupt is a request. Code that never checks the interrupt flag and never makes an interruptible call keeps running. `cancel(false)` also marks the future as cancelled, but it lets a task that is already running finish. Both calls keep a task that has not started from running. A later `get()` throws `CancellationException`. If the task had already completed, `cancel` returns false and changes nothing.

**Timeouts:** `get(2, TimeUnit.SECONDS)` stops the waiting and throws `TimeoutException`. It does not stop the task, so cancel the task as well.

**Next follow-up:** Why use `CompletableFuture`?
**Answer:** A plain `Future` has no callbacks, so combining results means blocking. `CompletableFuture` can chain steps with `thenApply` and `thenCompose`, merge results with `thenCombine` and `allOf`, and handle errors with `exceptionally`. Pass your own executor for blocking work, because the async methods usually use the shared common pool by default. Its `cancel(true)` does not interrupt the running thread.

```java
var user   = CompletableFuture.supplyAsync(() -> loadUser(id), ioPool);
var orders = CompletableFuture.supplyAsync(() -> loadOrders(id), ioPool);
var page   = user.thenCombine(orders, Page::new)
                 .orTimeout(800, TimeUnit.MILLISECONDS);
```

**A second follow-up:** Can futures deadlock a pool?
**Answer:** Yes. In a pool of size $m$, if $m$ tasks each wait on a subtask in the same queue, no thread is left to run the subtasks. Use separate pools, or chain the steps without blocking.

### 5. Slow HTTP requests in large volume

**One breath:** First I would measure where the time goes, using p50, p95 and p99 latency and a trace of each hop. Then I would remove work with caching and batching, fix the slow dependency, and run independent calls in parallel. After that I would protect the service with timeouts, bounded pools and load shedding. Work that the user does not need right away goes to a queue, and scaling out comes after the bottleneck is known.

**A structure to speak from:**

1. **Clarify:** Ask about request rate, latency target, read or write mix, and whether the time is spent on CPU, on I/O or waiting in a queue.
2. **Do less work:** Add the missing index, remove repeated queries (the N+1 problem), batch calls, and cache hot reads.
3. **Wait better:** Run independent calls in parallel, reuse connections through a pool, and use async I/O or virtual threads for blocking calls.
4. **Move work out:** Put slow jobs on a queue, return `202 Accepted` with a job id, and let the client poll or receive a callback.
5. **Protect the service:** Set a timeout on every call, bound every queue, rate limit clients, use circuit breakers, and reject extra load early with 429 or 503.
6. **Scale:** Add stateless replicas behind a load balancer, and check that the database can take the extra connections.

**Math, requests in flight:** Little's law links the average number in flight $L$, the arrival rate $\lambda$ and the time in the system $W$:

$$L = \lambda W$$

With $\lambda = 2000$ per second and $W = 0.5$ s, about $1000$ requests are in flight. A pool of 200 blocking threads can finish only $200 / 0.5 = 400$ requests per second. The rest wait in a queue that keeps growing.

**Math, load and waiting:** In the simple M/M/1 queue model with service rate $\mu$,

$$W = \frac{1}{\mu - \lambda}, \qquad \lambda < \mu$$

With $\mu = 100$ per second, $W$ is 20 ms at $\lambda = 50$, 100 ms at $\lambda = 90$ and 1 second at $\lambda = 99$. Latency rises sharply near full load, so leave spare capacity.

**Math, caching:** With hit rate $h$, the average time is

$$\bar{T} = h\,T_{\text{hit}} + (1-h)\,T_{\text{miss}}$$

A 90% hit rate with 5 ms hits and 500 ms misses gives 54.5 ms. The p99 is still a miss, so caching helps the average more than the tail.

**Math, tail latency:** If a page makes 100 parallel calls and each is slow 1% of the time, the page is slow with probability $1 - 0.99^{100} \approx 0.63$, assuming the calls are independent.

**Intuition:** Think of a shop with a line. You can serve each person faster, open more counters, or turn some people away. A longer line only hides the problem.

**Next follow-up:** Are retries a good fix?
**Answer:** Retries help with brief faults and hurt an overloaded service. If three layers each try 3 times, one user request can become $3^3 = 27$ calls at the bottom. Retry in one layer, only for operations that are safe to repeat, with a small budget and random backoff:

$$\text{sleep} = \text{Uniform}\big(0,\ \min(\text{cap},\ \text{base} \cdot 2^{k})\big)$$

For writes, send an idempotency key so that the server can detect a repeat.

**A second follow-up:** Do virtual threads fix this?
**Answer:** Virtual threads became final in Java 21. They make blocked threads cheap, so they help when requests wait on I/O. They do not speed up CPU work, and they do not make the database faster. You still need a limit, such as a semaphore, on calls to each dependency.

### 6. JVM garbage collector types

**One breath:** The main HotSpot collectors are Serial, Parallel, G1 and ZGC. Serial uses one thread and suits small heaps. Parallel uses many threads and aims for throughput. G1 splits the heap into regions, aims for a pause target, and has been the default on server-class machines since Java 9. ZGC does almost all of its work while the program runs, so its pauses stay under about a millisecond even on very large heaps.

| Collector | How it works | Pick it when |
|---|---|---|
| Serial (`-XX:+UseSerialGC`) | One thread, stops the program | The heap is small or the container has one CPU |
| Parallel (`-XX:+UseParallelGC`) | Many threads, stops the program | A batch job needs total throughput and can accept pauses |
| G1 (`-XX:+UseG1GC`) | Regions, partly concurrent, 200 ms default pause goal | A general service needs a balance |
| ZGC (`-XX:+UseZGC`) | Mostly concurrent, very short pauses | Tail latency matters or the heap is very large |

Shenandoah is another low-pause collector, and some JDK builds leave it out. CMS was removed in Java 14, so describe it only as history. ZGC became ready for production in Java 15 and gained a generational mode in Java 21.

**Math, throughput:** The share of time left for the program is

$$\text{throughput} = 1 - \frac{t_{\text{GC}}}{t_{\text{total}}}$$

**Math, young collections:** The time between young collections is about the size of Eden divided by the allocation rate. An Eden of 4 GB at 500 MB per second fills in about 8 seconds. Allocating less makes collections rarer.

**Math, concurrent collectors:** The free headroom must exceed allocation rate times cycle time. At 1 GB per second and a 3 second cycle, the heap needs at least 3 GB free. Otherwise threads must stall while they wait for memory.

**Intuition:** Most objects die young. A collector that often checks the small young area finds most of the garbage cheaply. The three goals of throughput, short pauses and low memory use pull against each other.

**Next follow-up:** How does the JVM decide that an object is garbage?
**Answer:** It starts from the GC roots, such as thread stacks, static fields and JNI references, and follows every reference. Objects that it cannot reach are garbage. This handles cycles, which plain reference counting cannot do.

**A second follow-up:** p99 latency jumps every few minutes. What do you do?
**Answer:** Turn on GC logs with `-Xlog:gc*` and check whether the jumps line up with pauses. If they do, look at allocation rate, live set size, full collections and very large objects. Reduce allocation or resize the heap first, and then consider ZGC. If the times do not line up, look at locks, the database or the network.

### 7. An oversized JSON payload

**One breath:** I would first ask who needs the data and measure which part is large. The best fix is to send less, through field selection, pagination and removing repeated data. Next I would compress it with gzip, Brotli or zstd. If it is still too large, I would stream it or switch internal calls to a binary format such as Protobuf. Large files belong in object storage, and the JSON should carry only a link.

**A structure to speak from:**

1. **Send less:** Return only requested fields, paginate, remove duplicates, and send only what changed.
2. **Avoid sending again:** Use `ETag` with `If-None-Match`, so an unchanged resource returns `304` with no body.
3. **Compress:** Negotiate with `Accept-Encoding` and `Content-Encoding`. Repeated JSON keys compress well.
4. **Change the shape:** Stream newline-delimited JSON, so neither side holds the full document in memory.
5. **Change the format:** Use Protobuf or Avro between services that share a schema.
6. **Move large binary data out:** Base64 grows data by $4/3$, so upload the file to object storage and send a signed link.

**Math, total time:** For size $S$, compression ratio $r$ and bandwidth $B$,

$$T = T_{\text{compress}} + \frac{S}{rB} + T_{\text{decompress}} + T_{\text{parse}}$$

A 20 MB payload on a 50 Mbps link takes $160 / 50 = 3.2$ s to transfer. With $r = 5$ it takes 0.64 s plus CPU time. Compression does not reduce parsing or memory, because the client still handles all 20 MB.

**Math, pagination:** Offset paging with page size $p$ makes the database walk past all earlier rows. Reading $N$ rows in total costs

$$\sum_{i=1}^{N/p} i\,p \approx \frac{N^2}{2p}$$

For $N = 10^6$ and $p = 1000$, that is about $5 \times 10^8$ row visits. Keyset paging (`WHERE id > :last ORDER BY id LIMIT :p`) visits about $N$ rows when `id` is indexed.

**Math, Protobuf:** `{"id":150}` is 10 bytes. Protobuf stores field 1 with value 150 in 3 bytes, `08 96 01`, because it sends a field number in place of the name.

**Intuition:** Pack fewer things before you buy a better suitcase.

**Next follow-up:** Why not use Protobuf everywhere?
**Answer:** People cannot read it directly, browsers need extra tooling, and both sides need the schema. After compression, the size advantage over JSON is often smaller. It fits internal, high-volume calls best. When a schema changes, never reuse an old field number.

**A second follow-up:** What are the risks of compression?
**Answer:** It costs CPU, and it can make very small bodies larger. A server that accepts compressed input must limit the decompressed size, because a tiny body can expand to gigabytes. Compressing secrets together with text that an attacker controls can also leak the secrets through the response size.

### 8. SQL versus NoSQL

**One breath:** I start from the access patterns and the consistency needs. I choose a relational database by default, because it gives transactions, joins, constraints and flexible queries. I choose NoSQL when the access pattern is simple and known, and the write rate, data size or data shape does not fit one relational node well. Many systems use both, with SQL as the source of truth and a NoSQL store for one fast read path.

| Question | Points to SQL | Points to NoSQL |
|---|---|---|
| Transactions | Many rows or tables must change together | One key or one document changes at a time |
| Queries | Joins and new ad hoc questions | Few known lookups by key |
| Schema | Stable, with enforced rules | Fields differ a lot between records |
| Scale | One primary plus replicas is enough | Writes must spread over many nodes |

**The NoSQL families:** Key-value stores suit sessions and caches. Document stores suit nested records that are read as a whole. Wide-column stores suit heavy writes by partition key. Graph stores suit queries over relationships.

**Math, sharding:** The number of shards must cover both storage and write rate:

$$\text{shards} = \max\left(\left\lceil \frac{\text{data}}{\text{data per shard}} \right\rceil,\ \left\lceil \frac{\text{writes/s}}{\text{writes/s per shard}} \right\rceil\right)$$

With 10 TB at 500 GB per shard and 60,000 writes per second at 5,000 per shard, the answer is $\max(20, 12) = 20$. This assumes an even spread, and one hot key breaks it.

**Math, quorums:** With $N$ replicas, a write waits for $W$ of them and a read asks $R$ of them. Every read set overlaps every write set when

$$R + W > N$$

For $N = 3$, $R = W = 2$ works and survives one lost replica. The overlap alone does not give full linearizability, because concurrent writes and failed partial writes still need care.

**Intuition:** SQL lets you store facts now and decide on questions later. NoSQL asks you to know the questions first, and it stores the data in the shape of the answers.

**Next follow-up:** Does NoSQL mean no transactions, and does SQL mean no scaling?
**Answer:** Neither is true. DynamoDB and MongoDB support multi-item transactions, with limits and extra cost. Relational databases scale with replicas, partitioning and sharding, and distributed SQL systems spread writes across nodes. Compare the actual products.

**A second follow-up:** What does the CAP theorem say?
**Answer:** When a network partition happens, a system must give up either linearizable consistency or availability for some requests. The theorem says nothing about normal operation. There, the trade is mostly between latency and consistency.

## Part 2: The new-grad object-oriented prompts

### 9. Polymorphism

**One breath:** Polymorphism means that one reference type can stand for many object types, and the call runs the code of the real object. In Java, overriding gives runtime polymorphism. Overloading is often called compile-time polymorphism.

**Math:** The compiler checks a call against the declared type $D$, and the JVM picks the method from the runtime type $R$, where $R <: D$ ($R$ is a subtype of $D$). With $n$ shapes and $m$ callers, each new shape adds one class, and the $m$ callers stay the same.

**Intuition:** A wall socket does not care which appliance you plug in.

```java
interface Shape { double area(); }
record Circle(double r) implements Shape { public double area() { return Math.PI * r * r; } }
record Square(double a) implements Shape { public double area() { return a * a; } }
double total(List<Shape> xs) { return xs.stream().mapToDouble(Shape::area).sum(); }
```

**Next follow-up:** Are fields and static methods polymorphic?
**Answer:** No. Field access and static calls use the declared type. A subclass can only hide them.

### 10. Constructor

**One breath:** A constructor sets up a new object so that it starts in a valid state. It has the class name and no return type. If you write none, the compiler adds one with no arguments. It can be overloaded, but it is not inherited and cannot be overridden.

**Math:** For a class chain $C_0 <: C_1 <: \dots <: \text{Object}$, the bodies finish from the top down. `Object` runs first and $C_0$ runs last. Within each class, field initializers run before the rest of its constructor body.

**Intuition:** You build the ground floor before the next one.

**Next follow-up:** Why should a constructor avoid calling a method that can be overridden?
**Answer:** The subclass version would run before the subclass fields are set, so it can see null or zero. Make such a method `private` or `final`, or use a factory method.

### 11. Abstract class

**One breath:** An abstract class cannot be created directly. It can mix finished methods, abstract methods, fields and constructors. Use it when related classes share state and part of their behavior.

**Math:** Let $A$ be the set of abstract methods a class inherits and $I$ the set that it implements. The class can be concrete only if $A \setminus I = \varnothing$.

**Intuition:** It is a form that is partly filled in, and each subclass fills in the blanks.

**Next follow-up:** Can an abstract class have a constructor or have no abstract methods?
**Answer:** Both are allowed. A subclass constructor calls the abstract class constructor. A class with no abstract methods can be marked abstract just to block direct creation.

### 12. Interface versus abstract class

**One breath:** An interface describes what a type can do, and an abstract class shares how related types do it. A class can implement many interfaces but extend only one class. Interfaces have no instance fields and no constructors. Since Java 8 they can have default and static methods, and since Java 9 they can have private ones.

**Math:** Each class has exactly one direct superclass (except `Object`) and $k \ge 0$ interfaces. It can therefore play $k + 1$ directly declared roles.

**Intuition:** An interface is a job description. An abstract class is a family that passes on its tools.

**Next follow-up:** What happens if two interfaces give the same default method?
**Answer:** The class does not compile until it overrides the method. It can choose one with `A.super.greet()`. A method inherited from a superclass always wins over an interface default.

### 13. Encapsulation

**One breath:** Encapsulation keeps data private and lets other code change it only through methods that protect the rules. You can then change the inside without breaking callers.

**Math:** The class guards an invariant, for example

$$0 \le \text{reserved} \le \text{capacity}$$

Each public method may assume that it holds at the start and must restore it before returning.

**Intuition:** A bank teller checks each request, and customers never reach into the vault.

**Next follow-up:** Do a getter and a setter for every field give encapsulation?
**Answer:** Not really. A setter with no checks exposes the data anyway. Offer actions such as `reserve(n)`, and return a copy or an unmodifiable view of any mutable collection.

### 14. Overloading versus overriding

**One breath:** Overloading means the same method name with different parameters, and the compiler chooses by the declared argument types. Overriding means that a subclass replaces an inherited method with the same signature, and the JVM chooses by the real object.

**Math:** A legal override needs a return type $R_{\text{sub}} <: R_{\text{super}}$ for reference types. Its access cannot be narrower, and each checked exception it declares must be a subtype of one that the parent declares.

**Intuition:** Overloading is one word with several uses. Overriding is a child who does the same chore in a different way.

```java
void f(Object o) { }
void f(String s) { }
Object o = "hi";
f(o);          // calls f(Object), chosen from the declared type
```

**Next follow-up:** Why write `@Override`?
**Answer:** The compiler then reports an error if nothing is overridden. A common catch is `equals(Point p)`, which overloads `equals(Object o)`, so `HashSet` never calls it.

### 15. Checked versus unchecked exceptions

**One breath:** The compiler forces you to catch or declare a checked exception, such as `IOException`. Unchecked exceptions, such as `NullPointerException`, extend `RuntimeException` and carry no such rule. Use checked ones for failures that a caller can reasonably handle, and unchecked ones for programming errors.

**Math:** As sets of types,

$$\text{Checked} = \text{Throwable} \setminus (\text{RuntimeException} \cup \text{Error})$$

**Intuition:** A checked exception is a warning label that you must sign. An unchecked one is a fall that better code would have prevented.

**Next follow-up:** Why do many frameworks prefer unchecked exceptions?
**Answer:** Checked ones spread through every signature, and they do not fit the standard functional interfaces used by lambdas. Teams wrap them in an unchecked exception, and they keep the original as the cause.

### 16. The `super` keyword

**One breath:** `super(...)` calls a parent constructor. `super.method()` runs the parent version of a method that you overrode. `super.field` reads a parent field that the subclass hides. `super` cannot be used in a static context. Two other uses exist. `A.super.greet()` calls a default method of a directly implemented interface, and `? super T` sets a lower bound on a generic wildcard.

**Math:** The lookup for `super.m()` starts at the direct parent of the class where the code is written. It does not start at the runtime type of the object. The cost is that of a normal call.

**Intuition:** You extend a recipe by first following the original one.

**Next follow-up:** Must `super(...)` be the first statement?
**Answer:** Through Java 24 without preview features, yes. Java 25 allows statements before it, as long as they do not use the object under construction. If you write no call, the compiler inserts `super()`, and this fails when the parent has no constructor without arguments.

### 17. `String` versus `StringBuilder`

**One breath:** `String` is immutable, so each change makes a new object. `StringBuilder` is a mutable buffer that suits building text in a loop. `StringBuffer` is the older version with synchronized methods. Neither builder should be shared freely, and `StringBuffer` is rarely needed.

**Math:** Adding $n$ pieces of length $k$ with `+=` in a loop copies

$$\sum_{i=1}^{n} i k = \frac{k\,n(n+1)}{2} = O(kn^2)$$

For $n = 10^4$ and $k = 10$, that is about $5 \times 10^8$ characters. A builder roughly doubles its buffer when it is full, so the total copying is $O(kn)$, and each append costs amortized time in proportion to its length.

**Intuition:** `String` rewrites the whole page to add a word. `StringBuilder` writes at the end of the page.

**Next follow-up:** Is `+` always slow?
**Answer:** No. A single expression such as `a + b + c` is compiled well. The problem is repeated `+=` inside a loop.

---

## Part 3: Likely extra Java details

The report says that more Java questions followed but does not list them. These four are additions by this bank.

### 18. `equals`, `hashCode` and `HashMap`

**One breath:** If two objects are equal, their hash codes must match. `HashMap` uses the hash to pick a bucket and then uses `equals` to find the key. Lookup takes $O(1)$ on average.

**Math:** The required rule is $a.\text{equals}(b) \Rightarrow h(a) = h(b)$, and the reverse need not hold. For example, `"Aa"` and `"BB"` both hash to 2112. The table resizes when the size passes $0.75 \times \text{capacity}$. A bucket can become a red-black tree when a key is added to a bucket that already holds 8 entries and the table has at least 64 slots, so a bad bucket costs $O(\log n)$ when the keys are comparable.

**Intuition:** The hash picks the drawer, and `equals` finds the folder.

**Next follow-up:** What happens if you change a key after you insert it?
**Answer:** Its hash may now point to another bucket, so `get` cannot find it. Use immutable keys.

### 19. `volatile`, `synchronized` and atomics

**One breath:** `volatile` makes a write visible to other threads and orders it, but it does not make compound steps atomic. `synchronized` gives both mutual exclusion and visibility. Atomic classes make single-variable updates safe without a lock.

**Math:** `count++` is a read, an add and a write. If two threads each run it $n$ times without protection, updates can be lost, so the final value can be below $2n$. With `AtomicInteger` it is exactly $2n$.

**Intuition:** `volatile` is a notice board that everyone sees. A lock is a room that holds one person at a time.

**Next follow-up:** Is `ConcurrentHashMap` enough for `if (!map.containsKey(k)) map.put(k, v)`?
**Answer:** No. Each call is safe, but the pair is not atomic. Use `putIfAbsent` or `computeIfAbsent`.

### 20. Thread pool sizing

**One breath:** For CPU work, use about one thread per core. For I/O work, use more threads, because most of them are waiting. Always bound the queue and choose what happens when it is full.

**Math:** With $c$ cores, target use $u$, wait time $w$ and compute time $s$,

$$\text{threads} \approx c \cdot u \cdot \left(1 + \frac{w}{s}\right)$$

For 8 cores, $u = 1$, $w = 90$ ms and $s = 10$ ms, this gives 80 threads.

**Intuition:** If each cook mostly waits for the oven, one kitchen can use many cooks.

**Next follow-up:** What is the risk of `Executors.newFixedThreadPool`?
**Answer:** Its queue has no limit, so a slow dependency lets tasks pile up until memory runs out. Build a `ThreadPoolExecutor` with a bounded queue and a rejection policy. That class adds threads above the core size only after the queue is full.

### 21. Memory leaks in Java

**One breath:** Java can still leak memory. A leak happens when the program keeps references to objects that it no longer needs. Common causes are static maps that only grow, listeners that are never removed, and `ThreadLocal` values in pooled threads.

**Math:** If each request leaves $b$ bytes reachable, the live set after $q$ requests is $L_0 + bq$. With 1 KB per request at 1,000 requests per second, a leak uses about 3.6 GB per hour.

**Intuition:** The cleaner removes only what nobody holds. If you keep holding it, it stays.

**Next follow-up:** How do you find the leak?
**Answer:** Check whether heap use after each full collection keeps rising. Take two heap dumps, compare which classes grew, and follow the path from the largest ones back to a GC root.

---

## Rapid-fire section

1. **What does `Integer a = 127, b = 127; a == b` give?** It gives true, because both come from the cache.
2. **What about 128?** It is normally false, because the default cache stops at 127. Use `equals`.
3. **What happens when you unbox null?** The JVM throws `NullPointerException`.
4. **What is the default value of an `int` field and an `Integer` field?** They are 0 and null.
5. **How wide is a `char`?** It is 16 bits and unsigned.
6. **What is the type of `'a' + 1`?** It is `int`, and the value is 98.
7. **Why is `String` immutable?** Immutability makes it safe to share, to cache its hash, to pool literals and to use as a map key.
8. **What does `new String("a") == "a"` give?** It gives false, because `new` always creates another object.
9. **Is `StringBuilder` thread-safe?** No. Keep each one inside a single thread.
10. **How do `Runnable` and `Callable` differ?** `Callable` returns a value and can throw a checked exception. `Runnable` does neither.
11. **What does `get()` throw when the task fails?** It throws `ExecutionException`, and `getCause()` holds the real error.
12. **Does a timeout on `get` stop the task?** No. You must cancel the task yourself.
13. **How do `thenApply` and `thenCompose` differ?** `thenApply` maps a value. `thenCompose` flattens a step that returns another future.
14. **Which collector is the default?** G1 has been the default on server-class machines since Java 9.
15. **Which collector suits a nightly batch job?** Parallel does, because throughput matters more than pauses.
16. **Does `System.gc()` force a collection?** No. It is a request, and the JVM can be set to ignore it.
17. **What lives on the stack and on the heap?** Each thread's stack holds call frames with local primitives and references. The heap holds objects.
18. **What is the N+1 query problem?** One query loads a list, and then one more query runs per item. Use a join or a batch query.
19. **Which HTTP methods are idempotent?** GET, HEAD, PUT, DELETE and OPTIONS are defined as idempotent. POST is not.
20. **When do you return 429 and when 503?** Use 429 when one client sends too much. Use 503 when the service itself is overloaded.
21. **Why does connection pooling help?** It saves the TCP and TLS handshakes on each request.
22. **Why is keyset paging better than a large offset?** It seeks through an index and stays stable when new rows arrive.
23. **What does ACID stand for?** It stands for atomicity, consistency, isolation and durability.
24. **What does an index cost?** It adds storage and slows writes, because each write must update it.
25. **Is Java pass-by-reference?** No. It passes a copy of the value, and for objects that value is a reference.
26. **Does `finally` always run?** It runs on normal exit, return and exceptions. It does not run if the JVM halts, for example through `System.exit`.
27. **What does `final` mean?** A final variable cannot be reassigned, a final method cannot be overridden, and a final class cannot be extended. A final reference can still point to a mutable object.
28. **What does `try`-with-resources do?** It closes each `AutoCloseable` in reverse order, even after an exception.

## Self-check before the round

- You can answer prompts 1, 2, 3, 4 and 6 in about 30 seconds each.
- You can speak for about three minutes on prompts 5, 7 and 8, starting with a question and ending with a recommendation.
- You can state Little's law and use it on one example.
- If Java is not one of your main languages, you can say so plainly and then show that you know the concepts.
