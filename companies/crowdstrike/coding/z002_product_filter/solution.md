# z002 solution: Filter a product list with one category and price rule

**Clarifying questions:**

- Does "match the category" mean any shared tag, or all of the rule's tags? The source says any shared tag.
- Is the comparison case-insensitive for the tags on both sides?
- Are the price bounds inclusive, and are the two bounds one test or two?
- What happens when the rule has no test that is on?
- Is an empty tag list the same as a missing one?
- Should the output keep input order and repeated ids?

**Brute force:** For each product, compare every product tag with every rule tag and fold the case each time. Then check the price. With $n$ products, $C_p$ product tags and $R$ rule tags, this takes $O(n + C_p R)$ tag comparisons. With 500000 tags on each side, that is $2.5 \times 10^{11}$ comparisons.

**Optimal approach:** Prepare the rule once, before looking at any product.

1. Fold the case of the rule tags and put them in a set.
2. Build a list that holds only the tests that are on.
3. For each product, run those tests and join them with `all` for `AND` or `any` for `OR`.

The key insight is that the rule never changes during the pass, so its tags need to be prepared only once. A second point makes the code short. Python's `all([])` is `True` and `any([])` is `False`, which is exactly the stated behavior when no test is on.

**Why it is optimal:** A correct method must read every product and, in the worst case, every tag. Suppose the price test is on and a method never reads one product's price. Changing that price can change the answer, and the method cannot notice. The same argument applies to a tag that is never read when no other tag matches. So the worst-case work is at least proportional to $n + C$, where $C$ counts all tags. The solution meets this bound, with expected constant time for each set lookup, because a tag has at most 100 characters.

**Complexity:** Time is $O(n + C)$ expected, since each tag is folded and looked up at most once. In characters, the time is linear in the total tag length. Extra space is $O(R)$ for the rule's tags, plus the output list.

**Variants:**

- **Program form:** `run_filter` parses the JSON text, calls `filter_products`, and returns the ids as JSON. A JSON `null` becomes `None`, so it turns the test off.
- **Several rules:** `filter_by_rules` turns each rule into a product test once. It joins the results with `all` or `any`. With $k$ rules, each product runs at most $k$ tests, and each test looks at that product's tags. This extension is mine and was not reported.

**Follow-ups:**

1. **Many rules on one catalog:** Build an index once, from each folded tag to the set of product positions. Also keep the products sorted by price, so two binary searches find a price range. `AND` intersects the two candidate sets and `OR` unites them. Then sort the positions to restore input order. A query costs time in the size of the candidate sets, and putting m matches back in order costs $O(m \log m)$. A rule that matches almost everything can therefore be slower than one pass. Updates to the catalog must also update both structures.
2. **Stream:** The test for one product needs no other product. Keep the prepared rule in memory and emit each matching id as it arrives. A JSON Lines input avoids parsing one huge array. For parallel work, split the input into numbered blocks and join the results by block number to keep order.
3. **Nested rules:** Model a rule as a tree. Leaves are category or price tests, and inner nodes are `and`, `or` and `not`. Build one test function from the tree. A very deep tree needs an explicit stack, because Python's default recursion limit is 1000. The meaning of a node with no children must be written down.
4. **Unicode:** `casefold` is stronger than `lower`. For example, it treats the German sharp s like "ss". It does not apply locale rules such as the Turkish dotless i. It also does not make composed and decomposed accents equal. If that matters, normalize both sides with `unicodedata.normalize` and agree on the form.
5. **Testing:** Cover each operator with zero, one and two tests on. Cover both bounds exactly, a bound of 0, an empty rule tag list, mixed case and repeated ids. Then compare against a slow and obvious version on many random small inputs.

**Pitfalls:**

- `if low:` skips a bound of 0. Use `is not None`.
- `if tags:` treats an empty list like `null`, which changes the answer.
- Treating `minPrice` and `maxPrice` as two tests gives wrong results under `OR`.
- Starting with a `True` flag for both operators breaks `OR`.
- Folding only one side of the comparison misses matches.
- Returning a set loses the input order and the repeated ids.

**How to say it in the interview:**

1. Restate the task: one rule, up to two tests, joined by `AND` or `OR`, with ids in input order.
2. Ask about no test on, an empty tag list, inclusive bounds and letter case.
3. Name the slow method that compares all tag pairs, and give its cost.
4. Prepare the rule once, then make one pass over the products.
5. State the time and space cost, and why every product and tag may need to be read.
6. Walk through example 1, then name the tests for a bound of 0 and an empty list.
