import random
import time
import unittest

from solution import (
    PackedRow,
    StreamPacker,
    attention_allowed,
    next_token_targets,
    pack_into_rows,
    pack_pairs,
    trim_prompt,
)

EXAMPLE = [
    ([11, 12, 13], [14, 15]),
    ([21], [22, 23]),
    ([31, 32], [33, 34]),
    ([41], [42]),
]


def make_pairs(lengths, answer_len=1):
    """Pair i has the given length, and its tokens are unique in the batch."""
    pairs, token = [], 1
    for n in lengths:
        ids = list(range(token, token + n))
        token += n
        cut = n - min(answer_len, n)
        pairs.append((ids[:cut], ids[cut:]))
    return pairs


def members(rows):
    return [r.pair_indices for r in rows]


def brute_plan(lengths, seq_len):
    """Follow the placement rules literally with full scans."""
    order = sorted((i for i, n in enumerate(lengths) if n <= seq_len),
                   key=lambda i: (-lengths[i], i))
    first = []
    for i in order:
        for row in first:
            if sum(lengths[j] for j in row) + lengths[i] <= seq_len:
                row.append(i)
                break
        else:
            first.append([i])
    if not first:
        return []
    second = [[] for _ in first]
    for i in order:
        fills = [sum(lengths[j] for j in row) for row in second]
        k = fills.index(min(fills))
        if fills[k] + lengths[i] > seq_len:
            return first
        second[k].append(i)

    def gap(plan):
        fills = [sum(lengths[j] for j in row) for row in plan]
        return max(fills) - min(fills)

    return second if gap(second) < gap(first) else first


def fewest_rows(lengths, seq_len):
    """Exact minimum by trying every row for every pair."""
    best = [len(lengths)]

    def go(i, fills):
        if len(fills) >= best[0]:
            return
        if i == len(lengths):
            best[0] = len(fills)
            return
        for k in range(len(fills)):
            if fills[k] + lengths[i] <= seq_len:
                fills[k] += lengths[i]
                go(i + 1, fills)
                fills[k] -= lengths[i]
        go(i + 1, fills + [lengths[i]])

    go(0, [])
    return best[0]


class RowChecks(unittest.TestCase):
    def check_row(self, row, pairs, seq_len, pad_id):
        ids, mask, pos, seg = [], [], [], []
        for s, i in enumerate(row.pair_indices, 1):
            prompt, answer = pairs[i]
            for k, token in enumerate(list(prompt) + list(answer)):
                ids.append(token)
                mask.append(1 if k >= len(prompt) else 0)
                pos.append(k)
                seg.append(s)
        self.assertEqual(row.fill, len(ids))
        self.assertLessEqual(len(ids), seq_len)
        while len(ids) < seq_len:
            ids.append(pad_id)
            mask.append(0)
            pos.append(0)
            seg.append(0)
        self.assertEqual(row.input_ids, ids)
        self.assertEqual(row.loss_mask, mask)
        self.assertEqual(row.position_ids, pos)
        self.assertEqual(row.segment_ids, seg)


class TestPackPairs(RowChecks):
    def test_example_1(self):
        batch = pack_pairs(EXAMPLE, 8)
        self.assertEqual(batch.dropped, [])
        self.assertEqual(batch.leftover, [])
        a, b = batch.rows
        self.assertEqual(a.pair_indices, [0, 3])
        self.assertEqual(a.input_ids, [11, 12, 13, 14, 15, 41, 42, 0])
        self.assertEqual(a.loss_mask, [0, 0, 0, 1, 1, 0, 1, 0])
        self.assertEqual(a.position_ids, [0, 1, 2, 3, 4, 0, 1, 0])
        self.assertEqual(a.segment_ids, [1, 1, 1, 1, 1, 2, 2, 0])
        self.assertEqual(a.fill, 7)
        self.assertEqual(b.pair_indices, [2, 1])
        self.assertEqual(b.input_ids, [31, 32, 33, 34, 21, 22, 23, 0])
        self.assertEqual(b.loss_mask, [0, 0, 1, 1, 0, 1, 1, 0])
        self.assertEqual(b.position_ids, [0, 1, 2, 3, 0, 1, 2, 0])
        self.assertEqual(b.segment_ids, [1, 1, 1, 1, 2, 2, 2, 0])
        self.assertEqual(b.fill, 7)

    def test_example_2_second_plan_fails(self):
        batch = pack_pairs(make_pairs([5, 5, 4, 3, 3]), 10)
        self.assertEqual(members(batch.rows), [[0, 1], [2, 3, 4]])

    def test_example_3_first_plan_is_more_even(self):
        batch = pack_pairs(make_pairs([3, 3, 2, 2, 2]), 7)
        self.assertEqual(members(batch.rows), [[0, 1], [2, 3, 4]])

    def test_example_4_too_long_is_dropped(self):
        batch = pack_pairs(make_pairs([9, 8, 1]), 8)
        self.assertEqual(batch.dropped, [0])
        self.assertEqual(members(batch.rows), [[1], [2]])

    def test_equal_gap_keeps_first_plan(self):
        # The second plan would be [0, 2], [1]. Both plans have a gap of 5.
        batch = pack_pairs(make_pairs([5, 5, 5]), 10)
        self.assertEqual(members(batch.rows), [[0, 1], [2]])

    def test_empty_and_all_dropped(self):
        self.assertEqual(pack_pairs([], 4).rows, [])
        batch = pack_pairs(make_pairs([5, 6]), 4)
        self.assertEqual((batch.rows, batch.dropped), ([], [0, 1]))

    def test_empty_prompt_and_single_token_rows(self):
        batch = pack_pairs([([], [7]), ([], [8])], 1)
        self.assertEqual([r.input_ids for r in batch.rows], [[7], [8]])
        self.assertEqual([r.loss_mask for r in batch.rows], [[1], [1]])

    def test_pad_id_may_equal_a_real_token(self):
        row = pack_pairs([([9, 5], [9])], 5, pad_id=9).rows[0]
        self.assertEqual(row.input_ids, [9, 5, 9, 9, 9])
        self.assertEqual(row.loss_mask, [0, 0, 1, 0, 0])
        self.assertEqual(row.segment_ids, [1, 1, 1, 0, 0])

    def test_input_is_not_changed(self):
        pairs = [([1, 2], [3]), ([4], [5, 6])]
        pack_pairs(pairs, 8)
        self.assertEqual(pairs, [([1, 2], [3]), ([4], [5, 6])])

    def test_bad_input(self):
        good = [([1], [2])]
        for seq_len in (0, -1, 2.0, True, "8"):
            with self.assertRaises(ValueError):
                pack_pairs(good, seq_len)
        for pad in (-1, 1.5, True):
            with self.assertRaises(ValueError):
                pack_pairs(good, 4, pad_id=pad)
        for pairs in ([([1], [])], [([-1], [2])], [([1], [-2])],
                      [([1.0], [2])], [([1], [True])]):
            with self.assertRaises(ValueError):
                pack_pairs(pairs, 4)

    def test_random_against_brute_force(self):
        rng = random.Random(50)
        for _ in range(1500):
            seq_len = rng.randint(1, 14)
            lengths = [rng.randint(1, seq_len + 1) for _ in range(rng.randint(0, 14))]
            pairs = make_pairs(lengths, rng.randint(1, 4))
            batch = pack_pairs(pairs, seq_len, pad_id=999)
            self.assertEqual(members(batch.rows), brute_plan(lengths, seq_len))
            self.assertEqual(batch.dropped,
                             [i for i, n in enumerate(lengths) if n > seq_len])
            for row in batch.rows:
                self.check_row(row, pairs, seq_len, 999)

    def test_row_count_against_exact_minimum(self):
        rng = random.Random(51)
        for _ in range(200):
            seq_len = rng.randint(3, 12)
            lengths = [rng.randint(1, seq_len) for _ in range(rng.randint(1, 8))]
            got = len(pack_pairs(make_pairs(lengths), seq_len).rows)
            best = fewest_rows(lengths, seq_len)
            self.assertGreaterEqual(got, best)
            self.assertLessEqual(9 * got, 11 * best + 6)

    def test_large_input(self):
        rng = random.Random(52)
        lengths = [rng.randint(8, 400) for _ in range(30000)]
        pairs = [([1] * (n - 4), [2] * 4) for n in lengths]
        start = time.perf_counter()
        batch = pack_pairs(pairs, 512)
        self.assertLess(time.perf_counter() - start, 6)
        self.assertEqual(sum(r.fill for r in batch.rows), sum(lengths))
        self.assertEqual(sorted(i for r in batch.rows for i in r.pair_indices),
                         list(range(30000)))


class TestPackIntoRows(RowChecks):
    def test_leftover_and_later_pairs(self):
        # 6 and 5 open the rows, 4 joins the 5, 4 does not fit, 1 still fits.
        batch = pack_into_rows(make_pairs([4, 6, 5, 4, 1, 11]), 9, 2)
        self.assertEqual(members(batch.rows), [[1, 4], [2, 0]])
        self.assertEqual(batch.leftover, [3])
        self.assertEqual(batch.dropped, [5])

    def test_leftover_is_ascending(self):
        batch = pack_into_rows(make_pairs([3, 4, 5]), 5, 1)
        self.assertEqual(batch.leftover, [0, 1])

    def test_rows_may_stay_empty(self):
        batch = pack_into_rows([([1], [2])], 3, 2, pad_id=7)
        self.assertEqual(batch.rows[1].input_ids, [7, 7, 7])
        self.assertEqual(batch.rows[1].fill, 0)
        self.assertEqual(batch.rows[1].pair_indices, [])

    def test_bad_num_rows(self):
        for value in (0, -2, 1.0, True):
            with self.assertRaises(ValueError):
                pack_into_rows([([1], [2])], 4, value)

    def test_random_against_scan(self):
        rng = random.Random(53)
        for _ in range(600):
            seq_len, k = rng.randint(1, 12), rng.randint(1, 5)
            lengths = [rng.randint(1, seq_len + 1) for _ in range(rng.randint(0, 14))]
            pairs = make_pairs(lengths, 2)
            rows, fills, left = [[] for _ in range(k)], [0] * k, []
            for i in sorted(range(len(lengths)), key=lambda i: (-lengths[i], i)):
                if lengths[i] > seq_len:
                    continue
                r = fills.index(min(fills))
                if fills[r] + lengths[i] <= seq_len:
                    rows[r].append(i)
                    fills[r] += lengths[i]
                else:
                    left.append(i)
            batch = pack_into_rows(pairs, seq_len, k)
            self.assertEqual(members(batch.rows), rows)
            self.assertEqual(batch.leftover, sorted(left))
            for row in batch.rows:
                self.check_row(row, pairs, seq_len, 0)


class TestTrimPrompt(unittest.TestCase):
    def test_cases(self):
        self.assertEqual(trim_prompt([1, 2, 3], [4, 5], 4), ([2, 3], [4, 5]))
        self.assertEqual(trim_prompt([1, 2, 3], [4, 5], 5), ([1, 2, 3], [4, 5]))
        for spare in (6, 7, 9):
            self.assertEqual(trim_prompt([1, 2, 3], [4, 5], spare), ([1, 2, 3], [4, 5]))
        self.assertEqual(trim_prompt([1, 2, 3], [4, 5], 3), ([3], [4, 5]))
        self.assertIsNone(trim_prompt([1, 2, 3], [4, 5], 2))
        self.assertIsNone(trim_prompt([1], [4, 5, 6], 2))
        self.assertEqual(trim_prompt([], [4, 5], 2), ([], [4, 5]))

    def test_bad_input(self):
        for args in (([1], [], 4), ([1], [2], 0), ([-1], [2], 4)):
            with self.assertRaises(ValueError):
                trim_prompt(*args)


class TestTargetsAndAttention(unittest.TestCase):
    def test_targets_on_example(self):
        row = pack_pairs(EXAMPLE, 8).rows[0]
        x = -100
        self.assertEqual(next_token_targets(row), [x, x, 14, 15, x, 42, x, x])
        self.assertEqual(next_token_targets(row, -1)[0], -1)

    def test_no_target_crosses_a_pair_boundary(self):
        # Pair 2 has no prompt, so nothing in its pair predicts token 8.
        row = PackedRow([5, 6, 8, 9], [0, 1, 1, 1], [0, 1, 0, 1], [1, 1, 2, 2], [0, 1], 4)
        self.assertEqual(next_token_targets(row), [6, -100, 9, -100])

    def test_empty_prompt_and_reused_token_ids(self):
        # Every token id equals the padding id, so only the masks tell cells apart.
        row = pack_pairs([([], [0, 0]), ([], [0]), ([0], [0])], 6).rows[0]
        self.assertEqual(row.pair_indices, [0, 2, 1])
        self.assertEqual(row.loss_mask, [1, 1, 0, 1, 1, 0])
        x = -100
        self.assertEqual(next_token_targets(row), [0, x, 0, x, x, x])

    def test_attention(self):
        t, f = True, False
        self.assertEqual(
            attention_allowed([1, 1, 2, 2, 0, 0]),
            [
                [t, f, f, f, f, f],
                [t, t, f, f, f, f],
                [f, f, t, f, f, f],
                [f, f, t, t, f, f],
                [f, f, f, f, t, f],
                [f, f, f, f, f, t],
            ],
        )
        self.assertEqual(attention_allowed([]), [])

    def test_attention_bad_input(self):
        with self.assertRaises(ValueError):
            attention_allowed([1, -1])


class TestStreamPacker(RowChecks):
    def test_steps(self):
        p = StreamPacker(8, 2)
        self.assertEqual(p.add([1] * 4, [2]), [])         # row A holds 5
        self.assertEqual(p.add([1] * 5, [2]), [])         # row B holds 6
        self.assertEqual(p.add([], [3]), [])              # B is fuller, now 7
        self.assertEqual(members(p.add([1] * 3, [2])), [[1, 2]])  # B closes
        self.assertEqual(p.add([1] * 9, [2]), [])         # dropped, index 4
        self.assertEqual(p.dropped, [4])
        self.assertEqual(members(p.add([1, 1], [2])), [[0, 5]])   # A is full
        self.assertEqual(members(p.flush()), [[3]])
        self.assertEqual(p.flush(), [])
        p.add([1], [2])
        self.assertEqual(members(p.flush()), [[6]])

    def test_ties_use_the_row_opened_first(self):
        p = StreamPacker(8, 2)
        p.add([1] * 4, [2])
        p.add([1] * 4, [2])
        self.assertEqual(members(p.add([1] * 5, [2])), [[0]])
        self.assertEqual(members(p.flush()), [[1], [2]])
        p = StreamPacker(8, 2)
        p.add([1] * 4, [2])
        p.add([1] * 4, [2])
        p.add([], [3])
        self.assertEqual(members(p.flush()), [[0, 2], [1]])

    def test_one_add_can_finish_two_rows(self):
        p = StreamPacker(4, 1)
        p.add([1], [2])
        self.assertEqual(members(p.add([1, 1, 1], [2])), [[0], [1]])

    def test_caller_may_reuse_buffers(self):
        p = StreamPacker(4, 1)
        prompt, answer = [1], [2]
        p.add(prompt, answer)
        prompt[0], answer[0] = 8, 9
        self.assertEqual(p.flush()[0].input_ids, [1, 2, 0, 0])

    def test_bad_input(self):
        for args in ((0, 1), (4, 0), (4, True), (4, 1, -1)):
            with self.assertRaises(ValueError):
                StreamPacker(*args)
        p = StreamPacker(4, 1)
        with self.assertRaises(ValueError):
            p.add([1], [])
        p.add([1], [2])
        self.assertEqual(members(p.flush()), [[0]])  # A bad call uses no index.

    def test_full_rows_and_a_failed_call(self):
        p = StreamPacker(3, 1)
        self.assertEqual(members(p.add([1, 1], [2])), [[0]])  # full at once
        p.add([1], [2])
        with self.assertRaises(ValueError):
            p.add([-1], [2])
        self.assertEqual(p.add([1, 1, 1], [2]), [])           # too long, index 2
        self.assertEqual(p.dropped, [2])
        self.assertEqual(members(p.add([], [2])), [[1, 3]])
        self.assertEqual(p.flush(), [])

    def test_random_against_simple_model(self):
        rng = random.Random(54)
        for _ in range(500):
            seq_len, cap = rng.randint(1, 12), rng.randint(1, 4)
            lengths = [rng.randint(1, seq_len + 1) for _ in range(rng.randint(0, 25))]
            pairs = make_pairs(lengths, 2)
            packer, rows, open_rows, want = StreamPacker(seq_len, cap), [], [], []

            def fill(r):
                return sum(lengths[j] for j in r)

            for i, n in enumerate(lengths):
                rows.extend(packer.add(*pairs[i]))
                if n > seq_len:
                    continue
                best = None
                for r in open_rows:
                    if fill(r) + n <= seq_len and (best is None or fill(r) > fill(best)):
                        best = r
                if best is None:
                    if len(open_rows) == cap:
                        fills = [fill(r) for r in open_rows]
                        want.append(open_rows.pop(fills.index(max(fills))))
                    best = []
                    open_rows.append(best)
                best.append(i)
                if fill(best) == seq_len:
                    want.append(open_rows.pop([r is best for r in open_rows].index(True)))
            rows.extend(packer.flush())
            self.assertEqual(members(rows), want + open_rows)
            for row in rows:
                self.check_row(row, pairs, seq_len, 0)


if __name__ == "__main__":
    unittest.main()
