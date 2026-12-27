# q007 solution: Search suggestions from a timestamped query log

**Clarifying questions:**

- Does a search at exactly the request time count? The statement says yes.
- Is the log sorted by time? Do not assume it. The same holds for the requests.
- Does the first search time mean the first search ever, or the first one before the request? Both give the same answer, as the Assumptions list in `question.md` shows.
- Does alphabetical order mean character codes, so that upper case comes before lower case? This solution uses character codes.
- Can the prefix be empty, and can `result_count` be 0? Both are allowed here.
- How large are the log and the request list? The answer decides whether the short version is enough.

**Brute force:** Handle each request on its own. Scan the whole log, keep the usable searches, and store a count and a smallest time for each text. Then take the best `result_count` texts by the key `(-count, first time, text)`.

```python
from heapq import nsmallest

def autocomplete_brute(search_queries, search_timestamps, prefixes, prefix_timestamps, result_count):
    answers = []
    for prefix, now in zip(prefixes, prefix_timestamps):
        stats = {}  # query -> [count, first time]
        for query, when in zip(search_queries, search_timestamps):
            if when <= now and query.startswith(prefix):
                row = stats.setdefault(query, [0, when])
                row[0] += 1
                row[1] = min(row[1], when)
        answers.append(nsmallest(
            result_count, stats, key=lambda q: (-stats[q][0], stats[q][1], q)))
    return answers
```

Let $N$ be the number of searches, $R$ the number of requests, $K$ the value of `result_count`, and $U$ the largest number of different matching texts for one request. The time is $O(R \cdot (N + U \log(\min(K, U) + 1)))$ when string operations count as one step. The extra space is $O(U + K)$ per request. With 2000 searches and 2000 requests this is about 4 million checks. It ran in about half a second on my machine, so it is a good first version for the interview.

**Optimal approach:** The brute force counts the same searches again for every request. We can answer the requests in time order and keep one running state.

1. Build a trie of the requested prefixes. A trie is a tree in which each edge is one character, so each prefix ends at one node. Each end node stores a ranked list of at most $K$ keys.
2. Sort the searches by time, and sort the request indices by time.
3. Before answering a request, apply every search with a time at or before the request time.
4. To apply a search, compute the new key of its text. Then walk its characters down the trie. At each end node on the path, remove the old key if it is stored, insert the new key, and drop the last key if the list is now longer than $K$.
5. To answer a request, copy the list at its end node into the position that the request had in the input.

The key insight is that a ranking position can get worse for a text only when another text moves up. A new search raises the count of its own text and leaves every other key unchanged. So a list of only $K$ keys is safe. Suppose a text is outside the best $K$. It can enter later only when somebody searches for it again, and at that moment we insert it with its full count from the separate `current` map.

**Why it is optimal:** The correctness argument is an induction over the applied searches. Assume that a list holds the best $K$ keys. One search changes one key, and the new key is better than the old one. If the text was stored, replacing its key keeps the same set of texts, which is still the best set. If the text was not stored, the best $K$ keys of the new state all lie in the old list plus the new key, so one insert and one drop are enough.

For the cost, any algorithm must read the input in the worst case and must write the output. The sweep adds two sorts and one list update for each pair of a search and a requested prefix that matches it. I do not claim that this update term is a proven lower bound. It avoids the product $R \cdot N$, because repeated requests for the same prefix share one list.

**Complexity:** Let $S$ be the total length of the queries, $P$ the total length of the prefixes, and $M$ the number of pairs (search, different requested prefix) that match. $M$ is at most $N \cdot (L + 1)$, where $L$ is the longest query.

- **Time:** $O(S + P + N \log N + R \log R + M \cdot (\log K + K) + \text{output})$, with key comparisons as one step. The $K$ inside the update is a shift of list entries in one block of memory, so it is fast in practice.
- **Space:** $O(S + P + R + D \cdot \min(K, U))$ besides the output, where $D$ is the number of different requested prefixes.
- **Measured:** The sweep took about 0.03 seconds for 2000 searches, 2000 requests and $K = 2000$. It took about 0.4 seconds for $10^5$ searches, $10^4$ requests and $K = 10$. These are single runs on one laptop with random data, and a repeat run was two to three times faster.

**Variants:**

- **Batch version:** No request time exists, so each text has one final key. Sort the different texts once by that key. Then walk each text down the trie of requested prefixes, best text first, and append it to each end node on the path. Every list is built in the right order, so no list needs its own sort. The time is $O(S + P + R + U \log U + \text{output})$, where $U$ is now the number of different texts in the log. The output can be large. For example, $10^4$ empty prefixes over $10^5$ different texts would ask for $10^9$ strings, so ask whether a limit `k` is allowed.
- **JSON text:** `solve` parses the object, checks the field types and calls `autocomplete`. The compact separators give the same spacing as the source example.

The source examples all agree with the rules. The first batch example is cut off in the source page, and its last two lists were derived from the rules.

**Follow-ups:**

1. **Live log:** Keep the same ranked list at every node of a trie of all recorded queries, because the future prefixes are unknown. `record` walks one query, and `suggest` walks one prefix and copies at most $K$ texts. A late record is also safe. It raises the count and can only move the first time earlier, so the key still only improves. The price is memory, because each different query can add up to $L$ nodes, and each node keeps up to $K$ keys. The class is `SearchSuggester`.
2. **Recent searches only:** Counts can now fall when old searches expire, so the capped list is no longer safe. A text that was dropped earlier may deserve to come back, and the list no longer knows it. I would keep all candidates for each requested prefix in an ordered set and cut to $K$ only when I answer. A second pointer over the time-sorted log removes expired searches. Each text also needs a queue of its live times, because its first time inside the window changes. I would ask whether the tie rule means the first time inside the window or ever.
3. **Requests about any past time:** Store the different texts in sorted order, and store a sorted list of times for each text. Two binary searches find the block of texts with the prefix. For each text in the block, one binary search gives the count up to the request time, and the first entry gives the first time. The cost is the block size times $\log N$. For popular short prefixes, I would save a copy of the best list whenever it changes, together with the time. A request then needs one binary search over the saved versions, at the price of more memory.
4. **Large `result_count`:** The lists then hold every matching text, and one update can shift many entries. The answer itself also has up to $U$ texts, so copying it costs as much as one large shift. If updates dominate, a balanced ordered structure makes one update $O(\log U)$. The batch version avoids the problem because it only appends.
5. **Scale:** Split the work into a write path and a read path. The write path sends searches to a stream, counts them per text in short time blocks, and rebuilds the best list for each prefix every few minutes. The read path serves these lists from memory, with a cache for hot prefixes. If counts are split over machines by a hash of the text, each text has its full count on one machine. The best $K$ of the merged lists is then exact. I would also remove unsafe texts before they reach the lists, because many Roblox users are children.
6. **Testing:** I would check a search at exactly the request time, an unsorted log, a tie on both count and time, an empty prefix, `result_count = 0`, and requests that are not in time order. Then I would compare the fast version with the brute force on small random inputs and shrink the first difference by hand. The source says that a trie is an accepted route. It also says that one small failing test did not always sink a candidate whose design and code were good, so I would keep explaining while I debug.

**Pitfalls:**

- Using `<` for the time rule loses searches at exactly the request time.
- Taking the first time from the log order is wrong when the log is unsorted. Taking the latest time is also wrong.
- Sorting the requests and then returning the answers in sorted order breaks the output order.
- Sorting the whole key in reverse puts the count in the right order but reverses the time and the text. Negate the count instead.
- Counting only while a text is in the best list gives a wrong count when it returns. The full counts need their own map.
- Returning the stored list itself lets a caller change it, and a later update would change an earlier answer.
- Two requests with the same prefix and different times need different answers, so a cache keyed only by prefix is wrong.

**How to say it in the interview:**

1. "I will restate the rules: the time limit is inclusive, an exact match counts, and ties go to the earlier first search and then to alphabetical order."
2. "My first version scans the log for each request, counts in a map, and takes the best few with the key minus count, first time, text."
3. "I will code that and run your example, including the tie at time 6."
4. "The repeated work is the counting. If I answer requests in time order, I add each search only once."
5. "I keep a small ranked list for each requested prefix. This is safe because a search only improves its own text, so a dropped text can return only when it is searched again."
6. "If old searches must expire, that argument fails, and I would keep every candidate."
