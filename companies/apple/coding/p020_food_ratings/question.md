# p020: Food rating system

**Kind:** coding. **Topic:** heaps, top-k, intervals and sweep line. **Roles:** Software Engineer, Apple Ads. **Level:** Senior. **Round:** the report does not name it, but later replies call it a phone screen. **Reported month:** Oct 2026. **Mentions:** 1.

**Source:** a reported Apple interview (Oct 2026). The candidate gave only a short summary. It says that the task resembled LeetCode 2353 and that the candidate had to write both the class and its test cases. The full specification below is the standard problem, as the source page restated it. The real interview may have differed in details.

**Round context:** The interviewer opened with introductions and asked what the candidate wanted to do next. There was little discussion during the coding.

## Problem

A food guide tracks a fixed list of foods. Every food belongs to one cuisine and has one current rating. Write a class `FoodRatings` with these operations.

- `FoodRatings(foods, cuisines, ratings)` loads the guide from three arrays of the same length. Position `i` of each array describes one food: its name, its cuisine and its starting rating. No food name repeats.
- `changeRating(food, newRating)` replaces the rating of one food.
- `highestRated(cuisine)` returns the name of the food with the largest current rating in that cuisine. When several foods share that rating, it returns the name that comes first in dictionary order.

Then write test cases for the class yourself.

For automated checks, one test case is a JSON object with the arrays `foods`, `cuisines`, `ratings` and `operations`. An operation is `["changeRating", food, newRating]` or `["highestRated", cuisine]`. The output is a JSON array with the answers of the `highestRated` operations in order. An update adds nothing to the output.

## Examples

**Example 1 (from the source):**

```text
foods    = ["kimchi", "miso", "sushi", "moussaka", "ramen", "bulgogi"]
cuisines = ["korean", "japanese", "japanese", "greek", "japanese", "korean"]
ratings  = [9, 12, 8, 15, 14, 7]

highestRated("korean")    -> "kimchi"
highestRated("japanese")  -> "ramen"
changeRating("sushi", 16)
highestRated("japanese")  -> "sushi"
changeRating("ramen", 16)
highestRated("japanese")  -> "ramen"     both have 16, and "ramen" comes first
```

As JSON operations, this case outputs `["kimchi", "ramen", "sushi", "ramen"]`.

**Example 2 (written for this bank, the best food drops):**

```text
foods = ["a", "b", "c"], cuisines = ["x", "x", "x"], ratings = [9, 8, 7]

changeRating("a", 1)
highestRated("x")  -> "b"
```

**Example 3 (written for this bank, one name is the start of another):**

```text
foods = ["piee", "pie", "pies"], cuisines = ["x", "x", "x"], ratings = [4, 4, 4]

highestRated("x")  -> "pie"
```

## Constraints

These limits come from the source page.

- The number of foods $n$ satisfies $1 \le n \le 2 \cdot 10^4$, and all three arrays have length $n$.
- Food and cuisine names have 1 to 10 lowercase English letters.
- Every rating, old or new, is an integer from 1 to $10^8$.
- Every updated food exists, and every queried cuisine has at least one food.
- There are at most $2 \cdot 10^4$ updates and queries in total.

## Variants

The source reports no variants. These were written for this bank as likely extensions, and `FoodCatalog` in the code covers all three.

1. **Changing menu:** `addFood(food, cuisine, rating)` and `removeFood(food)` change the list of foods. A removed food may come back later under another cuisine.
2. **Top k:** `topRated(cuisine, k)` returns the best `k` foods in order, using the same tie rule.
3. **Limited memory:** The service runs for months, and some cuisines are updated often but rarely queried. After every call, the number of rating records kept for queries (`recordCount()`) must be at most twice the number of foods.

## Follow-ups

The first item comes from the source. The others were written for this bank.

1. Write the test cases yourself. Which cases matter most, and why?
2. How would you solve this in Java or C++?
3. What changes when many threads call the class at once?
4. What changes when the rating is the average of user votes?
5. How would you make every single query fast, including the slowest one?

## Assumptions

1. **Variations:** The report gives no differences from the standard problem, so the base class follows the standard problem.
2. **Tie rule:** Equal ratings go to the smaller name under Python string comparison. A name that is the start of another name is smaller, so `"pie"` beats `"pies"`.
3. **Unknown names:** The source promises that they do not occur. The code raises `ValueError` for an unknown food or cuisine.
4. **Bad ratings:** A rating outside 1 to $10^8$, a Boolean or a non-integer raises `ValueError`. Both end points are valid.
5. **Failed calls:** A call that raises an error leaves the ratings unchanged.
6. **Same rating again:** Setting a food to its current rating is valid and changes nothing.
7. **Names:** The code accepts any non-empty string. It does not enforce the lowercase rule or the length limit.
8. **Empty guide:** Three empty arrays are accepted, although the source starts at one food. Every query on that guide then raises `ValueError`.
9. **Food uniqueness:** Food names are unique across the whole guide, and a food may share its name with a cuisine.
10. **Top k size:** `k` must be an integer of at least 1. A `k` larger than the cuisine returns every food in it.
11. **Emptied cuisine:** When the last food of a cuisine is removed, a query for that cuisine raises `ValueError`.
12. **Missing parts:** The source gave no hint and no test cases. The tests in this folder are original.
