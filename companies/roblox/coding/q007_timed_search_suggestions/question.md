# q007: Search suggestions from a timestamped query log

**Kind:** coding (topic heaps, top-k, intervals and sweep line). **Roles:** SWE. **Level:** experienced hire, with no grade given. **Round:** tagged as both a phone screen and onsite coding. **Reported month:** Oct 2026 (last asked 4 Nov 2026). **Mentions:** 1. **Difficulty:** medium. **Source:** a reported Roblox interview (Oct 2026).

## Problem

A search bar shows suggestions while a person types. You have a log of past searches and a list of suggestion requests.

The input has five parts:

- `search_queries` is a list of strings. Each one is a search that somebody made.
- `search_timestamps` is a list of integers. Entry `i` is the time of search `i`.
- `prefixes` is a list of strings. Each one is the text typed so far in one request.
- `prefix_timestamps` is a list of integers. Entry `j` is the time of request `j`.
- `result_count` is the largest number of suggestions for one request.

A past search is usable for request `j` when it meets both rules:

1. Its time is at or before `prefix_timestamps[j]`.
2. Its text starts with `prefixes[j]`. A search that equals the prefix also counts.

Group the usable searches by text, so each different text is one candidate. Put the candidates in this order:

1. The candidate with more usable searches comes first.
2. If the counts are equal, the candidate that was first searched earlier comes first.
3. If those times are also equal, alphabetical order decides.

Return one list per request, in the order of the requests. Each list holds the first `result_count` candidates, or all of them when there are fewer. A request with no candidate gets an empty list. The log may be in any time order, and so may the requests.

Write `autocomplete(search_queries, search_timestamps, prefixes, prefix_timestamps, result_count)`, which returns that list of lists.

## Examples

Example 1 comes from the source. Examples 2 to 4 are additions for this bank.

**Example 1 (source):**

```
search_queries    = ["apple", "app", "apple", "apply", "banana", "app", "app"]
search_timestamps = [1, 2, 3, 4, 5, 6, 7]
prefixes          = ["app", "app", "app", "b", "c"]
prefix_timestamps = [3, 6, 7, 5, 10]
result_count      = 2
answer            = [["apple","app"], ["apple","app"], ["app","apple"], ["banana"], []]
```

- At time 3, `apple` has two searches and `app` has one.
- At time 6, both have two searches. `apple` was first searched at time 1 and `app` at time 2, so `apple` leads. `apply` has one search and does not fit in two places.
- At time 7, `app` has three searches and takes the lead.
- At time 5, `banana` is the only match for `b`. Nothing starts with `c`.

**Example 2 (added, log out of time order):**

```
search_queries    = ["cat", "car", "car", "cat"]
search_timestamps = [9, 4, 8, 2]
prefixes          = ["ca", "ca", "ca"]
prefix_timestamps = [9, 8, 1]
result_count      = 5
answer            = [["cat","car"], ["car","cat"], []]
```

**Example 3 (added, full tie and empty prefix):**

```
search_queries    = ["bee", "ant"]
search_timestamps = [3, 3]
prefixes          = ["", ""]
prefix_timestamps = [3, 2]
result_count      = 1
answer            = [["ant"], []]
```

**Example 4 (added):** With the log of example 1 and `result_count = 0`, every request gets an empty list.

## Constraints

The interview report gave no numeric limits. A practice version of the source assumed these limits:

- There are 0 to 2000 searches and 0 to 2000 requests.
- `search_queries` and `search_timestamps` have equal length. `prefixes` and `prefix_timestamps` also have equal length.
- Each query has 1 to 100 characters, and each prefix has 0 to 100 characters. All are lowercase English letters.
- Timestamps are integers from 0 to $10^9$, and they may repeat.
- `0 <= result_count <= 2000`

## Variants

**1. Batch version (source):** There are no request times and no result limit. For each prefix, return every different matching query from the whole log, in the same three-level order. The source advises asking whether the interviewer wants all matches or only the best `k`.

Write `autocomplete_batch(queries, timestamps, prefixes, k=None)`. With `k=None` it returns all matches. The `k` argument is an addition for this bank.

The source gives these three examples:

```
queries    = ["roblox studio","roblox","roadblocks","roblox studio","roblox game","roblox"]
timestamps = [5,1,7,3,4,2]
prefixes   = ["rob","robl","road","x"]
answer     = [["roblox","roblox studio","roblox game"],
              ["roblox","roblox studio","roblox game"], ["roadblocks"], []]

queries = ["alpha","alpine","alpha","alpine"], timestamps = [10,3,2,8], prefixes = ["al"]
answer  = [["alpha","alpine"]]

queries = ["aba","abb","aba","abb"], timestamps = [1,1,5,7], prefixes = ["ab"]
answer  = [["aba","abb"]]
```

The source page cuts off the answer of the first example inside its third list. The last two lists, `["roadblocks"]` and `[]`, follow from the rules.

The source limits for this version are 0 to $10^5$ queries, 1 to $10^4$ prefixes, 1 to 100 characters per query, 0 to 100 characters per prefix, and timestamps from 0 to $10^9$. Queries hold printable ASCII characters, so spaces are allowed. A prefix is empty or printable ASCII.

**2. JSON text (source practice version):** The input is one JSON object with the fields `searchQueries`, `searchTimestamps`, `prefixes`, `prefixTimestamps` and `resultCount`. The output is a JSON array of string arrays. Example 1 gives `[["apple","app"],["apple","app"],["app","apple"],["banana"],[]]`. Write `solve(text)`, which returns the output text.

## Follow-ups

The candidate ran out of time on a follow-up to one of the two coding questions in that session. The report does not say which question it was or what it asked. The follow-ups below are additions for practice.

1. **Live log:** Searches and requests now arrive one at a time. Write the class `SearchSuggester(result_count)` with the methods `record(query, timestamp)` and `suggest(prefix)`. `suggest` uses every search recorded so far.
2. **Recent searches only:** Only searches from the last `W` seconds should count. What breaks in your solution, and what do you change?
3. **Requests about any past time:** The log is fixed, but requests with any time arrive one by one and need an answer at once. What do you store?
4. **Large `result_count`:** What does your solution cost when `result_count` is as large as the number of different queries?
5. **Scale:** The product has millions of searches per minute and must answer in a few milliseconds. What changes?
6. **Testing:** The interviewer says that one hidden test fails. What do you check first?

## Assumptions

- **Source detail:** The full statement and example 1 were visible in two places, and they agree. The hint, the test cases and one approach panel were collapsed.
- **Time rule:** The time limit is inclusive, so a search at exactly the request time counts.
- **First search time:** It is the smallest time among all searches of that text, and the log order does not matter. Any text that is usable at the request time was first searched at or before that time. So the smallest time over the whole log and the smallest usable time are the same for it.
- **Repeated records:** Two searches with the same text and the same time count as two searches.
- **Alphabetical order:** Strings are compared by character code, as Python compares them. A string comes before any longer string that starts with it. Upper and lower case differ, and spaces count as characters.
- **Other characters:** The code accepts any characters, so the lowercase rule is not checked.
- **Empty prefix:** It matches every query.
- **Result size:** `result_count = 0` or `k = 0` gives an empty list for every request. A negative or non-integer value raises `ValueError`.
- **Bad input:** Lists of different lengths, an empty query, a negative timestamp or a timestamp that is not an integer raise `ValueError`. `True` and `False` do not count as integers. The upper size limits are not checked.
- **Bad text:** `solve` raises `ValueError` when the text is not valid JSON, when it is not an object, when a field is missing, or when a field has the wrong type. Extra fields are ignored. The output has no spaces after commas, and characters outside ASCII are written as JSON `\u` escapes.
- **Independent results:** Each returned list is a new list, so changing one does not change another or a later answer. The inputs are not changed.
- **Live log:** `record` accepts times in any order. A late record can move the first search time of a query to an earlier value.
