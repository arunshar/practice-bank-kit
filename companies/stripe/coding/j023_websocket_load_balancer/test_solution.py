"""Tests for j023. They use only the two public functions."""
import random
import time
import unittest

from solution import route_connections, route_new_connections, route_round_robin


def C(name, notebook, user="u"):
    return f"CONNECT,{name},{user},{notebook}"


def D(name):
    return f"DISCONNECT,{name}"


def S(server):
    return f"SHUTDOWN,{server}"


def brute(n, commands, limit=None, policy="fewest", restart=True,
          reuse_target=True, by_first_connect=False):
    """Keep one flat list of [name, user, notebook, server, stamp] and recount every time.

    A moved connection keeps its place in the list, so the list order is the order of
    the original CONNECT commands. The stamp grows with every placement, so it tells
    when a connection reached its server. Server None marks an evicted one.
    """
    rows, lines, down, pointer, clock = [], [], set(), 1, 0
    cap = float("inf") if limit is None else limit

    def load(server):
        return sum(1 for r in rows if r[3] == server)

    def choose(notebook):
        nonlocal pointer
        for r in rows:
            if r[2] == notebook and r[3] is not None:
                return r[3] if load(r[3]) < cap else None
        room = [s for s in range(1, n + 1) if s not in down and load(s) < cap]
        if not room:
            return None
        if policy == "fewest":
            return min(room, key=lambda s: (load(s), s))
        best = min(room, key=lambda s: (s - pointer) % n)
        pointer = 1 if best == n else best + 1
        return best

    for command in commands:
        kind, *rest = command.split(",")
        clock += 1
        if kind == "CONNECT":
            name, user, notebook = rest
            if any(r[0] == name for r in rows):
                continue
            server = choose(notebook)
            if server is not None:
                rows.append([name, user, notebook, server, clock])
                lines.append(f"{name},{user},{server}")
        elif kind == "DISCONNECT":
            rows = [r for r in rows if r[0] != rest[0]]
        else:
            target = int(rest[0])
            if target in down:
                continue
            if not (restart and reuse_target):
                down.add(target)
            moved = [r for r in rows if r[3] == target]
            if not by_first_connect:
                moved.sort(key=lambda r: r[4])
            for r in moved:
                r[3] = None
            for r in moved:
                clock += 1
                r[3], r[4] = choose(r[2]), clock
                if r[3] is not None:
                    lines.append(f"{r[0]},{r[1]},{r[3]}")
            rows = [r for r in rows if r[3] is not None]
            if restart:
                down.discard(target)
    return lines


class Examples(unittest.TestCase):
    def test_example_1_basic(self):
        commands = ["CONNECT,c1,ann,nb1", "CONNECT,c2,bob,nb2",
                    "CONNECT,c3,cat,nb3", "CONNECT,c4,ann,nb4"]
        want = ["c1,ann,1", "c2,bob,2", "c3,cat,3", "c4,ann,1"]
        self.assertEqual(route_new_connections(3, commands), want)
        self.assertEqual(route_round_robin(3, commands), want)

    def test_example_2_disconnect(self):
        commands = ["CONNECT,c1,ann,nbA", "CONNECT,c2,bob,nbB", "CONNECT,c3,cat,nbC",
                    "DISCONNECT,c1", "DISCONNECT,c3", "CONNECT,c4,dan,nbD",
                    "CONNECT,c5,eve,nbE", "DISCONNECT,c9"]
        self.assertEqual(route_connections(2, commands),
                         ["c1,ann,1", "c2,bob,2", "c3,cat,1", "c4,dan,1", "c5,eve,1"])

    def test_example_3_same_notebook(self):
        commands = ["CONNECT,c1,ann,nbA", "CONNECT,c2,bob,nbB", "CONNECT,c3,cat,nbA",
                    "CONNECT,c1,ann,nbA", "CONNECT,c4,dan,nbC"]
        self.assertEqual(route_connections(2, commands),
                         ["c1,ann,1", "c2,bob,2", "c3,cat,1", "c4,dan,2"])

    def test_example_4_notebook_is_freed(self):
        commands = ["CONNECT,c1,ann,nbA", "CONNECT,c2,bob,nbA", "CONNECT,c3,cat,nbB",
                    "DISCONNECT,c1", "DISCONNECT,c2", "CONNECT,c4,dan,nbC",
                    "CONNECT,c5,eve,nbD", "CONNECT,c6,ann,nbA"]
        self.assertEqual(route_connections(2, commands),
                         ["c1,ann,1", "c2,bob,1", "c3,cat,2", "c4,dan,1", "c5,eve,1", "c6,ann,2"])

    def test_example_5_capacity(self):
        commands = ["CONNECT,c1,ann,nbA", "CONNECT,c2,bob,nbA", "CONNECT,c3,cat,nbA",
                    "CONNECT,c4,dan,nbB", "CONNECT,c5,eve,nbC", "CONNECT,c6,fay,nbD",
                    "DISCONNECT,c3"]
        self.assertEqual(route_connections(2, commands, 2),
                         ["c1,ann,1", "c2,bob,1", "c4,dan,2", "c5,eve,2"])

    def test_example_6_shutdown(self):
        commands = ["CONNECT,c1,ann,nbA", "CONNECT,c2,bob,nbB", "CONNECT,c3,cat,nbC",
                    "CONNECT,c4,dan,nbD", "DISCONNECT,c1", "DISCONNECT,c3", "SHUTDOWN,2",
                    "CONNECT,c5,eve,nbE"]
        self.assertEqual(route_connections(2, commands),
                         ["c1,ann,1", "c2,bob,2", "c3,cat,1", "c4,dan,2",
                          "c2,bob,1", "c4,dan,2", "c5,eve,1"])

    def test_example_7_and_variant_3_eviction_order(self):
        commands = [C(f"c{i}", f"nb{i}") for i in range(1, 7)]
        commands += [D("c2"), D("c4"), S(1), S(2)]
        first = ["c1,u,1", "c2,u,2", "c3,u,1", "c4,u,2", "c5,u,1", "c6,u,2",
                 "c1,u,1", "c3,u,1", "c5,u,2"]
        self.assertEqual(route_connections(2, commands), first + ["c6,u,2", "c5,u,2"])
        self.assertEqual(route_connections(2, commands, by_first_connect=True),
                         first + ["c5,u,2", "c6,u,2"])

    def test_variant_2_closed_server(self):
        commands = ["CONNECT,c1,ann,nbA", "CONNECT,c2,bob,nbB", "CONNECT,c3,cat,nbA",
                    "CONNECT,c4,dan,nbC", "SHUTDOWN,1", "CONNECT,c5,eve,nbD"]
        self.assertEqual(route_connections(3, commands, 2, reuse_target=False),
                         ["c1,ann,1", "c2,bob,2", "c3,cat,1", "c4,dan,3", "c1,ann,2", "c5,eve,1"])


class Rules(unittest.TestCase):
    def test_no_commands(self):
        self.assertEqual(route_round_robin(2, []), [])
        self.assertEqual(route_connections(2, []), [])

    def test_part_1_does_not_compare_ids(self):
        self.assertEqual(route_round_robin(2, [C("a", "x"), C("a", "x")]), ["a,u,1", "a,u,2"])

    def test_distinct_notebooks_match_part_1(self):
        commands = [C(f"c{i}", f"nb{i}") for i in range(17)]
        self.assertEqual(route_connections(5, commands), route_round_robin(5, commands))

    def test_repeat_id_is_ignored_even_with_another_notebook(self):
        commands = [C("a", "x"), C("a", "y"), C("b", "y")]
        self.assertEqual(route_connections(2, commands), ["a,u,1", "b,u,2"])

    def test_unknown_disconnect_is_ignored(self):
        commands = [D("ghost"), C("a", "x"), D("a"), D("a"), C("b", "y")]
        self.assertEqual(route_connections(2, commands), ["a,u,1", "b,u,1"])

    def test_notebook_keeps_its_server_until_the_last_connection_leaves(self):
        commands = [C("a", "x"), C("b", "x"), C("c", "y"), D("a"), C("d", "z"), C("e", "x")]
        # After a leaves, the loads are 1 and 1, so d takes server 1. b still ties x to 1.
        self.assertEqual(route_connections(2, commands),
                         ["a,u,1", "b,u,1", "c,u,2", "d,u,1", "e,u,1"])

    def test_capacity_one_and_reuse_of_a_freed_slot(self):
        commands = [C("a", "x"), C("b", "y"), C("c", "z"), D("a"), C("c", "z")]
        self.assertEqual(route_connections(2, commands, 1), ["a,u,1", "b,u,2", "c,u,1"])

    def test_rejected_connection_does_not_tie_its_notebook(self):
        commands = [C("a", "x"), C("b", "y"), C("c", "z"), D("b"), C("d", "w"), D("a"), C("e", "z")]
        self.assertEqual(route_connections(2, commands, 1),
                         ["a,u,1", "b,u,2", "d,u,2", "e,u,1"])

    def test_group_moves_together(self):
        commands = [C("a", "x"), C("b", "x"), C("c", "x"), C("d", "y"), S(1)]
        self.assertEqual(route_connections(3, commands)[-3:], ["a,u,1", "b,u,1", "c,u,1"])
        self.assertEqual(route_connections(3, commands, reuse_target=False)[-3:],
                         ["a,u,3", "b,u,3", "c,u,3"])

    def test_closing_server_is_available_at_once(self):
        commands = [C("a", "x"), C("b", "y"), S(2), S(1)]
        self.assertEqual(route_connections(2, commands),
                         ["a,u,1", "b,u,2", "b,u,2", "a,u,1"])

    def test_the_two_eviction_orders(self):
        commands = [C("a", "x"), C("b", "y"), S(1), S(2)]
        # a moves to server 2 after b arrived there, but a connected first.
        start = ["a,u,1", "b,u,2", "a,u,2"]
        self.assertEqual(route_connections(2, commands, reuse_target=False),
                         start + ["b,u,1", "a,u,1"])
        self.assertEqual(
            route_connections(2, commands, reuse_target=False, by_first_connect=True),
            start + ["a,u,1", "b,u,1"])

    def test_reconnected_id_gets_a_new_place_in_the_order(self):
        commands = [C("a", "x"), C("b", "x"), D("a"), C("a", "x"), S(1)]
        for flag in (False, True):
            self.assertEqual(route_connections(2, commands, by_first_connect=flag)[-2:],
                             ["b,u,1", "a,u,1"])

    def test_group_splits_only_by_dropping(self):
        # Server 2 has one free slot, so a fits and b is dropped, although server 3 has
        # room, because the notebook now lives on server 2.
        commands = [C("a", "x"), C("b", "x"), C("c", "y"), C("d", "z"), C("e", "z"), S(1),
                    C("b", "x"), D("c"), C("b", "x")]
        self.assertEqual(route_connections(3, commands, 2, reuse_target=False),
                         ["a,u,1", "b,u,1", "c,u,2", "d,u,3", "e,u,3", "a,u,2", "b,u,2"])

    def test_later_group_takes_the_room_that_an_earlier_drop_left(self):
        commands = [C("a", "x"), C("p", "q"), C("b", "x"), C("r", "s"), S(1), C("t", "x")]
        # Server 2 is full, so a and b are dropped. Then x is free to start on server 1.
        self.assertEqual(route_connections(2, commands, 2, reuse_target=False),
                         ["a,u,1", "p,u,2", "b,u,1", "r,u,2", "t,u,1"])

    def test_names_are_case_sensitive(self):
        self.assertEqual(route_connections(2, [C("a", "x"), C("A", "X"), D("A"), C("b", "y")]),
                         ["a,u,1", "A,u,2", "b,u,2"])

    def test_single_server_shutdown(self):
        commands = [C("a", "x"), C("b", "y"), S(1), D("a"), C("b", "y")]
        self.assertEqual(route_connections(1, commands), ["a,u,1", "b,u,1", "a,u,1", "b,u,1"])
        self.assertEqual(route_connections(1, commands, reuse_target=False),
                         ["a,u,1", "b,u,1", "b,u,1"])

    def test_shutdown_of_an_empty_server(self):
        self.assertEqual(route_connections(2, [S(2), S(2), C("a", "x"), C("b", "y")]),
                         ["a,u,1", "b,u,2"])

    def test_an_emptied_server_is_offered_again(self):
        commands = [C("a", "x"), C("b", "y"), S(2), D("b"), C("c", "z")]
        for flag in (True, False):
            self.assertEqual(route_connections(2, commands, reuse_target=flag)[-1], "c,u,2")


    def test_look_alike_ids_stay_distinct(self):
        # One notebook id is a single character and the other is a letter plus an accent.
        commands = [C("a", "\u00e9"), C("b", "e\u0301"), C("c", "\u00e9"), D("A")]
        self.assertEqual(route_connections(2, commands), ["a,u,1", "b,u,2", "c,u,1"])

    def test_full_notebook_server_at_every_step(self):
        commands = [C("a", "x"), C("b", "y"), C("c", "x"), C("d", "x"), D("a"), C("d", "x"),
                    C("e", "x")]
        self.assertEqual(route_connections(3, commands, 2),
                         ["a,u,1", "b,u,2", "c,u,1", "d,u,1"])


class VariantRules(unittest.TestCase):
    def test_pointer_differs_from_fewest(self):
        commands = [C("a", "x"), C("b", "y"), D("b"), C("c", "z"), C("d", "x"), C("e", "w")]
        self.assertEqual(route_connections(3, commands, policy="pointer"),
                         ["a,u,1", "b,u,2", "c,u,3", "d,u,1", "e,u,1"])
        self.assertEqual(route_connections(3, commands),
                         ["a,u,1", "b,u,2", "c,u,2", "d,u,1", "e,u,3"])

    def test_pointer_skips_a_full_server(self):
        commands = [C("a", "x"), C("b", "y"), C("c", "z"), D("b"), C("d", "w"), C("e", "v")]
        self.assertEqual(route_connections(3, commands, 1, policy="pointer"),
                         ["a,u,1", "b,u,2", "c,u,3", "d,u,2"])

    def test_permanent_shutdown(self):
        commands = [C("a", "x"), S(1), S(1), C("b", "y"), S(2), C("c", "z")]
        for policy in ("fewest", "pointer"):
            for reuse in (True, False):
                self.assertEqual(
                    route_connections(2, commands, policy=policy, restart=False,
                                      reuse_target=reuse),
                    ["a,u,1", "a,u,2", "b,u,2"])


class BadInput(unittest.TestCase):
    def test_bad_commands(self):
        for command in ["", "PING,a", "connect,a,u,x", "CONNECT,a,u", "CONNECT,a,u,x,y",
                        "CONNECT,,u,x", "CONNECT,a,u, x", "DISCONNECT", "DISCONNECT,a,u",
                        "DISCONNECT,", "SHUTDOWN", "SHUTDOWN,1,2"]:
            with self.subTest(command=command), self.assertRaises(ValueError):
                route_connections(2, [command])

    def test_bad_server_numbers(self):
        for text in ["0", "-1", "3", "+1", "01", "1.0", "x", "\u0661", "\u00b2", "9" * 5000]:
            with self.subTest(text=text[:10]), self.assertRaises(ValueError):
                route_connections(2, [C("a", "x"), f"SHUTDOWN,{text}"])

    def test_part_1_accepts_only_connect(self):
        for route in (route_new_connections, route_round_robin):
            for command in ["DISCONNECT,a", "SHUTDOWN,1", "CONNECT,a,u"]:
                with self.subTest(command=command), self.assertRaises(ValueError):
                    route(2, [command])

    def test_bad_settings(self):
        for n in (0, -1, 1.5, True, None):
            with self.subTest(n=n):
                with self.assertRaises(ValueError):
                    route_round_robin(n, [])
                with self.assertRaises(ValueError):
                    route_new_connections(n, [])
                with self.assertRaises(ValueError):
                    route_connections(n, [])
        for limit in (0, -1, 2.0, True):
            with self.subTest(limit=limit), self.assertRaises(ValueError):
                route_connections(2, [], limit)
        with self.assertRaises(ValueError):
            route_connections(2, [], policy="random")


def random_commands(rng, n):
    commands = []
    for _ in range(rng.randint(0, 40)):
        roll = rng.random()
        if roll < 0.62:
            commands.append(C(f"c{rng.randint(0, 14)}", f"nb{rng.randint(0, 7)}",
                              f"u{rng.randint(0, 3)}"))
        elif roll < 0.86:
            commands.append(D(f"c{rng.randint(0, 14)}"))
        else:
            commands.append(S(rng.randint(1, n)))
    return commands


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(23)
        for trial in range(1200):
            n = rng.randint(1, 5)
            limit = rng.choice([None, 1, 2, 3])
            commands = random_commands(rng, n)
            for policy in ("fewest", "pointer"):
                for restart, reuse in ((True, True), (True, False), (False, True)):
                    for first in (False, True):
                        got = route_connections(
                            n, commands, limit, policy=policy, restart=restart,
                            reuse_target=reuse, by_first_connect=first)
                        want = brute(n, commands, limit, policy, restart, reuse, first)
                        self.assertEqual(got, want, (trial, policy, restart, reuse, first))

    def test_part_1_against_brute_force(self):
        rng = random.Random(5)
        for _ in range(200):
            n = rng.randint(1, 6)
            commands = [C(f"c{i}", f"nb{i}") for i in range(rng.randint(0, 20))]
            self.assertEqual(route_new_connections(n, commands), brute(n, commands))

    def test_main_rules_never_drop_at_shutdown(self):
        rng = random.Random(31)
        for trial in range(1500):
            n = rng.randint(1, 5)
            limit = rng.choice([1, 2, 3, 4])
            commands = random_commands(rng, n)
            where, seen = {}, 0  # connection -> server, rebuilt from the log
            for end, command in enumerate(commands, 1):
                lines = route_connections(n, commands[:end], limit)
                new, seen = lines[seen:], len(lines)
                kind, *rest = command.split(",")
                if kind == "SHUTDOWN":
                    held = [name for name, server in where.items() if server == int(rest[0])]
                    self.assertCountEqual([line.split(",")[0] for line in new], held, trial)
                elif kind == "DISCONNECT":
                    where.pop(rest[0], None)
                for line in new:
                    name, _, server = line.split(",")
                    where[name] = int(server)

    def test_many_servers(self):
        n = 50_000
        commands = [C(f"c{i}", f"nb{i}") for i in range(n)]
        commands += [D(f"c{i}") for i in range(n - 1, n // 2 - 1, -1)]
        commands += [C(f"d{i}", f"new{i}") for i in range(n // 2)]
        start = time.perf_counter()
        lines = route_connections(n, commands)
        self.assertLess(time.perf_counter() - start, 5)
        self.assertEqual(lines[n:], [f"d{i},u,{n // 2 + i + 1}" for i in range(n // 2)])


if __name__ == "__main__":
    unittest.main()
