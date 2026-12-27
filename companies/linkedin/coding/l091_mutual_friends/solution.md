# l091 solution: find mutual friends

Only the title of this question was available, so the statement, the variants and the follow-ups are reconstructions.

**Clarifying questions:**

- Is friendship mutual, or is this a one-way follow graph?
- How is the graph stored: a friend list per user, a list of pairs, or a database table?
- Are the friend lists already sorted?
- How long can one friend list be, and can two lists differ a lot in length?
- Should the result be sorted or ranked, and do you need all of it, one page or only the count?
- Is this one query or very many queries on the same graph?

**Brute force:** Compare every friend of `a` with every friend of `b` and keep the matches. With friend counts $d_a$ and $d_b$, this takes $O(d_a d_b)$ time. It takes $O(r)$ extra space for $r$ matches, plus $O(r \log r)$ time to sort them.

**Optimal approach:** Store each friend list as a hash set. Walk the smaller set and keep each id that is also in the larger set, then sort the matches. The key insight is that one lookup costs expected $O(1)$ time, so the larger list is never read in full. In Python, `graph[a] & graph[b]` already walks the smaller set.

**Why it is optimal:** Suppose an algorithm learns ids only by reading them from the two unordered lists. Suppose it stops with one id unread in each list. We can set both unread ids to the same new value. The algorithm sees the same reads and gives the same answer, but the true answer now has one more match. So on raw lists a correct algorithm must read at least one list in full, which is $\min(d_a, d_b)$ ids. Walking the smaller hash set matches that count. It is not a lower bound for every data layout, because sorted lists can skip ids and compressed bitmaps compare many ids at once. Sorting $r$ matches by comparisons needs $\Omega(r \log r)$ comparisons, which is the standard sorting bound.

**Complexity:**

- Building the graph from $m$ pairs takes expected $O(m + u)$ time and space, where $u$ is the number of listed users.
- One query takes expected $O(\min(d_a, d_b) + r \log r)$ time and $O(r)$ extra space.

**Variants:**

- **Count only:** Walk the smaller set and count the hits. The time is expected $O(\min(d_a, d_b))$ and the extra space is $O(1)$.
- **Sorted friend lists:** A two-pointer merge costs $O(d_a + d_b)$. When one list of length $s$ is much shorter than the other of length $t$, search the long list for each short id. Start at the last position, double the step until you pass the id, then binary search inside that window. The total is $O(s (1 + \log(1 + t/s)))$.
- **A group of users:** Intersect the sets from smallest to largest and stop when the result is empty. The expected time is $O(g \cdot d_{\min} + g \log g)$ for $g$ members, plus the final sort.
- **One page at a time:** The cursor is the last id returned. A heap picks the next `limit + 1` ids in $O(\min(d_a, d_b) + r \log(\text{limit}))$ time. A store with sorted friend lists can instead resume both lists at the cursor.
- **People to suggest:** Count the friends of every friend, then drop the user and the current friends. The cost is the sum of the friends' list lengths, plus $O(c \log k)$ for $c$ candidates.
- **Every friendship at once:** Intersect the two sets of each friendship. The time is $O\left(\sum_{(a,b)} \min(d_a, d_b)\right)$ plus sorting. A batch job can instead have each user emit a record for every two of their friends, and a reducer collects the shared users. That emits $\sum_u \binom{d_u}{2}$ records and covers pairs who are not friends too.

**Follow-ups:**

1. **One huge list and one tiny list:** Walk the fifty ids and test each against the huge user's set or index. The cost is fifty lookups. If the huge list is stored sorted, binary search costs about $\log_2 10^7 \approx 24$ comparisons per id. I would not copy the huge list to the query server just to intersect it.
2. **Graph split across machines:** Shard the friend lists by user id. Fetch the size of both lists first. Then send the shorter list to the machine that holds the longer one, intersect there and return only the matches. This moves $\min(d_a, d_b)$ ids for the intersection.
3. **Precompute or not:** I would compute on read and cache the friend lists. Storing results for every pair of users grows with the square of the user count. A cache for hot pairs helps, but every new or removed friendship of `a` or `b` must update or expire it. A short expiry time is acceptable if the product can show a slightly old list.
4. **Rough count with little memory:** Keep a MinHash sketch of $h$ values for each friend list. The share of equal positions estimates the Jaccard similarity $J$. The count is then about $J (d_a + d_b) / (1 + J)$. The error of $J$ falls like $1/\sqrt{h}$, and a small overlap between large lists is estimated poorly. Compressed bitmaps are a good choice when the count must be exact.
5. **Hidden friend lists:** Privacy rules are part of the query, so the server applies them before counting. The product must decide whether a hidden list blocks the whole answer or only removes some names. A count can also leak information, so it needs the same kind of rule as the list.
6. **Testing:** Cover a user with no friends, two users who are direct friends, the same user twice, unknown ids and very uneven lists. Then compare with a brute force that scans the raw pair list on many small random graphs. Also check that swapping `a` and `b` gives the same result and that a query does not change the graph.

**Pitfalls:**

- Including `a` or `b` in the result when self-friendships slip into the data.
- Storing a friendship in one direction only.
- Using list membership inside the loop, which brings back $O(d_a d_b)$.
- Changing a stored friend set with `&=` while computing a result.
- Returning an empty list for a mistyped id, which hides the error.
- Claiming $O(\min(d_a, d_b))$ and forgetting the cost of sorting the output.
- Paging by offset, which can skip or repeat names when friendships change between pages.

**How to say it in the interview:**

1. "I will treat friendship as mutual and return the ids in sorted order. How large can a friend list be?"
2. "The simple way compares every pair of friends, which costs $d_a$ times $d_b$."
3. "With a set per user, I walk the smaller set and look each id up in the larger one. That is expected $O(\min(d_a, d_b))$ plus the sort."
4. "I will code it, then check direct friends, a user with no friends and an unknown id."
5. "If the lists are stored sorted and very uneven, I search the long list with growing steps."
6. "At scale I shard by user, send the short list to the long one, and page the result with an id cursor."
