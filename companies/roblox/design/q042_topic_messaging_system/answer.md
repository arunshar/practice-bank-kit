# q042: Topic messaging system in the style of ROS, answer

**Short answer:** Separate discovery from data. A small replicated registry tells each publisher which subscribers match it, and messages then travel directly between nodes. Each publisher keeps a short history ring per topic, with one cursor for each subscriber. A quality of service (QoS) profile on each topic chooses between fresh data and complete data. Readers on the same machine use shared memory. To grow past one group of machines, join many small domains through gateways that forward only approved topics.

The source is a one-line summary, so every number and policy here is a stated choice. Agree on them with the interviewer first.

**Time plan for 60 minutes:** Spend 8 minutes on questions, 5 on numbers, 7 on the API and data model, 12 on the architecture, 20 on deep dives and 8 on failures and trade-offs.

## **Clarify:**

| Question | Default I would state | Why it matters |
|---|---|---|
| Does this run on one machine, one network or the cloud? | About 100 nodes on 10 machines, and later many such groups | It decides between direct links and a broker. |
| Is new data worth more than complete data? | It depends on the topic | A camera reader wants the newest image. A command reader wants every command. |
| Must messages survive a publisher crash? | No, except for recorded topics | A yes puts a durable log in the path. |
| What order is needed? | Order per publisher and topic | One order for all publishers needs a sequencer. |
| Do late subscribers need old messages? | Only the last few, and only on some topics | It decides how much history a publisher keeps. |
| How large are the messages? | From 1 KB to a few megabytes | Large images need a different path from small state messages. |
| What latency is needed? | p99 below 5 ms for small messages inside a domain | It rules out disk writes on the live path. |

**Functional scope:** Nodes create typed topics, publish, subscribe, choose a QoS profile, and see who is connected.

**Out of scope:** I leave out request and reply calls, long-running actions and stream processing.

**What I take from ROS:** ROS 1 used a central master for name lookup, and nodes then connected directly to each other. ROS 2 replaced the master with discovery between peers, by default through the DDS standard, and it added QoS profiles. I keep the direct links and the QoS profiles. I use a replicated registry for lookup, for the reason shown in the next section.

## **Scale:**

These inputs are assumptions for one domain.

| Quantity | Arithmetic | Result |
|---|---|---|
| Small messages published | 480 topics x 50/s | 24,000 per second, 24 MB/s |
| Small messages delivered | 24,000 x 4 subscribers | 96,000 per second, 96 MB/s |
| Large messages published | 20 topics x 30/s x 2 MB | 600 per second, 1.2 GB/s |
| Large messages delivered | 1.2 GB/s x 3 subscribers | 3.6 GB/s |
| Large traffic if every reader is remote | 3.6 GB/s x 8 | 28.8 Gb/s |
| Large traffic if 2 of 3 readers share the publisher's machine | 1.2 GB/s x 8 | 9.6 Gb/s, or about 1 Gb/s per machine |
| Endpoints | 500 publishers + 480 x 4 + 20 x 3 subscribers | 2,480 |
| Records held if every node learns every endpoint | 100 nodes x 2,480 | 248,000 |
| The same rule with 10,000 nodes | 10,000 x 248,000 | about 2.5 billion |

The table leads to four decisions.

- **Images set the bandwidth:** Small topics add about 3% to the delivered bytes. The large topics need shared memory and careful placement of nodes.
- **A central broker is a poor fit for images:** It would take in 1.2 GB/s and send out 3.6 GB/s for a single domain. It would also add one more network hop.
- **Discovery must not be all-to-all:** If each node has a fixed number of endpoints, the total grows with the square of the node count. A registry sends each node only its own matches.
- **Domains must stay small:** Growth should add more domains and keep each one near its tested size.

## **API:**

```text
node = create_node(name, domain, credentials)

pub = node.create_publisher(topic, Type, qos)      -> Publisher
pub.publish(msg)         -> seq | TIMEOUT          (TIMEOUT only with KEEP_ALL)
pub.borrow() -> buffer,  pub.publish_borrowed(buffer)       shared memory path

sub = node.create_subscription(topic, Type, qos, handler, ack_mode)
handler(msg, info)       info = writer_id, seq, source_time, lost_before
sub.close()

events: on_matched, on_incompatible_qos, on_deadline_missed,
        on_writer_lost, on_messages_lost
```

The QoS profile has these fields:

| Field | Values | Meaning |
|---|---|---|
| `reliability` | `BEST_EFFORT`, `RELIABLE` | It says whether the publisher resends missing messages. |
| `history` | `KEEP_LAST(depth)`, `KEEP_ALL(limit)` | It says what happens when a reader falls behind. |
| `durability` | `VOLATILE`, `TRANSIENT_LOCAL` | It says whether a late reader receives the stored history. |
| `deadline` | A period | It raises an event if no message arrives within the period. |
| `lifespan` | A period | It drops a message that is older than the period. |
| `liveliness` | A lease time | It says how soon a silent publisher counts as lost. |

**Registry calls (used by the library, hidden from the user):**

```text
Register(domain, endpoint, lease)     -> revision
Watch(domain, node_id, from_revision) -> stream of MATCH and UNMATCH events
RenewLease(node_id, incarnation)      -> OK | EXPIRED
```

**QoS matching rule:** The publisher offers a level and the subscriber requests one. They match only if the offer is at least as strong as the request. A `BEST_EFFORT` publisher and a `RELIABLE` subscriber do not match. Both sides then get an `on_incompatible_qos` event, because a silent mismatch is very hard to debug.

## **Data model:**

**Endpoint record in the registry:**

```text
key:   (domain, topic, endpoint_id)
value: node_id, incarnation, PUB|SUB, type_name, type_hash, qos,
       host_id, addresses[], lease_expiry
```

- `incarnation` is a new random number for each process start. It separates a restarted node from its old copy.
- `host_id` tells the publisher whether shared memory is possible.

**Message header (about 60 bytes on the wire):**

```text
topic_id | writer_id (node, incarnation, endpoint) | seq | source_time
type_hash | payload_length | checksum
```

**State at the publisher, for each topic:** It holds a ring with the last `depth` messages, the next sequence number, and one cursor plus one lost count per subscriber.

**State at the subscriber, for each publisher:** It holds the highest sequence number received and a bounded queue in front of the handler.

**Topic names:** Names form a path, such as `/robot_17/front/image`. The path gives a natural prefix for access rules and gateway rules.

## **Architecture:**

```text
                 +-------------------------------+
                 | Registry (3 nodes, Raft)      |   control path only
                 | endpoints, leases, types, ACL |
                 +---^-----------------------^---+
           register, |                       | register,
           matches   |                       | matches
 Machine A           |                       |            Machine B
 +-------------------+-------+       +-------+------------------+
 | camera node               |       | planner node             |
 |  publisher + history ring |=======> subscriber queue         |
 |        |                  | direct|  -> handler              |
 |        v                  |  link +--------------------------+
 |  shared memory pool       |
 |     |            |        |
 |     v            v        |
 |  detector     recorder ------> local disk
 |                           |
 |  gateway (approved topics) ------> regional cloud log and other domains
 +---------------------------+
```

**Startup path:**

1. A node opens a watch and registers its endpoints with a lease.
2. The registry checks the access rules, the message type and the QoS match.
3. It sends a `MATCH` event to both nodes with the other side's address.
4. The subscriber opens a direct link to the publisher and states the sequence number where it wants to start.

**Path of one message:**

1. The publisher assigns the next sequence number and writes the message into its ring.
2. A sender for each subscriber reads from its cursor. A small message goes over the network link. A local large message goes as a pointer into shared memory.
3. The subscriber drops any sequence number that it has already seen, and puts the message in its queue.
4. A handler thread takes the message and runs the user's code.
5. For a reliable topic, the subscriber acknowledges the highest number received. The publisher moves the cursor forward.

The registry is not on this path. A registry outage stops new matches, but existing links keep working.

**Core of the publisher (Python sketch):**

```python
import threading

class Writer:
    """History ring for one publisher, with one cursor per matched reader."""
    def __init__(self, depth, keep_all=False):
        self.depth, self.keep_all = depth, keep_all
        self.ring = [None] * depth
        self.next_seq = 0                 # sequence of the next publish
        self.cursor = {}                  # reader id -> next sequence it needs
        self.lost = {}                    # reader id -> messages skipped
        self.cond = threading.Condition()

    def _oldest(self):
        return max(0, self.next_seq - self.depth)

    def match(self, reader, transient_local=False, resume_from=None):
        with self.cond:                   # history and live data share one ring
            start = self._oldest() if transient_local else self.next_seq
            if resume_from is not None:   # a reconnect: peek() counts any gap
                start = min(resume_from, self.next_seq)
            self.cursor[reader], self.lost[reader] = start, 0

    def unmatch(self, reader):
        with self.cond:
            self.cursor.pop(reader, None)
            self.cond.notify_all()        # a blocked publisher may continue

    def publish(self, msg, max_block=0.1):
        with self.cond:
            if self.keep_all:             # the slot must be free for every reader
                free = lambda: all(self.next_seq - c < self.depth
                                   for c in self.cursor.values())
                if not self.cond.wait_for(free, max_block):
                    return None           # TIMEOUT: nothing was published
            seq = self.next_seq
            self.ring[seq % self.depth] = msg
            self.next_seq += 1
            self.cond.notify_all()
            return seq

    def peek(self, reader):               # called by that reader's sender
        with self.cond:
            if reader not in self.cursor: # unmatched while its sender was busy
                return None
            seq = self.cursor[reader]
            if seq < self._oldest():      # KEEP_LAST: the reader fell behind
                self.lost[reader] += self._oldest() - seq
                seq = self.cursor[reader] = self._oldest()
            if seq == self.next_seq:
                return None
            return seq, self.ring[seq % self.depth]

    def ack(self, reader, seq):           # the reader now holds all up to seq
        with self.cond:
            if reader in self.cursor:
                self.cursor[reader] = max(self.cursor[reader], seq + 1)
                self.cond.notify_all()
```

The sketch sends one message at a time to each reader. A real sender keeps a second "sent up to" position, so that many messages can be in flight before the first acknowledgment. A best effort sender moves the cursor as soon as it sends. The memory cost is one ring per topic, and an extra reader adds only a cursor.

## **Deep dives:**

**1. Delivery guarantees**

State the promise together with its limit.

| Profile | Promise | Typical use |
|---|---|---|
| `BEST_EFFORT` + `KEEP_LAST(1 to 5)` | Each message arrives at most once, and gaps are normal | Camera images, laser scans |
| `RELIABLE` + `KEEP_LAST(depth)` | Missing messages are resent while they are still in the ring | Robot pose, status |
| `RELIABLE` + `KEEP_ALL(limit)` | A connected reader gets every accepted message, and the publisher may have to wait | Commands, events |
| `RELIABLE` + `TRANSIENT_LOCAL` | A late reader also gets the stored history | Maps, settings |

- **Reliable does not mean complete:** A topic at 50 messages per second with a depth of 10 holds 10 / 50 = 0.2 seconds of history. A reader that stalls for longer than 200 ms loses messages even on a reliable topic. The `lost_before` field makes that loss visible.
- **Meaning of an acknowledgment:** By default, it means that the subscriber's library has the message in its queue. A crash of the subscriber can then lose it. With `ack_mode = AFTER_HANDLER`, the acknowledgment waits for the handler. The publisher also keeps that reader's cursor for 30 seconds after a disconnect, under its node name and topic. A reader that restarts in time receives the unfinished message again if the ring still holds it. With `KEEP_ALL`, the kept cursor can make the publisher wait and time out during those seconds.
- **Exactly once:** The library removes repeats by `(writer_id, seq)`. That check covers a single run of the subscriber. If a handler moves an arm and then crashes, the library cannot know whether the arm moved. Commands therefore carry an id, and the receiver ignores an id that it has already applied.
- **Publisher crash:** Messages that exist only in its ring are lost. Topics that cannot accept this must go through a durable log.

**2. Discovery and node failure**

- Each node renews its lease every second, and the lease lasts 5 seconds. An expired lease removes the endpoints and sends `UNMATCH` events.
- Nodes also exchange heartbeats on their direct links. A link that is still healthy stays open even if the registry is unreachable. This rule prevents a registry outage from stopping every robot.
- After a registry failover, a node resumes its watch from its last revision. If that revision is too old, it asks for a full list and compares it with its own state.
- A restarted publisher has a new `incarnation`, so its sequence numbers start again without confusion. Subscribers discard late packets from the old one.
- When the whole registry restarts, all nodes could register again at once. Random waits and batches spread that load.

**3. Late subscribers without a gap or a repeat**

A simple design sends the stored history first and then joins the live stream. A message published between the two steps can be lost or sent twice. In this design, history and live messages sit in the same ring. The new reader's cursor starts at the oldest stored message and moves forward, so there is no moment of change between two sources.

**4. Transport choice**

- **Same machine:** The publisher borrows a buffer from a shared memory pool, writes the image once, and sends only a small pointer to each local reader. A reference count returns the buffer to the pool. With a depth of 5 and 3 readers that each hold one image, a topic needs 5 + 3 + 1 = 9 buffers, or 18 MB. The extra buffer is the one that the publisher is filling.
- **Crashed local reader:** It would hold its buffer forever. The publisher tracks who holds each buffer and takes it back only after the operating system confirms that the process has ended.
- **Reliable data between machines:** I use one TCP connection per pair of nodes for small topics, and separate connections for large topics. A 2 MB image must not hold back a stop command in the same stream. On reconnect, the reader sends its next expected sequence number, and the sender continues from the ring.
- **Best effort data between machines:** UDP suits small messages where the next value replaces a lost one.
- **Large images over UDP are risky:** A 2 MB image needs about 1,429 packets of 1,400 bytes. If 0.1% of packets are lost independently, the chance that a whole image arrives is 0.999^1429, or about 24%. I would send images over TCP and skip whole images at the sender when the reader is behind. Compression on the publisher's machine also helps.

**5. Slow subscribers**

- Each reader has its own cursor and its own sender, so readers do not delay each other.
- With `KEEP_LAST`, a slow reader jumps forward and its lost count rises. The publisher never waits.
- With `KEEP_ALL`, the publisher waits for a limited time and then gets `TIMEOUT`. This is backpressure, and the user must ask for it on purpose.
- A `KEEP_ALL` reader that is alive but stuck would block the topic forever. After a set time, the system disconnects it, raises an alert and lets the publisher continue.
- Inside a node, commands and images use different handler threads. A slow image handler then cannot delay a stop command.

**6. Order and time**

- One publisher and one topic give one sequence, so each reader sees increasing numbers. A gap is possible, but a step back is not.
- Two publishers have no shared order. A reader that joins a camera and a laser matches messages by `source_time` within a small tolerance.
- This matching needs synchronized clocks between the machines, for example through the Precision Time Protocol. The `lifespan` check needs them too. The `deadline` check uses only the reader's local clock.
- If a topic needs one order for all publishers, I send it through one sequencer node. That adds a hop and a single point to fail over.

**7. Types and versions**

- The registry stores each type definition under its hash. The same hash always matches.
- A new version may add optional fields with defaults. The registry checks that rule and lets old and new nodes match.
- A change that breaks the rule needs a new type name or a new topic. A bridge node can publish both during the move.

**8. Scaling past one domain**

- **More nodes:** Split them into domains of tested size. Names, discovery traffic and failures stay inside a domain.
- **More machines per topic:** Suppose one 1 KB topic at 50 messages per second gains 2,000 remote subscribers. The publisher would send 2,000 x 50 KB/s = 100 MB/s, or 0.8 Gb/s. A relay layer fixes this. With 45 relays of up to 45 readers each, every sender carries at most 45 x 50 KB/s = 2.25 MB/s. The cost is one more hop.
- **Many domains:** A gateway in each domain forwards only approved topics, at a reduced rate. Suppose it sends 20 topics at 10 messages per second with 1 KB each, which is 200 KB/s. One thousand domains then send 200 MB/s and 200,000 messages per second to the cloud.
- **Cloud side:** The gateways write to a partitioned, replicated log such as Kafka, with the domain id as the key. That is 200 MB/s x 86,400 s = 17.3 TB per day. Seven days with three copies is about 363 TB.
- **Broken uplink:** The gateway stores important topics on disk with a size limit and sends them later. It drops old status messages first.
- **Loops between domains:** Each forwarded message carries its home domain, and a gateway never sends a message back there. A hop limit protects against longer loops.

## **Trade-offs:**

| Choice | Alternative | Reason and cost |
|---|---|---|
| Direct links between nodes | Central broker | Direct links save a hop and avoid moving 3.6 GB/s through one place. They cost more connections and give no durable storage. |
| Replicated registry | Discovery between peers by multicast | The registry sends only useful matches and works where multicast is blocked. It is one more service to run. |
| QoS per endpoint | One guarantee for all topics | Images and commands need opposite rules. Users can choose badly, so I ship four named profiles. |
| One ring with cursors | One queue per reader | The message is stored once. A single lock per topic limits the publish rate, and 50 per second is far below that limit. |
| Drop old messages by default | Block the publisher | A control loop must keep running. The loss must be counted and shown. |
| TCP with resume | A custom reliable protocol over UDP | TCP is simpler to operate. A lost packet delays everything behind it on that connection. |
| Small domains and gateways | One large flat network | Failures stay local. Data across domains arrives later and needs an approved list. |

**When a broker is the better choice:** I would use a broker or a log when messages are small, when readers come and go, or when replay matters more than a few milliseconds. A cloud backend for game servers fits that description. If the interviewer means that version, I would keep the same API and QoS ideas and place partitioned brokers in the data path.

## **Failure modes and monitoring:**

| Failure | Effect | Response |
|---|---|---|
| Registry loses its leader | New matches wait for a few seconds | Raft elects a new leader. Existing links continue. |
| Registry is fully down | No node can join | Nodes keep their known peers and retry with random waits. |
| Publisher crashes | Its topics go silent | Readers get `on_writer_lost` after the lease. A standby publisher can take over. |
| Subscriber crashes | Its cursor stops | The direct link closes and the publisher removes the cursor. It keeps the cursor for 30 seconds first if the reader uses `AFTER_HANDLER`. |
| Network splits | Readers on the other side lose data | `deadline` events fire, and the robot moves to a safe state. |
| QoS or type mismatch | The nodes never connect | Both sides raise an event, and a graph tool lists the pair. |
| Shared memory pool is empty | The publisher cannot borrow a buffer | Skip the oldest unread image, count it and alert. |
| One node publishes far too fast | It fills the network | The library enforces a rate limit from the registry. |
| Old and new publisher both run | Readers see two writers | Give the topic an owner with an increasing number, and let readers ignore the lower one. |

**Safety rule:** Silence must be treated as a failure. A motor controller that receives no command within its deadline stops the motor by itself. It never waits for the registry or the cloud to say so.

**Metrics for each topic and reader:** Track publish rate, bytes, delivery latency at p50 and p99, lost count, resend rate, queue depth, deadline misses and blocked publish time.

**Metrics for the registry:** Track lease expiries, watch delay, match time and the number of incompatible pairs.

**Alerts that page someone:** A deadline miss on a safety topic, any loss on a `KEEP_ALL` topic, and a registry without a majority should each page the on-call engineer.

**A probe:** A test node on each machine publishes numbered messages, and probes on the other machines measure latency, gaps and repeats.

**Tests I would run:** I would stop a reader for longer than the ring covers and check the lost count. I would restart a publisher during traffic, cut the network between two machines, and stop the whole registry for 10 minutes. I would also add 1% packet loss and check each profile's promise.

**Security:** Each node has a certificate, and links between machines use mutual TLS. The registry checks which topics a node may publish or read. Publishers check the reader's certificate and a signed permission as well, because the data does not pass through the registry.

## **Follow-ups:**

1. **Finding each other:** The registry matches endpoints and sends addresses. When it is down, current links work and new nodes wait.
2. **Broker or direct:** I choose direct links inside a domain because of the image traffic and latency. I choose a log between domains because replay and storage matter there.
3. **One slow reader:** Its cursor jumps forward and it loses old messages. Other readers and the publisher notice nothing, unless the topic uses `KEEP_ALL`.
4. **Weaker offer than request:** The pair does not match, and both sides get an event. Connecting anyway would break the promise that the reader asked for.
5. **Late reader:** `TRANSIENT_LOCAL` starts its cursor at the oldest message in the ring. A publisher that has died has no ring, so a map that must outlive its publisher needs a storage node.
6. **Two publishers:** Each one has its own order. A sequencer gives one order for all, at the price of an extra hop.
7. **A 2 MB image for three local readers:** It is written once in shared memory, and three small pointers are sent. A design with sockets would send 6 MB for each image.
8. **Exactly once:** The system offers no repeats within one run of the subscriber. Effects outside the system need a command id and an idempotent receiver.
9. **Publisher restart:** The new incarnation number changes the `writer_id`. Readers start a new sequence and drop packets from the old one.
10. **Type change:** Optional fields can be added safely. Any other change needs a new type name and a bridge during the move.
11. **2,000 readers on one topic:** Add a relay layer with about 45 readers for each relay. Each relay keeps its own ring, so a slow reader affects only its own cursor.
12. **1,000 groups:** Give each group its own domain and gateway, and forward approved topics to a partitioned cloud log. Commands from the cloud carry an id and a short lifespan, so an old command does not run after a reconnect.
13. **Record and replay:** The recorder is a normal subscriber that appends to files with an index by time. Replay publishes the messages with their old timestamps and a simulated clock. The recorder uses `KEEP_LAST` with a large queue of its own, and it reports its losses. It cannot block a publisher that also uses `KEEP_LAST`. On a `KEEP_ALL` topic the publisher can still wait for the recorder, so the system disconnects a stuck recorder after a set time.
14. **Normal broker:** I choose it for small messages, many short-lived clients and long replay. The trade-offs section gives the full reason.

## **What a strong answer shows at each level:**

The report has no level tag, so these bars are my own judgment.

- **IC3:** The candidate explains topics, publishers and subscribers with a clear API. They give a working fan-out path and know the difference between best effort and reliable delivery. They bound every queue when asked about slow readers.
- **IC4:** The candidate asks where the system runs before drawing anything. They separate discovery from data, give each topic its own guarantee, and handle late readers, restarts and slow readers. They use arithmetic to defend direct links or a broker.
- **IC5 and above:** The candidate finds the hard points alone. These include the limit of "reliable" with a short history, the growth of all-to-all discovery, and a registry outage that must not stop live traffic. They plan domains, gateways, type changes and safe behavior on silence, and they say when a broker is the better design.

**Common mistakes:**

- The candidate draws Kafka at once and never asks what "in the style of ROS" means.
- The candidate promises exactly-once delivery without a limit.
- The candidate uses one guarantee for images and commands.
- The candidate puts the registry in the path of every message.
- The candidate uses unbounded queues, or lets one slow reader block everyone without saying so.
