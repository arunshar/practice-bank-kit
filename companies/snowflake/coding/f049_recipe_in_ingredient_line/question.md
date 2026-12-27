# f049: Recipe as a contiguous ingredient run

**Kind:** coding | **Topic:** two pointers and sliding window | **Roles:** SWE | **Level:** untagged | **Round:** 45 minutes | **Reported:** month untagged, listed as new in January to April 2026 | **Mentions:** 1 | **Difficulty:** untagged | **Frequency:** single report

**Source:** a reported Snowflake interview (January to April 2026). Only a short summary was available. It gives the task and the first two follow-ups. A trend guide adds the third follow-up. The function names, all the examples, the variants and the other follow-ups are mine.

## Problem

A kitchen line holds ingredients in a fixed order. You get this order as a list of names called `ingredients`. You also get a list of recipes. Each recipe is itself an ordered list of ingredient names.

For each recipe, decide whether its names appear in `ingredients` in the same order and directly next to each other. No other ingredient may sit between them.

Write `match_recipes(ingredients, recipes)`. It returns one boolean per recipe, in the order in which the recipes were given.

## Examples

The source shows no examples, so all of these are mine. Examples 1, 5 and 6 use this line:

`ingredients = ["flour", "egg", "milk", "egg", "milk", "salt"]`

**Example 1:**

| Recipe | Result | Reason |
|---|---|---|
| `["egg", "milk", "salt"]` | `True` | It is the run at positions 3 to 5. |
| `["flour", "milk"]` | `False` | `egg` sits between the two names. |
| `["milk", "egg"]` | `True` | It is the run at positions 2 to 3. |
| `["salt"]` | `True` | It is the last ingredient. |
| `["salt", "flour"]` | `False` | The line does not wrap around. |

**Example 2:** `ingredients = ["a", "a", "b"]`, `recipes = [["a", "b"]]` gives `[True]`. The run starts at position 1.

**Example 3:** `ingredients = ["sea salt", "egg"]`, `recipes = [["egg", "sea salt"], ["salt"], ["Egg"], ["egg"]]` gives `[False, False, False, True]`. Order matters, and a name must match as a whole.

## Constraints

The source states no limits. Plan for these, which are mine:

- There are up to 100,000 ingredients.
- The recipes hold up to 100,000 names in total.
- Names are short strings.

## Variants

The source lists no variants. The listing and the guide both use the word "subsequence", although each also says that the match has no gaps. Many people read "subsequence" as "gaps allowed", so variant 1 covers that reading. Variant 2 is mine.

1. **Gaps allowed:** Other ingredients may sit between the names of a recipe, but the order must hold. Write `match_recipes_with_gaps(ingredients, recipes)`. **Example 6:** the five recipes of Example 1 give `[True, True, True, True, False]`.
2. **Where it starts:** Return the first start position of each recipe, or -1. Write `first_positions(ingredients, recipes)`. **Example 5:** the five recipes of Example 1 give `[3, -1, 2, 5, -1]`.

## Follow-ups

Follow-ups 1 and 2 come from the listing. Follow-up 3 comes from the trend guide, which names streaming input, multiple threads and constant space as common follow-ups and lists recipe matching among its examples.

1. **Constant extra space:** Solve it with $O(1)$ extra space. Write `match_recipes_tight_memory(ingredients, recipes)`. As a harder second step (mine), also keep the time linear for each recipe. Write `match_recipes_tight_memory_fast(ingredients, recipes)`.
2. **Stream:** The ingredients arrive one at a time and may never end. Write a class `RecipeStream(recipes)`. Its method `feed(ingredient)` returns the indices of the recipes that are completed for the first time, and `results()` returns the booleans so far. **Example 4:** the recipes `[["egg", "milk"], ["milk"], ["milk", "egg"]]` and the stream `egg`, `milk`, `egg`, `milk` give `[]`, `[0, 1]`, `[2]`, `[]`.
3. **Several threads:** Split the work over several workers. Write `match_recipes_with_workers(ingredients, recipes, workers)`.
4. **Many ingredient lists (mine):** The recipes stay fixed, and thousands of ingredient lists arrive. What do you reuse?
5. **Changing recipes (mine):** The ingredient list stays fixed, and new recipes keep arriving. What do you prepare?
6. **Any order (mine):** The names of a recipe must be neighbors, but their order does not matter. What changes?
7. **Tests (mine):** Which test cases do you write?

## Assumptions

1. **Contiguous:** The base problem needs neighboring names. The listing says so directly, and variant 1 covers the reading with gaps.
2. **Output:** The result has one boolean per recipe, in input order. A repeated recipe gets its own entry each time.
3. **Empty recipe:** It gives `True`, even when `ingredients` is empty, because a run of length 0 is present everywhere. Its first position is 0. In a stream it is `True` in `results()` from the start, and `feed` never reports it.
4. **Length and borders:** A recipe longer than the line gives `False`. A run may start at the first ingredient and end at the last one. The line does not wrap around.
5. **Names:** Two names match only when the strings are equal. Case and spaces count, and the empty string is an ordinary name.
6. **Reuse:** Recipes are independent, so several recipes may use the same ingredients. With gaps allowed, one ingredient still serves at most one name of the same recipe.
7. **Constant space:** The limit does not count the inputs or the returned list. The inputs are read-only.
8. **Stream:** The recipes are known before the stream starts. Each recipe is reported once, at the end of its first run, and indices are in increasing order.
9. **Workers:** `workers` is an integer of 1 or more, and it may exceed the number of ingredients. A boolean is rejected.
10. **Bad input:** A list argument or a recipe that is not a sequence of strings raises `ValueError`. A bare string is rejected too, because Python would read it as a list of characters. A bad stream item raises `ValueError` and does not change the stream.
