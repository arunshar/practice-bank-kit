# u100: Group restaurant listings from delivery apps into real stores

**Metadata:** kind: coding | topic: graph traversal, topological order and union-find | roles: software engineer (from a linked report title) | level: not given | round: phone screen (from the same title) | reported month: Dec 2026 | mentions: 1 | difficulty: not tagged

**Source:** a reported Uber interview (Dec 2026). One question page was available, and it gave no hint and no solution.

## Problem

Uber Eats wants to compare the restaurants it offers with those on other delivery apps, such as DoorDash and Grubhub. Listings are collected from every app. One physical restaurant can show up several times. It can appear once per app, and sometimes twice on the same app. Its name and coordinates usually differ a little between listings.

Write `group_stores(stores, name_threshold, max_distance_m)`. Each group that it returns should stand for one real restaurant.

A listing is a dictionary with these keys:

| Key | Meaning |
| --- | --- |
| `id` | the listing id, a string |
| `source` | the app that the listing came from |
| `name` | the restaurant name on that app |
| `lat`, `lng` | the position in degrees |

Three helpers are provided, and you may use them.

| Helper | What it returns |
| --- | --- |
| `name_score(a, b)` | a similarity from 0 to 100: the Jaccard similarity of the two sets of lowercase words, with apostrophes removed |
| `haversine_meters(lat1, lng1, lat2, lng2)` | the great-circle distance in metres |
| `is_same_store(s1, s2, name_threshold, max_distance_m)` | `True` when `name_score > name_threshold` and the distance is `<= max_distance_m` |

Matching carries over through other listings. If A matches B and B matches C, then A, B and C belong to one group, even when A does not match C.

The source ignores the order of the groups and of the ids inside a group. In this bank, each group is sorted and the list of groups is sorted.

## Examples

**Example 1 (from the source):** `name_threshold = 80` and `max_distance_m = 100`.

| id | source | name | lat | lng |
| --- | --- | --- | --- | --- |
| `ue_1` | `uber_eats` | `Joe's Pizza` | 37.7749 | -122.4194 |
| `dd_1` | `doordash` | `Joes Pizza` | 37.7749 | -122.419173 |
| `ue_2` | `uber_eats` | `Joe's Pizza` | 37.7749 | -122.39667 |

The result is `[["dd_1", "ue_1"], ["ue_2"]]`.

The other examples are mine.

**Example 2:** Three listings `a`, `b` and `c` are all named `Joe's Pizza` at latitude 37.7749. Their longitudes are -122.4194, -122.41849 and -122.41758. Each step is about 80 m. With `80` and `100`, the result is `[["a", "b", "c"]]`, although `a` and `c` are about 160 m apart.

**Example 3:** `Golden Dragon Noodle House` and `Golden Dragon Noodle House Express` sit at the same point. Their score is exactly 80. With `name_threshold = 80` they stay apart. With `79` they form one group.

**Example 4:** An empty list of listings gives `[]`.

## Constraints

- The page says that the scale is not specified. It suggests assuming up to $10^5$ listings, so this limit is not confirmed.
- Ids are unique (my assumption).
- $0 \le$ `name_threshold` $\le 100$ and `max_distance_m` $\ge 0$ (my assumption).
- $-90 \le$ `lat` $\le 90$ and $-180 \le$ `lng` $\le 180$.

## Variants

1. **Text input (from the source, as its local test format):** Write `solve_text(text)`. Line 1 is `name_threshold max_distance_m`. Line 2 is `n`. Then `n` lines follow in the form `id|source|name|lat|lng`. The output has one group per line. The ids in a line are sorted and joined by spaces, and the lines are sorted. The output is empty when `n = 0`.

   Input of Example 1:

   ```text
   80 100
   3
   ue_1|uber_eats|Joe's Pizza|37.7749|-122.4194
   dd_1|doordash|Joes Pizza|37.7749|-122.419173
   ue_2|uber_eats|Joe's Pizza|37.7749|-122.39667
   ```

   Output:

   ```text
   dd_1 ue_1
   ue_2
   ```

2. **Listings arrive one at a time (mine):** Write the class `StoreIndex(name_threshold, max_distance_m)` with the methods `add(store)` and `groups()`. The caller may ask for the groups after any addition.

## Follow-ups

The first one comes from the source, and the others are mine.

1. There are very many restaurants. How do you avoid comparing every pair of listings?
2. A long chain of small matches joins two restaurants that are clearly different. What do you change?
3. The listings do not fit on one machine. What do you do?
4. An app removes a listing or renames it. How do you update the groups?
5. Word overlap misses spelling mistakes and short forms. How would you match names better?
6. How do you choose the two thresholds, and how do you know that the groups are good?

## Assumptions

1. **Words:** A name is lowercased, and the straight and curly apostrophes are removed. A word is then a run of letters, digits or accent marks. Other punctuation separates words. Accented letters are normalized (NFC) first.
2. **Repeated words:** Words form a set, so `Pizza Pizza` and `pizza` score 100.
3. **Names with no words:** The score is 0, also when both names have none. Such a listing stays alone.
4. **Threshold tie:** A score equal to `name_threshold` is not a match.
5. **Distance tie:** A distance equal to `max_distance_m` is a match. With a limit of 0, only listings at the same point can match.
6. **Earth model:** The Earth is a sphere with a radius of 6,371,000 m. The page does not give a radius.
7. **Same app:** Two listings from one app can match. The `source` value does not affect matching.
8. **Bad input:** A repeated or empty id, a missing key, a name that is not a string, a coordinate or limit outside its range, or a value that is not a finite number raises `ValueError`. `True` and `False` are not numbers here. `source` is not checked.
9. **Text format:** Blank lines are ignored. Numbers are written with the ASCII digits, an optional minus sign and an optional decimal part. An id cannot hold spaces, and a name cannot hold `|`. A wrong line count or field count raises `ValueError`.
10. **Input:** The functions do not modify the listings.
