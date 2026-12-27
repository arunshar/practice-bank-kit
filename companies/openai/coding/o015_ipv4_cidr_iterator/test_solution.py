"""Tests for o015. The brute force works on octets and bit strings only."""

import ipaddress
import itertools
import random
import unittest

from solution import (
    IPV4Iterator,
    IPV6Iterator,
    cidr_bounds,
    cidr_contains,
    cidrs_overlap,
    expand_ipv6,
    range_to_cidrs,
)

TOP = "255.255.255.255"


def bits(ip):
    return "".join(format(int(part), "08b") for part in ip.split("."))


def neighbour(ip, reverse):
    """Next address by hand carry or borrow, or None past the end."""
    octets = [int(part) for part in ip.split(".")]
    wrap_from, wrap_to, change = (0, 255, -1) if reverse else (255, 0, 1)
    for index in (3, 2, 1, 0):
        if octets[index] != wrap_from:
            octets[index] += change
            return ".".join(map(str, octets))
        octets[index] = wrap_to
    return None


def brute_walk(ip, prefix, reverse, step, limit):
    """Up to limit addresses, moving one address at a time."""
    shared = bits(ip)[:prefix]
    result, current, count = [], ip, 0
    while current is not None and bits(current)[:prefix] == shared:
        if count % step == 0:
            result.append(current)
            if len(result) == limit:
                break
        count += 1
        current = neighbour(current, reverse)
    return result


def random_ip(rng):
    # Edge octets are common, so carries and borrows happen often.
    return ".".join(str(rng.choice([0, 0, 1, 254, 255, 255, rng.randrange(256)]))
                    for _ in range(4))


class SourceExamples(unittest.TestCase):
    def test_part1_forward(self):
        self.assertEqual(list(IPV4Iterator("255.255.255.250")),
                         [f"255.255.255.{n}" for n in range(250, 256)])

    def test_part2_reverse(self):
        self.assertEqual(list(IPV4Iterator("0.0.0.5", reverse=True)),
                         [f"0.0.0.{n}" for n in (5, 4, 3, 2, 1, 0)])

    def test_part3_forward(self):
        self.assertEqual(list(IPV4Iterator("192.168.1.5/29")),
                         ["192.168.1.5", "192.168.1.6", "192.168.1.7"])

    def test_part3_reverse(self):
        self.assertEqual(list(IPV4Iterator("192.168.1.5/29", reverse=True)),
                         [f"192.168.1.{n}" for n in (5, 4, 3, 2, 1, 0)])

    def test_special_prefixes(self):
        self.assertEqual(list(IPV4Iterator("192.168.1.100/32")), ["192.168.1.100"])
        self.assertEqual(list(IPV4Iterator("10.0.0.0/31")), ["10.0.0.0", "10.0.0.1"])


class CornerCases(unittest.TestCase):
    def test_ends_of_the_space(self):
        self.assertEqual(list(IPV4Iterator(TOP)), [TOP])
        self.assertEqual(list(IPV4Iterator("0.0.0.0", reverse=True)), ["0.0.0.0"])
        self.assertEqual(list(itertools.islice(IPV4Iterator("0.0.0.0"), 2)),
                         ["0.0.0.0", "0.0.0.1"])
        self.assertEqual(list(itertools.islice(IPV4Iterator(TOP, True), 2)),
                         [TOP, "255.255.255.254"])

    def test_carry_and_borrow(self):
        walk = IPV4Iterator("192.168.0.255")
        self.assertEqual([next(walk), next(walk)], ["192.168.0.255", "192.168.1.0"])
        walk = IPV4Iterator("192.168.1.0", reverse=True)
        self.assertEqual([next(walk), next(walk)], ["192.168.1.0", "192.168.0.255"])
        walk = IPV4Iterator("9.255.255.255")
        self.assertEqual([next(walk), next(walk)], ["9.255.255.255", "10.0.0.0"])

    def test_small_blocks_from_either_end(self):
        self.assertEqual(list(IPV4Iterator("10.0.0.1/31")), ["10.0.0.1"])
        self.assertEqual(list(IPV4Iterator("10.0.0.1/31", True)), ["10.0.0.1", "10.0.0.0"])
        self.assertEqual(list(IPV4Iterator("10.0.0.0/31", True)), ["10.0.0.0"])
        self.assertEqual(list(IPV4Iterator("10.0.0.9/32", True)), ["10.0.0.9"])

    def test_prefix_zero_is_the_whole_space(self):
        self.assertEqual(list(IPV4Iterator("64.0.0.7/0", step=2**30)),
                         ["64.0.0.7", "128.0.0.7", "192.0.0.7"])
        self.assertEqual(list(IPV4Iterator("64.0.0.7/0", True, 2**30)),
                         ["64.0.0.7", "0.0.0.7"])

    def test_iterator_protocol(self):
        walk = IPV4Iterator("10.0.0.6/29")
        self.assertIs(iter(walk), walk)
        self.assertEqual(next(walk), "10.0.0.6")
        self.assertEqual(list(walk), ["10.0.0.7"])
        for _ in range(3):
            with self.assertRaises(StopIteration):
                next(walk)

    def test_bad_text(self):
        bad = ["", "1.2.3", "1.2.3.4.5", "1.2.3.256", "1.2.3.-1", "1.2.3.+1",
               "1.2..4", " 1.2.3.4", "1.2.3.4\n", "01.2.3.4", "1.2.3.00", "a.b.c.d",
               "1.2.3.\u0664", "1.2.3.\u00b2", "1.2.3.1_0", "1.2.3.4/", "1.2.3.4/33",
               "1.2.3.4/-1", "1.2.3.4/08", "1.2.3.4/ 8", "1.2.3.4/8/8", "/8",
               "1.2.3.4/255.255.255.0", "1.2.3.4/\u0668", "1.2.3." + "9" * 5000, "::1"]
        for text in bad:
            with self.subTest(text=text[:30]), self.assertRaises(ValueError):
                IPV4Iterator(text)


class StepAndBatch(unittest.TestCase):
    def test_step(self):
        self.assertEqual(list(IPV4Iterator("10.0.0.0/29", step=3)),
                         ["10.0.0.0", "10.0.0.3", "10.0.0.6"])
        self.assertEqual(list(IPV4Iterator("10.0.0.7/29", True, 3)),
                         ["10.0.0.7", "10.0.0.4", "10.0.0.1"])

    def test_step_lands_on_the_edge_or_jumps_over_it(self):
        self.assertEqual(list(IPV4Iterator("10.0.0.0/29", step=7)), ["10.0.0.0", "10.0.0.7"])
        self.assertEqual(list(IPV4Iterator("10.0.0.7/29", True, 7)), ["10.0.0.7", "10.0.0.0"])
        self.assertEqual(list(IPV4Iterator("10.0.0.0/29", step=8)), ["10.0.0.0"])
        self.assertEqual(list(IPV4Iterator("0.0.0.5", True, 2**40)), ["0.0.0.5"])

    def test_bad_step(self):
        for step in (0, -1, 1.5, "1", None, True):
            with self.subTest(step=step), self.assertRaises(ValueError):
                IPV4Iterator("10.0.0.0", step=step)

    def test_batch(self):
        walk = IPV4Iterator("10.0.0.0/29")
        self.assertEqual(walk.next_batch(0), [])
        self.assertEqual(walk.next_batch(3), ["10.0.0.0", "10.0.0.1", "10.0.0.2"])
        self.assertEqual(next(walk), "10.0.0.3")
        self.assertEqual(walk.next_batch(4), [f"10.0.0.{n}" for n in (4, 5, 6, 7)])
        self.assertEqual(walk.next_batch(4), [])
        self.assertEqual(IPV4Iterator("10.0.0.6/29").next_batch(5), ["10.0.0.6", "10.0.0.7"])

    def test_batch_with_step_in_reverse(self):
        walk = IPV4Iterator("10.0.1.1", reverse=True, step=2)
        self.assertEqual(walk.next_batch(3), ["10.0.1.1", "10.0.0.255", "10.0.0.253"])

    def test_bad_batch_size(self):
        for size in (-1, 2.0, "2", None, True):
            with self.subTest(size=size), self.assertRaises(ValueError):
                IPV4Iterator("10.0.0.0").next_batch(size)


    def test_last_batch_that_fits_exactly(self):
        walk = IPV4Iterator("255.255.255.254")
        self.assertEqual(walk.next_batch(2), ["255.255.255.254", TOP])
        self.assertEqual(walk.next_batch(1), [])
        self.assertEqual(walk.next_batch(0), [])
        with self.assertRaises(StopIteration):
            next(walk)

    def test_step_inside_a_block_never_leaves_it(self):
        # The block sits at an end of the space, so a wrong limit would go negative or too high.
        self.assertEqual(list(IPV4Iterator("0.0.0.6/29", True, 4)), ["0.0.0.6", "0.0.0.2"])
        self.assertEqual(list(IPV4Iterator("255.255.255.249/29", False, 4)),
                         ["255.255.255.249", "255.255.255.253"])


class RandomWalks(unittest.TestCase):
    def test_against_octet_brute_force(self):
        rng = random.Random(15)
        for _ in range(1500):
            ip, prefix = random_ip(rng), rng.choice([0, 8, 16, 23, 24, 27, 29, 30, 31, 32])
            reverse, step = rng.random() < 0.5, rng.choice([1, 1, 2, 3, 7])
            text = ip if prefix == 0 and rng.random() < 0.5 else f"{ip}/{prefix}"
            expected = brute_walk(ip, prefix, reverse, step, 40)
            with self.subTest(text=text, reverse=reverse, step=step):
                walk = IPV4Iterator(text, reverse, step)
                self.assertEqual(list(itertools.islice(walk, 40)), expected)
                walk, chunks = IPV4Iterator(text, reverse, step), []
                while len(chunks) < len(expected):
                    chunk = walk.next_batch(min(rng.randint(1, 9), 40 - len(chunks)))
                    self.assertTrue(chunk)
                    chunks += chunk
                self.assertEqual(chunks, expected)
                if len(expected) < 40:
                    self.assertEqual(walk.next_batch(3), [])


class BlockQueries(unittest.TestCase):
    def test_bounds(self):
        self.assertEqual(cidr_bounds("192.168.1.5/29"), ("192.168.1.0", "192.168.1.7"))
        self.assertEqual(cidr_bounds("1.2.3.4/0"), ("0.0.0.0", TOP))
        self.assertEqual(cidr_bounds("1.2.3.4/32"), ("1.2.3.4", "1.2.3.4"))

    def test_contains_edges(self):
        for ip, expected in [("192.168.0.255", False), ("192.168.1.0", True),
                             ("192.168.1.7", True), ("192.168.1.8", False)]:
            self.assertIs(cidr_contains("192.168.1.5/29", ip), expected)

    def test_touching_blocks_do_not_overlap(self):
        self.assertFalse(cidrs_overlap("10.0.0.0/25", "10.0.0.128/25"))
        self.assertFalse(cidrs_overlap("10.0.0.128/25", "10.0.0.0/25"))
        self.assertTrue(cidrs_overlap("10.0.0.0/24", "10.0.0.255/32"))
        self.assertTrue(cidrs_overlap("10.0.0.0/32", "10.0.0.9/24"))

    def test_random_against_bit_strings(self):
        rng = random.Random(16)
        for _ in range(2000):
            a, b = random_ip(rng), random_ip(rng)
            if rng.random() < 0.5:
                b = a.rsplit(".", 1)[0] + f".{rng.randrange(256)}"
            p, q = rng.randint(0, 32), rng.randint(0, 32)
            self.assertIs(cidr_contains(f"{a}/{p}", b), bits(a)[:p] == bits(b)[:p])
            m = min(p, q)
            self.assertIs(cidrs_overlap(f"{a}/{p}", f"{b}/{q}"), bits(a)[:m] == bits(b)[:m])

    def test_bad_input(self):
        for call in (lambda: cidr_bounds("10.0.0.0"), lambda: cidr_contains("10.0.0.0/8", "10.0.0"),
                     lambda: cidrs_overlap("10.0.0.0/33", "10.0.0.0/8")):
            with self.assertRaises(ValueError):
                call()


class RangeToBlocks(unittest.TestCase):
    def test_examples(self):
        self.assertEqual(range_to_cidrs("10.0.0.1", "10.0.0.6"),
                         ["10.0.0.1/32", "10.0.0.2/31", "10.0.0.4/31", "10.0.0.6/32"])
        self.assertEqual(range_to_cidrs("10.0.0.0", "10.0.0.6"),
                         ["10.0.0.0/30", "10.0.0.4/31", "10.0.0.6/32"])

    def test_edges(self):
        self.assertEqual(range_to_cidrs("0.0.0.0", TOP), ["0.0.0.0/0"])
        self.assertEqual(range_to_cidrs("0.0.0.0", "0.0.0.0"), ["0.0.0.0/32"])
        self.assertEqual(range_to_cidrs(TOP, TOP), [TOP + "/32"])
        self.assertEqual(range_to_cidrs("128.0.0.0", TOP), ["128.0.0.0/1"])
        self.assertEqual(len(range_to_cidrs("0.0.0.1", "255.255.255.254")), 62)
        with self.assertRaises(ValueError):
            range_to_cidrs("10.0.0.2", "10.0.0.1")

    def test_every_small_range_is_exact_and_shortest(self):
        # best[n] is the least number of blocks for the n offsets before stop.
        for first in range(32):
            best = {first: 0}
            for stop in range(first + 1, 33):
                best[stop] = min(best[stop - size] + 1 for size in (1, 2, 4, 8, 16, 32)
                                 if stop - size >= first and (stop - size) % size == 0)
                blocks = range_to_cidrs(f"10.0.0.{first}", f"10.0.0.{stop - 1}")
                covered = [str(ip) for block in blocks for ip in ipaddress.ip_network(block)]
                self.assertEqual(covered, [f"10.0.0.{n}" for n in range(first, stop)])
                self.assertEqual(len(blocks), best[stop])

    def test_alignment_larger_than_the_rest_of_the_range(self):
        self.assertEqual(range_to_cidrs("10.0.0.0", "10.0.0.2"), ["10.0.0.0/31", "10.0.0.2/32"])
        self.assertEqual(range_to_cidrs("0.0.0.0", "0.0.0.4"), ["0.0.0.0/30", "0.0.0.4/32"])
        self.assertEqual(range_to_cidrs("128.0.0.0", TOP), ["128.0.0.0/1"])

    def test_random_wide_ranges_against_library(self):
        rng = random.Random(17)
        for _ in range(500):
            low, high = sorted(ipaddress.IPv4Address(random_ip(rng)) for _ in range(2))
            self.assertEqual(range_to_cidrs(str(low), str(high)),
                             [str(n) for n in ipaddress.summarize_address_range(low, high)])


class IPv6(unittest.TestCase):
    def test_short_and_full_forms(self):
        for text, short, full in [
            ("::", "::", ":".join(["0000"] * 8)),
            ("2001:DB8:0:0:1:0:0:1", "2001:db8::1:0:0:1", "2001:0db8:0000:0000:0001:0000:0000:0001"),
            ("1:0:2:3:4:5:6:7", "1:0:2:3:4:5:6:7", "0001:0000:0002:0003:0004:0005:0006:0007"),
            ("1::", "1::", "0001" + ":0000" * 7),
            ("1:0:0:2:0:0:0:3", "1:0:0:2::3", "0001:0000:0000:0002:0000:0000:0000:0003"),
            ("::2:3:4:5:6:7:8", "0:2:3:4:5:6:7:8", "0000:0002:0003:0004:0005:0006:0007:0008"),
        ]:
            self.assertEqual(next(IPV6Iterator(text)), short)
            self.assertEqual(expand_ipv6(text), full)

    def test_small_blocks(self):
        self.assertEqual(list(IPV6Iterator("2001:db8::ffff/127", True)),
                         ["2001:db8::ffff", "2001:db8::fffe"])
        self.assertEqual(list(IPV6Iterator("2001:db8::ffff/127")), ["2001:db8::ffff"])
        self.assertEqual(list(IPV6Iterator("::5/128")), ["::5"])
        self.assertEqual(list(IPV6Iterator("::5/126", True)), ["::5", "::4"])

    def test_ends_carry_and_whole_space(self):
        top = ":".join(["ffff"] * 8)
        self.assertEqual(list(IPV6Iterator(top)), [top])
        self.assertEqual(list(IPV6Iterator("::1/0", True)), ["::1", "::"])
        self.assertEqual(IPV6Iterator("1::ffff:ffff").next_batch(2), ["1::ffff:ffff", "1::1:0:0"])
        self.assertEqual(list(IPV6Iterator("::7/0", step=2**127)), ["::7", "8000::7"])

    def test_bad_text(self):
        for text in ["", ":", ":::", "1::2::3", "1:2:3:4:5:6:7", "1:2:3:4:5:6:7:8:9",
                     "1::2:3:4:5:6:7:8", "12345::", "g::", ":1:2:3:4:5:6:7", "1:2:3:4:5:6:7:",
                     "::1%eth0", "::1.2.3.4", " ::1", "::\u0661", "::1/129", "::1/", "::1/-1"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                IPV6Iterator(text)

    def test_random_against_library(self):
        rng = random.Random(18)
        for _ in range(1500):
            # The first group is not zero, which keeps the library from using
            # a dotted IPv4 tail in its output.
            groups = [rng.randrange(1, 65536)] + [
                rng.choice([0, 0, 1, 65535, rng.randrange(65536)]) for _ in range(7)]
            seed = int.from_bytes(b"".join(g.to_bytes(2, "big") for g in groups), "big")
            address, prefix = ipaddress.IPv6Address(seed), rng.choice([0, 64, 120, 126, 127, 128])
            self.assertEqual(expand_ipv6(str(address)), address.exploded)
            network = ipaddress.ip_network(f"{address}/{prefix}", strict=False)
            for reverse, sign in ((False, 1), (True, -1)):
                expected = []
                for k in range(6):
                    value = seed + sign * k
                    if not int(network[0]) <= value <= int(network[-1]):
                        break
                    expected.append(str(ipaddress.IPv6Address(value)))
                walk = IPV6Iterator(f"{address.exploded.upper()}/{prefix}", reverse)
                self.assertEqual(walk.next_batch(6), expected)


if __name__ == "__main__":
    unittest.main()
