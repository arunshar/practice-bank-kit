# s060: Validate store coordinates with the fewest geocoding calls

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** SWE | **Level:** untagged | **Round:** coding (45 min) | **Reported month:** untagged | **Difficulty:** medium | **Mentions:** 1 (single report)

**Source:** a reported Microsoft interview (month untagged). Only a short listing summary was available. It gives the task, the size of the file and the goal of few calls. The signature, the row format, the match rule and every example were written for this bank.

## Problem

A CSV file holds millions of store locations. Each row has a store id, an address, a stored latitude and a stored longitude. A paid geocoding service turns an address into a latitude and a longitude. Check for every row that the stored point agrees with the point that the service gives for the address. Each call to the service is expensive, so make as few calls as you can.

Write this function:

`validate_rows(rows, geocode, tolerance_m=100.0)`

- `rows` is a stream of `StoreRow(store_id, address, latitude, longitude)`.
- `geocode(address)` returns a `(latitude, longitude)` pair, or `None` when the service does not know the address.
- `tolerance_m` is the largest distance in meters that still counts as agreement.
- The function yields one `(store_id, status)` pair per row, in input order.

| Status | Meaning |
|---|---|
| `"match"` | The stored point is within the tolerance of the geocoded point. |
| `"mismatch"` | The stored point is farther away than the tolerance. |
| `"not_found"` | The service does not know the address. |
| `"bad_row"` | The address is blank, or the stored point is missing or out of range. |

Also write these helpers, which fix the rules:

- `normalize_address(address)` returns a cleaned text. Two addresses with the same cleaned text count as the same address.
- `distance_m(a, b)` returns the great-circle distance in meters.
- `validate_csv(lines, geocode, tolerance_m=100.0)` does the same check on CSV text with the header columns `store_id`, `address`, `latitude` and `longitude`.

## Examples

The source shows no example. Both examples were written for this bank.

**Example 1:** The tolerance is 100 m. The service puts 1 Main St at (40.0003, -75.0) and does not know 9 Lake Rd.

| Store | Address | Latitude | Longitude | Status |
|---|---|---|---|---|
| S1 | `1 Main St, Springfield` | 40.0 | -75.0 | match (about 33 m) |
| S2 | `1  MAIN ST , springfield` | 40.0002 | -75.0 | match (about 11 m) |
| S3 | `1 Main St, Springfield` | 40.01 | -75.0 | mismatch (about 1,079 m) |
| S4 | `9 Lake Rd, Dover` | 39.1 | -75.5 | not_found |
| S5 | `9 lake rd, dover` | 39.2 | -75.5 | not_found |
| S6 | `5 Hill Ave, Reno` | 95.0 | -119.8 | bad_row |

The fewest possible number of calls is 2.

**Example 2:** The service puts an address at (0.0, -179.9999), and the row stores (0.0, 179.9999). The status is `match`, because the two points are about 22 m apart across the 180 degree meridian.

## Constraints

- The file has millions of rows, so do not load it all for the base problem. This size comes from the source.
- The service is far slower and more expensive than any local work.
- The source gives no limit on memory, no rate limit and no batch size.

## Variants

The source shows none. These four were written for this bank as practice.

1. **Batch requests:** `validate_rows_in_batches(rows, geocode_many, batch_size, tolerance_m=100.0)`. One request takes a list of up to `batch_size` addresses and returns a list of answers in the same order. Make the fewest requests.
2. **Call budget:** `validate_with_budget(rows, geocode, max_calls, tolerance_m=100.0)`. You may make at most `max_calls` calls. Settle as many rows as possible, and give the other rows the status `"unchecked"`.
3. **Unreliable service:** `validate_with_retries(rows, geocode, max_attempts, tolerance_m=100.0)`. A call may raise `GeocodeError`. Try an address at most `max_attempts` times in the whole run. If every try fails, its rows get the status `"unverified"`.
4. **Small memory:** `validate_low_memory(rows, geocode, max_files, tolerance_m=100.0)`. The different addresses do not fit in memory, but the disk is large. You may keep at most `max_files` temporary files open at once. Yield `(row_index, status)` in any order, and do not make extra calls.

## Follow-ups

The source shows none. These are likely questions, written for this bank.

1. How do you know that no correct program makes fewer calls?
2. How far should address cleaning go? Is "St" the same as "Street"?
3. How do you choose the tolerance?
4. The check runs every night. How do you avoid paying again?
5. How do you run it on many workers without duplicate calls?
6. Can you find suspicious rows before you spend anything?
7. What would you do if the budget covered only one percent of the addresses?

## Assumptions

- **Match rule:** A row matches when the distance is less than or equal to the tolerance. A distance exactly equal to the tolerance is a match.
- **Zero tolerance:** A tolerance of 0 is allowed, and then the computed distance must be exactly 0. A negative, infinite or NaN tolerance raises `ValueError`.
- **Distance:** The Earth is a sphere with a radius of 6,371,000 m. Longitudes 180 and -180 are the same meridian.
- **Same address:** Letter case, the amount of white space, and white space around commas do not matter. All other characters matter, so "St" and "Street" differ, and a missing comma makes a different address.
- **Blank address:** An address with no letter and no digit is blank.
- **Range:** Latitude lies in [-90, 90] and longitude in [-180, 180], and both ends are valid. `None`, NaN, text and booleans are not valid coordinates.
- **Bad rows:** A bad row never causes a call. The point (0, 0) is in range, so it is checked like any other point.
- **Service behavior:** The service gives the same answer for all spellings of the same address during one run. `None` is a real answer. The call receives the address text of the first usable row, unchanged.
- **Broken answers:** A returned point outside the range raises `ValueError`, because the service broke its contract. In the base problem, an exception from the service passes through to the caller.
- **CSV rules:** A number is an ASCII decimal such as `-75.5` or `1.2e-05`, with optional outer spaces. A row with missing or extra fields is a bad row. A missing header column raises `ValueError`.
- **Budget ties:** When two addresses cover the same number of rows, the one that appears first is called first. A budget of 0 is valid.
- **Counts:** `batch_size`, `max_attempts` and `max_files` must be at least 1, and `max_calls` must be at least 0. Other values raise `ValueError`.
