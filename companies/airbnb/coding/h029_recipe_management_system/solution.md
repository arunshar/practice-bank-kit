# h029 solution: Recipe manager with search, sorting and users

**Clarifying questions:**

1. Does `recipe2` come before `recipe10`? I use numeric order and keep the choice in one function.
2. Does the name order ignore case? The statement says only "lexicographically", so I use plain string order.
3. Must an ingredient match in full, or is part of it enough? I match the whole ingredient.
4. Does a repeated ingredient count twice? I use the length of the list.
5. Does a failed add use up an ID number? I say no.
6. May a recipe be renamed to its own name in another case? I say yes, because the clash rule is about another recipe.

In the online assessment nobody answers these questions. Read the visible tests first, because they often settle the order of IDs and names.

**Brute force:** Keep one list of recipes and scan it for every call. With $R$ recipes and $T$ ingredients in total, a name check or an ID lookup costs $O(R)$. A search costs $O(T + m \log m)$ for $m$ matches. This is correct, and the source says that a direct scan with a sort is acceptable for this task. The test file uses this version as its reference.

**Optimal approach:** The key insight is that a recipe has two identities, its ID and its name without case, and each one needs its own dictionary.

1. `_recipes_by_id` maps an ID to an immutable recipe record.
2. `_name_to_id` maps the casefolded name to the ID. A name clash means that this dictionary holds the name with a different ID. That single test covers add, update and edit, and it lets a recipe keep its own name.
3. `_save` is the only way to write a recipe. It checks first, then removes the old name, and then writes both dictionaries. A failed check returns before any write.
4. Each record also keeps a set of its casefolded ingredients. A search tests each recipe with one set lookup and then sorts by `(ingredient count, ID key)`.
5. `edit_recipe` checks the user and calls `update_recipe`, so Level 3 adds no new clash logic.

**Why it is optimal:** An add or update must read its whole input, so time linear in the input is needed, and `_save` takes expected linear time. A delete or an ID lookup takes expected $O(1)$ time plus the size of the output. A full listing must output $R$ IDs, so it needs at least $R$ steps. Ordering arbitrary names by comparisons needs $\Omega(R \log R)$ comparisons in the worst case, and the sort matches that. The search scan is not optimal when few recipes match. Variant V2 removes the scan.

**Complexity:** Let $k$ be the number of ingredients and steps in one call. The bounds are expected time, and they treat each string as having bounded length.

| Call | Time |
|---|---|
| `add_recipe`, `update_recipe`, `edit_recipe` | $O(k)$ |
| `get_recipe` | $O(k)$ to join the output |
| `delete_recipe`, `add_user` | $O(1)$ |
| `search_recipes_by_ingredient`, scan | $O(R + m \log m)$ |
| `search_recipes_by_ingredient`, V2 | $O(m \log m)$ |
| `list_recipes` | $O(R \log R)$ |

Space is linear in the stored text. V2 adds one entry per distinct ingredient of each recipe, and its delete costs $O(k)$.

**Variants:**

- **V1, other orderings:** Two small key functions hold the choice, so the sorts do not change. String order puts `recipe10` before `recipe2`, and the two orders first differ at the tenth recipe. If a hidden test fails only with ten or more recipes, check this rule first.
- **V2, many searches:** `FrequentSearchRecipeManager` keeps an inverted index, which maps each casefolded ingredient to a set of recipe IDs. The base class calls one hook after each successful change with the old and the new record. The subclass removes the old entries and adds the new ones there, so no stale ID can remain after an edit or a delete.
- **V3, practice Level 4:** `VersionedRecipeManager` uses the same hook to append each new record to a list. Records are immutable, so a version is only a reference and needs no copy. A restore goes through `edit_recipe`, so it obeys the user rule and the clash rule. The real Level 4 is unknown, so practice adding a level, and do not memorize this one.

**Follow-ups:**

1. **Many searches per second:** Use the inverted index of V2. If the same search repeats, cache its sorted result and drop the cached entry when a recipe with that ingredient changes. The cost moves to writes, which must now touch one set per ingredient.
2. **No half-finished update:** Run every check before the first write, and put all writes in one helper. The new record is also built before the first write, so a bad value such as a number in the ingredient list raises an error while the store is still unchanged. The code does not check the types of the steps.
3. **Only the owner may edit:** Store `owner_id` on the recipe and compare it in `edit_recipe`. Level 1 has no user in `add_recipe`, so I would ask how a recipe gets an owner. I would also ask whether the caller should be able to tell "not allowed" from "missing", since both are `False` here.
4. **Several threads:** Put one lock around each public method. The clash check and the write must be under the same lock, because two threads could otherwise both find the name free. A read and write lock helps only if reads dominate and the lock is a real bottleneck.
5. **SQL database:** Use a `recipes` table, a `recipe_ingredients` table with a position column, and a `users` table. In PostgreSQL, a unique index on `lower(name)` enforces the name rule even with concurrent writers. An index on `lower(ingredient)` serves the search. `lower` and Python's `casefold` differ for some letters, so I would store one normalized column that the application writes. A numeric primary key gives the numeric ID order.
6. **All of several ingredients:** Take the ID set of each ingredient, start with the smallest set, and intersect it with the others. The work is at most the size of the smallest set times the number of ingredients.
7. **Pages:** Return the sort key of the last item as a cursor, for example `(count, id)`, and continue after it. An offset can skip or repeat items when recipes are added between calls. For large lists I would keep the order in an indexed table or a balanced tree, so that each page does not sort everything again.

**Pitfalls:**

- Reporting a clash when a recipe keeps its own name or changes only its case.
- Leaving the old name in the name dictionary after a rename or a delete, which blocks that name for good.
- Making the ID from the number of stored recipes. After a delete, that would give out an ID that is already in use.
- Sorting IDs as strings without noticing that `recipe10` then comes before `recipe2`.
- Counting distinct ingredients when the rule is the length of the list.
- Searching the joined string, which finds `egg` inside `eggplant`.
- Raising an error for an unknown `sort_by`, although the rule asks for name order.
- Storing the caller's list itself, so that a later change by the caller changes the recipe.
- Reading version 0 as list index $-1$, which returns the newest version by accident.

The ID tie-break in name order never decides anything, because stored names are unique even without case. I still keep it in the sort key, because the contract states it and it costs almost nothing.

**How to say it in the interview:**

1. "I will use one dictionary by ID and one from the lowercase form of the name to the ID. The second one makes the uniqueness check a single lookup."
2. "Add, update and edit all go through one save helper. It checks first and writes second, so a failed call changes nothing."
3. "For search I scan and sort by ingredient count and then ID. That is simple and passes this level, and I can add an ingredient index in the same helper if searches dominate."
4. "I assume numeric ID order and plain string order for names. Each choice sits in one key function, so it is a one-line change."
5. "Level 3 is a user check in front of the existing update."
6. "I will test mixed-case duplicates, a rename to the same name, a name reused after a delete, and more than ten recipes for the ID order."
