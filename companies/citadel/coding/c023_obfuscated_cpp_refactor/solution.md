# Solution for c023: Rewrite an unclear C++ function

The source does not reproduce the original code, so the listings are mine. The example `[1, 5, 3, 6, 4]` with result 5 comes from the source, and it is correct. The other examples are mine. The hidden computation, the best profit from buying and selling a stock, comes from the report. Entry c005 covers the harder trading rules.

**Clarifying questions:**

- Must the name and signature stay the same, or can I update the callers?
- Must I keep the behavior for every input, or only for a documented range?
- Are there tests or sample inputs that I can run against the original?
- Does speed matter more than readability here? In this problem one version gives both.
- Which C++ standard and compiler flags does the project use?

- What should the function return for an empty list?

**Brute force:** The listing is itself the brute force. For each day it tries every later day, so it needs $O(n^2)$ time. It also allocates an array of $n$ values that it never needs, and it copies the input.

**How to read the listing:** Replace each trick with its plain meaning, and delete what cannot affect the result.

| Code in `root_node` | Plain meaning |
|---|---|
| `kMask` | It is 0, because `32 >> 5` is 1. |
| `kDepth - 1` | It is 31, the position of the sign bit. |
| `std::distance(begin, end)` | It is the size of the list. |
| `std::pow(output[parent], kBranch - 1.0)` | It is `output[parent]` to the power 1, so it is the price. |
| `gap &= ~(gap >> 31)` | It is `max(gap, 0)`. The shift gives all ones for a negative number and all zeros otherwise. |
| `v ^= (v ^ gap) & -(v < gap)` | It is `v = max(v, gap)`. |
| `left_child += (carry - left_child) & -(carry > left_child)` | It is `left_child = max(left_child, carry)`. |
| `checksum`, `parity`, `if (parity > 1)` | This is dead code. `parity` is the XOR of two single bits, so it is 0 or 1 and the branch never runs. |
| `(left_child << 1) >> 1` | It changes nothing in the allowed range. |

One double loop remains. With price $p_i$ on day $i$, it computes

$$\max\Bigl(0,\; \max_{i<j}\,(p_j - p_i)\Bigr)$$

That is the best profit from one purchase and one later sale.

**Optimal approach:** The key insight is to look at the sale instead of the purchase. If you sell on day $j$, the best purchase is the lowest price up to day $j$. One variable can hold that lowest price while you walk through the list. The other variable holds the best profit so far.

```cpp
int max_single_trade_profit(const std::vector<int>& prices) {
    if (prices.empty()) return 0;
    int lowest = prices.front();
    int best = 0;
    for (int price : prices) {
        best = std::max(best, price - lowest);
        lowest = std::min(lowest, price);
    }
    return best;
}
```

A second form is just as good. It lowers `lowest` when `price <= lowest`, and otherwise it tries the sale. A price that sets a new low cannot give a positive profit that day, so skipping the sale loses nothing. This form still needs the empty check before it reads the first element.

The loop keeps this invariant: after day $j$, `lowest` is the minimum of $p_0,\dots,p_j$ and `best` is the best profit among sales up to day $j$. The next day either improves `best` with a sale at that price or leaves it alone, so the invariant holds until the end.

**Why it is optimal:** Any correct method must read all $n$ prices when $n \ge 2$. Take a list where every price is 5, so the answer is 0. Suppose the method never reads day $i$. If $i \ge 1$, change that price to 6. If $i = 0$, change it to 4. The true answer is now 1, but the method sees the same values and still returns 0. So it needs at least $n$ reads in the worst case, and $O(n)$ time matches that bound. The same argument works for `leaf_node`.

**Complexity:**

| Function | Time | Extra memory |
|---|---|---|
| `root_node` listing | $O(n^2)$ | $O(n)$ |
| `leaf_node` listing | $O(n)$ | $O(n)$ for the copied input |
| Both rewrites | $O(n)$ | $O(1)$ |

**Variants:**

- **`leaf_node`:** `level & 0` is 0, so the `std::pow` call returns 1. The line `pivot ^= pivot ^ *node` sets `pivot` to the current price. The loop therefore adds $\max(0, p_i - p_{i-1})$ for each day.
- **What it means:** This sum is the best total profit from any number of trades. A trade from day $a$ to day $b$ earns the sum of the daily changes between them. Trades that do not overlap use each daily change at most once, so no plan can beat the sum of the positive changes. Holding a share exactly on the rising days reaches that sum.
- **Rewrite:** `max_total_profit` in `clear_version.hpp` is one loop with `std::max`. The time bound was already linear, so the gain is clarity, no input copy and no floating-point call.
- **Third listing:** It computes the same number as `root_node`, so the same rewrite replaces it. `kWidth` is `numeric_limits<int>::digits`, which is 31 for a 32-bit `int`. The `std::find_if` call stops at the first later price below the start price. That stop is safe, because a sale past such a day does better if you buy on that cheaper day. The `leaf ^= ...` line is `leaf = std::max(leaf, gap)`. For `[2, 8, 1, 5]` the result is 6.
- **Its last loop:** It returns `ff * ff` only when `ff * ff == leaf`, and otherwise the code returns `leaf`. Both are the same number, so you can delete the loop. The rest of the listing still takes $O(n^2)$ time in the worst case, on a rising list.

**Follow-ups:**

1. **Same numbers as the original:** I keep the old function and write tests before I change anything. The tests cover empty, single, equal, falling and extreme inputs. Then I run random lists through both versions and compare. `test_clear_version.cpp` does this with 20,000 lists. Tests raise confidence, and the algebra in the table above gives the actual argument.
2. **Risky lines:** Right-shifting a negative `int` is implementation-defined before C++20. The final `left_child << 1` overflows once the answer passes $2^{30}-1$, so the listing breaks just above the allowed range. A subtraction of two `int` values can overflow if prices may be negative and large. `std::pow` works on `double`, which holds every 32-bit integer exactly but not every 64-bit one. `std::max` and `std::min` say the same thing with none of the shift problems.
3. **Signature:** I would take `const std::vector<int>&`, because the function only reads the list. Ordinary calls still compile. In C++20 I would consider `std::span<const int>`, which also accepts arrays. I would rename the function and leave the old name as a short forwarding function until the callers move.
4. **Speed:** The gain comes from replacing $n(n-1)/2$ steps with $n$ steps, so it grows with $n$. On this Mac with `-O2` and 20,000 random prices, one run took about 15 ms for the listing and about 0.01 ms for the rewrite. I would measure again on the target machine before quoting a number.
5. **Positions:** Store the day of `lowest` next to its price. When `best` improves strictly, save that day and today. A strict comparison keeps the earliest sale day among ties, and the caller needs a clear answer for "no trade".
6. **Endless stream:** Nothing changes in the logic. Keep `lowest` and `best` in a small object, update them for each price, and read `best` at any time. Each update takes $O(1)$ time.
7. **Several machines:** Each machine returns the lowest price, the highest price and the best profit for its part. To join a left part $L$ and a right part $R$, take the larger of both profits and $\mathrm{high}_R - \mathrm{low}_L$. The join is associative, so the parts can combine in a tree if they stay in time order.
8. **Cleanup in stages:** First I rename the variables and keep the logic. Second I remove code that cannot affect the result, and I say why. Third I replace the bit tricks with `std::max` and `std::min`. Last I replace the double loop with one pass. I run the old and new versions against each other after each stage, so a mistake is easy to locate. The report passes on a tip to use stages so that a fast answer does not look copied. I would not do anything just to steer how a grader judges authorship. I use stages because each one can be tested, and I write my own work.
9. **The shift trick:** It returns 1 when `a - b` is negative and 0 otherwise, so it reads as `a < b`. It assumes a 32-bit `int`. It is wrong when `a - b` overflows, and signed overflow is undefined behavior in C++. A very negative `a` with a large positive `b` causes this, for example.
10. **Empty list:** My rewrite checks `empty()` and returns 0. The short form that starts with `prices.front()` has undefined behavior on an empty vector. I would ask what the callers expect.
11. **The last loop:** I would not delete it until I have read what it returns. I would try inputs whose answer is a perfect square, such as `[1, 5]` with answer 4 and `[1, 10]` with answer 9. The report's example answers 5, which is not a square, so it never reaches the inside of the test. If the loop returns something other than `leaf`, then it is part of the behavior and my rewrite must keep it.

**Pitfalls:**

- Do not trust the names. `root_node`, `left_child` and `visited` suggest a tree, but the data is a flat list.
- Do not return the highest price minus the lowest price. The sale must come after the purchase, and `[9, 1, 4]` gives 3.
- Do not start `lowest` at 0. A list of positive prices would then look like a free purchase.
- Do not delete the `parity` branch on a hunch. Show first that it cannot run.
- Do not call a loop dead because one example skips it. Pick an input that enters it.
- Do not read `std::pow` or `numeric_limits<int>::digits` as real math before you check the values. Here they stand for a plain value and the number 31.
- Do not tune the old loop nest line by line. Work out what the function returns, then write it again from that sentence.
- Do not let a negative result through for a falling list. The listing clamps each gap at 0.
- Do not return an `int` total for many trades. The last example already needs 3,000,000,000.
- Do not polish the tricks one by one and keep the double loop. The quadratic time is the main cost.

**How to practice (from the fuller report):**

- Collect about six short and confusing C++ functions of 10 to 50 lines. For each one, say what it returns for a given input in under five minutes.
- When a function takes a `vector<int>` and returns an `int`, test three guesses early. They are the best single-trade profit, the largest subarray sum and the largest difference. The report says that the profit problem is the most common hidden target, and I cannot confirm that.
- Drill the three passes on each function. Rename first, then remove dead code, then collapse the loops.

**How to say it in the interview:**

1. "I will treat this function as a black box first. I will write a few tests on small lists so that I can compare later."
2. "The names suggest a tree, but the input is a flat list. I will ignore the names and follow what reaches the return value."
3. "These two values never affect the result, and these shifts are just `max`. What is left is a double loop over an earlier and a later value."
4. "So this is the best profit from one purchase and one later sale. Is that the reading you expect?"
5. "For each sale day I only need the lowest earlier price. One pass with two variables replaces the double loop, so time drops from quadratic to linear."
6. "I will run both versions on random lists, then mention the shift and overflow risks in the original and the signature change that I suggest."

**Files and checks:** `solution.py` is the Python model. `clear_version.hpp` holds the real C++ rewrite, `listing.hpp` and `listing_second.hpp` hold the practice listings, and `test_clear_version.cpp` compares them. I compiled the C++ test with `c++ -std=c++17 -Wall -Wextra` and it passed with no warnings. It also passed with the undefined-behavior sanitizer switched on.
