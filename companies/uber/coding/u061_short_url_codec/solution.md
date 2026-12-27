# u061: solution

**Clarifying questions:**

1. Should the same long URL return the same short URL? The source allows both. I return the same one, and `FreshCodec` shows the other choice.
2. Is this one process in memory, or a service that must survive restarts? I code the in-memory version first and then discuss the service.
3. What should `decode` do with an unknown short URL? I return an empty string, which matches the source's solution.
4. Must the codes be hard to guess? The base problem does not ask for it, and variant 2 covers it.
5. Should I check or clean the URL? I keep it character for character, because `decode(encode(x))` must equal `x`.

**Brute force:** Keep one list of long URLs and use the list position as the code. `encode` scans the list to see if the URL is already there, so it costs $O(n)$ string comparisons for $n$ stored URLs. `decode` reads one position. The answers are correct, but $n$ calls to `encode` cost $O(n^2)$ comparisons. Decimal codes are also longer than they need to be, because each character has only 10 possible values.

**Optimal approach:** Give each new long URL the next whole number, starting at 1, and write that number in base 62. The 62 digits are the ASCII letters and the ten ASCII digits.

The key insight is that the code does not have to come from the URL's text. It only has to be unique, and a counter gives a new number every time. Two different numbers have different base-62 numerals, so two URLs cannot collide. No retry and no collision check is needed.

Two dictionaries hold the state. One maps a code to its long URL, and `decode` reads it. The other maps a long URL to its code, and `encode` uses it to answer a repeat.

I store the code string itself as the key, so `decode` never converts a code back to a number. This choice also avoids two problems that are listed under Pitfalls.

**Why it is optimal:**

- **Time:** `encode` must read the long URL and `decode` must return it, so each call needs time that grows with the URL length. The dictionaries add only expected constant work beyond hashing and comparing strings.
- **Code length:** The number of non-empty codes with at most $k$ characters is $62 + 62^2 + \dots + 62^k = (62^{k+1} - 62)/61$, which is less than $62^k \cdot 62/61$. Suppose the counter has reached $n$ and its numeral has $L \ge 2$ characters, so $n \ge 62^{L-1}$. The number of codes with at most $L-2$ characters is $(62^{L-1} - 62)/61$, which is less than $n$. Any scheme with this alphabet therefore needs some code of at least $L-1$ characters. The counter is within one character of the best possible longest code.

**Complexity:** Let $m$ be the length of the long URL and $n$ the number of stored URLs.

| Operation | Time | Space |
|---|---|---|
| `encode` | $O(m + \log n)$ expected | $O(m + \log n)$ for a new URL |
| `decode` | $O(s)$ expected to read a short URL of length $s$ | none |
| All state | | $O(\text{total URL length} + n \log n)$ |

The $\log n$ term is the number of characters in the code. It is 7 or less for every $n$ below $62^7$, which is about 3.52 trillion.

**Variants:**

1. **A new link each time (`FreshCodec`):** Drop the dictionary from long URL to code, and take the next number on every call. This saves memory and a lookup. Repeats then use more codes. This choice suits a product where each link has its own click count or expiry time.
2. **Codes that are hard to guess (`HardToGuessCodec`):** Draw each character at random from a secure source and draw again if the code is taken. When a fraction $f$ of the codes is used, the expected number of draws is $1/(1-f)$, so sparse use keeps it close to 1. At length 7 with one million stored codes, the chance that any draw so far had collided is about $1 - e^{-n^2/(2 \cdot 62^7)} \approx 13\%$. The check is therefore required. The method raises `RuntimeError` when all $62^{L}$ codes are used, because the loop would never end. It also slows down just before that point.
3. **Chosen names (`AliasCodec`):** Aliases and automatic codes share the dictionary from code to URL, so one lookup finds every conflict. When the counter reaches a numeral that is already an alias, `encode` skips it. The counter never moves back, so each alias causes at most one skip in total. All the skips together cost $O(a)$ conversions for $a$ aliases.

**Follow-ups:**

1. **How long must a code be?** With length exactly $L$ there are $62^L$ codes. Length 6 gives about 56.8 billion and length 7 gives about 3.52 trillion. For $n$ URLs from a counter, take the smallest $L$ with $62^L > n$. For random codes, leave much more room, so that retries stay rare and guesses usually fail.
2. **Several threads:** Two threads can read the same counter value and give one code to two URLs. Two threads with the same new URL can also both miss the lookup and create two codes. I would put one lock around the whole check-and-insert block. The write to the code dictionary should happen before the short URL is returned, so a reader never sees a missing link.
3. **Restart and many servers:** Store the mapping in a database with the code as the primary key. One option is a database sequence, where each server reserves a block such as 1,000 numbers and hands them out locally. A crash wastes the rest of a block, which is harmless. The other option is a random code with an insert that fails if the code exists, and a retry. The second option needs no shared counter and hides the order. To return the same code for a repeated URL, add a unique index on a hash of the long URL and compare the full URL after a match.
4. **Hash prefix as the code:** A short prefix of a hash can be equal for two different URLs, so it still needs a stored mapping and a collision rule. The birthday estimate above applies here too. With a stored mapping in place, the counter is simpler. A hash helps when the same URL should get the same first candidate on every server.
5. **No storage at all:** A short code cannot hold every long URL. There are more possible long URLs than short codes, so by the pigeonhole principle two long URLs would share a code. Compression makes some URLs shorter, but it cannot promise a short code for all of them.
6. **Expiry times:** Store the expiry time next to the URL and compare it with the clock in `decode`. This check gives the correct answer even if cleanup is late. A background job deletes old rows. I would not reuse an expired code soon, because old copies of the link would lead to a new destination.
7. **Different spellings of one address:** The scheme and the host ignore letter case, so those two addresses reach the same page. The exact-match rule still requires `decode` to return the original text, so I treat them as different. If the product wants to merge them, it should lowercase only the scheme and the host. The path may depend on letter case.
8. **301 or 302:** A 301 is permanent, so browsers may cache it and skip our service on later visits. That lowers the load. A 302 is temporary and normally brings each visit back to us, which we need for click counts, expiry and turning off a bad link. I would choose 302 by default.

**Pitfalls:**

- **Codes that alias each other:** The source's solution converts the code back to a number. Its zero digit is `a`, so `b` and `ab` both become 1, and a short URL that was never issued still decodes. Using the code string as the key avoids this.
- **Bad characters:** The same conversion looks up each character in a table, so a character such as `!` raises `KeyError` where an empty string was intended.
- **Starting at zero:** A conversion loop that runs while the number is positive gives an empty string for 0. Start at 1 or handle 0 separately.
- **Digit order:** Repeated division gives the lowest digit first, so the list must be reversed for the usual numeral. Without the reversal the codes would still be unique, but they would not be the numerals that you describe.
- **Ignoring the host:** Taking only the text after the last slash accepts a link from any other site. I check the whole prefix.
- **Python's `random` for secret codes:** Its future output can be worked out from enough past output. Use the `secrets` module.
- **A counter reveals the volume:** Anyone can read the number behind a new code and try its neighbors.

**How to say it in the interview:**

1. "I will confirm two rules first. The same URL returns the same short URL, and an unknown short URL returns an empty string."
2. "The code does not have to come from the URL. It only has to be unique, so I will use a counter and write it in base 62."
3. "I need two dictionaries. One goes from code to URL for decode, and the other goes from URL to code for repeats."
4. "I will write the base-62 conversion, then encode, then decode. I test a round trip, a repeat, two different URLs and an unknown code."
5. "Each call takes expected time linear in the URL length. Seven characters cover about 3.5 trillion URLs."
6. "For a real service, I would move the mapping to a database and use either reserved counter blocks or random codes with a unique key. I choose random codes if links must be hard to guess."
