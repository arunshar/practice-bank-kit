# h041: Median listing price per city

**Kind:** coding | **Topic:** arrays, hashing and prefix sums | **Roles:** Data Engineer | **Level:** senior (from a second report, because the page names no level) | **Round:** online assessment, Python part | **Reported month:** Sep 2026 | **Difficulty:** untagged | **Mentions:** 1

**Source:** a reported Airbnb interview (Sep 2026). The candidate gives one sentence: the housing prices came as lists and dictionaries, and the task was the median price of each city. The source then adds a full written problem with a line format and limits. Its hint and test panels were closed, so no examples were available.

## Problem

You have a list of home listings. Each record holds a city name and an integer listing price. Compute the median listing price of every city that appears.

Put the prices of one city in increasing order. When the count is odd, the median is the value in the middle. When the count is even, the median is the average of the two values in the middle.

**Input:** The first line holds an integer `n`. Each of the next `n` lines holds `city price`. A city name has no spaces.

**Output:** Print one line `city median` per city, with the cities in lexicographic order. Print the median as an integer when it is whole, and as a decimal otherwise.

The source's own code also uses the name `median_by_city`. The bank added `solve`:

- `median_by_city(records)` takes `(city, price)` pairs and returns sorted `(city, median)` pairs.
- `solve(text)` takes the whole input text and returns the output text.

## Examples

The source shows no examples. All of these are mine.

Example 1:

```
Input:
6
Paris 200
Austin 150
Paris 100
Austin 300
Paris 400
Oslo 90

Output:
Austin 225
Oslo 90
Paris 200
```

Example 2:

```
Input:
2
Lima 101
Lima 100

Output:
Lima 100.5
```

Example 3:

```
Input:
4
Rome 5
Rome 1000000000
Rome 5
Rome 5

Output:
Rome 5
```

## Constraints

- `1 <= n <= 200000`
- `1 <= price <= 10^9`
- The number of cities is at most `n`.

## Variants

1. **Other input shapes:** The candidate remembers lists and dictionaries, so the real input may not be lines of text. `median_from_rows(rows)` takes a list of dictionaries such as `{"city": "Oslo", "price": 90}`. `median_from_price_lists(prices_by_city)` takes one dictionary such as `{"Oslo": [90, 110]}`. Both return the same result as `median_by_city`. The two exact shapes are my guess.
2. **SQL:** The source's trend table tags this question with SQL and aggregation, but it shows no SQL statement. My version has a table `listings(city TEXT NOT NULL, price INTEGER NOT NULL)`. Write one query that returns each city with its median, sorted by city. `median_by_city_sql(connection)` runs it on an open `sqlite3` connection.

## Follow-ups

The source lists no follow-ups. These are mine.

1. Can you find the medians without fully sorting the prices of any city? Write `median_by_city_without_sorting_prices(records)`.
2. New listings keep arriving, and callers ask for the median of a city at any time. What do you change?
3. The data has billions of rows on many machines. How do you compute the medians?
4. Why would a data team report the median price and not the mean?

## Assumptions

- **City order:** Lexicographic order compares characters by code point and respects case, so `NYC` comes before `austin`. `Oslo` and `oslo` are two different cities.
- **Repeated prices:** Every record counts. Two listings with the same city and price are two values.
- **Decimal form:** A median is a whole price or half of the sum of two whole prices, so a median that is not whole ends in `.5`. It prints with exactly one decimal digit.
- **Return type:** The functions return an `int` for a whole median and a `float` otherwise.
- **Bad records:** A city that is empty or contains whitespace raises `ValueError`. So does a price that is not an `int` from 1 to `10^9`. A boolean is not a price.
- **Bad text:** `solve` raises `ValueError` when `n` is outside 1 to 200000, when the number of records differs from `n`, or when a line does not have two fields. Numbers use only the ASCII digits 0 to 9, with no sign. Blank lines at the end are ignored.
- **No records:** `median_by_city([])` returns an empty list, because no city appears.
- **City with no prices:** In the dictionary of lists, a city with an empty list raises `ValueError`, because it has no median.
- **SQL table:** Rows in `listings` already obey the limits above, so the query does not check them.
- **Input safety:** No function changes its input.
