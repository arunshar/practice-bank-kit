# k013 solution: Recipe management system in four levels

**Clarifying questions:**

1. Is `ADD` on an existing name an error, or does it overwrite? I say it is an error.
2. Which operations record a version, and does a rollback record one? I say that `ADD`, `UPDATE` and `DELETE` do, and I make the rollback an option.
3. After a rollback, can I still go to a later version? I say yes, because nothing is removed.
4. Does a rollback also change the users? I say no, because the version belongs to the recipes.
5. How are equal sizes ordered? I order them by name.

Nobody answers questions in an online assessment. Read the visible sample tests first, because they can settle the output texts and most of these points.

**Brute force:** Keep only a log of all changes, and replay the log from the start on every call. With $V$ changes, the log that leads to the current state has up to $V$ entries. If each change scans a list of recipes, one replay costs $O(VR)$ for $R$ recipes. The test file uses this version as its reference.

**Optimal approach:** The candidate described level 4 as a version ID for each operation plus one extra map from the ID to the version. A list does the same work here, because the IDs are 1, 2, 3 and so on. The key insight is that a saved version is safe when nobody ever changes it.

1. `_recipes` maps a name to a size, so `GET` is one lookup.
2. A change first copies the map, edits the copy, and makes the copy the current state. The same copy is stored as the new version.
3. A rollback only points the current state at the stored version. This is safe, because the next change starts from a fresh copy again.
4. The version ID is the position in the history plus one. A rollback removes nothing, so an ID is never used twice.
5. All checks run before the first write, so a failed command changes nothing.
6. `execute` splits the text, calls one method and turns the result or the error into a line. The store itself knows nothing about text.

The stated limit makes full copies a good choice. The history has at most 1000 versions, and one version adds at most one recipe, so version $v$ holds at most $v$ recipes. All copies together hold at most $1 + 2 + \dots + 1000 = 500{,}500$ entries. In our run, 1000 `ADD` commands with short names used about 14 MB. The compact system used about 0.24 MB.

**Why it is optimal:** `GET` takes expected constant time, which cannot be improved beyond a constant factor. A listing must output all $R$ recipes, so it needs at least $R$ steps. A method that sorts names only by comparing them needs $\Omega(R \log R)$ comparisons in the worst case, and the sort matches that. A change in the base class costs $O(R)$, and that is not the best possible. V2 lowers it to expected $O(1)$. I still start with full copies, because the limit is small and the code is shorter.

**Complexity:** Let $R$ be the number of recipes, $V$ the number of versions and $m$ the number of matches. Dictionary bounds are expected time. Names have at most 100 characters, so I count one name as constant.

| Call | `RecipeSystem` | `CompactRecipeSystem` |
|---|---|---|
| `add_recipe`, `update_recipe`, `delete_recipe` | $O(R)$ | $O(1)$ |
| `get_recipe`, `add_user` | $O(1)$ | $O(1)$ |
| `search_recipes` | $O(R + m \log m)$ | the same |
| `list_recipes` | $O(R \log R)$ | the same |
| `rollback` | $O(1)$ | $O(V)$ in the worst case |
| Memory of the history | $O(VR)$ | $O(V)$ |

**Variants:**

- **V1, a rollback is also a version:** The current state is stored once more under a new ID. It is the same object, so the base class needs no extra copy. The rollback now needs room in the history, and the check for room comes before the state changes.
- **V2, a large store:** Each version stores only its parent version and one change, as a name with its size before and after. The versions form a tree, because a change after a rollback starts a new branch. A rollback undoes changes up to the common ancestor, and then it redoes changes down to the chosen version. A parent always has a smaller ID than its child. So when the two IDs differ, the larger one cannot be an ancestor of the smaller one, and it is safe to step up from the larger one. A persistent balanced tree is another choice. It gives $O(\log R)$ changes and $O(1)$ rollbacks, but it takes more code.

**Follow-ups:**

1. **Assigning a stored copy:** The suggested solution in the source does this. It copies the map when it records a version, but the rollback makes the stored map the live map. The next `UPDATE` then edits the stored version too. Example 3 shows it: after `ROLLBACK 1` and `UPDATE Pasta 99`, version 1 would hold 99. The fix is to copy on restore, or to never edit a stored map, as this solution does.
2. **Memory of full copies:** It is at most 500,500 entries in total, as shown above. I would say this number out loud, because it justifies the simple design.
3. **A history for each recipe:** Map each recipe to a list of its own versions, and append to it on every change. The rollback then takes a recipe and a version number, and it appends the old content as the newest version. It must also check that the old name is still free when names can change. The Anthropic bank has this form with full code (n010). Practice both, because this report describes level 4 in only a few words.
4. **Users in a rollback:** Store a pair for each version, with the recipes and the users. `ADDUSER` then records a version too, or else a rollback would silently drop users that no version contains.
5. **Dropping the oldest versions:** With full copies, keep the versions in a dictionary with a growing counter, and delete the smallest ID. IDs must no longer come from the length of the history. With stored changes this is harder, because a removed version can be the parent of a kept one. Its change must then be merged into the children.
6. **Many searches per second:** The keyword can match in the middle of a name, so a map of whole words is not enough. I would index each group of three letters of the case-folded name, intersect the sets of names, and then check the real names. Keywords shorter than three letters still need a scan. The index must also follow a rollback.
7. **Several threads:** Put one lock around each public method that writes. In the base class a stored map never changes, so a reader can take the current map once and work on it without the lock. The compact class edits its map in place, so its readers need the lock too.
8. **Time plan:** I would aim to finish levels 1 to 3 in about 40 minutes, and leave the rest for level 4 and tests. The guide reports a rejection at 850 of 1000 points, so I would keep 10 minutes to test the edge cases. I would send every change through one helper from the start, because level 4 then touches one place.

**Pitfalls:**

- Reading version 0 as list index $-1$, which gives the newest version by accident.
- Recording a version before the change, so that `ROLLBACK 1` gives the empty store.
- Recording a version for a failed command, which shifts all later IDs.
- Cutting off later versions on a rollback. The next change would then reuse an ID.
- Sorting sizes as text, which puts 10 before 9.
- Lower-casing only the keyword and not the name in `SEARCH`.
- Splitting a command at every space, which breaks `"Tomato Soup"` and leaves the quotes in the name.
- Using `str.isdigit` for numbers. It accepts characters such as a superscript two, and `int` then fails.

The source shows no expected outputs, so its example cannot conflict with these rules. The output texts were chosen for this bank. In the real assessment, copy the exact texts from the statement.

**How to say it in the interview:**

1. "I keep the store and the text commands apart. Each command calls one method, and one place turns errors into output."
2. "Recipes are a map from name to size. Search is a scan that ignores case, and the listings are sorts with the name as the tie-break."
3. "Users are a separate set, and a rollback leaves them alone."
4. "Each change makes a new copy of the map, and that copy is the new version. I never edit a stored map, so a rollback is one assignment."
5. "The limit is 1000 versions, so all copies hold about half a million entries at most. For a larger store I would keep only the change and the parent of each version."
6. "I test an update after a rollback followed by a second rollback to the same version, a rollback to version 0, a full history, and a failed command that must not use an ID."
