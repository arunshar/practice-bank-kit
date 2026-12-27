"""Spatial block cross-validation folds with an exclusion buffer."""

from collections import defaultdict


def _assign_folds(points, block_size, folds):
    """Return the fold number of every point."""
    blocks = defaultdict(list)
    for i, (x, y) in enumerate(points):
        blocks[(x // block_size, y // block_size)].append(i)
    if len(blocks) < folds:
        raise ValueError("there are fewer non-empty blocks than folds")

    fold_of = [0] * len(points)
    load = [0] * folds
    for key in sorted(blocks, key=lambda k: (-len(blocks[k]), k)):
        fold = load.index(min(load))
        load[fold] += len(blocks[key])
        for i in blocks[key]:
            fold_of[i] = fold
    return fold_of


def spatial_block_folds(points, block_size, folds, buffer):
    fold_of = _assign_folds(points, block_size, folds)

    # Cells as wide as the buffer: a close pair lies in touching cells.
    width = max(buffer, 1)
    cells = defaultdict(lambda: defaultdict(list))
    for i, (x, y) in enumerate(points):
        cells[(x // width, y // width)][fold_of[i]].append((x, y))

    limit = buffer * buffer
    train = [[] for _ in range(folds)]
    test = [[] for _ in range(folds)]
    for i, (x, y) in enumerate(points):
        own = fold_of[i]
        test[own].append(i)

        # Collect the folds that have a point within the buffer of point i.
        blocked = {own}
        cx, cy = x // width, y // width
        for nx in (cx - 1, cx, cx + 1):
            for ny in (cy - 1, cy, cy + 1):
                for fold, members in cells.get((nx, ny), {}).items():
                    if fold in blocked:
                        continue
                    if any(
                        (x - px) ** 2 + (y - py) ** 2 <= limit
                        for px, py in members
                    ):
                        blocked.add(fold)

        for fold in range(folds):
            if fold not in blocked:
                train[fold].append(i)

    return list(zip(train, test))
