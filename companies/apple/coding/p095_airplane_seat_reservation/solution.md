# p095: Airplane seat reservation API in C style

**Clarifying questions:**

1. Do `isle1` and `isle2` only change the printed picture, or do they use up seat letters?
2. When the seat is taken and `canMove` is true, does any free seat do, or is there a preference?
3. May `reserveSeat` write the new label back into `seat`? How else does the caller learn it?
4. Which letters are valid, and is `I` skipped?
5. Can a reservation be cancelled, and can several threads call the API?

**Brute force:** Store one flag per seat. Parse the label and check the flag. When the seat is taken and moving is allowed, scan from the first seat until a free one appears. A call costs $O(R \cdot S)$ time for $R$ rows and $S$ seats, and the plane uses $O(R \cdot S)$ space. This is a fine first answer, because a plane here has at most $99 \cdot 26 = 2574$ seats.

**Optimal approach:** Keep the flags in one array, and use index $row \cdot S + seat$. Put that array at the end of the struct (a C99 flexible array member), so one `calloc` creates everything and one `free` releases it. Keep two extra numbers.

- `freeSeats` rejects a full plane at once.
- `first` marks a position before which every seat is taken. Seats are never cancelled, so `first` only moves forward.

To move a passenger, advance `first` past the taken seats and use the seat where it stops.

**Why it is optimal:** Each call reads a label of at most 3 characters. A request for a free seat takes $O(1)$ time. The index `first` advances at most $R \cdot S$ times in the life of the plane, so all moves together cost $O(R \cdot S)$. Creating the plane already costs that much. The space cannot drop below $R \cdot S$ bits in the worst case, because each of the $2^{R \cdot S}$ seat patterns must be told apart. The code uses one byte per seat, which is within a constant factor and easier to read.

**Complexity:** Creation and printing take $O(R \cdot S)$ time. A reservation takes $O(1)$ time, amortized over the life of the plane. The space is $O(R \cdot S)$.

## Parsing the label

1. Find the zero byte within the first 4 bytes, so the code never reads past the buffer.
2. Require 2 or 3 characters.
3. Require digits `0` to `9` before the last character, with no leading zero.
4. Look the last character up in the letter string. C does not promise that letters have consecutive codes.
5. Check the row and the column against the plane.

Steps 2 and 3 together make the row at least 1. A row of 0 would give a negative index. Python would silently read from the end of the list, and C would read outside the array.

## The C code

The real C is in `airplane.h` and `airplane.c`, and its tests are in `test_airplane.c`. Compile and run them from this folder:

```bash
cc -std=c11 -Wall -Wextra -Werror -pedantic airplane.c test_airplane.c -o "$TMPDIR/p095_test" && "$TMPDIR/p095_test"
```

Add `-g -fsanitize=address,undefined` to check memory use. `solution.py` is a Python model of the same rules, and it also holds the variants. The C code covers the base problem only.

**Variants:**

- **Aisle takes a letter:** Mark those positions as taken when the plane is built, and leave them out of the free count. The finders then need no extra test. The parser must still refuse the aisle letter.
- **Report the seat:** Return the label, or in C add an output argument `char out[4]`. Writing into `seat` also works, but a caller that passes a string literal would then crash.
- **Close seat:** Try row distances 0, 1, 2 and so on. Inside each distance, try column distances from 0 upward, lower row first and earlier letter first. The first free seat wins. This costs $O(R \cdot S)$ per move in the worst case. Check both bounds before indexing.

**Follow-ups:**

1. **Who owns the memory?** The caller of `createAirplane` owns the airplane and must pass it to `freeAirplane` once. `seat` belongs to the caller, and the function only reads it. No other function allocates.
2. **Why exactly once?** Freeing zero times leaks the memory. Freeing twice is undefined behavior, and it can corrupt the allocator so that a later allocation fails in an unrelated place. `freeAirplane` cannot set the caller's pointer to `NULL`, because it receives a copy. The caller should do that, or the API could take `Airplane **`. With nested allocations, free the children before the parent, and clean up the finished ones when a later `malloc` fails.
3. **Which seat did the passenger get?** The given signature cannot say, because it returns only 0 or -1. I would ask to add an output argument for the label.
4. **Cancellation:** On a cancel, clear the flag, add one to `freeSeats`, and set `first` to the smaller of `first` and the freed index. The result stays correct, but the amortized bound is lost. A 32-bit mask per row, with a mask of rows that still have room, finds the lowest free seat quickly again.
5. **Threads:** Two threads can both see a seat as free and both return success. Put one mutex in the struct and hold it for the whole check and write. A plane is small, so one lock is enough. An atomic compare-and-swap per seat also works, but `freeSeats` and `first` then need care. Nobody may call `freeAirplane` while another thread still uses the plane.

**Pitfalls:**

- Calling `strlen` on a buffer that may have no zero byte.
- Using `atoi`, which accepts `4x` and leading spaces.
- Accepting row 0, which turns into a negative index.
- Allocating one array per row and then forgetting to free some of them.
- Scanning for another seat when the plane is full, or when the requested label is invalid.
- Trusting `rows * seats` without limits, which can overflow an `int`.

**How to say it in the interview:**

1. "Let me confirm the aisle arguments, the choice of another seat, and whether the caller needs to know it."
2. "I will store one flag per seat in one block with the struct, so one `free` releases everything."
3. "The parser is the risky part. I will bound every read by 4 bytes and check row and letter before indexing."
4. "Reserve checks the label, then the free count, then the flag, and only then looks for another seat."
5. "A forward-only index makes moves cheap over time, since nothing is cancelled."
6. "I will test bad labels, a taken seat with and without moving, and a full plane."
