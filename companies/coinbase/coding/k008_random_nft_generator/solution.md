# k008 solution: Generate random NFTs without duplicates

**Clarifying questions:**

- Is an NFT defined only by its attribute values, or does a token id also count?
- What should happen when the caller asks for more NFTs than exist?
- How large can the number of combinations be, compared with `count`?
- Is 60/40 a chance for each pick, or an exact share of the final collection?
- Does the result need a seed, so that a test can repeat it?

**Brute force:** List every combination with a depth-first search, shuffle the list, and take the first `count` items. A set is not needed, because the search visits each combination once.

```python
def all_nfts(attributes):
    names, result, chosen = list(attributes), [], {}

    def visit(i):
        if i == len(names):
            result.append(dict(chosen))      # copy, since chosen keeps changing
            return
        for value in attributes[names[i]]:
            chosen[names[i]] = value         # the next value overwrites this one
            visit(i + 1)

    visit(0)
    return result
```

Let $A$ be the number of attributes and $T$ the number of combinations. The listing takes $O(T \cdot A)$ time and memory. This is the version that the source keywords point to, and it is a good first answer when $T$ is small. The recursion depth equals $A$, so `solution.py` uses `itertools.product`, which gives the same order without recursion.

A second simple method draws a random NFT, checks a set of used NFTs, and draws again after a repeat. It is fast while few NFTs are used. When $u$ NFTs are used, the expected number of draws for the next one is $T / (T - u)$. Taking all $T$ therefore needs about $T \ln T$ draws.

**Optimal approach:** Number the combinations from 0 to $T - 1$ and never build the list. The number of an NFT works like a car odometer. Each attribute is one wheel, and the wheel for an attribute with $m$ values has $m$ positions. Repeated `divmod` by the attribute sizes turns a number back into its values. Different numbers give different NFTs, so the task becomes "pick `count` different numbers from $[0, T)$".

Floyd's method picks those numbers with exactly `count` draws:

1. Let `top` run from $T - \text{count}$ to $T - 1$.
2. Draw a number from 0 to `top`, with both ends included.
3. If the number is already chosen, take `top` itself. It must be new, because every earlier pick is smaller than `top`.
4. Shuffle at the end. Floyd's method gives a uniform set, but the order of its picks is not uniform.

The library call `rng.sample(range(T), count)` does the same job when $T$ fits in `sys.maxsize`. Python raises `OverflowError` for a longer range, so the code uses its own version.

**Why it is optimal:** The output holds `count` NFTs with $A$ values each, so writing it already takes $\Omega(\text{count} \cdot A)$ steps. After the input check, which reads each listed value once, the method matches that bound in expectation. Here one arithmetic step on $T$ counts as constant time.

The result is also uniform. Floyd's set is uniform by induction. Suppose that the first $j$ picks form a uniform $j$-subset of the first $n$ numbers, and that the next `top` is $n$. A set of size $j + 1$ that contains `top` arises from one $j$-subset, with $j + 1$ of the $n + 1$ draws (`top` itself or one of the $j$ old picks). A set without `top` arises from $j + 1$ different $j$-subsets, with one draw each. Both kinds have the same probability, which is $\frac{j+1}{(n+1)\binom{n}{j}}$.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `generate_unique_nfts` | $O(S + \text{count} \cdot A)$ expected | $O(\text{count} + S)$ besides the output |
| `list_all_nfts` | $O(S + T \cdot A)$ | the output |
| `generate_nfts` | $O(S + \text{count} \cdot S)$ | $O(S)$ |
| `NFTMinter.mint` | $O(S)$ per call | up to $A$ new nodes per call |
| `generate_unique_quota_nfts` | $O(\text{count} \cdot A + V \cdot S)$ expected | $O(\text{count} + S)$ besides the output |

Here $S$ is the total number of listed values, and $V$ is the number of values of the split attribute. The quota function checks the input again for each of these $V$ values, which gives the term $V \cdot S$. When $T$ has many digits, each arithmetic step also costs time that grows with the number of digits.

**Variants:**

**Weighted by chance:** Picture the unused NFTs on a line, where each one covers a length equal to its weight. A random integer point on that line picks an NFT with the correct probability. The line is too long to build, so the code walks down one attribute at a time.

- For a prefix of chosen values, the total weight below it is the prefix weight times the weight sums of the remaining attributes. This is a product, so it needs no listing.
- The code stores the issued weight for each prefix that it has used. The unused weight below a prefix is the total minus the issued weight.
- At each attribute, the code steps over the values until the point falls inside one of them. After it picks an NFT, it adds the weight of that NFT to every prefix on the path.

A used NFT has an unused weight of 0, so the walk cannot choose it. No retry is needed. Integer weights keep every sum exact.

For the collection in the question, the total weight is $(60 + 40) \cdot 3 = 300$. After gold with a cap is issued, the unused weight is 240. Gold keeps $180 - 60 = 120$ of it, so the next pick is gold with probability 0.5.

A shorter interview answer is `rng.choices` for each attribute plus a set of used NFTs, with a retry after a repeat. It has the same distribution, because a pick that ignores used NFTs is the same as a pick among the unused ones. It becomes slow when the used NFTs hold most of the weight. State this limit and offer the walk as the improvement.

**Weighted as an exact split:** Compute the number of NFTs for each value with largest-remainder rounding. Then fix that value and solve the base problem on the other attributes. The groups cannot share an NFT, because they differ on the split attribute. Shuffle the joined list at the end.

**Repeats allowed:** Pick each attribute on its own and skip the uniqueness check.

**One at a time:** `NFTMinter` keeps the prefix weights between calls. The weighted function is a loop over `mint()`.

**Follow-ups:**

1. **No duplicates:** Each combination has one number, and the numbers are different. The minter reaches the same goal because a used NFT has no weight left. In the retry version, the set must hold a hashable key, such as a tuple of values in a fixed attribute order. A dictionary cannot go into a set.
2. **60/40 weighting:** I first ask which reading is meant. Chances call for the weighted walk or for weighted draws with a retry. An exact share calls for the split.
3. **$10^{40}$ combinations:** Listing no longer works. The number-based method stores only the chosen numbers, and Python integers hold values of that size. In a language with 64-bit integers, I would draw each attribute separately and keep a set of used tuples.
4. **Almost every NFT requested:** The retry method slows down here. Floyd's method still makes `count` draws. When $T$ fits in memory, listing and shuffling is also a good choice, because `count` is close to $T$.
5. **Values that cannot appear together:** With few combinations, I filter during the depth-first search and cut a branch as soon as it breaks a rule. With many combinations and mild rules, I draw, reject an NFT that breaks a rule, and draw again. The valid count is no longer a simple product, so I cap the retries and report a clear error. Exact counting for general rules is hard, but rules that involve only neighboring attributes can be counted with dynamic programming.
6. **Several servers:** I put a unique constraint in the database on a canonical key of the values. A server inserts the NFT and draws again after a conflict. Another choice is to draw the whole shuffled list once, store it, and hand out positions with an atomic counter.
7. **A fair public draw:** `random.Random` is predictable once enough outputs are known, so it does not fit a sale with money at stake. I would use `random.SystemRandom` or the `secrets` module for private draws. For a public proof, I would publish a hash of the seed and of the attribute list before the sale, and reveal the seed afterward. A verifiable random function is stronger, because the seller cannot test many seeds before publishing one.
8. **Testing:** I check exact facts first: the length, no repeats, valid values, the error cases, and a full draw that equals the full list. Then I use a small collection, list the exact probability of each result, and compare it with observed frequencies under a fixed seed and a wide tolerance.

**Pitfalls:**

- Weights and uniqueness pull against each other. When all 6 NFTs of the example are taken, gold and blue have 3 each, whatever the weights are. Raise this point before the interviewer does.
- A retry loop without a `count > T` check never ends.
- The depth-first search needs a copy of the current choice at each leaf of the search. Without the copy, every list entry is the same dictionary.
- Shuffling matters after Floyd's method and after the exact split. Without it, early positions in the result are biased.
- Rounding each share on its own can give a wrong total. For a 50/50 split of 3, Python's `round(1.5)` gives 2 twice, so the total is 4.
- Float weights such as 0.6 make the subtraction of issued weight inexact. Integers avoid this.
- A value listed twice in one attribute would create two equal NFTs with different numbers. The code rejects such input.

**How to say it in the interview:**

1. "An NFT is one value per attribute, so the number of different NFTs is the product of the list sizes. I will raise an error when the request is larger than that."
2. "The direct solution lists all combinations with a depth-first search, shuffles them, and takes the first `count`. It is correct, and it costs time and memory for every combination."
3. "I can avoid the list. Each combination has a number, and I can turn a number into an NFT with repeated division. I now need only `count` different random numbers."
4. "For the 60/40 attribute, I want to check whether you mean a chance per pick or an exact share. With chances, uniqueness will pull the final share away from 60/40 as the gold ones run out."
5. "For chances, I start with weighted draws and a set. If the used NFTs hold most of the weight, I track the issued weight for each prefix, so each draw succeeds the first time."
6. "I will test a full draw, one more than a full draw, a zero count, and the frequencies on a tiny collection with a fixed seed."
