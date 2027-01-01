# a079 solution: matrix multiplication with tiling and coalesced access

**Clarifying questions:**

- What language and hardware should I target? The report confirms neither, and the GPU discussion changes with the platform.
- Are the matrices row-major, and may each row be padded to an aligned length?
- What are the data type and the typical sizes? `float32`, `float16` and `int8` need different tiles and different accumulators.
- Must the kernel handle sizes that are not multiples of the tile? I assume that it must.
- May I use a second matrix as output, or must the kernel also support `C += A x B`?

## Base problem

**Brute force:** Use three loops in the order `i, j, k`, and compute one dot product for each output entry. It takes $O(MKN)$ time and $O(1)$ extra space. It is correct, and it is the right first version to write. Its weakness is memory access. The inner loop walks down a column of `B`, so in row-major storage each step jumps a whole row ahead. When a row of `B` is longer than a cache line, neighboring steps land on different lines.

**Optimal approach:** The arithmetic stays the same, and only the order of the work changes. There are two separate ideas.

1. **Loop order:** Inside a tile, use the order `i, k, j`. Hold `A[i][k]` fixed, and add its products with row `B[k]` into row `C[i]`. Both rows are read left to right, so every byte of a loaded cache line is used.
2. **Tiling:** Split all three dimensions into pieces of size $T$. One step multiplies a $T \times T$ tile of `A` by a $T \times T$ tile of `B` into a $T \times T$ tile of `C`. It performs $T^3$ multiply-adds on only $3T^2$ values. When those values fit in fast memory, each loaded value is reused about $T$ times.

The order does not affect correctness. The tile ranges split each dimension without gaps or overlaps, so every triple $(i, k, j)$ is visited exactly once. Entry $C_{ij}$ therefore receives each of its $K$ products once.

**Why it is optimal:** The claim is about data movement for the standard algorithm, which computes all $MKN$ products. Strassen's method uses fewer multiplications on large matrices, so $MKN$ is not a lower bound for the problem itself.

Let fast memory hold $S$ values, and cut the run into phases of $S$ transfers. A phase can use at most $2S$ values of `A`, because at most $S$ were present at the start and at most $S$ arrived. The same limit holds for `B`. It also holds for the partial sums of `C`, which must either stay in fast memory or be written out. The Loomis–Whitney inequality says that these values allow at most $\sqrt{2S \cdot 2S \cdot 2S} = (2S)^{3/2}$ products in one phase. The run therefore needs at least

$$\frac{MKN}{2\sqrt{2}\,\sqrt{S}} - S$$

transfers. Tiling with $T = \sqrt{S/3}$ has about $MKN / T^3$ steps, and each step moves at most $4T^2$ values. That is about $4\sqrt{3}\, MKN / \sqrt{S}$ transfers when every dimension is at least $T$. The two expressions differ by a constant factor for large inputs, so no other order of the standard algorithm improves the growth rate.

**Complexity:** Time is $O(MKN)$, the output takes $O(MN)$ space, and the tiled loop needs $O(1)$ extra space. My code also stores the lists of tile ranges, which adds $O((M + K + N)/T)$ space. At the largest practice size there are $128^3 = 2{,}097{,}152$ multiply-adds.

**Floating-point error:** Python floats meet the `1e-6` limit inside the stated bounds. Each product is at most $10^6$ in size, and the unit roundoff is $u \approx 1.11 \times 10^{-16}$. To first order in $u$, the products add at most $128 \cdot 10^6 u$ and the partial sums add at most $\sum_{k=2}^{128} k \cdot 10^6 u$. The total is about $9.3 \times 10^{-7}$. The same argument fails for `float32`, so a GPU version needs a relative tolerance.

## Variants

**Variants:**

- **Thread-block model (`run_block_kernel`):** Each thread is a Python generator, and each `yield` is a block-wide barrier. The model runs one thread to its barrier before it starts the next one. The order is fixed, so an input that exposes a missing barrier fails in the same way on every run, while real hardware may hide the bug. A missing barrier can matter only when a block has more than one thread, and the second barrier also needs more than one reduction tile. Simulating it takes $O(T^2 \lceil M/T \rceil \lceil N/T \rceil \, T \lceil K/T \rceil)$ time.
- **Load count:** `A` is read once by each block column and `B` once by each block row. The total is $MK\lceil N/T \rceil + KN\lceil M/T \rceil$. For Example 1 with $T = 2$, that is $6 \cdot 1 + 6 \cdot 1 = 12$. With $T = 1$ it becomes $2MKN = 24$, which is the count for a kernel without shared memory.
- **Coalescing model (`coalesced_requests`):** It counts the different aligned segments that one warp touches. This is a simple model of the hardware rule. Real GPUs also split a line into sectors and have caches, which the model ignores.

## Follow-ups

**Follow-ups:**

**1. Tiling and thread mapping:** Give each thread block one $T \times T$ tile of `C`, and give each thread one entry of that tile. Write the coordinates down first, because the report says that this part confused the candidate.

| Quantity | Formula |
|---|---|
| output row of the thread | `row = blockIdx.y * T + threadIdx.y` |
| output column of the thread | `col = blockIdx.x * T + threadIdx.x` |
| element of `A` that the thread loads | `A[row][k0 + threadIdx.x]` |
| element of `B` that the thread loads | `B[k0 + threadIdx.y][col]` |
| products that the thread adds | `sA[threadIdx.y][t] * sB[t][threadIdx.x]` for `t < T` |

For each reduction tile that starts at `k0`, the threads load one tile of `A` and one tile of `B` into shared memory together. Then they wait, add their $T$ products into a register, and wait again. The thread writes its entry of `C` once at the end. Each loaded value serves $T$ threads, so global loads fall by a factor of about $T$.

This is a CUDA sketch. I have not compiled or run it.

```cpp
constexpr int T = 32;  // 32 x 32 = 1024 threads per block, 8 KiB shared memory

// lda, ldb and ldc are row lengths in elements, including any padding.
__global__ void matmul_tiled(const float* A, const float* B, float* C,
                             int M, int K, int N, int lda, int ldb, int ldc) {
  __shared__ float sA[T][T];
  __shared__ float sB[T][T];
  const int ty = threadIdx.y, tx = threadIdx.x;
  const int row = blockIdx.y * T + ty;
  const int col = blockIdx.x * T + tx;

  float sum = 0.0f;
  for (int k0 = 0; k0 < K; k0 += T) {  // the same trip count for every thread
    const int a_col = k0 + tx, b_row = k0 + ty;
    sA[ty][tx] = (row < M && a_col < K) ? A[(size_t)row * lda + a_col] : 0.0f;
    sB[ty][tx] = (b_row < K && col < N) ? B[(size_t)b_row * ldb + col] : 0.0f;
    __syncthreads();                   // both tiles are complete
    for (int t = 0; t < T; ++t) sum += sA[ty][t] * sB[t][tx];
    __syncthreads();                   // nobody still reads the old tiles
  }
  if (row < M && col < N) C[(size_t)row * ldc + col] = sum;
}
// Launch with grid (ceil(N / T), ceil(M / T)) and block (T, T).
```

**2. Sizes that are not multiples of the tile:** The grid uses a rounded-up number of blocks, so every output entry has exactly one thread. Some threads and some loads then fall outside the matrices.

- A load outside a matrix writes zero to shared memory. For a reduction index `k >= K`, both factors are zero, so the extra products add nothing.
- A thread outside `C` still loads its share, runs all loops and reaches all barriers. Its store is skipped by the guard.
- An early `return` for that thread would be wrong. Other threads may need the value that it loads, and a barrier that only part of a block reaches has undefined behavior.
- The CPU version clamps the end of each range with `min(start + T, length)`, which does the same job.

Zero padding is safe because the inputs are finite. A zero times an infinity would give a NaN, so a kernel that accepts infinities should clamp the loop over `t` instead.

**3. Coalesced loads and stores:** A warp is a group of 32 threads that run one instruction together. The memory system merges their accesses when they fall in the same aligned segment. In CUDA, `threadIdx.x` varies fastest inside a warp, so `tx` should move along a row of a row-major matrix.

- All loads and the store above follow this rule. With $T = 32$, one warp reads 32 neighboring floats, which are 128 bytes. That is one request when the row starts on a 128-byte boundary, and two when it does not.
- Padding each row to an aligned length keeps every row aligned. `cudaMallocPitch` does this.
- Swapping `tx` and `ty` in the address makes each lane read a different row. The warp then needs up to 32 requests for the same amount of data.
- Tiling and coalescing solve different problems. Tiling lowers the number of values loaded, and coalescing lowers the number of requests for each group of values. A direct kernel with this thread mapping already coalesces its loads of `B`, but it loads each value again for every output that needs it.

**4. Choice of tile size:** A larger tile gives more reuse, and it also uses more shared memory for each block, which can lower the number of blocks that run at once. Two `float32` tiles use $8T^2$ bytes, which is 2 KiB for $T = 16$ and 8 KiB for $T = 32$. A $32 \times 32$ block also reaches CUDA's limit of 1024 threads per block. I would measure 16 and 32 on the target device, and then unroll the loop over `t`. The tile of threads and the tile of data can also have different sizes.

**5. Barriers:** The first barrier sits between the load and the multiply. Without it, a thread can read a cell that its neighbor has not filled. The second sits between the multiply and the next load. Without it, a fast thread overwrites a cell that a slow thread still needs. The second barrier after the last reduction tile is not needed, because nothing overwrites shared memory after it. I removed each barrier from the Python model in turn, and the tests failed both times.

**6. Correct and faster:** I would test correctness against a simple CPU reference. The sizes should include 1, $T-1$, $T$, $T+1$ and very different values of $M$, $K$ and $N$. I would compare floats with a tolerance, because fused multiply-add changes the rounding. For speed, I would time after a warm-up run, synchronize before I read the clock, and report operations per second against the peak. A profiler shows whether the kernel waits on memory or on arithmetic. The vendor library is the fair final comparison.

**7. A target that is not a SIMT GPU:** The report does not name the device, so I would ask. Tiling still applies to any chip that has a small fast memory, because the lower bound above does not depend on threads. Coalescing and barriers are specific to GPUs. On an accelerator with a matrix unit, I would plan the tile around the size of that unit and its local memory, and I would overlap the next transfer with the current computation.

**Pitfalls:**

- Swapping `M` and `N` in the grid size works on square tests and fails on others.
- `[[0] * N] * M` makes every row the same list in Python.
- An unclamped tile end reads past the matrix.
- An early exit before a barrier breaks the block.
- A sum kept in global memory adds a load and a store for every step, so keep it in a register.
- Row length and column count differ when rows are padded, so compute addresses from the row length.
- Python timings say nothing about GPU speed, so do not claim a speedup from this code.

**How to say it in the interview:**

1. "I will write the three-loop version first and check it on a 2 by 3 times 3 by 2 example."
2. "The arithmetic is fixed at M times K times N, so the gains come from memory. Each value is reused many times, and I want those reuses to hit fast memory."
3. "I will tile all three dimensions and clamp the ends. Every triple is still visited once, so the result is unchanged."
4. "On a GPU, one block owns one output tile and one thread owns one entry. Let me write the four index formulas before the code."
5. "The threads load both tiles together, wait, multiply from shared memory, and wait again. The x index moves along a row, so each warp reads neighboring addresses."
6. "At the edges I load zeros, guard the store, and let every thread reach every barrier. Then I would measure tile sizes on the real device."
