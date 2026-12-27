# h029: Recipe manager with search, sorting and users

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Difficulty:** hard | **Roles:** SWE | **Level:** untagged | **Round:** online assessment, levels that unlock in order, length not shown | **Reported:** Jul 2026 (last asked 29 Jul 2026) | **Mentions:** 1

**Source:** a reported Airbnb interview (Jul 2026). The page gives full signatures and rules for Levels 1 to 3. It shows no examples and no size limits, and it says that Level 4 is not known.

## Problem

You write one in-memory `RecipeManager` class, level by level. The next level opens only when every test of the current level passes, and earlier behavior must keep working.

**Level 1:** Store recipes.
- `add_recipe(name: str, ingredients: list[str], steps: list[str]) -> str | None` stores a recipe and returns its new ID. IDs are `"recipe1"`, `"recipe2"`, and so on. It returns `None` when a stored recipe already has that name, ignoring case.
- `get_recipe(recipe_id: str) -> list[str]` returns three strings: the name, the ingredients joined by commas, and the steps joined by commas. Both lists keep their original order. It returns `[]` when the ID is missing.
- `update_recipe(recipe_id: str, name: str, ingredients: list[str], steps: list[str]) -> bool` replaces all three fields and returns `True`. It returns `False` when the ID is missing or a different recipe has the new name, ignoring case.
- `delete_recipe(recipe_id: str) -> bool` removes the recipe and returns `True`. It returns `False` when the ID is missing.

**Level 2:** Search and list.
- `search_recipes_by_ingredient(ingredient: str) -> list[str]` returns the IDs of all recipes that contain the ingredient, ignoring case. Recipes with fewer ingredients come first, and equal counts are ordered by recipe ID, ascending.
- `list_recipes(sort_by: str) -> list[str]` returns every recipe ID.
  - `"ingredient_count"` orders by number of ingredients and then by recipe ID, both ascending.
  - `"name"` orders by name, lexicographically, and then by recipe ID.
  - Any other value gives the same result as `"name"`.

**Level 3:** Users and edits.
- `add_user(user_id: str) -> bool` registers a user and returns `True`. It returns `False` when the user already exists.
- `edit_recipe(user_id: str, recipe_id: str, new_name: str, new_ingredients: list[str], new_steps: list[str]) -> bool` lets any registered user replace any recipe, because recipes have no owner. It returns `True` on success. It returns `False` when the user is missing, the recipe is missing, or a different recipe has the new name, ignoring case.

**Level 4:** The source does not know this level. The Variants section has a practice version that is ours.

## Examples

The source gives no examples. All examples in this file are ours, and they follow the choices in the Assumptions section.

**Example 1:** Level 1.

| Call | Result |
|---|---|
| `add_recipe("Pancakes", ["Flour", "Milk", "Egg"], ["Mix", "Fry"])` | `"recipe1"` |
| `add_recipe("PANCAKES", ["Flour"], ["Mix"])` | `None` |
| `add_recipe("Omelette", ["egg", "Butter"], ["Beat", "Fry"])` | `"recipe2"` |
| `get_recipe("recipe1")` | `["Pancakes", "Flour,Milk,Egg", "Mix,Fry"]` |
| `update_recipe("recipe2", "pancakes", ["Egg"], ["Fry"])` | `False` |
| `update_recipe("recipe1", "pancakes", ["Flour", "Milk", "Egg"], ["Mix", "Fry"])` | `True` |
| `get_recipe("recipe9")` | `[]` |
| `delete_recipe("recipe9")` | `False` |

**Example 2:** Level 2, after Example 1.

| Call | Result |
|---|---|
| `add_recipe("Toast", ["Bread", "Butter"], ["Toast it"])` | `"recipe3"` |
| `search_recipes_by_ingredient("EGG")` | `["recipe2", "recipe1"]` |
| `search_recipes_by_ingredient("butter")` | `["recipe2", "recipe3"]` |
| `search_recipes_by_ingredient("rice")` | `[]` |
| `list_recipes("ingredient_count")` | `["recipe2", "recipe3", "recipe1"]` |
| `list_recipes("name")` | `["recipe2", "recipe3", "recipe1"]` |
| `list_recipes("color")` | `["recipe2", "recipe3", "recipe1"]` |

The stored names are now `Omelette`, `Toast` and `pancakes`. Uppercase letters come before lowercase letters in plain string order, so `pancakes` is last.

**Example 3:** Level 3, after Example 2.

| Call | Result |
|---|---|
| `add_user("ana")` | `True` |
| `add_user("ana")` | `False` |
| `edit_recipe("bo", "recipe3", "Garlic Toast", ["Bread", "Garlic"], ["Toast it"])` | `False` |
| `edit_recipe("ana", "recipe3", "OMELETTE", ["Bread"], ["Toast it"])` | `False` |
| `edit_recipe("ana", "recipe3", "Garlic Toast", ["Bread", "Garlic"], ["Toast it"])` | `True` |
| `search_recipes_by_ingredient("butter")` | `["recipe2"]` |
| `search_recipes_by_ingredient("garlic")` | `["recipe3"]` |

## Constraints

The source gives no limits. We assume that everything fits in memory, that one thread makes all calls, and that a few thousand recipes is a normal size.

## Variants

The source shows no variants. The three below are ours, and they cover its open points.

- **V1, other orderings:** The constructor is `RecipeManager(id_order="numeric", name_order="exact")`. With `id_order="string"`, IDs are compared as plain strings, so `"recipe10"` comes before `"recipe2"`. With `name_order="ignore_case"`, the name order ignores case. Any other option value raises `ValueError`.
- **V2, many searches:** `FrequentSearchRecipeManager` has the same contract as `RecipeManager`. It is for a store where ingredient searches are far more common than writes, and a search should not look at recipes that do not match.
- **V3, practice Level 4:** `VersionedRecipeManager` adds a history to the same class. This is our guess at a useful drill, and it is not the reported Level 4.
  - Adding a recipe creates version 1. Each successful update, edit or restore creates the next version. A failed call creates none.
  - `version_count(recipe_id) -> int` returns the number of versions, or `0` for a missing recipe.
  - `get_version(recipe_id, version) -> list[str]` returns that version in the format of `get_recipe`, or `[]` when the recipe or version is missing.
  - `restore_version(user_id, recipe_id, version) -> bool` makes the old content current again. It returns `False` for a missing user, recipe or version, and when a different recipe now has the old name.
  - Versions start at 1. A version that is not an integer, or is below 1, raises `ValueError`.
  - Deleting a recipe deletes its history.

## Follow-ups

In the source, the later levels act as the follow-ups. These questions are ours:

1. How would you support many ingredient searches per second?
2. How do you make sure that a failed update leaves nothing half changed?
3. What changes if only the owner may edit a recipe?
4. How would you make the class safe for several threads?
5. How would you store this in a SQL database?
6. How would you search for recipes that contain all of several ingredients?
7. How would you return a long list in pages?

## Assumptions

- **ID order:** Recipe IDs compare by their number, so `recipe2` comes before `recipe10`. The source does not say. V1 gives the string order.
- **Name order:** Names compare as plain Python strings, so uppercase comes before lowercase. The source says only "lexicographically". V1 gives the order that ignores case.
- **Ignoring case:** Two texts match when their `casefold()` values are equal. Spaces are not trimmed, so `"Egg"` and `"Egg "` differ.
- **Ingredient match:** The whole ingredient must match. A search for `"egg"` does not find `"eggplant"`.
- **Ingredient count:** The count is the length of the list, so a repeated ingredient counts each time. A recipe still appears once in a search result.
- **Equal counts:** Recipes with equal counts are ordered by recipe ID, ascending.
- **ID numbers:** A failed add does not use up a number. A deleted ID is never given out again.
- **Names after a change:** A deleted recipe frees its name, and a renamed recipe frees its old name.
- **Own name:** A recipe may keep its name or change only its case. The new spelling is stored.
- **Empty values:** Empty names and empty lists are allowed. An empty list joins to `""`.
- **Commas:** A comma inside an ingredient or a step is kept as it is, with no escaping.
- **Input lists:** Later changes to a list that the caller passed in do not change the stored recipe.
- **User and recipe IDs:** These are compared exactly, so `"ana"` and `"Ana"` are different users.
- **Sort option:** `sort_by` is compared exactly, so `"INGREDIENT_COUNT"` gives name order.
