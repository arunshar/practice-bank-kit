# j016 solution: Colander-style bug squash

The source names three bugs and one fix for each. The fixes are to drop `None` messages, to apply that filter at every nesting level, and to treat an empty list like a list of nulls. The code here is my practice library. The real checkout will look different, so practice the method and do not memorize the lines.

**Clarifying questions:**

- Which tests should pass at the end, and may I run the whole suite before I change anything?
- Is an empty message the same as `None`? I assume that it is.
- When a field fails without any message, should its key stay? I assume that it should.
- Does the empty-list rule cover only serialization? I assume so, because the report says serialization.
- Does a list of the wrong length stay an error in a fixed-length node? I assume that it does.
- May I use the debugger, and may I look up the library's documentation?

**Brute force:** Patch each symptom where it shows. Wrap the join in `try`, or call `str` on every message. The crash disappears, but the user sees text such as `None; 130 is greater than 120`. The same fault stays in other callers, so the next test fails for the same reason. A recursive rewrite that builds a new message list at every level is correct, but it copies one message once per level. That costs $O(d^2)$ for $d$ messages in a chain of $d$ nested lists, and plain recursion also stops near 1,000 levels.

**Optimal approach:** Follow each value from the place where it is created to the place where it breaks, and repair the first step that is wrong.

1. **Report 1:** Run the first named test. The traceback ends in `separator.join(msgs)` with a `TypeError`. `All` stores one message per failed validator, so the stored list is `[None, "130 is greater than 120"]`. `messages()` checks whether the whole message is `None`, but it never checks the items of a list. Filter `None` and `""` there. Every reader of messages goes through that method, so one repair covers them all.
2. **Report 2, first cause:** An inner `All` already stores a list, so the outer one stores a list inside a list: `[[None, "not even"], "7 is less than 10"]`. The filter from step 1 sees only the outer items. Flatten the nesting and apply the filter to each single message. The code uses its own stack, so deep nesting is safe.
3. **Report 2, second cause:** Two validators can reject the same child field. Both errors then have the key `form.a`, and `asdict()` assigned to that key twice, so the first message was lost. Add to the entry. The two paths share their parent, so remember which error objects already gave their messages to the key. Otherwise the parent's message appears twice.
4. **Report 3:** The check for "this list holds no data" required a non-empty list. Python's `all()` returns `True` for an empty list, which is the wanted answer, so remove the extra condition. In a fixed-length node, replace `[]` with one null for each child, and then every child applies its own default.

The key insight is that each report is one rule applied in too few places. The rules are "a message is a non-empty string" and "no data means nothing except nulls". State the rule, find the one place that every caller passes through, and put the rule there.

**Why it is optimal:** This argument is about running time. `messages()` must look at every stored item, because an item that it skipped could be a real message. The list check must look at every item in the worst case, because the last one could hold data. `asdict()` walks each path from the root to a leaf. When every name is non-empty and every leaf has its own key, each key contains all the names on its path. The walk is then linear in the size of the output plus the stored messages, so no method can grow more slowly. I do not claim that bound in two other cases. Unnamed nodes make a path longer than its key, and many leaves with one shared key are merged into a single short entry.

**Complexity:** Let $N$ be the number of errors, $P$ the sum of the path lengths over all leaves, and $M$ the size of the messages read for all keys.

| Step | Time | Extra space |
|---|---|---|
| `messages()` | linear in the stored items | linear in the stored items |
| `asdict()` | $O(N + P + M)$ | $O(P + M)$ |
| `serialize` with the list check | linear in the values visited | linear in the output, plus the schema depth |

$P$ can reach $O(N^2)$, for example when a chain of $N/2$ errors ends in $N/2$ leaves. The output is that large too when the nodes have names and the leaves have different keys.

**Variants:**

1. **Lists of messages:** Return the merged lists before the join. This form suits a program, because a message may itself contain `"; "`.
2. **Translation:** Translate after the filter. The function then never receives `None`, and it runs once for each message that appears. It must return a string, because the join comes after it.
3. **Alternatives:** `AnyOf` collects failures as `All` does, but it raises only when every validator failed. Both use one helper to combine errors, so the repairs cover both. `AnyOf()` with no validators raises `ValueError`, because no value could pass it.

**Follow-ups:**

1. **Where the repair goes:** I put it in the code that reads messages. Users write their own validators, so the library cannot trust each one. A filter in `All` alone would miss an error that a user built with a list. The stored message also stays unchanged, which helps in a debugger.
2. **A key without a message:** Keep it. The field did fail, and a missing key would tell the caller that the field is fine. A default text such as "Invalid" would also work, but that is a product decision, so I would ask.
3. **Risk of the new default:** Some callers may send `[]` on purpose to say "none". After the repair they receive the default, for example a list of payment methods. I would search the callers, write the change in the release notes, and mention that `null` and `[]` can no longer mean different things on a node with a default.
4. **Looking for a fourth bug:** I would search for every other reader of `.msg` and every other test for an empty list. Then I would compare the library with a small slow version on random error trees. The tests in this folder do that with a fixed seed. This gives evidence and not a proof.
5. **Ten minutes left:** I would commit the two repairs that work and state the cause of the third as far as I know it. Then I would name the next breakpoint. A clear cause without a finished patch is worth more than a rushed change that breaks other tests.
6. **A payments API:** I would return a 400-type error with a list of entries. Each entry has a field path, a stable error code and a readable message. Clients should branch on the code, because the text can change. I would leave the rejected values out of the response and the logs, since they may hold card data.

**Pitfalls:**

- Filtering with `if msg` on the whole list keeps a list such as `[None]`, because that list is not empty.
- Filtering every falsy item would also drop a message such as `0`. The code drops only `None` and `""`.
- A position of 0 is falsy. A test such as `if exc.index` sends the first item to the wrong key.
- Writing `value or default` during serialization replaces the valid values `0` and `""`.
- Filling a fixed-length node for every null-only list would hide a real length error. Only `[]` is filled.
- Changing the expected value in a named test is not a repair.
- After the first repair, the second named test still fails with a `TypeError`. The message now says that a list was found, so read it again before you assume that the first repair failed.

**Check against the starter:** `starter_buggy.py` fails 23 of the 38 tests, and `solution.py` passes all of them. With only the one-level filter of step 1, 19 tests fail. After step 2, 11 fail. After step 3, 7 fail, and all 7 belong to report 3.

**How to say it in the interview:**

1. "I will run the named test first and read the last frame of the traceback before I open other files."
2. "The join received a `None`. I will set a breakpoint in `asdict()` and look at the stored message, and then go up to where it was created."
3. "The cause is that a combined validator stores one message per failure, and some failures have none. I will filter where messages are read, because every caller goes through that method."
4. "The second test uses the same path, but now the list is nested. I will make the rule hold at every level, and I will also check two errors on one field."
5. "For the defaults, I compare a list of nulls with an empty list side by side. They split at the check for a non-empty list, so I will remove that condition and check the fixed-length case too."
6. "Now I run the whole suite, add one regression test per cause, and tell you which behavior changes for existing callers."
