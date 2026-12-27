"""Small simulations behind the numbers in answer.md. Run: python3 dispatch_sim.py

Part 1 simulates the fixed-batch function: at most 100 strings per batch, 100 ms per batch, one batch
per GPU. Part 2 simulates eight GPUs shared by a one-GPU model and an eight-GPU model.
Times are in milliseconds. Network time is left out. Standard library only."""
import heapq
import random
from collections import deque

RUN, CAP = 100.0, 100


def arrivals(rate, seconds, rng):
    t, out = 0.0, []
    while True:
        t += rng.expovariate(rate / 1000)
        if t >= seconds * 1000:
            return out
        out.append(t)


def fixed_batch(rps, gpus, timeout, shards=1, seconds=60, seed=1):
    """Return (mean batch size, share of GPU time used, p50, p95) for wait plus run time.

    A batch closes when it holds 100 requests or its oldest request has waited `timeout`.
    It then takes the first free GPU. A batch that waits for a GPU keeps filling up to 100."""
    rng = random.Random(seed)
    queues = [deque() for _ in range(shards)]
    pending = [(t, rng.randrange(shards)) for t in arrivals(rps, seconds, rng)]
    free = [0.0] * gpus
    lat, batches, i, now = [], 0, 0, 0.0
    while i < len(pending) or any(queues):
        # The next batch to leave is the one whose close time comes first.
        best = None
        for s, q in enumerate(queues):
            if q:
                close = q[CAP - 1] if len(q) >= CAP else q[0] + timeout
                if best is None or close < best[0]:
                    best = (close, s)
        start = max(best[0], free[0], now) if best else float("inf")
        if i < len(pending) and pending[i][0] <= start:
            t, s = pending[i]
            queues[s].append(t)
            now, i = max(now, t), i + 1
            continue
        q = queues[best[1]]
        heapq.heapreplace(free, start + RUN)
        now = start
        batch = [q.popleft() for _ in range(min(CAP, len(q)))]
        lat += [start + RUN - t for t in batch]
        batches += 1
    lat.sort()
    span = seconds * 1000
    return (len(lat) / batches, batches * RUN / (gpus * span),
            lat[len(lat) // 2], lat[int(len(lat) * 0.95)])


def eight_gpus(policy, small_per_s, large_per_s, max_wait=200.0, seconds=300, seed=1):
    """Batches of both models take 100 ms. Return the wait before start for each model, and the GPU use.

    opportunistic: a large batch starts only if all eight GPUs are free at that moment.
    drain: once the oldest large batch has waited max_wait, no small batch starts until the large one
           has run. A large batch also starts at once if all eight GPUs are free and no small batch
           waits. One large batch runs per turn, then small batches go."""
    rng = random.Random(seed)
    ev = [(t, "S") for t in arrivals(small_per_s, seconds, rng)]
    ev += [(t, "L") for t in arrivals(large_per_s, seconds, rng)]
    ev.sort()
    small, large, ends = deque(), deque(), []      # ends holds (finish time, GPUs released)
    free, wait, busy, i, last_large = 8, {"S": [], "L": []}, 0.0, 0, False
    end = seconds * 1000
    now = 0.0
    while now < end:
        while ends and ends[0][0] <= now:
            free += heapq.heappop(ends)[1]
        while i < len(ev) and ev[i][0] <= now:
            (small if ev[i][1] == "S" else large).append(ev[i][0])
            i += 1
        chosen = False
        if policy == "drain" and large:
            due = now >= large[0] + max_wait or (free == 8 and not small)
            chosen = due and not (last_large and small)
        if policy == "opportunistic":
            while small and free:
                wait["S"].append(now - small.popleft())
                heapq.heappush(ends, (now + RUN, 1)); free -= 1; busy += RUN
        elif not chosen:
            while small and free:
                wait["S"].append(now - small.popleft())
                heapq.heappush(ends, (now + RUN, 1)); free -= 1; busy += RUN
                last_large = False
        if large and free == 8 and (chosen or policy == "opportunistic"):
            wait["L"].append(now - large.popleft())
            heapq.heappush(ends, (now + RUN, 8)); free = 0; busy += 8 * RUN
            last_large = True
        nxt = [end]
        if ends: nxt.append(ends[0][0])
        if i < len(ev): nxt.append(ev[i][0])
        if large and policy == "drain" and large[0] + max_wait > now: nxt.append(large[0] + max_wait)
        now = min(nxt)
    p = lambda v: sorted(v)[int(len(v) * 0.95)] if v else float("nan")
    return p(wait["S"]), p(wait["L"]), len(large), busy / (8 * end)


if __name__ == "__main__":
    print("fixed batch: rps gpus timeout shards -> fill, GPU use, p50, p95")
    for a in [(100, 1, 0), (100, 2, 0), (100, 2, 50), (100, 2, 150),
              (10_000, 10, 50), (10_000, 11, 50), (10_000, 14, 0), (10_000, 14, 50),
              (10_000, 14, 50, 4), (10_000, 14, 50, 20), (10_000, 45, 50, 20)]:
        fill, use, p50, p95 = fixed_batch(*a)
        print(f"{str(a):28s} {fill:6.1f} {use:6.2f} {p50:8.0f} {p95:8.0f}")
    print("eight GPUs: policy small/s large/s -> p95 wait small, p95 wait large, large left over, GPU use")
    for a in [("opportunistic", 20, 2), ("drain", 20, 2), ("opportunistic", 40, 2), ("drain", 40, 2),
              ("drain", 40, 3)]:
        s, l, left, use = eight_gpus(*a)
        print(f"{str(a):28s} {s:8.0f} {l:8.0f} {left:5d} {use:6.2f}")
