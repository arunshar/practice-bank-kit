# l055: Most points on one straight line (solution)

The source gives only a title, so there is no source example to check. Every example in question.md was written for this bank, and the tests cover all of them.

**Clarifying questions:**

- Are all points different? If copies can appear, does every copy count?
- Are the coordinates integers, and how large can they be? This decides whether floating-point slopes are safe.
- Do you want only the count, or the line or its points as well?
- What should I return for zero points and for one point?
- About how many points should I expect? Quadratic time is fine for a few thousand.

**Brute force:** Two different points fix a line. Take each of the $n(n-1)/2$ pairs and count the points on its line. Point $r$ lies on the line through $p$ and $q$ exactly when this cross product test holds:

$$(q_x - p_x)(r_y - p_y) = (q_y - p_y)(r_x - p_x)$$

This takes $O(n^3)$ time and $O(1)$ extra space. It uses only integers and no division, so it is also a good reference for the tests.

**Optimal approach:** Fix one point and call it the anchor. Two other points share a line with the anchor exactly when they lie in the same direction from it, where opposite directions count as the same. So the anchor's best line is its largest group of directions, plus one for the anchor itself. A hash map counts the groups in one pass, and we repeat this for each anchor.

The direction needs one exact label:

1. Compute $dx$ and $dy$ from the anchor to the other point.
2. Divide both by $\gcd(|dx|, |dy|)$. The steps $(2, 4)$ and $(3, 6)$ both become $(1, 2)$.
3. Fix the sign so that $dx > 0$, or $dx = 0$ and $dy > 0$. The steps $(-1, -2)$ and $(1, 2)$ then share a label. A vertical line gets the label $(0, 1)$ without a special case.

Each anchor only needs to look at later points in the list. The best line has a first point in list order. When that point is the anchor, all other points of the line come later, so the full line is counted there. We can also stop once the best count is at least the number of points that remain, because no later anchor can beat it.

**Why it is optimal:** This is the best practical answer, but quadratic time is not a proven lower bound.

- A correct algorithm must read every point in the worst case, which proves only $\Omega(n)$. Take $n \ge 3$ points in which no three share a line. If one point is never read, it could be moved onto a line through two others, and the right answer would change from 2 to 3.
- There is strong evidence for the quadratic barrier. The 3SUM problem asks whether three numbers in a set add up to 0, and it reduces to this problem. Map each number $a$ to the point $(a, a^3)$. For three different numbers, the cross product of the mapped points equals $(b-a)(c-a)(c-b)(a+b+c)$. It is 0 exactly when $a + b + c = 0$. So the maximum count is at least 3 exactly when three different numbers add up to 0.
- The 3SUM conjecture says that no algorithm solves 3SUM in $O(n^{2-\varepsilon})$ time for any fixed $\varepsilon > 0$. If it is true, then no algorithm here can do so either.

**Complexity:** There are $n(n-1)/2$ pairs, and each one needs one gcd and one hash map update. The time is expected $O(n^2 \log C)$, where $C$ is the largest coordinate difference, because the gcd takes $O(\log C)$ steps. This counts each arithmetic step as constant time, which fits coordinates of machine-word size. The extra space is $O(n)$, because each anchor uses a new map.

**Variants:**

1. **Repeated points:** Merge equal points first and store the number of copies as a weight. Then run the same method and add weights in place of ones. This avoids the step $(0, 0)$, which has no direction. The anchor adds all of its own copies, so a list of equal points also works.
2. **Report the points:** Store the list of indices for each direction in place of a count. Anchors are tried in ascending order, and a new line must be strictly larger to win. For one anchor, two different lines share only the anchor, so the smaller second index decides the tie. A Python dictionary keeps insertion order, so the first largest group is the right one.
3. **Points arrive one at a time:** Only lines through the new point can gain a member. Group all older points by their direction from the new point. The new best is the larger of the old best and one plus the largest group. An arrival takes expected $O(n \log C)$ time, a query takes $O(1)$ time, and storage is $O(n)$.

**Follow-ups:**

1. **Decimal slopes:** Two different slopes can round to the same float. The points $(0, 0)$, $(94911151, 94911150)$ and $(94911152, 94911151)$ are not on one line, yet both slopes from the origin give the same double. The tests check this case.
   - Small coordinates are safe. If every difference is at most $D$, two different slopes differ by at least $1/D^2$. With $D = 20{,}000$ that gap is $2.5 \times 10^{-9}$, while the rounding error near a slope of 20,000 is about $2 \times 10^{-12}$. Division under IEEE 754 is correctly rounded, so equal slopes also give equal floats.
   - A vertical line would still need its own label. The reduced integer pair is simpler to defend, because it is exact at every size.
2. **Faster:** I would not promise it for the worst case, because of the 3SUM argument above. The early stop helps when one line holds many of the points. For example, if all points share a line, the first anchor finishes the job in $O(n)$ steps. Another choice is to sort the directions around each anchor. That removes the hash map but takes $O(n^2 \log n)$ comparisons.
3. **A very popular line:** Sample two different points at random and count the points on their line. If the line holds a fraction $f$ of the points, one trial picks two of its points with probability close to $f^2$ when $n$ is large.
   - With $f = 1/5$, the chance is about $0.04$ per trial. After 113 trials the chance of missing the line is about $0.96^{113} \approx 0.01$.
   - Each trial costs $O(n)$, so the total is far below $n^2$ for a huge set. To save more, test each candidate on a small sample first and run the full count only for the good ones.
4. **Noisy data:** Exact labels no longer work, because two nearby points on one true line can give very different slopes. State a tolerance first, such as a largest allowed distance from the line.
   - RANSAC uses the sampling idea above, counts the points within the tolerance, and then refits the line to them by least squares.
   - The Hough transform is the other common choice. Each point votes for the lines through it in a grid of angle and offset, and the fullest cell wins. The cell size sets the tolerance.
5. **Many machines:** The anchors are independent. Send all points to each worker, give each worker a share of the anchors, and take the maximum of the results. Early anchors have more later points to check, so deal the anchors out in turn and not in equal blocks. A shared best value lets the workers stop early. If the points do not fit on one machine, split them into blocks. A worker for an anchor block then reads the other blocks one after another and keeps its maps until the end.
6. **Three dimensions:** For a line, reduce $(dx, dy, dz)$ by the gcd of all three and make the first nonzero entry positive. The time stays quadratic. For a plane, fix two points as the anchor pair and group the others by the plane they form with it. That takes about $n^3$ steps. Points on the line through the anchor pair lie in all of these planes, so they are counted once and added to the largest group.

**Pitfalls:**

- Do not divide by a zero $dx$ for a vertical line.
- Fix the sign of the direction, or $(1, -2)$ and $(-1, 2)$ will land in different groups.
- Keep $(1, 2)$ and $(1, -2)$ apart. Taking absolute values of both parts would merge them.
- Start a new map for each anchor. A shared map would merge parallel lines.
- Add one for the anchor itself, and handle a single point, where the map is empty.
- In C++ or Java, use 64-bit integers for the cross product. In C++, define a hash for the pair, or use an ordered map.
- Python's floor division is safe after the gcd step only because the division is exact.

**How to say it in the interview:**

1. "I will first confirm that the points are different integers and that you want only the count."
2. "The brute force takes every pair and counts the points on its line with a cross product. That is cubic."
3. "If I fix one point, two others share a line with it exactly when their directions match. So I group the later points by direction in a hash map, and the largest group plus one is the best line for that anchor."
4. "I store the direction as a reduced integer pair with a fixed sign. This avoids float errors and covers vertical lines."
5. "The time is quadratic, with a small factor for the gcd, and the space is linear. A much faster worst case would contradict the 3SUM conjecture, so I would stop here."
6. "I will dry run three points on a vertical line and one point outside it, and then check zero points and one point."
