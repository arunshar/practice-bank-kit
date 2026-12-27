# s065 solution: parse a string to a 32-bit integer in any base

**Clarifying questions:**

- What should happen for a base outside 2 to 36? I raise an error, because that is a bug in the caller.
- Should out-of-range numbers clamp, wrap or raise? The source's rewrite says clamp.
- Is trailing text ignored or rejected? The rewrite ignores it.
- Which characters count as whitespace, and are non-ASCII digits accepted? I use ASCII only.
- Is a prefix such as `0x` accepted? The rewrite does not mention one, so `x` ends the number in base 16.
- Which language do you want? The candidate in this report wished that the C# requirement had been stated earlier.

**Brute force:** Copy out the digit run, compute its exact value with big integers, and clamp at the end. With $n$ digits the running value grows to $O(n)$ bits, so each step costs up to $O(n)$ and the total is $O(n^2)$ bit operations. The copy also needs $O(n)$ space. A language without big integers cannot run this version directly.

**Optimal approach:** Walk the string once and keep one number, `magnitude`, which is the absolute value so far.

1. Skip whitespace, then read at most one sign.
2. Pick the limit from the sign. It is $2^{31} - 1$ for a positive number and $2^{31}$ for a negative one.
3. For each character, find its digit value. Stop when the value is not below the base.
4. Before updating, test whether `magnitude > (limit - digit) // base`. If so, return the bound at once.
5. Otherwise set `magnitude = magnitude * base + digit`. Stop if it now equals the limit, because one more digit would clamp to the same number.

The key insight is that the overflow test can run before the multiplication. We want to know whether $m \cdot b + d > L$. This is the same as $m > (L - d)/b$. Since $m$ is an integer, it is also the same as $m > \lfloor (L - d)/b \rfloor$. The right side never leaves the 32-bit unsigned range, so the test is safe in any language. The subtraction is safe because $d \le 35$ is far below $L$.

Returning early is correct. Once $m \cdot b + d > L$, more digits can only make the number larger, and trailing text is ignored anyway.

**Why it is optimal:** Take a string of $n$ zeros in base 10. If an algorithm skips some position, change that position to `1`. The true answer is no longer 0, but the algorithm sees the same input and still returns 0. So a correct algorithm must read all $n$ characters of this string, and $\Omega(n)$ time is needed in the worst case. The extra space is already constant.

**Complexity:** The time is $O(n)$, and the extra space is $O(1)$. The magnitude never exceeds $2^{31}$. Long runs of leading whitespace or zeros are the slow case. After the first nonzero digit, the loop reads at most 32 digits before it stops or clamps, and base 2 is the longest case.

**Variants:**

- **Strict parsing:** `parse_int_strict` strips whitespace on both sides, checks the whole shape, and then accumulates with the same overflow test. It raises `ValueError` for bad text and `OverflowError` for a number that does not fit. It uses $O(n)$ space for the slices, and index bounds would remove that cost.
- **Text in pieces:** `parse_int_chunks` feeds the same core from a generator of characters. The core asks for one character at a time, so it stops pulling pieces when the number ends, clamps or lands exactly on a bound. The last case is easy to miss. After `2147483647` in base 10, the answer is the same whatever comes next.
- **Classic base 10 task:** Call `parse_int(text, 10)`.

**Follow-ups:**

1. **Fixed-width integers:** Keep the magnitude in an unsigned 32-bit integer, because $2^{31}$ fits there and does not fit in a signed one. Test before multiplying. Widen to 64 bits only to negate at the end. A second way is to accumulate toward the negative side in a signed integer, because that side has one more value. The C# code below uses the unsigned way. It leaves out the early stop at the limit, which matters only when the text arrives in pieces. I did not compile or run it, because no C# compiler was available.

```csharp
public static int ParseInt(string s, int radix)
{
    if (s == null) throw new ArgumentNullException(nameof(s));
    if (radix < 2 || radix > 36) throw new ArgumentOutOfRangeException(nameof(radix));

    int i = 0;
    while (i < s.Length && (s[i] == ' ' || (s[i] >= '\t' && s[i] <= '\r'))) i++;

    bool negative = false;
    if (i < s.Length && (s[i] == '+' || s[i] == '-')) negative = s[i++] == '-';

    uint limit = negative ? 2147483648u : 2147483647u;
    uint b = (uint)radix, magnitude = 0;
    for (; i < s.Length; i++)
    {
        uint digit = DigitValue(s[i]);
        if (digit >= b) break;
        if (magnitude > (limit - digit) / b) return negative ? int.MinValue : int.MaxValue;
        magnitude = magnitude * b + digit;
    }
    return negative ? (int)(-(long)magnitude) : (int)magnitude;
}

private static uint DigitValue(char c)
{
    if (c >= '0' && c <= '9') return (uint)(c - '0');
    if (c >= 'a' && c <= 'z') return (uint)(c - 'a' + 10);
    if (c >= 'A' && c <= 'Z') return (uint)(c - 'A' + 10);
    return 36;
}
```

2. **Error reporting:** Return the value together with a status (ok, no digits, or out of range) and the index where parsing stopped. The C function `strtol` works in a similar way with its end pointer and `errno`. In C#, a `TryParse` shape that returns a `bool` is familiar to callers. The lenient function can stay as a thin wrapper.
3. **Prefixes:** After the sign, look for `0x`, `0b` or `0o`, and accept the prefix only when it agrees with the base. Skip it only when a valid digit follows, so that `"0x"` still gives 0. Note that `0b1` is also a plain base 16 number, so the caller's base must decide.
4. **Testing:** Cover each rule alone, then the numbers within 40 of both bounds in every base. Add the ASCII neighbors of the digit and letter ranges, and digits from other scripts. Compare random strings against the exact big-integer version. Finish with a string of $10^5$ characters.
5. **Built-in parser:** Python's `int(text, base)` rejects trailing text, accepts underscores between digits, accepts a matching prefix, and accepts digits from other scripts. It also does not clamp. In recent versions it refuses very long decimal strings by default. These rules differ from the task, so a wrapper would still need its own scan.

**Pitfalls:**

- The candidate in this report forgot negative numbers. Say the sign rule out loud and test it first.
- A single limit of $2^{31} - 1$ hides a trap. With clamping, $-2^{31}$ still comes out right by luck, because the clamp returns the same number. In the strict variant the same shortcut raises an error for a valid number.
- Using `>=` in the overflow test clamps valid numbers such as 2147483640.
- Checking for overflow after the multiplication is too late in a language where integers wrap around.
- `str.isdigit` and `str.lower` accept characters outside ASCII. For example, the Kelvin sign becomes `k` in lowercase.
- Calling `lstrip` or slicing copies the string, which breaks the $O(1)$ space target.
- A loop that skips several signs would accept `"+-5"`.

**How to say it in the interview:**

1. "I will confirm the rules first: the whitespace set, one optional sign, trailing text, clamping, and what a bad base does."
2. "The parser has three stages: skip whitespace, read the sign, then read digits until one is invalid for the base."
3. "I map each character to a value from 0 to 35, and any value not below the base ends the number."
4. "I test for overflow before I multiply, by comparing the magnitude with the limit minus the digit, divided by the base. The limit is one larger for negative numbers."
5. "This reads each character once, so it takes linear time and constant space."
6. "I will now test a negative number, both exact bounds, one past each bound, a lone sign and an empty string."
