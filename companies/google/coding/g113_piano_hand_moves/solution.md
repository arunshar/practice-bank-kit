# g113: Piano hand moves: group notes and assign fingers

**Clarifying questions:**

- Is `k` the largest value of highest minus lowest, or the number of keys the hand covers? The two readings differ by one, and they change the answer of a reported example.
- Does the first placement count as a move? I assume it does not.
- Is a placement fixed until the hand lifts, or may the hand slide? I assume it is fixed.
- Does the player know the next notes when placing the hand? I assume yes, so a lower note may arrive later in the same group.
- Can notes be non-integers, and can the input be empty?

**Brute force:** Try every way to cut the $n$ notes into consecutive groups. There are $2^{n-1}$ ways, and each one takes $O(n)$ time to check. Keep the valid way with the fewest groups. A dynamic program over prefixes lowers this to $O(n^2)$.

**Optimal approach:** Scan the notes once and keep the lowest and highest note of the open group. For each new note, compute the lowest and highest value as if the note joined. If the difference is at most $k$, the note joins. Otherwise count one move and start a new group with only this note.

**Why it is optimal:** Greedy makes each group as long as possible. I show by induction that greedy group $j$ ends at the same note as group $j$ of any valid grouping, or later.

1. For $j = 1$, greedy takes the longest valid prefix, so no valid first group ends later.
2. Suppose the claim holds for group $j$. Let the other grouping's group $j+1$ end at note $e$. If greedy has already passed $e$, the claim holds for $j+1$.
3. Otherwise greedy starts group $j+1$ at the same note as the other grouping or later. The notes from greedy's start to $e$ are then a part of the other group. Part of a valid group is valid, because removing notes cannot make the span larger. Greedy therefore reaches at least $e$.

So greedy needs no more groups than any other grouping, and moves equal groups minus one.

For running time, any correct program must read every note in the worst case. If all notes are equal, the answer is 0, and changing one unread note to a far key makes the answer at least 1. The time is therefore $\Omega(n)$, and the scan matches it.

The two-sentence version for the interview is: "Any part of a valid group is valid, so extending the current group never hurts what comes later. Greedy therefore stays level with or ahead of every other grouping after each group."

**Complexity:** `count_moves` takes $O(n)$ time and $O(1)$ extra space. The finger version also returns $n$ numbers. The print version stores only the open group.

**The reported example that does not fit:** For `[1, 3, 5, 7, 9, 11]` and `k = 4`, the stated rule gives 1, because 1, 3, 5 has span 4 and 7, 9, 11 has span 4. The reported answer is 2. That matches a hand that covers 4 keys, where the span is at most 3. The older examples do not support a hand of four keys. `[1, 2, 3, 4, 5]` gives 0 only if the span is at least 4, and `[5, 9, 1]` gives 1 only if the span is from 4 to 7. So the examples come from different versions of the question. I keep the stated rule, and I show the interviewer both numbers before I write code.

**Variants:**

1. **Finger assignment:** Buffer the notes of the open group. When the group closes, its lowest note is final, and each finger is the note minus that lowest note. The value is from 0 to 4 because the span is at most 4. `assign_fingers` does this in $O(n)$ time. For 3, 5, 1 the fingers are 2, 4, 0. Code that writes a finger at once would give 0 to the note 3, which is wrong.
2. **`k` counts covered keys:** Call the base function with `k - 1`. `count_moves_covered_keys` does this for integer keys.
3. **Print the groups:** `stream_groups` yields a group at the note that forces the move, and it yields the last group after the loop. `print_groups` prints them and returns the number of moves. The scan itself does not change.
4. **Free sliding:** If the hand may slide while one finger holds the last key, the hand can reach the next note without a lift exactly when the two notes differ by at most $k$. If they do, some placement covers both. If they do not, no placement does. The answer is the number of neighboring pairs with a larger difference. For 1, 2, 3, 4, 5, 6 this gives 0, while the fixed placement with span 4 gives 1. This is why the question about sliding matters.

**Follow-ups:**

1. **Black keys:** The scan uses only comparisons and subtraction, so it works for non-integers. Binary floats can round values such as 0.1, so I prefer doubled integers. Double each position and use the span $2k$. A finger number needs a new rule, because note minus lowest note can be 0.5. I round down. That rule was written for this bank, so confirm it. Real keyboards also have no black key between some white keys, and the input must decide how to number them.
2. **Two hands:** If each note already names its hand, run the scan once per hand and add the moves. If the program may choose the hand, greedy on one hand is not enough, and I use a dynamic program.
   - **State:** After each note, the state is the low end of both covered ranges. The hands are interchangeable, so the pair has no order. The low end can be limited to notes in the input. Any range can move up until its low end meets the lowest note that it plays, and it still covers the same notes.
   - **Transition:** If one hand already covers the note, nothing moves. Otherwise try both hands and every low end that covers the note.
   - **Why waiting is safe:** Take a plan that moves a hand at a note that is already covered. Let the covering hand play this note, and delay the other move until that hand must play a note that it does not cover. The number of moves does not go up.
   - **Cost:** Let $D$ be the number of distinct notes, and let $m$ be the largest number of distinct notes in one reach. For integer notes, $m \le k + 1$. One hand always covers the latest note, so there are $O(mD)$ states. The time is $O(n m^2 D)$ in the worst case.
3. **Cost by distance:** The greedy groups are still best, and only the position inside each group must be chosen. A group with lowest note $a$ and highest note $b$ allows every position from $b - k$ to $a$. Go from the current position to the nearest allowed position of the next group, and leave the first position open until the first move.
   - **Why the distance is minimal:** Let $M$ be the set of best positions so far. The least cost to stand at an allowed position $p$ is the best cost plus the distance from $p$ to $M$. A new note only cuts the allowed range. If it still meets $M$, then $M$ becomes the common part and the cost stays. If it does not, the hand must travel to the nearest end, and that end becomes the only point of $M$. The formula stays true in both cases.
   - **Why the moves are also minimal:** Inside one greedy group, this note-by-note rule moves in only one direction. It ends at the nearest position that fits the whole group. One direct move covers the same distance.
   - **Result:** The same plan has the fewest moves and the least distance. It is therefore also best for any cost of the form $\alpha \cdot \text{moves} + \beta \cdot \text{distance}$ with $\alpha, \beta \ge 0$. `least_travel` returns both numbers in $O(n)$ time.
   - **Limit:** This needs a free choice of position. If the position must be the lowest played note, greedy can lose. For 1, 2, 4 with $k = 2$, greedy goes from low note 1 to 4, which is distance 3. The groups 1 and 2, 4 give distance 1. That version needs a dynamic program over the cut points.

**Pitfalls:**

- Comparing only neighboring notes. In 1, 2, 3, 4, 5, 6 every step is 1, but the span reaches 5.
- Comparing the new note only with the first note of the group. In 3, 5, 1, 6 both ends of the span differ from the first note.
- Writing finger numbers before the group closes.
- Counting groups and forgetting to subtract one, or returning -1 for empty input.
- Losing the last group in the print version, because no move closes it.
- Bending the comparison to match the reported 2. This breaks the five-finger example with ten notes.

**Tests to say aloud:** Use an empty list, one note, equal notes, a slow rise past the span, and notes that alternate between two keys. The alternating keys 1 and 5 need no move with span 4, and the keys 1 and 6 need a move at every step.

**How to say it in the interview:**

1. "I want to fix the reach first. Is `k` the span, or the number of keys? On your six-note example the answers are 1 and 2."
2. "A group is valid when highest minus lowest is at most `k`. I keep those two numbers and extend the group while it stays valid."
3. "Greedy is optimal, because part of a valid group is valid."
4. Write the scan, and trace the ten descending notes by hand.
5. "For fingers I buffer the group, because the lowest note may arrive late."
6. "For two hands I would use a dynamic program over both positions. For a distance cost, the same groups work, and I only choose the nearest position."
