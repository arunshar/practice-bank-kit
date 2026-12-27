# Solution to e007: Clickstream data investigation in a notebook

**Clarifying questions:**

- Is this the AI-assisted round, and may I start the warm-up with AI or by hand?
- Which column holds the time, and is it in UTC? Is it text, seconds or milliseconds?
- Does each row stand for one impression, so that the mean of `event_type` is the CTR?
- Do you know which column is damaged, or should I find it?
- Do you want bad days removed, repaired or only reported? Who uses the result?

**Brute force:** For the warm-up, compare each name with every other name and place it by hand, which takes $O(n^2)$ comparisons. For the main task, call `pd.read_json(path, lines=True)` on the whole file. That takes $O(N)$ time for $N$ rows, but it also keeps all $N$ rows and all columns in memory. The damaged column stops it, and each fix costs another read of several minutes.

**Optimal approach:** The key insight is that a daily check needs only a few running numbers per day. The rows themselves can be thrown away after they are counted.

1. **Sort:** use the key `(prefix, number)`. Tuples compare from left to right, which is exactly the rule in the question. The code stores the number as its length and its text without leading zeros. That gives the same order as `int`, and it also works past Python's default limit of 4300 digits for `int`.
2. **Read:** go through the file line by line and parse each line inside `try`. Drop the damaged column at once. When a line does not parse, read only the needed fields from the raw text, and accept them only when each one appears exactly once with a complete value.
3. **Count:** keep clicks, valid rows and invalid rows for each UTC day.
4. **Flag:** compare each day with the median of all days. The scale is the median absolute deviation (MAD), which is the median distance from the median. A very bad day pulls the mean and the standard deviation toward itself, but it moves the median only a little. The factor 1.4826 makes the MAD comparable to a standard deviation for normally distributed data.
5. **Chart:** draw the daily values with the flagged days marked.
6. **Repeat:** compute the missing share, mean, non-number share and distinct count for every column and day, and use the same rule.

**Why it is optimal:** Exact daily CTR needs every row. If an algorithm skips one row, an opponent can flip that row's `event_type` between 0 and 1, and the CTR of that day changes while the output stays the same. So $\Omega(N)$ time is needed, and one pass meets that bound. For the warm-up, names with one shared prefix and different numbers can come in any of $n!$ orders. A sort that only compares pairs of names therefore needs $\Omega(n \log n)$ comparisons, and Python's sort meets that bound.

**Complexity:** Let $L$ be the file size in bytes, $D$ the number of days and $C$ the number of columns.

| Step | Time | Extra memory |
|---|---|---|
| Sort $n$ names of length at most $k$ | $O(k\, n \log n)$ | $O(kn)$ |
| Read and daily CTR | $O(L + D \log D)$ | $O(D)$ plus one line |
| Column profile | $O(L)$ plus sorting of days, columns and object keys | $O(DC)$ summaries, each with at most 1000 distinct values |
| Flag days for one series | $O(D \log D)$ | $O(D)$ |

**Variants:**

- **Two separate problems:** `sort_topics` stands alone, and the CTR functions do not depend on it.
- **By hand:** the short version is `sorted(names, key=lambda s: (s.split("_")[0], int(s.split("_")[1])))`. Say that it assumes clean names.
- **No plotting library:** `line_chart_svg` returns SVG text. In a notebook, `IPython.display.SVG(data=text)` shows it.
- **In pandas:** this is the notebook version that the interviewer expects. It was not run for this bank, because pandas and matplotlib were not available in the build environment. Try it on a sample file before the onsite.

```python
import pandas as pd
import matplotlib.pyplot as plt

PATH, TIME, BAD = "clicks.jsonl", "timestamp", "blob"   # set these after looking at the file

# 1. Look at a few raw lines first. This works even when parsing fails.
with open(PATH, "rb") as f:
    for _ in range(3):
        print(next(f)[:500])

# 2. Read in chunks and drop the damaged column from each chunk.
def summarize(chunk):
    chunk = chunk.drop(columns=[BAD], errors="ignore")
    when = pd.to_datetime(chunk[TIME], utc=True, errors="coerce")  # add unit="s" for epoch seconds
    chunk = chunk.assign(day=when.dt.floor("D"))
    event = pd.to_numeric(chunk["event_type"], errors="coerce")
    event = event.where(event.isin([0, 1]))                 # other values become NaN
    return event.groupby(chunk["day"]).agg(["sum", "count"])  # count skips NaN

parts = [summarize(c) for c in pd.read_json(PATH, lines=True, chunksize=200_000)]
daily = pd.concat(parts).groupby(level=0).sum()             # add counts, never average the CTRs
daily["ctr"] = daily["sum"] / daily["count"]

# 3. Plot the CTR and the volume.
fig, (top, bottom) = plt.subplots(2, 1, sharex=True, figsize=(10, 6))
daily["ctr"].plot(ax=top, marker="o", title="CTR per day")
top.set_ylim(bottom=0)
daily["count"].plot(ax=bottom, marker="o", title="Rows per day")
plt.show()
```

`pd.read_json` parses a whole chunk before you can drop a column. If the damaged column breaks the parser itself, dropping it afterwards is too late. In that case, build the chunks from `read_events`, for example with `pd.DataFrame(itertools.islice(events, 200_000))` in a loop. `pd.read_json` has no `usecols` option. The pandas version is also less strict than `daily_ctr`, because it counts `"1"` and `true` as clicks. Compare the raw types first if that matters.

**The download:** start it at once in a terminal with `curl -L -C - --retry 5 -o data.tar "$ADDRESS"`. The option `-C -` continues a partial file when the server supports it. Write the loading code on a small hand-made file while the download runs. A cut archive raises an error in `extract_jsonl`, so you do not analyze half a file by accident. The function also looks for the end marker of the archive, because `tarfile` reports nothing when a file is cut between two members.

**Before the onsite:** install pandas and matplotlib. Then practice the whole path in a new notebook with an archive of several gigabytes, and time the download, the unpacking, the read and the plot. This also shows whether the laptop has enough disk space and memory. Practice three ways to handle a damaged column. You can drop it from each chunk, pass `dtype` for it, or parse each line with `json.loads` inside `try`.

**Follow-ups:**

1. **How would you handle the bad data?** I separate three cases. A line with a damaged column that I do not need is still a good row, so I drop the column and keep the row. A row with an invalid time or event value stays out of the ratio, and I report the count. A whole bad day is set aside with `without_days`, and I keep the raw file unchanged. I do not fill the bad day with an average, because that invents clicks. I would then ask the owner of the logging pipeline what happened that day, because a real product change can also lower the CTR. I report the results with and without the day.
2. **How do you see which day is wrong?** The chart shows one point far below the others, and the code marks it in red. The rule gives the same answer without a person looking. I also check the row count of the day. A normal count with few clicks suggests lost click events or wrong labels. A much higher count suggests duplicates or bot traffic. A day with few rows can be low by chance: the standard error of a CTR $p$ over $n$ rows is about $\sqrt{p(1-p)/n}$, so `min_events` can leave small days out.
3. **Do other columns have problems?** I run `profile_columns` and `suspicious_columns`, and then I chart each flagged column. The missing share finds columns that vanish. The mean finds changes of unit, such as seconds against milliseconds. The non-number share finds type changes, such as `"1"` in place of `1`. The distinct count finds a value that is stuck. If several columns fail on the same day, one cause is likely. I treat each hit as a reason to look, because many checks on many days produce some false alarms.

**Pitfalls:**

- **Rejected rows:** They can bias the result. In Example 2, the damaged row on 2 October holds that day's only click. If you reject it, 2 October also shows a CTR of 0, and a healthy day looks bad. Compare the CTR of recovered rows with that of parsed rows.
- **Samples:** A sample gives wrong daily numbers. If the file is sorted by time, the first 100,000 lines may cover one day only. Use a sample to test the code, say so aloud, and run on the full file before you conclude anything.
- **Chunk averages:** An average of chunk averages is wrong. Add clicks and rows across the chunks, and divide once at the end.
- **Recovered rows:** A recovered row has only the requested fields. The column profile counts its other columns as missing. Request every column that you want to profile.
- **Digit check:** `str.isdigit` accepts characters such as `²`. The code compares against the ten ASCII digits.
- **Booleans:** Python treats `True == 1` as true. The code does not accept `true` as a click, because a type change is itself a data problem.
- **Missing days:** They do not appear in a group-by. `missing_days` lists them.
- **Nested keys:** They can fool the recovery. `recover_fields` searches the raw text, so it cannot tell a top-level `event_type` from one inside a nested object. Check a few recovered lines by eye.
- **Quiet columns:** They give false alarms. If a column is never missing on most days, the median and the spread of its missing share are both zero. One missing value is then enough to flag a day, so look at the size of each hit.
- **Limits of the rule:** It can fail when half of the days or more are bad, because the median is then unreliable too. It also ignores the day of the week, so compare Mondays with Mondays when the traffic has a weekly pattern.
- **Chart axis:** An axis that starts near the data exaggerates small changes. The chart starts at zero.

**How to say it in the interview:**

1. "Let me confirm the format first. Is AI help fine from the start, including the warm-up?"
2. "For the sort, the key is the prefix and then the number as an integer. That puts `aaa_2` before `aaa_10`."
3. "I will start the download now. While it runs, I will write the loader and test it on a few lines."
4. "I read in chunks and keep only counts per day. I also count every line that I drop or repair, so we know how much data the result covers."
5. "Each row is an impression and `event_type` marks a click, so the daily mean is the CTR. I will plot it with the row count below it. This day falls far below the median."
6. "I will run the same check on every column. Then I would set the bad day aside, report the numbers with and without it, and ask the logging team for the cause."
