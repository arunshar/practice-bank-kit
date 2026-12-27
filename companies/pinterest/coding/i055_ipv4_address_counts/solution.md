# i055: Count the valid IPv4 addresses in text

**Clarifying questions:**

- Is `10.0.0.1.` at the end of a sentence a valid match? The strict rule says no.
- Does a hyphen or a colon end a token? This matters for ranges and for `address:port`.
- Should equal counts be ordered as strings or by numeric value?
- Do all four parts follow the leading zero rule?
- For the fetch step, what is the response format, what is the field called, and what happens on a failed request?
- Does the input fit in memory, or does it arrive as a stream?

**Brute force:** Try every pair of start and end positions, test whether the substring is a valid address, and test its two neighbors. A text of length $L$ has $O(L^2)$ substrings, and each test costs up to $O(L)$, so the total is $O(L^3)$. No address is longer than 15 characters, so capping the length brings it to $O(L)$ with a large constant. The test file uses this capped form as its checker.

**Optimal approach:** Cut each line into tokens, where a token is a longest run of letters, digits, underscores and dots. The key insight is that a valid address must be a whole token. The cut handles the boundary rule, so validation only looks at one token. Split the token on dots and require four parts. Each part has one to three ASCII digits, no leading zero and a value of at most 255. Count the valid tokens in a hash map, then sort by the pair (negative count, address).

**Why it is optimal:** Every character must be read in the worst case. Take a text made of `10.0.0.1` repeated with single spaces between the copies. Changing an unread character of an address to a space removes one match. Changing an unread space to the letter `a` joins two tokens and removes two matches. So an algorithm that skips a character can return a wrong count, and the scan needs $\Omega(L)$ time. The scan here reads each character a constant number of times. The sort adds $O(d \log d)$ for $d$ distinct addresses. I do not claim that the comparison sort is necessary. Addresses have at most 15 characters, and a radix sort could order them in linear time.

**Complexity:** The time is $O(L + d \log d)$. The extra space is $O(d + T)$, where $T$ is the longest token. Splitting a long token creates a list as long as the token, which is at most $10^6$ characters here. This space bound is for `count_addresses` reading a stream of lines. `solve` and `count_from_urls` receive whole texts and split them, so they use $O(L)$ extra space.

**Variants:**

- **Fetch first:** Pass the fetch function in as an argument, so the parsing can be tested without a network. A real version could look like this. I have not run it.

```python
import json
import urllib.request

def http_fetch(url, headers, timeout=5.0):
    request = urllib.request.Request(url, headers=headers, method="GET")
    with urllib.request.urlopen(request, timeout=timeout) as response:
        return json.load(response)
```

- **Sentences:** Remove the dots at the end of each token before validating it. A leading dot and a fifth part still reject the token.
- **Only the busiest:** `heapq.nsmallest(k, ...)` with the same key runs in $O(d \log k)$. Reject a negative `k`, because a negative slice bound would silently drop items from the end.

**Follow-ups:**

1. **Final period:** The code does not count it, because the dot is part of the token under the stated rule. I would say so before coding and ask. If the interviewer wants sentences handled, I strip the final dots and keep every other rule.
2. **100 GB file:** Read one line at a time, since the functions accept any iterable. Memory then grows with the longest line and with $d$. A file with very long lines needs chunked reading that carries the unfinished token into the next chunk. If $d$ is too large for memory, write each address to one of many files by its hash. Count and sort each file alone, then merge the sorted outputs.
3. **50 machines:** Each machine counts its own logs. It sends each address and its count to a reducer chosen by the hash of the address, so one reducer sees the full count. For the whole ordered list, each reducer sorts and a final step merges. For a top $k$, take the top $k$ of each reducer and merge them. Taking the top $k$ of each machine before adding counts can give a wrong answer.
4. **Failed requests:** Set a timeout. Retry timeouts and 5xx responses a few times with growing delays, because a GET is meant to be safe to repeat. Do not retry most 4xx responses. A missing field raises an error, since a silent skip would give counts that look complete. Keep secret headers out of logs.
5. **IPv6:** Colons must become part of a token, which changes the boundary rule for `address:port`. I would not write the IPv6 grammar by hand. I would find candidate tokens and pass each one to `ipaddress.ip_address`, then store the compressed form so that two spellings count together.
6. **Test inputs:** `0` and `255` check the range ends, and `256` checks the limit. `01` and `0` check the zero rule. Three and five parts check the number of parts. `x1.2.3.4`, `1.2.3.4_` and `1.2.3.4.` check the boundaries. `10.0.0.2` against `10.0.0.10` checks the tie order.

**Pitfalls:**

- The pattern `\b...\b` is wrong here. A word boundary exists next to a dot, so it finds an address inside `1.2.3.4.5`.
- One full regular expression can work, but it needs `(?<![\w.])` before and `(?![\w.])` after. Its digit classes must be `[0-9]`, because `\d` also matches digits of other scripts.
- `str.isdigit` accepts characters such as superscript two, and `int` accepts digits of other scripts.
- Calling `int` on a very long digit run can raise an error in recent Python versions, so check the length first.
- Splitting lines on spaces misses `client=8.8.8.8;`.
- Sorting the addresses by numeric value breaks the stated tie rule.
- The standard `ipaddress` module checks one string. It does not find addresses inside text. The question page names Validate IP Address as a similar public problem, but that problem also checks one string and has its own rules.

**How to say it in the interview:**

1. "I will split the task into fetching and counting, so the counting can be tested without a network."
2. "I read the boundary rule strictly, so a final period rejects the address. Is that what you want?"
3. "A valid address must be a whole token, so I cut the text into tokens first."
4. "For each token I check four parts, ASCII digits, no leading zero and at most 255."
5. "I count in a hash map and sort by count, then by the string. This is $O(L + d \log d)$."
6. "I will trace example 1, then test `256`, `01`, five parts and the tie order."
