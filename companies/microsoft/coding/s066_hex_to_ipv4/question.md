# s066: Convert an 8-character hex string to a dotted IPv4 address

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer | **Level:** untagged | **Round:** onsite round 2, problem 1 of 2 | **Reported month:** Sep 2026 | **Mentions:** 1 | **Difficulty:** easy

**Source:** a reported Microsoft interview (Sep 2026). The task, the length rule and the first three examples come from the source. The function names, the error rules and all other examples are mine.

## Problem

You receive a string of exactly 8 hexadecimal characters that stands for one IPv4 address. Letters may be uppercase or lowercase. Each group of two characters is one byte, and the bytes appear in the same order as the parts of the address. Return the usual text form `a.b.c.d`, where each part is a decimal number from 0 to 255.

```text
hex_to_ipv4(hex_text: str) -> str
```

## Examples

These three examples come from the source.

| `hex_text` | Result |
|---|---|
| `"C0A80101"` | `"192.168.1.1"` |
| `"7F000001"` | `"127.0.0.1"` |
| `"00000000"` | `"0.0.0.0"` |

These examples are mine.

| `hex_text` | Result |
|---|---|
| `"ffffffff"` | `"255.255.255.255"` |
| `"c0A80a0B"` | `"192.168.10.11"` |
| `"0x7F0001"` | `ValueError`, because `x` is not a hexadecimal character |
| `"C0A8011"` | `ValueError`, because the length is 7 |

## Constraints

- The source says that the input length is always 8.
- The source says that every character is hexadecimal, in either case.
- The source does not say what to do with bad input. The Assumptions section fixes a rule.

## Variants

- **Language rule (from the source):** The interviewer required C# at first and later allowed Java. The candidate called the task very simple, and ran the finished code locally.
- **No library parser (mine):** Solve it without a built-in base 16 conversion.
- **Reversed byte order (mine):** The first pair is now the last part of the address. `"0100007F"` gives `"127.0.0.1"`. The signature is `hex_to_ipv4_reversed(hex_text: str) -> str`.
- **Opposite direction (mine):** Turn a dotted address into 8 uppercase hexadecimal characters. `"192.168.1.1"` gives `"C0A80101"`. The signature is `ipv4_to_hex(address: str) -> str`.

## Follow-ups

The source shows no follow-ups for this problem. These likely ones are mine.

1. What should the function do with bad input?
2. How would you convert the address if it arrived as a 32-bit integer?
3. How would the code change for IPv6?
4. How would you test this function?

## Assumptions

- Bad input raises `ValueError`. This covers a wrong length, a character outside `0-9`, `a-f` and `A-F`, spaces, signs, underscores and a `0x` prefix.
- Only ASCII characters count. A full-width digit such as `０` is rejected.
- Uppercase and lowercase letters may be mixed in one string.
- The parts carry no leading zeros, so `"0A"` becomes `10` and `"00"` becomes `0`.
- Every 32-bit value is accepted, including `0.0.0.0` and `255.255.255.255`. The function does not check whether an address is usable.
- `ipv4_to_hex` accepts exactly four decimal parts from 0 to 255. It rejects a leading zero such as `01`, because some tools read that as octal.
- `ipv4_to_hex` returns uppercase letters, to match the source examples.
