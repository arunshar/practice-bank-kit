import io
import math
import random
import unittest
from unittest import mock

from solution import (
    ReleasingRouter,
    Router,
    exact_distance_km,
    haversine_km,
    main,
    run_commands,
)


def vector_km(lat1, lon1, lat2, lon2):
    """Distance from the angle between two 3D unit vectors, without Haversine."""
    def unit(lat, lon):
        p, l = math.radians(lat), math.radians(lon)
        return (math.cos(p) * math.cos(l), math.cos(p) * math.sin(l), math.sin(p))

    u, v = unit(lat1, lon1), unit(lat2, lon2)
    cross = (
        u[1] * v[2] - u[2] * v[1],
        u[2] * v[0] - u[0] * v[2],
        u[0] * v[1] - u[1] * v[0],
    )
    return 6371 * math.atan2(math.hypot(*cross), sum(a * b for a, b in zip(u, v)))


class BruteRouter:
    """Rescans all rows and removes the best remaining row each time."""

    def __init__(self):
        self.rows = []  # [name, lat, lon, capacity, healthy, load]

    def run(self, line):
        cmd, *args = line.split()
        if cmd == "REGISTER":
            name, lat, lon, cap = args[0], float(args[1]), float(args[2]), int(args[3])
            if abs(lat) > 90 or abs(lon) > 180 or cap < 1 or any(r[0] == name for r in self.rows):
                return "ERROR"
            self.rows.append([name, lat, lon, cap, True, 0])
            return "OK"
        if cmd in ("SET_HEALTHY", "RELEASE"):
            for row in self.rows:
                if row[0] == args[0]:
                    if cmd == "SET_HEALTHY":
                        row[4] = args[1] == "true"
                        return "OK"
                    if row[5] > 0:
                        row[5] -= 1
                        return "OK"
            return "ERROR"
        nums = [float(x) for x in args]
        if any(abs(x) > 90 for x in nums[0::2]) or any(abs(x) > 180 for x in nums[1::2]):
            return "ERROR"
        if cmd == "DISTANCE":
            return str(round(vector_km(*nums)))
        left = [r for r in self.rows if r[4]]
        order = []
        while left:
            best = left[0]
            for row in left[1:]:
                a = round(vector_km(*nums, row[1], row[2]))
                b = round(vector_km(*nums, best[1], best[2]))
                if a < b or (a == b and row[0] < best[0]):
                    best = row
            order.append(best)
            left.remove(best)
        names = ",".join(r[0] for r in order)
        for row in order:
            if row[5] < row[3]:
                row[5] += 1
                return f"{row[0]} {round(vector_km(*nums, row[1], row[2]))} {names}"
        return "None " + names


class SourceExamples(unittest.TestCase):
    def test_first_example(self):
        cases = [
            ("REGISTER us-west 38 -122 100", "OK"),
            ("REGISTER us-east 41 -74 150", "OK"),
            ("REGISTER us-west 50 -100 50", "ERROR"),
            ("REGISTER invalid-node 91 0 100", "ERROR"),
            ("REGISTER invalid-cap 0 0 0", "ERROR"),
            ("SET_HEALTHY us-east false", "OK"),
            ("SET_HEALTHY fake-node true", "ERROR"),
            ("DISTANCE 38 -122 41 -74", "4080"),
            ("DISTANCE 0 0 0 0", "0"),
            ("DISTANCE 91 0 0 0", "ERROR"),
        ]
        self.assertEqual(run_commands([c for c, _ in cases]), [e for _, e in cases])

    def test_route_walkthrough(self):
        out = run_commands([
            "REGISTER node-A 0 0 1",
            "REGISTER node-B 0 0 1",
            "REGISTER node-C 10 10 100",
            "SET_HEALTHY node-C false",
            "ROUTE 0 0",
            "ROUTE 0 0",
            "ROUTE 0 0",
        ])
        self.assertEqual(out, [
            "OK", "OK", "OK", "OK",
            "node-A 0 node-A,node-B",
            "node-B 0 node-A,node-B",
            "None node-A,node-B",
        ])


class Part1(unittest.TestCase):
    def test_coordinate_edges_are_inclusive(self):
        good = ["90 180", "-90 -180", "90.0 -180.0", "-90 180"]
        bad = ["90.001 0", "-90.001 0", "0 180.001", "0 -180.001"]
        for i, point in enumerate(good):
            self.assertEqual(Router().execute(f"REGISTER g{i} {point} 1"), "OK", point)
        for point in bad:
            self.assertEqual(Router().execute(f"REGISTER b {point} 1"), "ERROR", point)
            self.assertEqual(Router().execute(f"ROUTE {point}"), "ERROR", point)
            self.assertEqual(Router().execute(f"DISTANCE {point} 0 0"), "ERROR", point)
            self.assertEqual(Router().execute(f"DISTANCE 0 0 {point}"), "ERROR", point)

    def test_capacity_edges(self):
        self.assertEqual(run_commands(["REGISTER a 0 0 1", "REGISTER b 0 0 -1"]), ["OK", "ERROR"])

    def test_rejected_register_changes_nothing(self):
        out = run_commands([
            "REGISTER a 95 0 5",      # rejected, so the name stays free
            "REGISTER a 10 0 1",
            "ROUTE 10 0",
            "REGISTER a 0 0 50",      # rejected, so place, capacity and load stay
            "ROUTE 10 0",
        ])
        self.assertEqual(out, ["ERROR", "OK", "a 0 a", "ERROR", "None a"])

    def test_names_are_case_sensitive(self):
        self.assertEqual(run_commands(["REGISTER a 0 0 1", "REGISTER A 0 0 1", "ROUTE 0 0"]),
                         ["OK", "OK", "A 0 A,a"])

    def test_load_survives_health_changes(self):
        out = run_commands([
            "REGISTER a 0 0 1", "ROUTE 0 0",
            "SET_HEALTHY a false", "SET_HEALTHY a true", "ROUTE 0 0",
        ])
        self.assertEqual(out, ["OK", "a 0 a", "OK", "OK", "None a"])

    def test_setting_the_same_health_is_ok(self):
        self.assertEqual(run_commands(["REGISTER a 0 0 1", "SET_HEALTHY a true"]), ["OK", "OK"])


class Part2(unittest.TestCase):
    def test_reference_values(self):
        half_turn = round(math.pi * 6371)
        cases = [
            ((0, 0, 0, 180), half_turn),
            ((90, 0, -90, 0), half_turn),
            ((0, 0, 0, 90), 10008),
            ((0, 179, 0, -179), 222),       # the short way over the date line
            ((0, 180, 0, -180), 0),         # one meridian with two labels
            ((90, 0, 90, 135), 0),          # every longitude meets at a pole
        ]
        for args, expected in cases:
            self.assertEqual(haversine_km(*args), expected, args)

    def test_airport_sanity_values(self):
        self.assertAlmostEqual(haversine_km(37.62, -122.38, 40.64, -73.78), 4150, delta=15)
        self.assertAlmostEqual(haversine_km(33.94, -118.41, -33.95, 151.18), 12050, delta=20)

    def test_opposite_points_do_not_crash(self):
        # The first pairs push the Haversine term slightly above 1 on IEEE doubles.
        points = [(78.6, -104.0), (2.5, -8.6), (66.2, -4.7), (-44.5, -168.4)]
        points += [(lat / 2, lon / 2) for lat in range(-180, 181, 7) for lon in range(-360, 1, 7)]
        for lat, lon in points:
            self.assertEqual(haversine_km(lat, lon, -lat, round(lon + 180, 1)), 20015)

    def test_short_distances_are_accurate(self):
        km = exact_distance_km(0, 0, 0, 0.00001)
        self.assertAlmostEqual(km, 6371 * math.radians(0.00001), places=12)

    def test_helpers_raise_for_bad_coordinates(self):
        bad = [(91, 0, 0, 0), (0, 181, 0, 0), (0, 0, -91, 0), (0, 0, 0, -181),
               (float("nan"), 0, 0, 0), (0, float("inf"), 0, 0)]
        for args in bad:
            with self.assertRaises(ValueError):
                haversine_km(*args)
            with self.assertRaises(ValueError):
                exact_distance_km(*args)
            self.assertEqual(Router().distance(*args), "ERROR")

    def test_distance_does_not_need_or_change_state(self):
        router = Router()
        self.assertEqual(router.distance(0, 0, 0, 90), "10008")
        self.assertEqual(router.route(0, 0), "None ")


class Part3(unittest.TestCase):
    def test_nearest_first_and_spill_over(self):
        out = run_commands([
            "REGISTER far 0 20 5", "REGISTER near 0 1 2", "REGISTER mid 0 10 1",
            "ROUTE 0 0", "ROUTE 0 0", "ROUTE 0 0", "ROUTE 0 0",
        ])
        self.assertEqual(out[3:], [
            "near 111 near,mid,far",
            "near 111 near,mid,far",
            "mid 1112 near,mid,far",
            "far 2224 near,mid,far",
        ])

    def test_no_healthy_center(self):
        self.assertEqual(run_commands(["ROUTE 0 0"]), ["None "])
        self.assertEqual(
            run_commands(["REGISTER a 0 0 1", "SET_HEALTHY a false", "ROUTE 0 0"])[-1], "None ")

    def test_bad_client_does_not_use_capacity(self):
        out = run_commands(["REGISTER a 0 0 1", "ROUTE 91 0", "ROUTE 0 0"])
        self.assertEqual(out, ["OK", "ERROR", "a 0 a"])

    def test_names_sort_as_text(self):
        out = run_commands(["REGISTER n9 0 0 1", "REGISTER n10 0 0 1", "ROUTE 0 0"])
        self.assertEqual(out[-1], "n10 0 n10,n9")

    def test_equal_rounded_distance_is_a_tie(self):
        # "a" is about 0.33 km away and "b" is at the client, so both print 0.
        setup = ["REGISTER b 0 0 1", "REGISTER a 0 0.003 1", "ROUTE 0 0"]
        self.assertEqual(run_commands(setup)[-1], "a 0 a,b")

    def test_full_center_is_skipped_across_a_health_change(self):
        out = run_commands([
            "REGISTER a 0 0 1", "REGISTER b 0 1 2", "ROUTE 0 0", "SET_HEALTHY a false",
            "ROUTE 0 0", "SET_HEALTHY a true", "ROUTE 0 0", "ROUTE 0 0",
        ])
        self.assertEqual(out[4:], ["b 111 b", "OK", "b 111 a,b", "None a,b"])

    def test_order_belongs_to_each_client(self):
        out = run_commands(["REGISTER a 0 -170 9", "REGISTER b 0 100 9",
                            "ROUTE 0 175", "ROUTE 0 90", "ROUTE -0 175"])
        self.assertEqual(out[2:], ["a 1668 a,b", "b 1112 b,a", "a 1668 a,b"])

    def test_exact_ranking_variant(self):
        setup = ["REGISTER b 0 0 1", "REGISTER a 0 0.003 1", "ROUTE 0 0", "ROUTE 0 0"]
        out = run_commands(setup, Router(exact_ranking=True))
        self.assertEqual(out[-2:], ["b 0 b,a", "a 0 b,a"])
        # Two centers at one point still tie, and the printed number is rounded.
        out = run_commands(["REGISTER y 38 -122 1", "REGISTER x 38 -122 1", "ROUTE 41 -74"],
                           Router(exact_ranking=True))
        self.assertEqual(out[-1], "x 4080 x,y")
        # This distance is about 10007.54 km, so cutting off the fraction would show.
        out = run_commands(["REGISTER q 0 90 1", "ROUTE 0 0"], Router(exact_ranking=True))
        self.assertEqual(out[-1], "q 10008 q")


class Commands(unittest.TestCase):
    def test_malformed_lines_are_errors(self):
        router = Router()
        self.assertEqual(router.execute("REGISTER a 0 0 1"), "OK")
        for line in [
            "", "PING", "register b 0 0 1", "RELEASE a",
            "REGISTER", "REGISTER b 0 0", "REGISTER b 0 0 1 9",
            "REGISTER b x 0 1", "REGISTER b 0 0 1.5", "REGISTER b 0 0 1_0",
            "REGISTER b 0 0 \u0661", "REGISTER b \u0661 0 1",
            "REGISTER b nan 0 1", "REGISTER b 0 inf 1", "REGISTER b 1e1 0 1",
            "SET_HEALTHY a", "SET_HEALTHY a maybe", "SET_HEALTHY a 0", "SET_HEALTHY a true x",
            "DISTANCE 0 0 0", "DISTANCE 0 0 0 0 0", "DISTANCE 0 0 0 .",
            "ROUTE", "ROUTE 0", "ROUTE 0 0 0", "ROUTE 0 zero",
        ]:
            self.assertEqual(router.execute(line), "ERROR", line)
        # None of those lines changed the health, the load or the registry.
        self.assertEqual(router.execute("ROUTE 0 0"), "a 0 a")

    def test_accepted_spellings(self):
        out = run_commands(["  REGISTER   a  +0.5 -.5  +1 \n", "SET_HEALTHY a FALSE", "ROUTE 0 0"])
        self.assertEqual(out, ["OK", "OK", "None "])

    def test_blank_lines_are_skipped(self):
        self.assertEqual(run_commands(["", "  \n", "DISTANCE 0 0 0 0"]), ["0"])
        self.assertEqual(run_commands([]), [])

    def test_each_run_starts_empty(self):
        self.assertEqual(run_commands(["REGISTER a 0 0 1"]), ["OK"])
        self.assertEqual(run_commands(["REGISTER a 0 0 1"]), ["OK"])

    def test_main_reads_stdin(self):
        text = "REGISTER a 0 0 1\nROUTE 0 0\nROUTE 0 0\nBAD\n"
        with mock.patch("sys.stdin", io.StringIO(text)), \
                mock.patch("sys.stdout", new_callable=io.StringIO) as out:
            main()
        self.assertEqual(out.getvalue(), "OK\na 0 a\nNone a\nERROR\n")


class AdversarialInput(unittest.TestCase):
    def test_huge_and_signed_zero_numbers(self):
        huge = "9" * 400  # float() turns this into infinity
        router = Router()
        for line in [f"REGISTER a {huge} 0 1", f"REGISTER a 0 -{huge} 1", f"ROUTE {huge} 0",
                     "REGISTER a 0 0 -0", "REGISTER a 0 0 +0", "ROUTE \uff10 0"]:
            self.assertEqual(router.execute(line), "ERROR", line[:30])
        self.assertEqual(router.execute("REGISTER a -0 -0 1"), "OK")
        self.assertEqual(router.execute("ROUTE +0 0"), "a 0 a")

    def test_one_slot_of_a_large_capacity_at_a_time(self):
        lines = [f"REGISTER a 0 0 {10 ** 30}", "REGISTER b 0 1 1"] + ["ROUTE 0 1"] * 3
        self.assertEqual(run_commands(lines)[2:], ["b 0 b,a", "a 111 b,a", "a 111 b,a"])


class Release(unittest.TestCase):
    def test_release_frees_one_slot(self):
        out = run_commands([
            "RELEASE a", "REGISTER a 0 0 1", "RELEASE a", "ROUTE 0 0", "ROUTE 0 0",
            "SET_HEALTHY a false", "RELEASE a", "SET_HEALTHY a true", "ROUTE 0 0",
            "RELEASE", "RELEASE a a",
        ], ReleasingRouter())
        self.assertEqual(out, [
            "ERROR", "OK", "ERROR", "a 0 a", "None a",
            "OK", "OK", "OK", "a 0 a", "ERROR", "ERROR",
        ])


class Randomized(unittest.TestCase):
    def test_against_brute_force(self):
        rng = random.Random(5005)
        for _ in range(250):
            # A small grid makes ties, repeats and full centers common.
            span = rng.choice([1, 5, 95])
            names = [f"dc{i}" for i in range(rng.randint(1, 12))]

            def point():
                return f"{rng.randint(-span, span)} {rng.randint(-2 * span, 2 * span)}"

            brute, router = BruteRouter(), ReleasingRouter()
            for _ in range(60):
                name = rng.choice(names)
                line = rng.choice([
                    f"REGISTER {name} {point()} {rng.randint(0, 3)}",
                    f"SET_HEALTHY {name} {rng.choice(['true', 'true', 'false'])}",
                    f"DISTANCE {point()} {point()}",
                    f"RELEASE {name}",
                    f"ROUTE {point()}",
                    f"ROUTE {point()}",
                ])
                self.assertEqual(router.execute(line), brute.run(line), line)


if __name__ == "__main__":
    unittest.main()
