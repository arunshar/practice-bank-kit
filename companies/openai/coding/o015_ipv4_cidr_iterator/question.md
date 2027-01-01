# o015: IPv4 and CIDR iterator in five parts

**Kind:** coding. **Topic:** arrays, hashing and prefix sums. **Roles:** SWE. **Level:** untagged. **Round:** phone screen and onsite coding, 55 minutes. **Reported month:** Sep 2026. **Mentions:** 7. **Difficulty:** medium.

**Source:** a reported OpenAI interview (Sep 2026). The full page was available for Parts 1 to 4. The page gives no exact statement for the last part.

## Problem

The interviewer shows one part at a time. The next part opens only when the current part passes its tests. Reports count about five parts, and the last two are probably two branches of the same problem.

Write a class that walks over IPv4 addresses and returns each one as text:

```python
class IPV4Iterator:
    def __init__(self, ip_or_cidr: str, reverse: bool = False) -> None: ...
    def __iter__(self) -> "IPV4Iterator": ...
    def __next__(self) -> str: ...
```

- **Part 1:** The input is one address such as `"10.0.0.1"`. The iterator returns that address first, then each higher address, and ends after `255.255.255.255`.
- **Part 2:** With `reverse=True`, the iterator returns the given address first, then each lower address, and ends after `0.0.0.0`.
- **Part 3:** The input may also be `"a.b.c.d/prefix"`. The prefix says how many leading bits every address of the block shares. The block runs from the network address (all other bits are 0) to the broadcast address (all other bits are 1), with both ends included. The walk starts at the given address, which may sit anywhere in the block. It ends after the broadcast address, or after the network address in reverse.

`__next__` raises `StopIteration` once the walk has passed its last address.

## Examples

These six examples come from the source.

| Input | `reverse` | Addresses returned |
|---|---|---|
| `"255.255.255.250"` | `False` | `255.255.255.250`, `255.255.255.251`, and so on up to `255.255.255.255` |
| `"0.0.0.5"` | `True` | `0.0.0.5`, `0.0.0.4`, `0.0.0.3`, `0.0.0.2`, `0.0.0.1`, `0.0.0.0` |
| `"192.168.1.5/29"` | `False` | `192.168.1.5`, `192.168.1.6`, `192.168.1.7` |
| `"192.168.1.5/29"` | `True` | `192.168.1.5`, `192.168.1.4`, and so on down to `192.168.1.0` |
| `"192.168.1.100/32"` | `False` | `192.168.1.100` |
| `"10.0.0.0/31"` | `False` | `10.0.0.0`, `10.0.0.1` |

The source also names these corner cases:

- A forward walk can start at `0.0.0.0`. A forward walk from `255.255.255.255` returns that one address and ends.
- A reverse walk can start at `255.255.255.255`. A reverse walk from `0.0.0.0` returns that one address and ends.
- The address after `192.168.0.255` is `192.168.1.0`, and the reverse walk makes the opposite move.

I wrote this last example. `"10.0.0.1/31"` returns only `10.0.0.1` in a forward walk, because the start is already the last address of the block.

## Constraints

- An address has four decimal numbers from 0 to 255, separated by dots.
- A prefix is a whole number from 0 to 32.
- A walk can cover up to $2^{32}$ addresses, so do not build the full list.
- Ask before you use the `ipaddress` module, because some interviewers may forbid it.

## Variants

**Part 4, step and batch (from the source, the most common form):** Add a third constructor argument `step: int = 1`. Each call moves by `step` addresses, or by `-step` in reverse. Raise `ValueError` when `step <= 0`. Add `next_batch(size: int) -> list[str]`, which returns up to `size` further addresses and ends at the same boundary. An empty list means that the walk is over.

**IPv6 (reported in one onsite, with no interface or tests given):** I chose `IPV6Iterator(ip_or_cidr, reverse=False, step=1)` with the same methods. I also chose `expand_ipv6(text) -> str`, which writes an address as eight groups of four hex digits.

**Containment and overlap (the source names them but gives no signature):** I chose three functions.

- `cidr_bounds(cidr) -> tuple[str, str]` returns the network and broadcast addresses.
- `cidr_contains(cidr, ip) -> bool` says whether the address is in the block.
- `cidrs_overlap(first, second) -> bool` says whether two blocks share an address.

**Range to CIDR blocks (the source describes the idea but gives no signature):** I chose `range_to_cidrs(first_ip, last_ip) -> list[str]`. It returns the shortest list of blocks, in ascending order, that covers every address from `first_ip` to `last_ip` and nothing else.

My examples for these variants are below.

| Call | Result |
|---|---|
| `list(IPV4Iterator("10.0.0.0/29", step=3))` | `10.0.0.0`, `10.0.0.3`, `10.0.0.6` |
| `IPV4Iterator("10.0.0.6/29").next_batch(5)` | `["10.0.0.6", "10.0.0.7"]` |
| `list(IPV6Iterator("2001:db8::ffff/127", reverse=True))` | `2001:db8::ffff`, `2001:db8::fffe` |
| `cidr_bounds("192.168.1.5/29")` | `("192.168.1.0", "192.168.1.7")` |
| `cidr_contains("192.168.1.5/29", "192.168.1.8")` | `False` |
| `range_to_cidrs("10.0.0.1", "10.0.0.6")` | `10.0.0.1/32`, `10.0.0.2/31`, `10.0.0.4/31`, `10.0.0.6/32` |

## Follow-ups

1. How can you make this faster, or use less memory?
2. How would you extend it to IPv6?
3. Many iterators share the same network. What would you change? (The source mentions this case.)
4. How would you produce millions of addresses at once? (The source mentions this case.)
5. Must the input text be validated, and must the start address be checked against its block? (The source says to ask both questions first.)

## Assumptions

- **Start address:** It is always returned first, so every valid walk returns at least one address. The source says that some walks "stop immediately", and its `/32` example shows that this means after one address.
- **Start inside a block:** Every address `a.b.c.d` is inside the block `a.b.c.d/prefix` by definition, so no separate check exists. The start does not need to be the network address.
- **A /31 block:** The block has two addresses. The walk returns both only when it starts at the end that it walks away from.
- **Step past the end:** The walk ends when the next address would lie outside the range. It never returns the boundary itself unless a step lands on it.
- **Validation:** Bad text raises `ValueError` in the constructor. Bad text includes spaces, signs, empty parts, non-ASCII digits, a number above 255, a prefix above 32, and a dotted mask such as `/255.255.255.0`.
- **Leading zeros:** `"01.2.3.4"` and `"/08"` raise `ValueError`, because some tools read a leading zero as octal.
- **Step and size values:** `step` must be an integer of at least 1. `size` must be an integer of at least 0, and a size of 0 returns an empty list without moving. Other values, including booleans, raise `ValueError`.
- **One pass:** The object is its own iterator, so a second loop continues from the current position. After the end, every call raises `StopIteration` again.
- **Network and broadcast addresses:** Both count as normal addresses in the walk.
- **Bad text in the functions:** Bad text also raises `ValueError` in the functions of the variants. `cidr_bounds`, `cidr_contains` and `cidrs_overlap` also raise it for a block that has no `/prefix` part.
- **Overlap:** Two blocks overlap when they share at least one address. Neighboring blocks that only touch do not overlap.
- **Range direction:** `range_to_cidrs` raises `ValueError` when the first address is above the last. Equal ends give one `/32` block.
- **IPv6 text:** The input may use `::` once, in place of one or more zero groups, and either letter case. A scope such as `%eth0` and a dotted IPv4 tail raise `ValueError`. Output is lowercase, drops leading zeros, and shortens the leftmost longest run of at least two zero groups to `::`.
