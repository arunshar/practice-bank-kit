# p095: Airplane seat reservation API in C style

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** not stated | **Round:** phone screen, 45 minutes | **Reported:** Jan 2026 | **Mentions:** 1

**Source:** a reported Apple interview (Jan 2026). The report gives the four signatures, the reservation rules and two seat labels. It gives no full input and output pair.

## Problem

Model the seats of one airplane and write these four C functions.

```c
Airplane *createAirplane(int rows, int seats, int isle1, int isle2);
void printAirplane(Airplane *airplane);
void freeAirplane(Airplane *airplane);
int reserveSeat(Airplane *airplane, char seat[], int canMove);
```

- `createAirplane` builds an airplane with `rows` rows of `seats` seats. `isle1` and `isle2` describe the two aisles, and the report keeps that spelling.
- `printAirplane` shows the airplane.
- `freeAirplane` releases it.
- `reserveSeat` returns 0 on success and -1 on failure.
  - `seat` is a 4-byte buffer that holds a label such as `4B` or `5H`.
  - A valid and free requested seat is reserved.
  - When the requested seat is taken and `canMove` is true, the function reserves another valid free seat.
  - It rejects invalid row or seat labels, and it rejects any request on a full airplane.

The language of the report is C. The practice files use Python names for the same calls:

| C | Python |
|---|---|
| `createAirplane` | `create_airplane(rows, seats, aisle1, aisle2)` returns an `Airplane` |
| `printAirplane` | `print_airplane(plane)` prints the text that `format_airplane(plane)` returns |
| `freeAirplane` | `free_airplane(plane)` |
| `reserveSeat` | `reserve_seat(plane, seat, can_move)` returns 0 or -1, and `seat` is a `str` |

An `Airplane` also offers two read calls for tests. `is_taken(row, letter)` says whether a seat is reserved, and `free_seats()` returns the number of free seats.

## Examples

**From the source:** the seat labels `4B` and `5H`.

**Example 1 (mine):**

```
plane = create_airplane(5, 8, 2, 6)
reserve_seat(plane, "4B", 0)  ->  0
reserve_seat(plane, "4B", 0)  -> -1    (taken, and moving is not allowed)
reserve_seat(plane, "4B", 1)  ->  0    (the passenger gets 1A)
reserve_seat(plane, "5H", 0)  ->  0
reserve_seat(plane, "6A", 1)  -> -1    (there is no row 6)
reserve_seat(plane, "4I", 1)  -> -1    (there is no seat I)
```

**Example 2 (mine), the printed form:** `.` is free, `X` is taken and `|` is an aisle. The row number is right-aligned in two characters.

```
plane = create_airplane(2, 4, 2, 0)
reserve_seat(plane, "1B", 0)
print_airplane(plane)

   A B | C D
 1 . X | . .
 2 . . | . .
```

**Example 3 (mine), a full airplane:**

```
plane = create_airplane(1, 2, 1, 0)
reserve_seat(plane, "1A", 0)  ->  0
reserve_seat(plane, "1A", 1)  ->  0    (the passenger gets 1B)
reserve_seat(plane, "1A", 1)  -> -1    (full)
```

## Constraints

The report shows none. The limits below are my choices.

- `rows` is from 1 to 99, because a 4-byte buffer holds two digits, one letter and the ending zero byte.
- `seats` is from 1 to 26.
- Each aisle value is from 0 to `seats - 1`. Variant A allows the value `seats` too.

## Variants

The report shows no variants. These three are mine. They cover points that the report leaves open.

- **A, the aisle takes a letter:** `create_airplane_with_aisle_columns(rows, columns, aisle1, aisle2)` reads each non-zero aisle value as the 1-based position of an aisle among `columns` letter positions. That letter is not a seat, and a request for it fails. An airplane with no seat left is invalid.
- **B, report the seat:** `reserve_and_report(plane, seat, can_move)` follows the rules of `reserve_seat`. It returns the label of the reserved seat, or `None` on failure.
- **C, move to a close seat:** `reserve_nearest_seat(plane, seat, can_move)` returns a label or `None`. A moved passenger gets the free seat with the smallest row distance. Ties go to the smallest column distance, then the lower row, then the earlier letter.

```
Variant A (mine): create_airplane_with_aisle_columns(1, 5, 3, 0) prints
   A B | D E
 1 . . | . .
"1C" -> -1

Variant C (mine): 3 rows of 3 seats, 2B is taken
reserve_nearest_seat(plane, "2B", True)  ->  "2A"
```

## Follow-ups

1. Who owns each piece of memory that the API allocates? (from the source)
2. Why must `freeAirplane` release each allocation exactly once? (from the source)
3. How does the caller learn which seat a moved passenger received? (mine)
4. What changes when a reservation can be cancelled? (mine)
5. What breaks when two threads reserve seats at the same time, and how do you fix it? (mine)

## Assumptions

- **Seat letters:** Letters are consecutive capitals from `A`, and no letter is skipped. Some real airlines skip `I`.
- **Label format:** A label is a row number from 1 with no leading zero, followed by one capital letter. Lower case, spaces, signs and non-ASCII digits are invalid.
- **Aisles in the base problem:** The value `k` draws an aisle after the k-th seat. The value 0 means no aisle. Aisles only affect printing. The two values may come in either order, and equal values draw one aisle.
- **Which other seat:** The base problem takes the free seat in the lowest row, and then the earliest letter.
- **The buffer:** `reserveSeat` does not change `seat`.
- **Invalid label with `canMove`:** The call fails. It does not pick a seat for a bad request.
- **`canMove`:** Any non-zero value is true.
- **Bad dimensions:** C returns `NULL`, and Python raises `ValueError`. Bools and non-integers also raise `ValueError` in Python.
- **No airplane:** `reserveSeat(NULL, ...)` returns -1, and printing or freeing `NULL` does nothing. Python treats `None` the same way.
- **After free:** Using a freed airplane is undefined behavior in C. The Python model raises `ValueError`, and it also raises on a second free.
- **Bad read call:** `is_taken` raises `ValueError` for a row or letter that is not a seat.
