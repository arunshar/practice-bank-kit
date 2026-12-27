# c023: Rewrite an unclear C++ function

**Kind:** coding | **Topic:** dynamic programming on 1-D arrays and grids | **Roles:** SWE | **Level:** not stated | **Round:** online assessment, 60 min | **Reported month:** Feb 2026 (fuller report), Sep 2026 (earlier summary) | **Mentions:** 1

**Source:** a reported Citadel interview (Feb 2026). An earlier short summary of the same report gave Sep 2026, so the month is in conflict and I keep both. The fuller report gives the signature, a list of the tricks and one example. It rates the question as easy. It does not reproduce the original code. The three listings below are practice stand-ins that I wrote with the same kinds of tricks.

## Problem

The assessment gives you one C++ function, `root_node(std::vector<int> output)`. It is 30 lines or more and it is hard to read on purpose. The report describes these kinds of noise:

- Some variables have misleading names or do nothing useful.
- `std::pow` and `std::distance` appear where simple arithmetic would do.
- Bit shifts replace ordinary comparisons.
- `constexpr` constants hide plain numbers, and some arithmetic uses `std::numeric_limits<int>::digits`.
- The code has nested loops, a `std::find_if` call and a last `for` loop that tests `ff * ff == leaf`.
- Names such as `node`, `edge`, `leaf` and `vertex` suggest that the code works on a graph.

You have three jobs:

1. Read the function and say in one sentence what it computes.
2. Rewrite it so that a teammate understands it at first sight. It must return the same number for every valid input.
3. Make it efficient. A separate listing of the same question calls it a performance refactoring.

This is the first practice listing, which is about 30 lines long. It is also in `listing.hpp`.

```cpp
int root_node(std::vector<int> output) {
    constexpr int kDepth = 1 << 5;
    constexpr double kBranch = 2.0;
    constexpr int kMask = (kDepth >> 5) - 1;
    int left_child = kMask;
    int heap_size = static_cast<int>(std::distance(output.begin(), output.end()));
    int parity = heap_size & 1;
    long long checksum = kMask;
    std::vector<int> visited(output.size(), kMask);
    for (auto node = output.begin(); node != output.end(); ++node) {
        int level = static_cast<int>(std::distance(output.begin(), node));
        int right_child = *node;
        checksum += static_cast<long long>(std::pow(kBranch, level % 5)) * right_child;
        for (int parent = level + 1; parent < heap_size; ++parent) {
            int weight = static_cast<int>(std::pow(output[parent], kBranch - 1.0));
            int gap = weight - right_child;
            int sign = gap >> (kDepth - 1);
            gap &= ~sign;
            visited[level] ^= (visited[level] ^ gap) & -(visited[level] < gap);
        }
        int carry = visited[level];
        left_child += (carry - left_child) & -(carry > left_child);
    }
    parity ^= static_cast<int>(checksum & 1);
    if (parity > 1) {
        left_child = ~left_child;
    }
    return (left_child << 1) >> 1;
}
```

In `solution.py`, write `root_node(output)`, which returns the same number as this listing. The second function there, `leaf_node(output)`, belongs to the section Variants. For the full exercise, write the C++ version too and compare it with `listing.hpp`.

If you want an honest drill, do not read Assumptions before your attempt. The report names the hidden computation, and I moved that spoiler there.

## Examples

The first row comes from the source, which gives only the `root_node` value. The `leaf_node` value on that row and all other rows are mine. I ran the C++ listings on each row.

| `output` | `root_node` | `leaf_node` (see Variants) |
|---|---|---|
| `[1, 5, 3, 6, 4]` | 5 | 7 |
| `[4, 9, 2, 6, 11, 3]` | 9 | 14 |
| `[12, 8, 5, 1]` | 0 | 0 |
| `[7, 7, 7]` | 0 | 0 |
| `[]` | 0 | 0 |
| `[6]` | 0 | 0 |
| `[3, 10, 1, 5]` | 7 | 11 |
| `[0, 1000000000, 0, 1000000000, 0, 1000000000]` | 1000000000 | 3000000000 |

## Constraints

The source states no limits. These are my choices for practice.

- The list holds 0 to 200,000 integers.
- Each value lies between 0 and 1,000,000,000.
- The listing is too slow for the longest lists, and your version should handle them quickly.

## Variants

The source reports no variants. I added two for practice.

- **A second listing:** Do the same three jobs for `leaf_node`. It looks like the first function, but it computes something else.

```cpp
long long leaf_node(std::vector<int> output) {
    constexpr int kDepth = 1 << 5;
    constexpr double kBranch = 2.0;
    long long subtree = 0;
    int pivot = output.empty() ? 0 : output.front();
    for (auto node = output.begin(); node != output.end(); std::advance(node, 1)) {
        int level = static_cast<int>(std::distance(output.begin(), node));
        int gap = static_cast<int>(std::pow(kBranch, level & 0)) * (*node - pivot);
        subtree += gap & ~(gap >> (kDepth - 1));
        pivot ^= pivot ^ *node;
    }
    return subtree;
}
```

- **A third listing:** This is another stand-in for `root_node`, with more of the tricks that the fuller report names. Read it, predict its result for `[2, 8, 1, 5]`, and rewrite it. It is in `listing_second.hpp`.

```cpp
inline int root_node(std::vector<int> output) {
    constexpr int kWidth = std::numeric_limits<int>::digits;
    constexpr int kStep = kWidth / kWidth;
    int leaf = kWidth - kWidth;
    for (auto node = output.begin(); node != output.end(); ++node) {
        auto vertex = std::find_if(node, output.end(), [node](int edge) {
            return (static_cast<unsigned>(edge - *node) >> kWidth) != 0u;
        });
        for (int edge = 0; edge < std::distance(node, vertex); ++edge) {
            int gap = *(node + edge) - static_cast<int>(std::pow(*node, kStep));
            leaf ^= (leaf ^ gap) & -static_cast<int>(static_cast<unsigned>(leaf - gap) >> kWidth);
        }
    }
    for (int ff = 0; ff <= leaf / std::max(ff, kStep); ++ff) {
        if (ff * ff == leaf) {
            return ff * ff;
        }
    }
    return leaf;
}
```

## Follow-ups

The report gives no spoken follow-ups. The first seven are likely ones that I wrote. The last four come from hints and advice in the fuller report, turned into questions by me.

1. How do you show that your version returns the same numbers as the original?
2. Which lines of the listing are risky in C++, even when the answer is right?
3. Would you change the function's signature?
4. How much faster is your version, and why?
5. How would you also return the two positions that produce the answer?
6. The values now arrive one at a time and never stop. What changes?
7. The list is split over several machines. How do you combine their results?
8. Show your cleanup in stages, not only the final version. What do you do in each stage?
9. What does `static_cast<unsigned>(a - b) >> 31` return, and when is it wrong?
10. The list is empty. What does your rewrite do?
11. A last loop tests `ff * ff == leaf`. Can you delete it? Which input would you try first?

## Assumptions

**Spoiler:** This list names the hidden computation.

1. **What the function computes:** The report says that the function returns the largest rise from a low value to a later value, or 0 if there is none. It calls this the best profit from buying and selling a stock, with one price per day.
2. **One trade or many:** The fuller report settles this as at most one trade for `root_node`. `leaf_node` is my own variant, and it covers any number of trades with at most one share held.
3. **No trade:** Making no trade is allowed, so the answer is never negative. Empty and one-element lists return 0.
4. **Ties:** Equal prices give a profit of 0. Buying and selling on the same day also earns 0, so it never changes the answer.
5. **Same day in `leaf_node`:** You may sell and buy again on the same day.
6. **Bad input:** The Python functions raise `ValueError` for a value that is not an integer, for a boolean, and for a value outside 0 to 1,000,000,000. The C++ functions state the range as a precondition and do not check it.
7. **Return type:** `root_node` keeps its `int` result, because one profit fits in 32 bits here. `leaf_node` returns `long long`, because a sum of profits may not fit.
8. **Names:** The report does not say whether the function must keep its name. The Python model keeps the given names so that the tests can find them. The C++ rewrite in `clear_version.hpp` uses clear names.
9. **Empty input:** The report's suggested rewrite reads the first element without a check, so it is not safe on an empty list. My versions return 0.
10. **The last loop:** The original loop body is not shown, so I cannot confirm the report's claim that it is dead code. In my third listing both ways out return the same number.
11. **Reconstruction:** All three listings are mine. None of them is confirmed to match the original code.
