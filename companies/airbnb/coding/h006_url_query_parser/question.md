# h006: URL query-string parser

**Metadata:** kind coding | topic arrays, hashing and prefix sums | roles SWE | level untagged | difficulty easy | frequency medium | round tech screen or phone screen, 45 minutes | reported May, Jul and Aug 2026 (last on 26 Aug 2026) | mentions 5

**Source:** This is a reported Airbnb interview (Aug 2026). The source gave a full description, examples and coaching notes. The listing counts five related discussions, and the trend report counts three between May and November 2026.

## Problem

You receive a URL as one string. Write `parse_query(url)`, which reads the query part of the URL and returns its parameters as a dictionary.

- The query part is everything after the first `?`. A URL that has no `?` gives an empty dictionary.
- The query holds parameters with `&` between them. A normal parameter has the form `key=value`.
- A key may appear with no `=` after it. Its value is then `True`. Some interviewers want an empty string or `None` here, so confirm the rule before you code.
- A key may appear more than once. Its values are then returned together in a list, in the order in which they appear.
- Keys and values may hold percent-encoded characters. For example, `%26` stands for `&` and `%3D` stands for `=`. The result must hold the decoded characters. An encoded `&` or `=` is ordinary data, and it never acts as a delimiter.
- Messy input must not cause a crash. Empty pieces, such as the one after a trailing `&`, are ignored.

The interviewer usually gives you a helper `unquote(s)` that decodes a percent-encoded string. In this bank you write that helper too, because a follow-up can ask for it.

## Examples

These four examples come from the source.

| URL | Result |
|---|---|
| `?a=b&c=d` | `{"a": "b", "c": "d"}` |
| `?sd` | `{"sd": True}` |
| `?a=b&a=c&a=d` | `{"a": ["b", "c", "d"]}` |
| `?key=hello%20world` | `{"key": "hello world"}` |

These examples were written for this bank.

| URL | Result |
|---|---|
| `https://example.com/rooms` | `{}` |
| `https://example.com/s?q=salt%26pepper&eq=a%3Db` | `{"q": "salt&pepper", "eq": "a=b"}` |
| `?&&a=1&` | `{"a": "1"}` |
| `?a=&b=x=y` | `{"a": "", "b": "x=y"}` |
| `?a&a=1` | `{"a": [True, "1"]}` |

## Constraints

The source states no numeric limits. This bank uses these limits:

- The URL has 0 to 1,000,000 characters.
- A query may hold hundreds of thousands of parameters, and they may all share one key.
- Do not use a library URL parser.

## Variants

1. **Typed values (from the source):** Values may be an Integer, a String, a Boolean or a List. A bare key, or a bare key written as `!field`, becomes a boolean. The source gives this example, in which every scalar is still returned as a string:

   ```
   ?key1=1&key1="abc"&key2=value1&!isBooleanField
   -> {"key1": ["1", "abc"], "key2": "value1", "isBooleanField": "true"}
   ```

   Write `parse_typed_query(url, convert=False)`. The default returns strings, as the example does. With `convert=True` it returns real Python types, so the same URL gives `{"key1": [1, "abc"], "key2": "value1", "isBooleanField": True}`. That second result was written for this bank.
2. **Other rule for a bare key (from the source):** Let the caller choose the value of a key with no `=`. The call is `parse_query(url, missing="")` or `parse_query(url, missing=None)`.
3. **Plus as a space (added for this bank):** HTML forms write a space as `+`. The call `parse_query(url, plus_as_space=True)` reads `?q=a+b%2Bc` as `{"q": "a b+c"}`.

## Follow-ups

1. Write `unquote(s)` yourself, without a library decoder.
2. What changes when the URL ends with a fragment such as `#section`?

## Assumptions

- **Fragment:** The fragment starts at the first `#` in the URL and is never part of the query. This holds even when a `?` comes after the `#`, so `/p#x?a=1` gives `{}`.
- **Later question marks:** Only the first `?` starts the query. Any later `?` is ordinary data.
- **First equals sign:** Only the first `=` in a parameter separates the key from the value.
- **Empty value:** `a=` gives an empty string, because the `=` is present. It does not use the bare-key value.
- **Empty key:** `=v` is not an empty piece, so it is kept under the key `""`.
- **Repeated keys:** A key that occurs once has a plain value. A key that occurs twice or more has a list, even when the values are equal. Two spellings that decode to the same key are the same key.
- **Key order:** The dictionary keeps the order in which keys first appear.
- **Allowed bare-key values:** `missing` must be `True`, `""` or `None`. Any other value raises `ValueError`.
- **Malformed escapes:** A `%` without two hex digits after it stays in the text unchanged. Hex digits are only `0-9`, `a-f` and `A-F`.
- **Text encoding:** Decoded bytes are read as UTF-8. Bytes that are not valid UTF-8 become the replacement character U+FFFD.
- **Decode once:** `%2526` becomes `%26`, and it is not decoded a second time.
- **Plus sign:** `+` stays a plus sign unless `plus_as_space=True`.
- **Typed variant, `!`:** The source example maps `!isBooleanField` to true, so `!` marks a boolean and does not mean "not". Only one literal leading `!` on a bare key is removed. A lone `!` names no field and is ignored. In `!x=1` and in `%21x`, the exclamation mark belongs to the key.
- **Typed variant, quotes:** One pair of double quotes around a decoded value is removed. A quoted value is always a string.
- **Typed variant, conversion:** With `convert=True`, an unquoted `true` or `false` in lower case becomes a boolean. An unquoted whole number becomes an integer when it is written in its usual form with at most 18 digits. So `0` and `-12` convert, while `007`, `+5`, `-0` and `1.5` stay strings.
