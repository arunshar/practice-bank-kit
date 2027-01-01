# t022: Solution

**Clarifying questions:**

- Is this one process with many threads, or many processes on one machine? I assume one process.
- Must all members see the same order? I promise one order for each channel and none across channels.
- May a slow reader delay a sender? I say no, and I ask which loss rule fits the product.
- Does the sender get its own message, and does a late joiner see old ones? I assume yes for the first and no for the second by default.
- Do clients pull messages, or does the system call them back? I assume pull with a blocking `receive`.
- How many members does the largest channel have? The answer decides whether copying a reference to every member is acceptable.

**Brute force:** Put every field behind one global lock and let readers poll. A send to $m$ members does $O(m)$ work, and this version is correct. However, unrelated channels then wait for each other, and polling readers waste processor time. If $S$ sends of cost $m$ arrive together, the last one waits $O(S m)$ even when all of them go to different channels.

**Optimal approach:** Give each piece of shared state its own lock, and give each client its own inbox.

- **Channel lock:** It guards the member set, the last number and the recent messages of one channel.
- **Inbox lock:** It guards one queue. A condition variable on it lets `receive` sleep until a message or a close arrives.
- **Client state lock:** It guards the list of joined channels and the closed flag of one client.
- **Registry lock:** It guards the maps from names to clients and channels, and it is held only for short lookups.

The key insight is that numbering and delivery must happen in one hold of the channel lock. Suppose that a thread takes number 5, releases the lock and then delivers. Another thread can take number 6 and deliver first, and then some members see 6 before 5. With a single hold, every inbox gets the messages in number order.

The same idea handles a join. The channel copies its history and adds the member in one hold, so each message is either in the history or live, and never both or neither.

Holding the channel lock during delivery is acceptable because an offer to an inbox never waits for a reader. It takes a short lock, applies the full-inbox rule and returns.

**Why it is optimal:** In a design with one queue per member, a send must add an entry to each of the $m$ queues, so $\Omega(m)$ work per send is needed and the code does $O(m)$. That bound holds only for this design. A shared log for each channel with one read position per member makes the append $O(1)$, and follow-up 4 compares the two. For ordering, some step must decide which of two concurrent sends comes first. The channel lock is that step, and it covers one channel only.

**Complexity:** Let $m$ be the members of the channel, $h$ the history size and $k$ the channels that a client has joined.

| Call | Time without waiting for locks |
|---|---|
| `connect` | $O(1)$ |
| `join` | $O(1 + h)$ |
| `leave`, `receive` | $O(1)$ |
| `send` | $O(m)$ |
| `disconnect` | $O(k)$ |
| `members` | $O(m \log m)$ |

These are average costs because the code uses hash tables. A send that disconnects slow clients also pays the cost of each disconnect. A message is stored once and each inbox holds a reference to it. Memory is $O(\text{waiting references} + C h)$ for $C$ channels, plus the memberships and the texts. Without a capacity, the number of waiting references has no limit.

**Variants:**

- **Slow clients:** The offer checks the capacity before it adds a message. Dropping the oldest suits live chat, because recent messages matter more. Dropping the newest keeps the start of the backlog. Disconnecting is the honest choice when a silent gap is not acceptable, because the client knows that it must reconnect and reload. This disconnect is not one atomic step. The inbox closes during delivery, so `receive` can raise `ClosedError` shortly before `send` removes the client from its channels and frees the name. A client that reconnects at once should retry after `DuplicateNameError`.
- **Detecting a gap:** While a client stays a member with echo on, a jump in `seq` shows that it lost messages. With echo off, its own sends also cause jumps.
- **History:** The channel keeps a queue with a maximum length. `join` returns the copy, so history cannot overflow a small inbox.
- **No echo:** The delivery loop skips the sender. Members then hold different lists, but the shared messages still have the same order.

**Follow-ups:**

1. **One lock for everything:** I would accept it as a first version, because it is easy to prove correct. It makes a send to a large channel delay every other channel. Waiting in `receive` also needs care, because a thread that sleeps while it holds the global lock stops the whole system. I would split the lock when a measurement shows contention.
2. **No deadlock:** A deadlock on locks needs a cycle of threads in which each one holds a lock that the next one wants. The code nests locks in a fixed order, which is client state, then channel, then inbox. The registry lock is taken alone or under a client state lock, and its holder takes no other lock. Two locks of the same kind are never held together. No cycle can form under these rules. The rule matters for `DISCONNECT`: `publish` only collects the slow clients, and `send` disconnects them after it has released the channel lock. Calling `disconnect` inside the loop would ask for a channel lock that the same thread already holds. The waiting in `receive` is a separate matter. The condition variable releases the inbox lock during the wait, and a disconnect ends the wait.
3. **Send that waits for space:** The waiting sender would hold the channel lock, so one idle client would stop the whole channel. That client could not even leave, because leaving needs the same lock. Two clients with full inboxes that send to each other before they read would also wait forever. If the product needs backpressure, I would limit the rate of each sender, or let `send` fail after a time limit. The wait must happen outside the channel lock.
4. **A channel with 100,000 members:** One send makes 100,000 short queue operations while it holds the lock. I would switch large channels to one shared log. A send appends once, and each member stores the number of the next message that it needs. Reading costs more, because a client in several channels must check several logs, and old entries need a trimming rule. A send must also wake the waiting readers. A middle way is to number the message under the lock, put it in one queue for the channel, and let one dispatcher thread for that channel deliver it. That keeps the order and makes `send` short, but `send` then returns before delivery.
5. **Callbacks:** I would run a small pool of worker threads that take messages from inboxes and call the handlers. At most one worker may serve an inbox at a time, or the handler sees messages out of order. No lock may be held during the call, because a handler may call `send` or `disconnect`. An exception in a handler must be caught and logged so that the worker survives.
6. **Removing empty channels:** The risk is a race. Thread A looks up the channel, thread B removes it as empty, and A then joins an object that nobody else can find. I would mark the channel as dead under its own lock when the last member leaves. A join that finds the mark goes back to the registry and tries again. Removal also resets the numbers and the history, so I would first agree on that with the interviewer.
7. **Testing:** I test promises and not timings. Six senders and six readers run together, and the test checks that all readers saw the same list and that no number is missing. One test joins 1,500 times during live traffic and checks for gaps. A random single-threaded run is compared with a simple model. The tests make Python switch threads very often, and every join has a time limit so that a deadlock fails the test. Passing tests do not prove that no race exists, so I also review the lock order by hand. In C++ I would add ThreadSanitizer.
8. **The global interpreter lock:** It protects the interpreter's own state, and it does not make several steps of my code atomic. A thread can lose its turn between taking a number and delivering the message. The free-threaded build of Python removes that lock as well. The locks are therefore needed in both cases.
9. **Crash safety and several machines:** For crash safety, I would append each message to a log file and flush it before `send` returns, and I would group many messages in one flush. After a restart, a client reads from its last seen `seq`. For several machines, I would assign each channel to one owner that numbers its messages, so the order rule stays the same. Clients then need retries with a message id, so that the owner can ignore repeats.

**Pitfalls:**

- Taking a number under the lock and delivering after its release breaks the shared order.
- An `if` around a condition wait is a bug, because another reader may take the message first. The test must run again after each wake-up, and `wait_for` does that.
- A `join` that races with a `disconnect` can leave a dead client in the member set. The code holds the client state lock for the whole join to prevent that.
- Waking only one reader on a disconnect leaves the others asleep.
- An unlimited inbox lets one idle client use all the memory. The default has no limit, so I would say aloud that production needs one.
- Looking up a client by name during a disconnect can remove a new session with the same name. The session object avoids that.

**How to say it in the interview:**

1. "I will first agree on the promises: who receives a message, in what order, and what happens to a slow client."
2. "I start from one global lock because it is correct. Then I split it into a lock for each channel and a lock for each inbox."
3. "I assign the number and deliver under one hold of the channel lock. That gives every member the same order."
4. "Delivery never waits for a reader, so a slow client costs itself messages and does not delay the others."
5. "Here is my lock order, and here is the one place where I postpone work to respect it."
6. "I will test with several senders and readers, compare the lists that they saw, and then discuss very large channels."
