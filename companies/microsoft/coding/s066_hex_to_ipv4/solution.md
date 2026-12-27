# s066: Solution

**Clarifying questions:**

- Should bad input raise an error, or can I trust the caller? I raise an error.
- May the letters be uppercase, lowercase or mixed? The source allows both cases.
- Can the text carry a `0x` prefix or spaces? I reject both, because the length is fixed at 8.
- Does the first pair give the first part of the address? The source says yes. This order is called network byte order, or big-endian.
- Which language do you want? The reported round asked for C# first.

**Brute force:** For each pair, try all 256 byte values, format each one as two hexadecimal characters, and compare. This does up to $4 \times 256 = 1024$ comparisons. The test file uses this method as an independent check.

**Optimal approach:** One hexadecimal character holds 4 bits, so two characters hold exactly one byte. One part of an IPv4 address is also one byte. The two forms therefore line up, and no value carries from one pair to the next.

1. Check that the length is 8.
2. For each pair, look up the value of both characters and reject an unknown character.
3. Compute $16 \cdot \text{high} + \text{low}$, which lies between 0 and $16 \cdot 15 + 15 = 255$.
4. Write the four numbers in decimal and join them with dots.

**Why it is optimal:** Each of the 8 characters can change the answer, so a correct method must read all 8. This method reads each character once.

**Complexity:** The input size is fixed, so time and space are both $O(1)$. For a general text of $n$ characters, the same loop takes $O(n)$ time and $O(n)$ space for the output.

**Variants:**

- **C# or Java:** The C# version below shows the same steps. I did not run it, because this machine has no .NET runtime.

```csharp
using System;

public static class HexIp
{
    private static int HexValue(char c)
    {
        if (c >= '0' && c <= '9') return c - '0';
        if (c >= 'a' && c <= 'f') return c - 'a' + 10;
        if (c >= 'A' && c <= 'F') return c - 'A' + 10;
        throw new ArgumentException($"Not a hexadecimal character: {c}");
    }

    public static string HexToIpv4(string hex)
    {
        if (hex == null) throw new ArgumentNullException(nameof(hex));
        if (hex.Length != 8) throw new ArgumentException("Expected 8 characters");
        var octets = new int[4];
        for (int i = 0; i < 4; i++)
            octets[i] = HexValue(hex[2 * i]) * 16 + HexValue(hex[2 * i + 1]);
        return string.Join(".", octets);
    }
}
```

  The Java version is below, and I did not run it either, because this machine has no Java runtime.

```java
public final class HexIp {
    private static int hexValue(char c) {
        if (c >= '0' && c <= '9') return c - '0';
        if (c >= 'a' && c <= 'f') return c - 'a' + 10;
        if (c >= 'A' && c <= 'F') return c - 'A' + 10;
        throw new IllegalArgumentException("Not a hexadecimal character: " + c);
    }

    public static String hexToIpv4(String hex) {
        if (hex == null || hex.length() != 8)
            throw new IllegalArgumentException("Expected 8 characters");
        StringBuilder out = new StringBuilder();
        for (int i = 0; i < 8; i += 2) {
            if (i > 0) out.append('.');
            out.append(hexValue(hex.charAt(i)) * 16 + hexValue(hex.charAt(i + 1)));
        }
        return out.toString();
    }
}
```

- **No library parser:** `solution.py` already uses its own value table. With the library, the core is `int(pair, 16)` after a strict character check.
- **Reversed byte order:** `hex_to_ipv4_reversed` parses the same four bytes and joins them from last to first. The characters inside each pair keep their order.
- **Opposite direction:** `ipv4_to_hex` splits on dots, checks each part, and writes two characters for each byte. Small values need the leading zero, so `1` becomes `01`.

**Follow-ups:**

1. **What should the function do with bad input?** It raises `ValueError` with a message that names the problem. A caller on a hot path could prefer a "try" version that returns a success flag, as C# does with `TryParse`.
2. **What if the address arrives as a 32-bit integer?** Shift and mask it: `(n >> 24) & 255`, then 16, 8 and 0. In Java, `int` is signed, so the mask matters because `>>` copies the sign bit.
3. **How would the code change for IPv6?** The input has 32 characters, and they form eight groups of four. The output stays in hexadecimal with colons. The standard short form drops leading zeros and replaces the longest run of two or more zero groups with `::`. I would use a library for that.
4. **How would you test it?** I would test the given examples, the smallest and largest address, both letter cases, and all 256 byte values in all four positions. I would add wrong lengths and characters next to the valid ranges, such as `G`. A round trip through `ipv4_to_hex` adds a random check.

**Pitfalls:**

- Python's `int(pair, 16)` is too permissive alone. It accepts `"+1"`, `" 1"` and non-ASCII digits, so check the characters first.
- Decimal parts must not be padded. `"0A"` is `10`, and `"01"` is `1`.
- Reversing the whole string does not reverse the byte order, because it also swaps the two characters in each pair.
- In Java, `Integer.parseInt("C0A80101", 16)` throws an exception, because the value is above the largest signed `int`. Parsing one pair at a time avoids this.
- In Java, a `byte` is signed, so `0xC0` prints as `-64` unless you mask it with `0xFF`.

**How to say it in the interview:**

1. "Two hexadecimal characters are one byte, and one part of an IPv4 address is one byte, so I can convert each pair alone."
2. "I will assume that the first pair is the first part, and I will raise an error on bad input. Is that fine?"
3. "I check the length, then I loop over the pairs and compute 16 times the high digit plus the low digit."
4. "I join the four numbers with dots, without leading zeros."
5. "I will trace `C0A80101`. `C0` is 12 times 16, which is 192. `A8` is 168, and the last two are 1 and 1."
6. "The input size is fixed, so time and space are constant. I would test both letter cases, both extremes and bad characters."
