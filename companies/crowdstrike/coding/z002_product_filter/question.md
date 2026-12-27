# z002: Filter a product list with one category and price rule

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** untagged | **Level:** untagged | **Round:** untagged | **Reported:** Oct 2026 | **Mentions:** 1

This comes from a reported CrowdStrike interview (Oct 2026).

## Problem

You get a list of products and exactly one filter rule. Return the ids of the products that match the rule. Keep the order of the input list.

Write `filter_products(products, rule) -> list[str]`.

Each product is a dictionary with three keys:

- `id` is a string.
- `categoryTags` is a list of strings that stands for a set of tags.
- `price` is a number.

The rule is a dictionary with these keys:

- `categoryTags` is an optional list of tags.
- `minPrice` is an optional lower price bound.
- `maxPrice` is an optional upper price bound.
- `operator` is the string `AND` or `OR`.

The matching rules are these:

- The category test passes when the product and the rule share at least one tag. Letter case does not matter.
- Both price bounds include their endpoints.
- The bounds that are given form one single price test. `OR` never treats the lower bound and the upper bound as two separate tests.
- A test is off when its value is missing or `null` (`None` in Python). The price test is off when both bounds are off.
- `AND` needs every test that is on to pass. `OR` needs at least one test that is on to pass.
- When no test is on, `AND` matches every product and `OR` matches none.
- An empty tag list in the rule is a test that is on and never passes. It is different from `null`.

Do not sort the ids, and do not remove repeated ids.

## Examples

Both examples come from the source.

**Example 1:**

```json
{"products":[{"id":"p1","categoryTags":["ELECTRONICS","HOME"],"price":100},{"id":"p2","categoryTags":["kitchen"],"price":50},{"id":"p3","categoryTags":["books"],"price":20}],"rule":{"categoryTags":["electronics"],"maxPrice":50,"operator":"OR"}}
```

Output:

```json
["p1","p2","p3"]
```

Product `p1` passes the category test. Products `p2` and `p3` pass the price test.

**Example 2:**

```json
{"products":[{"id":"p1","categoryTags":["ELECTRONICS","HOME"],"price":100},{"id":"p2","categoryTags":["kitchen"],"price":50},{"id":"p3","categoryTags":["electronics"],"price":101}],"rule":{"categoryTags":["Electronics"],"minPrice":80,"maxPrice":100,"operator":"AND"}}
```

Output:

```json
["p1"]
```

## Constraints

The source gives these limits as added testing limits, so treat them as unconfirmed.

- There are 0 to 100000 products.
- All products and the rule together hold at most 1000000 tags.
- Each tag has 1 to 100 characters.
- Prices and bounds are finite numbers from 0 to $10^{12}$.
- Inputs are valid, and `minPrice <= maxPrice` when both are given.

## Variants

**Program form (from the source):** The input is one JSON object with the keys `products` and `rule`. The output is a JSON array of the matching ids. Write `run_filter(text) -> str`, which takes the input text and returns the output text.

**Several rules (my practice extension, not reported):** Write `filter_by_rules(products, rules, joiner) -> list[str]`. Each rule keeps its own `operator`. The string `joiner` is `AND` or `OR` and joins the results of the rules. With an empty list of rules, `AND` matches every product and `OR` matches none.

## Follow-ups

The source shows no follow-ups. These are my practice follow-ups.

1. The same catalog receives many different rules. What would you prepare in advance?
2. The products arrive as a stream that does not fit in memory. What changes?
3. Rules can be nested, such as `(A or B) and not C`. How would you model them?
4. Tags can contain any Unicode text. What does "letter case does not matter" mean then?
5. How would you test this function?

## Assumptions

Points 1 to 3 are conventions that the source added itself. It says the original post did not specify them. The other points are my choices.

1. With no test on, `AND` matches every product and `OR` matches none.
2. An empty rule tag list is on and never passes.
3. Inputs are valid. The price bounds satisfy `minPrice <= maxPrice`.
4. Tags are compared after Unicode case folding (`str.casefold`). Spaces are not trimmed, and Unicode forms are not normalized.
5. A bound of 0 is a real bound and turns the price test on.
6. A price equal to a bound passes. Equal lower and upper bounds allow exactly that price.
7. The operator must be exactly `AND` or `OR`. Any other value raises `ValueError`, even for an empty product list.
8. A rule with `minPrice > maxPrice` raises `ValueError`, although the source rules this input out.
9. A product with an empty tag list never passes the category test.
10. The function does not change its inputs.
