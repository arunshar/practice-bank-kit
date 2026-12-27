"""Tests for t005. The brute force below checks every address with the ipaddress module."""

import ipaddress
import random
import unittest

from solution import (
    IpFirewall,
    PreparedFirewall,
    check_firewall,
    check_firewall_cidr,
    cidr_to_range,
    first_matching_rule,
    ip_to_int,
)


def make_rules(*pairs):
    return [{"action": action, "cidr": cidr} for action, cidr in pairs]


def brute_position(rules, address):
    """Position of the first rule whose network holds the address, or None."""
    for position, rule in enumerate(rules):
        if address in ipaddress.ip_network(rule["cidr"], strict=False):
            return position
    return None


def brute_ip(rules, address):
    position = brute_position(rules, address)
    return "DENY" if position is None else rules[position]["action"]


def brute_block(rules, block):
    """Try every address of the block."""
    network = ipaddress.ip_network(block, strict=False)
    return "ALLOW" if all(brute_ip(rules, a) == "ALLOW" for a in network) else "DENY"


BASE = make_rules(
    ("DENY", "255.0.0.8/29"),
    ("ALLOW", "117.145.102.64/30"),
    ("ALLOW", "192.168.0.0/16"),
)

BAD_ADDRESSES = [
    "", "1.2.3", "1.2.3.4.5", "1.2.3.256", "1.2.3.-1", "1..3.4", "a.b.c.d",
    " 1.2.3.4", "1.2.3.4 ", "+1.2.3.4", "01.2.3.4", "1.2.3.\u0664", "1.2.3.\u00b2",
    "1.2.3.1_0", "1.2.3.1000",
]
BAD_PREFIXES = [
    "1.2.3.4/", "1.2.3.4/33", "1.2.3.4/-1", "1.2.3.4/08", "1.2.3.4/a",
    "1.2.3.4/8/8", "1.2.3.4/\u0668", "/8", "1.2.3/8",
]


class ParsingTests(unittest.TestCase):
    def test_ip_to_int(self):
        self.assertEqual(ip_to_int("0.0.0.0"), 0)
        self.assertEqual(ip_to_int("0.0.1.2"), 258)
        self.assertEqual(ip_to_int("1.2.3.4"), 1 * 256**3 + 2 * 256**2 + 3 * 256 + 4)
        self.assertEqual(ip_to_int("255.255.255.255"), 2**32 - 1)

    def test_source_block_sizes(self):
        for prefix, size in [(32, 1), (31, 2), (30, 4), (29, 8), (24, 256)]:
            start, end = cidr_to_range(f"10.0.0.0/{prefix}")
            self.assertEqual(end - start + 1, size)

    def test_source_ranges(self):
        self.assertEqual(cidr_to_range("192.168.1.0/24"),
                         (ip_to_int("192.168.1.0"), ip_to_int("192.168.1.255")))
        self.assertEqual(cidr_to_range("255.0.0.8/29"),
                         (ip_to_int("255.0.0.8"), ip_to_int("255.0.0.15")))

    def test_whole_space_and_single_address(self):
        self.assertEqual(cidr_to_range("9.9.9.9/0"), (0, 2**32 - 1))
        self.assertEqual(cidr_to_range("0.0.0.7"), (7, 7))
        self.assertEqual(cidr_to_range("0.0.0.7/32"), (7, 7))

    def test_extra_low_bits_are_cleared(self):
        self.assertEqual(cidr_to_range("192.168.1.77/24"), cidr_to_range("192.168.1.0/24"))

    def test_bad_text(self):
        for text in BAD_ADDRESSES + [None, 7]:
            with self.subTest(text=text):
                with self.assertRaises(ValueError):
                    ip_to_int(text)
                with self.assertRaises(ValueError):
                    cidr_to_range(text)
        for text in BAD_PREFIXES:
            with self.subTest(text=text), self.assertRaises(ValueError):
                cidr_to_range(text)


class SingleAddressTests(unittest.TestCase):
    def check_every_form(self, rules, ip, expected):
        self.assertEqual(check_firewall(rules, ip), expected)
        pairs = [[rule["action"], rule["cidr"]] for rule in rules]
        self.assertIs(IpFirewall(pairs).allowAccess(ip), expected == "ALLOW")
        self.assertEqual(PreparedFirewall(rules).check(ip), expected)

    def test_source_examples(self):
        self.check_every_form(BASE[:2], "255.0.0.10", "DENY")
        self.check_every_form(BASE, "192.168.1.100", "ALLOW")
        self.check_every_form(make_rules(("ALLOW", "10.0.0.0/8")), "192.168.1.1", "DENY")

    def test_block_edges(self):
        rules = make_rules(("ALLOW", "10.0.0.8/29"))
        self.check_every_form(rules, "10.0.0.7", "DENY")
        self.check_every_form(rules, "10.0.0.8", "ALLOW")
        self.check_every_form(rules, "10.0.0.15", "ALLOW")
        self.check_every_form(rules, "10.0.0.16", "DENY")

    def test_order_decides_overlaps(self):
        narrow, wide = ("DENY", "10.1.0.0/16"), ("ALLOW", "10.0.0.0/8")
        self.check_every_form(make_rules(narrow, wide), "10.1.2.3", "DENY")
        self.check_every_form(make_rules(wide, narrow), "10.1.2.3", "ALLOW")
        self.check_every_form(make_rules(narrow, wide), "10.2.0.0", "ALLOW")

    def test_same_block_twice(self):
        allow, deny = ("ALLOW", "10.0.0.0/8"), ("DENY", "10.0.0.0/8")
        self.check_every_form(make_rules(allow, deny), "10.0.0.1", "ALLOW")
        self.check_every_form(make_rules(deny, allow), "10.0.0.1", "DENY")

    def test_empty_rules(self):
        self.check_every_form([], "1.2.3.4", "DENY")

    def test_rule_without_slash(self):
        rules = make_rules(("ALLOW", "1.2.3.4"))
        self.check_every_form(rules, "1.2.3.4", "ALLOW")
        self.check_every_form(rules, "1.2.3.5", "DENY")

    def test_ends_of_the_address_space(self):
        rules = make_rules(("DENY", "0.0.0.0"), ("DENY", "255.255.255.255"), ("ALLOW", "0.0.0.0/0"))
        self.check_every_form(rules, "0.0.0.0", "DENY")
        self.check_every_form(rules, "0.0.0.1", "ALLOW")
        self.check_every_form(rules, "255.255.255.254", "ALLOW")
        self.check_every_form(rules, "255.255.255.255", "DENY")

    def test_first_matching_rule(self):
        self.assertEqual(first_matching_rule(BASE, "255.0.0.10"), 0)
        self.assertEqual(first_matching_rule(BASE, "192.168.1.100"), 2)
        self.assertIsNone(first_matching_rule(BASE, "8.8.8.8"))

    def test_bad_input(self):
        for ip in BAD_ADDRESSES + ["10.0.0.0/8"]:
            with self.subTest(ip=ip):
                with self.assertRaises(ValueError):
                    check_firewall(BASE, ip)
                with self.assertRaises(ValueError):
                    IpFirewall([["ALLOW", "0.0.0.0/0"]]).allowAccess(ip)
                with self.assertRaises(ValueError):
                    PreparedFirewall(BASE).check(ip)

    def test_bad_rules(self):
        for action, cidr in [("allow", "1.2.3.4"), ("", "1.2.3.4"), (None, "1.2.3.4"),
                             ("DENY", "1.2.3.4/33"), ("DENY", "1.2.3")]:
            with self.subTest(action=action, cidr=cidr):
                # The good rule already matches, and the bad one must still be reported.
                rules = make_rules(("ALLOW", "0.0.0.0/0"), (action, cidr))
                with self.assertRaises(ValueError):
                    check_firewall(rules, "9.9.9.9")
                with self.assertRaises(ValueError):
                    check_firewall_cidr(rules, "9.9.9.9/32")
                with self.assertRaises(ValueError):
                    PreparedFirewall(rules)
                with self.assertRaises(ValueError):
                    IpFirewall([[action, cidr]])

    def test_rules_with_a_wrong_shape(self):
        with self.assertRaises(ValueError):
            IpFirewall([["ALLOW"]])
        with self.assertRaises(ValueError):
            IpFirewall([["ALLOW", "1.2.3.4", "extra"]])
        with self.assertRaises(ValueError):
            check_firewall([{"action": "ALLOW"}], "1.2.3.4")
        with self.assertRaises(ValueError):
            check_firewall([{"cidr": "1.2.3.4"}], "1.2.3.4")


class BlockTests(unittest.TestCase):
    def check_both(self, rules, block, expected):
        self.assertEqual(check_firewall_cidr(rules, block), expected)
        self.assertEqual(PreparedFirewall(rules).check_cidr(block), expected)

    def test_source_examples(self):
        self.check_both(make_rules(("ALLOW", "192.168.0.0/16")), "192.168.1.0/24", "ALLOW")
        self.check_both(make_rules(("DENY", "192.168.1.0/25"), ("ALLOW", "192.168.0.0/16")),
                        "192.168.1.0/24", "DENY")

    def test_gap_in_the_middle(self):
        rules = make_rules(("ALLOW", "192.168.1.0/26"), ("ALLOW", "192.168.1.192/26"))
        self.check_both(rules, "192.168.1.0/24", "DENY")

    def test_missing_first_or_last_address(self):
        rules = make_rules(("ALLOW", "10.0.0.1"), ("ALLOW", "10.0.0.2/31"))
        self.check_both(rules, "10.0.0.0/30", "DENY")
        rules = make_rules(("ALLOW", "10.0.0.0/31"), ("ALLOW", "10.0.0.2"))
        self.check_both(rules, "10.0.0.0/30", "DENY")

    def test_touching_blocks_cover_together(self):
        rules = make_rules(("ALLOW", "10.0.0.128/25"), ("ALLOW", "10.0.0.0/25"))
        self.check_both(rules, "10.0.0.0/24", "ALLOW")

    def test_hidden_deny_has_no_effect(self):
        rules = make_rules(("ALLOW", "10.0.0.0/26"), ("ALLOW", "10.0.0.64/26"),
                           ("DENY", "10.0.0.0/25"), ("ALLOW", "10.0.0.0/24"))
        self.check_both(rules, "10.0.0.0/25", "ALLOW")
        self.check_both(rules, "10.0.0.0/24", "ALLOW")

    def test_deny_outside_the_query(self):
        rules = make_rules(("DENY", "10.0.1.0/24"), ("ALLOW", "10.0.0.0/8"))
        self.check_both(rules, "10.0.0.0/24", "ALLOW")
        self.check_both(rules, "10.0.2.0/24", "ALLOW")
        self.check_both(rules, "10.0.0.0/23", "DENY")

    def test_exact_match_and_empty_rules(self):
        self.check_both(make_rules(("ALLOW", "10.0.0.0/24")), "10.0.0.0/24", "ALLOW")
        self.check_both([], "10.0.0.0/24", "DENY")

    def test_nested_rules_with_expired_ones_inside(self):
        # Later rules expire while an earlier and wider rule still decides, and the reverse.
        rules = make_rules(("ALLOW", "10.0.0.64/27"), ("DENY", "10.0.0.64/26"),
                           ("ALLOW", "10.0.0.0/25"), ("DENY", "10.0.0.0/30"), ("ALLOW", "10.0.0.0/24"))
        for block, expected in [("10.0.0.0/26", "ALLOW"), ("10.0.0.64/27", "ALLOW"),
                                ("10.0.0.64/26", "DENY"), ("10.0.0.96/27", "DENY"),
                                ("10.0.0.128/25", "ALLOW"), ("10.0.0.0/24", "DENY")]:
            self.check_both(rules, block, expected)
            self.assertEqual(brute_block(rules, block), expected)

    def test_query_larger_than_every_rule(self):
        rules = make_rules(("ALLOW", "10.0.0.0/25"), ("ALLOW", "10.0.0.0/24"))
        self.check_both(rules, "10.0.0.0/23", "DENY")
        self.check_both(rules, "0.0.0.0/0", "DENY")

    def test_query_of_one_address(self):
        rules = make_rules(("ALLOW", "10.0.0.5"))
        for block, expected in [("10.0.0.5", "ALLOW"), ("10.0.0.5/32", "ALLOW"),
                                ("10.0.0.4/32", "DENY"), ("10.0.0.6/32", "DENY")]:
            self.check_both(rules, block, expected)

    def test_query_with_extra_low_bits(self):
        self.check_both(make_rules(("ALLOW", "10.0.0.128/25")), "10.0.0.200/24", "DENY")

    def test_whole_address_space(self):
        halves = [("ALLOW", "0.0.0.0/1"), ("ALLOW", "128.0.0.0/1")]
        self.check_both(make_rules(*halves), "0.0.0.0/0", "ALLOW")
        self.check_both(make_rules(("DENY", "255.255.255.255"), *halves), "0.0.0.0/0", "DENY")
        self.check_both(make_rules(*halves, ("DENY", "255.255.255.255")), "0.0.0.0/0", "ALLOW")

    def test_bad_query(self):
        for block in BAD_ADDRESSES + BAD_PREFIXES:
            with self.subTest(block=block):
                with self.assertRaises(ValueError):
                    check_firewall_cidr(BASE, block)
                with self.assertRaises(ValueError):
                    PreparedFirewall(BASE).check_cidr(block)


class RandomizedTests(unittest.TestCase):
    def random_rules(self, rng, base):
        rules = []
        for _ in range(rng.randrange(9)):
            address = ipaddress.ip_address(base + rng.randrange(32))
            prefix = rng.choice([0, 8, 27, 28, 28, 29, 29, 30, 30, 31, 31, 32, 32])
            action = rng.choice(["ALLOW", "ALLOW", "DENY"])
            rules.append({"action": action, "cidr": f"{address}/{prefix}"})
        return rules

    def test_against_brute_force(self):
        rng = random.Random(5)
        answers = {"ALLOW": 0, "DENY": 0}
        for trial in range(400):
            # The three bases are the two ends of the address space and an octet carry.
            base = rng.choice([0, 2**32 - 32, 10 * 2**24 + 240])
            rules = self.random_rules(rng, base)
            prepared = PreparedFirewall(rules)
            class_form = IpFirewall([[r["action"], r["cidr"]] for r in rules])
            for _ in range(4):
                address = ipaddress.ip_address(base + rng.randrange(32))
                ip, expected = str(address), brute_ip(rules, address)
                self.assertEqual(first_matching_rule(rules, ip), brute_position(rules, address))
                self.assertEqual(check_firewall(rules, ip), expected)
                self.assertIs(class_form.allowAccess(ip), expected == "ALLOW")
                self.assertEqual(prepared.check(ip), expected)

                block = f"{ip}/{rng.randint(27, 32)}"
                expected = brute_block(rules, block)
                answers[expected] += 1
                self.assertEqual(check_firewall_cidr(rules, block), expected, (rules, block))
                self.assertEqual(prepared.check_cidr(block), expected, (rules, block))
        self.assertGreater(min(answers.values()), 100)  # both answers are well covered

    def test_many_rules(self):
        # Every even address is allowed and every odd one is denied, except in the last /24.
        rules = make_rules(("ALLOW", "10.0.63.0/24"))
        for number in range(64 * 256):
            action = "DENY" if number % 2 else "ALLOW"
            rules.append({"action": action, "cidr": f"10.0.{number // 256}.{number % 256}"})
        prepared = PreparedFirewall(rules)
        for number in range(63 * 256):
            expected = "DENY" if number % 2 else "ALLOW"
            self.assertEqual(prepared.check(f"10.0.{number // 256}.{number % 256}"), expected)
        self.assertEqual(prepared.check_cidr("10.0.63.0/24"), "ALLOW")
        self.assertEqual(prepared.check_cidr("10.0.62.0/23"), "DENY")
        self.assertEqual(check_firewall_cidr(rules, "10.0.63.0/24"), "ALLOW")
        self.assertEqual(check_firewall_cidr(rules, "10.0.0.0/18"), "DENY")


if __name__ == "__main__":
    unittest.main()
