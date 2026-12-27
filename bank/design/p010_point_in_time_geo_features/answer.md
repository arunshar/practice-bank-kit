# Answer: point-in-time-correct geospatial feature store

## Assumptions

These numbers are assumptions for the exercise. I would confirm them with the team first.

- The city is divided into 100,000 map cells, and most features are stored per cell.
- There are 50 features. Ten of them change every 5 minutes, and forty change once per day.
- One stored value takes about 50 bytes with its keys and times.
- Live traffic reaches 2,000 requests per second. Each request reads 20 features for one cell.
- A large training request has 10 million label rows.

## Estimates

**Fast features:** 100,000 cells * 10 features * 288 updates per day = 288 million values per day. At 50 bytes this is 14.4 GB per day and about 5.3 TB per year.

**Slow features:** 100,000 cells * 40 features = 4 million values per day. This is 0.2 GB per day and 73 GB per year.

**Writing only changes:** Many fast values do not change between updates, such as rainfall on a dry day. If 80% of the updates repeat the old value, storing only changes reduces the fast data to about 2.9 GB per day. The 80% is a guess that I would measure. A regular "still alive" record is needed, so that an unchanged value can be told apart from a broken source.

**Live store:** It keeps only the latest value. 100,000 cells * 50 features * 50 bytes = 250 MB, which fits in memory on one machine. Copies serve availability.

**Live load:** 2,000 requests per second * 20 features = 40,000 values per second. If all features of one cell are stored under one key, this is only 2,000 reads per second.

The history is large and the live data is small. I would therefore use two stores that are filled from one definition.

## Data model

Each value has two times.

- **Event time** is the end of the period that the value describes.
- **Available time** is the moment when the live system could first read the value.

```text
feature_value(
    feature_name, feature_version,
    cell_id, grid_version,
    event_time,
    available_time,
    value, source_run_id
)
```

The table only grows. A correction is a new row with the same event time and a later available time. The old row stays, because an old prediction could only see the old value.

The event time alone is not enough. The rainfall from 09:00 to 10:00 has the event time 10:00. If the source delivers it at 10:20, a prediction at 10:05 cannot use it. A join on event time would leak 20 minutes of the future.

## The point-in-time join

For a label row at cell `c` and prediction time `t`, take the rows with `available_time <= t`. Among these rows, choose the latest event time. If several rows share that event time, choose the latest available time. Then apply an age limit, and return "missing" when the value is too old.

**Worked example:** These are the stored rainfall rows of one cell.

| Row | Event time | Available time | Value (mm) | Note |
|---|---|---|---|---|
| A | 09:00 | 09:20 | 2.0 | first value |
| B | 10:00 | 10:20 | 5.0 | first value |
| C | 09:00 | 10:40 | 3.0 | correction of A |
| D | 10:00 | 12:00 | 7.0 | correction of B |

- A prediction at 10:05 may use only row A and gets 2.0.
- A prediction at 10:30 may use A and B. B has the later event time, so it gets 5.0.
- A prediction at 10:50 may use A, B and C. B still has the latest event time, so it gets 5.0.
- A prediction at 12:30 may use all four rows. B and D share the latest event time, and D became available later, so it gets 7.0.

A join on event time over a table that keeps only corrected values would return 7.0 for all four predictions. Three of them would then use a value that did not exist yet.

**Computing the join at scale:** Partition both tables by cell, and sort each part by time. Sweep forward in available time and keep the best row so far for each feature. The row with the larger pair `(event_time, available_time)` wins. Each label takes the best row at its own time. The cost is one sort and one linear pass.

One request reads at most the history of the requested features. For 10 features and 30 days of fast data, that is 100,000 * 10 * 288 * 30 = 8.64 billion rows before any change filter. At 50 bytes this is 432 GB. I would therefore partition the files by feature and day, store them by column, and read only the cells that have labels.

**Label time:** The prediction time is the moment when the model would have run. It is not the moment when the label became known. For ambulance travel time, the prediction time is the dispatch time. The arrival time is part of the label.

## Places, cells and changing borders

**Fixed cells:** Values are stored per cell of a fixed grid. An index function changes a coordinate into a cell id. The grid has a version, because a change of the grid changes the meaning of every id.

**Changing borders:** A district has a valid period from one date to another. The table `district_cell(district_id, cell_id, share, valid_from, valid_to, available_time)` stores the share of the area of each cell that lies in the district. The join uses the border that was valid and known at the prediction time.

Two different questions are possible, and the feature definition must name one of them.

- "The value for the district as it was drawn at that time" uses the old border. This matches what a live request saw.
- "The value for today's district over past years" uses the current border on old cell data. This gives a stable series for reports. For training, it is safe only if the border itself carries no information about the future.

**Moving totals to districts:** A count such as trips can be split by area share, if trips are spread evenly in the cell. A mean such as rainfall needs a weighted average. A median cannot be rebuilt from cell medians, so its definition must start from the raw events.

**Neighborhood features:** A feature such as "trips within 1 km" can be stored as a sum over nearby cells. The cell size then limits the accuracy. Cells of 100 meters give a smaller border error than cells of 500 meters, and a cell of 500 meters covers the area of 25 small ones. I would choose the size from the smallest radius that the models need.

## One definition for both paths

A feature definition contains the source, the calculation, the window length, the age limit, the owner and the version. The same definition creates the batch job for history and the streaming job for live values. If one engine cannot serve both, a shared set of test inputs must produce equal results in both.

The streaming job writes each result to the live store and to the history table. The available time of a history row is the time when the live store confirmed the write. This is better than a guess such as "event time plus 20 minutes".

## The live path

A request finds the cell id, reads one key from the live store, checks the age of each value and returns the values with their event times. I would set a target of 1 ms for the cell lookup, 5 ms for the store read and 2 ms for checks and packing. The total of 8 ms leaves 12 ms for network time and slow cases.

These parts are targets and must be measured. A 99th percentile cannot be found by adding the 99th percentiles of the parts, so I would measure it on the full path.

**Agreement check:** Log a sample of live requests with the returned values. Each day, run the point-in-time join for the same cells and times and compare the results. With a sample of 0.1% of 2,000 requests per second, this gives 2 requests per second, or 172,800 per day. With 20 features each, the check covers about 3.5 million values per day. Report the share of unequal values per feature. An exact match is the target for counts, and a small tolerance is allowed for float sums.

This check tests the whole promise. It finds wrong available times, different code in the two paths and lost writes.

## Trade-offs

- **Keep all versions or only the last one:** All versions cost more storage and make past predictions reproducible. I would keep them, because the main requirement depends on them. Old fast features can move to cheap storage.
- **Compute early or on request:** Early computation gives fast reads and uses storage for cells that nobody reads. On-request computation fits rare features. I would compute the common features early.
- **Fixed cells or exact shapes:** Cells make joins simple and fast. Exact shapes are more accurate at borders. I would use cells for features and keep raw events, so that a finer grid stays possible.
- **Missing value or old value:** A strict age limit returns more missing values. A loose limit returns values that no longer describe the place. I would set the limit per feature, and return the age so that a model can use it.

## Failure cases

- **A source stops:** Values grow old, and the age limit turns them into missing values. An alarm on the age per feature should fire before the limit is reached.
- **A backfill overwrites the history:** The table accepts only new rows, and a backfill has its own run id. A bad run can be excluded by its id.
- **The clock of a writer is wrong:** The available time comes from one trusted service, and the writer does not supply it.
- **The live write works and the history write fails:** Write to one durable log first, and fill both stores from it. The agreement check finds the cases that remain.
- **A wrong coordinate order:** Swapped latitude and longitude give valid but wrong cells. Check that each coordinate lies inside the city limits before computing its cell.

## Follow-up answers

**1. History for a new feature:** Compute old values from the stored raw events. Set the available time to the time at which the live job would have produced each value. Base it on the recorded arrival times of the raw events plus a measured processing delay. Mark these rows as simulated. If the arrival times of a source were never recorded, use a cautious delay such as the longest one seen, and state this limit next to the feature. Raw events that were later corrected need their old versions too. Without them, the history before today is only an approximation.

**2. An average of nearby labels:** This feature leaks in two ways. In time, a neighbor's label may not have been known yet, so its available time must be the time at which the label was known. In space, the average can include the label of the row itself or labels of test rows. Leave out the row's own label, and compute the feature inside each training fold when the test uses separate regions.

**3. An exact point:** Return the value of the cell that contains the point, along with the cell size. For smooth quantities such as temperature, a weighted mean of the nearest cells is an option. It must be a separate feature with its own definition, and training must use the same method. For a feature such as the distance to a hydrant, compute the exact value on request.

**4. Finding an existing leak:** Rebuild the training set with the correct join and compare the two sets by feature. Look for values whose available time is later than the prediction time. A second test shifts every feature by one extra delay period. A large drop in the score after a small shift suggests that a feature depends on very fresh or future values. A third test compares offline scores with scores on logged live values from the same days.

## Pitfalls

- A join on event time looks correct and still leaks late data.
- Overwriting corrected values removes the evidence that is needed to rebuild an old training set.
- Mixing time zones shifts features by hours. Store all times in UTC.
- Using today's borders for old rows can bring later knowledge into training.
