# i019: Solution

**Clarifying questions:**

- Does each room hold at most one box? I assume yes, as in the public problem.
- May I choose the order in which I push the boxes? I assume yes.
- Does a box fit when its height equals the room height? I assume yes.
- Do you want the number of boxes or their total height? The report starts with the number and then asks for the height.
- Are the numbers raw room heights, or usable heights that already include the path from the door? This changes the answer, as the note under **Variants:** shows.

Below, $n$ is the number of boxes and $m$ is the number of rooms.

**Brute force:** Try every push sequence. A state is the set of used boxes and the set of full rooms, so there are at most $2^{n+m}$ states. Each state tries $n$ boxes and up to $m$ rooms, so the cost is $O(2^{n+m} \cdot n \cdot m)$. The tests use this version as the reference.

**Optimal approach:** The key insight is that a box must pass every room before its own room. So the usable height of room $i$ is the lowest height among rooms $0$ to $i$. These prefix minima never increase from left to right, so the deepest room is the tightest one.

1. Replace each room height with its prefix minimum.
2. Sort the boxes from shortest to tallest.
3. Walk through the rooms from right to left, which is from the tightest to the loosest.
4. If the shortest unused box fits the room, place it and move to the next box. If it does not fit, no unused box fits, so leave the room empty.

The push order causes no trouble. The deepest box goes in first, so no placed box blocks a later one.

For `boxes = [2, 5, 3, 1]` and `warehouse = [4, 6, 2, 3]`, the usable heights are `[4, 4, 2, 2]`. From the right, the rooms take boxes 1 and 2, then box 3, and box 5 does not fit in the last room. The count is 3.

**Why it is optimal:** Look at the tightest room, with usable height $c$, and the shortest box $s$.

- If $s > c$, no box fits this room, so every solution leaves it empty.
- If $s \le c$, take any best solution. I can change it so that $s$ sits in this room, without lowering the count:
  - Suppose the room is empty. Move $s$ there from its other room, or add it if it was outside.
  - Suppose the room holds another box $b$, and $s$ is outside. Replace $b$ with $s$.
  - Suppose the room holds $b$, and $s$ sits in a room with usable height $c'$. Then $b \le c \le c'$, so the two boxes can trade places.

So some best solution agrees with the first greedy step. The same argument then applies to the rooms and boxes that remain.

**Complexity:** Sorting costs $O(n \log n)$ and the scan costs $O(n + m)$, so the total is $O(n \log n + m)$ time. The source quotes $O((m+n)\log(m+n))$, which also sorts the rooms. Prefix minima are already in order, so that sort is not needed. The extra space is $O(n + m)$ because the code copies its inputs.

**Variants:**

1. **Total height:** Sort the boxes from tallest to shortest and walk through the rooms from left to right. If the current box fits the current room, place it and advance both. Otherwise skip the box and keep the room. The code compares with raw room heights and needs no prefix minima. Each placed box is no taller than the box before it, so it has already fitted every earlier room. The time is $O(n \log n + m)$.
2. **Usable heights given directly:** Sort the capacities from largest to smallest and run the same scan. This costs $O(n \log n + m \log m)$. For boxes `[1, 2, 3]` and capacities `[2, 3]`, box 3 takes capacity 3 and box 2 takes capacity 2, so the total is 5. The source gives no answer for this case. If `[2, 3]` were raw room heights, the usable heights would be `[2, 2]` and the total would be 3.
3. **Rooms offered one at a time:** Give each room the tallest unused box that fits. This is the best choice for capacities in any order, as Follow-up 4 proves. An ordered multiset supports it directly, but the Python standard library has none. I sort the boxes, use binary search to find the last box that fits, and use a union-find array to jump over used boxes. Each offer costs $O(\log n)$ amortized time.
4. **A packing plan:** The scan in Variant 1 fills rooms $0$ to $k-1$ without gaps. Return those pairs from the deepest room to the first one.
5. **Two doors:** Take the boxes from tallest to shortest and keep a pointer at each end of the row. Place the box at the left end if it fits, or else at the right end if it fits, or else skip it. The time is $O(n \log n + m)$.

**Follow-ups:**

1. **What changes for total height?** The choice of boxes changes. The count version may take the shortest boxes, but the height version must prefer the tallest ones. For boxes `[1, 2, 3]` and rooms `[3, 3]`, the count version takes 1 and 2 for a total of 3, while the best total is 5. So I match the tallest box that fits with the loosest room.
2. **The exchange proof:** Let $c$ be the largest usable height, and let $b$ be the tallest box with $b \le c$. Taller boxes fit nowhere. Take a best solution. If $b$ is outside and the room holds $b' \le b$, then replacing $b'$ with $b$ changes the total by $b - b' \ge 0$. If $b$ is outside and the room is empty, adding $b$ raises the total. If $b$ sits in another room with usable height $c'$ and this room holds $b'$, then $b' \le b \le c'$, so the two can trade places. If this room is empty, $b$ can move here. So some best solution puts $b$ in this room. Going the other way, from $b$ to a shorter box $b'$, changes the total by $b' - b \le 0$, so it cannot help.
3. **Every box is too tall:** Both scans return 0, and the plan is empty. The count scan leaves every room empty, and the tallest-first scan skips every box. Each loop runs over a finite list, so it ends.
4. **All rooms first, or rooms as they arrive:** The two-pointer scan is shorter and does only linear work after the sort, but it needs all capacities in sorted order. The arriving version pays $O(\log n)$ per room and decides at once. The proof in Follow-up 2 used only that $b$ is the tallest unused box that fits this room, and it never used that $c$ is the largest. So the rule "tallest unused box that fits" gives a best total for any arrival order, and the total is best after every offer. The source describes the smallest-to-largest order, which is one special case. The feed decides which box goes with which room. If boxes are really pushed in as rooms appear, a box near the door can block a deeper room, so all pushes must wait for the full plan.
5. **Are the two goals linked?** A packing with the largest total height also has the largest count. Suppose that a packing holds fewer boxes than the maximum. Matching theory then gives an augmenting path, which adds one box and keeps every box that is already inside, possibly in other rooms. All heights are positive, so the total rises, and the first packing did not have the largest total. The reverse is false, as the example in Follow-up 1 shows. In an interview, I could therefore write only the tallest-first scan and return its count or its sum.
6. **Two doors:** The usable height of a room becomes the larger of its prefix minimum and its suffix minimum. Prefix minima never increase and suffix minima never decrease, so the rooms served from the left form one block and the rest are served from the right. Each side is filled from the deepest room outward, so nothing gets blocked. Then any one-room-per-box greedy from above works on these usable heights. The two-pointer version avoids computing them. If a box does not fit either end room, it cannot enter at all. If it fits an end room, that room can take it, and later boxes are no taller, so they can still pass that room before it is filled.
7. **Stacks in a room:** The problem becomes NP-hard. For the total height, a single room is already the subset sum problem. For the count, asking whether all boxes fit into $m$ equal rooms is the bin packing decision problem. For one room with small integer heights I would use subset sum dynamic programming, and for many rooms I would use a heuristic or an integer programming solver.

**Pitfalls:**

- Do not compare a box only with its own room while you scan from the right. The walls before that room matter too, so compute prefix minima first.
- When a box is too tall in the tallest-first scan, skip the box and keep the room. If you skip the room, you lose a space that a shorter box could use.
- When the shortest box does not fit in the count scan, skip the room and keep the box.
- Use `<=`, because a box of equal height fits.
- Do not reuse the count code for total height by adding up the placed boxes.
- Do not overwrite the caller's `warehouse` list when you compute prefix minima.

**How to say it in the interview:**

1. "I will confirm that each room holds one box, that I choose the order, and that equal heights fit."
2. "A box must pass every earlier room, so the usable height of a room is the prefix minimum. That makes the deepest room the tightest."
3. "For the count, I sort the boxes and fill from the deepest room with the shortest box. If that box does not fit, no box does."
4. "An exchange argument proves it: any best answer can be changed to put the shortest box in the tightest room, and the count does not drop."
5. "The time is $O(n \log n + m)$. I will trace a small case, then one where every box is too tall."
6. "For total height, I go from the tallest box and the first room, and I skip boxes that do not fit. If rooms arrive one at a time, I give each one the tallest unused box that fits."
