# Solution: h035 Document redaction with a replacement dictionary

**Clarifying questions:**

- Do all replacements apply to the original document at once, or does each key run on the output of the one before?
- If `John` and `John Smith` both match at one position, does the longer key win?
- If two matches overlap but start at different positions, does the earlier one win?
- Is matching case sensitive? Should `John Smith` match inside `John Smithson`?
- Can a name be split by two spaces or a line break?
- Can a key or a replacement be empty?
- How long is the document, how many keys are there, and does one dictionary serve many documents?

The interview report leaves these rules open. I state the contract from `question.md` out loud before I write code.

**Brute force:** Scan the original document from left to right. At each position, compare every key with the text there and keep the longest match. Append its replacement and jump past the key. If no key matches, copy one character. Collect the pieces in a list and join them once.

Let $n$ be the length of the document, $k$ the number of keys, $L$ the length of the longest key, and $r$ the length of the output. The time is $O(n + nkL + r)$ and the extra space is $O(n + r)$. This version is correct, and it is a good first version for a short dictionary.

**Optimal approach:** Keep the same scan and make the test at each position cheaper. Put the keys in a trie, which is a tree with one character on each edge. Keys with the same beginning share a path, so one walk tests all the keys at once.

At a position, walk down the trie and remember the last key end that you pass. A later key end on the same path is a longer key, so the last one is the longest match. The walk stops when no key continues with the next character. The factor $k$ disappears from the scan.

The scan reads only the original document and writes to a separate list. Inserted text is therefore never searched, and the order of the dictionary has no effect.

**Trace:** Take the document `abcx` with the keys `ab` and `abcd`. The walk from position 0 passes the end of `ab` and remembers it. It goes on through `c` and fails at `x`. The match is `ab`, and the scan resumes at `c`.

**Faster version for many long keys:** A long walk can fail near its end, and the next position then repeats the work. `redact_many_keys` avoids this with Aho-Corasick, which adds a fail link to each trie node. The link leads to the longest proper suffix of the node's text that is also a path in the trie. After a mismatch, the scan follows links and never moves back in the document.

Aho-Corasick finds the longest key that **ends** at each position, and this problem needs the longest key that **starts** there. The code builds the automaton from the reversed keys and reads the document from right to left. A second pass from left to right then makes the same choices as `redact`.

**Why it is optimal:** Let $T$ be the total length of all keys. A method must read the whole document in the worst case. If the only key is `a` and the document has no `a`, then an unread character could be an `a`, and the answer would differ. A method must also read every key character in the worst case. Take a document that lists every key once, where no key contains another. An unread key character could be one that the document does not contain, and then that key would no longer match. Writing the output takes $r$ steps. The Aho-Corasick version takes $O(n + T + r)$ expected time, so it matches these bounds up to a constant factor. The trie scan can be slower by the factor $L$ in the worst case, but it is much shorter to write.

**Complexity:** Dictionary lookups take expected $O(1)$ time.

| Function | Time | Extra space |
|---|---|---|
| `redact` and `redact_with_options` | $O(T + nL + r)$ | $O(T + n + r)$ |
| `redact_many_keys` | $O(T + n + r)$ | $O(T + n + r)$ |
| `redact_in_sequence` | one full pass over the current text for each key | the size of the longest text between steps |

The text in `redact_in_sequence` can grow at every step. With the pairs `a` to `bb`, `b` to `cc` and `c` to `dd`, one letter becomes eight letters.

**Variants:**

1. **Whole words, any letter case, or both:** The scan stays the same. For whole words, a match may start or end only where the two neighboring characters are not both word characters. The walk applies this test before it records a key end, so a shorter key can still win when the longest one is refused. For any letter case, remove the case of the keys and of a copy of the document. Copy unmatched text from the original document, so its casing survives.
2. **One key after another:** Call `str.replace` once for each key. The code is very short, but the result depends on the order of the dictionary. It is right only when the caller wants a chain of rules.
3. **Many long keys:** Use `redact_many_keys`. The number of keys affects only the build step. One test uses 150,000 characters and near-miss keys of 3,001 characters, where the trie scan would need about 450 million steps.

**A short version in Python:** A regular expression can do the base task.

```python
import re

def redact_with_pattern(document, replacements):
    if not replacements:
        return document  # An empty pattern would match everywhere.
    keys = sorted(replacements, key=len, reverse=True)
    pattern = re.compile("|".join(map(re.escape, keys)))
    return pattern.sub(lambda match: replacements[match.group()], document)
```

The `|` operator takes the first alternative that matches, so the keys must go from longest to shortest. `re.escape` keeps characters such as `.` literal. The function form of the replacement keeps `\1` literal. I would mention this version and then write the scan, because the interviewer probably wants to see the matching logic.

**Follow-ups:**

1. **Simultaneous or sequential:** On `cat dog` with `cat` to `dog` and `dog` to `cat`, simultaneous replacement gives `dog cat` and sequential replacement gives `cat cat`. The sequential version can replace its own inserted text. It can also break a long key when a shorter key runs first, so `John Smith` becomes `first Smith`. I choose the simultaneous version for redaction because its result does not depend on the order.
2. **Whole words and letter case:** Whole-word matching adds a check at both ends of a match. It avoids `nameson`, but it also leaves `John Smithson` visible, so the product owner must choose. Case-insensitive matching adds a cleaning step and one new conflict, because `US` and `us` become the same key. I raise an error when their replacements differ.
3. **Cases to test:** I test an empty document, an empty dictionary, no match, repeated names and touching matches. I also test keys with a shared prefix, an empty replacement, a replacement that is itself a key, and a key cut off at the end of the document. Empty keys must be rejected, because an empty match would not move the scan forward.
4. **The visible `Lee`:** For privacy, a leftover surname is a leak. I would find all matches, including the overlapping ones, merge the spans that overlap, and replace each merged span with one neutral label. That hides every character of every match. The cost is that a merged span no longer maps to one dictionary value.
5. **Chunks:** A key can cross a chunk border, so the scan must not decide too early. I keep the unprocessed tail in a buffer. I process a position only when at least $L$ characters are available from it, or when the input has ended. Whole-word matching needs one more character on the right and the last character on the left. The buffer then holds at most one chunk plus about $L$ characters.
6. **Names outside the dictionary:** I would add a named entity recognition model that marks spans of people, places and contact details. Patterns would cover phone numbers and email addresses. The dictionary stays as an exact layer, and the spans from all layers are merged. A missed name is usually worse than an extra redaction, so I would set a target for recall first and then report precision. I would measure both on labeled documents, by entity type and by language.

**Pitfalls:**

- A loop over `document.replace` gives a cascade and a result that depends on the order.
- An empty replacement is a real value. A test such as `if value:` ignores it, so the code compares with `None`.
- Returning at the first key end gives the shortest match and breaks Example 2.
- After a failed walk, the scan must resume at the next character. If it resumes at the point of failure, it misses `bc` in `abcx` when `abcd` is also a key.
- Calling `lower()` on the whole document can change its length. `"İ".lower()` has two characters, and later positions are then wrong.
- The same accented name can be stored in two ways, as one character or as a letter plus a separate accent. A dictionary name in one form misses the other form, and that is a leak. In practice, I would normalize both inputs with `unicodedata.normalize("NFC", text)` first.
- Adding to one string in a loop can take quadratic time, so the code joins a list once.

**How to say it in the interview:**

1. "The matching rules are open, so I will propose one contract. Matching is literal and case sensitive, all replacements happen at once, and the earliest and then longest match wins."
2. "I will not call `replace` once for each key, because a later key could change text that I inserted."
3. "I scan the original document once from left to right. At each position I need the longest key that starts there."
4. "Testing every key works and costs $O(nkL)$. A trie tests all keys in one walk, so the scan costs $O(nL)$."
5. "I will test shared prefixes, an empty replacement, a replacement that is also a key, and a key cut off at the end."
6. "Whole-word and case-insensitive matching fit in the same scan. For a huge dictionary with long keys I would use Aho-Corasick, which is linear."
