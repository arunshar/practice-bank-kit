# g075 solution: Find when a lost item went missing

**Clarifying questions:**

- Once the item is gone, does it stay gone? If yes, presence has one flip point and binary search applies.
- Do you want one minute, or the pair of last present and first absent minutes?
- Does a folder stay open between calls, so a second check in the same day skips the 2 second cost?
- What should I return if the item never went missing, or was already gone at the first minute?
- Is `checkObject` reliable, or can the detector miss the item in a single frame?

**Brute force:**

Scan every minute in storage order. This costs $30 \cdot 2 + 720 \cdot 0.5 + 43{,}200 \cdot 0.1 = 4{,}740$ seconds, about 79 minutes. It needs $O(N)$ probes for $N = 43{,}200$ minutes and $O(1)$ space.

**Optimal approach:**

Presence is true and then false, so the first absent minute is a classic "first false" binary search. The cost model changes where the probes should land. A day switch is 20 times as expensive as a minute check, so the search should settle the day first, then the hour, then the minute.

1. **Days:** Binary search over days by probing the last minute of a day, (d, 23, 59). The first day whose last minute is absent holds the flip. If even day 29 ends with the item present, return None.
2. **Hours:** Inside that day, binary search over hours by probing (d, h, 59). The day folder stays open, so each probe costs at most 0.6 seconds.
3. **Minutes:** Inside that hour, binary search over minutes. The file stays open, so each probe costs 0.1 seconds.

The probe count is $\lceil \log_2 31 \rceil + \lceil \log_2 24 \rceil + \lceil \log_2 60 \rceil = 5 + 5 + 6 = 16$. That equals $\lceil \log_2 43{,}201 \rceil = 16$, so the layered search loses no probes compared with a flat binary search.

The cost is what differs. An exhaustive run over all 43,201 flip positions gives a worst case of 19.1 seconds for the layered search. A flat binary search over the minute index has a worst case of 36.6 seconds, because its early probes land in new hours and its later probes keep crossing hour files.

**Why it is optimal:**

- Any correct strategy must tell apart 43,201 outcomes (each minute, plus "never missing"). Each probe returns one bit, so 16 probes are necessary in the worst case, and the layered search uses 16.
- An adversary argument covers folder switches. Probes inside one day only split outcomes inside that day, so the day of the flip needs about $\log_2 31 \approx 5$ probes in distinct days, and the answer day itself must be opened. The layered search opens at most 6 folders, which matches this bound within one folder.
- After the day is fixed, every later probe is already in the cheapest possible state for its level. The worst case is $5 \cdot 2.6 + 2.6 + 4 \cdot 0.6 + 0.6 + 5 \cdot 0.1 = 19.1$ seconds.
- A cost-weighted split could shave a little more. For example, when the day range is small, it can be worth probing inside the day whose folder is already open. That refinement saves at most one folder switch.

**Complexity:**

Time is $O(\log D + \log H + \log M) = O(\log N)$ probes, 16 here, with worst-case latency 19.1 seconds. Space is $O(1)$.

**Variants:**

- **Boundary:** Run the same search for the first absent minute k. The last present minute is k minus 1 in the flat index. It is None when k is the first minute of the window, and the first absent side is None when the item never went missing.
- **Reappearance:** Monotonicity is gone, so a probe says nothing about unseen minutes, and any strategy must check all 43,200 minutes in the worst case. Scan in storage order so the cost stays at 30 folder opens and 720 file opens, and emit each run of absent minutes. If the detector reports per file whether the item ever left (a summary flag), you can skip whole files and get much faster.

**Follow-ups:**

1. **Cold storage:** Probe the hot and cold boundary first, which is the last minute of day 19. If the item is already absent there, the answer is in hot storage. The flip day is then one of days 0 to 19, and day 19 is already known to end absent, so the day search only probes days 0 to 18 and never pays the 10 minute retrieval. If the item is still present, the answer is cold or does not exist, and one retrieval is unavoidable. Start the retrieval right away and search the cold days once it lands. A plain day search can probe day 23 on its second step and pay 600 seconds even when the answer is in day 17, and the tests show this. If each cold day needs its own retrieval, the binary search over the 10 cold days already minimizes how many cold days you touch, at about $\lceil \log_2 11 \rceil = 4$ of them. You can also start the retrieval in the background before the first hot probe. That overlap saves only the few seconds of the probe out of 600, and it wastes the retrieval when the answer turns out hot.
2. **100 workers:** Replace binary search with a $(P+1)$-ary search. Each round places $P = 100$ probes evenly across the candidate range, so the range shrinks by a factor of 101 per round. The number of rounds is $\lceil \log_{101} 43{,}201 \rceil = 3$, because $101^2 = 10{,}201$ is too small. Each round costs at most 2.6 seconds, so the wall time is at most 7.8 seconds. A better plan mixes parallel and sequential work. Two parallel rounds narrow the answer to about 5 candidate minutes. A worker that probed one end of that range already has its file open, so it can finish with about 3 sequential checks at 0.1 seconds each, for about 5.5 to 6 seconds in total. If the 5 candidates cross an hour or a day boundary, the extra file or folder open costs more, so fall back to a third parallel round, which still caps the worst case at 7.8 seconds. The code implements and tests only the three-round plan. With 30 or more workers you can also probe all 30 day ends in one round and remove the day-level search entirely.

**Pitfalls:**

- Probing the first minute of a day instead of the last one changes the invariant. Pick one convention and keep it through all three levels.
- The day search range must be [0, 30], with 30 meaning "never missing". Using [0, 29] silently returns day 29 when the item is still present.
- Inside the found day, the hour range is [0, 23] because the end of that day is known to be absent. Do not re-probe hour 23.
- Off-by-one errors in the flat index break the boundary variant. Test the flip at minute 0 and at the very last minute.
- The cost model needs state. Forgetting that a new day closes the hour file undercounts by 0.5 seconds per day switch.
- In the parallel version, deduplicate probe points when the range is smaller than the worker count.

**How to say it in the interview:**

1. "Once the item is gone it stays gone, so presence is true then false, and I want the first false. That is a binary search."
2. "A full scan costs about 4,740 seconds, and a flat binary search needs 16 probes but crosses folders and files a lot."
3. "Folder switches cost 20 times a minute check, so I search days first by probing each day's last minute, then hours, then minutes. That is still 16 probes, and the worst case is about 19 seconds."
4. "Sixteen probes is a lower bound from the 43,201 possible answers, and the day level needs about 5 folder switches no matter what, so this is close to optimal."
5. "For cold storage I probe the hot and cold boundary first, so I only pay the 10 minute retrieval when the answer is really cold."
6. "With 100 workers I do a 101-way search, which needs 3 rounds, and I finish the last round sequentially in the open file to cut the latency further."
