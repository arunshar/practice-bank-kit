# o022: Solution

**Clarifying questions:**

- Are both ends of a range included? The source's example says yes.
- Does data movement mean bytes or range length? I count keys that a shard loses plus keys that a shard gains, and I ask, because hot or large keys would change the measure.
- Which shard gives way when too many overlap? The source says the later range.
- Must every hole be filled, or only the holes between the first and the last shard? I assume only the inner holes. The variant covers a fixed key space.
- May a shard disappear when it has no key left? I assume yes.
- Does an exact result matter when several plans move the same amount? In the class form I assume that any cheapest plan is fine. The string form fixes one result.
- Does `add_shard` rebalance by itself? I assume no. Only `rebalance()` changes ranges.
- In the onsite form, does Part 2 use the ranges of Part 1, or is it a separate interface? I assume that it is separate.

**Brute force:** Try every sub-range, or no range, for every shard, and keep the cheapest choice that satisfies the rules. With $K$ keys and $n$ shards, this checks about $(K^2/2)^n$ plans. A better first version walks over the keys one at a time and tracks who holds each key. It still takes time that grows with $K$, and $K$ can be $10^{18}$.

**Optimal approach:** Think of `limit` lanes. Each lane holds ranges that do not overlap, so at most `limit` shards can hold any key. The code has two passes.

1. **Trim:** Sort the shards by start and then by end. Keep the last end of each lane in a min-heap. For each shard, take the lane that ends first.
   - If the lane has ended before the shard starts, the shard goes in unchanged.
   - Otherwise the shard's start moves to one key after that lane's end.
   - If the new start is past the shard's end, all its keys already have `limit` holders, so the shard is removed.
2. **Fill:** Go through the trimmed shards by start and remember the shard with the largest end so far. When the next start leaves a hole, extend that shard up to the key before the next start.

The key insight is that the trim pass cuts only copies above the limit. Let $c(p)$ be the number of shards that hold key $p$ before the call. After the trim, key $p$ has exactly $\min(c(p), \text{limit})$ holders. So trimming never creates a new hole, and the fill pass only has to deal with the original holes.

The heap also handles shifts that cascade. In the source's example with limit 2, A and B fill the lanes up to 30 and 31. C therefore starts at 31, and the lanes end at 31 and 32. D then starts at 32. Each shift changes the lane ends before the next shard is read, so no second pass is needed.

Here is the fourth row of Example 3, with limit 2.

| Shard | Lane ends before | Action | Lane ends after |
|---|---|---|---|
| A [0, 10] | none | An unused lane takes it. | 10 |
| B [2, 6] | 10 | An unused lane takes it. | 6, 10 |
| C [4, 12] | 6, 10 | The start moves to 7. | 10, 12 |
| D [16, 20] | 10, 12 | It goes in unchanged. | 12, 20 |

The hole is [13, 15]. C has the largest end before it, so C becomes [7, 15]. The movement is 3 lost keys plus 3 gained keys, which is 6.

**Why it is optimal:**

*Lower bound.* Look at one key $p$ at a time. If $c(p)$ is above the limit, at least $c(p) - \text{limit}$ shards must lose $p$. If $c(p) = 0$, at least one shard must gain $p$. Every valid plan therefore moves at least

$$\sum_p \max(0,\, c(p) - \text{limit}) + \#\{p : c(p) = 0\},$$

where $p$ runs over the span that must be covered.

*The trim pass meets the first term.* It never extends a shard, and the lanes keep every key at or below the limit. I must show that if some shard $S$ held $p$ and lost it, then all lanes hold $p$.

- $S$ lost $p$, so the smallest lane end was at least $p$ when $S$ was processed. No lane was unused, and every lane end was at least $p$.
- In each lane, take the first range whose end is at least $p$. The lane ended before $p$ until that range arrived, or it was unused.
- That range belongs to $S$ or to a shard sorted before $S$, so its original start is at most $p$. Its new start is the larger of that start and the old lane end plus 1. Both are at most $p$, so this range holds $p$.

So a key loses copies only when `limit` holders remain, and it loses exactly the extra ones.

*The fill pass meets the second term.* The holes after the trim are exactly the original holes. Each missing key is given to one shard, so it is gained once. The shard with the largest end reaches the key just before the hole, so its range stays continuous.

The two terms are met together, so no valid plan moves fewer keys.

*Running time.* The result is a sorted list. Take shards that hold one key each, at different even keys. Every shard keeps its order, so the output sorts the input. A solution that only compares keys therefore needs $\Omega(n \log n)$ comparisons in the worst case.

**Complexity:**

| Call | Time | Extra space |
|---|---|---|
| `add_shard`, `remove_shard` | $O(1)$ expected | $O(1)$ |
| `shards` | $O(n \log n)$ | $O(n)$ |
| `rebalance`, class form | $O(n \log n)$ | $O(n)$ |
| `rebalance`, string form | $O(T + n \log n)$, where $T$ is the total length of the strings | $O(T)$ |
| `movement_cost` | $O(n)$ expected | $O(n)$ |

The heap holds at most $\min(n, \text{limit})$ entries. No bound depends on the length of a range. A limit above $n$ costs nothing extra.

The source describes a sweep over the start and end events with a counter of active shards. That finds where the count passes the limit, but a trimmed shard changes later events. The heap of lane ends gives the next free key directly, so I prefer it. A segment tree is useful only if the system must count holders of a range between `add_shard` calls.

**Variants:**

1. **String form:** The trim pass is the same. `max(start, smallest lane end + 1)` is the first key at or after the start that fewer than `limit` shards hold. All lanes hold every key before it, and the lane that ended is free from it on. The fill pass differs, because this form always extends the most recently kept shard.

   The two fill rules agree when that shard also has the largest end, as in both source examples. They differ when an older shard is longer. With limit 2, take A [0, 20], B [5, 6] and C [25, 30]. The string rule extends B to [5, 24], which moves 18 keys. Extending A to [0, 24] moves only 4. The string rule still keeps the limit, because B's lane is free after key 6 and no other shard starts before the hole ends. I would point out this difference to the interviewer and ask which rule the tests expect.
2. **Keys to shards (Part 2 of the onsite form):** `KeyRouter` uses consistent hashing with virtual nodes. Each shard puts 200 points on a ring of 64-bit positions. A key belongs to the first point after its own position, and the ring wraps around.

   - A new shard takes over only the keys just before its own points, so keys move only to it. Removing a shard gives those keys to the next points, which belong to many different shards.
   - One point per shard would give very uneven shares. With 200 points, ten shards and the 20,000 test keys, the shares lie between 1,830 and 2,283.
   - The hash must be the same in every process. Python's `hash()` of a string is not, so the code uses `hashlib.blake2b`.
   - Let $S$ be the number of shards and $V$ the points per shard. `get_shard` takes $O(\log(SV))$ time plus the time to hash the key. `add_shard` sorts a list that is mostly sorted, so its bound is $O(SV \log(SV))$ and its real cost is close to linear. `remove_shard` takes $O(SV)$. The memory is $O(SV)$.
   - Rendezvous hashing is a shorter alternative. It scores every shard for the key and takes the best one. It needs no ring, but each lookup costs $O(S)$.
   - If Part 2 has to work with the ranges of Part 1, hash the key to an integer first and let the shards own ranges of hash values. Hashing spreads a busy range of keys, but it loses range scans.
3. **Fixed key space (this bank's own):** The first shard's start moves down to `low`, and the shard with the largest end is extended to `high`. Each key outside the old span had no holder and is gained once, so the proof does not change. A shard outside the key space is an error, and the code checks this before it changes anything.

**Follow-ups:**

1. **Bytes or range length:** I count keys, because the prompt gives only key ranges. If the interviewer means bytes, I need a size for each key or for blocks of keys. Follow-up 4 shows that the same plan stays the cheapest when the size of a key does not depend on its holder.
2. **Part 2 and the ranges:** I would ask before I write any code. A separate router is easier to finish in the time. If it must share the state, the ranges should cover hash values, and `rebalance()` then works on those.
3. **Proof that no plan is cheaper:** Give the count for each key from the section above. The random tests also compare the result with every possible plan on small inputs.
4. **Hot or large keys:** The plan is still the cheapest when each key has its own weight and that weight is the same for every holder. The proof works key by key, so each term is multiplied by the weight. It also holds when a lost key and a gained key have different prices, because the plan makes each count as small as possible for every key. It fails when the price depends on which shard loses the key. The choice of shard then matters, and I would model it as an optimization problem.
5. **Keep small shards alive:** This is a different goal. With limit 1, A [0, 10] and B [3, 10], my code removes B at a movement of 8. The plan A [0, 9] and B [10, 10] also moves 8 keys and keeps both shards. With A [0, 10], B [5, 12] and C [8, 11], my code removes C, but A [0, 10], C [11, 11] and B [12, 12] costs the same 10. Ending the earlier shard sooner, or giving a free lane to the waiting shard that ends first, can save a shard. I have not proved that these two rules save the most shards, so I would agree on a minimum shard size first and test a new rule against brute force.
6. **Half-open ranges or string keys:** Use [start, end). The new start becomes the lane end itself, with no plus 1. A shard is removed when its new start is at or after its end. A hole exists when the next start is greater than the largest end. This form also suits strings, because the code only compares keys and never needs the next key. Counting movement for strings needs key counts or byte sizes from the storage layer.
7. **Small changes on a large cluster:** Keep the shards in a balanced tree ordered by start. After one change, start from the first shard whose range can touch the changed keys and rebuild the lane ends at that point. Run the same pass to the right, and stop when the lane ends match the ones from the previous plan. The worst case is still the whole list, because one cut can shift the next one.
8. **Live shards:** Compute the plan without applying it, and store it with a version number. Copy the gained keys to their new holders first, and forward new writes to both sides during the copy. Check the copy, then switch the routing table to the new version in one step. Delete the trimmed copies last, after old readers have finished. Every step must be safe to repeat after a crash. Limit the copy rate so that user traffic is not hurt. A key may briefly have more holders than the limit, so I would ask whether that is allowed.
9. **At least `r` copies:** The lower bound for a key becomes $\max(0, r - c(p))$ gained copies. After the trim, I would go from left to right and extend shards that have just ended whenever fewer than `r` shards hold the next key. The left edge needs the same pass from the other side. There must be at least `r` shards. I have not implemented this version, so I would test it against brute force before I trust it.

**Pitfalls:**

- The hole test must use the largest end so far. The previous shard in start order may end much earlier than an older, longer shard.
- Inclusive ends need a plus 1 in the trim step and in the hole test. [0, 4] and [5, 9] touch, and they need no change.
- Pairwise overlap is the wrong test. With limit 2, one shard can overlap many others while no key has more than two holders.
- Taking a lane other than the one that ends first can cut keys that were not above the limit.
- Shifting each shard only against the original ranges fails when shifts cascade. Each shift must update the lane ends before the next shard.
- Splitting a shard around a full region would break the rule of one range per shard.
- Merging overlapping ranges loses the shard ids and the number of copies.
- A loop over keys fails on large ranges.
- Validate the key space before changing state, so that a failed call leaves the manager as it was.

**How to say it in the interview:**

1. "I will confirm inclusive ends, the meaning of movement, and whether a shard may disappear. The later range gives way."
2. "For each key, the extra copies above the limit must go, and each missing key must be gained once. That gives a lower bound."
3. "I sort by start and then end, and I keep `limit` lanes in a min-heap of ends. A shard goes to the lane that ends first, and I cut its start if they overlap."
4. "This leaves every key with the smaller of its old count and the limit, so trimming opens no new hole."
5. "Then I close each hole by extending one shard. Extending the one with the largest end meets the lower bound, and the time is $O(n \log n)$."
6. "I will test the cascade at one start key, touching ranges, a contained shard, a hole after a long shard, and random small cases against a check of every key."

If the round has the second part, keep at least 20 minutes for it. Write the ring with a sorted list and `bisect`, and show with a count of moved keys that only one shard's keys move.
