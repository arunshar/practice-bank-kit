"""Tests for d014. Every import from the solution uses a public name."""

import random
import unittest

from solution import (
    HashRingBalancer,
    LoadBalancer,
    ProductionBalancer,
    RoundRobinBalancer,
    ascii_sum,
    run_commands,
)

SOURCE_SCRIPT = [
    "10", "ADD a", "ADD b", "RR", "RR", "GET x", "GET zz",
    "REMOVE a", "RR", "GET x", "RR",
]


def script(*commands):
    return [str(len(commands)), *commands]


def brute_force(commands, advance_when_empty=False):
    """Plain list for the order, and a full sort for every GET."""
    servers, counter, output = [], 0, []
    for command in commands:
        parts = command.split()
        if parts[0] == "ADD":
            servers.append(parts[1])
        elif parts[0] == "REMOVE":
            servers.remove(parts[1])
        elif parts[0] == "RR":
            if servers:
                output.append(servers[counter % len(servers)])
            else:
                output.append("NONE")
            if servers or advance_when_empty:
                counter += 1
        else:
            ring = sorted((sum(map(ord, s)), s) for s in servers)
            target = sum(map(ord, parts[1]))
            later = [s for h, s in ring if h >= target]
            output.append(later[0] if later else ring[0][1] if ring else "NONE")
    return output


def random_commands(rng, names, length, add_weight):
    live, commands = [], []
    for _ in range(length):
        roll = rng.random()
        idle = [n for n in names if n not in live]
        if roll < add_weight and idle:
            live.append(rng.choice(idle))
            commands.append("ADD " + live[-1])
        elif roll < 0.5 and live:
            commands.append("REMOVE " + live.pop(rng.randrange(len(live))))
        elif roll < 0.75:
            commands.append("RR")
        else:
            commands.append("GET " + rng.choice(names))
    return commands


class ExampleTests(unittest.TestCase):
    def test_source_example_with_all_seven_lines(self):
        self.assertEqual(run_commands(SOURCE_SCRIPT), ["a", "b", "a", "a", "b", "b", "b"])

    def test_source_example_starts_with_the_six_printed_lines(self):
        self.assertEqual(run_commands(SOURCE_SCRIPT)[:6], ["a", "b", "a", "a", "b", "b"])

    def test_own_example_collision_and_exact_hit(self):
        lines = script("ADD ca", "ADD ac", "ADD bb", "GET bb", "REMOVE ac", "GET bb", "GET bc")
        self.assertEqual(run_commands(lines), ["ac", "bb", "bb"])

    def test_own_example_empty_and_readd(self):
        lines = script("RR", "GET k", "ADD a", "ADD b", "REMOVE a", "ADD a", "RR", "RR")
        self.assertEqual(run_commands(lines), ["NONE", "NONE", "b", "a"])


class RoundRobinTests(unittest.TestCase):
    def test_empty_request_leaves_the_counter_alone_by_default(self):
        balancer = RoundRobinBalancer()
        self.assertIsNone(balancer.next_server())
        balancer.add("a")
        balancer.add("b")
        self.assertEqual(balancer.next_server(), "a")

    def test_empty_request_can_advance_the_counter(self):
        balancer = RoundRobinBalancer(advance_when_empty=True)
        self.assertIsNone(balancer.next_server())
        balancer.add("a")
        balancer.add("b")
        self.assertEqual(balancer.next_server(), "b")

    def test_counter_is_not_reset_by_membership_changes(self):
        balancer = RoundRobinBalancer()
        for name in ("a", "b", "c"):
            balancer.add(name)
        self.assertEqual([balancer.next_server() for _ in range(4)], ["a", "b", "c", "a"])
        balancer.remove("b")  # p is 4 and the order is a, c.
        self.assertEqual([balancer.next_server() for _ in range(3)], ["a", "c", "a"])
        balancer.add("d")  # p is 7 and the order is a, c, d.
        self.assertEqual([balancer.next_server() for _ in range(3)], ["c", "d", "a"])

    def test_every_size_cycles_in_order(self):
        for size in range(1, 40):
            balancer = RoundRobinBalancer()
            names = [f"s{i}" for i in range(size)]
            for name in names:
                balancer.add(name)
            self.assertEqual([balancer.next_server() for _ in range(2 * size)], names * 2)

    def test_removal_down_to_one_server_from_each_end(self):
        for size in (2, 16, 17, 18, 33, 64):
            for reverse in (False, True):
                balancer = RoundRobinBalancer()
                names = [f"s{i}" for i in range(size)]
                for name in names:
                    balancer.add(name)
                while len(names) > 1:
                    balancer.remove(names.pop(-1 if reverse else 0))
                    turns = [balancer.next_server() for _ in names]
                    start = names.index(turns[0])
                    self.assertEqual(turns, names[start:] + names[:start])

    def test_mass_removal_keeps_order(self):
        balancer = RoundRobinBalancer()
        names = [f"s{i}" for i in range(500)]
        for name in names:
            balancer.add(name)
        for i in range(500):
            if i % 7:
                balancer.remove(names[i])
        kept = names[::7]
        self.assertEqual(len(balancer), len(kept))
        self.assertEqual([balancer.next_server() for _ in kept], kept)
        balancer.add("late")
        self.assertEqual(len(balancer), len(kept) + 1)


class HashRingTests(unittest.TestCase):
    def test_ascii_sum(self):
        self.assertEqual(ascii_sum("a"), 97)
        self.assertEqual(ascii_sum("zz"), 244)

    def test_equal_hash_belongs_to_that_server_and_one_more_moves_on(self):
        ring = HashRingBalancer()
        ring.add("b")
        ring.add("d")
        self.assertEqual(ring.server_for("a"), "b")
        self.assertEqual(ring.server_for("b"), "b")
        self.assertEqual(ring.server_for("c"), "d")
        self.assertEqual(ring.server_for("d"), "d")
        self.assertEqual(ring.server_for("e"), "b")

    def test_only_smallest_id_answers_in_a_collision(self):
        ring = HashRingBalancer()
        for name in ("bb", "ca", "ac"):
            ring.add(name)
        answers = []
        while len(ring):
            answers.append(ring.server_for("A"))
            ring.remove(answers[-1])
        self.assertEqual(answers, ["ac", "bb", "ca"])
        self.assertIsNone(ring.server_for("A"))

    def test_removing_a_hidden_server_then_the_visible_one(self):
        ring = HashRingBalancer()
        for name in ("ac", "bb", "ca"):
            ring.add(name)
        ring.remove("bb")
        self.assertEqual(ring.server_for("A"), "ac")
        ring.remove("ac")
        self.assertEqual(ring.server_for("A"), "ca")
        ring.add("bb")
        self.assertEqual(ring.server_for("A"), "bb")

    def test_churn_inside_one_collision_group(self):
        ring = HashRingBalancer()
        ring.add("ac")
        ring.add("ca")
        for _ in range(200):
            ring.add("bb")
            ring.remove("bb")
        self.assertEqual(ring.server_for("A"), "ac")
        ring.remove("ac")
        self.assertEqual(ring.server_for("A"), "ca")

    def test_server_returns_while_its_old_entry_is_hidden(self):
        ring = HashRingBalancer()
        for name in ("ac", "bb", "ca"):
            ring.add(name)
        for _ in range(3):
            ring.remove("bb")
            ring.add("bb")
        ring.remove("ac")
        self.assertEqual(ring.server_for("A"), "bb")
        ring.remove("bb")
        self.assertEqual(ring.server_for("A"), "ca")
        self.assertEqual(len(ring), 1)

    def test_membership_change_moves_only_the_needed_keys(self):
        rng = random.Random(5)
        keys = [chr(c) for c in range(33, 127)] + ["zz", "ab", "!!"]
        ring = HashRingBalancer()
        for name in rng.sample("abcdefghijklmnopqrstuvwxyz", 12):
            ring.add(name)
        before = {k: ring.server_for(k) for k in keys}
        ring.add("ZA")
        for key in keys:
            self.assertIn(ring.server_for(key), (before[key], "ZA"))
        ring.remove("ZA")
        self.assertEqual({k: ring.server_for(k) for k in keys}, before)


class ValidationTests(unittest.TestCase):
    def test_bad_ids_and_keys(self):
        for bad in ("", "a b", "\t", "caf\u00e9", "\x7f", "x" * 101):
            for make in (LoadBalancer, RoundRobinBalancer, HashRingBalancer, ProductionBalancer):
                with self.subTest(bad=bad, make=make.__name__), self.assertRaises(ValueError):
                    make().add(bad)
            for make in (LoadBalancer, HashRingBalancer, ProductionBalancer):
                with self.subTest(key=bad, make=make.__name__), self.assertRaises(ValueError):
                    make().server_for(bad)

    def test_length_limits_are_inclusive(self):
        balancer = LoadBalancer()
        balancer.add("~" * 100)
        balancer.add("!")
        self.assertEqual(balancer.server_for("~" * 100), "~" * 100)
        self.assertEqual(balancer.server_for("!"), "!")

    def test_duplicate_add_and_missing_remove(self):
        for make in (LoadBalancer, RoundRobinBalancer, HashRingBalancer, ProductionBalancer):
            with self.subTest(make=make.__name__):
                balancer = make()
                with self.assertRaises(ValueError):
                    balancer.remove("a")
                balancer.add("a")
                with self.assertRaises(ValueError):
                    balancer.add("a")
                balancer.remove("a")
                with self.assertRaises(ValueError):
                    balancer.remove("a")

    def test_failed_calls_change_nothing(self):
        balancer = LoadBalancer()
        balancer.add("a")
        for call, argument in ((balancer.add, "a"), (balancer.remove, "b"), (balancer.add, "")):
            with self.assertRaises(ValueError):
                call(argument)
        self.assertEqual(len(balancer), 1)
        self.assertEqual(balancer.next_server(), "a")
        self.assertEqual(balancer.server_for("z"), "a")

    def test_malformed_scripts(self):
        bad_scripts = [
            [], [""], ["x"], ["-1", "RR"], ["0"], ["\u0661", "RR"], ["\u00b2", "RR", "RR"],
            ["2", "RR"], ["1", "RR", "RR"], ["1", ""], ["1", "rr"], ["1", "RR a"],
            ["1", "ADD"], ["1", "ADD a b"], ["1", "GET"], ["1", "REMOVE a"], ["1", "PUT a"],
            ["1", "ADD\u00a0a"], ["1", "ADD a\x1c"], ["1", "GET \u3000k"],
        ]
        for lines in bad_scripts:
            with self.subTest(lines=lines), self.assertRaises(ValueError):
                run_commands(lines)

    def test_newlines_and_trailing_blanks_are_accepted(self):
        self.assertEqual(run_commands(["2\n", "ADD a\n", "RR\r\n", "\n"]), ["a"])


class ProductionTests(unittest.TestCase):
    def test_empty_then_one_server(self):
        balancer = ProductionBalancer()
        self.assertIsNone(balancer.server_for("k"))
        balancer.add("a")
        self.assertEqual({balancer.server_for(f"k{i}") for i in range(50)}, {"a"})
        balancer.remove("a")
        self.assertIsNone(balancer.server_for("k"))

    def test_order_of_adds_does_not_matter(self):
        names = [f"s{i}" for i in range(8)]
        first, second = ProductionBalancer(), ProductionBalancer()
        for name in names:
            first.add(name)
        for name in reversed(names):
            second.add(name)
        for i in range(300):
            self.assertEqual(first.server_for(f"k{i}"), second.server_for(f"k{i}"))

    def test_membership_change_moves_only_the_needed_keys(self):
        balancer = ProductionBalancer()
        for i in range(8):
            balancer.add(f"s{i}")
        before = {f"k{i}": balancer.server_for(f"k{i}") for i in range(1000)}
        balancer.remove("s3")
        for key, owner in before.items():
            if owner == "s3":
                self.assertNotEqual(balancer.server_for(key), "s3")
            else:
                self.assertEqual(balancer.server_for(key), owner)
        balancer.add("s3")
        self.assertEqual({key: balancer.server_for(key) for key in before}, before)

    def test_every_server_gets_a_fair_share(self):
        def largest_share(balancer):
            for i in range(10):
                balancer.add(f"s{i}")
            counts = {}
            for i in range(5000):
                owner = balancer.server_for(f"k{i}")
                counts[owner] = counts.get(owner, 0) + 1
            return max(counts.values()) / 500  # 1.0 is a perfect spread.

        share = largest_share(ProductionBalancer())
        self.assertLess(share, 1.5)
        self.assertGreater(largest_share(HashRingBalancer()), share)


class RandomizedTests(unittest.TestCase):
    def test_matches_brute_force(self):
        rng = random.Random(14)
        small = ["a", "b", "ab", "ba", "ac", "bb", "ca", "~~", "!", "NONE"]
        large = [f"n{i}" for i in range(120)]  # Digit sums create many collisions.
        for trial in range(300):
            names = small if trial % 3 else large
            commands = random_commands(rng, names, rng.randint(1, 250), rng.choice([0.2, 0.3, 0.45]))
            for flag in (False, True):
                with self.subTest(trial=trial, flag=flag):
                    self.assertEqual(
                        run_commands(script(*commands), advance_when_empty=flag),
                        brute_force(commands, flag),
                    )

    def test_large_script_finishes(self):
        count = 30000
        commands = [f"ADD s{i}" for i in range(count)]
        commands += [f"REMOVE s{i}" for i in range(count - 1, 0, -1)]
        commands += ["RR", "GET zzz"]
        self.assertEqual(run_commands(script(*commands)), ["s0", "s0"])


if __name__ == "__main__":
    unittest.main()
