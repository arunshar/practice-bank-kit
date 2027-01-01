# p119: Rank IP addresses by number of failed logins

**Clarifying questions:**

- Do I count per IP, or per pair of IP and machine? The main task counts per IP.
- How are ties ordered, as text or as numeric addresses? They are ordered as text.
- Does a successful login reset the count? No.
- Do I return only the IPs, or the counts as well? Only the IPs.
- Is the input already split into fields, and can an entry be damaged? It is split and valid. I ask because the source also tags the question with parsing.

**Brute force:** For each entry, rescan the whole log and count the failures of its IP. Then pick the best remaining IP again and again. With $n$ entries and $u$ different failing IPs, this compares $O(n^2 + u^2)$ strings. At $n = 10^5$ that is about $10^{10}$ comparisons.

**Optimal approach:** Split the work into counting and ordering.

1. Go through the log once. For each entry with status `failed`, add 1 to `counts[ip]` in a hash map.
2. Sort the IPs in the map with the key `(-count, ip)`.

An IP enters the map only when it fails, so the rule "at least one failure" needs no extra filter. The negative count puts large counts first, while the IP text still goes in ascending order. Sorting with `reverse=True` would also reverse the tie order.

**Why it is optimal:** In general, every entry must be read, because an unread failure of a new IP would add that IP to the result. That gives a bound linear in $n$. The output must also be ordered. If every IP failed once, the answer is the list of IPs in sorted order. A method that orders them only by comparing whole strings then needs $\Omega(u \log u)$ comparisons in the worst case. The bound does not cover radix sort on the characters.

**Complexity:** Let $L$ be the longest field length, which is at most 50.

| Function | Expected time | Extra space |
|---|---|---|
| `rank_failed_logins` | $O(nL + uL \log u)$ | $O(u)$ map entries |
| `rank_failed_pairs` | $O(nL + pL \log p)$ | $O(p)$ map entries |
| `parse_login_lines` | $O(T)$ | $O(T)$ for the returned entries |
| `top_failed_logins` | $O(nL + uL \log (k + 1))$ | $O(u)$ map entries |
| `find_bursts` | $O(nL + uL \log (u + 1))$ | $O(u \cdot \text{threshold})$ times |

Here $p$ is the number of different failing pairs, and $T$ is the total number of characters in the lines. With $L$ fixed, the main task takes $O(n + u \log u)$ time. The bounds are expected because of hashing.

**Variants:**

1. **Group by IP and machine:** The key of the map becomes the tuple `(ip, machine)`. A joined string would be wrong, because `"a" + "bc"` equals `"ab" + "c"`. The sort key becomes `(-count, ip, machine)`.
2. **Raw text lines:** Split on whitespace, require three fields, and check the status. Keep the parser apart from the ranking, so that each can be tested alone. Return the number of skipped lines, because silent skipping hides lost data.
3. **Only the first k:** `heapq.nsmallest` keeps at most $k$ candidates in a heap. It helps when $k$ is much smaller than $u$. The full sort is fine to write first.
4. **Bursts:** Keep only the newest `threshold` failure times of each IP in a queue with a fixed maximum length. After each failure, compare the oldest and the newest time in the queue. If the queue is full and the gap is less than `window`, the IP qualifies. Each event costs constant time apart from hashing. Once an IP qualifies, its queue can go.

**Follow-ups:**

1. **Numeric order:** I parse each IP once with the `ipaddress` module and use the packed number in the sort key. IPv4 and IPv6 objects cannot be compared with each other, so I put the version first in the key. Parsing also rejects text that is not an address, so I need a rule for such entries.
2. **Large or spread log:** Counting needs only the map, so one machine can stream a file of any size as long as the $u$ counters fit. With many machines, each one counts its own part and sends the counts to a machine chosen by a hash of the IP. Each IP then has one exact total, and the sorted parts are merged. Sending only local top lists is not exact, because an IP can be second everywhere and first overall.
3. **Last hour:** I keep a counter per IP for each minute, plus the sum over the last 60 minutes. When a new minute starts, I subtract the oldest minute. A request for the ranking sorts the IPs by their current sums. The window then moves in steps of one minute. An exact window needs a queue of all failures in the hour.
4. **Too many IPs:** I use a heavy hitters algorithm such as Space-Saving, which keeps a fixed number of counters. Its counts can be too high by a bounded amount, so the ranking is approximate. Entry p046 in this bank covers top-k over streams.
5. **Spread attack:** No, each IP then has a low count and hides in the long tail. I would also group by user name, by machine and by network prefix, and I would compare the failure rate with its usual level. The log here has no user name, so I would ask for that field.
6. **Damaged lines:** I count them, keep a small sample, and raise an alarm when their share jumps. A jump often means that the log format changed.

**Pitfalls:**

- Counting every attempt gives wrong totals. Only the failed ones count.
- Sorting `(count, ip)` with `reverse=True` puts tied IPs in descending order.
- It is easy to expect `10.0.0.2` before `10.0.0.10`. In text order, `10.0.0.10` comes first, because the character `1` is smaller than `2`.
- Creating a map entry for an IP that only succeeded makes it appear with count 0.
- Putting the machine name into the key splits the total of one IP into several parts.

**How to say it in the interview:**

1. "I will confirm that I count per IP over all machines, and that ties go by text."
2. "One pass counts the failures in a hash map. Then I sort the IPs by negative count and text."
3. "That is linear expected time for the count plus a sort of the different IPs."
4. I write the function in about five lines and trace example 1.
5. "I test a tie, a log with only successes, an empty log, and `10.0.0.10` against `10.0.0.2`."
6. "If you want it per machine, the key becomes a tuple. If you want only the top few, I use a heap of that size."
