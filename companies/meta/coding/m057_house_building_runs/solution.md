# m057 solution: Longest run of houses after each build

**Clarifying questions:**

- What is the input format, and do I return one number per build or only the final one? I assume a list of positions and one number per build.
- Can a position repeat? I treat a repeat as a build that changes nothing.
- Is the street length known, and can positions be negative or very large? I assume any integer, so I use a dictionary and no fixed array.
- Do houses ever get removed? The base problem only adds houses. Variant 3 covers removal.

**Brute force:** After each build, sort all the houses and scan them for the longest group of neighbors. With $n$ builds this costs $O(n^2 \log n)$ time and $O(n)$ memory. For $10^5$ builds that is far too slow.

**Optimal approach:** Keep the houses in a dictionary that maps a position to a run length. Keep that length correct only at the two ends of each run.

The key insight is that a new house at an empty lot $p$ can touch at most two runs. One run ends at $p - 1$ and the other starts at $p + 1$. The new house reads both runs at an end, where the stored length is correct. Three steps handle a build:

1. Read `left`, the length stored at $p - 1$, and `right`, the length stored at $p + 1$. A missing entry counts as 0.
2. The joined run has length `left + 1 + right`. Write it at $p$, at $p - \text{left}$ and at $p + \text{right}$.
3. Raise the best length if the joined run is longer, and append the best length to the answer.

The best length never falls, because a build never breaks a run. One integer is therefore enough to hold it.

For `[5, 9, 6, 8, 7]`, the runs before the last build are 5 to 6 and 8 to 9. The house at 7 reads 2 on each side, so the joined run has length 5.

The source suggests union-find, which also works. Each house is a node, each group stores its size, and a build unites the new house with its built neighbors:

```python
def longest_with_union_find(positions: list[int]) -> list[int]:
    parent: dict[int, int] = {}
    size: dict[int, int] = {}

    def find(x: int) -> int:
        while parent[x] != x:
            parent[x] = parent[parent[x]]  # shorten the path as we walk
            x = parent[x]
        return x

    best, answer = 0, []
    for p in positions:
        if p not in parent:
            parent[p], size[p] = p, 1
            for neighbor in (p - 1, p + 1):
                if neighbor in parent:
                    a, b = find(p), find(neighbor)
                    if size[a] < size[b]:
                        a, b = b, a
                    parent[b] = a  # the smaller group joins the larger one
                    size[a] += size[b]
            best = max(best, size[find(p)])
        answer.append(best)
    return answer
```

I would offer union-find first if the interviewer hints at it. I would then point out that a street is a line, so the ends of a run are enough and no `find` is needed.

**Why it is optimal:** The output has $n$ entries, so any algorithm that writes the list takes $\Omega(n)$ time. The dictionary method takes $O(n)$ expected time, so it matches that bound in expectation.

**Complexity:** Each build does a constant number of dictionary operations. The total is $O(n)$ expected time and $O(n)$ memory. The union-find version makes $O(n)$ dictionary-backed operations and takes $O(n\,\alpha(n))$ expected time, where $\alpha$ is the inverse Ackermann function.

**Variants:**

1. **Return the run:** `longest_run_bounds_after_each_build` also stores the first position of the best run. Only the run that just changed can become the best one. It wins when it is longer, or when it ties and starts further left. The cost stays $O(n)$ expected.
2. **Last step with an exact length:** `last_step_with_exact_run` counts the runs that have exactly `length` houses. A build removes the left and right runs from that count and adds the joined run. The last step with a positive count is the answer. The time is $O(n)$ expected. Tracking only the longest run would be wrong, because a shorter run can have the exact length.
3. **Houses can be removed:** `Street` uses a segment tree, which is a binary tree where each node covers a block of lots. Each node stores the run at its left edge, the run at its right edge and its longest run. A parent's longest run is the best of its two children, or the run that crosses the middle. A change updates one path to the root, so it takes $O(\log L)$ time for $L$ lots. The memory is $O(L)$. The end-length dictionary does not support this case, because a removal in the middle of a run cannot find the ends.

**Follow-ups:**

1. **Two ways to store the runs:** The dictionary of end lengths takes $O(1)$ expected time per build and is short to write. Union-find takes $O(\alpha(n))$ amortized steps, and it can also answer which run a middle house belongs to. It also extends to a grid, where a group has no two ends. If the street length is known and small, a plain array with one empty lot of padding on each side replaces the dictionary and gives worst-case bounds.
2. **First step that reached `k`:** The answer list never decreases. A binary search for the first entry that is at least `k` takes $O(\log n)$ per question. If there are many questions, I would fill a table once with the first step for every length, and each question then takes $O(1)$. A `k` above the final longest run has no such step.
3. **Building a whole range:** Store the runs as separate intervals in a balanced search tree ordered by first position. A new range `[a, b]` absorbs every interval that overlaps it or touches it at `a - 1` or `b + 1`. Each interval is absorbed once at most, and each step adds one interval. The amortized cost is therefore $O(\log n)$ per step. The best length still never falls.
4. **Removal with huge positions:** If all operations are known in advance, collect the positions, sort them and give each one an index. Two neighbors in that order may not be next to each other on the street, so I would add one empty lot between positions that differ by more than 1. The segment tree from variant 3 then works on $O(n)$ lots. If operations arrive live, I would keep intervals in a balanced search tree and keep their lengths in a second ordered multiset. A build merges at most two intervals, a removal splits one, and each takes $O(\log n)$.
5. **Cases to check before submitting:** I would test an empty list, one house, a repeat in the middle of a run, and a house that joins two runs. I would also test a one-lot gap, negative positions if they are allowed, and houses built in sorted order at full size. The reports say that a partly passing assessment is risky, so hidden edge cases deserve a few minutes.

**Pitfalls:**

- Skipping the repeat check breaks the count. After building 1, 2 and 3, a second build at 2 reads the ends on both sides and can report a run that is too long.
- Lengths in the middle of a run go out of date. The code must read only the lots next to an empty lot, which are ends of runs.
- A repeated build still needs an entry in the result.
- A fixed Python list indexed by position fails quietly for a negative position, because Python counts from the end of the list.
- The bounds variant must update on a tie when the new run starts further left.

**How to say it in the interview:**

1. "Each step builds one house, and I return the longest group of neighbors after every step. Can positions repeat or be negative?"
2. "Rescanning after each build is quadratic or worse. I want constant work per build."
3. "A new house touches at most two runs, one on each side. I only need the length of each run at its ends."
4. "I read left and right, write left + 1 + right at both new ends, and update the best. Union-find also works, but a line does not need it."
5. "I will trace 5, 9, 6, 8, 7, where the last house joins two runs. Then I will check a repeat in the middle of a run."
6. "If houses can be removed, I would switch to a segment tree with the left run, the right run and the best run in each node."
