# u030 solution: Leftmost column with at least a one

The source tags this question with binary search and two pointers, and it gives no solution. The code, the proofs and the extra tests are my own work. Let $m$ be the number of rows and $n$ the number of columns.

**Clarifying questions:**

1. Do I get the whole matrix, or do I read cells through an object with a limit on the number of reads?
2. Is every row sorted, and may I rely on that without checking it?
3. Are the rows sorted among themselves? I assume that they are not.
4. Can the matrix be empty, and are all rows the same length?
5. Is one side much larger than the other?

**Brute force:** Go through the columns from left to right, and read every cell of a column. Return the first column that holds a 1. The time is $O(mn)$ and the extra space is $O(1)$. This method does not use the sorted rows at all.

**Optimal approach:** Start at the top right cell and walk.

1. If the cell is 1, its column holds a 1. Only columns further left can improve the answer, so move one step left.
2. If the cell is 0, everything to its left in the same row is also 0. This row cannot improve the answer, so move one step down.
3. Stop when the walk leaves the matrix on the left or at the bottom.

The key insight is that each read removes a full column or a full row from the search. The walk moves left exactly when it finds a 1, so the last column where it saw a 1 is `col + 1`. If the walk never moved left, `col + 1` equals $n$ and the answer is -1.

On Example 3, the walk reads (0,3)=1, (0,2)=0, (1,2)=1, (1,1)=0, (2,1)=1 and (2,0)=0. It ends with `col = 0`, so the answer is 1.

**Correctness:** Two facts hold before each read. Every column to the right of `col` holds a 1 in some row. No row above `row` has a 1 in column `col` or to its left. Both steps keep these facts true. At the bottom exit, no row has a 1 in columns 0 to `col`, so the answer is `col + 1`. At the left exit, column 0 holds a 1, so the answer is 0.

**Why it is optimal:** Consider a matrix that is all 0. A correct deterministic algorithm must read the last cell of every row. If it skips the last cell of row $r$, that cell could be 1. The row would still be sorted, every value that was read would be the same, and the answer would be $n - 1$. So at least $m$ reads are needed in the worst case. The walk uses at most $m + n - 1$ reads, which is less than $2m$ when $n \le m$. In that case the walk is within a factor of 2 of the lower bound. When $n$ is much larger than $m$, the walk can be far from the best method, and variant 2 handles that case.

**Complexity:** The walk makes at most $m - 1$ moves down and $n - 1$ moves left before its last read. This gives at most $m + n - 1$ reads, $O(m + n)$ time and $O(1)$ extra space. For the 100 by 100 limit, that is at most 199 reads. The base function also compares the length of every row, which costs $O(m)$.

**Variants:**

1. **Reads through an object:** `leftmost_column_from_reader` is the same walk. The base function wraps the matrix in a small reader and calls it.
2. **Few rows and very many columns:** `leftmost_column_wide` keeps `best`, the leftmost column found so far, and it starts at $n$. For each row, it first reads the cell in column `best - 1`. A 0 means that the row cannot improve the answer, so one read is enough. A 1 means that the first 1 of the row is in columns 0 to `best - 1`, and a binary search finds it. One row costs at most $1 + \lceil \log_2 n \rceil$ reads. With 3 rows and a million columns, the limit is 63 reads, while the walk can need 1,000,002.
3. **Which rows reach that column:** Find the column, then read that column once in every row. The time stays $O(m + n)$. These rows are also the rows with the most 1s, because a row whose first 1 is in column $c$ holds $n - c$ ones.

**Follow-ups:**

1. **Which method to choose:** Compare $m + n - 1$ with $m(1 + \lceil \log_2 n \rceil)$. For a square matrix the walk wins, because 100 by 100 gives 199 against 800 in the worst case. For a few very wide rows, the binary search wins. The code could compute both limits from the sizes and pick the smaller one.
2. **Random row order:** The binary search runs only when a row beats every earlier row. In a random order, row number $i$ beats all earlier rows with probability at most $1/i$. The expected number of searches is therefore at most $H_m = 1 + 1/2 + \dots + 1/m$, which is about $\ln m$. The expected number of reads is at most $m + H_m \lceil \log_2 n \rceil$. The worst case does not change. A test uses 64 rows where each row beats all earlier ones, and it confirms that the average over 200 shuffles is less than half of the reads in the given order.
3. **Unsorted rows:** A 0 now says nothing about the cells to its left. On an all-0 matrix, every cell must be read, because any skipped cell could be the only 1. The worst case is therefore $mn$ reads, and the column scan matches it. If each row is stored as bits in machine words, I can combine all rows with OR and look for the first set bit. This still reads all the data, but it handles 64 cells per word.
4. **Sorted columns too:** If values also never go down from top to bottom, the last row has a 1 in every column that holds a 1. One binary search on the last row gives the answer in $O(\log n)$ reads.
5. **Rows as a stream:** Keep only `best`. For each new row, check column `best - 1` and search to its left when it holds a 1, as in variant 2. The memory is one number, and the answer is correct after every row.
6. **Checking the order:** A full check reads all $mn$ cells, which costs more than the search itself. I would state sorted rows as a requirement of the function. The check belongs where the data enters the system, or in a debug mode.

**Pitfalls:**

1. Starting in the first column. A 0 there says nothing about the rest of its row, so the read removes no row and no column. The walk must start in the last column. The bottom right corner also works if the walk moves up in place of down, because the rows have no order.
2. Returning `col` in place of `col + 1`, or returning $n$ in place of -1 when there is no 1.
3. Going back to the last column for each new row. The cost then grows to $O(mn)$.
4. Letting the column index reach -1 and still reading. Python would then read the last column without an error.
5. Running a full binary search in every row without the first check. The answer is right, but rows that cannot help cost $\log n$ reads instead of one.
6. Forgetting the all-0 row in the binary search. Its first 1 is at position $n$, which is outside the row.

**How to say it in the interview:**

1. "I will confirm that each row is sorted, that the rows have no order among themselves, and whether reads are limited."
2. "The brute force scans column by column in $O(mn)$, and it ignores the sorted rows."
3. "I start at the top right. A 1 means that I can move left, and a 0 means that this row is finished, so I move down."
4. "Each step removes one row or one column, so I need at most $m + n - 1$ reads and constant space."
5. "I trace Example 3 by hand and get column 1. Then I check an all-0 matrix, which must return -1, and a 1 in column 0."
6. "If the matrix has few rows and a huge number of columns, I switch to a binary search per row, and one read first tells me whether the row can improve the answer."
