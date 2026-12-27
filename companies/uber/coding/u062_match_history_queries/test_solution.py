import os
import random
import sqlite3
import tempfile
import unittest
from datetime import datetime, timedelta

from solution import (
    add_match,
    add_player,
    add_tournament,
    change_match_time,
    create_schema,
    head_to_head,
    older_matches,
    recent_matches,
    top_players,
    top_players_with_ties,
    tournament_bracket,
)

PLAYERS = [(1, "Ana"), (2, "Ben"), (3, "Cam"), (4, "Dee")]
TOURNAMENTS = [(10, "Spring Cup", "2026-02-01 09:00:00"),
               (20, "Summer Cup", "2026-05-01 09:00:00")]
# match_id, tournament_id, round_no, match_no, played_at, winner_id, loser_id
MATCHES = [
    (101, 10, 1, 1, "2026-03-01 10:00:00", 1, 2),
    (102, 10, 1, 2, "2026-03-01 11:00:00", 4, 3),
    (103, 10, 2, 1, "2026-03-02 10:00:00", 4, 1),
    (201, 20, 1, 1, "2026-06-01 10:00:00", 1, 3),
    (202, 20, 1, 2, "2026-06-01 10:00:00", 2, 4),
    (203, 20, 2, 1, "2026-06-02 10:00:00", 1, 2),
]
YEAR = ("2026-01-01 00:00:00", "2027-01-01 00:00:00")


def build(players=PLAYERS, tournaments=TOURNAMENTS, matches=MATCHES):
    conn = sqlite3.connect(":memory:")
    create_schema(conn)
    for row in players:
        add_player(conn, *row)
    for row in tournaments:
        add_tournament(conn, *row)
    for row in matches:
        add_match(conn, *row)
    return conn


def plan_of(conn, call):
    """Run call() and return the plan steps of the single query that it sends."""
    seen = []
    conn.set_trace_callback(seen.append)
    call()
    conn.set_trace_callback(None)
    queries = [s for s in seen if s.lstrip().upper().startswith(("SELECT", "WITH"))]
    assert len(queries) == 1, queries
    return [row[3] for row in conn.execute("EXPLAIN QUERY PLAN " + queries[0])]


# Reference answers from plain Python lists.

def slow_history(matches, names, player):
    rows = []
    for match_id, tid, _, _, when, winner, loser in matches:
        if player == winner:
            rows.append((match_id, when, tid, names[tid], loser, "W"))
        elif player == loser:
            rows.append((match_id, when, tid, names[tid], winner, "L"))
    return sorted(rows, key=lambda r: (r[1], r[0]), reverse=True)


def slow_rates(matches, start, end, min_matches):
    rows = []
    for player in {p for m in matches for p in m[5:7]}:
        played = [m for m in matches if player in m[5:7] and start <= m[4] < end]
        wins = sum(m[5] == player for m in played)
        if played and len(played) >= min_matches:
            rows.append((player, wins, len(played), wins / len(played)))
    return sorted(rows, key=lambda r: (-r[3], -r[2], r[0]))


class Case(unittest.TestCase):
    def make(self, *args, **kwargs):
        conn = build(*args, **kwargs)
        self.addCleanup(conn.close)
        return conn


class TestExamples(Case):
    def test_recent_matches(self):
        self.assertEqual(recent_matches(self.make(), 1), [
            (203, "2026-06-02 10:00:00", 20, "Summer Cup", 2, "W"),
            (201, "2026-06-01 10:00:00", 20, "Summer Cup", 3, "W"),
            (103, "2026-03-02 10:00:00", 10, "Spring Cup", 4, "L"),
            (101, "2026-03-01 10:00:00", 10, "Spring Cup", 2, "W"),
        ])

    def test_bracket(self):
        self.assertEqual(tournament_bracket(self.make(), 10), [
            (1, 1, 101, 1, 2, 1), (1, 2, 102, 3, 4, 4), (2, 1, 103, 1, 4, 4)])

    def test_top_players(self):
        conn = self.make()
        self.assertEqual(top_players(conn, *YEAR, 3),
                         [(1, 3, 4, 0.75), (4, 2, 3, 2 / 3), (2, 1, 3, 1 / 3)])
        self.assertEqual(top_players(conn, *YEAR, 3, min_matches=4), [(1, 3, 4, 0.75)])

    def test_variants(self):
        conn = self.make()
        self.assertEqual(
            top_players_with_ties(conn, "2026-03-01 00:00:00", "2026-03-02 00:00:00", 1),
            [(1, 1, 1, 1, 1.0), (1, 4, 1, 1, 1.0)])
        self.assertEqual([r[0] for r in older_matches(conn, 1, "2026-06-01 10:00:00", 201)],
                         [103, 101])
        self.assertEqual(head_to_head(conn, 1, 2), (2, 0))
        self.assertEqual(head_to_head(conn, 2, 1), (0, 2))
        change_match_time(conn, 101, "2026-07-01 08:00:00")
        self.assertEqual([r[0] for r in recent_matches(conn, 1)], [101, 203, 201, 103])


class TestQueries(Case):
    def test_default_limit_is_twenty(self):
        first = datetime(2026, 1, 1)
        matches = [(i, 10, 1, i, str(first + timedelta(hours=i)), 1, 2) for i in range(1, 26)]
        conn = self.make(matches=matches)
        self.assertEqual([r[0] for r in recent_matches(conn, 1)], list(range(25, 5, -1)))
        self.assertEqual(len(recent_matches(conn, 2, 25)), 25)
        self.assertEqual(len(recent_matches(conn, 2, 1)), 1)
        self.assertEqual([r[0] for r in older_matches(conn, 1, matches[5][4], 6)],
                         [5, 4, 3, 2, 1])

    def test_equal_times_put_the_higher_match_id_first(self):
        same = "2026-03-01 10:00:00"
        conn = self.make(matches=[(7, 10, 1, 1, same, 1, 2), (9, 10, 1, 2, same, 3, 1),
                                  (8, 10, 1, 3, same, 1, 4)])
        self.assertEqual([r[0] for r in recent_matches(conn, 1)], [9, 8, 7])
        self.assertEqual([r[0] for r in older_matches(conn, 1, same, 9)], [8, 7])
        self.assertEqual(older_matches(conn, 1, same, 7), [])

    def test_unknown_ids_give_empty_answers(self):
        conn = self.make()
        self.assertEqual(recent_matches(conn, 99), [])
        self.assertEqual(tournament_bracket(conn, 99), [])
        self.assertEqual(head_to_head(conn, 1, 99), (0, 0))

    def test_empty_database(self):
        conn = self.make([], [], [])
        self.assertEqual(top_players(conn, *YEAR, 5), [])
        self.assertEqual(top_players_with_ties(conn, *YEAR, 5), [])

    def test_bracket_order_does_not_follow_ids_or_times(self):
        conn = self.make(matches=[
            (1, 10, 2, 1, "2026-03-01 10:00:00", 4, 1),
            (2, 10, 1, 2, "2026-03-03 10:00:00", 4, 3),
            (3, 10, 1, 1, "2026-03-04 10:00:00", 1, 2)])
        self.assertEqual([r[:3] for r in tournament_bracket(conn, 10)],
                         [(1, 1, 3), (1, 2, 2), (2, 1, 1)])

    def test_range_includes_start_and_excludes_end(self):
        conn = self.make()
        start, end = "2026-03-01 10:00:00", "2026-03-02 10:00:00"
        self.assertEqual(top_players(conn, start, end, 9),
                         [(1, 1, 1, 1.0), (4, 1, 1, 1.0), (2, 0, 1, 0.0), (3, 0, 1, 0.0)])
        self.assertEqual(top_players(conn, start, start, 9), [])

    def test_equal_rates_put_more_matches_first_then_lower_id(self):
        when = "2026-03-01 10:00:00"
        conn = self.make(matches=[(1, 10, 1, 1, when, 4, 1), (2, 10, 1, 2, when, 4, 1),
                                  (3, 10, 1, 3, when, 3, 1), (4, 10, 1, 4, when, 2, 1)])
        self.assertEqual([r[0] for r in top_players(conn, *YEAR, 4)], [4, 2, 3, 1])
        self.assertEqual([r[:2] for r in top_players_with_ties(conn, *YEAR, 2)],
                         [(1, 4), (2, 2), (2, 3)])
        self.assertEqual([r[:2] for r in top_players_with_ties(conn, *YEAR, 4)],
                         [(1, 4), (2, 2), (2, 3), (4, 1)])

    def test_minimum_counts_only_matches_in_the_range(self):
        # Player 1 has four matches in the year and two of them in June.
        conn = self.make()
        june = ("2026-06-01 00:00:00", "2026-07-01 00:00:00")
        self.assertEqual([r[0] for r in top_players(conn, *june, 9, 2)], [1, 2])
        self.assertEqual(top_players(conn, *june, 9, 3), [])


class TestWrites(Case):
    def test_broken_rules_raise_and_store_nothing(self):
        when = "2026-08-01 10:00:00"
        bad = [
            (101, 20, 3, 1, when, 1, 2),        # match id is taken
            (300, 10, 1, 1, when, 1, 2),        # bracket slot is taken
            (300, 99, 1, 1, when, 1, 2),        # unknown tournament
            (300, 20, 3, 1, when, 1, 99),       # unknown loser
            (300, 20, 3, 1, when, 99, 1),       # unknown winner
            (300, 20, 3, 1, when, 1, 1),        # a player against himself
            (300, 20, 0, 1, when, 1, 2),
            (300, 20, 3, -1, when, 1, 2),
            (300, 20, 3, 1, "2026-8-1 10:00:00", 1, 2),
            (300, 20, 3, 1, "2026-02-30 10:00:00", 1, 2),
            (300, 20, 3, 1, None, 1, 2),
            (True, 20, 3, 1, when, 1, 2),
        ]
        conn = self.make()
        before = [recent_matches(conn, p) for p in range(1, 5)], tournament_bracket(conn, 20)
        for row in bad:
            with self.subTest(row=row), self.assertRaises(ValueError):
                add_match(conn, *row)
        after = [recent_matches(conn, p) for p in range(1, 5)], tournament_bracket(conn, 20)
        self.assertEqual(before, after)
        add_match(conn, 300, 20, 3, 1, when, 1, 2)      # the id and the slot are still free
        self.assertEqual(recent_matches(conn, 1)[0][0], 300)

    def test_duplicate_players_and_tournaments(self):
        conn = self.make()
        with self.assertRaises(ValueError):
            add_player(conn, 1, "Eve")
        with self.assertRaises(ValueError):
            add_player(conn, 0, "Eve")
        with self.assertRaises(ValueError):
            add_tournament(conn, 10, "Again", "2026-01-01 00:00:00")
        with self.assertRaises(ValueError):
            add_tournament(conn, 30, "Bad time", "2026-01-01")

    def test_failed_write_keeps_the_callers_open_transaction(self):
        conn = self.make()
        conn.execute("BEGIN")
        add_player(conn, 5, "Eli")
        with self.assertRaises(ValueError):
            add_match(conn, 300, 20, 3, 1, "2026-08-01 10:00:00", 5, 99)
        self.assertTrue(conn.in_transaction)
        add_match(conn, 300, 20, 3, 1, "2026-08-01 10:00:00", 5, 1)
        conn.commit()
        self.assertEqual(recent_matches(conn, 5)[0][0], 300)

    def test_changed_time_reaches_every_query(self):
        conn = self.make()
        change_match_time(conn, 103, "2026-06-01 09:00:00")
        self.assertEqual([r[0] for r in recent_matches(conn, 4)], [202, 103, 102])
        self.assertEqual(top_players(conn, "2026-06-01 09:00:00", "2026-06-01 09:00:01", 9),
                         [(4, 1, 1, 1.0), (1, 0, 1, 0.0)])
        for match_id, when in ((999, "2026-06-01 09:00:00"), (103, "later")):
            with self.assertRaises(ValueError):
                change_match_time(conn, match_id, when)


class TestArguments(Case):
    def test_bad_arguments(self):
        conn = self.make()
        start, end = YEAR
        calls = [
            lambda: recent_matches(conn, 0),
            lambda: recent_matches(conn, 1, 0),
            lambda: recent_matches(conn, 1, -1),      # SQLite reads LIMIT -1 as no limit
            lambda: recent_matches(conn, 1, True),
            lambda: recent_matches(conn, 1, 2 ** 63),
            lambda: tournament_bracket(conn, -10),
            lambda: tournament_bracket(conn, "10"),
            lambda: top_players(conn, start, end, 0),
            lambda: top_players(conn, start, end, 3, 0),
            lambda: top_players(conn, end, start, 3),
            lambda: top_players(conn, "2026-01-01", end, 3),
            lambda: top_players_with_ties(conn, start, end, -1),
            lambda: older_matches(conn, 1, "now", 5),
            lambda: older_matches(conn, 1, start, 0),
            lambda: head_to_head(conn, 1, 1),
        ]
        for i, call in enumerate(calls):
            with self.subTest(call=i), self.assertRaises(ValueError):
                call()


class TestIndexUse(Case):
    """The question asks how the indexes serve each query, so the plans are checked too."""

    def test_no_full_scan(self):
        conn = self.make()
        calls = {
            "recent": lambda: recent_matches(conn, 1),
            "older": lambda: older_matches(conn, 1, "2026-06-01 10:00:00", 201),
            "bracket": lambda: tournament_bracket(conn, 10),
        }
        for name, call in calls.items():
            with self.subTest(query=name):
                plan = plan_of(conn, call)
                self.assertFalse([s for s in plan if s.startswith("SCAN")], plan)
                self.assertFalse([s for s in plan if "TEMP B-TREE" in s], plan)

    def test_time_range_is_a_range_search(self):
        conn = self.make()
        plan = plan_of(conn, lambda: top_players(conn, *YEAR, 3))
        self.assertTrue([s for s in plan if s.startswith("SEARCH") and "<?" in s], plan)


class TestRandom(Case):
    def test_against_plain_python(self):
        rng = random.Random(62)
        base = datetime(2026, 1, 1)
        names = {1: "A", 2: "B", 3: "C"}
        tournaments = [(t, n, "2025-12-01 00:00:00") for t, n in names.items()]
        for _ in range(120):
            count = rng.randint(2, 7)
            ids = rng.sample(range(1, 200), rng.randint(0, 30))
            slots = rng.sample([(t, r, n) for t in names for r in range(1, 5)
                                for n in range(1, 5)], len(ids))
            matches = []
            for match_id, slot in zip(ids, slots):
                when = str(base + timedelta(hours=rng.randint(0, 12)))
                matches.append((match_id, *slot, when, *rng.sample(range(1, count + 1), 2)))
            conn = build([(p, f"P{p}") for p in range(1, count + 1)], tournaments, matches)

            for player in range(1, count + 1):
                history = slow_history(matches, names, player)
                size = rng.randint(1, 6)
                self.assertEqual(recent_matches(conn, player, size), history[:size])
                pages = page = recent_matches(conn, player, size)
                while page and len(pages) <= len(history):   # a repeated row ends the loop
                    page = older_matches(conn, player, page[-1][1], page[-1][0], size)
                    pages = pages + page
                self.assertEqual(pages, history)
                other = player % count + 1
                results = [r[5] for r in history if r[4] == other]
                self.assertEqual(head_to_head(conn, player, other),
                                 (results.count("W"), results.count("L")))

            for tid in names:
                expected = sorted((m[2], m[3], m[0], min(m[5:7]), max(m[5:7]), m[5])
                                  for m in matches if m[1] == tid)
                self.assertEqual(tournament_bracket(conn, tid), expected)

            low, high = sorted(rng.randint(0, 13) for _ in range(2))
            start, end = str(base + timedelta(hours=low)), str(base + timedelta(hours=high))
            k, least = rng.randint(1, 8), rng.randint(1, 4)
            rates = slow_rates(matches, start, end, least)
            self.assertEqual(top_players(conn, start, end, k, least), rates[:k])
            placed = [(1 + sum((o[3], o[2]) > (r[3], r[2]) for o in rates), *r) for r in rates]
            self.assertEqual(top_players_with_ties(conn, start, end, k, least),
                             [r for r in placed if r[0] <= k])
            conn.close()


class TestAdversarial(Case):
    def reopened(self):
        """Return a second connection to a saved copy of the example database."""
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        path = os.path.join(folder.name, "matches.db")
        first, saved = build(), sqlite3.connect(path)
        first.backup(saved)
        first.close()
        saved.close()
        conn = sqlite3.connect(path)
        self.addCleanup(conn.close)
        return conn

    def test_rules_hold_on_a_reopened_database(self):
        conn = self.reopened()
        when = "2026-08-01 10:00:00"
        for row in ((300, 99, 1, 1, when, 1, 2), (300, 20, 3, 1, when, 1, 99)):
            with self.subTest(row=row), self.assertRaises(ValueError):
                add_match(conn, *row)
        self.assertEqual(len(recent_matches(conn, 1)), 4)

    def test_changed_time_reaches_the_copies_on_a_reopened_database(self):
        conn = self.reopened()
        change_match_time(conn, 101, "2026-07-01 08:00:00")
        self.assertEqual([r[0] for r in recent_matches(conn, 1)], [101, 203, 201, 103])

    def test_write_that_cannot_enforce_the_rules_is_refused(self):
        conn = self.reopened()
        conn.execute("PRAGMA foreign_keys = OFF")
        conn.execute("BEGIN")
        with self.assertRaises(RuntimeError):
            add_match(conn, 300, 20, 3, 1, "2026-08-01 10:00:00", 1, 2)
        conn.rollback()
        self.assertEqual(len(recent_matches(conn, 1)), 4)

    def test_equal_fractions_are_equal_rates(self):
        # Player 1 wins 2 of 6 and player 2 wins 1 of 3, so player 1 comes first.
        when = "2026-03-01 10:00:00"
        results = [(1, 3), (1, 3), (3, 1), (3, 1), (3, 1), (3, 1), (2, 4), (4, 2), (4, 2)]
        conn = self.make(matches=[(i, 10, 1, i, when, *pair)
                                  for i, pair in enumerate(results, start=1)])
        rows = [r[:3] for r in top_players(conn, *YEAR, 4)]
        self.assertEqual(rows, [(3, 4, 6), (4, 2, 3), (1, 2, 6), (2, 1, 3)])


if __name__ == "__main__":
    unittest.main()
