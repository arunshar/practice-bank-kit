# h006 solution: URL query-string parser

**Clarifying questions:**

- What value does a bare key get: `True`, an empty string or `None`? Is `a=` different from `a`?
- Should a repeated key give a list only when it repeats, or should every key give a list?
- Do I have an `unquote` helper, or do I write it?
- Should values stay strings, or should I convert numbers and booleans? What does a `!` prefix mean?
- Can the URL hold a fragment, and does `+` mean a space?
- Should bad input raise an error, or should I accept what I can?

**Brute force:** Split the query into $m$ parameters. For each key, scan all the parameters again and collect the values with the same key. This makes $O(m^2)$ key comparisons. The tests use this version as a reference.

**Optimal approach:** Read the parameters once and store them in a dictionary.

1. Cut the URL at the first `#`, and then keep what follows the first `?`.
2. Split the query on `&` and skip the empty pieces.
3. Split each piece at its first `=`. If there is no `=`, use the bare-key value.
4. Decode the key and the value.
5. Store the value. The first occurrence stores a plain value, the second one turns it into a list, and later ones append to that list.

The key insight is the order of steps 2 to 4. The delimiters `&` and `=` have a special meaning only in the raw text. An encoded `%26` is data, so decoding must wait until all the splitting is done. If you decode `q=salt%26pepper` first, the later split breaks it into `q=salt` and `pepper`.

**Why it is optimal:** Consider a URL of the form `?a=xxx...x`. Changing any one letter of the value changes the output. A correct program therefore has to read every letter of the value, which takes $\Omega(n)$ time on this input. The single pass takes $O(n)$ expected time, so it matches that bound.

**Complexity:** Let $n$ be the length of the URL. Splitting and decoding each touch a character a constant number of times. Dictionary operations take $O(1)$ expected time after hashing, and hashing all the keys costs $O(n)$ in total. The time is $O(n)$ expected, and the space is $O(n)$ for the pieces and the result.

**Variants:**

- **Typed values:** The loop stays the same, and one small function handles a value. It removes a pair of double quotes, and it converts an unquoted value only when `convert=True`. The source example returns `"1"` and `"true"` as strings although the variant names Integer and Boolean types. The default follows that example exactly, and `convert=True` gives the real types. The example also maps `!isBooleanField` to true, although many readers would expect `!` to mean false. Ask about both points before you code.
- **Other rule for a bare key:** The value is a parameter called `missing`. The code uses the separator that `partition` returns to tell `a` from `a=`, so the two stay different when `missing` is `True` or `None`.
- **Plus as a space:** Replace `+` with a space before percent decoding. In the other order, `%2B` would first become `+` and then wrongly become a space.

**Follow-ups:**

1. **Write `unquote` yourself:** Scan from left to right. At a `%`, check that the next two characters are ASCII hex digits, and turn them into one byte. Any other character is copied. A character outside ASCII takes several bytes in UTF-8, for example `%C3%A9` for one accented letter. For that reason the code collects neighboring bytes and decodes the whole run together. A malformed escape stays as it is, and invalid bytes become U+FFFD. The scan is $O(n)$, because the pieces are joined once at the end.
2. **Fragments:** Remove everything from the first `#` before you look for the `?`. In `/p#x?a=1` the question mark belongs to the fragment, so there is no query. An encoded `%23` in a value is safe, because decoding happens later.

**Pitfalls:**

- Do not call `int(pair, 16)` without a check. Python also accepts `+1`, a space with a digit, and digits from other scripts.
- `piece.split("=")` breaks on `b=x=y`. Split only at the first `=`.
- Testing `if result.get(key):` to detect a repeat fails when the first value is an empty string or `None`. Test `key in result`.
- Decoding each byte with `chr` gives wrong text for multi-byte characters.
- Decoding twice turns `%2526` into `&`, which changes the data.
- A mix of plain values and lists forces every caller to check the type. For a real library, offer a mode in which every key maps to a list.
- In the typed variant, `int` drops information from `007`. By default, recent Python versions also raise an error for a decimal string longer than 4,300 digits. The bank converts only the usual spelling with at most 18 digits.

**Preparation (from the source):** The trend report says that this question is graded on edge cases and on the tests that you write yourself. Aim to finish the basic version in 10 minutes, and then add repeated keys and decoding. The text table question fills the same kind of phone-screen slot, so practice the two together.

**How to say it in the interview:**

1. "I will confirm three rules first: the value of a bare key, the shape of a repeated key, and whether values stay strings."
2. "I drop the fragment, take the text after the first question mark, and split it on the ampersand. Empty pieces are skipped."
3. "I split each piece at the first equals sign, and only then I decode. An encoded ampersand is data, so decoding earlier would corrupt it."
4. "I store a plain value first, switch to a list on the second occurrence, and append after that."
5. "The time and the space are linear in the length of the URL."
6. "I will test a simple pair, a bare key, a repeated key and an encoded value. Then I will add a trailing ampersand and an encoded ampersand. If you want, I can write `unquote` next."
