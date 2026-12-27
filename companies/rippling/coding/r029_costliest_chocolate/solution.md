# r029: Solution

**Clarifying questions:**

- What does one response look like, and how do I learn that there are more pages?
- Are prices and weights integers, decimals or strings? Do all variants use the same currency and weight unit?
- Can a weight be zero or missing? Should I skip that variant or fail?
- What should I return when the brand has no products?
- Is the product number a number or a string? This decides what "smaller" means.
- May I call pages in parallel, and is there a rate limit?

**Brute force:** Fetch all pages into one list. Build a key $(-price/weight, productNumber)$ for each of the $V$ variants, sort the keys and take the first. This costs $O(V \log V)$ time and $O(V)$ space. With floating point ratios it can also return the wrong product.

**Optimal approach:** Read one page at a time and keep only the best variant seen so far, as (product number, price, weight). Weights are positive, so $p/w > P/W$ holds exactly when $pW > Pw$. The comparison therefore needs only integer multiplication, and it is exact. A new variant replaces the best one when its ratio is larger. It also replaces it when the ratios are equal and its product number is smaller. Page 1 says how many pages there are, so the loop then requests pages 2 to $total$.

**Why it is optimal:** The API gives no order by ratio. Suppose a program skips one page or one variant. An input can place a ratio higher than all others exactly there, and the program then answers wrongly. So a correct program makes all $P$ page calls and reads all $V$ variants in the worst case. The loop does each of these once.

**Complexity:** Let $P$ be the number of pages. The base solution makes $\max(1, P)$ calls and does $O(V)$ comparisons. It holds a constant number of pages and one best variant in memory. Python integers do not overflow. The cost of one multiplication grows when the integers are very large.

**Variants:**

1. **Top k:** Keep the best ratio of each product in a dictionary, using `Fraction` so that the values stay exact. Then take the $k$ smallest keys $(-ratio, number)$ with a heap. The cost is $O(V + n \log k)$ comparisons for $n$ products.
2. **Concurrent fetch:** Request page 1 alone, because it gives the page count. Then send the other pages to a thread pool with a bounded size. Threads fit here because the work is waiting on the network. The total work is the same, and the waiting time drops. This version keeps all pages in memory.
3. **Retries:** Wrap the fetch function, so that the search code does not change. Retry only errors that may pass on a second try, double the wait each time, and raise the last error.
4. **Decimal values:** Turn each string into a `Fraction`, which is exact. Check the text first, because `Fraction` also accepts signs, exponents, spaces and non-ASCII digits.

**Follow-ups:**

1. **Floating point:** A float has 53 bits of precision. The ratios $(10^{18}+1)/10^{18}$ and $10^{18}/10^{18}$ both become `1.0`. The code would then treat them as a tie and could return the wrong product.
2. **Changing catalog:** An insert or delete can shift items between pages, so one product can be read twice or missed. A repeated read does not change the maximum. A missed product can change it, and the client cannot detect that reliably. I would ask for cursor pagination over a stable key, or for a snapshot version that every page request carries. I would also ask what should happen when `total_pages` changes during a read.
3. **Rate limit:** Put one shared limiter, such as a token bucket, in front of every call. Lower the worker count to match. On HTTP 429, wait as long as the server asks before the next call.
4. **Many repeated questions:** Do not read the API on each request. Store the best ratio of each product per brand, and refresh it on change events or on a schedule. A new or higher variant updates the winner in constant time. A removed or cheaper winner needs an ordered index per brand, such as a database index on (brand, ratio, product number). State how stale the answer may be.

**Pitfalls:**

- Reading only page 1, or stopping one page early. The loop must include `total_pages`.
- Dividing with `//`, which truncates and creates false ties.
- Letting the first product win a tie. The smaller product number wins, whatever the order.
- Comparing product numbers as strings, because `"10" < "9"` is true.
- Choosing the highest price when the question asks for the highest price per weight.
- Cross multiplying when a weight can be negative, which flips the comparison. Validate first.
- In Java or C++, `price * weight` can overflow a 32-bit integer. Use a wider type.

**A real HTTP fetch function:** This code was not run, and the URL and query parameter names are guesses.

```python
import json
from urllib.parse import urlencode
from urllib.request import urlopen

def http_fetch_page(base_url):
    def fetch(brand, page):
        query = urlencode({"brand": brand, "page": page})
        with urlopen(f"{base_url}?{query}", timeout=10) as response:
            return json.load(response)
    return fetch
```

`urlopen` raises `URLError` or `HTTPError` for many failures. To use `with_retries`, translate the failures that are safe to retry into `ConnectionError`.

**How to say it in the interview:**

1. "I will confirm the response shape, the field types, the tie rule and the empty case."
2. "I will pass the fetch function in, so that I can test with fake pages."
3. "Page 1 gives the page count, and I then read the remaining pages one at a time."
4. "I keep one best variant and compare ratios by cross multiplication, which is exact."
5. "That is linear in the number of variants, and every page has to be read because nothing is sorted."
6. "I will test a tie, a winner on the last page, an empty brand and a zero weight."
