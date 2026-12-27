"""A uniform grid that counts moving objects in a rectangle."""


class FleetGrid:
    def __init__(self, cell_size):
        self.size = cell_size
        self.where = {}  # scooter -> (t, x, y)
        self.cells = {}  # (i, j) -> set of scooters, never empty

    def _cell(self, x, y):
        return x // self.size, y // self.size

    def _leave(self, scooter, x, y):
        key = self._cell(x, y)
        members = self.cells[key]
        members.discard(scooter)
        if not members:
            del self.cells[key]

    def report(self, scooter, t, x, y):
        """Store a position and return True, or return False for an old report."""
        old = self.where.get(scooter)
        if old is not None:
            if t <= old[0]:
                return False
            if self._cell(old[1], old[2]) != self._cell(x, y):
                self._leave(scooter, old[1], old[2])
        self.where[scooter] = (t, x, y)
        self.cells.setdefault(self._cell(x, y), set()).add(scooter)
        return True

    def remove(self, scooter):
        """Forget a scooter and return True if it was in the index."""
        old = self.where.pop(scooter, None)
        if old is None:
            return False
        self._leave(scooter, old[1], old[2])
        return True

    def occupied_cells(self):
        """Return the number of cells that hold at least one scooter."""
        return len(self.cells)

    def _touched_cells(self, x1, y1, x2, y2):
        """Yield (key, members) for each occupied cell that meets the rectangle."""
        i1, j1 = self._cell(x1, y1)
        i2, j2 = self._cell(x2, y2)
        if (i2 - i1 + 1) * (j2 - j1 + 1) <= len(self.cells):
            for i in range(i1, i2 + 1):
                for j in range(j1, j2 + 1):
                    members = self.cells.get((i, j))
                    if members:
                        yield (i, j), members
        else:
            for (i, j), members in self.cells.items():
                if i1 <= i <= i2 and j1 <= j <= j2:
                    yield (i, j), members

    def count(self, x1, y1, x2, y2):
        """Return the number of scooters in the closed rectangle."""
        if x1 > x2 or y1 > y2:
            return 0
        total = 0
        size = self.size
        for (i, j), members in self._touched_cells(x1, y1, x2, y2):
            left, bottom = i * size, j * size
            right, top = left + size - 1, bottom + size - 1
            if x1 <= left and right <= x2 and y1 <= bottom and top <= y2:
                total += len(members)
                continue
            for scooter in members:
                _, x, y = self.where[scooter]
                if x1 <= x <= x2 and y1 <= y <= y2:
                    total += 1
        return total
