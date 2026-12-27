# n023: Find every recipe that can be made from the given supplies

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** not stated | **Level:** not stated | **Round:** not stated | **Reported:** 2026, month not stated | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Anthropic interview (2026). Only a title was available, in a list of coding problems. The title names a well-known public problem, so this page restates the standard form of that problem. The interview version may differ in its rules, its signature or its follow-ups. The online assessment n010 (recipe_manager) is a different problem.

## Problem

You have three inputs:

- `recipes` is a list of dish names.
- `ingredients` is a list of lists. Entry `i` holds every item that `recipes[i]` needs.
- `supplies` is a list of the items that you have at the start.

You can make a dish when you have every item on its list. A finished dish counts as an item, so another recipe can use it. Nothing runs out, so one item can serve any number of recipes.

Some recipes can depend on each other in a circle. Some can need an item that you never get. Neither case is an error.

Return the names of all dishes that you can make. Keep them in the order in which they appear in `recipes`.

```python
def find_all_recipes(
    recipes: Sequence[str],
    ingredients: Sequence[Sequence[str]],
    supplies: Sequence[str],
) -> list[str]: ...
```

## Examples

The source shows no examples. Example 1 is the usual example of the standard form. Example 2 is reused from another bank, and Examples 3 and 4 were written for practice.

**Example 1 (one dish from supplies):**

```text
recipes     = ["bread"]
ingredients = [["yeast", "flour"]]
supplies    = ["yeast", "flour", "corn"]
answer      = ["bread"]
```

The corn is not needed, and an unused supply does no harm.

**Example 2 (a dish that needs another dish):**

```text
recipes     = ["sandwich", "bread"]
ingredients = [["bread", "meat"], ["yeast", "flour"]]
supplies    = ["yeast", "flour", "meat"]
answer      = ["sandwich", "bread"]
```

The bread must be made first, but `sandwich` comes first in the output because it comes first in `recipes`.

**Example 3 (a missing item):**

```text
recipes     = ["cake", "icing"]
ingredients = [["flour", "icing"], ["sugar", "butter"]]
supplies    = ["flour", "sugar"]
answer      = []
```

There is no butter, so there is no icing and no cake.

**Example 4 (a circle beside a dish that works):**

```text
recipes     = ["stew", "stock", "toast"]
ingredients = [["stock", "salt"], ["stew", "water"], ["bread"]]
supplies    = ["salt", "water", "bread"]
answer      = ["toast"]
```

## Constraints

The source shows no limits. These are the limits of the standard form.

- `1 <= len(recipes) <= 100`, and `len(ingredients) == len(recipes)`.
- Each recipe needs 1 to 100 items.
- `1 <= len(supplies) <= 100`.
- Each name has 1 to 10 lowercase English letters.
- Recipe names are distinct, and supplies are distinct. No name is in both lists.
- The items within one recipe are distinct.

## Variants

The source shows no variants. These three were written for this bank as practice.

1. **Stages:** Many cooks work at once. Stage 1 holds every dish that the supplies alone allow. Each later stage holds the dishes that become possible only after the stage before it. Return the stages as a list of lists, with each stage in the order of `recipes`. Leave out dishes that cannot be made.

   ```python
   def preparation_stages(recipes, ingredients, supplies) -> list[list[str]]: ...
   ```

   Example 2 gives `[["bread"], ["sandwich"]]`.

2. **Blocked dishes:** For every dish that cannot be made, return the items on its own list that you never get. Keep the order of that list.

   ```python
   def blocked_recipes(recipes, ingredients, supplies) -> dict[str, list[str]]: ...
   ```

   Example 3 gives `{"cake": ["icing"], "icing": ["butter"]}`.

3. **Supplies that arrive over time:** The recipes are fixed, and supplies come one at a time. After each arrival, report the dishes that have just become possible.

   ```python
   class RecipeBook:
       def __init__(self, recipes, ingredients) -> None: ...
       def add_supply(self, item: str) -> list[str]: ...
       def makeable(self) -> list[str]: ...
   ```

   With the recipes of Example 2, adding yeast, meat and flour returns `[]`, `[]` and `["sandwich", "bread"]`.

## Follow-ups

The source shows no follow-ups. These were written for this bank as practice.

1. How do you know that your method stops, and that it is right, when recipes form a circle?
2. What changes when one dish has two or more alternative recipes?
3. What changes when supplies have amounts and cooking uses them up?
4. A customer wants one dish that is blocked. Which basic items should they buy?
5. What do you do when a supply is taken away again?
6. What changes with 100 million recipes that do not fit on one machine?

## Assumptions

- **Version:** The source gives only a title, so the standard form decides every rule that it covers.
- **Order:** The standard form accepts any order. This bank fixes the order of `recipes`, so that each input has exactly one right answer. The output does not follow the cooking order.
- **Reuse:** Items are never used up. Follow-up 3 covers the case where they are.
- **Circles:** A dish that needs itself, directly or through other dishes, cannot be made. A supply never shares a name with a recipe, so nothing can start the circle.
- **Unknown items:** An item that is neither a supply nor a recipe is never available. It is not an error.
- **Empty lists:** The standard form promises at least one item per recipe and at least one supply. The code also accepts empty lists. A dish that needs nothing can be made at once, and it belongs to stage 1.
- **Broken promises:** The code raises `ValueError` when the two list lengths differ, when a list repeats a name, or when a name is both a recipe and a supply. It also does so when a name is empty or is not a string, and when a list is given as one plain string.
- **Limits that are not enforced:** The code does not check the maximum sizes, the length of a name or its alphabet.
- **Matching:** Names match exactly. `Flour` and `flour` are different items.
- **Repeated arrivals:** Adding a supply twice to a `RecipeBook` is allowed, and the second time returns an empty list. Adding a name that is a recipe raises `ValueError`. A rejected call changes nothing.
