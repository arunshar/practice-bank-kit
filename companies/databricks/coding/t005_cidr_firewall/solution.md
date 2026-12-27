# t005: Ordered IP and CIDR firewall rules, solution

**Clarifying questions:**

- What is the answer when no rule matches? I use DENY, and the class form then returns `False`.
- Can a target be a plain address with no slash? Yes, and it means one address.
- Can a block have extra low bits set, as in `192.168.1.77/24`? I clear them.
- Is the input trusted, or should I reject bad text? I raise `ValueError`.
- How many rules and how many queries should I expect, and do the rules change? This decides whether preparing the rules is worth the work.
- May I use the `ipaddress` module? I write the parsing by hand, because the bit work is part of the question.

**Brute force:** List every address of each block and look for the query in the list. A `/0` block has $2^{32}$ addresses, so this costs up to $O(n \cdot 2^{32})$ time for $n$ rules. The same idea fails for a block query, because a large query also has up to $2^{32}$ addresses.

**Optimal approach:** An IPv4 address is a 32-bit number, and a CIDR block is one unbroken range of such numbers. A containment test is therefore two comparisons.

1. Build the number from the four parts with `value = (value << 8) | part`.
2. For a prefix $p$, the host mask is $2^{32-p} - 1$. It has ones in the bits that may vary.
3. The first address clears those bits, and the last address sets them.
4. Scan the rules in order and stop at the first one with `start <= address <= end`. Return DENY after the loop.

`IpFirewall` parses the rules once in the constructor. Each call to `allowAccess` then does only comparisons. `check_firewall` parses all the rules on every call, so a bad rule is reported even when an earlier rule matches.

**Why it is optimal:** Take one query on a list that nobody has prepared. Suppose that an algorithm answers DENY without reading some rule, and that no rule it read matches. The unread rule could be ALLOW for exactly this address, and then the answer would be wrong. So the worst case needs all $n$ rules, and the scan is $O(n)$. This argument does not cover many queries on the same rules, where preparation helps.

**Complexity:** In this table, $n$ is the number of rules. Parsing one address takes constant time, because valid text has a fixed maximum length.

| Function | Time | Extra space |
|---|---|---|
| `check_firewall`, `first_matching_rule` | $O(n)$ | $O(n)$ for the parsed list |
| `IpFirewall` | $O(n)$ to build, $O(n)$ per query in the worst case | $O(n)$ |
| `check_firewall_cidr` | $O(n \log n)$ | $O(n)$ |
| `PreparedFirewall` | $O(n \log n)$ to build, $O(\log n)$ per query | $O(n)$ |

The function form can run in $O(1)$ extra space if it parses one rule at a time. I keep the list so that every rule is checked before the function answers.

**Variants:**

- **Class form:** `IpFirewall` uses the same scan and returns a boolean. The promise that a rule always matches makes the final `False` unreachable, and keeping it costs nothing.
- **Which rule matched:** `first_matching_rule` returns the position. A position is clearer than a copy of the rule, because two rules can be identical. `check_firewall` looks up the action at that position.

**Follow-ups:**

1. **A whole block:** The first matching rule can change only where some rule starts, or just after some rule ends. These points cut the query into at most $2n + 1$ segments, and one rule decides each whole segment. The query is allowed when every segment has an ALLOW rule as its first match.
   - **Simple version:** Collect the points, sort them, and scan all rules once per segment. This takes $O(n^2)$ time, and it is a good first answer in the interview.
   - **Faster version:** Sweep over the points from left to right. Keep the positions of the active rules in a min-heap, so the top is the earliest rule. Pop the top while its range has ended. An expired rule below the top does no harm, so it can wait there. Each rule enters and leaves the heap at most once, which gives $O(n \log n)$.
   - **In the code:** `_allowed_ranges` returns the allowed addresses as sorted ranges and joins ranges that touch. `check_firewall_cidr` first clips each rule to the query. The query is allowed exactly when the result is one range equal to the query.
   - **Is it optimal?** Reading the rules needs $O(n)$ time. I do not claim that $O(n \log n)$ is the best possible, because the 32-bit keys also allow radix sorting or a trie.
2. **A very large number of rules:** `PreparedFirewall` runs the same sweep once over the full address space. The joined ranges never touch each other. So a single address or a whole block is allowed exactly when one range contains it. A binary search finds the only candidate, which takes $O(\log n)$.
   - **Interval tree:** The source suggests this and quotes $O(n \log n)$ to build and $O(k \log n)$ to search $k$ segments. A plain interval tree finds all $m$ rules that contain an address in $O(\log n + m)$, and you must still take the smallest position among them. The quoted bound needs an argument that $m$ is small.
   - **Why CIDR helps:** Two CIDR blocks are either nested or disjoint. At most 33 different blocks contain one address, one for each prefix length. If you keep only the first of several identical blocks, then $m \le 33$, and the bound holds.
   - **Binary trie:** Store the smallest rule position at the node of each block. Walk down the bits of the address and take the minimum along the path. A lookup visits at most 33 nodes for any $n$. It needs more memory, but it also returns the deciding rule, which the joined ranges lose.
3. **Rules that change during traffic:** If changes are rare, build a new `PreparedFirewall` in the background and replace the reference in one step. Every query then sees either the old list or the new one, and never a mix. If changes are frequent, keep a hash map from (prefix, network) to the ordered positions of the rules with that block. A query for one address makes at most 33 lookups and takes the smallest position. A block query still needs the sweep. Positions need spare room between them, so that inserting a rule does not renumber the list.
4. **IPv6:** Use 128 bits in place of 32 and write a new parser for groups and `::`. The scan, the sweep and the binary search stay the same. Python integers have no size limit, but Java or C++ needs two 64-bit words. Keep the IPv4 and IPv6 rules in separate lists, so that equal numbers from the two families never mix.
5. **Rules that never decide anything:** A rule is dead when earlier rules cover its whole range. In the sweep, record which rule decides each segment. A rule that decides no segment is dead. Report it to the owner before you delete it, because it may show that the order is wrong.
6. **Testing:** Check the first and last address of a block and their outside neighbors. Swap two overlapping rules and expect a different answer. Test `/0`, `/32`, `0.0.0.0` and `255.255.255.255`. Then compare random small blocks with a brute force that tries every address. The tests here use the `ipaddress` module as that independent check.

**Edge cases that the source lists:** A query equal to an ALLOW block is allowed. A query larger than all the rules usually has gaps, so the answer is DENY. An empty list gives DENY. The source also names two related LeetCode problems, 751 (IP to CIDR) and 468 (Validate IP Address).

**Pitfalls:**

- Choosing the most specific block is wrong here. Routers use the longest prefix, but this firewall uses the first rule in the list.
- For a block query, checking only the two ends of the query misses a hole in the middle.
- For a block query, one overlapping DENY rule does not settle the answer. Earlier ALLOW rules may already cover all of its addresses inside the query.
- The next segment starts at `end + 1`. Using `end` gives the last address of a block to the wrong segment.
- Python needs a limit on the mask. `0xFFFFFFFF << k` grows past 32 bits, so apply `& 0xFFFFFFFF`, or use the host mask as this solution does.
- In C, C++ and Java, shifting a 32-bit value by 32 does not give zero, so `/0` needs a 64-bit type or a special case. Java has no unsigned `int`, so use `long`.
- In C, C++ and Java, `ip & mask == network` compares first, so write `(ip & mask) == network`. The source shows this warning with Python-style code. Python applies `&` before `==`, so both forms work there, but the parentheses are still easier to read.
- `str.isdigit` accepts digits from other scripts, and `int` accepts spaces and signs. The parser compares against the ten ASCII digits.

**How to say it in the interview:**

1. "First match wins, so order matters. I would like to confirm the default when nothing matches. I will use DENY."
2. "An address is a 32-bit number and a block is one range of numbers. I will parse each rule into a start and an end, and then scan in order."
3. Write the parser and the scan. Run the three given examples, then the two edges of a `/29` block.
4. "For a block query I do not test every address. The deciding rule changes only at rule boundaries, so I check one segment at a time. The simple version is $O(n^2)$."
5. "A sweep with a heap of rule positions brings this to $O(n \log n)$. If I join the allowed ranges, both kinds of query become one binary search."
6. "I would test this against a brute force on small blocks. For live updates I would build a new version and swap it in."
