# a076: Find all recipes that can be made from supplies

**Kind:** coding | **Topic:** graph traversal, topological order and union-find | **Roles:** Software Engineer | **Level:** L5 | **Round:** round 2 of 3 (one hour, with the last half hour for two behavioral questions) | **Reported:** Oct 2026 | **Mentions:** 1 | **Difficulty:** untagged

**Source:** a reported Amazon interview (Oct 2026). The candidate gave only a short summary: a directed graph problem about working out what is needed to make a cake. The full statement below comes from the question card on the same page, and the card's match to this public problem is an interpretation. The report compares the problem to a different public problem number than the card does. Treat the exact wording as likely, not confirmed. The hints and test cases were not available.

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

The card also wraps this in text input and output. The program reads one JSON line that holds an object with the three keys, and it prints a JSON array.

```python
def solve_json_line(line: str) -> str: ...
```

## Examples

**Example 1 (from the source):**

```text
Input:  {"recipes":["sandwich","bread"],"ingredients":[["bread","meat"],["yeast","flour"]],"supplies":["yeast","flour","meat"]}
Output: ["sandwich","bread"]
```

The bread must be made first, but `sandwich` comes first in the output because it comes first in `recipes`.

The next examples were written for this bank.

**Example 2 (a missing item):**

```text
Input:  {"recipes":["cake","icing"],"ingredients":[["flour","icing"],["sugar","butter"]],"supplies":["flour","sugar"]}
Output: []
```

There is no butter, so there is no icing and no cake.

**Example 3 (a circle beside a dish that works):**

```text
Input:  {"recipes":["stew","stock","toast"],"ingredients":[["stock","salt"],["stew","water"],["bread"]],"supplies":["salt","water","bread"]}
Output: ["toast"]
```

## Constraints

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

   Example 1 gives `[["bread"], ["sandwich"]]`.

2. **Blocked dishes:** For every dish that cannot be made, return the items on its own list that you never get. Keep the order of that list.

   ```python
   def blocked_recipes(recipes, ingredients, supplies) -> dict[str, list[str]]: ...
   ```

   Example 2 gives `{"cake": ["icing"], "icing": ["butter"]}`.

3. **Supplies that arrive over time:** The recipes are fixed, and supplies come one at a time. After each arrival, report the dishes that have just become possible.

   ```python
   class RecipeBook:
       def __init__(self, recipes, ingredients) -> None: ...
       def add_supply(self, item: str) -> list[str]: ...
       def makeable(self) -> list[str]: ...
   ```

   With the recipes of Example 1, adding yeast, meat and flour returns `[]`, `[]` and `["sandwich", "bread"]`.

## Follow-ups

The source shows no follow-ups. These were written for this bank as practice.

1. How do you know that your method stops, and that it is right, when recipes form a circle?
2. What changes when one dish has two or more alternative recipes?
3. What changes when supplies have amounts and cooking uses them up?
4. A customer wants one dish that is blocked. Which basic items should they buy?
5. What do you do when a supply is taken away again?
6. What changes with 100 million recipes that do not fit on one machine?

## Assumptions

- **Order:** The output follows `recipes`, as the source states. It does not follow the cooking order.
- **Circles:** A dish that needs itself, directly or through other dishes, cannot be made. A supply never shares a name with a recipe, so nothing can start the circle.
- **Unknown items:** An item that is neither a supply nor a recipe is never available. It is not an error.
- **Empty lists:** The source promises at least one item per recipe and at least one supply. The code also accepts empty lists. A dish that needs nothing can be made at once, and it belongs to stage 1.
- **Broken promises:** The code raises `ValueError` when the two list lengths differ, when a list repeats a name, or when a name is both a recipe and a supply. It also does so when a name is empty or is not a string, and when a list is given as one plain string.
- **Limits that are not enforced:** The code does not check the maximum sizes, the length of a name or its alphabet.
- **Matching:** Names match exactly. `Flour` and `flour` are different items.
- **Repeated arrivals:** Adding a supply twice to a `RecipeBook` is allowed, and the second time returns an empty list. Adding a name that is a recipe raises `ValueError`. A rejected call changes nothing.
- **JSON:** The output has no spaces, like the source example. Text that is not valid JSON, is not an object, lacks one of the keys, or is nested too deeply to read raises `ValueError`. Extra keys are ignored.
