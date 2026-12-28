# n010 solution: Four-level recipe manager with users and version history

**Clarifying questions:**

1. May any registered user edit any recipe, or only an owner? I start with any user, and I keep the rule in one method.
2. How does a digit ID compare with an ID such as `"r1"`? I put digit IDs first.
3. Can a deleted ID be added again, and does it start at version 1? I say yes to both.
4. Does an edit with no real change add a version? I say yes, because the rule speaks of each call.
5. Does the name rule look at old versions of other recipes? I say no, because only current names block.

Nobody answers questions in an online assessment. Read the visible sample tests first, because they can settle the permission rule and the ID order.

**Brute force:** Keep one list of recipes, each with its list of versions, and scan it on every call. With $R$ recipes, an ID lookup or a name check costs $O(R)$. A search costs $O(R + m \log m)$ for $m$ matches when names are short. The test file uses this version as its reference.

**Optimal approach:** The key insight is that every successful change is the same action, which is to add one version at the end. Create, update, edit and rollback differ only in where the content comes from and which checks run first.

1. `_versions` maps a recipe ID to its list of versions, oldest first. The last version is the current state, so there is no second copy to keep in step.
2. `_id_by_name` maps the lower-cased current name to the recipe ID. A clash means that the name is there with a different ID. This one test lets a recipe keep its own name.
3. `_append` is the only method that saves a version. It checks for a clash, removes the old name, writes the new name and then appends.
4. A version is a frozen object. A rollback appends the same object again, so the copy takes constant space, and the history cannot change later.
5. The version number is the position in the list plus one. Nothing is ever removed from the middle, so a number is not used twice while the recipe exists.
6. The sort key is `(ingredient count, ID key)`. The ID key places digit IDs first by value and other IDs after them as text.

**Why it is optimal:** An add or edit must read its $k$ ingredients to store them, so $\Omega(k)$ time is needed, and `_append` adds only expected constant work. A rollback takes expected $O(1)$ time. A history or a listing takes time at least linear in its output, and the history method matches that. A listing also has to order the recipes, and this design sorts them on each call. It is not optimal for repeated listings. A balanced search tree that stays in order would make each listing linear in $R$ plus the output, at the price of $O(\log R)$ extra comparisons on each write. The search scan does extra work when few recipes match, and follow-up 3 covers that case.

**Complexity:** Let $k$ be the number of ingredients in a call, $R$ the number of recipes, $m$ the number of matches, and $I$ the number of ingredients in the output. Dictionary bounds are expected time, and names and IDs are treated as short.

| Call | Time |
|---|---|
| `add_recipe`, `update_recipe`, `edit_recipe` | $O(k)$ |
| `get_recipe` | $O(k)$ |
| `add_user`, `rollback_recipe` | $O(1)$ |
| `delete_recipe` | $O(1)$, plus freeing the memory of its versions |
| `search_recipes` | $O(R + m \log m + I)$ |
| `get_all_recipes` | $O(R \log R + I)$ |
| `get_recipe_history` | linear in the output |

Space is linear in the text of all added and edited versions, plus one reference per rollback and the ID and username of each registered user.

**Variants:**

- **V1, permissions:** `OwnedRecipeManager` overrides `_can_edit`, which both `edit_recipe` and `rollback_recipe` call. It also overrides `_after_delete`, which `delete_recipe` calls. The owner and the set of editors live in two dictionaries, and a delete clears both. If they were not cleared, a new recipe with the same ID would inherit the old owner. The real assessment may pass the owner in another way, so read its signatures.
- **V2, chefs, ratings and orders:** `ChefRecipeManager` keeps each user's latest rating per recipe, so a second rating replaces the first. It also keeps a count and a sum per chef, and it updates them by the difference. A ranking of $C$ chefs costs $O(C \log C)$. The averages are compared as exact fractions, so rounding cannot break or create a tie. "Most rated" can mean the most ratings or the best average, so the choice is a constructor option. Only five function names come from the source. The names `rank_chefs` and `get_user_orders` are ours, and so are the rules.
- **V3, MLE candidates:** The task is the same, so the same preparation covers it.

**Follow-ups:**

1. **No half-finished rollback:** Run all checks before the first write, and keep all writes in `_append`. The rollback checks the user, the recipe, the range and the name clash. A test does a blocked rollback and then confirms that the history and the current state are the same as before.
2. **Thousands of long versions:** Rollback copies already share one object. For edits I would store only the changes from the previous version, plus a full copy every 50 versions or so, which bounds the cost of a read. The price is more code and slower reads, so I would measure the memory use first.
3. **Many searches per second:** The query is a substring, so a dictionary of whole words is not enough. I would keep an index from each group of three letters to recipe IDs, intersect the sets for the query, and then check the real names. Queries shorter than three letters still need a scan. A cache of recent results, cleared on each write, is a simpler first step.
4. **History after a delete:** Mark the recipe as deleted and keep its versions. Its name leaves the name dictionary, and the normal reads treat it as missing. A later add with the same ID would then continue the numbering, which is the strictest reading of "never reset".
5. **Several threads:** Put one lock around each public method. The clash check and the write must hold the same lock, because two threads could otherwise both find a name free. `edit_recipe` and `rollback_recipe` do not call other public methods here. `add_owned_recipe` in V1 does, so it needs a reentrant lock or an internal helper.
6. **SQL database:** I would use a `recipes` table with the current name and version number, and a `recipe_versions` table with the key `(recipe_id, version)`. In PostgreSQL, a unique index on `lower(name)` in `recipes` enforces the name rule for concurrent writers. An edit locks the recipe row, inserts the version and updates the current row in one transaction.
7. **Time plan:** The source advises at most 25 minutes for Levels 1 and 2 together, and it says that a clean Level 3 is worth more than a buggy Level 4. I would build the version list at the start only if I already expect Level 4. Otherwise I would keep all writes in one helper, so that adding the history later changes one place. The source says that candidates often finish three of the four levels. It advises a full timed practice run, and a small version store that you have written before.

**Pitfalls:**

- Cutting the history back to the chosen version on a rollback. The rule adds a new version and removes nothing.
- Reading version 0 as list index $-1$, which copies the newest version by accident.
- Skipping the name check on a rollback, or comparing that name with its case.
- Reporting a clash when a recipe keeps its own name or changes only its case.
- Leaving the old name in the name dictionary after a rename, a rollback or a delete.
- Sorting digit IDs as text, which puts `"10"` before `"9"`.
- Comparing two IDs as numbers when both are digits and as text otherwise, with no rule for the mix. That gives a circle: `"9"` is before `"10"`, `"10"` is before `"1a"`, and `"1a"` is before `"9"`. A sort needs one consistent key.
- Using `str.isdigit`, which also accepts characters such as a superscript two. The call `int` then fails on that character.
- Mixing `lower()` in one place and `casefold()` in another. They differ on letters such as the German sharp s, so one method must be used everywhere. The source asks for lower-casing.
- Storing or returning the internal ingredient list, so that the caller can change an old version.

The source example is correct under these rules. It leaves out the `add_user` call, and without that call each edit would return `False`.

**How to say it in the interview:**

1. "I keep a list of versions for each recipe, and the last one is the current state. Create, edit and rollback all add one version."
2. "A second dictionary maps the lower-cased current name to the recipe ID, so the uniqueness check is one lookup, and a recipe does not clash with itself."
3. "One helper does the check and then all the writes, so a failed call changes nothing."
4. "Search is a scan and a sort by ingredient count and then ID. Digit IDs sort by value, and I say where mixed IDs go."
5. "Level 3 is a permission check in front of the same helper. If the tests need ownership, I change that one method."
6. "I test a rollback to version 0, a rollback past the end, a rollback whose old name now belongs to another recipe, and a name that is used again after a delete."
