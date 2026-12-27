# s079: Serve the most requests within a bandwidth limit

**Metadata:** kind coding | topic dynamic programming on sequences, knapsack and intervals | role software engineer (full-time) | level Senior | round 90-minute online assessment, first of two questions | reported Aug 2026 | mentions 1 | difficulty not stated | frequency 1 report in the trend count for May to Nov 2026

**Source:** a reported Microsoft interview (Aug 2026). The first report gave only the problem type, and the source added a generic version with two examples. A later report added the bandwidth wording of the test, and the original candidate confirmed that it was the same question. The second question of that session was s011. The trend list counts this question once. A comment on a different report from Jul 2026 also mentions a first problem of the same type, and that comment is not in the count.

## Problem

A server has `total_bandwidth` units of bandwidth to give out. It hosts `n` API endpoints.

Endpoint `i` works only when it gets its full `bandwidth[i]` units. When it works, it serves all `request[i]` requests that it will receive. When it does not get its full amount, it serves none. Each endpoint can be switched on at most once.

Choose which endpoints to switch on, so that their bandwidth needs add up to at most `total_bandwidth`. Return the largest total number of requests that can be served.

The signature in the source is `getMaxRequests(bandwidth, request, totalBandwidth)`, and it returns a long integer. In this bank, write:

```python
def get_max_requests(bandwidth: list[int], request: list[int], total_bandwidth: int) -> int: ...
```

## Examples

**Example 1 (from the source):**

```
bandwidth       = [200, 100, 350, 50, 100]
request         = [270, 142, 450, 124, 189]
total_bandwidth = 500
answer          = 763
```

The last three endpoints use 350 + 50 + 100 = 500 units and serve 450 + 124 + 189 = 763 requests.

**Example 2 (from the source):**

```
bandwidth       = [100, 500, 80, 25, 400]
request         = [100, 1000, 120, 110, 100]
total_bandwidth = 200
answer          = 230
```

The third and fourth endpoints use 105 units and serve 120 + 110 = 230 requests. No other endpoint fits in the 95 units that remain.

**Example 3 (mine):** `bandwidth = [5]`, `request = [9]`, `total_bandwidth = 4` gives 0, because the only endpoint does not fit.

**Example 4 (mine):** `bandwidth = [2]`, `request = [7]`, `total_bandwidth = 4` gives 7, because one endpoint counts only once.

**Custom test layout (from the source):** The test tool reads one number per line. It reads `n` and the `bandwidth` values, then `n` again and the `request` values, and then `totalBandwidth`. The tool does this reading, so you write only the function.

## Constraints

- `1 <= n <= 100`
- `1 <= total_bandwidth <= 10^5`
- `1 <= bandwidth[i] <= 10^5`. The source is hard to read here, so this exponent is uncertain and may be 6.
- `1 <= request[i] <= 10^9`
- One endpoint may need more bandwidth than the whole server has, as in Example 2.

## Variants

1. **Generic form (from the source):** There are `n` items with `weights[i]` and `values[i]`, and each one can be taken at most once. Return the largest total value whose total weight is at most `capacity`. Write `max_total_value(weights, values, capacity)`.
   - The limits are `1 <= n <= 2000`, `1 <= capacity <= 10000`, `1 <= weights[i] <= capacity` and `0 <= values[i] <= 10^9`.
   - Capacity 4 with (weight, value) pairs (2, 3), (1, 2), (3, 4) gives 6, from the second and third items.
   - Capacity 7 with pairs (1, 1), (3, 4), (4, 5), (5, 7) gives 9, from the second and third items.
2. **Text input (from the source):** The generic form arrives as text. The first line is `n capacity`, and each of the next `n` lines is `weight value`. Write `solve_text(text)`, which returns the answer as a string.

## Follow-ups

The source shows no follow-up questions. All of these were added for this bank.

1. Return the endpoints and not only the total. Write `choose_endpoints(bandwidth, request, total_bandwidth)`, which returns their 0-based indices.
2. A colleague suggests switching on the endpoints with the most requests per unit of bandwidth first. Is that correct?
3. An endpoint may now run on part of its bandwidth and serve the same fraction of its requests. Write `max_requests_partial(bandwidth, request, total_bandwidth)`, which returns an exact `Fraction`.
4. You may now start any number of copies of each endpoint. Each copy needs the full bandwidth and serves another `request[i]` requests. Write `max_requests_with_copies(bandwidth, request, total_bandwidth)`.
5. The bandwidth numbers are now as large as 10^15, but there are at most 40 endpoints. Write `get_max_requests_wide(bandwidth, request, total_bandwidth)`.
6. The bandwidth numbers are huge, there are hundreds of endpoints, and the request counts are small. What changes? What would you do when the request counts are huge too?

## Assumptions

- **Limit:** The limit is inclusive. Using exactly `total_bandwidth` units is allowed.
- **All or nothing:** An endpoint gets its full need or nothing, except in follow-up 3.
- **Repeats:** Two endpoints with equal numbers are still two endpoints. Each is used at most once, except in follow-up 4.
- **Too large:** An endpoint or item that does not fit by itself is legal input and is never chosen. The generic limits exclude this case, but the functions accept it.
- **Empty input:** Empty lists give 0, or an empty list of indices. The value `total_bandwidth = 0` gives 0 too.
- **Zero values:** A request count or item value of 0 is accepted, because the generic form allows it. A bandwidth or weight below 1 raises `ValueError`.
- **Ties:** Several choices can reach the best total. `choose_endpoints` may return any one of them, with its indices in increasing order.
- **Invalid input:** Lists of different lengths, negative numbers, booleans and values that are not integers raise `ValueError`.
- **Follow-up 5 limit:** More than 40 endpoints raises `ValueError`.
- **Text input:** Numbers use the ten ASCII digits only and are separated by any whitespace. A missing number, an extra number or any other character raises `ValueError`.
- **Exponent:** The solution does not depend on the unclear `bandwidth[i]` limit, because an endpoint above `total_bandwidth` is skipped.
