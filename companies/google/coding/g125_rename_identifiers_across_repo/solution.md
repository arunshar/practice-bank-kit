# g125 solution

**Clarifying questions:**

- Which characters can a word hold? Can it start with a digit?
- What about `_private`, `__init__` and `MAX_SIZE`? They are not valid input for part 1, but the repository has them.
- Do names appear only as identifiers in code, or also in strings, configuration, generated code, reflection and stored data?
- Who uses this code from outside the repository? Is there a list of public interfaces?
- Which languages are in the repository, and does each have a compiler or a type checker?
- Can the change land in many small steps, and may old names live on for a while?

**Brute force:** For part 1, look at each character, skip underscores and capitalize the character after one. This is already linear. For part 2, the naive tool is a regular expression over all files. It changes third-party calls, strings and public names, so it breaks the contracts that the question wants to protect.

**Optimal approach:**

**Part 1:** Split the name at the underscores. Keep the first word and capitalize the first character of each later word. Use `word[0].upper() + word[1:]`. The method `word.capitalize()` gives the same result here, because valid words have no capitals, but it would change later capitals in other input.

**Part 2:** Treat the change as a program transformation with a written plan, and check the result independently. These are the steps.

1. **Take inventory:** Parse every file and list each symbol with its definition and its uses. Use the compiler's index or the type checker, because they know which definition each use refers to.
2. **Decide ownership:** A symbol may change only if we own its definition and every use of it. This gives three groups.
   - *Ours and internal:* The definition and all uses are in the repository. These names change.
   - *Theirs:* The definition is in a dependency. These names stay. A method that overrides or implements a third-party method stays too, because the framework calls it by name.
   - *Ours and public:* The definition is ours, but others call it. This covers exported functions, parameters that callers pass by name, RPC and JSON fields, database columns, command-line flags, plugin entry points, and hooks or parameters that a framework finds by name. These names stay, or they move later behind a shim.
3. **Check for clashes:** Compute all new names before any edit. Stop on a name that already exists and on two old names with one new name.
4. **Rewrite identifiers only:** Edit the positions that the parser reports. Strings and comments stay, so the diff holds nothing but renames.
5. **Validate:** Run the checks in the next section.
6. **Roll out in stages:** Send small changes, one package at a time, each with its own owner and its own rollback.

**How to trust tests that changed too:** The same tool rewrote the code and the tests, so a tool bug can change both in the same wrong way. A green run is then weak evidence. I would use several independent checks.

- **Compare programs:** Parse the old and the new version, apply the rename map to the old syntax tree, and require equal trees. This proves that no assertion, constant or call was dropped or edited. It covers the test files as well. `differs_only_by` does this.
- **Run the old tests on the new code:** Keep the test files from before the change. Supply the old names through shims, and run these untouched tests against the renamed code.
- **Count the tests:** Compare the number of collected tests before and after. Some frameworks find tests by a name pattern. A renamed test that no longer matches is skipped silently, and the run stays green.
- **Check that tests can still fail:** Plant a few bugs in the renamed code and confirm that the renamed tests catch the same ones as before.
- **Build everything:** Compile, type-check and lint all targets, including rarely built ones. In a compiled language this finds most missed uses. In Python, a missed use appears only when that line runs, so coverage matters.
- **Split the edits:** Where possible, change the production code in one commit and the tests in another. Shims supply the old names until the tests have changed too. Each commit is then checked against a side that did not move.

**Why it is optimal:** In part 1, every character of the name can affect the output, so a correct function must read all $L$ characters, and the method is linear. For part 2 I do not claim an optimal plan. I can argue that the model's rename is safe. It uses one map for the whole repository, no two names get the same new name, and no new name existed before. Two identifiers are therefore equal after the change exactly when they were equal before. Python finds variables by comparing names inside scopes, so each use still finds the same definition. The argument fails where something outside our identifiers refers to a name, and the `kept` reasons cover the cases that the model can see. Three gaps remain, and a person must list these names in `public`. The first is a name that is built at run time. The second is a name that a framework looks up by itself, such as the pytest hook `pytest_configure` or the injected parameter `tmp_path`. The third is a parameter that a listed class inherits with a method.

**Complexity:** Let $L$ be the length of a name, $S$ the total number of characters in the files, and $N$ the number of different names in them.

| Function | Time | Space |
|---|---|---|
| `to_camel_case` | $O(L)$ | $O(L)$ |
| `plan_renames` | $O(S)$ expected, plus sorting at most $N$ names | $O(S)$ |
| `apply_renames`, `differs_only_by` | $O(S + S')$ expected, with $S'$ for the new files | $O(S + S')$ |

These bounds treat parsing as linear in the size of a file.

**Variants:**

1. **The working model:** `plan_renames` reads each file with `ast` and sorts every identifier into a role. It is either defined here, read here, or owned by another object. It then applies the six reasons in order. The model decides by name only. If one `user_id` must stay, all of them stay. This keeps more names than needed, but it never has to guess. A real tool would use types, so it could rename a local variable `user_id` and keep the attribute `user_id`.
   - **Rewriting:** `apply_renames` uses `tokenize`, which reports the exact position of each name. It copies all other text unchanged, so the formatting stays as it was.
   - **Checking:** `differs_only_by` uses syntax trees and shares no rewriting code with `apply_renames`. It proves that only names changed. It does not prove that the plan chose the right names.

**Follow-ups:**

1. **Names outside plain code:**
   - **Strings and reflection:** Search strings for the old names as whole words. Report each match to a person, and keep the name until someone decides.
   - **Generated code:** Never edit the output. Change the generator or its template, and generate again. If the generator belongs to someone else, keep its names.
   - **Configuration:** Keep the key that is stored in the file, and map it to the new name when the program reads it.
   - **Serialized data:** Old records keep the old field names, so a renamed field would no longer load. Keep the name on the wire and give the field an explicit alias in the code.
2. **Text replacement:** It cannot see scope, ownership or context. It would change `json.dumps(x, sort_keys=True)`, a key inside a string, and part of a longer name. It also cannot tell our `read_all` from a third-party `read_all`.
3. **Rollout, shims and rollback:**
   - **Order:** Start with one small package that has good tests. Then move package by package, with leaves of the dependency graph first.
   - **Shims for public functions:** Add the new name and keep the old one as a thin function that warns and forwards. Move the callers, watch the use of the old name fall to zero, and then delete the shim. `old_name_for` is such a shim.
   - **Limits of a shim:** It does not help a subclass that overrides the old method name, and it does not rename parameters.
   - **Release:** Release to a small share of traffic first and compare error rates, because a missed name often shows up as a lookup error at run time.
   - **Rollback:** Each package is one change that can be reverted alone. Keep the tool and the map in the repository. The map is one-to-one, so the tool can also undo it. Do not mix the rename with any change of behavior or stored data, because those are harder to undo.
4. **Clashes:** `item_1` and `item1` both lead to `item1`, and `a_1_b` and `a1_b` both lead to `a1B`. A camelCase name can also exist already. The tool must stop on these names and report them. A person then picks a better name by hand.
5. **New code during the change:** Turn on a lint rule that rejects new snake_case names in packages that are done. Run the tool again on the latest version right before each merge, so nobody has to resolve conflicts by hand. A short freeze for one package is enough.

**Pitfalls:**

- **Starting part 2 too late:** The report says that the code is the small part. Finish it in a few minutes, list the edge cases, and move on.
- **Edge cases in part 1:** A single word must not change. A word that starts with a digit has no capital form. An empty word from `__` would make `word[0]` raise `IndexError`, so the code rejects such a name first.
- **Parameters as an interface:** Renaming a parameter breaks callers that pass it by name, even when the function keeps its name.
- **Trusting a green run:** Tests that were renamed by the same tool can hide its bugs, and tests that are no longer found cannot fail.
- **Mixing in cleanup:** Any extra edit makes the tree comparison fail, and you can no longer tell a cleanup from a tool bug.
- **Forgetting the camelCase names that exist:** A rename onto an existing name can silently join two variables.

**How to say it in the interview:**

1. "Part 1 is a split at the underscores. I keep the first word and capitalize the first letter of the others. I will test one word, one-letter words and digits."
2. "For the repository, I would not use a text replacement. I would use the compiler's symbol information."
3. "A name may change only if we own the definition and every use. Third-party names stay, and public names stay or move behind a shim."
4. "Strings, configuration, reflection and stored data need their own search, and a person decides."
5. "The tests are rewritten by the same tool, so I want independent evidence. I compare the syntax trees apart from the rename map, I run the old tests through shims, and I check that the number of tests did not fall."
6. "I roll it out package by package, and each step can be reverted alone. A lint rule keeps old-style names from coming back."
