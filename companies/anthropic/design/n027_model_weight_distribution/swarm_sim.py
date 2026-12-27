"""Round-based check of the chunked swarm. It is a toy model, not a network test.

One round is the time to send one chunk at full link speed. In each round a host
uploads at most one chunk and downloads at most one chunk (full duplex). A sender
picks a neighbor that still needs something, and it sends the chunk that is rarest
among that neighbor's own neighbors. The source prefers chunks it has sent least.
The lower bound is M - 1 + ceil(log2(N + 1)) rounds.

Each set of chunks is one Python integer, where bit c stands for chunk c.
The file uses the standard library only. Run: python3 swarm_sim.py
"""
import math
import random


def add_to_planes(planes, bits):
    """Add one to the counter of every chunk in bits. planes[k] holds bit k of each counter."""
    k = 0
    while bits:
        if k == len(planes):
            planes.append(0)
        planes[k], bits = planes[k] ^ bits, planes[k] & bits
        k += 1


def rarest(want, planes):
    """Return the chunks in want that have the lowest count."""
    for plane in reversed(planes):
        low = want & ~plane
        if low:
            want = low
    return want


def pick(bits, chunks, rng):
    """Return one set bit near a random position. The choice is random but not exactly uniform."""
    start = rng.randrange(chunks)
    upper = bits >> start << start
    bits = upper or bits
    return bits & -bits


def run(hosts, chunks, degree=16, fail=0.0, seed=0):
    """Return the number of rounds until every live host holds every chunk."""
    rng = random.Random(seed)
    n = hosts + 1  # node 0 is the source
    links = [set() for _ in range(n)]
    for a in range(n):
        for b in rng.sample(range(n), min(degree // 2, n)):
            if a != b:
                links[a].add(b)
                links[b].add(a)
    for a in range(1, n):  # tiny clusters can leave a host alone, so tie it to the source
        if not links[a]:
            links[a].add(0)
            links[0].add(a)
    nbr = [sorted(s) for s in links]
    full = (1 << chunks) - 1
    have = [full] + [0] * hosts
    sent = []  # how often the source sent each chunk, as counter planes
    dead_at = [math.inf] * n
    for host in rng.sample(range(1, n), int(fail * hosts)):
        dead_at[host] = rng.randint(1, max(1, chunks - 1))
    t = 0
    while True:
        alive = [d > t for d in dead_at]
        if all(have[h] == full for h in range(n) if alive[h]):
            return t
        if t > 20 * (chunks + hosts):
            raise RuntimeError("the swarm stalled")
        t += 1
        start = have[:]  # a chunk that lands now can be forwarded next round
        busy = [not alive[h] or have[h] == full for h in range(n)]
        for u in [0] + rng.sample(range(1, n), hosts):
            if not alive[u]:
                continue
            for r in rng.sample(nbr[u], len(nbr[u])):
                if busy[r]:
                    continue
                want = start[u] & ~have[r]
                if not want:
                    continue
                if u == 0:
                    planes = sent
                else:
                    planes = []
                    for p in nbr[r]:
                        if alive[p]:
                            add_to_planes(planes, start[p])
                chunk = pick(rarest(want, planes), chunks, rng)
                if u == 0:
                    add_to_planes(sent, chunk)
                have[r] |= chunk
                busy[r] = True
                break


if __name__ == "__main__":
    for hosts, chunks, fail in [(100, 500, 0), (100, 500, 0.05), (100, 2000, 0), (100, 7813, 0),
                                (1000, 500, 0), (1000, 500, 0.05)]:
        bound = chunks - 1 + math.ceil(math.log2(hosts + 1))
        got = [run(hosts, chunks, fail=fail, seed=s) for s in range(3)]
        ratio = max(got) / bound
        print(f"N={hosts} M={chunks} fail={fail:.0%} bound={bound} rounds={got} worst/bound={ratio:.3f}",
              flush=True)
