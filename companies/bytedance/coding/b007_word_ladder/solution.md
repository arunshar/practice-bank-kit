# b007: Solution

**Clarifying questions:**

- Does the answer count words or steps? The reported answer counts words, so `hit` to `cog` gives `5` for four changes.
- What do I return when the goal word is missing from the list or cannot be reached? I use `0` for both.
- Does the start word have to be in the list? It does not.
- Can the start and goal words be equal? I return `1` when that word is in the list.
- How many words are there, how long are they, and which alphabet do they use?

**Brute force:** Compare every pair of words letter by letter to build the graph, and then run breadth-first search (BFS). There are $O(N^2)$ pairs and each comparison costs $O(L)$, so the time is $O(N^2 L)$ for $N$ words of length $L$. A weaker start is to try every chain without repeated words, and that can take exponential time.

**Optimal approach:** Treat each word as a node, and join two words when they differ in one letter. Every step has the same cost, so BFS from the start word finds the shortest chain.

The key insight is a fast way to find neighbours. Remove the letter at position $i$ and keep what is left as a pattern. For example, `hot` and `dot` both become `_ot` at position 0. Two different words of equal length share a pattern exactly when they are neighbours. So the steps are:

1. Check that the goal word is in the list.
2. Put each list word into $L$ buckets, one for each position.
3. Run BFS from the start word with a count of `1`. For each word, open its $L$ buckets and add every unseen word with a count one higher.
4. Return when the goal word appears. Return `0` when the queue is empty.

A bucket is deleted after its first use, because that visit already reaches every word in it. Without this deletion, a large bucket would be scanned again by each of its words. The code stores a pattern as the pair (letters before, letters after), so no special wildcard character can clash with a real letter.

**Why it is optimal:** The first part is that the answer is the shortest one. BFS removes words from the queue in order of their distance from the start. Suppose that it finds the goal word while it expands a word at distance $d$. Then it has already expanded every word at a distance below $d$, and none of them was a neighbour of the goal word. So the goal word is at distance $d + 1$, and no shorter chain exists.

The second part is the running time. No correct algorithm can skip letters on every input, and this family of inputs shows why. Let $L \ge 2$, start at `aa...a`, and raise one letter per step from left to right, again and again, until every letter is `y`. The list holds the $N = 24L$ words after the start word. Two words that are $d$ steps apart differ in $\min(d, L)$ positions, so only consecutive words are neighbours and the whole list is the only chain. Now replace any one letter of a list word with `z`. The goal word is missing if that word was the last one. Otherwise the word was changed at two different positions by the steps before and after it, so the replacement breaks at least one of those two links. No other word contains `z`, so the changed word gains no new neighbour. The answer drops from $N + 1$ to `0`. An algorithm that skips a letter cannot tell the two inputs apart, so it must read all $NL$ letters.

The solution takes $O(N L^2)$, which is a factor of $L$ above that bound. The extra factor comes from copying and hashing patterns of length $L - 1$. Rolling hashes for prefixes and suffixes can build each pattern key in $O(1)$, and that gives $O(NL)$ expected time when hash collisions are rare. Words are short in practice, so I would mention this and not write it.

**Complexity:** The time is $O(N L^2)$, with the usual assumption that a dictionary lookup takes expected time linear in the key length. There are $NL$ patterns of $O(L)$ letters, and each bucket is scanned once. The space is $O(N L^2)$ for the pattern keys.

The common alternative, which the source describes, tries all 26 letters at each position and looks each result up in a set. It takes $O(26 \cdot N L^2)$ time and only $O(NL)$ space. It is shorter to write, and it needs a small known alphabet.

**Variants:**

1. **Return the chain:** Store the parent of each word when BFS first sees it. Walk back from the goal word through the parents and reverse the result. The complexity does not change.
2. **Visit fewer words:** Search from both ends, and expand one whole layer of the smaller frontier in each round. If each word has about $b$ new neighbours and the chain has $d$ steps, one search visits about $b^d$ words, and two searches visit about $2 b^{d/2}$. The worst-case bound stays $O(N L^2)$. The two sides can share the buckets and the visited set. If one side needed a bucket that the other side had read, both sides would hold a word from that bucket, and they would have met earlier.

**Follow-ups:**

1. **All shortest chains:** Run BFS from the goal word and store each word's distance to it. Then walk from the start word, and move only to neighbours whose distance is exactly one smaller. Every such move can be finished, so the walk has no dead ends. The source suggests rebuilding the paths from the BFS parent layers. That also works: store every parent that is one layer closer to the start, and walk back from the goal word. The search costs $O(N L^2)$. If $A$ is the largest bucket size, and there are $K$ chains of $D$ words, the walk costs at most $O(K D L (L + A))$. For lowercase words $A \le 26$. The number of chains can be exponential: changing $L$ letters in any order gives $L!$ chains when all the middle words are listed. The walk uses its own stack, because a chain can be longer than Python's default recursion limit of 1000.
2. **Many queries:** Build the buckets once, and do not delete from them. Each query keeps its own set of visited words and used patterns. Also label the connected components of the list once. A goal word can be reached only if a listed neighbour of the start word is in the goal word's component, or if the two words are equal. This check rejects hopeless queries without a search. If many queries share a goal word, one BFS from that goal word labels every listed word with its distance. A start word that is not in the list then takes the smallest label among its listed neighbours and adds one step.
3. **Insertions and deletions:** The graph changes and BFS stays the same. Remove each letter of a word in turn. Each result that is in the list is a neighbour by deletion. An extra map from each shortened word to the list words that produce it gives the neighbours by insertion. The equal-length check must go away, and the pattern buckets still handle replacements.
4. **Why not depth-first search:** Depth-first search can reach the goal word through a long chain first. It must then keep trying other chains, and marking words as visited for good can hide a shorter route. BFS visits words by distance, so its first arrival is a shortest one.

**Pitfalls:**

- Returning the number of steps gives an answer that is one too small.
- The search from both ends starts at the goal word. Without the check for a missing goal word, it can return a chain that ends in an unlisted word.
- Marking a word as visited when it leaves the queue lets the same word enter the queue many times. Mark it when it enters.
- A pattern must keep its position. Without it, `ab` and `bc` would both leave `b` and look like neighbours.
- In the search from both ends, finish a whole layer before you switch sides. Test against the other side's current frontier, and start the count at `2`.
- For all shortest chains, a global visited set during the walk loses chains that share a middle word.
- The source example is consistent with this solution.

**How to say it in the interview:**

1. "I will confirm two points first. The answer counts words with both ends included, and I return 0 when the goal word is missing or cannot be reached."
2. "Words are nodes, and an edge joins two words that differ in one letter. All edges cost the same, so BFS gives the shortest chain."
3. "Comparing all pairs costs $N^2 L$. I group words by the pattern that is left after I remove one letter, so I find neighbours directly."
4. "I will write the buckets and then the BFS. I delete each bucket after its first use, so each bucket is scanned only once."
5. "I will trace `hit` to `cog` by hand. The counts go 1 for `hit`, 2 for `hot`, 3 for `dot`, 4 for `dog` and 5 for `cog`."
6. "The time and space are $O(N L^2)$. If the dictionary is large, I would search from both ends, and I can return the chain itself by storing parents."
