# d014: Load balancer driven by add, remove and route commands

**Kind:** coding | **Topic:** binary search on index and on answer | **Roles:** SWE | **Level:** untagged | **Round:** onsite debugging round | **Reported month:** interviewed Feb 2026, posted Sep 2026 | **Mentions:** 1

**Source:** a reported DoorDash interview (Feb 2026). The candidate's report gives one short line: the debugging round covered round robin and then writing consistent hashing. The source added the exact commands and rules below to make a complete task, so a live interviewer may state them differently.

## Problem

Write a load balancer that starts with no servers and processes a list of commands. The first input line is `Q`, the number of commands. Each of the next `Q` lines holds one command.

| Command | Effect | Output |
|---|---|---|
| `ADD server` | Registers a server that is not registered now | nothing |
| `REMOVE server` | Deletes a server that is registered now | nothing |
| `RR` | Picks a server by round robin | the server id, or `NONE` with no servers |
| `GET key` | Picks the server that owns the key by consistent hashing | the server id, or `NONE` with no servers |

**Round-robin rule:** Servers keep the order in which they were added, and a removal does not change the order of the others. A counter `p` starts at 0 and never goes down. An `RR` command picks `nodes[p % len(nodes)]`, where `nodes` is the current ordered list, and then raises `p` by 1.

**Hashing rule:** `H(s)` is the sum of the ASCII codes of the characters in `s`. Each server has one point on a ring, at `H(server)`. Servers are ordered by `(H(server), server)`, so equal hashes are ordered by id. A key belongs to the first server in that order with `H(server) >= H(key)`. If there is no such server, the key belongs to the first server in the order.

## Examples

**Example 1 (input from the source):**

```
10
ADD a
ADD b
RR
RR
GET x
GET zz
REMOVE a
RR
GET x
RR
```

Output:

```
a
b
a
a
b
b
b
```

The source prints only the first six lines. Seven of these commands produce output, so the source's list is one line short. The seventh line here follows from the stated rules.

**Example 2 (ours, equal hashes):** `H("ca") = H("ac") = H("bb") = 196` and `H("bc") = 197`.

```
7
ADD ca
ADD ac
ADD bb
GET bb
REMOVE ac
GET bb
GET bc
```

Output: `ac`, `bb`, `bb`. The last key lies past every server, so it wraps around.

**Example 3 (ours, empty pool and a server that returns):**

```
8
RR
GET k
ADD a
ADD b
REMOVE a
ADD a
RR
RR
```

Output: `NONE`, `NONE`, `b`, `a`.

## Constraints

- `1 <= Q <= 2 * 10^5`.
- Server ids and keys have 1 to 100 characters. Every character is printable ASCII, and none is a space.
- Each added server is absent at that moment, and each removed server is present at that moment.

## Variants

- **V1, the ring alone:** Support only `ADD`, `REMOVE` and `GET`. The source's problem list shows a matching title without any text, so this reading is ours.
- **V2, two separate balancers:** Write one class for round robin and one for consistent hashing. This also comes from a bare title.
- **V3, the debugging form:** The round starts from existing code with bugs, and the hashing part is added afterwards. Entry d002 covers that form.
- **V4, counter on an empty pool (ours):** Let `p` also rise when `RR` prints `NONE`. The Assumptions section explains why both readings exist.

## Follow-ups

1. How would you change the design for production, where every server needs a fair share of the keys and a request must not pay for rebuilding the ring? (This one comes from the source. The others are ours.) The coded form is `ProductionBalancer()`, with `add`, `remove` and `server_for`. The hashing rule above does not bind it, and you choose the design. With 10 servers and 5,000 keys, no server may own 1.5 times the mean number of keys or more. A membership change may move only the keys that it must.
2. Is the sum of ASCII codes a good hash? What would you use?
3. Which keys change owner when a server joins or leaves?
4. When a server leaves, does round robin stay fair with this counter rule?
5. Many threads call the balancer at once. What do you protect, and how?
6. Servers differ in capacity, and one key can be very hot. What changes?

## Assumptions

- **Counter on an empty pool:** The written rule says that `p` rises after every `RR`. The source's own code leaves `p` alone when there are no servers. We follow the code by default, and the flag `advance_when_empty=True` gives the literal reading.
- **A server that returns:** The written rule mentions the first `ADD`, but the source's code puts a returning server at the end. We put it at the end.
- **Ties:** A key whose hash equals a server's hash belongs to that point. When several servers share the point, the smallest id in ASCII order owns the key.
- **Invalid ids and keys:** An empty string, a space, a control character, a non-ASCII character or more than 100 characters raises `ValueError`.
- **Broken promises:** Adding a present server or removing an absent one raises `ValueError` and changes nothing.
- **Script format:** The first line must be a positive number in ASCII digits, and the command count must match it. Command words are upper case, and only ASCII spaces or tabs separate the parts of a command. Blank lines after the last command are ignored. The upper limit on `Q` is not enforced.
- **A server called `NONE`:** This id is legal, so its output looks the same as an empty pool in a script. The class methods return Python's `None` for an empty pool, which removes the doubt.
