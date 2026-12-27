"""Candidate solution written by an assistant. Review it before you trust it."""

from collections import defaultdict


def _block(point, block_size):
    x, y = point
    return int(x / block_size), int(y / block_size)


def spatial_block_folds(points, block_size, folds, buffer):
    blocks = defaultdict(list)
    for i, point in enumerate(points):
        blocks[_block(point, block_size)].append(i)
    if len(blocks) < folds:
        raise ValueError("there are fewer non-empty blocks than folds")

    fold_of = [0] * len(points)
    load = [0] * folds
    for key, members in sorted(blocks.items(), key=lambda kv: (-len(kv[1]), kv[0])):
        fold = min(range(folds), key=load.__getitem__)
        load[fold] += len(members)
        for i in members:
            fold_of[i] = fold

    # Index the points in cells that are as wide as the buffer.
    width = max(buffer, 1)
    cells = defaultdict(list)
    for i, (x, y) in enumerate(points):
        cells[(x // width, y // width)].append(i)

    # Mark the folds that each point is too close to.
    near = [set() for _ in points]
    for i, (x, y) in enumerate(points):
        cx, cy = x // width, y // width
        for nx in (cx, cx + 1):
            for ny in (cy - 1, cy, cy + 1):
                for j in cells.get((nx, ny), ()):
                    px, py = points[j]
                    if (x - px) ** 2 + (y - py) ** 2 < buffer * buffer:
                        near[i].add(fold_of[j])

    result = []
    for fold in range(folds):
        test = [i for i in range(len(points)) if fold_of[i] == fold]
        train = [
            i
            for i in range(len(points))
            if fold_of[i] != fold and fold not in near[i]
        ]
        result.append((train, test))
    return result
