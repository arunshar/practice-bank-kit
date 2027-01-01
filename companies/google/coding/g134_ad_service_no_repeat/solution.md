# g134: Ad service that never serves the same ad twice in a row

**Clarifying questions:**

- When the best ad was just served, do I serve the best of the other ads? I assume yes, because rules 1 and 2 conflict otherwise.
- What does `GetAd` return if there is a single ad and it was just served? I return `None`. Repeating the ad is the other choice.
- How are equal scores ordered? I serve the ad that was added first.
- May scores become negative, or does an ad disappear at 0? I keep the ad and allow negative scores.
- Do two inserts with the same content make two ads, or one ad with a new score? I assume two ads.

Below, $n$ is the number of stored ads.

**Brute force:** Keep a list of ads and remember which one was served last. Each `GetAd` scans the list, skips the last one, and takes the highest score. `InsertAd` takes $O(1)$ amortized time and `GetAd` takes $O(n)$ time. With $10^5$ ads and $10^5$ reads, this can reach $10^{10}$ steps. The tests use this method as the reference.

Sorting once at the start does not work, because inserts arrive between reads and every serving changes a score.

**Optimal approach:** Only one ad is blocked at any time, and it is the last one served. I keep that ad outside a max-heap that holds all the others.

1. A heap entry is `(-score, arrival, content)`. Python has a min-heap, so the negative score puts the highest score on top. The arrival number breaks ties and is different for each ad.
2. A field `last` holds the entry of the last ad served, with its score already lowered.
3. `InsertAd` pushes one entry.
4. `GetAd` pops the top of the heap, then pushes `last` back. It lowers the score of the popped ad and stores it as the new `last`.

Here is the short version to write first. It has the base rules only.

```python
class AdService:
    def __init__(self):
        self.heap, self.last, self.arrivals = [], None, 0

    def InsertAd(self, content, score):
        self.arrivals += 1
        heapq.heappush(self.heap, (-score, self.arrivals, content))

    def GetAd(self):
        if not self.heap:
            return None
        negative, arrival, content = heapq.heappop(self.heap)
        if self.last is not None:
            heapq.heappush(self.heap, self.last)
        self.last = (negative + 1, arrival, content)
        return content
```

`solution.py` uses `heapq.heapreplace`, which does the pop and the push in one step and in the same order.

The source describes a close relative. It keeps all ads in the heap, pops the top, and pops a second time when the top is the last ad served. Then it pushes the held ad back. Both versions are right. Keeping the blocked ad outside needs at most one pop and one push per read.

Here is the trace for `A=10`, `B=9`, `GET`, `C=100`, `GET`, `GET`.

| Call | Result | `last` after the call | Heap after the call |
|---|---|---|---|
| `A=10`, `B=9` | | none | A 10, B 9 |
| `GET` | A | A 9 | B 9 |
| `C=100` | | A 9 | C 100, B 9 |
| `GET` | C | C 99 | A 9, B 9 |
| `GET` | A | A 8 | C 99, B 9 |

**Why it is correct:** Between calls, the heap holds every ad except the last one served, and each entry has the current score. An insert keeps this true. Only a serving changes a score, and the served ad is outside the heap at that moment, so no entry in the heap goes out of date. The top of the heap is therefore the best ad that rule 2 allows. The pop must come before the push, or the blocked ad could be chosen again.

**Why it is optimal:** The heap replaces the linear scan with logarithmic work, and it is the best structure that is short enough for this round. I do not claim that $\log n$ is a lower bound for this interface. Scores are integers that fall by exactly 1, and follow-up 1 uses this to make `GetAd` constant.

**Complexity:**

| Method | Time | Reason |
|---|---|---|
| `AdService.InsertAd` | $O(\log n)$ | one push |
| `AdService.GetAd` | $O(\log n)$ | one pop and one push |
| Space | $O(n)$ | one entry per ad |

The bounds count one integer comparison as one step. The content is stored by reference and is never compared, because arrival numbers differ. A Python list sometimes grows by copying, so the time of one push is amortized.

**Variants:**

1. **The only ad may repeat:** When the heap is empty and `last` exists, serve `last` again and lower its score.
2. **Ads run out at zero:** When the lowered score is 0, set `last` to none and do not store the ad. The ad no longer exists, so nothing is blocked. A score of $s$ then means $s$ servings.
3. **One ad per content:** A dictionary holds the current score of each content. A replaced score leaves an old entry inside the heap, and finding it there would take $O(n)$ time. Each push therefore gets a new stamp, and a read throws away entries with an old stamp. Comparing scores is not enough to spot old entries, because a score can go down and come back. The heap is rebuilt when it has more than twice as many entries as live ads, plus 16. All three methods take $O(\log n)$ amortized expected time, plus the time to hash the content, and the space stays at $O(n)$.
4. **A longer gap:** Replace `last` with a queue of the last `gap` servings. After each serving, append the ad. When the queue holds more than `gap` ads, push its oldest one back into the heap. The cost stays at $O(\log n)$ per call.

**Follow-ups:**

1. **Cost, and a faster read:** Both base methods take $O(\log n)$ time. `GetAd` can be constant, because a score only falls by 1.
   - Keep one queue of ads for each score, and link the non-empty queues from the highest score to the lowest.
   - The next ad is the first one in the top queue. If that ad is blocked, take the second ad in this queue, or the first ad of the next queue.
   - The served ad moves to the queue just below, which is created when it does not exist. Every step touches neighbors only, so the read takes $O(1)$ time.
   - Ties then go to the ad that reached the score first, so the tie rule changes. An insert still has to find its place among the distinct scores, for example with a balanced tree. I have not coded this version.
2. **Threads:** A read here also writes, because it changes the heap, the score and `last`. Two threads could both pop and then overwrite each other's `last`, which loses an ad. I would put one lock around each whole method. A read-write lock does not help, because no method only reads.
3. **Many users, one pool:** Each user has a separate `last`, and all users share the scores. At most one ad is blocked per user, so the answer is one of the two best ads. Keep all ads in an indexed heap, which also stores the position of each ad. The second best ad is a child of the root. A read looks at the top three entries, picks an ad, lowers its score and moves it down in $O(\log n)$ time. At a large scale the single heap becomes a bottleneck. I would then split the ads over servers and accept slightly old scores.
4. **Timeouts and retries:** The first call already lowered a score, so a blind retry charges a second ad for a view that nobody saw. I would add a request id, and the service would return the stored answer for a repeated id. Another design splits the method in two. One call proposes an ad and a second call confirms the view, and only the second call lowers the score.
5. **Testing:** I would test no ads, one ad, two ads with equal scores, and an insert between two reads. I would add a tie that appears only after a score is lowered. Then I would compare random call sequences with the brute force. Few distinct scores make ties common.

**Pitfalls:**

- Pushing the last ad back before the pop lets it win again.
- Popping the blocked ad and forgetting to push it back loses the ad.
- Lowering the score during a call that serves nothing is wrong. The only ad would lose points without a view.
- A heap of `(-score, content)` breaks ties by the text, and it cannot tell two equal ads apart.
- Testing `if not content` confuses an ad with empty text with the `None` result.
- Comparing contents to detect a repeat blocks a different ad that has the same text. Compare the identity of the ad.

**How to say it in the interview:**

1. "When the best ad was just served, the first two rules ask for different things. I will then serve the best other ad. Is that right?"
2. "With a single ad I return nothing on the second call. Tell me if you prefer a repeat."
3. "Only one ad is blocked at a time. I keep it outside the heap, so the top of the heap is always the answer."
4. "I pop the new ad first and push the old one back second. The order matters."
5. "Both methods take logarithmic time, and the memory is linear in the number of ads."
6. "I will trace one ad, two equal ads, and an insert between two reads."
