# d006: Front end: build a menu page from a mockup and an API

- **Kind:** coding
- **Topic:** arrays, hashing and prefix sums
- **Roles:** SWE (front end), with a full-stack version
- **Level:** E4 is named for the full-stack version. No level is named for the front-end version.
- **Round:** phone screen and onsite coding, 75 minutes
- **Reported month:** Nov 2026
- **Mentions:** 3
- **Difficulty:** medium (frequency label: low)
- **Source:** a reported DoorDash interview (Nov 2026)

**What was available:** A full question page was available. It gives the task, the variants, two price formats and one follow-up title. It does not give the mockup or the data shape, and the follow-up panel was collapsed. The API fields, the numeric limits and the Python model below are this bank's own additions.

## Problem

**The reported task:** You receive a design mockup image and a mock API endpoint that returns JSON. You build a component that renders the data so that it matches the mockup. It is written in React with TypeScript, or in vanilla JavaScript for some teams.

You work in HackerRank's browser editor. There is no local IDE, and there may be no live preview. The source says that the TypeScript types for the API response are graded, so avoid `any`. A CSS file is usually provided.

**The full-stack E4 phone screen:** You fetch data from a REST API and show it as a responsive card grid. The page handles loading and error states and formats currency correctly.

**The second round:** The source says that the onsite extends the phone screen with the same data model and more interactions.

**The practice version:** The page is a restaurant menu. It shows one section per category, and each section holds a grid of item cards. The interview answer is front-end code. For a drill that can be tested, write the page logic in Python:

1. `format_price(price_cents)` returns the price text for a card.
2. `parse_menu(payload)` checks the API payload and returns a `Menu`.
3. `filter_tags(menu)` returns the labels of the filter buttons.
4. `is_open(category, now_minute)` says whether a category may appear at that minute of the day.
5. `build_sections(menu, active_tags, expanded_ids, now_minute, limit)` returns the sections to draw, from top to bottom.
6. `grid_columns(container_width, min_card_width, gap)` returns how many cards fit in one row.
7. `MenuPage` holds the page state, the pressed filters and the expanded categories. The state is idle before the first request, and after that it is loading, ready or error.
8. `field_labels(records, field)` returns the button labels for any response field.
9. `filter_by_field(records, field, value)` returns the records that one such button keeps.

The payload has this shape:

```text
{
  "categories": [{"id": str, "name": str, "hours": [start, end] or null (optional),
                  "filter_mode": "all", "any", "ignore" or null (optional)}],
  "items": [{"id": str, "category_id": str, "name": str,
             "price_cents": int, "tags": [str] (optional)}]
}
```

A section follows these rules:

- With no pressed filter, every item matches.
- With pressed filters, the category's `filter_mode` decides. `"all"` is the default, and the item must carry every pressed tag. `"any"` needs at least one of them. `"ignore"` keeps every item.
- A category with no matching item is hidden. A category outside its hours is hidden too.
- A section first shows at most `limit` matching items. If it has more, it offers "See more". After a click it shows all of them and offers "See less".

## Examples

The source gives only two price formats, `$12.99` and `$1,234.56`. All menus, inputs and other outputs here are ours. The category ids are the names in lower case.

The menu has these categories, in order: Starters, Mains and Breakfast. Breakfast has hours `[420, 660]`, which is 07:00 to 11:00.

| Item id | Category | Name | Price in cents | Tags |
|---|---|---|---|---|
| s1 | Starters | Spring rolls | 650 | vegan |
| s2 | Starters | Wings | 1100 | spicy |
| s3 | Starters | Edamame | 500 | vegan, gluten-free |
| m1 | Mains | Mapo tofu | 1450 | vegan, spicy |
| m2 | Mains | Beef noodles | 1625 | none |
| b1 | Breakfast | Congee | 800 | gluten-free |

With `limit = 2`, the sections are these:

| Pressed filters | Expanded | Minute | Sections |
|---|---|---|---|
| none | none | 720 | Starters: s1, s2 (See more, 1 hidden). Mains: m1, m2 (no control) |
| none | Starters | 720 | Starters: s1, s2, s3 (See less). Mains: m1, m2 (no control) |
| vegan, spicy | none | 720 | Mains: m1 (no control) |
| gluten-free | none | 420 | Starters: s3. Breakfast: b1 |
| gluten-free | none | 660 | Starters: s3 |

A category with its own filter behavior, at minute 720 with `limit = 2`:

| `filter_mode` of Starters | Pressed filters | Sections |
|---|---|---|
| any | vegan, spicy | Starters: s1, s2 (See more, 1 hidden). Mains: m1 (no control) |
| ignore | gluten-free | Starters: s1, s2 (See more, 1 hidden) |

Other examples:

- `format_price(1299)` returns `"$12.99"`, and `format_price(123456)` returns `"$1,234.56"` (the formats from the source).
- `filter_by_field(items, "tags", "vegan")` keeps the records s1, s3 and m1 of the payload's `items` list.
- `field_labels(items, "category_id")` returns `["starters", "mains", "breakfast"]`.
- `format_price(650)` returns `"$6.50"`, and `format_price(5)` returns `"$0.05"`.
- `filter_tags(menu)` returns `["vegan", "spicy", "gluten-free"]`.
- `grid_columns(664, 200, 32)` returns 3, and `grid_columns(663, 200, 32)` returns 2.

## Constraints

The source gives no limits. This bank uses the following ones:

- Every id, name and tag is a non-empty string. Ids are unique within categories and within items.
- Prices are integers of at least 0, in cents.
- `limit` is an integer of at least 1. `now_minute` runs from 0 to 1439.
- A button value for `filter_by_field` is a non-empty string or None.
- Invalid input raises `ValueError`.

## Variants

All of these come from the source.

1. Add filter buttons that filter the list by a tag or by a response field.
2. Add a new category with its own filter behavior.
3. Add a "see more / see less" toggle that expands or collapses a list section.
4. Match the mockup's CSS to the pixel, with flexbox rows that hold an image, a price and a category.
5. Full-stack E4 phone screen: fetch from a REST API, render a responsive card grid, handle loading and error states, and format currency.

## Follow-ups

The first one comes from the source. Its panel was collapsed, so only the title is known.

1. How would you improve the code?

The rest are ours.

2. The user reloads the menu twice, and the first response arrives last. What does the page show?
3. How do you make the filter buttons and the collapse control accessible?
4. The menu grows to 5,000 items. What becomes slow, and what do you change?
5. How would you test this page?
6. How should filters survive a page refresh or a shared link?
7. The preview does not work and `console.log` prints `undefined`. How do you find the cause?

## Assumptions

- **Two filters:** By default an item must carry all pressed tags. No pressed filter means that every item matches.
- **A category's own filter behavior:** The source does not say what it is. We model it as `filter_mode` with the values `"all"`, `"any"` and `"ignore"`. A missing or null value means `"all"`. Any other value rejects the payload. Hours and the collapse limit still apply to an `"ignore"` category, and its item tags still get filter buttons.
- **Filter by a response field:** One value is chosen at a time. A record matches if the field equals the value, or if the field is a list that holds it. The match is exact. Missing fields, empty strings and non-string values never match and give no label. None means that no button is pressed.
- **Button text:** The source writes "see more / see less". We use "See more" and "See less".
- **Images:** The source names an image in each row, but not its field. The front-end code assumes an optional `image_url`, and the Python model ignores it.
- **Price unit:** The source does not say whether the API sends cents or dollars. We assume cents.
- **Order:** Categories and items keep the API order. Filter buttons follow the first appearance of each tag in the item list.
- **Tag matching:** Tags match exactly, including case. A repeated tag on one item counts once.
- **Condition for a category:** The source does not name the condition. We use two: at least one matching item, and an optional daily time window.
- **Time window:** The start minute is included and the end minute is excluded. The start is 0 to 1439 and the end is 0 to 1440. A start after the end means that the window passes midnight. A start equal to the end is an empty window, so the category is never shown. Missing or null hours mean that the category is shown all day.
- **Collapse limit:** The default is 3. A section with exactly `limit` matches has no control, even if it was expanded before.
- **Expanded state:** It survives a filter change. It is ignored for ids that the menu does not have.
- **Unknown filter:** For a tag that no item carries, `build_sections` returns no section for an `"all"` or `"any"` category. `MenuPage.toggle_filter` raises `ValueError` for it.
- **One string as a collection:** `build_sections` raises `ValueError` when `active_tags` or `expanded_ids` is a single string.
- **Bad payload:** One invalid record rejects the whole payload. `MenuPage` turns that into the error state.
- **Reload:** The page keeps the last good menu during a reload and after a failed one. Only the newest request may change the page, and only while it is still loading. `finish_load` and `fail_load` return False for a response that they ignore. They return True for every other response, including one with a bad payload. A successful reload drops pressed tags and expanded ids that no longer exist.
- **Prices:** The currency is US dollars, with a comma between thousands.
- **Grid:** Widths are whole pixels. An exact fit counts as a fit. There is always at least one column.
