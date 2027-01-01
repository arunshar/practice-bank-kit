# u125: Final prices with a discount from the next lower or equal price

**Clarifying questions:**

- Does an equal price count as a discount? It does, because the rule is lower than or equal.
- Does the discount use the original price of the later item? It does.
- Do I take the first match or the lowest price? The source says the first match.
- What exact output format does the grader want? The source asks for the total and for the indices separated by spaces.

**Brute force:** For each item, walk to the right until the first price that is lower or equal. This takes $O(n^2)$ time and $O(1)$ extra space besides the output. With $n \le 500$ it makes at most $500 \cdot 499 / 2 = 124{,}750$ comparisons, so it passes the stated limits. In an online assessment you can submit it first and improve it after that.

**Optimal approach:** Turn the question around. When we reach item $j$, ask which earlier items get their discount from it. These are the items that still wait and whose price is at least `prices[j]`.

- Keep the waiting indices on a stack.
- For each new item $j$, pop while the top price is greater than or equal to `prices[j]`. Every popped item gets the discount `prices[j]`.
- Then push $j$.
- At the end, the indices on the stack never found a discount. They are the full-price items, and they are already in ascending order.

The prices on the stack strictly increase from bottom to top, because everything equal to or above the new price is popped before the push. So the items that the new price can serve are all at the top, and the first one that fails ends the search.

**Example trace:** For `[8,4,6,2,3]`, the stack holds indices.

| j | Price | Popped | Discounts given | Stack after |
|---|---|---|---|---|
| 0 | 8 | none | none | 0 |
| 1 | 4 | 0 | item 0 pays 8 - 4 = 4 | 1 |
| 2 | 6 | none | none | 1, 2 |
| 3 | 2 | 2, then 1 | item 2 pays 4, item 1 pays 2 | 3 |
| 4 | 3 | none | none | 3, 4 |

The final prices are 4, 2, 4, 2 and 3, the total is 15, and items 3 and 4 stay at full price.

**Why it is optimal:** An item leaves the stack at the first later price that is lower or equal, because it is compared as soon as such a price arrives. So each discount is the right one. Each index is pushed once and popped at most once, so the loop takes linear time. No method can skip a price in the worst case. Take the row 2, 4, 6, 8 and so on, where nothing is discounted. Lowering one unread price by 1 keeps the row increasing and lowers the total by 1. So $\Omega(n)$ reads are needed.

**Complexity:** The time is $O(n)$ and the extra space is $O(n)$ for the stack and the final prices. Writing the indices as text takes time and space proportional to the length of that string. With $n \le 500$, each index has at most 3 digits.

**Variants:**

1. **Per-item answer:** The same loop fills the list of final prices, and `final_prices` returns it. If only the total is needed, the list is not necessary. Start from the sum of all prices and subtract one discount for each pop. For more practice with the same pattern, the source names the public problems LC 496, LC 503 and LC 739.

**Follow-ups:**

1. **Total after each new item:** The loop already works from left to right, so it never needs the future. Add the new price to the total, and subtract it once for each popped item. The stack can hold prices here, because the indices are not needed. This takes $O(n)$ time in total. A single item can cost $O(n)$, but the cost averaged over all items is $O(1)$.
2. **The row is a circle:** Run the normal pass first. Then go through the row a second time with the stack that is left, and only hand out discounts. The check `waiting[-1] != j` stops an item from being its own discount when the walk comes back to it. In a circle, only an item whose price is lower than every other price stays at full price. If the lowest price appears twice, every item gets a discount. The time is still $O(n)$.
3. **Only strictly lower prices count:** Pop while the top price is strictly greater. The stack then never decreases from bottom to top, and it may hold equal prices. For `[10,1,1,6]` the final prices become 9, 1, 1 and 6.
4. **One million items:** The stack method makes at most one push and one pop for each item, so it handles this size. The brute force can need about $5 \times 10^{11}$ comparisons on a strictly increasing row, so it does not.

**Pitfalls:**

- Popping only on a strictly greater price breaks the equal-price rule. The row `[5,5]` is the shortest test for this. The right total is 5, and the wrong code gives 10.
- Looking for the lowest later price gives a different answer. For `[9,8,1]`, item 0 pays 9 - 8 = 1.
- Subtracting the final price of item $j$ instead of its original price is wrong. In `[10,1,1,6]`, item 0 pays 9, although item 1 ends at 0.
- The last item is easy to lose if the indices are collected only when something is popped. Read the stack at the end.
- Check the output format. The indices start at 0 and have one space between them.

**How to say it in the interview:**

1. "For each item I need the first later price that is lower or equal. Equal counts, so I will test that case."
2. "With 500 items the double loop is fast enough, and I can write it in a minute. A stack makes it linear."
3. "The stack holds the items that still wait for a discount. Their prices increase from bottom to top."
4. "A new price pays out every waiting item that costs at least as much, and then it waits itself."
5. "Whatever is left on the stack sells at full price, and the indices are already sorted."
6. "Each item is pushed once and popped at most once, so the time is linear."
