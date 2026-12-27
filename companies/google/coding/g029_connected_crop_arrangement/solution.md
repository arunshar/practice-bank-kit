# g029 solution: Connected crop arrangement on a grid

**Clarifying questions:**

- Does "connected" mean four-way adjacency only, so diagonal contact does not count? The record says yes.
- Do the counts always add up to N times M, and can a count be 0? I assume the sum matches, and I allow zeros.
- Is any valid layout accepted, or does the interviewer want compact regions? The record says any layout works.
- What should happen on bad input, such as a sum that does not match? I raise an error.
- For the variant, which edges of the two squares touch, and how are they offset? I support the two layouts in the record, top-aligned side by side and left-aligned stacked.

**Brute force:**

Try every assignment of crops to cells by backtracking, and check connectivity with a BFS for each crop at the end. The number of assignments is the multinomial coefficient $\binom{NM}{c_1, \dots, c_K}$, which can reach $K^{NM}$. Each check costs $O(NM)$, so the total is exponential. It only works for grids of about ten cells, and the test file uses it there as a reference.

**Optimal approach:**

The key insight is that a run of consecutive cells along a path is always connected. So I need one path through the field that visits every cell exactly once, where each step moves to an edge neighbour. Such a path is called a Hamiltonian path.

A rectangle has an easy Hamiltonian path, the snake order (also called boustrophedon order). Row 0 goes left to right, row 1 goes right to left, row 2 goes left to right again, and so on. The last cell of each row sits directly above the first cell of the next row, so every step moves to a neighbour.

I walk the snake and hand out crops in order. The first count[1] cells get crop 1, the next count[2] cells get crop 2, and so on. Crop i owns one unbroken stretch of the path, and each step inside that stretch moves to an edge neighbour. That makes every crop a connected group, with no search and no backtracking.

**Why it is optimal:**

The output has $NM$ cells, and any algorithm must write every one of them. So $\Omega(NM)$ time is a lower bound, and the snake fill meets it with one pass and constant work per cell. The algorithm also never fails. Every count vector that sums to $NM$ gets a valid layout, so a rectangle never has an infeasible input.

**Complexity:**

Time is $O(NM + K)$, which is linear in the output size plus the length of the count list. Extra space is $O(1)$ beyond the $O(NM)$ output grid if the snake is generated on the fly. My code builds the path list, which costs $O(NM)$ extra space, and that is fine for an interview.

**Variants:**

**Two square gardens:** The same idea works once I find one Hamiltonian path through the combined shape. For the top-aligned side-by-side layout, A covers columns $0$ to $N-1$ and B covers columns $N$ to $N+M-1$. Both squares contain row 0, so the cells $(0, N-1)$ in A and $(0, N)$ in B touch. I walk A so that the walk ends at its top-right corner $(0, N-1)$. To do this, I take a snake that starts at $(0, N-1)$ and moves left along row 0, and then I reverse it. Next I step right into $(0, N)$, which is B's top-left corner, and walk B with a normal snake. The stacked layout is the transpose of the side-by-side layout, so I build the side path and swap row and column in every cell. The fill step does not change. A crop that straddles the seam stays connected, because the seam is one ordinary step of the path. Time is $O(N^2 + M^2)$.

Other offsets need more care. Suppose the squares touch along only part of an edge and the touching cells are not corners. A grid is bipartite, like a chessboard. A Hamiltonian path through a square with an odd number of cells must start and end on the majority colour. So a path cannot always end at an arbitrary boundary cell, and the snake trick may not apply directly. I would say this out loud and confirm the layout before coding.

**Follow-ups:**

**Follow-up 1 (why connected):** Each crop owns a contiguous segment of the path, and consecutive path cells share an edge. A BFS from the first cell of the segment reaches every later cell of the segment by following the path, so the crop is one group.

**Follow-up 2 (two squares):** I first ask how the squares touch. Then I build a single path across both squares that crosses the shared edge exactly once, at a pair of corner cells. The top-aligned and left-aligned cases both have such a corner pair, and the code covers both.

**Follow-up 3 (the crossing cell):** The crossing is the step from the last cell of A's walk to the first cell of B's walk. I chose A's walk so that it ends next to B's first cell, which is why I reverse A's snake. My test uses counts [2, 5, 6] on the 2 by 3 shape, so crop 2 covers the last two cells of A and the first three cells of B. It stays connected through the seam.

**Follow-up 4 (test plan):** I test K = 1 (the whole field is one crop), all counts equal to 1, a 1 by M row and an N by 1 column, a crop with count 0, both variant layouts, and a large 300 by 400 grid. A seeded random test checks hundreds of random grids and counts with an independent BFS checker.

**Follow-up 5 (infeasible inputs):** A rectangle and the two aligned square layouts always have an answer, because a Hamiltonian path exists for every size. For an arbitrary shape the answer can fail to exist. Take a plus-shaped area of five cells, which is a center cell with four one-cell arms. Counts [1, 4] work, because crop 1 takes one arm. Counts [2, 3] fail. Two arms never touch, so crop 1 must take the center and one arm, and then the other three arms lose their only link to each other. When a shape has a Hamiltonian path, the same fill works. When it does not, the general problem is a partition problem, and I would fall back to search with pruning.

**Pitfalls:**

- A plain row-major order (every row left to right) breaks connectivity. The jump from the end of one row to the start of the next row is not an edge step.
- Off-by-one errors in the snake direction can repeat or skip a cell. A test that checks the path covers every cell exactly once catches this.
- Forgetting to validate that the counts sum to the area leads to an index error or a partly empty grid.
- A count of 0 must not break the loop or shift later labels.
- In the variant, a careless walk of A ends at the bottom-right corner when N is odd. That cell does not touch B's first cell, and the crop that spans the seam becomes disconnected.
- In the variant, the bounding box has cells outside both squares, so the output must mark them clearly (I use 0).

**How to say it in the interview:**

1. "Any valid layout is fine, so I want a construction, not a search. If I list the cells in an order where each step moves to a neighbour, then any run of consecutive cells is connected."
2. "The snake order gives me that for a rectangle. Even rows go left to right and odd rows go right to left, and each row ends right above the start of the next row."
3. "I fill crops in that order, so crop i takes the next count[i] cells. Each crop is a contiguous run of the path, so each crop is connected. The cost is $O(NM)$ time, which matches the output size."
4. "I will code it, then check a 1 by M row, K = 1, all ones, and a zero count."
5. "For two squares, I ask how they touch. For the aligned layouts I walk A so that it ends at the corner next to B, then step across and snake through B. The stacked case is a transpose."
6. "If the touching cells were not corners, a chessboard colouring argument shows the path endpoint is constrained, so I would confirm the layout before going further."
