"""For each record, scan backward through the earlier records for the same plate and add that fare, then compare every entry point."""
from __future__ import annotations

import random
import unittest

SEED = 20261211

PLATES = ("A", "a", "AB", "ab", "B", "123", "0", "-1", "P7")
MAX_FARE = 10**6
SEPS = (" ", "  ", "\t")
# The format puts the header, N table rows and M record lines on consecutive lines, so
# no blank line may appear before the header or between lines. Only the end may have one.
LINE_ENDS = ("\n", "\r\n", " \n")
FINAL_ENDS = ("", "\n", "\r\n", " \n", "\n\n")


def oracle_total(fare, records):
    """Charge each record the fare from the plate's latest earlier record, found by a backward scan."""
    total = 0
    for i, (plate, cp) in enumerate(records):
        for j in range(i - 1, -1, -1):
            if records[j][0] == plate:
                total += fare[records[j][1]][cp]
                break
    return total


def oracle_bills(fare, records):
    """List each plate's checkpoints in order and add the fare of every consecutive pair."""
    bills = {}
    for plate, _ in records:
        if plate in bills:
            continue
        route = [cp for p, cp in records if p == plate]
        bills[plate] = sum(fare[route[k - 1]][route[k]] for k in range(1, len(route)))
    return bills


def oracle_multiday(fare, records):
    """Reject a decreasing day, then charge each record from the same plate's latest record on the same day."""
    for k in range(1, len(records)):
        if records[k][0] < records[k - 1][0]:
            raise ValueError("days decrease")
    total = 0
    for i, (day, plate, cp) in enumerate(records):
        earlier = [r for r in records[:i] if r[0] == day and r[1] == plate]
        if earlier:
            total += fare[earlier[-1][2]][cp]
    return total


def oracle_parse(text):
    """Split the text into tokens, read the header, the table and the records, and total them."""
    tokens = text.split()
    if len(tokens) < 2:
        raise ValueError("missing header")
    n, m = int(tokens[0]), int(tokens[1])
    if len(tokens) < 2 + n * n + 2 * m:
        raise ValueError("truncated")
    fare = [[int(tokens[2 + r * n + c]) for c in range(n)] for r in range(n)]
    records = []
    pos = 2 + n * n
    for _ in range(m):
        plate, cp = tokens[pos], int(tokens[pos + 1])
        if not 0 <= cp < n:
            raise ValueError("checkpoint out of range")
        records.append((plate, cp))
        pos += 2
    return oracle_total(fare, records)


class ModelProcessor:
    """A list of every accepted sighting, with charges found by a backward scan."""

    def __init__(self, fare):
        n = len(fare)
        if any(len(row) != n for row in fare):
            raise ValueError("fare table must be square")
        self.fare = fare
        self.n = n
        self.seen = []
        self.total = 0

    def last_checkpoint(self, plate):
        for p, cp in reversed(self.seen):
            if p == plate:
                return cp
        return None

    def process(self, plate, cp):
        if not 0 <= cp < self.n:
            raise ValueError("checkpoint out of range")
        prev = self.last_checkpoint(plate)
        charge = 0 if prev is None else self.fare[prev][cp]
        self.seen.append((plate, cp))
        self.total += charge
        return charge


def render(rng, n, fare, records, m=None):
    """Write the practice-page text with random spacing inside lines and random line endings."""
    lines = [f"{n} {len(records) if m is None else m}"]
    lines += [rng.choice(SEPS).join(str(x) for x in row) for row in fare]
    lines += [f"{rng.choice(('', ' '))}{p}{rng.choice(SEPS)}{c}" for p, c in records]
    body = "".join(line + rng.choice(LINE_ENDS) for line in lines[:-1])
    return body + lines[-1] + rng.choice(FINAL_ENDS)


def random_fare(rng, n):
    return [[rng.choice((0, 1, 7, MAX_FARE, rng.randint(0, MAX_FARE))) for _ in range(n)]
            for _ in range(n)]


class TollDifferential(unittest.TestCase):
    def check_all(self, solution, fare, records, rng, label):
        """Compare the total, the per-plate bills, the stream, the parser and one-day multiday. Returns the count."""
        case = (label, fare if len(fare) <= 6 else f"N={len(fare)}", records)
        got = solution.total_toll(fare, list(records))
        if got != oracle_total(fare, records):
            self.fail(f"total_toll seed {SEED} {case!r} got {got!r}")
        got = solution.total_toll(fare, iter(list(records)))
        if got != oracle_total(fare, records):
            self.fail(f"total_toll iterator seed {SEED} {case!r} got {got!r}")
        got = solution.per_vehicle_toll(fare, iter(list(records)))
        if got != oracle_bills(fare, records):
            self.fail(f"per_vehicle_toll seed {SEED} {case!r} got {got!r}")
        if sum(oracle_bills(fare, records).values()) != oracle_total(fare, records):
            self.fail(f"oracles disagree seed {SEED} {case!r}")
        proc = solution.TollProcessor(fare)
        model = ModelProcessor(fare)
        for step, (plate, cp) in enumerate(records):
            got = proc.process(plate, cp)
            want = model.process(plate, cp)
            if got != want or proc.total != model.total:
                self.fail(f"process step {step} seed {SEED} {case!r} got {(got, proc.total)!r}")
            for probe in (plate, rng.choice(PLATES), "nobody"):
                if proc.last_checkpoint(probe) != model.last_checkpoint(probe):
                    self.fail(f"last_checkpoint {probe!r} step {step} seed {SEED} {case!r}")
        text = render(rng, len(fare), fare, records)
        got = solution.parse_and_solve(text)
        if got != oracle_parse(text):
            self.fail(f"parse_and_solve seed {SEED} {text!r} got {got!r}")
        day = rng.randint(-3, 3)
        same_day = [(day, p, c) for p, c in records]
        got = solution.total_toll_multiday(fare, same_day)
        if got != oracle_total(fare, records):
            self.fail(f"total_toll_multiday one day seed {SEED} {(fare, same_day)!r} got {got!r}")
        return 5 + len(records)

    def check_multiday(self, solution, fare, recs):
        case = (fare if len(fare) <= 6 else f"N={len(fare)}", recs)
        try:
            want = oracle_multiday(fare, recs)
        except ValueError:
            with self.assertRaises(ValueError, msg=f"total_toll_multiday seed {SEED} {case!r}"):
                solution.total_toll_multiday(fare, recs)
            return 1
        got = solution.total_toll_multiday(fare, iter(list(recs)))
        if got != want:
            self.fail(f"total_toll_multiday seed {SEED} {case!r} got {got!r}")
        return 1

    def test_five_hundred_cases(self):
        import solution

        rng = random.Random(SEED)
        checked = 0
        fare3 = [[0, 5, 9], [4, 0, 3], [8, 2, 0]]
        big = [[MAX_FARE] * 200 for _ in range(200)]
        wide = random_fare(rng, 200)
        many = [(f"P{i % 50}", rng.randrange(200)) for i in range(5000)]
        samples = [
            (fare3, [("A", 0), ("B", 2), ("A", 1), ("A", 2), ("B", 1), ("A", 0)]),
            (fare3, [("X", 1), ("X", 1)]),
            (fare3, [("P", 0), ("Q", 1), ("R", 2)]),
            (fare3, []),
            ([[7]], [("A", 0)]),
            ([[7]], [("A", 0), ("A", 0), ("A", 0)]),
            ([[0, 1], [100, 0]], [("A", 0), ("A", 1), ("A", 0)]),
            ([[0, 1], [100, 0]], [("A", 1), ("A", 0), ("B", 0), ("B", 1)]),
            (fare3, [("ab", 0), ("AB", 1), ("ab", 2), ("AB", 0)]),
            (fare3, [("123", 2), ("0", 0), ("-1", 1), ("123", 0), ("0", 0), ("-1", 1)]),
            (((0, 3), (6, 0)), [("A", 0), ("A", 1), ("A", 1), ("A", 0)]),
            (big, [("Z", i % 200) for i in range(40)] + [("Y", 199), ("Y", 0)]),
            (wide, [("Q", 199), ("Q", 0), ("R", 0), ("Q", 199), ("R", 199), ("R", 199)]),
            (wide, many),
        ]
        for fare, records in samples:
            checked += self.check_all(solution, fare, records, rng, "sample")

        parse_samples = [
            "3 6\n0 5 9\n4 0 3\n8 2 0\nA 0\nB 2\nA 1\nA 2\nB 1\nA 0\n",
            "1 3\n7\n123 0\n0 0\n123 0\n",
            "  2 4 \r\n0\t1\r\n100 0\r\n  A   0\nA\t1 \n  B 1\nA 0",
            "1 0\n5\n",
            "",
            "   \n\t ",
            "3",
            "2 2",
            "2 2\n0 1\n1 0\nA 0\n",
            "2 2\n0 1\n1 0\nA 0\nA\n",
            "1 1\n0\nA 5\n",
            "2 1\n0 1\n1 0\nA 2\n",
            "2 1\n0 1\n1 0\nA -1\n",
            "2 2\n0 1\n1 0\nA 0\nA x\n",
        ]
        for text in parse_samples:
            try:
                want = oracle_parse(text)
            except ValueError:
                with self.assertRaises(ValueError, msg=f"parse_and_solve seed {SEED} {text!r}"):
                    solution.parse_and_solve(text)
            else:
                got = solution.parse_and_solve(text)
                if got != want:
                    self.fail(f"parse_and_solve seed {SEED} {text!r} got {got!r}")
            checked += 1

        multiday_samples = [
            (fare3, [(1, "A", 0), (1, "A", 1), (2, "A", 2), (2, "A", 0)]),
            (fare3, []),
            (fare3, [(-2, "A", 0), (-2, "A", 1), (-1, "A", 2), (0, "A", 0), (0, "A", 1)]),
            (fare3, [(0, "A", 0), (0, "B", 1), (3, "A", 2), (3, "B", 0), (3, "A", 1), (3, "B", 2)]),
            ([[7]], [(5, "A", 0), (5, "A", 0), (5, "A", 0), (6, "A", 0)]),
            (fare3, [(2, "A", 0), (1, "A", 1)]),
            (fare3, [(0, "A", 0), (1, "A", 1), (1, "B", 2), (0, "B", 0)]),
            (big, [(d // 7, "Z", d % 200) for d in range(60)]),
        ]
        for fare, recs in multiday_samples:
            checked += self.check_multiday(solution, fare, recs)

        bad_tables = [[[1, 2], [3]], [[1, 2]], [[1], [2]], [[1, 2], [3, 4], [5, 6]], [[0, 0, 0], [0, 0], [0, 0, 0]]]
        for fare in bad_tables:
            with self.assertRaises(ValueError, msg=f"TollProcessor non-square seed {SEED} {fare!r}"):
                solution.TollProcessor(fare)
            checked += 1
        for fare, cp in ((fare3, 3), (fare3, -1), ([[7]], 1), ([[7]], -1), (big, 200), (big, -200)):
            proc = solution.TollProcessor(fare)
            with self.assertRaises(ValueError, msg=f"process out of range seed {SEED} {(len(fare), cp)!r}"):
                proc.process("A", cp)
            checked += 1

        hand_checked = checked
        while checked - hand_checked < 500:
            n = rng.randint(1, 6)
            fare = random_fare(rng, n)
            pool = rng.sample(PLATES, rng.randint(1, 4))
            records = [(rng.choice(pool), rng.randrange(n)) for _ in range(rng.randint(0, 25))]
            checked += self.check_all(solution, fare, records, rng, "random")

            days, day = [], rng.randint(-3, 3)
            for _ in records:
                day += rng.choice((0, 0, 0, 1, 2))
                days.append(day)
            if len(days) >= 2 and rng.random() < 0.2:
                k = rng.randrange(1, len(days))
                days[k] = days[k - 1] - rng.randint(1, 2)
            recs = [(d, p, c) for d, (p, c) in zip(days, records)]
            checked += self.check_multiday(solution, fare, recs)

            if rng.random() < 0.3:
                proc = solution.TollProcessor(fare)
                for plate, cp in records[: rng.randint(0, len(records))]:
                    proc.process(plate, cp)
                cp = rng.choice((-3, -1, n, n + 1, n + 7))
                with self.assertRaises(ValueError, msg=f"process out of range seed {SEED} {(fare, records, cp)!r}"):
                    proc.process(rng.choice(pool), cp)
                checked += 1

            if rng.random() < 0.3:
                kind = rng.randrange(3)
                if kind == 0 or not records:
                    text = render(rng, n, fare, records, m=len(records) + rng.randint(1, 3))
                elif kind == 1:
                    text = render(rng, n, fare, records).rstrip().rsplit(None, 1)[0]
                else:
                    bad = list(records)
                    k = rng.randrange(len(bad))
                    bad[k] = (bad[k][0], rng.choice((-2, -1, n, n + 4)))
                    text = render(rng, n, fare, bad)
                try:
                    oracle_parse(text)
                except ValueError:
                    pass
                else:
                    self.fail(f"generator made a valid bad text seed {SEED} {text!r}")
                with self.assertRaises(ValueError, msg=f"parse_and_solve seed {SEED} {text!r}"):
                    solution.parse_and_solve(text)
                checked += 1


if __name__ == "__main__":
    unittest.main()
