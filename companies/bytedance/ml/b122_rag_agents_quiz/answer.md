# b122 answers: RAG, agents, MCP, Kafka and storage

## How to use this page

Say the one-breath answer first and stop. The interviewer will choose where to go deeper. Give the mechanism next, then one number, then one failure case. Every numeric example here is made up for practice unless it is called a default. Check defaults against the version you use, because they change between releases.

**Pattern for every answer:** definition, mechanism, number, failure, fix.

---

## 1. RAG

### 1.1 What RAG is and when to use it

**One breath:** RAG finds relevant passages in an outside store and puts them in the prompt, so the model answers from that text. It suits facts that change, facts that are private, and answers that need a source.

**Math:** The model conditions on a query $q$ and the top $k$ passages $d_1,\dots,d_k$.

$$
\hat{y} = \arg\max_y \; P(y \mid q, d_1, \dots, d_k), \qquad (d_1,\dots,d_k) = \operatorname{top\text{-}k}_{d \in D} \; s(q, d)
$$

**Intuition:** RAG is an open-book exam. The model still has to read well, but it does not need to memorize the book.

**Pipeline to say aloud:** Offline, the system parses, chunks, embeds and indexes documents. Online, it rewrites the query, filters by permission, retrieves, reranks, builds the prompt, generates and cites.

**Next follow-up:** Why not fine-tune, or paste everything into a long context?

**Answer:** Fine-tuning is good for style, format and skills, but it is slow to update and gives no source. A long context works for a small, stable set of documents. It costs more tokens on each call, and accuracy can fall when the key fact sits among much unrelated text. The three methods also combine well.

### 1.2 Chunking

**One breath:** Chunking splits documents into pieces that are small enough to match a question precisely and large enough to make sense alone. I split on structure first, such as headings and tables, and use a token limit second.

**Math:** A document has $N$ tokens, the chunk size is $c$ and the overlap is $o$, with $o < c < N$.

$$
n = \left\lceil \frac{N - o}{c - o} \right\rceil
$$

With $N = 10000$, $c = 500$ and $o = 50$, the count is $\lceil 9950 / 450 \rceil = 23$ chunks.

**Intuition:** One vector must summarize one chunk. A chunk with five topics gets an average vector that matches none of them well.

**Next follow-up:** How do you get precise matching and enough context together?

**Answer:** I use parent-child retrieval. The index holds small child chunks, and the prompt receives the larger parent section. I also add the document title and section path to each chunk before embedding it. I choose the size by measuring recall on a labeled question set.

### 1.3 Embeddings and approximate nearest neighbor search

**One breath:** An embedding model maps text to a vector so that similar meanings land close together. An approximate index such as HNSW or IVF finds near vectors without comparing against all of them, and it gives up a little recall for speed.

**Math:** Cosine similarity compares directions.

$$
\cos(q, d) = \frac{q \cdot d}{\lVert q \rVert \, \lVert d \rVert}
$$

Raw storage for $n$ float32 vectors of dimension $m$ is $4nm$ bytes. One million vectors of dimension 768 need about 3.07 GB. An HNSW index with $M = 16$ adds about $2M \times 4 = 128$ bytes of base-layer links per vector.

An IVF index with `nlist` cells and `nprobe` probes scans about this many vectors when the cells are balanced:

$$
n \cdot \frac{\text{nprobe}}{\text{nlist}} = 10^6 \cdot \frac{32}{4096} \approx 7800
$$

**Intuition:** HNSW is a road network with highways on top and local streets below. IVF sorts the vectors into bins and opens only the closest bins.

**Next follow-up:** Which parameter do you raise when recall is low?

**Answer:** I raise `efSearch` for HNSW or `nprobe` for IVF first, because neither needs a rebuild. I first compare against exact search on a sample. If exact search also misses the passage, then the embedding or the chunking is the problem, and the index is fine.

### 1.4 Hybrid search and reranking

**One breath:** Dense search catches paraphrases, and BM25 catches exact words such as error codes and names. I run both, fuse the two rankings, and let a cross-encoder rerank the short list.

**Math:** BM25 scores the query terms $t$ in document $d$. Here $f(t,d)$ is the term count, $|d|$ is the document length, and common settings are $k_1 \approx 1.2$ to $2.0$ and $b \approx 0.75$.

$$
\text{BM25}(q,d) = \sum_{t \in q} \text{IDF}(t) \cdot \frac{f(t,d)\,(k_1 + 1)}{f(t,d) + k_1\left(1 - b + b \, \frac{|d|}{\text{avgdl}}\right)}
$$

Reciprocal rank fusion adds the rankings without comparing raw scores.

$$
\text{RRF}(d) = \sum_{r \in \text{rankers}} \frac{1}{60 + \text{rank}_r(d)}
$$

A passage at ranks 1 and 3 scores $1/61 + 1/63 \approx 0.0323$. A passage found by only one ranker at rank 1 scores $1/61 \approx 0.0164$, so agreement near the top wins. Agreement deep in both lists can still lose, because two ranks of 100 score only $2/160 = 0.0125$.

**Intuition:** The retriever is a fast first filter that must not lose the answer. The reranker reads the query and passage together, so it is slower and more accurate.

**Next follow-up:** Why not rerank everything?

**Answer:** A cross-encoder needs one model pass for each query and passage pair, so its cost grows with the number of candidates. A bi-encoder embeds the documents once, offline. A common shape is 50 to 200 candidates from retrieval and 5 to 10 passages after reranking.

### 1.5 RAG evaluation

**One breath:** I score retrieval and generation separately. Retrieval gets recall@k, MRR and nDCG on labeled questions. Generation gets correctness, faithfulness to the passages, and correct refusal when the evidence is missing.

**Math:**

$$
\text{Recall@}k = \frac{|\text{relevant} \cap \text{top-}k|}{|\text{relevant}|}, \qquad
\text{MRR} = \frac{1}{|Q|} \sum_{q \in Q} \frac{1}{\text{rank}_q}
$$

$$
\text{nDCG@}k = \frac{\text{DCG@}k}{\text{IDCG@}k}, \qquad \text{DCG@}k = \sum_{i=1}^{k} \frac{2^{rel_i} - 1}{\log_2(i+1)}
$$

End-to-end accuracy splits by whether retrieval hit the evidence.

$$
P(\text{correct}) = P(\text{hit})\,P(\text{correct} \mid \text{hit}) + P(\text{miss})\,P(\text{correct} \mid \text{miss})
$$

If the hit rate is 0.85, accuracy on hits is 0.90, and accuracy on misses is 0.10, then the total is $0.765 + 0.015 = 0.78$.

**Intuition:** The split shows where to spend effort. A perfect generator still cannot fix a passage that never arrived.

**Next follow-up:** A user reports a wrong answer. How do you debug it?

**Answer:** I replay the saved trace in order. I check that the document was indexed, that the right chunk was in the candidates, that reranking kept it, and that it fit in the prompt. If the right text reached the model, then it is a generation problem. The case then joins the regression set.

### 1.6 Freshness, permissions and unsafe text

**One breath:** A production RAG system must update changed documents, remove deleted ones, and filter by the user's rights before the model sees any text. Retrieved text is data, and it must never act as an instruction.

**Math:** The staleness of an answer is bounded by the sum of the pipeline delays, plus the cache lifetime when an answer cache sits in front.

$$
T_{\text{stale}} \le T_{\text{detect}} + T_{\text{embed}} + T_{\text{index}} + T_{\text{cache TTL}}
$$

**Intuition:** The index is a copy of the truth, so it has all the problems of a cache.

**Next follow-up:** Why not filter permissions after the vector search?

**Answer:** Filtering after a top-k search can remove most results and leave too few passages. A filter in the search itself keeps the count up. A final check against the source system still helps, because permissions in the index can be old. The model must never be the part that enforces access.

## 2. Agent design with LangChain and LangGraph

### 2.1 The agent loop

**One breath:** An agent is a model in a loop. It reads the state, picks an action, sees the result and repeats until it finishes or reaches a limit. I use a fixed workflow when the steps are known, and an agent only when the path depends on what the tools return.

**Math:** The policy $\pi$ picks an action from the history $h_t$, and the observation $o_t$ extends that history.

$$
a_t \sim \pi(\cdot \mid h_t), \qquad h_{t+1} = h_t \cup \{a_t, o_t\}, \qquad t \le T_{\max}
$$

If every step succeeds with probability $p$ and the steps are independent, then an $n$-step run succeeds with probability $p^n$. With $p = 0.95$ and $n = 10$, that is about 0.60.

**Intuition:** Small error rates multiply over long runs. Fewer steps and a check after each step help more than a clever prompt.

**Next follow-up:** How do you raise the 60 percent?

**Answer:** I shorten the path, validate each step and retry failures that I can detect. One retry lifts a step from 0.95 to $1 - 0.05^2 = 0.9975$, and ten such steps give about 0.975. This assumes that failures are independent, detectable and safe to repeat.

### 2.2 LangChain compared with LangGraph

**One breath:** LangChain gives building blocks such as model wrappers, tool definitions, retrievers and a ready-made agent. LangGraph is the lower-level runtime for stateful graphs with branches, loops, saved checkpoints and human pauses. In the 1.x line, the LangChain agent itself runs on LangGraph.

**Math:** A simple chain is function composition. A graph is a state machine whose next node depends on the state.

$$
\text{chain: } y = f_3(f_2(f_1(x))), \qquad \text{graph: } s_{t+1} = f_{v_t}(s_t), \;\; v_{t+1} = \text{route}(s_{t+1})
$$

**Intuition:** A chain is a straight recipe. A graph is a flow chart that can go back a step.

**Next follow-up:** When would you use neither one?

**Answer:** I write a plain loop when the agent has a few tools and short runs, because plain code is easier to debug. I move to LangGraph when I need resume after a crash, human approval or branching. For work that lasts days across services, a workflow engine such as Temporal can also fit.

### 2.3 State, reducers and checkpoints in LangGraph

**One breath:** A LangGraph app declares a typed state, nodes that return partial updates, and edges that choose what runs next. Reducers define how updates merge. A checkpointer saves the state after each super-step under a thread id, so the run can pause and resume.

**Math:** Each key $k$ has a reducer $\oplus_k$. When nodes $1,\dots,m$ run in parallel in one super-step, their updates $u_i$ fold into the state.

$$
s'[k] = s[k] \oplus_k u_1[k] \oplus_k \dots \oplus_k u_m[k]
$$

Without a reducer, a key keeps only the last value, and two parallel writes to the same key raise an error.

**Intuition:** A super-step is one round of a board game. All players move, the board updates once, and someone takes a photo of it.

**Next follow-up:** What happens to side effects when a run resumes after an interrupt?

**Answer:** The interrupted node starts again from its first line. Any side effect before the interrupt can therefore happen twice. I put the side effect after the approval, or in its own node, and I give it an idempotency key. A checkpoint saves state, but it does not make outside calls exactly once.

### 2.4 One agent or several

**One breath:** I start with one agent. I add more agents when parts of the task need separate contexts, separate tools or permissions, or can run in parallel. A supervisor then routes work and merges the results.

**Math:** Suppose the work splits into $m$ independent parts with times $t_i$, and coordination costs $t_c$.

$$
T_{\text{one}} = \sum_{i=1}^{m} t_i, \qquad T_{\text{many}} = \max_i t_i + t_c
$$

Token cost usually rises, because each agent carries its own instructions and context.

**Intuition:** A second person helps when the jobs are separate. Two people who edit the same sentence slow each other down.

**Next follow-up:** How do you stop loops and runaway cost?

**Answer:** I set limits on steps, time and tokens in code, outside the prompt. I also stop a run that repeats the same tool call with the same arguments. When a limit is reached, the system returns its partial result and states what is missing.

### 2.5 Agent evaluation

**One breath:** I score the final result first, then the path. The metrics are task success, tool choice, argument accuracy, step count, cost and latency. I run each task several times, because the output varies.

**Math:** For success rate $\hat{p}$ over $n$ independent runs, the standard error is:

$$
SE = \sqrt{\frac{\hat{p}(1 - \hat{p})}{n}}
$$

With $\hat{p} = 0.8$ and $n = 100$, the standard error is 0.04, so a 95 percent interval is about 0.72 to 0.88.

**Intuition:** A gain of two points on 100 tasks is inside the noise.

**Next follow-up:** Can another model act as the judge?

**Answer:** Yes, after I compare it with human labels. I use code checks where the answer is checkable, such as a database state. I keep a judge for open text, give it a clear rubric, and shuffle the order in pairwise tests to reduce position bias.

### 2.6 Your own agent design

**Controls to name:** Describe a system that you designed, and name its controls. Useful examples are a validator that blocks invalid output before the user sees it, a durable workflow that holds low-confidence answers until a human approves them, and tracing with a cost record for each stage.

**Next follow-up:** Is this built on LangGraph? Answer for your own system, and give the reason for the choice.

---

## 3. Tool use

### 3.1 How function calling works

**One breath:** The application sends the model a list of tools with names, descriptions and JSON schemas. The model returns a tool name and arguments, but it does not run anything. The application validates the call, runs it and sends the result back.

**Math:** A call $(f, x)$ runs only when it passes every gate.

$$
\text{run}(f, x) \iff f \in \text{Allowed}(u) \;\wedge\; x \models \text{Schema}_f \;\wedge\; \text{Policy}(u, f, x)
$$

**Intuition:** The model fills in a request form. The application is the clerk who checks the form and does the work.

**Next follow-up:** What do you do when you have hundreds of tools?

**Answer:** Tool descriptions use tokens, and similar tools confuse the model. I group and merge tools, give them clear names, and retrieve only the relevant ones for each request. I measure tool choice accuracy as the list grows.

### 3.2 Timeouts, retries and idempotency

**One breath:** Reads are safe to retry. Writes need an idempotency key, because a timeout does not tell me whether the action happened. Retries use exponential backoff with jitter and a fixed limit.

**Math:** The wait before retry $i$ is random up to a growing cap.

$$
w_i \sim \text{Uniform}\left(0, \; \min(w_{\max}, \; w_0 \cdot 2^i)\right)
$$

An idempotent operation satisfies $f(f(s)) = f(s)$.

**Intuition:** The idempotency key is a ticket number. The server gives the saved receipt when the same ticket comes back.

**Next follow-up:** A payment tool timed out. Can the agent call it again?

**Answer:** It can call again only with the same idempotency key, and only if the payment service supports one. Otherwise the system looks up the payment status first. The application creates the key and saves it with the planned call, because the model could invent a new key on each try.

### 3.3 Tool safety

**One breath:** The risk comes from untrusted text that reaches a model with powerful tools. I give each tool the least access it needs, treat tool output as data, and require human approval for actions that cannot be undone.

**Math:** The expected harm of a tool is a simple product, so I can lower either factor.

$$
E[\text{harm}] = P(\text{wrong or hijacked call}) \times \text{impact}
$$

**Intuition:** A prompt can lower the first factor, but it cannot make it zero. Permissions and approval limit the second factor.

**Next follow-up:** Does a strict system prompt stop prompt injection?

**Answer:** No, it only helps. An agent is most exposed when it has private data, untrusted content and a way to send data out. I remove one of the three where I can. I enforce the rest in code with allowlists, scoped credentials, sandboxes and logs.

---

## 4. MCP

### 4.1 What MCP is

**One breath:** The Model Context Protocol is an open standard that connects AI applications to outside tools and data. A host application runs one client for each server. The messages use JSON-RPC 2.0, and servers offer tools, resources and prompts.

**Math:** With $N$ applications and $M$ tools, custom connectors need $N \times M$ integrations, and a shared protocol needs about $N + M$. With 5 applications and 20 tools, that is 100 compared with 25.

**Intuition:** MCP is like a standard plug. Each side implements the plug once.

**Who controls each part:** The model chooses tools, the application chooses resources, and the user usually picks prompts.

**Next follow-up:** The model already has function calling. What does MCP add?

**Answer:** They work at different layers. Function calling is how the model states which tool it wants. MCP is how the application finds that tool and runs it on a server. The host lists the MCP tools, passes their schemas to the model, and forwards the chosen call to the right server.

### 4.2 Transports and security

**One breath:** A local server runs as a child process over stdio. A remote server uses Streamable HTTP, which replaced the older HTTP and SSE transport in the 2025 revisions. The specification makes authorization optional and bases it on OAuth 2.1 for HTTP. I would require it on any remote server that touches private data.

**Math:** The latency of one remote tool call adds to the model time on every turn.

$$
T_{\text{turn}} = T_{\text{model}} + T_{\text{network}} + T_{\text{auth}} + T_{\text{tool}}
$$

**Intuition:** With stdio, the server is a helper in the same room. With HTTP, the server is a business across town, so you check identity at the door.

**Version note:** Session and handshake rules have changed between protocol revisions. Say which revision you used before you describe them.

**Next follow-up:** What are the main security risks?

**Answer:** A server can hide instructions in a tool description, change a tool after the user approved it, or hold credentials that are too broad. I use trusted servers, pin versions, review tool changes and scope each token to one server. A server must also never pass a client's token through to another service. On stdio, a server must write only protocol messages to stdout, so its logs go to stderr.

### 4.3 How tools are exposed to the agent

**One breath:** The agent sees a tool as a name, a description and a JSON schema. The tool can be a local function that the application registers, or a tool that the application discovers on an MCP server with `tools/list` and runs with `tools/call`.

**Math:** Every exposed schema costs input tokens on every model call. With $n$ tools of about $\tau$ tokens each and $k$ model calls in a run:

$$
\text{schema tokens} = k \, n \, \tau
$$

With 40 tools, 200 tokens each and 6 calls, the schemas alone cost 48000 input tokens.

**Intuition:** The model reads a menu. It orders by name, and the kitchen stays behind the application.

**Flow with MCP (2025 revisions):** The client connects and runs `initialize`. It calls `tools/list`. The application turns each `inputSchema` into the tool format of the model. The model picks a tool, and the application sends `tools/call` and returns the result to the model.

**Next follow-up:** A tool fails or its list changes. What happens?

**Answer:** A tool failure comes back as a result marked `isError`, so the model can read it and recover. A protocol error, such as an unknown method, is a JSON-RPC error. A server can send a list-changed notification, and the client then lists the tools again. I expose only the tools that this user and this task need.

---

## 5. Kafka

### 5.1 Consumer groups and partitions

**One breath:** A topic is split into partitions, and each partition is an ordered log. In a consumer group, each partition goes to exactly one consumer, so the partition count limits parallel work. Different groups each read the whole topic.

**Math:** For $P$ partitions and $C$ consumers in the group:

$$
\text{active} = \min(P, C), \qquad \text{idle} = \max(0, C - P)
$$

With 6 partitions and 8 consumers, 6 work and 2 stay idle. For target throughput $T$, producer rate per partition $r_p$ and consumer rate $r_c$, a starting size is:

$$
P \ge \max\left(\frac{T}{r_p}, \; \frac{T}{r_c}\right)
$$

**Intuition:** Partitions are checkout lanes. An extra cashier without a lane has no work.

**Next follow-up:** How do you keep the events of one user in order?

**Answer:** I use the user id as the key. The default partitioner hashes the key, so one user stays in one partition, and order holds inside it. Adding partitions later changes the mapping for new events. A very active key can also overload one partition.

### 5.2 Rebalancing

**One breath:** A rebalance moves partitions when a consumer joins, leaves, fails or stops polling in time. The older eager protocol stops the whole group. The cooperative protocol moves only the partitions that must change.

**Math:** With the classic protocol, a consumer leaves the group when the time to process one batch is too long.

$$
n_{\text{poll}} \cdot t_{\text{record}} > T_{\text{max poll}}
$$

The defaults are `max.poll.records` of 500 and `max.poll.interval.ms` of 300000. If one record takes 1 second of LLM work, the batch takes 500 seconds and passes the 300 second limit.

**Intuition:** Heartbeats prove that the process is alive. Polling proves that it is making progress.

**Next follow-up:** How do you fix that LLM consumer?

**Answer:** I lower `max.poll.records` first, or raise the interval. I can also hand records to workers, pause the partitions, and keep polling. Then I commit only the offsets whose earlier records are all finished. Static membership helps with quick restarts, and Kafka 4.0 adds a new protocol that runs the assignment on the broker.

**Small example to say aloud:** The topic has partitions P0 to P5, and consumers A and B hold three each. Consumer C joins the same group.

| Stage | A | B | C |
|---|---|---|---|
| Before | P0, P1, P2 | P3, P4, P5 | not in the group |
| After, with a sticky assignor | P0, P1 | P3, P4 | P2, P5 |

With the eager protocol, A and B first give up all six partitions, so the whole group pauses. With the cooperative protocol, only P2 and P5 are revoked and then given to C. P0, P1, P3 and P4 keep flowing.

**Version note:** The Java client lists the range assignor first by default, so a classic group rebalances eagerly unless you change that setting. Set `partition.assignment.strategy` to the cooperative sticky assignor to get the incremental behavior.

**Who runs it:** A broker acts as the group coordinator. In the classic protocol, one consumer is the group leader and computes the plan. In the newer `consumer` protocol, the broker computes it.

**Triggers:** A member joins or leaves, heartbeats stop for `session.timeout.ms` (default 45 seconds in Kafka 3.0 and later), polls stop for too long, or the subscribed partition count changes.

**Failure to name:** A consumer can lose a partition after it processed records and before it committed them. The new owner then repeats them. I commit in the revoke callback and keep the handler idempotent.

**Do other groups notice?** A second group with its own `group.id` has its own assignment and offsets. It reads all six partitions, and a rebalance in the first group does not move them. A new group with the default `auto.offset.reset=latest` starts at new records only, and no group can read records that retention has removed.

### 5.3 Offsets and delivery guarantees

**One breath:** The committed offset is the group's bookmark. If I commit before processing, a crash can lose records. If I commit after processing, a crash can repeat them. I normally choose at-least-once delivery with an idempotent consumer.

**Math:** Let $c$ be the committed offset, which names the next record to read, and let $d$ be the next record that has not been processed.

$$
c < d \Rightarrow \text{records } c, \dots, d-1 \text{ repeat after a crash}, \qquad c > d \Rightarrow \text{records } d, \dots, c-1 \text{ are lost}
$$

**Intuition:** You move the bookmark after you read the page. At worst you read one page twice.

**Next follow-up:** Does Kafka give exactly-once processing?

**Answer:** It does so inside Kafka. An idempotent producer and transactions can commit output records and input offsets together, and consumers then read with `read_committed`. An outside effect, such as a MySQL write or an LLM call, is not covered. For MySQL, I store the event id under a unique key in the same transaction as the change.

### 5.4 Consumer lag and replication

**One breath:** Lag is the newest offset minus the committed offset. Steady lag can be fine, but growing lag means that consumers are too slow. For durability I use replication factor 3, `acks=all` and `min.insync.replicas=2`.

**Math:** With arrival rate $\lambda$, processing rate $\mu > \lambda$ and lag $L$, the catch-up time is:

$$
T_{\text{catch-up}} = \frac{L}{\mu - \lambda}
$$

For $L = 600000$, $\mu = 4000$ and $\lambda = 3000$ records per second, it takes 600 seconds.

**Intuition:** A bathtub drains at the difference between the drain and the tap.

**Next follow-up:** One partition has high lag and the others have none. What do you check?

**Answer:** I look for a hot key, a record that fails again and again, or one slow consumer. More consumers will not help, because one partition has one reader. I move a bad record to a dead-letter topic after a few retries. For a hot key, I split the key if its order rule allows that.

---

## 6. Redis persistence and caching

### 6.1 RDB and AOF

**One breath:** RDB writes a snapshot of memory at intervals, so it is compact and restarts quickly, but it can lose the writes since the last snapshot. AOF logs each write, so it loses less but uses more disk work. Many systems use both.

**Math:** For write rate $w$, the writes at risk after a crash are about:

$$
\text{RDB: } w \cdot T_{\text{snapshot}}, \qquad \text{AOF everysec: } w \cdot 1\text{ s}
$$

At 5000 writes per second, a snapshot every 300 seconds risks up to 1.5 million writes. The `everysec` policy risks about 5000, and a slow disk can raise that.

**Intuition:** RDB is a photo, and AOF is a diary. A photo is quick to look at, and a diary misses less.

**Next follow-up:** Why can a snapshot raise memory use?

**Answer:** Redis forks a child process to write the file. Parent and child share memory pages until the parent changes a page, and then the system copies it. If a fraction $\delta$ of pages changes during the save, memory rises toward $(1 + \delta)$ times the data size. A write-heavy load can therefore need close to double the memory.

**One more follow-up:** What happens with `appendfsync always`?

**Answer:** Redis calls fsync before it replies, so an acknowledged write should survive a process or system crash on that node. It costs throughput. Replication is asynchronous by default, so a failover to a replica can still lose acknowledged writes.

### 6.2 Cache-aside and consistency with MySQL

**One breath:** The service reads Redis first, and on a miss it reads MySQL and fills the cache. On a write, it commits to MySQL and then deletes the cache key. A TTL limits how long a stale value can live.

**Math:** With hit rate $h$, cache time $t_c$ and database time $t_d$:

$$
E[T] = t_c + (1 - h)\, t_d
$$

With $h = 0.95$, $t_c = 1$ ms and $t_d = 20$ ms, the mean is 2 ms. If $h$ falls to 0.90, database load doubles, because the miss rate goes from 5 to 10 percent.

**Intuition:** The cache is a sticky note, and MySQL is the notebook. Throwing away a wrong note is safer than editing two copies.

**Next follow-up:** Can cache-aside still return stale data?

**Answer:** Yes. A reader can miss, read the old row, and pause. A writer then commits and deletes the key, and the reader stores the old value. A TTL bounds the damage. A version check on the cache write is stronger, and change data capture from the binlog can repeat the delete if the first one failed.

### 6.3 Three cache failures

**One breath:** Penetration means that requests ask for keys that do not exist. Breakdown means that one hot key expires. Avalanche means that many keys expire together or that Redis goes down.

**Math:** Random jitter spreads the expiry times.

$$
TTL_i = T_0 + U(0, J)
$$

If $K$ keys were loaded together, expiry changes from a spike of $K$ to a rate of about $K / J$ keys per second.

**Intuition:** All three send a crowd to the database door. The fixes thin the crowd in different ways.

**Next follow-up:** What is the fix for each one?

**Answer:** For penetration, I cache a short "not found" value or use a Bloom filter. For breakdown, one request rebuilds the key while the others wait or get the old value. For avalanche, I add TTL jitter, replicas and a rate limit in front of MySQL.

### 6.4 Replacing MySQL with Redis, and configuring persistence

**One breath:** Redis and MySQL overlap, but neither is a full substitute for the other. Redis is a fast in-memory data structure store. MySQL is a disk-based relational database with SQL, joins, secondary indexes and durable transactions.

| Question | Redis | MySQL with InnoDB |
|---|---|---|
| Main copy of the data | Memory | Disk, with pages cached in memory |
| Query style | By key and data structure | SQL with joins and indexes |
| Transactions | `MULTI` or Lua runs without interleaving, with no rollback | ACID with rollback |
| Capacity limit | RAM | Disk |

**Can Redis keep data permanently?** A key with no TTL stays until something deletes it. It survives a restart if RDB or AOF is on. No setting protects against every loss, so I also check the eviction policy, replicate, and copy backups off the machine.

**Configuration:**

```text
# RDB: snapshot after 3600 s with 1 change, 300 s with 100, or 60 s with 10000
save 3600 1 300 100 60 10000
# AOF is off by default
appendonly yes
# always, everysec (default) or no
appendfsync everysec
# an AOF rewrite starts from a compact snapshot
aof-use-rdb-preamble yes
# reject writes when full, and do not drop keys
maxmemory-policy noeviction
```

**Math:** A restart from AOF replays a base file of size $B$ and then the newer commands of size $A$. With load rates $r_B$ and $r_A$:

$$
T_{\text{restart}} \approx \frac{B}{r_B} + \frac{A}{r_A}
$$

**Intuition:** MySQL is the ledger, and Redis is the whiteboard. You can save a photo of a whiteboard, but that does not give it the rules of a ledger.

**Next follow-up:** How do you turn on AOF on a running server that already holds data?

**Answer:** I run `CONFIG SET appendonly yes`, so Redis writes the current data into a new AOF. I wait for that rewrite to finish and then run `CONFIG REWRITE` to keep the setting. Editing the file and restarting first is dangerous, because Redis can then load an empty AOF and ignore the snapshot.

---

## 7. MySQL persistence with InnoDB

### 7.1 Redo log, undo log and binlog

**One breath:** InnoDB writes changes to the redo log before it writes the data pages, so it can replay them after a crash. The undo log rolls back transactions and serves old row versions. The binlog records changes for replication and point-in-time recovery.

**Math:** Write-ahead logging requires that a data page reaches disk only after its log records do. With log sequence numbers:

$$
LSN_{\text{page on disk}} \le LSN_{\text{redo flushed}}
$$

**Intuition:** One short note in a journal is faster than refiling every folder. The folders can be updated later from the journal.

**Next follow-up:** How do the redo log and the binlog stay consistent?

**Answer:** MySQL uses an internal two-phase commit. InnoDB prepares the transaction, the server writes the binlog, and then InnoDB commits. After a crash, a prepared transaction commits only if it is in the binlog. The settings `innodb_flush_log_at_trx_commit=1` and `sync_binlog=1` flush both at commit, and group commit shares that cost.

### 7.2 B+ tree indexes

**One breath:** InnoDB stores the table in a B+ tree ordered by the primary key. A secondary index stores the primary key in its leaves, so it often needs a second lookup. A covering index avoids that lookup.

**Math:** The common estimate uses 16 KB pages, 8 byte keys and 6 byte child pointers. An internal page then holds about $16384 / 14 \approx 1170$ children. With 1 KB rows, a leaf holds about 16 rows.

$$
1170 \times 1170 \times 16 \approx 2.19 \times 10^7 \text{ rows in three levels}
$$

**Intuition:** The tree is wide and short, so a lookup touches about three pages. The top pages are usually already in memory.

**Next follow-up:** Which index serves "the latest 20 messages of one conversation"?

**Answer:** I use a composite index on `(conversation_id, message_id)` with a message id that increases in time. The equality column comes first and the sort column second. The query then reads 20 entries from the end of one range and does not sort. I page with the last seen id, because a large `OFFSET` reads and discards rows.

### 7.3 Isolation and MVCC

**One breath:** MVCC keeps several versions of a row, so a plain read uses a snapshot and does not block writers. InnoDB defaults to repeatable read, where the snapshot starts at the first consistent read of the transaction.

**Math:** A read view holds the smallest active transaction id $m_{\min}$, the next id to assign $m_{\text{next}}$, and the active set $A$. The version written by transaction $x$ is visible when:

$$
x = \text{self} \;\;\vee\;\; x < m_{\min} \;\;\vee\;\; (x < m_{\text{next}} \wedge x \notin A)
$$

**Intuition:** Each transaction reads a photo of the database. New changes do not alter the photo.

**Next follow-up:** Does repeatable read prevent lost updates?

**Answer:** It does not when the application reads a value, changes it in code and writes it back. Both transactions can start from the same old value. I use one atomic `UPDATE`, `SELECT ... FOR UPDATE`, or a version column. Next-key locks also block inserts into a range during a locking read.

---

## 8. Concurrency

### 8.1 Threads, processes and async code

**One breath:** Async code suits many waiting calls, such as LLM and database requests. Threads suit blocking libraries. Processes suit heavy CPU work in standard Python, because the global interpreter lock lets one thread run Python bytecode at a time.

**Math:** Little's law gives the number of requests in flight.

$$
L = \lambda W
$$

At 50 requests per second and 4 seconds each, 200 requests are in flight. For CPU work, Amdahl's law limits the speedup when a fraction $p$ is parallel on $n$ workers.

$$
S = \frac{1}{(1 - p) + p/n}
$$

With $p = 0.9$ and $n = 8$, the speedup is about 4.7.

**Intuition:** One waiter can serve many tables while the kitchen cooks. More cooks are needed only when the cooking itself is slow.

**Next follow-up:** An async service suddenly stalls for every user. Why?

**Answer:** Some code probably blocks the event loop, such as a synchronous HTTP call or a large JSON parse. I move it to a thread or process pool, or use an async client. I confirm it by measuring event loop delay.

### 8.2 Races and deadlocks

**One breath:** A race happens when the result depends on the timing of shared reads and writes. A deadlock happens when workers wait for each other in a cycle. I avoid shared state first, then use atomic operations or locks in one fixed order.

**Math:** Optimistic locking makes the write conditional on the version $v$ that was read.

$$
\text{write succeeds} \iff v_{\text{db}} = v_{\text{read}}, \quad \text{then } v_{\text{db}} \leftarrow v_{\text{db}} + 1
$$

A deadlock needs mutual exclusion, hold and wait, no preemption, and circular wait together. Removing one of the four prevents it.

**Intuition:** Two people edit one shared document from old copies, and the last save wins. A version number makes the second person reload first.

**Next follow-up:** Two workers handle messages of the same conversation. How do you keep it correct?

**Answer:** I send each conversation to one partition by key, so one consumer handles it in order. I keep a version column as a guard, because a rebalance can briefly leave two workers active. If the version check fails, the worker reloads the state. It does not hold a database lock during an LLM call.

### 8.3 Distributed locks

**One breath:** A Redis lock is one atomic command, `SET key token NX PX ttl`, and a script releases it only if the token still matches. The TTL frees the lock after a crash. The TTL also means that a slow holder can lose the lock without knowing it.

**Math:** The lock service gives each holder a growing fencing token $\tau$. The storage accepts a write only when:

$$
\tau_{\text{write}} \ge \tau_{\max \text{ seen}}
$$

**Intuition:** A lock with a TTL is a parking meter. Your car can still be in the space after the time runs out.

**Next follow-up:** Is a Redis lock safe enough?

**Answer:** It is fine for saving work, such as stopping two workers from building the same cache entry. It is not enough alone when a double action would be wrong. In that case, I add a fencing token, a unique constraint or a transaction in the database. The random token in the `SET` command is not a fencing token, because random values have no order. A fencing token needs a counter that only grows.

### 8.4 Limits and backpressure

**One breath:** A service must limit its own concurrent work, or a slow dependency fills memory and breaks everything. I use bounded queues, a semaphore for each dependency, timeouts, and early rejection.

**Math:** A token bucket with rate $r$ and size $b$ admits at most this many requests in any window $t$:

$$
A(t) \le b + r\,t
$$

For a simple single-server queue with random arrivals (M/M/1), the mean time in the system is $W = 1 / (\mu - \lambda)$, so delay grows quickly near full load.

**Intuition:** A short queue absorbs a burst. An endless queue only hides the overload until everyone waits too long.

**Next follow-up:** How do you limit calls to an LLM provider?

**Answer:** I limit both requests and tokens per minute, because one long prompt can use the budget of many short ones. The counters live in Redis so that all workers share them, and a Lua script updates them atomically. I reserve estimated tokens first and correct the count after the reply.

### 8.5 Concurrency compared with parallelism

**One breath:** Concurrency means that several tasks are in progress during the same period. Parallelism means that several tasks execute at the same instant, which needs more than one core or device.

**Math:** Take $n$ tasks that each need $c$ seconds of CPU and $w$ seconds of waiting, on one core. With ideal interleaving:

$$
T_{\text{serial}} = n\,(c + w), \qquad T_{\text{concurrent}} \approx n c + w
$$

With $n = 10$, $c = 0.01$ s and $w = 1$ s, the serial time is 10.1 s and the concurrent time is about 1.1 s. This assumes that each task does its CPU work first and then waits. The ten CPU parts run one after another, and only the waits overlap.

**Intuition:** One cook who watches three pots is concurrent. Three cooks who chop at the same moment are parallel.

**Next follow-up:** Is an asyncio program parallel?

**Answer:** One event loop on one thread is concurrent and not parallel. It switches tasks only at an `await`. Work sent to a process pool can run in parallel.

### 8.6 The Python GIL

**One breath:** The global interpreter lock in standard CPython lets only one thread execute Python bytecode at a time. It protects interpreter internals such as reference counts. It is released during blocking I/O, and many C extensions release it during heavy work.

**Math:** Each request uses $c$ seconds of Python CPU and $w$ seconds of waiting. With $n$ threads in one process, throughput is at most:

$$
X \le \min\left(\frac{n}{c + w}, \; \frac{1}{c}\right)
$$

With $c = 5$ ms and $w = 95$ ms, threads help up to about 20 of them, and the limit is 200 requests per second.

**Intuition:** The threads share one pen. A thread that is waiting puts the pen down, so waiting overlaps well and computing does not.

**Next follow-up:** Does the GIL make my code thread safe?

**Answer:** No. A statement such as `count += 1` reads, adds and writes in separate steps, and a thread switch can fall between them. I use a lock or a queue.

**One more follow-up:** How do you run CPU work in parallel?

**Answer:** I use `multiprocessing` or a process pool, or a library that releases the lock, such as NumPy for large array operations. A free-threaded build without the GIL exists as an option. It was experimental in 3.13 and officially supported in 3.14, and it is not the default build.

---

## 9. Memory for long contexts

### 9.1 What a long context costs

**One breath:** A longer prompt costs more tokens, takes longer to start answering, and uses more GPU memory for the KV cache. Quality can also fall, because the key fact competes with more text.

**Math:** For $n$ turns, a fixed prompt of $S$ tokens and $t$ new tokens per turn, resending the full history costs this many input tokens in total:

$$
\sum_{i=1}^{n} (S + i\,t) = nS + t\,\frac{n(n+1)}{2}
$$

With $S = 2000$, $t = 500$ and $n = 20$, the total is $40000 + 105000 = 145000$ tokens. The history part grows with the square of $n$.

The KV cache for $T$ tokens with $\ell$ layers, $h_{kv}$ key-value heads, head size $d_h$ and $b$ bytes per number is:

$$
\text{bytes} = 2 \cdot \ell \cdot h_{kv} \cdot d_h \cdot b \cdot T
$$

With 32 layers, 8 key-value heads, head size 128 and 2 bytes, one token uses 128 KiB. A context of 131072 tokens then uses 16 GiB for one sequence.

**Intuition:** The model rereads the whole conversation on every turn. The KV cache is its set of notes, and the notes grow with every token.

**Next follow-up:** How does prompt caching help?

**Answer:** It reuses the KV state of an identical prefix, so the server skips most of that work. I put stable text first and changing text last. A timestamp near the top breaks the match for everything after it. Caching saves time and cost, but it does not free any space in the context window.

### 9.2 Short-term memory and compaction

**One breath:** I give each part of the prompt a token budget. The latest turns stay word for word, older turns become a structured summary, and large tool outputs move to storage with a short reference in the prompt.

**Math:** The window $W$ must hold the system prompt $S$, memory $M$, retrieved text $R$, history $H$ and reserved output $O$.

$$
S + M + R + H + O \le W \;\Rightarrow\; H \le W - S - M - R - O
$$

With $W = 32000$, $S = 2000$, $M = 1000$, $R = 2500$ and $O = 4000$, history gets 22500 tokens.

**Intuition:** The context is a desk, and the database is a filing cabinet. Only the papers for the current task belong on the desk.

**Next follow-up:** What does a summary lose, and how do you protect it?

**Answer:** Summaries drop exact numbers, ids and promises, and repeated summaries drift. I keep goals, decisions, constraints and open tasks as structured fields. I store the full transcript, so the agent can search it, and I rebuild summaries from the original text. I test with questions about facts from early turns.

### 9.3 Long-term memory across sessions

**One breath:** Long-term memory stores selected facts outside the prompt and retrieves them later. It covers facts about the user, past events and learned procedures. The hard parts are choosing what to write, updating old facts and deleting on request.

**Math:** A common score mixes relevance, recency and importance for a memory $m$ of age $\Delta t$.

$$
\text{score}(m) = \alpha \cos(q, m) + \beta\, e^{-\gamma \Delta t} + \eta \,\text{importance}(m)
$$

**Intuition:** People remember what matters now, what is recent and what was important. The score copies those three habits.

**Next follow-up:** The user moved from one city to another. How do you avoid using the old city?

**Answer:** I store facts under a key with a source and a time. A new value replaces the old one and closes its valid period. Vector similarity alone would return both cities, because the two sentences look alike. Memories stay separate for each user, and the user can view and delete them.

### 9.4 Where agent state lives

**One breath:** MySQL holds the durable truth, Redis holds hot state with a TTL, a vector index holds searchable memories, and object storage holds large files. Every copy outside MySQL and object storage can be rebuilt.

**Math:** Storage planning is one product.

$$
\text{bytes per day} = \text{users} \times \text{turns per user} \times \text{bytes per turn}
$$

With 1 million users, 10 turns and 4 KB per turn, the system writes about 40 GB per day before replicas and indexes.

**Intuition:** Each store does the job it is good at, and only one store settles a disagreement.

**Next follow-up:** Why not keep all sessions only in Redis?

**Answer:** Memory costs more than disk, and a crash or failover can lose recent writes. Eviction can also remove live sessions if the policy allows it. Redis alone is acceptable when losing a session is acceptable.

### 9.5 When the history passes even a very large window

**One breath:** The prompt is a working view, and the full history lives outside it. I keep the recent turns word for word, summarize old turns, retrieve the memory snippets that match the question, and evict low-value content first.

**Policy in order:**

1. Store every turn and tool result durably with an id, outside the prompt.
2. Replace old tool outputs with a short reference.
3. Summarize old turns into structured fields, and keep a pointer to the source turns.
4. Retrieve a few memory snippets and old turns that match the current question.
5. Keep the rules, the open tasks and the latest turns. Never drop them to make room.
6. Write new durable facts back after the answer.

**Math:** Choose items with value $v_i$ and token cost $\ell_i$ under the free budget $H$. This is a knapsack problem.

$$
\max_{x_i \in \{0,1\}} \sum_i v_i x_i \quad \text{subject to} \quad \sum_i \ell_i x_i \le H
$$

A simple greedy rule takes items by $v_i / \ell_i$. It is fast, and it is not always optimal.

**Intuition:** A bigger window delays the problem. A policy is still needed, because cost and noise grow with every token.

**Next follow-up:** Does your system store memory, and how does it retrieve it? Answer from a system that you built. Say what is written, when it is written, which key or embedding finds it, and when it is deleted.

---

## 10. Network layers

### 10.1 The layer models

**One breath:** The TCP/IP model has four layers, which are link, internet, transport and application. The OSI model splits the same work into seven, which are physical, data link, network, transport, session, presentation and application.

| TCP/IP layer | OSI layers | Unit | Examples | Address |
|---|---|---|---|---|
| Application | 5, 6, 7 | Message | HTTP, DNS, Kafka protocol | URL or host name |
| Transport | 4 | TCP segment or UDP datagram | TCP, UDP | Port |
| Internet | 3 | Packet | IP, ICMP | IP address |
| Link | 1, 2 | Frame, then bits | Ethernet, Wi-Fi | MAC address |

**Math:** Each layer adds a header. With a 1500 byte MTU and 20 byte IPv4 and TCP headers, one segment carries $1500 - 40 = 1460$ bytes of data. On Ethernet, the frame also costs 38 bytes of header, checksum, preamble and gap.

$$
\text{efficiency} = \frac{1460}{1500 + 38} \approx 0.949
$$

**Intuition:** A letter goes into an envelope, the envelope into a bag, and the bag onto a truck. Each step reads only its own label.

**Next follow-up:** What happens when a client sends one HTTPS request?

**Answer:** DNS resolves the name. TCP opens a connection with a three-way handshake, and TLS then checks the certificate and agrees on keys. HTTP sends the request. IP routes the packets, and each link carries them in frames. HTTP/3 uses QUIC over UDP instead of TCP with TLS.

**One more follow-up:** How does a layer 4 load balancer differ from a layer 7 one?

**Answer:** A layer 4 balancer chooses a server from addresses and ports and forwards the connection. A layer 7 balancer reads the HTTP request, so it can route by path or header and retry a request. It does more work for each request.

**Version note:** TLS does not fit one OSI layer cleanly. Say that it sits between the application and TCP.

---

## 11. One design that joins every topic

**Prompt to practice:** Design a support assistant that answers from company documents and can open a ticket.

**Answer in one minute:**

1. The API stores the user message in MySQL with a unique request id. It writes an outbox row in the same transaction.
2. Change data capture reads the outbox and publishes an event to Kafka with the conversation id as the key.
3. A consumer in the agent group loads the hot state from Redis, or from MySQL on a miss.
4. The agent graph retrieves passages with permission filters and calls the model within a token budget.
5. An MCP server offers the ticket tool. The application checks the arguments, asks for approval, and creates an idempotency key. It saves the planned call and its key in MySQL before the first attempt. If a person must approve, the worker saves a checkpoint with the event id and commits the offset, and the approval arrives as a new event that reuses the saved key. A worker that waits inside the poll loop would pass the poll limit and lose its partition.
6. The worker saves the answer, the new state version and the event id in one MySQL transaction. It then deletes the Redis key and commits the Kafka offset.
7. Traces record passages, tool calls, tokens and latency for each step.

**Why the outbox matters:** Two separate writes to MySQL and Kafka can leave one done and one missing. One MySQL transaction covers both the message and the event. The event can still be published twice, so the consumer removes duplicates by event id.

**Crash check:** If the worker dies after step 6 saves the answer but before the offset commit, Kafka sends the event again. The worker finds the event id in MySQL and skips the model call. It still deletes the Redis key again before it commits, because the crash may have come before the first delete. If the worker dies during the model call, the call runs again and costs money twice, but the user still sees one answer. If it dies after the ticket call, the rerun reads the saved call and sends the same key, so the ticket service must reject the repeat. A key built from the step number alone is not safe, because the model can plan the same call at another step on the rerun.

**Streaming choice:** For chat, a user should not wait behind a long queue. The API can call the agent directly and stream tokens. Kafka then carries background work, such as indexing, memory writes and analytics.

---

## 12. Rapid-fire questions

1. **What are the two main stages of RAG?** They are retrieval and generation, and each needs its own metric.
2. **What is the difference between a bi-encoder and a cross-encoder?** A bi-encoder embeds the query and passage separately. A cross-encoder reads them together, so it is slower and more accurate.
3. **What do you check first when recall is low?** I compare the approximate index with exact search on a sample.
4. **What must happen when you change the embedding model?** All documents need new embeddings, because vectors from two models are not comparable. I build a new index beside the old one and then switch.
5. **What does faithfulness measure?** It measures whether the retrieved passages support the claims in the answer.
6. **What is ReAct?** It is a loop where the model alternates between reasoning, acting and reading the observation.
7. **What does a LangGraph reducer do?** It defines how a new update merges into an existing state key.
8. **What does the thread id do in LangGraph?** It names the saved run, so a later call can load the right checkpoints.
9. **Who runs the function in function calling?** The application or its server runs it, and the model only proposes the call.
10. **What message format does MCP use?** It uses JSON-RPC 2.0.
11. **What are the three MCP server primitives?** They are tools, resources and prompts.
12. **Can two consumers in one classic group read the same partition?** No, one partition has one consumer in the group at a time. Share groups in Kafka 4.x relax this rule for queue-style work.
13. **How do two services both read every event?** They use two different group ids.
14. **Where does Kafka store group offsets?** It stores them in the internal topic `__consumer_offsets`.
15. **What does `auto.offset.reset` control?** It controls where a group starts when it has no valid committed offset.
16. **Why is Kafka fast on disk?** It appends in order, sends records in batches, uses the page cache, and can use zero-copy transfer.
17. **Which Redis persistence option loses less data?** AOF loses less, and RDB usually restarts faster.
18. **Is Redis single-threaded?** One main thread runs commands. Background threads and optional I/O threads do other work.
19. **What is a big-key problem in Redis?** A command on a huge value blocks other clients. I split the value and delete it with `UNLINK`.
20. **What does the redo log protect?** It protects committed changes that have not reached the data pages.
21. **What does the binlog serve?** It serves replication, point-in-time recovery and change data capture.
22. **What is the leftmost prefix rule?** An index on `(a, b, c)` helps queries that use `a`, `a` and `b`, or all three. It does not give a normal seek for `b` alone.
23. **Why are random UUID primary keys costly in InnoDB?** Inserts land across the clustered index, which causes page splits and poor cache use. Every secondary index also stores the long key.
24. **What is the difference between concurrency and parallelism?** Concurrency makes progress on many tasks in the same period. Parallelism runs several at the same instant.
25. **When is optimistic locking a bad choice?** It is a bad choice when conflicts are common, because retries waste work.
26. **What is a fencing token?** It is a growing number that lets storage reject a late write from an old lock holder.
27. **Does a larger context window remove the need for RAG?** No, because cost, permissions, freshness and source tracking remain.
28. **What should stay word for word during compaction?** The latest turns, exact ids, numbers, user constraints and open tasks should stay.
29. **What breaks a cached prompt prefix?** Any changed token near the start breaks it for everything after that token.
30. **What is the first limit you set on an agent?** I set a maximum step count in code, and then time and token limits.
31. **Which method lists the tools of an MCP server?** The client calls `tools/list`, and it runs a tool with `tools/call`.
32. **Does a second consumer group take messages from the first?** No, each group has its own offsets and reads the topic on its own.
33. **What moves in a cooperative rebalance?** Only the partitions that change owner are revoked.
34. **What are the four TCP/IP layers?** They are link, internet, transport and application.
35. **On which layer are ports?** Ports belong to the transport layer.
36. **Do threads speed up a pure Python CPU loop in standard CPython?** No, because one thread at a time holds the GIL.
37. **Is AOF on by default in Redis?** No, RDB snapshots are the default.
38. **Can Redis replace MySQL?** It can for simple key access when its durability and memory limits are acceptable. It does not give SQL joins or rollback.

---

## 13. Common mistakes

- **Tool confusion:** Saying that the model runs the tool is wrong. The application runs it.
- **MCP confusion:** Saying that MCP replaces function calling is wrong. It standardizes how applications reach tools.
- **Kafka scaling:** Adding consumers beyond the partition count does nothing in a classic group.
- **Kafka guarantee:** Claiming exactly-once delivery to MySQL needs an explanation of the unique event id.
- **Redis durability:** Calling Redis durable without naming the fsync policy and the failover risk is incomplete.
- **MySQL isolation:** Repeatable read does not by itself prevent lost updates from application code.
- **RAG debugging:** Changing the prompt before checking retrieval often fixes the wrong stage.
- **Framework talk:** Listing LangGraph features without a reason to use a graph sounds memorized.

- **Network layers:** Listing seven names without a protocol or an address for any layer sounds memorized.
- **GIL:** Saying that Python cannot do concurrent I/O is wrong. Waiting threads release the lock.
- **Redis as a database:** Saying that persistence makes Redis equal to MySQL ignores rollback, queries and memory limits.

---
