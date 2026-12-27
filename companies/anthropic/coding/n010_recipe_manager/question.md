# n010: Four-level recipe manager with users and version history

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** medium | **Roles:** SWE, MLE | **Level:** not stated | **Round:** online assessment on CodeSignal, 90 minutes, four levels | **Reported:** Jun 2026 (last asked 16 Jun 2026) | **Mentions:** 6 related discussions on the listing card

**Source:** a reported Anthropic interview (Jun 2026). The page gives full signatures and rules for all four levels and one example. It gives no size limits.

## Problem

Write one in-memory class, `RecipeManager`. The assessment opens the levels in order, and the behavior from earlier levels must keep working. All name comparisons ignore case, but a name is stored and returned exactly as it was given.

**Level 1:** Store recipes.
- `add_recipe(recipe_id: str, name: str, ingredients: list[str]) -> bool` creates a recipe. It returns `False` when the ID is in use or when any recipe already has that name.
- `get_recipe(recipe_id: str) -> dict | None` returns `{"id": ..., "name": ..., "ingredients": [...]}` for the current state, or `None` when the recipe is missing.
- `update_recipe(recipe_id: str, name: str, ingredients: list[str]) -> bool` replaces the name and the ingredients. It returns `False` when the recipe is missing or a different recipe has the new name. A recipe may keep its own name.
- `delete_recipe(recipe_id: str) -> bool` returns `True` when it removes a recipe and `False` when there is none.

**Level 2:** Search and list.
- `search_recipes(query: str) -> list[dict]` returns the recipes whose name contains `query`, ignoring case. Fewer ingredients come first. Equal counts are ordered by recipe ID, ascending. IDs made only of digits compare as numbers, and other IDs compare as strings.
- `get_all_recipes() -> list[dict]` returns every recipe in the same order, or `[]` when the store is empty.

**Level 3:** Add users.
- `add_user(user_id: str, username: str) -> bool` registers a user. It returns `False` when the user ID is taken.
- `edit_recipe(user_id: str, recipe_id: str, name: str, ingredients: list[str]) -> bool` does the work of `update_recipe` for a user. It returns `False` when the user is not registered, the recipe is missing, or a different recipe has the new name.

**Level 4:** Keep a history.
- Each successful `update_recipe` or `edit_recipe` now adds a version, and the older versions stay. Creating a recipe makes version 1. Version numbers go up by one, and they are never reset or used twice.
- `get_recipe_history(recipe_id: str) -> list[dict] | None` returns `{"version": ..., "name": ..., "ingredients": [...]}` for each version, oldest first. It returns `None` when the recipe is missing.
- `rollback_recipe(user_id: str, recipe_id: str, version: int) -> bool` copies the chosen version and adds the copy as the newest version. It removes nothing from the history. It returns `False` when the user is not registered, the recipe is missing, the version is out of range, or a different recipe currently has the name from that version. A recipe never clashes with its own older versions.

## Examples

Example 1 comes from the source, and we added the `add_user` call that it needs. The other examples are ours.

**Example 1:** Rollback adds a version.

| Call | Result |
|---|---|
| `add_user("u1", "ana")` | `True` |
| `add_recipe("r1", "Pasta", ["egg", "flour"])` | `True`, version 1 |
| `edit_recipe("u1", "r1", "Spaghetti", ["egg", "flour"])` | `True`, version 2 |
| `edit_recipe("u1", "r1", "Carbonara", ["egg", "pork"])` | `True`, version 3 |
| `rollback_recipe("u1", "r1", 1)` | `True`, version 4 |
| `get_recipe_history("r1")` | versions 1 to 4, named Pasta, Spaghetti, Carbonara, Pasta |

**Example 2:** Levels 1 and 2. The table shows only the IDs of list results.

| Call | Result |
|---|---|
| `add_recipe("10", "Tomato Soup", ["tomato", "salt"])` | `True` |
| `add_recipe("10", "Salad", ["leaf"])` | `False` |
| `add_recipe("11", "TOMATO soup", ["tomato"])` | `False` |
| `add_recipe("9", "Onion Soup", ["onion", "salt"])` | `True` |
| `add_recipe("2", "Toast", ["bread"])` | `True` |
| `search_recipes("SOUP")` | IDs `"9"`, `"10"` |
| `get_all_recipes()` | IDs `"2"`, `"9"`, `"10"` |
| `update_recipe("2", "onion soup", ["bread"])` | `False` |
| `update_recipe("2", "TOAST", ["bread", "butter", "jam"])` | `True` |
| `get_recipe("2")` | `{"id": "2", "name": "TOAST", "ingredients": ["bread", "butter", "jam"]}` |
| `get_all_recipes()` | IDs `"9"`, `"10"`, `"2"` |
| `delete_recipe("9")` | `True` |
| `get_recipe("9")` | `None` |

**Example 3:** A blocked rollback, with user `u1` registered.

| Call | Result |
|---|---|
| `add_recipe("r1", "Pasta", ["egg"])` | `True` |
| `edit_recipe("u1", "r1", "Noodles", ["egg"])` | `True` |
| `add_recipe("r2", "PASTA", ["flour"])` | `True` |
| `rollback_recipe("u1", "r1", 1)` | `False`, and `r1` still has two versions |
| `delete_recipe("r2")` | `True` |
| `rollback_recipe("u1", "r1", 1)` | `True`, version 3 is named Pasta |

## Constraints

The source gives no limits. We assume that all data fits in memory, that one thread makes all calls, and that a few thousand recipes is a normal size. The standard library is enough.

## Variants

**V1, permissions:** The source says that some versions also require the user to own the recipe or to have permission on it. It gives no function for this, so the functions below are ours. `OwnedRecipeManager` has everything in `RecipeManager`, plus these methods:
- `add_owned_recipe(user_id, recipe_id, name, ingredients) -> bool` creates a recipe that the user owns. It returns `False` for an unknown user, a used ID or a used name.
- `grant_edit(owner_id, recipe_id, user_id) -> bool` lets another user edit. It returns `False` when `owner_id` does not own the recipe, when `user_id` is unknown, or when that user may already edit.
- `revoke_edit(owner_id, recipe_id, user_id) -> bool` removes a grant. It returns `False` when `owner_id` does not own the recipe or there is no grant.
- `edit_recipe` and `rollback_recipe` return `False` unless the user is the owner or has a grant. A recipe made with plain `add_recipe` has no owner, and every registered user may edit it. `update_recipe` and `delete_recipe` take no user, so they have no permission check.

**Example 4 (ours):** Users `ana`, `bo` and `cy` are registered.

| Call | Result |
|---|---|
| `add_owned_recipe("ana", "r1", "Pasta", ["egg"])` | `True` |
| `edit_recipe("bo", "r1", "Rice", [])` | `False` |
| `grant_edit("ana", "r1", "bo")` | `True` |
| `edit_recipe("bo", "r1", "Rice", [])` | `True` |
| `grant_edit("bo", "r1", "cy")` | `False` |
| `revoke_edit("ana", "r1", "bo")` | `True` |
| `rollback_recipe("bo", "r1", 1)` | `False` |
| `rollback_recipe("ana", "r1", 1)` | `True` |

**V2, chefs, ratings and orders:** The source says that some versions of Level 3 ask for a chef ranking or for order tracking, in place of the permission rules or on top of them. One candidate report lists a different function set. Level 1 had Create_recipe, Rate_recipe and Get_recipe_rate, Level 2 had Get_most_rated_chef, and Level 3 had Order_meal and more. Only these names are known, and Level 4 is not known. The rules below are our practice version, in the class `ChefRecipeManager(chef_order="count")`:
- `create_recipe(recipe_id, chef_id, name) -> bool` returns `False` when the recipe ID is taken. Names may repeat here.
- `rate_recipe(user_id, recipe_id, rating) -> bool` sets that user's rating and replaces an earlier one. It returns `False` when the recipe is missing. A rating that is not an integer from 1 to 5 raises `ValueError`.
- `get_recipe_rate(recipe_id) -> float | None` returns the average, or `None` when the recipe is missing or has no rating.
- `rank_chefs() -> list[str]` returns the chefs whose recipes have at least one rating. With `"count"`, more ratings come first and then the higher average. With `"average"`, those two measures swap places. The last tie-break is the chef ID, ascending. Any other `chef_order` raises `ValueError`.
- `get_most_rated_chef() -> str | None` returns the first chef in that ranking, or `None`.
- `order_meal(user_id, recipe_id) -> str | None` returns `"order1"`, `"order2"` and so on, or `None` when the recipe is missing. A failed call uses up no number.
- `get_user_orders(user_id) -> list[str]` returns the recipe IDs that the user ordered, oldest first.

**Example 5 (ours):** Chef `kim` has recipes `r1` and `r3`, and chef `lee` has `r2`. Recipe `r1` gets ratings 4 and 3, and `r2` gets a 5. The rate of `r1` is `3.5`, and the rate of `r3` is `None`. The most rated chef is `kim` by count and `lee` by average.

**V3, MLE candidates:** The source says that MLE candidates can get this same assessment before the live screen on prompting and engineering with LLMs. The task does not change.

## Follow-ups

The source shows none. These questions are ours:

1. How do you make sure that a failed rollback leaves nothing half changed?
2. What would you change if a recipe has thousands of versions with long ingredient lists?
3. How would you support many searches per second?
4. What changes if a deleted recipe must keep its history?
5. How would you make the class safe for several threads?
6. How would you store this in a SQL database?
7. How would you plan the 90 minutes?

## Assumptions

- **Ignoring case:** Two names match when their `lower()` values are equal, because the source speaks of lower-cased comparison. Spaces are not trimmed, so `"Soup"` and `"Soup "` differ. The rule is simple and not perfect for every language. For example, `"STRASSE"` and `"straße"` count as different names.
- **Current names only:** A name is taken only while it is the current name of a recipe. A rename, a rollback or a delete frees the previous name at once.
- **Mixed IDs:** The source does not say how a digit ID compares with another kind of ID. We put digit-only IDs first by value, and then all other IDs as strings.
- **Digits:** Only the ten ASCII digits count as digits. IDs with equal values, such as `"7"` and `"007"`, are ordered as strings, so `"007"` comes first. The empty ID is not a number.
- **Ingredient count:** The count is the length of the list, so a repeated ingredient counts each time.
- **Empty values:** Empty names and empty ingredient lists are allowed. An empty query matches every recipe.
- **Search result:** Each item has the same three keys as the result of `get_recipe`.
- **Deleting:** A delete also removes the history. The same ID can be added again, and the new recipe starts at version 1. The source does not cover this case. We read "never reset" as a rule about one recipe while it exists.
- **Unchanged content:** A successful edit with the same content still adds a version. A rollback to the newest version also adds one.
- **Version range:** Valid versions run from 1 to the newest one. Zero, negative and larger numbers return `False`, as the source asks. A value that is not an integer, including `True`, raises `ValueError`.
- **Permission:** The base class lets every registered user edit every recipe. V1 has the stricter rule.
- **Users:** User IDs keep their case. Two users may share a username.
- **Lists:** The class copies the lists that it receives, and it returns new lists. Later changes by the caller do not reach the store.
