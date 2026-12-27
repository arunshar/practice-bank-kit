# a111 solution: Get a nested value by a path string

**Clarifying questions:**

- What should a missing key or a bad position return? I assume a caller-supplied default.
- Is a malformed path a normal miss or an error? I assume that it raises `ValueError`.
- Can a key contain a dot or a bracket? I assume that it cannot in the base version, and quoted keys handle it later.
- Does `a.0` mean the key `"0"` or position 0? I assume the key.
- Are negative indices allowed? I assume that they are not.
- Should a key step be able to pick from a list, as some libraries allow? I assume that it should not.
- What does the empty path mean? I assume that it means the whole object.

Let $L$ be the length of the path and $k$ the number of steps in it, so $k \le L$.

**Brute force:** List every path in the structure next to its value, then look up the requested path in that table. This visits all $N$ values in the structure. Writing the path strings costs $O(N \cdot P)$, where $P$ is the longest path in the structure. The tests use this version as the oracle.

A more common first attempt cuts the first step off the path and calls itself on the rest of the string. Each cut copies the remaining text, so it costs $O(L^2)$ in the worst case. In Python it also fails near 1000 levels, which is the default recursion limit.

**Optimal approach:** The key insight is that the path is a tiny language, so reading the text and walking the data are two separate jobs.

1. Scan the path once from left to right and turn it into a list of steps. A string step is a key, and an integer step is a position. The path `ab[1].c.d[2][13]` becomes `["ab", 1, "c", "d", 2, 13]`.
2. At each point in the scan, the next character decides the case. An opening bracket starts an index. A dot starts a name. The very first name needs no dot. Anything else is an error.
3. Walk the object with a loop. A string step needs a `dict` that holds the key. An integer step needs a `list` that is long enough. The first failed check returns the default.

The step type carries the difference between `a.0` and `a[0]`. The walk therefore never guesses what a number means.

The split also gives a clean error rule. The whole path is checked before the walk starts, so a typo at the end of the path is reported even when an early key is missing.

**Why it is optimal:** Any correct solution must read every character of a valid path. A valid path has equally many opening and closing brackets. Suppose that a program skips one character. Replace that character with a closing bracket, or with a dot if it already is a closing bracket. The bracket counts no longer match, so the new path is malformed and must raise an error. The program cannot tell the two inputs apart, so it is wrong on one of them. The time is therefore at least proportional to $L$, and the solution matches that bound.

**Complexity:**

- **Time:** The scan takes $O(L)$, because the position only moves forward. The walk takes $O(k)$ expected dictionary and list operations, plus $O(L)$ in total to hash and compare the keys. The sum is $O(L)$ expected. It does not depend on the size of the object.
- **Space:** The list of steps takes $O(L)$. A version that walks while it scans needs space only for the current step, but it cannot report a malformed ending after an early miss unless it keeps scanning.

**Variants:**

1. **Set a value:** The code walks the part of the path that exists and stops at the one container that must change. It then builds the missing part from the last step back to the first, and it attaches the finished part with a single assignment. A later string step creates a `dict`, and a later index 0 creates a `list`. An error can occur only before that assignment, so a failed call leaves the object unchanged. The time is $O(L)$ expected.
2. **Existence test:** `has` calls the same walk with a private marker as the default. It returns `True` when the result is not the marker. Testing the result for truth or for `None` would be wrong.
3. **Strict lookup:** The scan stays the same. The walk raises `TypeError`, `KeyError` or `IndexError` at the first failed step, and the message carries the step number. The time stays $O(L)$ expected.
4. **Library style lookup:** Each step is turned into text for a `dict`. For a `list`, the text must look like a valid index. From memory, and not checked here, Lodash differs in more ways. It first tries the whole path as one key, it parses odd paths leniently without an error, and it can index into strings. Say this in the interview and ask which parts matter.
5. **Escaped dots:** Only the name reader changes. A backslash makes the next character ordinary, so `a\.b` is one step and `a\\.b` is two steps. Splitting on dots first cannot handle this without more patching.
6. **Negative indices:** The index reader accepts one minus sign. The walk accepts position $i$ when $-n \le i < n$ for a list of length $n$. The lower check matters because $-n-1$ would otherwise raise `IndexError` in Python.
7. **Quoted keys:** After an opening bracket, a double quote starts a quoted key that runs to the next quote without a backslash before it. The walk stays the same, which shows the value of the split.

**Follow-ups:**

1. **Default or error:** Both are reasonable, so I ask first and then stay consistent. A default suits optional data such as settings. An error suits data that must be there, because a silent default can hide a bug.
2. **`set` and `has`:** Both reuse the scanner. `has` is one line on top of the walk. `set_value` needs more care, because it must decide what container to create and must not leave a half-built path behind.
3. **A key with a dot:** I would add a backslash escape or a quoted form such as `["x.y"]`. Both change only the scanner. I would not try the whole path as a key first, because then the meaning of a path depends on the data.
4. **Malformed paths and negative indices:** `a..b`, `a[]`, `a[1.2]`, a trailing dot and a trailing `[` raise `ValueError` with the position. I keep negatives out of the base version because a computed index of -1 often signals a bug. `get_with_negative` shows the opt-in version.
5. **Missing value or stored `None`:** The caller passes a private marker object as the default and compares with `is`. The code tests `step not in current` and never tests whether the value is truthy.
6. **Few paths, millions of objects:** I would scan each path once and reuse its steps. `functools.lru_cache` on the scanner does this if it returns a tuple, so that no caller can change the cached steps. The cost per object falls to the $k$ lookups. The cache needs a size limit when users supply the paths.
7. **Very deep nesting:** The scan and the walk are both loops, so the call stack does not grow. The tests read through 25,000 pairs of `dict` and `list`, which is 50,000 levels. A recursive version needs a stated depth limit.
8. **Wildcard such as `items[*].price`:** I would add a wildcard step and keep a list of current values. A wildcard replaces each list with its elements, and any other step maps over the values and drops the misses. The result becomes a list. The time then depends on how many values match, so two wildcards in a row can grow the output quickly.
9. **Failed lookups in production:** `get_strict` names the failed step and the type that was found. I would not log the values, because they can hold customer data. The scanner already reports the character position of a syntax error.

**Pitfalls:**

- A single regular expression that only picks out names and numbers skips bad characters, so `a..b` or a trailing `[` passes silently.
- Splitting on dots and then patching the brackets makes it easy to accept `a[0]b`, `a.[0]` or `a..b` by accident.
- `str.isdigit` accepts characters such as the superscript two, and `int` then fails on it. The code checks the ten ASCII digits.
- `if not value: return default` loses stored zeros, empty strings and `False`.
- `current[step]` with a negative index silently reads from the end of a Python list, so the scanner rejects the minus sign.
- Python strings support indexing, so a check with `try` and `except` alone would let `s[0]` return a character.
- Reading a `defaultdict` with square brackets inserts an entry. The membership test comes first and avoids this.
- `int` refuses text above 4300 digits in recent Python versions. The 18-digit limit gives one clear error for a long index.

**About the source example:** The source shows the object shape and the path `ab[1].c.d[2][13]`, and says that the call returns the item at those steps. It does not list the 50 inner items. The tests fill them with 0 to 49, so the expected 13 is mine. The example agrees with the code.

**Practice drill from the source:**

1. Write the path scanner alone and test it on `a.b[0].c[2][13]`.
2. Write the walk alone, with a ready list of steps as input.
3. Join them, and add the malformed paths `a..b`, `a[]`, `a[1.2]` and a trailing dot.
4. Add `set_value` and `has`.

Before you finish, dry-run five cases by hand. They are the empty path, a single key, a single index, a path that is missing halfway and an index past the end of an array.

**How to say it in the interview:**

1. "First I will settle the edge cases. A missing value returns a default, a malformed path raises an error, and `a.0` is a key while `a[0]` is a position."
2. "I will split the work in two. One part turns the path into steps, and the other part walks the object."
3. "For your sample path the steps are `ab`, 1, `c`, `d`, 2 and 13. Strings are keys and integers are positions."
4. "The scan has one decision per step. A bracket starts an index, a dot starts a name, and anything else is an error."
5. "The walk is a loop. It checks the container type and the key or the bounds before each move, so deep data cannot overflow the call stack."
6. "The time is linear in the path length and does not depend on the object size. I will now dry-run a hit, a miss, a stored `None` and `a[0]b`."
