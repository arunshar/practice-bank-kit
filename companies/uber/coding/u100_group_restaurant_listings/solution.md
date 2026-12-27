# u100: solution

**Clarifying questions:**

- Is matching transitive? (The page says yes.)
- Is the name threshold strict, and is the distance limit inclusive? (Above, and up to and including.)
- How many listings are there, and how large is the distance limit? A limit of about 100 m makes location a strong filter.
- Can the threshold be 0 or more only? If so, two matching names must share a word.
- May I call the provided helpers, or should I write them too?
- Do listings arrive as one batch or as a stream?
- Are there listings near longitude 180 or near a pole?

**Brute force:** Compare every pair with `is_same_store` and join the matches. Then collect the connected groups with a graph search or a disjoint-set (union-find) structure. It makes $n(n-1)/2$ comparisons, so it takes $O(n^2 w)$ time for names of $w$ words. For $n = 10^5$, that is about $5 \cdot 10^9$ comparisons.

**Optimal approach:** The problem is finding connected components, where an edge means "same store". The work is in finding the edges without testing every pair.

1. A match needs a short distance, so file each listing under a spatial cell. The cell side is at least the distance limit. A match can then only be in the same cell or in a neighbouring one.
2. A match also needs a score above the threshold, which is at least 0. The two names must therefore share a word. The key becomes (cell, word).
3. For each new listing, read the neighbouring keys for its own words. Test only those candidates, and join the matches with union-find.
4. Skip a candidate that is already in the same group, because the test cannot change anything.

The usual whiteboard version uses a latitude and longitude grid. A cell is `max_distance_m / 111195` degrees tall. A degree of longitude shrinks by the factor $\cos(\text{latitude})$, so the cells must be wider in degrees far from the equator. That grid also needs care at longitude 180 and at the poles.

The code avoids those cases. It turns each point into $(x, y, z)$ on a sphere and uses cubes of side at least $c$. Here $c = 2R \sin\left(\frac{d}{2R}\right)$ is the straight-line length that matches a surface distance $d$. The straight line grows with the surface distance up to the far side of the globe. So two points within $d$ on the surface differ by at most $c$ in each coordinate. Their cubes are therefore neighbours, and there are 27 cubes to read. The exact haversine test still decides each match. The extra metre of side length absorbs rounding error.

**Why it is optimal:** I do not claim a matching lower bound for this problem. Reading the input takes $\Omega(nw)$ time, and the method stays close to that when each (cell, word) key holds few listings. If the match test were a black box, confirming that $n$ listings are all separate would need every pair. An untested pair could always be the one that matches. The speed therefore comes from the two facts about this test: a match is nearby, and it shares a word.

**Complexity:** Let $C$ be the total number of entries read from the neighbouring keys over all listings.

- Time is $O(27 n w + C w + n \log n)$ on average. The last term sorts the output.
- Space is $O(nw)$.
- The worst case is still $O(n^2 w)$. It happens when many listings share a location and a word but do not match.

In one local run, the code grouped $10^5$ random listings in about 1 second. Each had two words from about 500, and the points spread over one degree of latitude and longitude. Real city data is denser, so measure on real data before quoting a time.

**Variants:**

1. **Text input:** `solve_text` checks the line count and the field count, builds the listings and prints one sorted group per line. It returns an empty string for `n = 0`.
2. **One at a time:** `StoreIndex.add` does the work for one listing. It compares the new listing only with earlier ones, which covers every pair once. `group_stores` is a loop over `add`. Each call to `groups()` costs $O(n \log n)$.

**Follow-ups:**

1. **Avoiding every pair:** This is called blocking: compare only listings that share a key. Here the key is a spatial cell plus a word, and the neighbouring cells are read too. A geohash or an H3 index can replace the grid, but the neighbours must still be read, because two close points can fall in different cells. A very common word such as `pizza` can still fill one key in a dense area. The next step is prefix filtering from set-similarity joins: order the words from rare to common, and index only the first few. For a high threshold, two matching names must share one of those rare words.
2. **False chains:** Connected components can join A to C through a weak link B. One option is complete linkage, where a listing joins a group only if it matches every member. Another is to limit the distance from a group centre. A third is to score each pair and cluster the weighted graph. Each option needs a rule for ties and for order, because the result can depend on which listing came first.
3. **One machine is not enough:** Split the data by large spatial tiles. Copy each listing that lies within the distance limit of a tile border into the neighbouring tile. Find the matching pairs inside each tile in parallel. Then run a distributed connected-components job over all the pairs, because a group can cross several tiles.
4. **Removals and renames:** Union-find cannot split a group. Keep the matching pairs as graph edges. When a listing changes, rebuild only its old group and the groups that the new version touches. Note that the code skips pairs that are already grouped, so it does not record every edge. A version that supports removal must record them all, or must search the old group again.
5. **Better names:** Clean the names first, for example by expanding short forms and dropping branch labels. Character n-grams or edit distance handle typos. A trained matcher can also use the address, phone number and menu. The word-based key must change with the score, or it will hide new matches.
6. **Choosing the thresholds:** Label a sample of pairs by hand, including hard ones such as two branches of one chain. Measure precision and recall for several thresholds. Also review large groups, because they often come from false chains. A wrong merge hides a gap in the selection, while a missed merge reports a false gap, so ask which error costs more.

**Pitfalls:**

- Using `>=` for the name score. The helper uses `>`.
- Reading only the listing's own cell and missing a neighbour across a cell border.
- Using one width in degrees of longitude at every latitude.
- Forgetting that matching is transitive, so that the answer depends on the input order.
- Comparing raw names, so that `Joe's` and `Joes` do not match.
- Using a recursive find on a long chain. Python's default recursion limit is 1000, so the code uses a loop.
- Treating two names with no words as equal.
- Adding the new listing to the index before the search, which compares it with itself.

**How to say it in the interview:**

1. "This is connected components. An edge means that both the name test and the distance test pass."
2. "The simple version tests all pairs and uses union-find. I would write it first if time is short."
3. "To avoid all pairs, I use a grid with cells as large as the distance limit, and I check the neighbouring cells."
4. "Inside a cell, I only compare names that share a word, because the score must be above the threshold."
5. "I will test the example, a chain of three, a score equal to the threshold and two points on either side of a cell border."
6. "The worst case is still quadratic for a very dense block. I would add rare-word filtering and watch for false chains."
