# g146: solution

Let $n$ be the number of symbols. I count one addition or comparison of counts as one step.

**Clarifying questions:**

- Should I return the tree, the code table, or both?
- What should happen with one symbol, or with no symbols?
- Can a count be zero? I reject it. A symbol that never appears needs no code.
- Does it matter which tree I return when counts are equal? I assume not.

**Brute force:** Try every way to pick two nodes and join them, until one node is left. The number of ways is $\prod_{k=2}^{n} \binom{k}{2}$, which is already 2,700 for $n = 6$ and about $2.6 \times 10^9$ for $n = 10$. It works only as a test for tiny inputs.

**Optimal approach:** Build the tree from the bottom with a min-heap.

1. Make a leaf for each symbol and put all leaves in a heap ordered by weight.
2. Take out the two nodes with the smallest weights.
3. Make a parent for them, with the sum of their weights, and put it back in the heap.
4. Repeat until one node is left. That node is the root.

For example 1 the merges are $5 + 9 = 14$, $12 + 13 = 25$, $14 + 16 = 30$, $25 + 30 = 55$ and $45 + 55 = 100$. The cost is the sum of the inner weights, which is $14 + 25 + 30 + 55 + 100 = 224$ bits. This works because each merge adds one bit to every symbol below it.

Each heap entry is `(weight, order, node)`, where `order` is the creation number. Two entries can have equal weights, and then Python compares `order`. Without it, Python would try to compare two nodes and raise `TypeError`.

The source suggests practicing until you can write this build from memory in under 15 minutes.

**Why it is optimal:**

*The tree has the smallest cost.* The proof has two steps.

1. Let $x$ and $y$ be the two symbols with the smallest counts. Take any optimal tree and look at two sibling leaves at the greatest depth. Swap $x$ and $y$ into those places. The smaller counts move down and the larger counts move up, so the cost does not grow. Some optimal tree therefore has $x$ and $y$ as siblings.
2. Replace that pair by one symbol with count $x + y$. Every tree in which the two are siblings costs exactly $x + y$ more than the tree with the pair replaced. So an optimal tree for the smaller problem gives an optimal tree for the full problem. Induction on $n$ finishes the proof.

*The time.* Suppose the method learns about the counts only through yes-or-no comparisons. Take the counts $2, 4, 8, \ldots, 2^n$ in an unknown order. The sum of all smaller powers from this list is below the next power, so every optimal tree is a chain in which a larger count is never deeper than a smaller one. Only the two deepest leaves can trade places, so one tree is correct for at most two of the $n!$ orders. The method therefore needs at least $n!/2$ different results. Telling them apart takes at least $\log_2(n!/2)$ comparisons in the worst case, which is $\Omega(n \log n)$. The heap method matches this bound. Variant 1 shows that sorted counts avoid it.

**Complexity:**

| Step | Time | Space |
|---|---|---|
| `build_huffman_tree` | $O(n \log n)$ | $O(n)$ |
| `code_table` | $O(n + E)$, where $E$ is the sum of all code lengths | $O(n + E)$ |
| `encode` | $O(m + B)$ for $m$ symbols and $B$ output bits | $O(m + B)$ |
| `decode` | $O(B)$ | $O(m)$ |

In the worst case the tree is a chain and $E$ is about $n^2/2$. Follow-up 6 shows that this needs counts that grow very fast.

**Variants:**

1. **Sorted counts:** Use two queues. The first holds the sorted counts, and the second holds the merged sums. Merged sums are created in non-decreasing order, because each merge takes the two smallest values left. The smallest value is therefore at the front of one of the two queues. Each merge takes $O(1)$ time, so the total is $O(n)$ time and $O(n)$ space.
2. **Codes from lengths only:** Sort the symbols by length and then by name. Give the first symbol the code 0. For each next symbol, add 1 and then append zeros up to its length. If the number no longer fits in its length, no prefix code has these lengths. This costs $O(n \log n + E)$ time. The lengths are the same as in the Huffman tree, so the cost is the same.

**Follow-ups:**

1. **Code table:** Walk the tree from the root. Append `0` for a step to the left and `1` for a step to the right, and store the bits at each leaf. I keep my own stack, because a recursive walk would pass Python's default limit of 1000 calls on a chain of 1,200 symbols.
2. **Encoding and decoding:** To encode, join the codes of the symbols. To decode, start at the root and follow the bits. At a leaf, output its symbol and go back to the root.
   - Symbols sit only at leaves, so no code is the start of another code.
   - After each complete code the walk is at a leaf, and it cannot be at a leaf earlier. The first code is therefore read correctly, and the same holds for the rest of the bits by induction.
   - Bits that stop at an inner node are not a complete text, so the code raises `ValueError`.
   - One flipped bit can change many later symbols, because the walk can lose the code boundaries. Real formats add a checksum.
3. **When it is the best choice:** For known counts, no other prefix code with one code per symbol uses fewer bits in total. It has three limits.
   - It spends at least one bit on every symbol. With a symbol of probability 0.99 and one other symbol, the entropy is about 0.08 bits per symbol, but Huffman spends 1 bit.
   - It ignores context. A model that looks at the previous symbols can do much better on ordinary text.
   - It needs the counts first, so a plain encoder reads the text twice and must send the table. For a stream I would cut the data into blocks and build one table for each block. Adaptive Huffman coding is the other choice. Both sides update the same tree after each symbol, so no table is sent, but each symbol costs more work.
4. **Arithmetic coding:** It maps the whole text to one number in an interval, so a symbol can cost a fraction of a bit. It gets closer to the entropy, and it works well with a model that changes after each symbol. It needs more arithmetic for each symbol than a table lookup, and its precision needs care. With two or more symbols, the Huffman average is below the entropy plus 1 bit, so the gap matters most when one symbol dominates. In example 1 the entropy is about 2.22 bits per symbol and Huffman gives 2.24, so arithmetic coding would gain very little.
5. **Proof:** Give the two steps under "Why it is optimal". Name the swap first, and then the replacement by one symbol.
6. **Longest code:** With $n$ symbols a code has at most $n - 1$ bits for $n \ge 2$. The total count $W$ also limits it.
   - Follow the path from a deepest leaf up to the root, and call the weights $p_0, p_1, \ldots, p_L$.
   - When $p_{k-1}$ was merged, every other node in the heap weighed at least as much. The later sibling of $p_k$ is one of those nodes or a sum of them, so it weighs at least $p_{k-1}$.
   - Hence $p_{k+1} \ge p_k + p_{k-1}$, with $p_0 \ge 1$ and $p_1 \ge 2$. So $W \ge F_{L+2}$, where $F$ is the Fibonacci sequence with $F_1 = F_2 = 1$.
   - If $W$ is below $2^{64}$, then $L$ is at most 91, because $F_{94}$ is already larger than $2^{64}$.
7. **A real file:** Store the code lengths and rebuild the codes with variant 2. Pack the bits into bytes, and store the number of symbols or an end marker. Otherwise the padding bits of the last byte could be read as extra symbols. A fast decoder reads several bits at once and looks them up in a table.

**Pitfalls:**

- **Comparing nodes in the heap:** Equal weights make Python compare the next part of the entry. Put a counter there.
- **One symbol:** The walk gives an empty code. Every text would then encode to nothing, and its length would be lost.
- **No symbols:** Taking the root from an empty heap raises `IndexError`.
- **Ending the decode too early:** Check at the end that the walk is back at the root.
- **Testing exact codes:** Ties allow several correct trees. Test the cost, the prefix rule and the round trip.
- **Sorting only once:** A list sorted at the start is not enough on its own, because each new parent has to find its place again. Variant 1 solves this with a second queue.
- **Confusing the cost with the height:** The goal is the smallest weighted sum of depths. It is not the smallest height.

**How to say it in the interview:**

1. "Rare symbols can afford long codes, so they should be deep in the tree."
2. "I will join the two lightest nodes again and again. A heap gives me the two lightest nodes in logarithmic time."
3. "I will document the node first: a weight, a symbol for leaves, and two children for inner nodes."
4. "I add a counter to each heap entry, so ties never compare two nodes."
5. "The build takes $n \log n$ time. The code table is a walk from the root that collects bits."
6. "Decoding works without separators because symbols are only at the leaves."
7. "I will check one symbol, no symbols, equal counts, and a round trip on a short text."
8. "Huffman is the best prefix code for known counts. For a dominant symbol or changing statistics I would look at arithmetic coding."
