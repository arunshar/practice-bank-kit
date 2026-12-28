# n001 solution: apply JSON pipelines to a folder of images

**Clarifying questions:**

- Does every image go with every JSON file? The statement says yes.
- Which library do the expected files come from, and must I match them exactly or within a tolerance?
- Is the blur Gaussian or a box? Does `rotate` keep the canvas size or grow it? Which way is a positive angle?
- How does `scale` round, and which resampling filter does it use?
- How many cores and how much memory does the test machine have? How large is one decoded image?
- Should one bad file stop the run, or should I report it and go on?

**Brute force:** Loop over all pairs, decode the image, run the steps and save. This is `process_images_sequential`, and it is the right first version because it passes part 1. With $I$ images, $J$ pipelines, at most $K$ steps and at most $P$ pixels per image at any step, it takes $O(IJ(K + 1)P)$ time. It decodes each image $J$ times and uses one core.

**Optimal approach:** The pairs do not depend on each other, so the work can run on all cores. Three choices matter.

1. **Processes:** The steps use the CPU, and pure Python code holds the global interpreter lock (GIL). A process pool gives each worker its own interpreter.
2. **One task per image:** A worker gets one image path and all its pipelines. It decodes the image once and writes all the outputs. The task holds paths and short tuples, so sending it is cheap. Sending decoded images between processes would copy every pixel.
3. **Shared leading steps:** Pipelines that start the same way have the same intermediate image. `run_pipelines` groups the pipelines by their next step, runs that step once and splits the group again. This is a depth-first walk over a prefix tree, and the groups stand in for the tree nodes.

When there are fewer images than workers, one task per image would leave cores idle. The planner then sorts the pipelines so that similar ones are neighbors, and it cuts them into a few tasks per image. That repeats a decode and perhaps some shared steps, and it puts more cores to work. A core can still be idle, because 1 image with 6 pipelines and 4 workers gives only 3 tasks.

The parent calls `get_output_path` for every pair before it starts the pool. The callable may be a lambda, and a lambda cannot be pickled.

**Why it is optimal:** Treat each step as a black box whose result comes only from running it on the result before it. Then every distinct non-empty run of leading steps needs at least one call. `run_pipelines` makes exactly one call for each, so within one task no method makes fewer. The claim ends where algebra starts. For example, two equal flips in a row cancel, and a smarter program could drop them.

For the pool, let $T$ be the total work, $L$ the longest task and $W$ the number of equal cores. No schedule can finish before $\max(T/W, L)$. Handing the next task to the next free worker finishes within $T/W + L$, so the result is at most twice the best time. This ignores startup and memory limits.

**Complexity:** Let $U$ be the number of distinct leading runs in the $J$ pipelines.

- **Time:** The total work is $O(I(1 + U + J)P)$ for one decode, $U$ steps and $J$ saves per image. $U$ is at most $JK$. When an image is split into several tasks, each task decodes it again and may repeat shared steps, so the total work is somewhat higher. The elapsed time is about the total work divided by the number of busy cores, as long as no single task dominates.
- **Memory:** Each worker holds its source image, the input and output of the current step, and the images that wait for another branch. With $m$ pipelines in a task, at most $\lfloor \log_2 m \rfloor$ images wait. Follow-up 2 explains the bound.

**Variants:**

1. **Threads:** `process_images_threaded` changes only the pool class. It gives little in pure Python on a standard build, because of the GIL. It can match processes with Pillow, as the timings below show.
2. **Named library:** `pillow_solution.py` holds the real version. The calls are `convert("L")`, `transpose(...)`, `resize((w, h))`, `filter(ImageFilter.GaussianBlur(r))` and `rotate(angle)`. It needs `pip install pillow`, and `check_pillow_solution.py` tests it.
3. **Dirty set:** `process_dirty_images` treats failures as data. A bad JSON file fails for all images, and a damaged image fails for all pipelines. When one step fails inside a shared group, the worker runs the unfinished pipelines one by one, so good pipelines still get their files. I would read the real folder first, because the special cases were not disclosed. Other likely cases are an alpha channel that JPEG cannot store, a rotation tag in the photo's metadata, and a wrong file extension.

I timed the Pillow version on a 14-core Mac with 28 JPEG images of 3000 by 2250 pixels and 4 pipelines. Three of the pipelines share two leading steps. The table shows two runs of `python3 check_pillow_solution.py --benchmark`.

| Mode | Run 1 | Run 2 |
|---|---|---|
| Sequential, no sharing | 11.52 s | 10.31 s |
| Sequential, shared steps | 6.28 s | 6.34 s |
| Threads, no sharing | 1.72 s | 1.93 s |
| Processes, no sharing | 2.02 s | 2.03 s |
| Processes, shared steps | 1.53 s | 1.68 s |

All five modes decode each image once, so the table does not show the gain from that change. Threads were as fast as processes in this test. The lesson is to measure before you defend a choice.

**Follow-ups:**

1. **Reuse of shared steps:** The code is `run_pipelines`. In the test example, six pipelines hold 13 steps, but only 5 calls run. The key must include the parameters, so `blur` with radius 1 and radius 2 stay apart. The same step after a different start is also a different image. I check every output against a separate run of its pipeline.
2. **Release of images:** Each pending entry holds a reference to the image that it needs. When the last entry is taken, the image has no other owner, and CPython frees it at once. The largest group runs last. An image waits only while a smaller or equal group from the same split runs, and that group has at most half of the pipelines. The number of pipelines can halve at most $\log_2 m$ times, so at most $\lfloor \log_2 m \rfloor$ images wait. The opposite order can keep about $m$ images alive, and a test with 64 pipelines checks this.
3. **Threads or processes:** Processes avoid the GIL for any code, and a crash in native code does not end the parent. They cost startup time, more memory and pickling. Threads share memory and start fast, but they help only while the C code has released the GIL. I would pick processes as the safe default, then time both, since the change is one class name. `asyncio.to_thread` also uses threads, so it has the same limit. One candidate saw only 90 s to 70 s with it.
4. **Worker count:** Use the smallest of the core count, the task count, and free memory divided by the peak memory of one worker. That is `choose_workers`. A decoded RGB image of 12,000 by 9,000 pixels takes 324 MB as raw bytes in the practice library. Pillow uses 4 bytes for each RGB pixel, so the same image takes about 432 MB there. A worker with four such images then needs about 1.7 GB, so 8 GB of free memory allows 4 workers even on 14 cores. I would then time a few counts near that number.
5. **Shared decoded images:** The first answer is to avoid the need, because one task per image keeps the pixels in one worker. If many workers must read one huge image, I put its raw pixels in `multiprocessing.shared_memory` and send only the name, the size and the mode. The workers treat it as read-only, and the parent unlinks it at the end. With threads, all workers can read the same loaded image. Pillow decodes lazily, so I call `load()` before I share it.
6. **Throughput:** Outputs per second are about (cores × efficiency) / (CPU seconds per output). In my test, 112 outputs took about 10.9 s on one core, which is about 0.097 s each. Fourteen perfect cores would give about 144 outputs per second. I measured about 55 per second with processes and no sharing, so the efficiency was about 38%. I did not profile the gap. I would check memory bandwidth, slower efficiency cores, pool startup and uneven tasks. For a service, I would also compare this number with disk and network throughput, because the smallest one sets the limit.
7. **Several machines:** Put the images in shared object storage and send one message per image to a queue. Workers pull messages, so a fast machine takes more. Delivery can repeat, so each output path must depend only on the pair and the pipeline version. A worker writes to a temporary name and renames it when it is complete. Failed messages retry a few times and then go to a separate queue. Workers scale with the queue length.
8. **Image too large for memory:** Read and write in strips or tiles. Grayscale and horizontal flips need one row at a time. A blur needs $r$ extra rows on each side of a strip. Scaling needs only the source rows near each output row. A vertical flip needs the strips in reverse order, so the file format must allow random access. Rotation needs tiles, because one output row crosses many input rows. Plain JPEG does not offer easy random access, so I would convert it to a tiled format first or use a library such as libvips.
9. **Java:** The design carries over. Java threads run in parallel without a GIL, so a fixed thread pool over images works, with `ImageIO` for files. Reports about the process say that a language other than Python needs agreement from the recruiter, so ask before the round.

**Pitfalls:**

- Library calls return a new image. A call without `image = ...` does nothing.
- `resize` needs integer sizes, and a small factor can give 0. Use `max(1, int(...))`.
- Read `future.result()` for every task. A failed worker is silent without it.
- A process pool needs a top-level worker function, and the script needs an `if __name__ == "__main__":` guard when workers are spawned.
- A preview can stretch a resized image to the same width. Print `image.size` to check a resize. One candidate lost at least five minutes on this.
- The JSON uses two names for each flip. Map both to one name, or the shared steps will not match.
- `True` is an integer in Python, and `json.loads` accepts `NaN`. Check both.
- Saving JPEG files loses detail, so saving an intermediate image as JPEG and reading it back changes the result.
- Stop the parallel work early enough to run the shared-step version. One candidate wrote it and had no time to test it.
- The talk about threads and processes can take a long time. One onsite ended after part 2 worked, and part 3 was never opened.

**Practice targets from the source:** Write the sequential version in under 10 minutes. Write the reuse of shared steps in 20 minutes, and check it with different parameters and a repeated pipeline. Then spend 10 minutes on comparing separate runs with grouped runs, for both time and peak memory. The table above covers time only.

**A note on the tests:** They use real process pools with the `fork` start method, so the workers run the file under test. A sandbox that blocks semaphores makes them fail with `PermissionError`. I also ran `process_images` once by hand with the default `spawn` method on macOS, and it worked.

**How to say it in the interview:**

1. "I will first write a plain loop that is easy to check. Let me confirm the blur type, the rotation canvas and the rounding."
2. "Each step returns a new image, so I keep the result every time. I will print a few sizes to check the resize."
3. "The small set passes. The pairs are independent and the work uses the CPU, so I will use a process pool."
4. "I send one task per image with paths only. The worker decodes once and writes every output. Here is the time before and after."
5. "Some pipelines share their first steps. I group them by the next step, run it once, and run the largest group last so that few images stay in memory."
6. "I will compare each shared result with a separate run. Then I will pick the worker count from cores and memory, and confirm it with timings."
