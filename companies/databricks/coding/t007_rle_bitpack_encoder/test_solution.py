import itertools
import random
import unittest

from solution import (
    BPRun,
    DecodingIterator,
    Encoder,
    PackedGroup,
    RLERun,
    compression_ratio,
    decode,
    deserialize,
    encode_batch,
    pack_group,
    serialize,
    unpack_group,
)

LOW, HIGH = -(2**31), 2**31 - 1

SOURCE_EXAMPLES = [
    ([7] * 9, ["RLE[7, 9]"]),
    ([1, 2, 3, 4, 5, 6, 7, 8], ["BP[1, 2, 3, 4, 5, 6, 7, 8]"]),
    ([1, 1, 1], ["RLE[1, 3]"]),
    ([1, 1, 1, 1, 2, 3, 4, 5], ["BP[1, 1, 1, 1, 2, 3, 4, 5]"]),
    ([1] * 8 + [2, 3, 4, 5], ["RLE[1, 8]", "BP[2, 3, 4, 5]"]),
    ([1] * 9 + [2, 3, 4, 5], ["RLE[1, 9]", "BP[2, 3, 4, 5]"]),
    ([5] * 10 + [1, 2] + [1] * 8,
     ["RLE[5, 10]", "BP[1, 2, 1, 1, 1, 1, 1, 1]", "RLE[1, 2]"]),
]

BANK_EXAMPLES = [
    ([], []),
    ([4], ["RLE[4, 1]"]),
    ([3, 4], ["BP[3, 4]"]),
    ([1] * 7 + [2], ["BP[1, 1, 1, 1, 1, 1, 1, 2]"]),
    ([1] * 7 + [2, 2], ["BP[1, 1, 1, 1, 1, 1, 1, 2]", "RLE[2, 1]"]),
    ([1] * 8 + [2] * 8, ["RLE[1, 8]", "RLE[2, 8]"]),
    ([1, 2, 3, 4, 5, 6, 7] + [8] * 9,
     ["BP[1, 2, 3, 4, 5, 6, 7, 8]", "RLE[8, 8]"]),
    ([LOW] * 8 + [HIGH, -1], [f"RLE[{LOW}, 8]", f"BP[{HIGH}, -1]"]),
]


def texts(runs):
    return [run.encode() for run in runs]


def stream(values, size=8):
    encoder = Encoder(size)
    for value in values:
        encoder.append(value)
    return encoder.finish()


def brute_force(values, size=8):
    """Apply the written rules to a shrinking list, as text."""
    rest, out = list(values), []
    while rest:
        count = len(list(next(itertools.groupby(rest))[1]))
        if count >= size or count == len(rest):
            out.append(f"RLE[{rest[0]}, {count}]")
            rest = rest[count:]
        else:
            out.append("BP" + str(rest[:8]))
            rest = rest[8:]
    return out


def fewest_runs(values):
    """Try every legal split (minimum RLE size 8) and return the fewest runs."""
    n = len(values)
    best = [0] * (n + 1)
    for i in range(n - 1, -1, -1):
        options = [best[min(n, i + 8)]]  # one BP run
        end = i
        while end < n and values[end] == values[i]:
            end += 1
            if end - i >= 8 or end == n:
                options.append(best[end])
        best[i] = 1 + min(options)
    return best[0]


def random_values(rng, max_stretches=6, pool=(0, 1, 2)):
    values = []
    for _ in range(rng.randint(0, max_stretches)):
        values += [rng.choice(pool)] * rng.choice([1, 1, 2, 3, 7, 8, 9, 15, 16, 17])
    return values


class EncoderTests(unittest.TestCase):
    def test_source_examples(self):
        for values, expected in SOURCE_EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(texts(stream(values)), expected)
                self.assertEqual(texts(encode_batch(values)), expected)

    def test_bank_examples(self):
        for values, expected in BANK_EXAMPLES:
            with self.subTest(values=values):
                self.assertEqual(texts(stream(values)), expected)
                self.assertEqual(texts(encode_batch(values)), expected)

    def test_every_short_binary_input(self):
        for n in range(12):
            for values in itertools.product((0, 1), repeat=n):
                self.assertEqual(texts(stream(values)), brute_force(values))

    def test_random_against_brute_force(self):
        rng = random.Random(7)
        for _ in range(3000):
            values = random_values(rng)
            size = rng.choice([1, 2, 5, 7, 8, 9, 12, 16, 17, 40])
            expected = brute_force(values, size)
            self.assertEqual(texts(stream(values, size)), expected)
            self.assertEqual(texts(encode_batch(values, size)), expected)
            self.assertEqual(decode(stream(values, size)), values)

    def test_default_size_gives_fewest_runs(self):
        rng = random.Random(11)
        for _ in range(1500):
            values = random_values(rng)
            self.assertEqual(len(stream(values)), fewest_runs(values))

    def test_finish_twice_and_append_after_finish(self):
        encoder = Encoder()
        encoder.append(1)
        first = encoder.finish()
        self.assertEqual(texts(first), ["RLE[1, 1]"])
        first.clear()
        self.assertEqual(texts(encoder.finish()), ["RLE[1, 1]"])
        with self.assertRaises(RuntimeError):
            encoder.append(1)

    def test_bad_values(self):
        for bad in (LOW - 1, HIGH + 1, 1.0, "1", None):
            with self.subTest(bad=bad):
                with self.assertRaises(ValueError):
                    Encoder().append(bad)
                with self.assertRaises(ValueError):
                    encode_batch([1, bad])

    def test_minimum_size(self):
        values = [1] * 5 + [2, 3]
        self.assertEqual(texts(stream(values, 5)), ["RLE[1, 5]", "BP[2, 3]"])
        self.assertEqual(texts(stream(values, 6)), ["BP[1, 1, 1, 1, 1, 2, 3]"])
        self.assertEqual(texts(Encoder(min_rle_size=5).finish()), [])

    def test_minimum_size_above_the_group_size(self):
        eight = "BP[1, 1, 1, 1, 1, 1, 1, 1]"
        self.assertEqual(texts(stream([1] * 17 + [2], 20)), [eight, eight, "BP[1, 2]"])
        self.assertEqual(texts(stream([1] * 16 + [2], 20)), [eight, eight, "RLE[2, 1]"])
        self.assertEqual(texts(stream([1] * 17, 20)), ["RLE[1, 17]"])

    def test_bad_minimum_size(self):
        for bad in (0, -1, 2.5):
            with self.assertRaises(ValueError):
                Encoder(bad)
            with self.assertRaises(ValueError):
                encode_batch([], bad)


class BulkAppendTests(unittest.TestCase):
    def test_huge_count(self):
        encoder = Encoder()
        encoder.append(1)
        encoder.append(5, 10**12)
        encoder.append(6)
        self.assertEqual(
            texts(encoder.finish()),
            ["BP[1, 5, 5, 5, 5, 5, 5, 5]", f"RLE[5, {10**12 - 7}]", "RLE[6, 1]"],
        )

    def test_bulk_equals_single(self):
        rng = random.Random(3)
        for _ in range(3000):
            size = rng.choice([1, 5, 8, 9, 20])
            encoder, flat = Encoder(size), []
            for _ in range(rng.randint(0, 8)):
                value, count = rng.randint(0, 2), rng.randint(0, 20)
                encoder.append(value, count)
                flat += [value] * count
            self.assertEqual(texts(encoder.finish()), brute_force(flat, size))

    def test_zero_and_negative_count(self):
        encoder = Encoder()
        encoder.append(1, 4)
        encoder.append(2, 0)
        encoder.append(1, 4)
        with self.assertRaises(ValueError):
            encoder.append(1, -1)
        with self.assertRaises(ValueError):
            encoder.append(HIGH + 1, 0)
        self.assertEqual(texts(encoder.finish()), ["RLE[1, 8]"])


class DecoderTests(unittest.TestCase):
    def test_source_round_trip(self):
        values = [1] * 9 + [2, 3, 4, 5]
        self.assertEqual(decode(encode_batch(values)), values)

    def test_iterator(self):
        rng = random.Random(5)
        for _ in range(300):
            values = random_values(rng)
            self.assertEqual(list(DecodingIterator(stream(values))), values)

    def test_has_next_does_not_consume(self):
        iterator = DecodingIterator([RLERun(4, 2), BPRun((6, 7))])
        seen = []
        while iterator.has_next() and iterator.has_next():
            seen.append(next(iterator))
        self.assertEqual(seen, [4, 4, 6, 7])
        with self.assertRaises(StopIteration):
            next(iterator)

    def test_iterator_is_lazy(self):
        def source():
            yield RLERun(5, 10**12)
            raise AssertionError("the second run was read too early")

        iterator = DecodingIterator(source())
        self.assertEqual([next(iterator) for _ in range(3)], [5, 5, 5])

    def test_empty_and_unknown(self):
        self.assertEqual(decode([]), [])
        self.assertFalse(DecodingIterator([]).has_next())
        with self.assertRaises(ValueError):
            decode(["RLE[1, 2]"])
        with self.assertRaises(ValueError):
            DecodingIterator([3]).has_next()

    def test_invalid_runs(self):
        for count in (0, -1):
            with self.assertRaises(ValueError):
                RLERun(1, count)
        for values in ((), (1,) * 9, (HIGH + 1,)):
            with self.assertRaises(ValueError):
                BPRun(values)


class PackingTests(unittest.TestCase):
    def test_width_three(self):
        packed = pack_group([0, 1, 2, 3, 4, 5, 6, 7])
        self.assertEqual(packed, PackedGroup(3, False, 8, bytes([0x88, 0xC6, 0xFA])))

    def test_widths(self):
        cases = [
            ([0] * 8, 0, 0), ([1] * 8, 1, 1), ([8, 0, 0], 4, 2),
            ([HIGH] * 8, 31, 31), ([-1, 0], 1, 1), ([-1, 1], 2, 1),
            ([LOW, HIGH], 32, 8),
        ]
        for values, width, size in cases:
            with self.subTest(values=values):
                packed = pack_group(values)
                self.assertEqual((packed.bit_width, len(packed.data)), (width, size))
                self.assertEqual(unpack_group(packed), values)

    def test_random_round_trip(self):
        rng = random.Random(9)
        for _ in range(3000):
            limit = 2 ** rng.randint(0, 31)
            low = rng.choice([0, -limit])
            values = [rng.randint(low, limit - 1) for _ in range(rng.randint(1, 8))]
            self.assertEqual(unpack_group(pack_group(values)), values)

    def test_bad_groups(self):
        for values in ([], [1] * 9, [LOW - 1]):
            with self.assertRaises(ValueError):
                pack_group(values)
        for packed in (
            PackedGroup(33, False, 1, bytes(5)), PackedGroup(-1, False, 1, b""),
            PackedGroup(3, False, 0, b""), PackedGroup(3, False, 8, bytes(2)),
            PackedGroup(32, False, 1, b"\xff" * 4),
        ):
            with self.assertRaises(ValueError):
                unpack_group(packed)


class ByteFormatTests(unittest.TestCase):
    def test_exact_bytes(self):
        self.assertEqual(serialize([RLERun(7, 9)]), bytes([0x80, 9, 7, 0, 0, 0]))
        self.assertEqual(
            serialize([RLERun(-1, 128)]), bytes([0x80, 0x80, 1, 255, 255, 255, 255])
        )
        self.assertEqual(serialize([BPRun((-1, 0))]), bytes([0x41, 2, 1]))

    def test_random_round_trip(self):
        rng = random.Random(13)
        for _ in range(1000):
            runs = stream(random_values(rng, pool=(0, 1, -1, 300, LOW, HIGH)))
            self.assertEqual(deserialize(serialize(runs)), runs)
        for count in (1, 127, 128, 16383, 16384, 10**12):
            self.assertEqual(deserialize(serialize([RLERun(LOW, count)])), [RLERun(LOW, count)])

    def test_malformed(self):
        for data in (
            b"\x80", b"\x80\x80", b"\x80\x01\x00\x00\x00",  # cut short
            b"\x80\x00\x00\x00\x00\x00",  # a count of zero
            b"\x81\x01\x00\x00\x00\x00",  # unknown tag
            b"\x03", b"\x03\x08\x00\x00",  # cut short
            b"\x03\x00", b"\x00\x09", b"\x21\x01" + bytes(5),  # bad count, bad width
        ):
            with self.subTest(data=data), self.assertRaises(ValueError):
                deserialize(data)

    def test_ratio(self):
        self.assertEqual(compression_ratio([]), 1.0)
        self.assertAlmostEqual(compression_ratio([RLERun(7, 9)]), 36 / 6)
        self.assertAlmostEqual(
            compression_ratio([BPRun((1, 2, 3, 4, 5, 6, 7, 8))]), 32 / 6
        )
        self.assertAlmostEqual(compression_ratio([RLERun(4, 1)]), 4 / 6)


class AdversarialTests(unittest.TestCase):
    def test_minimum_above_eight_at_group_multiples(self):
        # The short head is an exact multiple of 8, one below it, or one above it.
        for size in (9, 16, 17, 24, 25):
            for copies in (7, 8, 9, 15, 16, 17, 23, 24, 25):
                for rest in ([], [2], [2, 1], [2] * 8, [2] * 30):
                    values = [1] * copies + rest
                    expected = brute_force(values, size)
                    with self.subTest(size=size, copies=copies, rest=len(rest)):
                        self.assertEqual(texts(stream(values, size)), expected)
                        self.assertEqual(texts(encode_batch(values, size)), expected)
                        encoder = Encoder(size)
                        for value, group in itertools.groupby(values):
                            encoder.append(value, len(list(group)))
                        self.assertEqual(texts(encoder.finish()), expected)

    def test_five_pending_values_are_not_written_early(self):
        encoder = Encoder()
        encoder.append(3, 5)
        encoder.append(3, 5)
        self.assertEqual(texts(encoder.finish()), ["RLE[3, 10]"])

    def test_every_packed_width_with_both_signs(self):
        for width in range(32):
            top = 2**width - 1
            for values in ([top, 0], [-top - 1, top], [-top - 1] * 8):
                with self.subTest(values=values):
                    self.assertEqual(unpack_group(pack_group(values)), values)

    def test_ratio_accepts_a_generator(self):
        self.assertAlmostEqual(compression_ratio(run for run in [RLERun(7, 9)]), 6.0)
        self.assertEqual(compression_ratio(iter([])), 1.0)


if __name__ == "__main__":
    unittest.main()
