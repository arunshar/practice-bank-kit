# x014: Query engine over JSON configuration metadata

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Software Engineer, Member, Commerce and Games | **Level:** L5 | **Round:** phone screen, problem solving part (one hour) | **Reported:** Apr 2026, about an interview in Jan to Mar 2026 | **Mentions:** 1 full report (a trend guide counts 3 for a row that this question shares with x012 and x013) | **Difficulty:** untagged

**Source:** a reported Netflix interview (Apr 2026). The candidate's account and a page summary of the task were available. The summary gave no example, no query grammar and no default rule. The hints were not visible, and the solution was empty.

## Problem

You get a map from a unique name to a JSON object called its config metadata. Think of it as the configuration of a product. You also get queries, and each query is a JSON object that describes a filter. Return every name whose config satisfies the query.

A config can hold these kinds of fields:

- a scalar, such as `"tier": "basic"`
- an array, such as `"devices": ["phone", "tv"]`
- a nested object whose own fields are scalars, arrays or more objects

Two names can have different fields. When a config leaves a field out, treat the field as present with its default value.

Many queries run against the same configs. Do some work once, before the first query, so that a query does not have to read every config.

Write these functions:

- `build_index(metadata_map, defaults=None)` prepares the configs and returns an object with the methods below.
- `execute(query)` returns the matching names.
- `execute_with_configs(query)` returns the matching names together with their configs, in case the interviewer wants both.

Explain how you treat arrays, nested objects and defaults. Explain how you combine several conditions. State your own scale assumptions, and give the time and space cost.

### Query language

The source leaves the grammar open, so this grammar is mine. A query has the same shape as a config, with conditions in place of values.

| Condition on a field | Meaning |
|---|---|
| a scalar | The field equals it, or the field is an array that contains it. |
| `{"$in": [..]}` | The field matches at least one of the listed scalars. |
| `{"$all": [..]}` | The field matches every listed scalar. |
| `{"$gt": v}`, `$gte`, `$lt`, `$lte` | The field holds a value of the same type in that range. |
| `{"$exists": true}` or `false` | The field is present, or absent, after the defaults are applied. |
| `{"$elem": condition}` | The field is an array, and one single item satisfies the whole condition. |
| `{"inner": condition}` | The condition applies to the nested field `inner`. |

All keys in one object are joined with AND. `{"$and": [..]}`, `{"$or": [..]}` and `{"$not": ..}` work at every level. The empty query `{}` matches every name.

## Examples

The source shows no example. The data, the queries and the results below are mine, under the rules in Assumptions.

```json
{
  "basic":     {"tier": "basic", "price": 8, "devices": ["phone"],
                "playback": {"quality": "sd", "ads": true}},
  "standard":  {"tier": "standard", "price": 15, "devices": ["phone", "tv"],
                "playback": {"audio": ["stereo"]}},
  "premium":   {"tier": "premium", "price": 23, "devices": ["phone", "tv", "laptop"],
                "playback": {"quality": "uhd", "audio": ["stereo", "spatial"]},
                "regions": [{"code": "US", "streams": 4}, {"code": "BR", "streams": 2}]},
  "game_pack": {"tier": "addon", "devices": ["phone"], "playback": null,
                "regions": [{"code": "US", "streams": 2}]},
  "trial":     {"tier": "basic"}
}
```

The defaults are `{"price": 0, "playback": {"quality": "hd", "ads": false}}`.

| Query | Result | Reason |
|---|---|---|
| `{"tier": "basic"}` | `basic, trial` | This is a plain match. |
| `{"devices": "tv"}` | `premium, standard` | The arrays contain `tv`. |
| `{"playback": {"quality": "hd"}}` | `standard, trial` | Both names use the default. The null of `game_pack` blocks it. |
| `{"playback": {"ads": false}}` | `premium, standard, trial` | Each one leaves `ads` out. |
| `{"price": {"$lt": 10}}` | `basic, game_pack, trial` | Two of them have the default price 0. |
| `{"tier": "basic", "price": {"$gt": 0}}` | `basic` | Both conditions must hold. |
| `{"$or": [{"playback": {"quality": "uhd"}}, {"price": 0}]}` | `game_pack, premium, trial` | One condition is enough. |
| `{"playback": {"$not": {"ads": true}}}` | `game_pack, premium, standard, trial` | A name without the field also passes `$not`. |
| `{"devices": {"$exists": false}}` | `trial` | The defaults have no `devices`. |
| `{"playback": {"audio": {"$all": ["stereo", "spatial"]}}}` | `premium` | The array holds both values. |
| `{"tier": {"$in": ["addon", "premium"]}}` | `game_pack, premium` | Either value is fine. |
| `{"regions": {"code": "US", "streams": 2}}` | `game_pack, premium` | In `premium`, two different items meet the two conditions. |
| `{"regions": {"$elem": {"code": "US", "streams": 2}}}` | `game_pack` | One item must meet both conditions. |
| `{"regions": {"$elem": {"$not": {"code": "US"}}}}` | `premium` | Its `BR` item is not `US`. |
| `{"price": true}` | none | A boolean never equals a number. |
| `{}` | all five names | There is no condition. |

## Constraints

The source asks the candidate to state the scale. I use these numbers:

- There are up to $10^5$ names.
- A config has about 50 fields and is usually at most 5 levels deep.
- A config or a query may be nested at most 100 levels deep. Deeper input raises `ValueError`.
- There are far more queries than config changes, and everything fits in memory.

## Variants

1. **Return the configs too (named in the source):** `execute_with_configs(query)` returns a map from each matching name to its config.
2. **OR conditions (named in the source as optional):** The base grammar includes `$or`.
3. **No preparation (the first idea in the report):** Write `execute_by_scan(metadata_map, query, defaults=None)`. It returns the same names as `execute`, straight from the configs.
4. **One item must satisfy everything (mine):** This is `$elem` in the grammar above.
5. **Changing configs (mine):** `put(name, config)` adds or replaces one config, and `remove(name)` deletes one. Neither may rebuild everything.
6. **In-memory SQL select (the candidate's comparison):** The candidate found the task close to a select over an in-memory table, but with much harder matching rules.

## Follow-ups

The source lists no separate follow-ups. The first item is what the interviewer reportedly did, and the others are what I would expect.

1. The candidate proposed a scan of all configs, and the interviewer was not satisfied. The interviewer then named an inverted index and asked for it. Later, the candidate had to list the mappings of one complex config one by one. Do that for `premium`.
2. How do you store the defaults without writing them for every name?
3. A query has one rare condition and one very common condition. How do you keep it fast?
4. How do you speed up range conditions on a field with many distinct values?
5. How do you let queries run while configs change?
6. The data no longer fits on one machine. What do you change?
7. You have 30 minutes left. What do you write first?

## Assumptions

1. **Input form:** The configs and the query are already parsed into `dict`, `list` and scalars. Raw text would go through `json.loads` first.
2. **Default rule:** `defaults` is one object in the shape of a config. A missing field takes its default. When both sides are objects, they merge field by field at every level. In every other case the config's own value replaces the whole default, and this includes null, a scalar and an array. Arrays are never joined.
3. **Reach of defaults:** Defaults do not apply to objects inside an array.
4. **No default:** A field that is missing from the config and from the defaults is absent. An absent field does not equal null.
5. **Empty object:** A config with `"playback": {}` still receives the default fields inside `playback`.
6. **Arrays:** An array adds no level to a path. A condition holds when some item satisfies it, and arrays inside arrays are opened too. Two conditions may be met by two different items, also for `{"$gte": 1, "$lt": 5}`. Use `$elem` to demand one item.
7. **Items for `$elem`:** An item is a direct member of the array. A field that is not an array never satisfies `$elem`.
8. **Types:** A string, a number, a boolean and null never equal each other. The numbers `1` and `1.0` are equal. Range operators compare numbers with numbers and strings with strings, in code point order. Other stored types do not match.
9. **Touching ranges:** `$gt` and `$lt` exclude the bound. `$gte` and `$lte` include it.
10. **Negation:** `$not` returns exactly the names that the inner condition does not return. Inside `$elem`, it does this per item.
11. **Order of results:** Names come back in sorted order, once each. No match gives an empty list.
12. **Returned configs:** `execute_with_configs` returns copies of the configs as they were given, without the defaults.
13. **Reserved keys:** A config key may not start with `$`. Every other string is a plain key, so `"a.b"` is one key and not a path.
14. **Bad queries:** These raise `ValueError`: an unknown operator, a bare list or an empty object as the condition of a field, an empty list for an operator, a range bound that is not a number or a string, and an operator that needs a field but has none.
15. **Bad data:** A name that is not a string, NaN, infinity and any value that JSON lacks raise `ValueError`. A failed `put` changes nothing. `remove` raises `KeyError` for an unknown name.
16. **Depth:** The outer object of a config is level 1, and each nested object or array adds one level. In a query, each nested condition adds one level, and a plain value counts as a condition.
17. **Copies:** Later changes to the input objects do not affect the answers.
