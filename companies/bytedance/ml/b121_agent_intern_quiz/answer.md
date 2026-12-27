# b121: Answer bank

Each concept has a one-breath answer, the math, an intuition, and the next follow-up with its answer. Say the one-breath answer first, and then stop so that the interviewer can choose where to go.

## The four opening answers

Practice these aloud until each fits well inside the 90 seconds that this entry assumes for a first answer.

1. **Virtual memory:** Virtual memory gives each process its own address space, and the hardware translates it to physical frames page by page. It provides isolation, per-page permissions and loading on demand. Yes, the address space can be larger than RAM, because only the pages in active use need a frame. Real memory is still limited, so a working set that exceeds RAM causes heavy paging.
2. **TCP handshake:** The client sends SYN with sequence number $x$. The server replies SYN+ACK with its own number $y$ and acknowledgment $x+1$. The client sends ACK with $y+1$. Both sides now agree on both sequence numbers, and each side knows that the other one heard it. It says nothing about the identity or health of the application.
3. **Metrics:** I first define the positive class, and then I ask which error costs more. Costly false positives favor precision, and costly false negatives favor recall. F1 fits when both errors cost about the same. I compare agents on the same labeled cases, set a floor on the critical metric, and then maximize the other one.
4. **Tracing:** I create one trace ID when the request enters and pass it through every model call, tool call and queue. Every attempt gets its own span with redacted input and output, a status code, an error class and an attempt number. I find the earliest span that failed, and then I check whether the call had a side effect before anyone retries it.

---

## Part 1: Virtual memory

### 1.1 What virtual memory is for

**One breath:** Virtual memory puts a translation layer between the addresses a program uses and the RAM chips. It isolates processes, protects pages, lets scattered frames look contiguous, and lets the kernel load or share pages as needed.

**Math:** Each process $i$ has its own partial map from virtual page numbers to frames:

$$
f_i : \text{VPN} \rightarrow (\text{PFN}, \text{permissions}) \cup \{\text{not present}\}
$$

Two processes are isolated when their maps share no private frame. They share a library when $f_i(v) = f_j(w)$ for a read-only page.

**Intuition:** Every tenant in a building has a room number 1, and the front desk knows which real room each tenant means. A tenant cannot even name another tenant's room.

**Next follow-up:** How does `fork` stay cheap when the parent uses a lot of memory?

**Answer:** The child gets a copy of the page tables, and both processes point to the same frames marked read-only. The first write to a page faults, and the kernel copies only that page. This is called copy-on-write.

### 1.2 Can the address space be larger than RAM?

**One breath:** Yes. The size of the address space depends on the address width, and the size of RAM depends on the installed hardware. A virtual page may sit in a RAM frame, in a file, in swap, or have no backing yet.

**Math:** With 48-bit virtual addresses, the space is

$$
2^{48}\ \text{bytes} = 256\ \text{TiB}
$$

Linux on x86-64 gives user space half of this, which is 128 TiB. A laptop with 16 GiB of RAM therefore has a user address space 8,192 times larger than its RAM.

**Intuition:** A library catalog can list more books than the reading room holds. The staff bring a book to the room only when someone asks for it.

**Next follow-up:** Can a program then use 1 TiB of data on a machine with 16 GiB of RAM?

**Answer:** It can map a 1 TiB file and read it in pieces, because file pages can be dropped and read again. It cannot keep 1 TiB of anonymous data active, because that data needs RAM or swap. The useful limit is the working set, which is the set of pages touched in a recent time window.

### 1.3 Address translation: MMU, page tables and kernel

**One breath:** The CPU issues a virtual address. The MMU, which is hardware, splits it into a page number and an offset and looks up the frame. The page tables hold the map, and the kernel writes and maintains them. The TLB caches recent translations.

**Math:** With a page size of $2^{12} = 4096$ bytes,

$$
\text{VPN} = \lfloor \text{VA} / 2^{12} \rfloor, \qquad \text{offset} = \text{VA} \bmod 2^{12}, \qquad \text{PA} = \text{PFN} \cdot 2^{12} + \text{offset}
$$

**Worked example:** The virtual address `0x12345678` has VPN `0x12345` and offset `0x678`. If the page table maps that VPN to frame `0xABC`, the physical address is `0xABC678`. The offset never changes.

A 48-bit address leaves 36 bits for the page number, and four levels of 9 bits each cover them. A flat table with 8-byte entries would need

$$
2^{36} \cdot 8\ \text{bytes} = 512\ \text{GiB per process}
$$

A multi-level table builds only the branches that a process uses, so it stays small.

The TLB makes this fast. Let the TLB hit rate be $h = 0.99$, the TLB lookup be 1 ns, and one memory access be 100 ns. A miss needs four extra memory accesses for the walk:

$$
0.99 \cdot 101 + 0.01 \cdot 501 = 105\ \text{ns}
$$

**Intuition:** The page table is the full phone book, and the TLB is the short list of numbers you called today.

**Next follow-up:** What happens to the TLB on a context switch?

**Answer:** Old translations must not be used by the next process. The CPU either flushes the user entries or tags each entry with an address-space identifier, so that entries of several processes can stay together. The cache misses after a switch are part of its cost.

### 1.4 The page fault path

**One breath:** The MMU finds no usable mapping and traps into the kernel. The kernel checks whether the access is legal. A legal access gets a frame, its data and a fixed page table entry, and the instruction runs again. An illegal access gets a segmentation fault signal.

**Steps to draw:**

1. The CPU accesses an address. Either the TLB misses and the page table entry is not present, or the entry forbids this kind of access. The second case can also happen on a TLB hit, for example on a write to a read-only page.
2. The MMU raises a page fault, and the kernel receives the address and the access type.
3. The kernel checks its list of memory regions for that process. An address outside every region, or a forbidden access, gives SIGSEGV.
4. For a legal access, the kernel takes a free frame. It may first evict another page, and a dirty page must be written out before its frame is reused.
5. The kernel fills the frame. It writes zeros for new anonymous memory, and it reads from the file or from swap in other cases.
6. The kernel updates the page table entry and restarts the instruction.

**Math:** Let $p$ be the fault rate, $t_m$ the memory access time and $t_f$ the fault service time:

$$
\text{EAT} = (1-p)\,t_m + p\,t_f
$$

With $t_m = 100$ ns, $t_f = 100\ \mu s$ for an SSD read and $p = 0.001$, the average is about 200 ns. One fault per thousand accesses makes memory twice as slow.

**Intuition:** A page fault is usually a normal request for work. It is an error only when the process had no right to that address.

**Next follow-up:** What is the difference between a minor fault and a major fault?

**Answer:** A minor fault needs no disk read, for example when the page is already in the page cache or needs only zeros. A major fault must read from storage. A rising major fault rate is the sign of memory pressure.

### 1.5 Swap and thrashing

**One breath:** Swap lets the kernel move cold anonymous pages to disk and free their frames. It absorbs short peaks, but disk is far slower than RAM. When active pages no longer fit, the machine spends its time paging, and this is called thrashing.

**Math:** Thrashing starts when the working sets of the running processes exceed the available memory $M$:

$$
\sum_i |W_i(t, \Delta)| > M
$$

Here $W_i(t, \Delta)$ is the set of pages that process $i$ touched in the last $\Delta$ time units.

**Intuition:** A desk drawer is useful for papers you rarely read. It is useless when you need a different paper from it every second.

**Next follow-up:** How do you confirm thrashing on Linux, and what do you do?

**Answer:** I look at the swap-in and swap-out columns of `vmstat`, the major fault rate and the memory pressure figures. High paging with low useful CPU work confirms it. I then reduce the number of processes, shrink the working set or add RAM. Latency-sensitive services often run with little or no swap, so that they fail early.

### 1.6 Overcommit, and the VRAM pitfall

**One breath:** Reserving address space is different from having memory behind it. Linux can promise more memory than it has, and it assigns frames only on first touch. If the promises come due together, the out-of-memory killer ends a process.

**Math:** In strict overcommit mode with the ratio setting, total commitments are bounded by

$$
\text{CommitLimit} = \text{swap} + r \cdot (\text{RAM} - \text{huge pages})
$$

The default mode uses a looser heuristic that refuses only obvious excess.

**Intuition:** An airline sells more tickets than seats because some passengers do not show up. The plan fails on the day that everyone arrives.

**Next follow-up:** Is virtual memory the same as VRAM?

**Answer:** No. VRAM is video memory on a GPU, and virtual memory is an addressing scheme run by the OS and the MMU. The idea of paging does appear in LLM serving. A paged key-value cache stores attention state in fixed-size blocks and maps logical blocks to physical ones, which cuts wasted GPU memory.

---

## Part 2: TCP three-way handshake

### 2.1 The message sequence

**One breath:** The three messages are SYN, SYN+ACK and ACK. They carry one sequence number in each direction, and each number is acknowledged.

**Math:** The acknowledgment number names the next byte that the receiver expects. A SYN consumes one sequence number, so

$$
\text{ack}_2 = x + 1, \qquad \text{ack}_3 = y + 1, \qquad \text{seq}_3 = x + 1
$$

```text
client (CLOSED)                                 server (LISTEN)
   |---- SYN, seq=x ------------------------------->|
SYN-SENT                                       SYN-RECEIVED
   |<--- SYN+ACK, seq=y, ack=x+1 -------------------|
ESTABLISHED                                         |
   |---- ACK, seq=x+1, ack=y+1 -------------------->|
   |                                           ESTABLISHED
```

| Message | What the receiver learns |
|---|---|
| SYN | The server learns that the client can send, and it learns $x$. |
| SYN+ACK | The client learns that both directions work, and it learns $y$. |
| ACK | The server learns that its own messages reach the client. |

**Intuition:** One caller says "Can you hear me?", the other says "Yes, can you hear me?", and the first says "Yes".

**Next follow-up:** Can the third message carry data?

**Answer:** Yes. The client is already ESTABLISHED when it sends the third message, so data can travel with it. An ordinary first or second message carries no application data, and TCP Fast Open is the extension that allows it earlier.

### 2.2 Initial sequence numbers

**One breath:** Every byte in a TCP stream has a number, and the initial sequence number sets the starting point for one direction. The numbers support ordering, removal of duplicates and retransmission. The start should be hard to guess, and it should differ from recent connections.

**Math:** The $k$-th data byte from the client, counted from zero, has the sequence number

$$
(x + 1 + k) \bmod 2^{32}
$$

At 10 Gbit/s the 32-bit space wraps after $2^{32} \cdot 8 / 10^{10} \approx 3.4$ seconds. TCP timestamps let the receiver reject old segments after a wrap.

**Intuition:** Each side picks its own first page number, so a stray page from an old book does not fit into the new one.

**Next follow-up:** Why not always start at zero?

**Answer:** A delayed segment from an earlier connection on the same ports could then look valid in the new one. An attacker could also guess the numbers and inject data. Modern stacks add a clock-based value to a keyed hash of the addresses and ports.

### 2.3 Why three messages and not two

**One breath:** Two numbers must each be sent and acknowledged. That is four steps, and the server joins its ACK with its own SYN, so three messages are enough. With two, the server would never learn whether the client received $y$.

**Math:** Each direction needs one SYN and one ACK:

$$
2\ \text{SYN} + 2\ \text{ACK} - 1\ \text{merged pair} = 3\ \text{messages}
$$

**The failure with two messages:** An old, delayed SYN reaches the server. The server replies and opens a connection at once. The client never asked for it, so the server holds memory for a connection that nobody uses. With three messages, the client sees an unexpected acknowledgment and sends RST, and the server drops the state.

**Intuition:** A shop should not hold a table because of a booking letter that was lost in the mail for a month. It should call back and wait for a yes.

**Next follow-up:** Why not four or more messages for extra certainty?

**Answer:** More messages cannot give complete certainty, because the last message can always be lost. This is the two generals problem. Three messages are the smallest number that synchronizes both sequence numbers, and retransmission handles the rest.

### 2.4 Lost packets and SYN floods

**One breath:** Each side retransmits what was not acknowledged, and it waits longer each time. The half-open state on the server is a resource, so an attacker can try to exhaust it with SYN packets.

| Lost message | What happens |
|---|---|
| SYN | The client times out and sends SYN again. |
| SYN+ACK | The client resends SYN, and the server resends SYN+ACK. |
| Final ACK | The client believes that the connection is open. The server resends SYN+ACK, or the client's first data segment carries the ACK and completes the setup. |

**Math:** Linux starts with a 1-second timer, doubles it, and by default retries the SYN 6 times. An unanswered `connect` therefore fails after about

$$
\sum_{i=0}^{6} 2^i = 127\ \text{seconds}
$$

If each packet is lost independently with probability $q$, all seven SYN packets are lost with probability $q^7$.

**Version note:** This is the classic schedule. Linux 6.5 and later first retry the SYN 4 times at 1-second gaps and then start doubling. The default total there is about 131 seconds with 11 SYN packets, so the conclusion is the same.

**Intuition:** A default of about two minutes is far too long for an agent step, so a tool client must set its own connect timeout.

**Next follow-up:** How do SYN cookies stop a SYN flood?

**Answer:** The server stores nothing after the first SYN. It encodes the connection details in $y$ with a keyed hash, and it rebuilds the state only when a valid ACK of $y+1$ comes back. The cost is that some TCP options may be limited while cookies are in use.

### 2.5 What the handshake does not promise

**One breath:** The handshake shows that both directions worked at setup time and that both kernels hold connection state. It does not prove who the peer is, whether the application is healthy, or whether any later request will succeed.

**Math:** Setup costs one round trip before the client can send its request. With TLS 1.3 on top, a new connection costs

$$
t_{\text{first byte}} \approx \underbrace{\text{RTT}}_{\text{TCP}} + \underbrace{\text{RTT}}_{\text{TLS 1.3}} + \underbrace{\text{RTT}}_{\text{request}} + t_{\text{server}}
$$

At an RTT of 50 ms, connection reuse saves about 100 ms per tool call.

**Intuition:** A phone that is answered proves that the line works. It does not prove that the right person picked up or that they will do the job.

**Next follow-up:** The agent got a connection, sent a payment request and then hit a timeout. Did the payment happen?

**Answer:** TCP cannot tell us. The request may have been lost, or the server may have paid and the reply was lost. The outcome is unknown, so the client must query the status or retry with the same idempotency key. This answer leads directly into Part 4.

---

## Part 3: Precision, recall and F1

### 3.1 Definitions

**One breath:** Precision says how many of the agent's positive decisions were right. Recall says how many of the true positives the agent found. F1 is the harmonic mean of the two. I define the positive class before I quote any of them.

**Math:**

$$
P = \frac{TP}{TP+FP}, \qquad R = \frac{TP}{TP+FN}, \qquad F_1 = \frac{2PR}{P+R} = \frac{2\,TP}{2\,TP+FP+FN}
$$

If the agent makes no positive decision, $TP+FP=0$ and precision is undefined. I report "undefined" with the raw counts. A silent 0 or 1 would hide the problem.

**Intuition:** Precision answers "Can I believe an alarm?" and recall answers "Can I believe silence?"

**Next follow-up:** Why does F1 use the harmonic mean?

**Answer:** The harmonic mean stays close to the smaller value. An agent with $P=1$ and $R=0.02$ has an arithmetic mean of 0.51, but its F1 is only 0.039. A useless extreme therefore cannot hide behind one good number.

### 3.2 Why accuracy is not enough

**One breath:** Accuracy counts true negatives, so it looks good when positives are rare. Precision and recall look only at the positive class.

**Math:** Let $\pi$ be the share of positives and $\text{FPR}$ the false positive rate. Then

$$
P = \frac{\pi R}{\pi R + (1-\pi)\,\text{FPR}}
$$

With $R = 0.9$ and $\text{FPR} = 0.05$, precision is 0.95 at $\pi = 0.5$, 0.67 at $\pi = 0.1$, and 0.15 at $\pi = 0.01$.

**Intuition:** The agent did not change in this example. Real cases became rare, so false alarms outnumber them.

**Next follow-up:** Offline precision was 0.95 and online precision is 0.15. What do you check first?

**Answer:** I check the share of positives in the offline set. A balanced benchmark overstates precision when real positives are rare. I reweight the benchmark to the live rate, or I sample live traffic and label it.

### 3.3 Choosing the metric from the error costs

**One breath:** I name the harm of each error and then choose. Precision leads when a wrong action does damage. Recall leads when a miss does damage. F1 fits when the two harms are about equal and I need one offline number.

| Agent (assumed) | Positive class | False positive | False negative | Main metric |
|---|---|---|---|---|
| Payment approval | The agent approves the payment | Money leaves by mistake, and it is hard to recover | A good payment waits for a person | Precision, with a recall target |
| Incident detection | The agent raises an incident | An engineer spends a few minutes on a false alarm | An outage goes unnoticed | Recall, with a limit on alarms per day |
| Support routing | The agent assigns the ticket to a team | A ticket goes to the wrong team | The right team does not get its ticket | F1, computed per team and then averaged |

**Math:** The general rule is to minimize expected cost:

$$
C = c_{FP} \cdot FP + c_{FN} \cdot FN
$$

If the confidence $p$ is calibrated, acting costs $(1-p)\,c_{FP}$ on average and not acting costs $p\,c_{FN}$. The agent should act when

$$
p > \tau^* = \frac{c_{FP}}{c_{FP}+c_{FN}}
$$

A cost ratio of 10 to 1 gives a threshold of 0.91, and a ratio of 1 to 10 gives 0.09.

**Intuition:** The threshold is a price. An expensive mistake demands more evidence before the agent acts.

**More cases to name:** Precision also leads when an agent messages outsiders, changes production or gives high-risk advice. Recall also leads in security triage, support knowledge search and the detection of policy violations. Human reviewers can absorb some false alarms in those cases.

**Next follow-up:** What if the interviewer swaps the positive class?

**Answer:** The roles of the two errors swap too. If the positive class were "block the payment", a missed fraud would be a false negative and recall would lead. The business preference has not changed, and only the label has. This is why I state the positive class first.

### 3.4 Worked comparison of three agents

**One breath:** The three practice agents run on the same 1,000 cases, and each one wins under a different cost. No single metric ranks them for every use.

**Math:** These values come from the made-up counts in `question.md`.

| Agent | Precision | Recall | F1 | F2 | F0.5 | Accuracy |
|---|---|---|---|---|---|---|
| A | 0.923 | 0.600 | 0.727 | 0.645 | 0.833 | 0.955 |
| B | 0.500 | 0.950 | 0.655 | 0.805 | 0.552 | 0.900 |
| C | 0.800 | 0.800 | 0.800 | 0.800 | 0.800 | 0.960 |

| Cost of FP to FN | A | B | C | Best |
|---|---|---|---|---|
| 10 to 1 | 90 | 955 | 220 | A |
| 1 to 10 | 405 | 145 | 220 | B |
| 1 to 1 | 45 | 100 | 40 | C |

**Intuition:** Agent A is careful, agent B is eager, and agent C is balanced. A payment team hires A, an incident team hires B, and a routing team hires C.

**Next follow-up:** Is it fair to compare the agents at one threshold each?

**Answer:** Only partly. Agent B might match agent A if its threshold were raised. I draw the precision-recall curve for each agent and compare them at the point that the business needs, such as recall at a precision of 0.95. The area under the curve is a useful summary, but the operating point decides.

### 3.5 F-beta for unequal errors

**One breath:** F-beta treats recall as $\beta$ times as important as precision. F2 leans toward recall, and F0.5 leans toward precision.

**Math:**

$$
F_\beta = \frac{(1+\beta^2)\,P R}{\beta^2 P + R} = \frac{(1+\beta^2)\,TP}{(1+\beta^2)\,TP + \beta^2\,FN + FP}
$$

**Intuition:** The second form shows that a false negative weighs $\beta^2$ times as much as a false positive in the denominator.

**Next follow-up:** When do you prefer an explicit cost over F-beta?

**Answer:** I prefer the cost whenever the business can state it, even roughly. A cost has units such as dollars or minutes, and people can challenge it. F-beta is a fallback when we only know which error is worse.

### 3.6 Comparing agents beyond one number

**One breath:** I use a gate and then an objective. The gate sets a floor on the critical metric and on safety. The objective picks the best agent among those that pass. After that I look at slices, calibration, cost and online results.

**Math:** The gating rule for a precision-critical use is

$$
\max_{a,\,\tau}\ R(a,\tau) \quad \text{subject to} \quad P(a,\tau) \ge P_{\min}
$$

The objective can also be task completion among the agents that pass the gate. Every rate also needs an interval. If an agent makes no error in $n$ cases, the 95% upper bound on its error rate is roughly $3/n$. Zero errors in 100 cases still allows an error rate of about 3%.

**What I report for each agent:**

- **Calibration:** I check whether cases with 0.9 confidence are right about 90% of the time.
- **Slices:** I split results by task, language, user segment and tool, because an average can hide one weak group.
- **Escalation:** I measure how many unsure cases reach a person, and how accurate the agent is on the rest.
- **Operations:** I track latency, cost, tool success and policy violations.
- **Online results:** I track task completion, satisfaction, user corrections and incidents.

**Intuition:** A driving test has rules that fail you at once and a score for everything else. A high score cannot buy back a red light.

**Next follow-up:** One agent has a better F1 by 0.01. Do you ship it?

**Answer:** Not on that alone. I run a paired bootstrap on the same cases to see whether the gap is larger than the noise. Then I check the gate, the slices and the cost. A canary release with a rollback rule gives the final evidence.

---

## Part 4: Tracing a failed tool call

### 4.1 Traces, spans and context propagation

**One breath:** A trace is the full story of one request, and a span is one timed step in it. All spans share the trace ID, and each span stores its own ID and its parent's ID. The context travels in request headers and in queue message metadata.

**Math:** The parent links form a rooted tree over the spans $S$ of one trace:

$$
\text{parent} : S \setminus \{s_{\text{root}}\} \rightarrow S
$$

The own time of a span, when its children do not overlap, is

$$
t_{\text{self}}(s) = t(s) - \sum_{c\,\in\,\text{children}(s)} t(c)
$$

**Example of a failed trace (made up for this bank):**

```text
trace 7f3a...   request "refund order 118"                    root   9.3 s  OK (degraded)
 |- span 01  plan                         llm                        1.1 s  OK
 |- span 02  tool: get_order              read-only                  0.2 s  OK 200
 |- span 03  tool: issue_refund           side effect, key=K118      6.4 s  ERROR
 |    |- span 04  attempt 1               timeout                    3.0 s  ERROR timeout, outcome=unknown
 |    |- span 05  status check key=K118   timeout                    3.0 s  ERROR timeout
 |    |- (0.4 s of backoff between the calls)
 |- span 06  fallback: hand off to person                            0.3 s  OK
 |- span 07  final answer to user         llm                        1.3 s  OK
```

**How to read it:** The root says that the user got an answer, but the answer was degraded. The first failing span is 04. Its outcome is unknown, so the refund may have happened. In this example, the refund tool records the key for lookups but does not block duplicates. The system was therefore right not to send a second refund, and it gave the case to a person. If the tool did block duplicates, a retry with the same key would be safe.

**Intuition:** The trace ID is the case number, and each span is one signed entry in the case file.

**Retries in the tree:** Each attempt is its own child span under the logical tool call. A retry can also carry a span link to the attempt that it repeats.

**Next follow-up:** How do you keep the trace across a queue or a callback that arrives an hour later?

**Answer:** The producer writes the trace context into the message metadata, and the consumer reads it. For a long delay or a batch, I start a new trace and add a span link to the old one. A callback carries a correlation ID that I stored when I made the call. In the W3C header format, the trace ID has 16 bytes and the parent span ID has 8 bytes.

### 4.2 Fields to log

**One breath:** I log who and what, when and how long, input and output, and the result. Every field exists to answer one debugging question.

| Group | Fields | Question it answers |
|---|---|---|
| Identity | trace ID, span ID, parent ID, tenant ID, request ID, anonymized user or session ID | Which request is this? |
| Versions | agent, prompt, model and tool versions | What changed? |
| Timing | start, end, latency, remaining time budget, attempt number | Was it slow or out of time? |
| Call | tool name, idempotency key, payload size, schema check result, response status | Was the call well formed? |
| Content | cleaned summary or hash of input and output | What did each side send? |
| Outcome | error class, retry decision, backoff, fallback path, what the user saw | What did we do about it? |

**Math:** Storage per day is about

$$
\text{requests} \times \text{spans per request} \times \text{bytes per span} \times \text{sampling rate}
$$

One million requests with 20 spans of 2 KB each make about 40 GB per day before sampling.

**Intuition:** The best test of the schema is a real incident. A field that never helps in an incident can go, and a question that nobody could answer needs a new field.

**Next follow-up:** You cannot keep every trace. Which ones do you keep?

**Answer:** I use tail sampling, which decides after the trace has ended. I keep every trace with an error, a high latency, a retry or a policy violation, and a small random share of the normal ones. I compute metrics before sampling, so that the rates stay correct.

### 4.3 Error classes and status codes

**One breath:** I map every raw failure to a small fixed set of classes. The class decides whether we retry, repair the input, ask a person or stop.

| Class | Typical signal | Action |
|---|---|---|
| Timeout | no reply in time, 408, 504 | Retry if the call is safe to repeat. Otherwise check the outcome first. |
| Network | connection refused or reset | Retry with backoff. A reset after sending means that the outcome is unknown. |
| Rate limit | 429 | Wait for the `Retry-After` time, then retry. |
| Upstream | 500, 502, 503 | Retry a few times if the call is safe to repeat, then open the circuit breaker or use a fallback. A 500 on a call with a side effect can leave the outcome unknown. |
| Validation | 400, 422, schema failure | Do not resend the same input. Give the error to the model for one repair attempt. |
| Authentication | 401, 403 | Refresh the token once for 401. Stop for 403. |
| Business | "order already refunded" | Do not retry. Treat it as a result that the agent must reason about. |
| Parsing | 200 with a broken or odd body | Mark the span as an error, although the status is 200. |

**Math:** With per-call success rate $s$ and $k$ required calls, the chance that a whole task succeeds is $s^k$. Five calls at 99% give

$$
0.99^5 \approx 0.951
$$

**Intuition:** An HTTP status tells you about the transport and the server. It does not tell you whether the content makes sense.

**Next follow-up:** The tool returned 200, but the agent's answer was wrong. Where do you look?

**Answer:** I follow the data and not the status. I check the tool's output against its schema, then the text that was put into the model's context, then the model's next decision. Common causes are an empty result read as "none exists", a cut-off payload, and arguments that were valid but wrong. I then replay the step with the saved versions and inputs.

### 4.4 Timeouts and retries

**One breath:** Every request has a total time budget, and every call gets a slice of what remains. I retry only temporary errors, with a small cap and exponential backoff with jitter.

**Math:** The delay before retry $k$, counted from zero, with full jitter is

$$
d_k \sim \text{Uniform}\left(0,\ \min(d_{\max},\ d_0 \cdot 2^k)\right)
$$

If each attempt fails independently with probability $f$ and we allow $n$ attempts,

$$
P(\text{success}) = 1 - f^n, \qquad E[\text{attempts}] = \frac{1-f^n}{1-f}
$$

With $f = 0.2$ and $n = 3$, success rises from 0.80 to 0.992 at 1.24 attempts on average. The schedule must also fit the budget:

$$
\sum_k (t_k + d_k) \le T_{\text{budget}}
$$

**Intuition:** Backoff gives a tired service time to recover. Jitter stops all the clients from coming back at the same moment.

**Next follow-up:** What is a retry storm?

**Answer:** Retries at several layers multiply. Three layers with 3 attempts each can turn one request into $3^3 = 27$ calls, exactly when the service is weakest. I retry at one layer only, set a retry budget such as 10% of traffic, and use a circuit breaker.

### 4.5 Idempotency and unknown outcomes

**One breath:** A read is safe to repeat. A call with a side effect needs an idempotency key, which stays the same for every attempt of the same action. I also record whether the action ran, did not run, or is unknown.

**Math:** An operation $g$ is idempotent when

$$
g(g(s)) = g(s) \quad \text{for every state } s
$$

"Set the status to paid" is idempotent. "Add 10 dollars" is not, and a key makes it behave as if it were.

**Pseudocode:**

```text
call_tool(action):
    key = action.id                      # one key per logical action, saved before the first attempt
    for attempt in 1..max_attempts:
        open span(parent=action.span, attempt, key)
        result = send(action, key, timeout=min(call_limit, budget_left))
        record status, error_class, outcome in {ran, not_ran, unknown}
        if result is ok:                 return result
        if outcome is unknown and tool has side effects and tool ignores keys:
            outcome = query_status(action)
            if outcome is ran:           return recovered result
            if outcome is unknown:       return hand off to a person
        if error is permanent:           return failure(outcome)
        if this was the last attempt or the budget is spent: leave the loop
        sleep(backoff with jitter)
    if outcome is unknown and tool has side effects: return hand off to a person
    return failure(outcome)
```

A permanent error does not prove that the action did not run. A broken reply body, for example, can follow a payment that went through, so the code returns the recorded outcome.

A status check that finds nothing does not prove `not_ran` either. The timed-out request can still wait in a queue at the tool and run after the check, and a retry would then run the action twice. For a tool that ignores keys, `query_status` returns `not_ran` only when the tool confirms that it rejected or cancelled the request. In every other case it returns `unknown`, and a person decides.

**Intuition:** The key is like a check number. The bank pays check 118 once, even if it arrives in the mail twice.

**Next follow-up:** Where should the key come from, and can the model write it?

**Answer:** The orchestrator creates the key and saves it with the planned action before the first attempt. The model should not write it, because a repeated generation could produce a new key for the same action. The server stores the key with the result under a unique constraint. If the same key arrives with a different payload, the server rejects it.

### 4.6 Partial success

**One breath:** Some steps of a plan can succeed while others fail. The agent state must store the result of each step, and the final answer must tell the user what was done and what was not done.

**Math:** For a plan with completed steps $D$ and all steps $A$, the task is complete only when $D = A$. When $\emptyset \ne D \subset A$, the system chooses one of three moves:

$$
\text{resume from } A \setminus D, \qquad \text{undo } D, \qquad \text{or hand off with } D \text{ listed}
$$

**Intuition:** A trip with a booked flight and no hotel is not a failed trip. It is an unfinished one, and the traveler has to know.

**Next follow-up:** How do you undo a step in another company's system?

**Answer:** I use a compensating action, such as cancelling the booking. This is the saga pattern. The compensation is a side effect too, so it needs its own key, span and retry rule. Some actions cannot be undone, such as a sent email, so the plan should run them last or ask a person first.

### 4.7 Redaction and access control

**One breath:** Tool payloads contain personal data and secrets, so I clean them before storage. Full payloads are an exception that needs a reason, encryption, a time limit and an audit record.

**Math:** I prefer a keyed hash to a plain one for identifiers:

$$
\text{token} = \text{HMAC}_k(\text{user ID})
$$

The same user gets the same token, so an engineer can join records. A plain hash of a phone number is weak, because an attacker can hash every possible number and compare.

**Rules:**

- **Allow list:** Each tool schema marks the fields that may be logged, and all other fields are dropped.
- **Secrets:** Tokens and authorization headers never reach the log.
- **Access:** Access depends on role and tenant, and every read of a full payload is audited.
- **Retention:** Cleaned spans can stay for weeks, and full payloads are deleted after days.

**Intuition:** A log is a copy of your data with more readers than the original.

**Next follow-up:** How do you debug when the payload is redacted?

**Answer:** The type, length, schema result and hash often show the fault. If they do not, an engineer requests time-limited access to one trace, and the request is audited. A synthetic input with the same shape is the better way to reproduce the bug.

### 4.8 Metrics, alerts and queries

**One breath:** Metrics tell me that something is wrong, traces tell me where, and logs tell me why. I alert on harm to users and on retry storms, and I send the engineer straight to an example trace.

**Metrics:** I track the success rate and error rate by tool and class. I also track p50, p95 and p99 latency, timeouts, retries, fallbacks, schema failures, cost per request and task completion.

**Alerts:** I alert on a sudden regression, a retry storm, a policy violation, and a fall in task completion or other user outcomes.

**Math:** The retry ratio is an early warning:

$$
\rho = \frac{\text{attempts}}{\text{logical calls}}
$$

A healthy value is close to 1. For a service target such as 99.9%, the burn rate is

$$
\text{burn} = \frac{\text{observed error rate}}{1 - 0.999}
$$

An error rate of 1.44% is a burn rate of 14.4, which uses up 2% of a 30-day error budget in one hour.

**Debugging query:**

```sql
SELECT tool, tool_version, error_class,
       COUNT(*) AS failed_attempts,
       COUNT(DISTINCT trace_id) AS affected_requests
FROM spans
WHERE kind = 'tool_attempt'
  AND status = 'ERROR'
  AND start_time >= :incident_start
GROUP BY tool, tool_version, error_class
ORDER BY affected_requests DESC;
```

The next step is to pick one trace ID from the largest group and open its full timeline. Filters by tenant, model version and agent version show how far the problem spreads.

**Intuition:** The metric is the smoke alarm, the trace is the floor plan, and the log is what you see in the room.

**Next follow-up:** Can you average the p99 latency of ten servers?

**Answer:** No. Percentiles do not average. I merge the histograms of the ten servers and then read p99 from the merged one.

### 4.9 The step-by-step investigation

Say this list when the interviewer asks "What would you do first?"

1. Get the trace ID from the user report, the response header or the alert.
2. Open the timeline and find the earliest span with an error or an odd result. Later errors are often only consequences.
3. Read its error class, status code, attempt number and remaining budget.
4. Compare the cleaned input and output on both sides. This separates a bad request from a bad reply.
5. Check the retries: how many ran, with which key, and with what outcome.
6. Check for side effects before anyone runs the call again.
7. Count how many other requests show the same class, tool and version.
8. Mitigate first, for example with a rollback, a disabled tool or a fallback. Then fix the cause, and add a regression test and a missing field or alert.

---

## Rapid-fire questions

1. **What does the MMU do?** It translates virtual addresses to physical ones in hardware and checks the permissions.
2. **Who writes the page tables?** The kernel writes them, and the MMU reads them.
3. **Is every page fault an error?** No. Most are normal requests to allocate, load or copy a page.
4. **Do two threads of one process share an address space?** Yes. They share the page tables and have separate stacks and registers.
5. **Why are page tables multi-level?** Most of the address space is unused, and a tree does not need to store the unused parts.
6. **What do huge pages improve?** One TLB entry covers more memory, so there are fewer TLB misses. The cost is wasted space inside a page.
7. **Does a successful `malloc` prove that the memory exists?** No. Linux usually assigns frames on first touch.
8. **Which flags does the second handshake message carry?** It carries SYN and ACK.
9. **Why is the acknowledgment $x+1$ when no data was sent?** The SYN itself consumes one sequence number.
10. **Which side reaches ESTABLISHED first?** The client does, when it receives the SYN+ACK.
11. **Does the handshake authenticate the server?** No. TLS certificates do that.
12. **Why does closing often take four messages?** Each direction closes on its own with a FIN and an ACK.
13. **Why does TIME-WAIT exist?** The side that closes first waits so that a lost final ACK can be resent and old segments can expire.
14. **What does UDP do instead of a handshake?** It has none. The application or a protocol such as QUIC adds what it needs.
15. **An agent flags everything. What are its scores?** Recall is 1, and precision equals the share of positives.
16. **Which metric changes when only the number of true negatives grows?** Accuracy and the false positive rate change. Precision, recall and F1 do not.
17. **What is the difference between micro and macro F1?** Micro F1 pools all counts, so large classes dominate. Macro F1 averages the classes equally.
18. **When is ROC-AUC misleading?** It can look strong when positives are rare, because the false positive rate has a huge denominator.
19. **What does raising the threshold do?** Recall falls or stays the same. Precision usually rises, but this is not guaranteed.
20. **What is the difference between a trace and a span?** A trace is the whole request, and a span is one timed step.
21. **Do retries get new trace IDs?** No. They keep the trace ID, and each attempt gets a new span ID.
22. **Do retries get new idempotency keys?** No. The key belongs to the logical action.
23. **Should you retry a 400?** No. The same input will fail again, so the input must change first.
24. **What do you do on a 429?** Respect `Retry-After`, slow down and add jitter.
25. **What does a circuit breaker do?** It stops calls to a failing service for a while and then lets a few test calls through.

## Common mistakes

- Some candidates say that virtual memory "is swap". Swap is one optional use of it.
- Some candidates say that the handshake makes delivery reliable. Sequence numbers, acknowledgments and retransmission do that during the connection.
- Some candidates choose F1 because it "balances both". They need to show that the two errors cost about the same.
- Some candidates say "add retries" without asking about side effects. This is the most dangerous answer in Part 4.
- Some candidates log full prompts and payloads and forget privacy.

## Chinese terms for this round

The reported screen was held in Chinese, so prepare the key terms in both languages.

| English | Chinese |
|---|---|
| virtual memory | 虚拟内存 |
| physical memory | 物理内存 |
| page table | 页表 |
| page fault | 缺页异常 |
| swap space | 交换空间 |
| thrashing | 内存抖动 |
| three-way handshake | 三次握手 |
| sequence number | 序列号 |
| acknowledgment number | 确认号 |
| half-open connection | 半连接 |
| precision | 精确率 |
| recall | 召回率 |
| false positive | 误报 |
| false negative | 漏报 |
| distributed tracing | 链路追踪 |
| retry with backoff | 退避重试 |
| idempotency | 幂等性 |
| partial success | 部分成功 |
| redaction | 脱敏 |

## Two practice drills

1. **Systems drill, 15 minutes:** Draw one address translation and one handshake. Then explain a missing mapping, an invalid access and the loss of each handshake message.
2. **Agent drill, 15 minutes:** Compute the metrics for the three practice agents, and justify which error costs more in each use. Then sketch a failed trace, mark its first failing span, and state the condition for a safe retry.
