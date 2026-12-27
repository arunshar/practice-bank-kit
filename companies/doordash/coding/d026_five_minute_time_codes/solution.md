# d026: Five-minute time codes between two day-times, solution

**Clarifying questions:**

1. Is the end included when it falls on a mark? I include both ends.
2. What happens when the start is not a multiple of five minutes? I treat the marks as fixed points on the clock, so `10:02` moves up to `10:05`. The other reading counts steps from the start, and the third variant covers it.
3. If the end is earlier in the week than the start, should I continue into next Monday or stop? I continue, and the first variant covers stopping.
4. Do equal ends mean one moment or a full week? I treat them as one moment.
5. How strict is the text form? I accept the form in the sample and raise an error for anything else.

**Brute force:** Keep a day, an hour and a minute, and move the clock forward one minute at a time with explicit carries. Write down each minute that is a multiple of five. For a range of $L$ minutes, this takes $O(L)$ time and $O(k)$ space for the $k$ codes. It is correct, and the test file uses it as the check. It does five times more steps than needed, and its three carries are easy to get wrong.

**Optimal approach:** Turn each day-time into one number, the minutes since Monday at midnight. Do all the arithmetic on that number, and build the code only when you write the output.

1. **Parse:** Read the day index $d$ from 0 to 6, the hour and the minute. The 24-hour value is `hour % 12`, plus 12 for `PM`. The minute of the week is $1440d + 60h + m$.
2. **Find the length:** Compute $L = (\text{end} - \text{start}) \bmod 10080$, because a week has 10080 minutes. The modulo handles a wrap past Sunday with no special case.
3. **Round the start up:** Add $(-\text{start}) \bmod 5$ to reach the first mark.
4. **Step by five:** Go up to $\text{start} + L$, included. Reduce each value modulo 10080 and format it.
5. **Format:** Divide by 1440 to get the day and by 60 to get the hour. The code is $10000(d + 1) + 100h + m$.

The key insight is that a `DHHMM` code is a label and does not behave like a number of minutes. Adding 5 to `11055` gives `11060`, which is not a time. The minute count has no such gaps.

**Why it is optimal:** The output has $k$ entries, and any method must write each one, so listing needs at least $k$ steps. This method does a constant amount of work for each entry and for each input string, so it matches that bound up to a constant factor.

The result is also correct. The integers from start to $\text{start} + L$ are exactly the minutes in the range. The loop visits those that are multiples of 5. The week length 10080 is a multiple of 5, so the reduction at the end keeps every mark a mark. Since $L \le 10079$, two visited minutes never differ by a full week, and no code appears twice.

**Complexity:** The time is $O(k)$, and the output takes $O(k)$ space. The extra space is $O(1)$. A range shorter than a week has at most $10080 / 5 = 2016$ codes.

**Variants:**

1. **Stop at Sunday:** Keep the same walk. When the end minute is smaller than the start minute, replace the end with minute 10079, which is `Sun 11:59 PM`. No reduction modulo the week is needed. The cost is $O(k)$. If the interviewer wants an empty list here, the change is one early return.
2. **Count only:** The number of multiples of 5 from $a$ to $b$ is $\lfloor b/5 \rfloor - \lfloor (a-1)/5 \rfloor$. Python's `//` rounds down for negative numbers, so $a = 0$ works. In Java or C++, integer division rounds toward zero, so $a = 0$ would give a count that is one too small. The cost is $O(1)$.
3. **Steps from the start:** Skip the rounding and use the given step. The cost is $O(k)$ for $k$ codes. A step of zero would never finish in a hand-written loop, so I reject it early.
4. **Membership:** Turn the code back into a minute $x$ of the week. It is in the list when $x$ is a multiple of 5 and $(x - \text{start}) \bmod 10080 \le L$. This measures how far $x$ is ahead of the start, so the wrap needs no extra branch. The cost is $O(1)$.

**Follow-ups:**

1. **Leave the end out:** Stop the loop before $\text{start} + L$. In the code, `last + 1` becomes `last`. Equal ends then give an empty list. A range without its end has one advantage: two ranges that touch never share a code.
2. **One code at a time:** Turn the list into a generator that yields each code. The extra memory becomes $O(1)$. In Python, a generator runs no code until the first item is requested, so I would check the inputs in a normal function that returns the generator. Bad text then fails at the call.
3. **Millions of checks against store hours:** Parse the hours once and keep the start minute and the length $L$ for each opening range. Each check is then one subtraction, one modulo and one comparison. A store with several ranges can keep a short list of them. Another choice is a table of 2016 bits per store, which is 252 bytes and answers each check with one lookup. The table works only at five-minute detail.
4. **Ranges longer than a week:** Day names cannot express this, because `Mon` does not say which Monday. The input needs real dates, or a number of weeks. The output needs a date as well, because `DHHMM` codes would repeat after one week. I would use `datetime` for the arithmetic.
5. **Daylight saving time:** This format has no date and no time zone, so it cannot describe a clock change. Weekly opening hours are normally kept in local time, and that is a good use of the format. For real moments, I would take a date and a zone, step in UTC, and convert to local time for display. In the spring some local codes are skipped, and in the autumn some appear twice.
6. **Testing:** I check midnight, noon, the change of hour, the change of day, the wrap past Sunday, equal ends, ends between marks and bad text. I also check the parser on all 10080 minutes of the week. A slow walk of the clock then checks random ranges.

**Pitfalls:**

- The source page calls the AM and PM parsing the most common source of bugs.
- `12:00 AM` is `0000` and `12:00 PM` is `1200`. Adding 12 to each `PM` hour turns noon into hour 24.
- Adding 5 to the code gives values such as `11060`.
- The integer code has five digits because the day is at least 1. If you build it from text, pad the hour and the minute to two digits each. Joining `1`, `9` and `5` without padding gives `195`, and the right code is `10905`.
- `range` in Python leaves out its end, so the end needs `+ 1` to be included.
- Comparing two codes as integers fails for a range that crosses Sunday, because `72355` is larger than `10000`.
- `\d` in a Python regular expression also matches digits of other scripts, and `int` accepts them. I use `[0-9]`.
- `$` in a regular expression can match before a final newline. I use `fullmatch`.

**A doubtful line in the source:** The source page places the week rollover at `7:55 PM` on Sunday. Sunday still has marks until `11:55 PM`, so the code does not follow that time. Raise the point politely if an interviewer states it.

**The source example:** The source gives the range `Mon 10:00 AM` to `Tue 11:00 PM` with no output. It lasts 37 hours, so it has $37 \cdot 12 + 1 = 445$ codes with both ends included.

**Practice advice from the source:** Practice the helpers that turn a day, hour and minute into minutes of the week and back. Practice the AM and PM parser until it is automatic. Walk one range by hand before you code.

**How to say it in the interview:**

1. "I want to settle four rules first. These are whether the end is included, how to treat a start between marks, whether a range can cross Sunday, and what equal ends mean."
2. "I will not do arithmetic on the codes, because 10:55 plus five minutes is not 10:60. I will convert each day-time to minutes since Monday midnight."
3. "The parser needs care at 12 AM and 12 PM, so I take the hour modulo 12 and add 12 for PM."
4. "The length is the difference modulo one week, which handles the wrap. I round the start up to a mark and step by five."
5. "Before the code, I walk one short range by hand. Then I run a short range that crosses midnight, then a range that crosses Sunday, then noon and midnight, then bad text."
6. "The cost grows with the number of codes, which is at most 2016. If you only need a count or a yes or no answer, I can do that in constant time without the list."
