# f049: Solution

The source gives only a short summary. Its tags name strings, hashing, two pointers and a sliding window. Let $n$ be the number of ingredients, $R$ the number of recipes, $m$ the length of one recipe and $M$ the total length of all recipes. I assume that no recipe is empty, so $R \le M$. Empty recipes add only $O(1)$ time each. Costs count name comparisons and hash steps, and names are short.

**Clarifying questions:**

- Must the names be direct neighbors, or are gaps allowed? The word "subsequence" is used for both, so I confirm this first with a small example.
- What does an empty recipe return? I assume `True`.
- Do I return one boolean per recipe, in input order? I assume yes.
- Can an ingredient repeat in the line or inside a recipe? I assume yes. Repeats are what make the problem hard.
- For $O(1)$ extra space, does the output count? I assume it does not.

**Brute force:** For each recipe, try every start position and compare name by name. One recipe costs $O(n \cdot m)$ time, and all of them cost $O(n \cdot M)$. It needs $O(1)$ extra space, so it is also the simple answer to follow-up 1.

**Optimal approach:** I build the answer in two steps. The first step is enough for one recipe, and the second handles all recipes in one pass.

*Step 1, one recipe (Knuth–Morris–Pratt).* Suppose that $k$ names match and the next one does not. The last $k$ ingredients are the first $k$ names of the recipe, so I already know them and do not need to read them again. The next possible start is the longest proper prefix of those $k$ names that is also their suffix. A small table built from the recipe alone stores this length for every $k$. The position in the ingredient list never moves back.

The recipe `a a b a a a c` has the table `0 1 0 1 2 2 0`. After `a a b a a a` matches and the next ingredient is `b`, the table says to keep 2 names. The name after them is `b`, so the match continues with 3.

*Step 2, all recipes (Aho–Corasick).* Running step 1 for each recipe reads the line $R$ times. I put all recipes into one trie, where each node is a prefix of some recipe. The current node is the longest prefix that ends at the current ingredient.

1. Each node has a fallback link to the longest proper suffix that is also a node. This is the table of step 1 for a trie. A breadth-first pass builds it, because a link points to a shorter prefix.
2. Each node also has a link to the nearest shorter recipe that ends at the same place. For example, `egg milk` links to `milk`.
3. For each ingredient, I follow fallback links until the name fits, and then I move down.
4. I walk the links of point 2 and mark each recipe as found. I stop at the first node that was marked before, because everything behind it was marked in the same walk.

`match_recipes` feeds the line into `RecipeStream` and stops early once every recipe is found.

**Why it is correct:** A recipe ends at the current ingredient exactly when it is a suffix of the names read so far. The current node is the longest suffix that is a prefix of some recipe, so a recipe that ends here is a suffix of the current node. The links of point 2 visit all of those recipes, from the longest to the shortest.

**Why it is optimal:** Take a line of $n$ copies of `a`. Let recipe 1 be `["b"]`, and let every other recipe hold 1 to $n$ copies of `a`. Suppose that a method skips one input name.

- If it skips an ingredient, that ingredient could be `b`, and the answer for recipe 1 would change to `True`.
- If it skips the name in recipe 1, that name could be `a`, and the answer would change to `True`.
- If it skips a name in another recipe, that name could be `c`, and the answer would change to `False`.

So a correct method reads all $n + M$ names of this input. The one-pass method matches this bound in expected time.

**Complexity:**

| Method | Time | Extra space |
|---|---|---|
| Brute force, all recipes | $O(n \cdot M)$ | $O(1)$ |
| Step 1 for each recipe | $O(R \cdot n + M)$ | $O(m)$ for the longest recipe |
| Step 2, one pass | $O(n + M)$ expected | $O(M)$ |

The matching depth rises by at most 1 per ingredient, and each fallback lowers it by at least 1. So $n$ ingredients cause at most $n$ fallbacks. The same argument along each recipe bounds the link building by $O(M)$. Each node is reported once, so reporting costs $O(M)$ in total, plus the sorting of the reported indices. That sort adds at most $O(R \log R)$ in the worst case, and `match_recipes` does not need it. Dropping it gives the clean bound in the table. The word "expected" comes from the dictionaries.

**Hashing as another option:** The guide names a prefix hash. Store a rolling hash of every prefix of the line. The hash of any window then takes $O(1)$ time. For each distinct recipe length, slide a window over the line and look up its hash in a dictionary of recipe hashes. This costs $O(L \cdot n + M)$ expected time for $L$ distinct lengths, plus the checks. Two different runs can share a hash, so I compare the real names on a hit. I prefer the trie because it needs no such check and works on a stream.

**Variants:**

1. **Gaps allowed:** Greedy matching works. If a recipe can be matched at all, taking the earliest ingredient for each name leaves the most ingredients for the rest. I keep a map from a name to the recipes that wait for it. Each ingredient removes its whole waiting list, and each recipe in it moves on to its next name. The total is $O(n + M)$ expected time and $O(R)$ extra space. The list must be removed before the recipes move on. Otherwise one ingredient could serve two equal names.
2. **Where it starts:** Step 1 returns `i - m + 1` when a match ends at position `i`. The code runs it once per recipe, so it costs $O(R \cdot n + M)$. The stream could also give this answer, because the first run to end is also the first to start for a fixed length.

**Follow-ups:**

1. **Constant extra space:** I first write the two-pointer brute force, because it is short and it meets the limit. Its worst case is $O(n \cdot m)$, for example many copies of `a` against `a a a b`. The two-way algorithm of Crochemore and Perrin (1991) is linear with a fixed number of variables. It cuts the recipe at a special point, compares the right part forward, and then compares the left part backward. A mismatch in the right part allows a shift by the number of names that matched there plus one. A mismatch in the left part allows a shift by the period of the recipe, or by a longer safe amount when the recipe does not repeat. The cut comes from the largest suffix under normal and reversed name order, so the names must be sortable. I rely on the published proof of its linear bound, and the tests check the read count on hard inputs. In an interview I would name it and explain the cut, and code it only if asked.
2. **Stream:** `RecipeStream` never looks back, so it stores only the trie and one current node. The memory is $O(M)$ and does not grow with the stream. The time per ingredient is $O(1)$ on average over the stream, but one ingredient can cause up to $m$ fallbacks. If each step needs a strict limit, I would store the full next-node table, which costs more memory. The two-way method does not fit a stream directly, because it reads the left part backward. It would need a buffer of the last $m$ ingredients.
3. **Several threads:** I split the start positions into parts. Each worker owns the runs that start in its part, and it reads up to $m - 1$ names past the border. No run is missed at a border. The inputs and tables are read-only, and only the main thread joins the partial answers, so no lock is needed. The other split gives each worker some of the recipes, which is simpler but reads the line many times. In standard CPython, threads do not speed up this pure Python loop because of the global interpreter lock. I would use processes there, or threads in Java or C++. A stream has a natural order, so I would run one matcher per group of recipes and send every ingredient to all of them.
4. **Many ingredient lists:** The trie and its links depend only on the recipes. I build them once and share them as read-only data. Each list needs its own current node and its own found flags. `RecipeStream` holds both parts together, so I would split it into two classes.
5. **Changing recipes:** I would prepare the ingredient list this time. A suffix automaton of the line takes $O(n)$ expected time and space with dictionaries. Each new recipe is then answered in $O(m)$ expected time, whatever $n$ is. A suffix array is simpler to explain, and it answers in $O(m \log n)$.
6. **Any order:** Only the counts matter now. I slide a window of length $m$ and keep a count per name, so one recipe costs $O(n + m)$ expected time. Question f038 in this bank is this problem on characters.
7. **Tests:** I test a normal case, a run at each end, an empty recipe, an empty line, a recipe longer than the line and repeated recipes. I add overlapping starts such as `a a b` with `a b`, and recipes that are suffixes of other recipes. I then compare random inputs over two names with the brute force, because a small alphabet causes many partial matches.

**Pitfalls:**

- **Restarting without going back:** A single pointer that resets to 0 on a mismatch misses `a b` in `a a b`.
- **Joining names into one string:** `["ab", "c"]` and `["a", "bc"]` both become `abc`. Even with a separator, a name could contain the separator.
- **Missing the shorter recipes:** In the trie, `milk` also ends when `egg milk` ends. Checking only the current node loses it.
- **Using sets:** A set of names ignores both order and neighbors.
- **Slicing in the constant-space version:** `ingredients[i:i+m]` copies $m$ names, so it is not $O(1)$ extra space.
- **Borders between workers:** Without the extra $m - 1$ names, a run that crosses a border is lost.

**How to say it in the interview:**

1. "Let me confirm with an example. For flour, egg, milk, the recipe flour, milk is false because egg sits between them. Is that right?"
2. "The direct way tries every start for every recipe. It uses constant extra space, and it can take $n$ times $m$ steps for one recipe."
3. "On a mismatch, I already know the names that I just matched. A small table from the recipe tells me how much of the match I can keep, so I never move back in the line."
4. "With many recipes, I put them in one trie with the same kind of fallback links. One pass over the line then answers all of them, in time proportional to the input."
5. "This already works on a stream, because the state is one node. For constant space, I go back to two pointers, and I can name the two-way algorithm for linear time."
6. "I will test an overlap such as a, a, b with a, b, a recipe that is the end of another recipe, an empty recipe and a recipe longer than the line."
