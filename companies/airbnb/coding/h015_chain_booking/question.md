# h015: Chain booking with the most cascading reservations

**Metadata:** kind coding | topic graph traversal, topological order and union-find | roles SWE | level untagged | round onsite coding and tech screen, 45 minutes | reported month Aug 2026 (last asked 3 Aug 2026), also Jun 2026 | mentions 2 (low frequency) | difficulty medium (source label)

**Source:** This is a reported Airbnb interview (Aug 2026). The full question page was available. It shows one input without an output. The function names, the other examples and the limits are this bank's choices.

## Problem

Every listing sits at a point on a flat map and has a chain radius. You receive `listings`, where `listings[i] = [x, y, r]`. The point `(x, y)` is the position of listing `i`, and `r` is its chain radius.

Booking a listing sets off a chain. Every other listing within distance `r` of it is booked as well. Each listing booked this way then does the same with its own radius, and the chain runs until it adds nothing new.

You make exactly one booking yourself. Return the largest number of listings that can be booked at the end, and count the one you picked.

Write these two functions:

```python
def chain_size(listings, start): ...       # listings booked when you pick `start`
def max_chain_bookings(listings): ...      # the best result over every pick
```

The interviewer gives you no test harness, so you also write your own tests.

## Examples

**Example 1 (input from the source, output worked out by this bank):** `[[1, 2, 3], [5, 2, 2], [3, 4, 1]]` gives `2`. Listing 0 is about 2.83 away from listing 2, and its radius is 3, so picking listing 0 books both. Listing 1 is 4 away from listing 0 and about 2.83 away from listing 2, so it takes no part.

The other examples are this bank's.

**Example 2:** `[[0, 0, 5], [3, 4, 0]]` gives `2`. The distance is exactly 5, and that counts as within the radius. Picking listing 1 books only itself.

**Example 3:** `[[0, 0, 1], [1, 0, 1], [2, 0, 1]]` gives `3` from any pick.

**Example 4:** `[[0, 0, 5], [4, 3, 4], [4, -3, 4], [6, 0, 0]]` gives `4`. Listing 0 books listings 1 and 2, and both of them reach listing 3, which still counts once.

**Example 5:** `[[0, 0, 9], [100, 0, 1], [101, 0, 1], [102, 0, 1]]` gives `3`. The largest radius is not the best pick here.

## Constraints

The source says only that the inputs are small. This bank uses these limits.

- There are up to 200 listings in the base problem.
- `x`, `y` and `r` are whole numbers, and `r >= 0`.
- Coordinates may be negative.

## Variants

The source shows no variants. This one is the bank's extension.

1. **Say which listing to pick:** Write `best_first_booking(listings)`, which returns `(start, booked)`. `start` is the position of the best pick, and `booked` is the ascending list of all positions that end up booked. Example 4 gives `(0, [0, 1, 2, 3])`, and example 5 gives `(1, [1, 2, 3])`.

## Follow-ups

The first follow-up comes from the source. The others are this bank's practice questions.

1. Make it faster for a larger input, for example 2,000 listings. Write `max_chain_bookings_fast(listings)` with the same result as the base function. The source accepts a spoken answer here if the simple version works.
2. Would it be enough to merge listings into groups whenever one reaches another?
3. What is the smallest number of picks that books every listing?
4. You may make two picks, or `k` picks. What is the largest number of booked listings?
5. A new listing appears. How do you update the answer without starting again?
6. There are 100,000 listings with small radii. Which step becomes the problem, and what do you do?

## Assumptions

1. **Distance:** It is the straight-line (Euclidean) distance. The source states this in its notes.
2. **Touching:** A listing at a distance of exactly `r` is booked. The source states this too.
3. **Radius 0:** The listing books itself and every listing at the same point.
4. **Same position:** Two entries at one point are two separate listings, and each one counts.
5. **Empty input:** `max_chain_bookings` and `max_chain_bookings_fast` return `0`. `best_first_booking` returns `None`.
6. **Tie-break:** `best_first_booking` returns the smallest position among the best picks.
7. **Availability:** Every listing is free at the start, and a chain booking never fails.
8. **Bad input:** The functions raise `ValueError` for an entry that does not have exactly three values, for a value that is not an `int` (a boolean included), and for a negative radius. `chain_size` also raises it when `start` is not an `int` from `0` to `len(listings) - 1`.
