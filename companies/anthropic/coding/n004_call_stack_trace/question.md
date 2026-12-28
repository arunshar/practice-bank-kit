# n004: Rebuild call stacks from a trace, and events from sampled stacks

**Kind:** coding. **Topic:** stacks, queues and monotonic structures. **Roles:** SWE, MLE, Infra Eng. **Level:** not stated. **Round:** phone screen and onsite coding, 55 minutes (coding question 3). **Reported month:** Sep 2026 (last asked 17 Sep 2026). **Mentions:** 14 related discussions, marked as high frequency. **Difficulty:** medium.

**Source:** a reported Anthropic interview (Sep 2026). The page describes the tasks in full, but it shows no complete input and output pair for the base problem. It gives C++ signatures for the reverse direction and also tags the question for Python. The function names and the exact boundary rules below are choices made for this bank.

## Problem

A program writes one line each time a call begins or ends. A line is `enter X` or `exit X`, where `X` is a function name. An `exit` closes the latest call that is still open. The lines are in the order in which the events happened.

1. Write `stacks_after_events(lines)`. After each line, report the calls that are open, as a tuple with the outermost call first.
2. Write `merge_stacks(stacks)`. It joins neighboring stacks that are equal into one `(stack, count)` entry.
3. Write `compressed_trace(lines)`. It returns the result of step 1 in the form of step 2.

A second form of the log has timestamps, and each line is `id:start:ts` or `id:end:ts`. Two functions read it.

4. Write `stack_durations(logs)`. It returns `(stack, duration)` entries, and equal neighbors are joined.
5. Write `exclusive_times(logs)`. It returns a dictionary from each id to the total time during which that id was the innermost open call.

## Examples

The source gives the two sample pairs in examples 6 and 7 and says what happens to the streaks. All other examples are ours, and so are the exact outputs of examples 6 and 7. Examples 4 to 8 are in the Variants section, and examples 9 to 12 are in the Follow-ups section.

**Example 1:** `stacks_after_events`, with a function that calls itself.

| line | open calls |
|---|---|
| `enter main` | `("main",)` |
| `enter f` | `("main", "f")` |
| `exit f` | `("main",)` |
| `enter f` | `("main", "f")` |
| `enter f` | `("main", "f", "f")` |
| `exit f` | `("main", "f")` |

**Example 2:** `merge_stacks`.

```
input:  (main) (main,f) (main,f) () () (main)
output: ((main), 1) ((main,f), 2) ((), 2) ((main), 1)
```

**Example 3:** `stack_durations` and `exclusive_times`.

```
main:start:0
f:start:2
f:end:5
f:start:5
f:end:6
g:start:8
g:end:8
main:end:9
```

The durations are `((main), 2) ((main,f), 4) ((main), 3)`. The two calls of `f` touch at time 5, so no time passes between them. The call of `g` has length 0, so it gets no entry. The exclusive times are `main: 5`, `f: 4` and `g: 0`.

## Constraints

The source states none. We choose these.

- The log has up to 200,000 lines. The output of `stacks_after_events` holds up to 5,000,000 names in total.
- Calls may be nested 3,000 deep, which is more than Python's default recursion limit.
- Timestamps in the timed log are integers of at least 0, written with the digits 0 to 9.
- Samples in the variants hold up to 5,000,000 names in total.
- Broken input raises `ValueError`.

## Variants

1. **Warm-up bug fix:** Some onsite rounds first hand you a small tracer with a bug. An event never reaches the trace list, and you find it with print debugging. The warm-up and the main task together take about 50 minutes. The source shows no code, so this buggy class is ours. Find the bug and write the fixed `Tracer`.

   ```python
   class Tracer:
       def __init__(self):
           self.lines = []
           self._open = []

       def enter(self, name):
           self._open.append(name)
           self.lines.append(f"enter {name}")

       def exit(self):
           name = self._open.pop()
           if self._open:
               self.lines.append(f"exit {name}")
   ```

2. **Samples to events:** The input is now a list of `Sample(ts, stack)`, taken at fixed intervals. Each stack runs from the outermost frame to the innermost. Write `samples_to_events(samples)`, which returns `Event(kind, ts, name)` items with kind `"start"` or `"end"`. The source calls it `convertSamplesToEvents`.
   - A frame goes on only while its name, its depth and all frames outside it stay the same.
   - Frames that vanish give `end` events, innermost first. New frames then give `start` events, outermost first.
   - A frame that is alive in the last sample gets no `end` event.
   - The same name at two depths means two frames.

   **Example 4:** The samples are `1: main`, `2: main,a,b`, `3: main,a,c` and `4: main`. The events are `start 1 main`, `start 2 a`, `start 2 b`, `end 3 b`, `start 3 c`, `end 4 c` and `end 4 a`.

   **Example 5:** The samples are `1: f`, `2: f,f,f` and `3: f,f`. The events are `start 1 f`, `start 2 f`, `start 2 f` and `end 3 f`.

3. **Debounced events:** Write `samples_to_debounced_events(samples, n, stamp="first")`, which the source calls `convertSamplesToDebouncedEvents(samples, N)`. A frame is reported only if it holds the same position, with the same parents, in `n` samples in a row. One missing sample sets the count back to zero, and two separate runs do not add up. The start time may be the first or the nth sample of the run, if the choice is the same for all frames.

   **Example 6:** The samples are `1: a,b` and `2: a,b,c`. The streaks of `a` and `b` go on. With `n = 2` the events are `start 1 a` and `start 1 b`.

   **Example 7:** The samples are `1: a,b` and `2: c,b,a`. The streaks of `a` and `b` are reset, and the whole first stack closes before the new one opens. With `n = 2` there are no events. With `n = 1` the events are `start 1 a`, `start 1 b`, `end 2 b`, `end 2 a`, `start 2 c`, `start 2 b` and `start 2 a`.

   **Example 8:** The samples are `1: m,x`, `2: m,x`, `3: m`, `4: m,x` and `5: m,x`. With `n = 3` the only event is `start 1 m`. With `n = 2` the events are `start 1 m`, `start 1 x`, `end 3 x` and `start 4 x`.

4. **Discussion only:** Some rounds replace the third coding part with follow-up 2 below, and they expect no code.

## Follow-ups

1. Compare stacks from the leaf side, where the earlier parts compared them from the root side. Calls near the leaf should still group when their callers differ. How does the comparison change? In code, `matching_leaf_frames(old, new)` returns how many frames agree from the innermost one outward. `merge_by_leaf(stacks, k)` joins neighbors whose last `k` frames are equal.

   **Example 10:** The stacks are `m,a,f,g`, then `m,b,f,g`, then `m,g`, then `g` twice. With `k = 2` the result is `((f,g), 2) ((m,g), 1) ((g), 2)`.

2. The sampler keeps only the last `m` frames of each stack, and you do not know `m`. Join consecutive samples that could be the same full stack. List the corner cases that recursion brings. In code, `merge_visible_frames(visible)` returns the smallest number of `(longest visible part, count)` groups.

   **Example 11:** The visible parts are `f,g`, then `g`, then `a,f,g`, then `b,g`. The result is `((a,f,g), 3) ((b,g), 1)`.

3. A bonus part removes noise. Collapse up to N identical neighbors into one entry, and limit the entry by elapsed time as well as by the number of samples. In code, this is `collapse_samples(samples, max_count, max_elapsed)`, which returns `CollapsedRun(stack, first_ts, last_ts, count)` items.

   **Example 12:** Stack `a` is seen at times 0, 1, 2, 3 and 9, and stack `b` is seen at 10. With `max_count = 3` and `max_elapsed = 5`, the entries are `a 0 to 2 (3 samples)`, `a 3 to 3 (1)`, `a 9 to 9 (1)` and `b 10 to 10 (1)`.

4. Another bonus part asks about a captured part that is incomplete, because its last frame was still running. How do you handle it?
5. The samples arrive one at a time, and memory must not grow with the history. What state do you need, including for the n-sample rule? In code, these are `stream_events(samples)` and `stream_debounced_events(samples, n, stamp="first")`.
6. Only the last N samples are visible. Which events can you still recover? This limits the samples over time, while follow-up 2 limits the frames in one sample. In code, `events_in_window(window)` returns the frames whose start is unknown and the events after the first sample.

   **Example 9:** The window is `7: main,a` and `8: main,b`. The result is the unknown part `(main, a)` and the events `end 8 a` and `start 8 b`.

7. Give two different program runs that produce the same samples.

## Assumptions

- **Broken traces:** An `exit` with no open call, or one that names a function other than the latest open call, raises `ValueError`. Calls may stay open at the end, because the trace may stop while the program runs.
- **Line format:** The only words are `enter` and `exit`, in lower case, followed by one space. The name is the rest of the line. It may contain spaces inside, as in `operator new`, but not at either end.
- **Count or duration:** The source says "duration / count". A log without timestamps gives counts, and a log with timestamps gives durations.
- **Empty stack:** The state with no open call is reported as `()`, also in the durations between two outermost calls. Time before the first line and after the last line is not reported.
- **Ties in the timed log:** Two lines may share a timestamp, and their order in the log decides. An `end` at `t` is a point in time, so a call from 2 to 5 lasts 3. A state that lasts 0 gets no duration entry, and its equal neighbors are then joined. A timestamp smaller than the one before it raises `ValueError`.
- **Ids in the timed log:** The last two colons split the fields, so `net::send:start:4` is valid. Each id in the log appears in the exclusive times, even with 0.
- **Sample times:** They are finite numbers and strictly increase. Equal times raise `ValueError`. The code does not check that the intervals are equal.
- **Event times:** A start carries the time of the first sample that shows the frame. An end carries the time of the first sample that no longer shows it. These are times of observation, and the real change happened earlier.
- **First sample and empty stack:** The first sample gives a start for each of its frames. A sample with no frames closes everything.
- **Debounced start time:** We use the first sample of the run, and `stamp="nth"` gives the other choice. A run of exactly `n` samples is long enough. An end is reported at the first missing sample and is not debounced.
- **Meaning of `n` and `k`:** Both are integers of at least 1. Other values, including booleans, raise `ValueError`.
- **Leaf grouping:** A stack with fewer than `k` frames is compared as a whole, so `(g)` and `(f, g)` differ for `k = 2`.
- **Visible parts:** The number of visible frames may differ from sample to sample. All samples in one group must fit one full stack together. An empty capture means that nothing was running, so it fits only another empty capture. If `m` is one fixed number, use `merge_stacks`, and solution.md explains why.
- **Collapsed runs:** N is the most samples that one entry may hold. Elapsed time runs from the first sample of the entry, and a sample at exactly `max_elapsed` still belongs to it. N must be an integer of at least 1, and `max_elapsed` must be a finite number of at least 0. Other values raise `ValueError`, so pass a very large number when you want no time limit.
- **Frame names:** A name is a non-empty string, and a stack is a list or a tuple. A plain string as a stack raises `ValueError`.
