"""Schema and queries for tournament match records, written in SQL and run through sqlite3."""
from __future__ import annotations

import datetime as dt
import sqlite3
from contextlib import contextmanager
from typing import Iterator

# Every time is UTC text in the form YYYY-MM-DD HH:MM:SS, so text order is time order.
#
# A match has two rows in match_players, one from each player's side. Four rules keep the
# two rows consistent:
#   - UNIQUE (match_id, is_win) allows at most one winner and one loser per match.
#   - The (match_id, opponent_id) key says that the opponent has a row in the same match.
#   - The CHECK stops a player from being his or her own opponent.
#   - The (match_id, played_at) key ties the copied time to the time in matches.
_SCHEMA = """
PRAGMA foreign_keys = ON;   -- not saved in the file, so every write checks it again

CREATE TABLE players (
    player_id INTEGER PRIMARY KEY,
    name      TEXT NOT NULL
);
CREATE TABLE tournaments (
    tournament_id INTEGER PRIMARY KEY,
    name          TEXT NOT NULL,
    created_at    TEXT NOT NULL
);
CREATE TABLE matches (
    match_id      INTEGER PRIMARY KEY,
    tournament_id INTEGER NOT NULL REFERENCES tournaments (tournament_id),
    round_no      INTEGER NOT NULL CHECK (round_no >= 1),
    match_no      INTEGER NOT NULL CHECK (match_no >= 1),
    played_at     TEXT NOT NULL,
    UNIQUE (tournament_id, round_no, match_no),   -- its index serves the bracket query
    UNIQUE (match_id, played_at)                  -- target of the foreign key below
);
CREATE TABLE match_players (
    match_id    INTEGER NOT NULL,
    player_id   INTEGER NOT NULL REFERENCES players (player_id),
    opponent_id INTEGER NOT NULL,
    is_win      INTEGER NOT NULL CHECK (is_win IN (0, 1)),
    played_at   TEXT NOT NULL,                    -- copy of matches.played_at
    PRIMARY KEY (match_id, player_id),
    UNIQUE (match_id, is_win),
    CHECK (player_id <> opponent_id),
    FOREIGN KEY (match_id, opponent_id) REFERENCES match_players (match_id, player_id),
    FOREIGN KEY (match_id, played_at) REFERENCES matches (match_id, played_at)
        ON UPDATE CASCADE
);
-- One player's matches in time order, for the latest matches.
CREATE INDEX match_players_by_player
    ON match_players (player_id, played_at, match_id, opponent_id, is_win);
-- All matches in time order, for the win rate in a time range.
CREATE INDEX match_players_by_time
    ON match_players (played_at, player_id, is_win);
"""

# One row per player who played in the range and reached the minimum number of matches.
# 1.0 * forces real division, because 3 / 4 is 0 for integers.
_RATES = """
    rates AS (
        SELECT player_id,
               SUM(is_win) AS wins,
               COUNT(*) AS games,
               1.0 * SUM(is_win) / COUNT(*) AS win_rate
        FROM match_players
        WHERE played_at >= :start AND played_at < :end
        GROUP BY player_id
        HAVING COUNT(*) >= :min_matches
    )
"""

_TIME_FORMAT = "%Y-%m-%d %H:%M:%S"
_MAX_INT = 2 ** 63 - 1

MatchRow = tuple[int, str, int, str, int, str]


def _positive(value: int, label: str) -> int:
    # bool is a subclass of int, so True would otherwise pass as 1.
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= _MAX_INT:
        raise ValueError(f"{label} must be a positive 64-bit integer")
    return value


def _time(value: str, label: str) -> str:
    # The round trip rejects forms without zero padding, which would sort wrongly as text.
    try:
        padded = dt.datetime.strptime(value, _TIME_FORMAT).strftime(_TIME_FORMAT)
    except (TypeError, ValueError):
        padded = None
    if padded is None or padded != value:
        raise ValueError(f"{label} must look like YYYY-MM-DD HH:MM:SS")
    return value


def _enforce_foreign_keys(conn: sqlite3.Connection) -> None:
    """Turn foreign keys on for this connection, or raise RuntimeError."""
    # The setting belongs to the connection, so a reopened database starts without it.
    # SQLite ignores the PRAGMA inside an open transaction, so the value is read back.
    conn.execute("PRAGMA foreign_keys = ON")
    if conn.execute("PRAGMA foreign_keys").fetchone()[0] != 1:
        raise RuntimeError("foreign keys are off and cannot be turned on inside a transaction")


@contextmanager
def _all_or_nothing(conn: sqlite3.Connection) -> Iterator[None]:
    """Undo the block on any error, and report a broken table rule as ValueError."""
    _enforce_foreign_keys(conn)
    # A savepoint also works inside a transaction that the caller has already opened.
    conn.execute("SAVEPOINT one_write")
    try:
        yield
    except BaseException as error:
        conn.execute("ROLLBACK TO one_write")
        conn.execute("RELEASE one_write")
        if isinstance(error, sqlite3.IntegrityError):
            raise ValueError(f"the record breaks a rule: {error}") from error
        raise
    conn.execute("RELEASE one_write")


def create_schema(conn: sqlite3.Connection) -> None:
    """Return nothing after creating the empty tables, keys and indexes in a new database."""
    conn.executescript(_SCHEMA)


def add_player(conn: sqlite3.Connection, player_id: int, name: str) -> None:
    """Return nothing after storing one player, or raise ValueError."""
    _positive(player_id, "player_id")
    with _all_or_nothing(conn):
        conn.execute("INSERT INTO players VALUES (?, ?)", (player_id, name))


def add_tournament(conn: sqlite3.Connection, tournament_id: int, name: str,
                   created_at: str) -> None:
    """Return nothing after storing one tournament, or raise ValueError."""
    _positive(tournament_id, "tournament_id")
    _time(created_at, "created_at")
    with _all_or_nothing(conn):
        conn.execute("INSERT INTO tournaments VALUES (?, ?, ?)",
                     (tournament_id, name, created_at))


def add_match(conn: sqlite3.Connection, match_id: int, tournament_id: int, round_no: int,
              match_no: int, played_at: str, winner_id: int, loser_id: int) -> None:
    """Return nothing after storing one finished match, or raise ValueError and store nothing."""
    for value, label in ((match_id, "match_id"), (tournament_id, "tournament_id"),
                         (round_no, "round_no"), (match_no, "match_no"),
                         (winner_id, "winner_id"), (loser_id, "loser_id")):
        _positive(value, label)
    _time(played_at, "played_at")
    with _all_or_nothing(conn):
        conn.execute("INSERT INTO matches VALUES (?, ?, ?, ?, ?)",
                     (match_id, tournament_id, round_no, match_no, played_at))
        # Both rows go in with one statement, because each one refers to the other.
        conn.execute(
            "INSERT INTO match_players (match_id, player_id, opponent_id, is_win, played_at) "
            "VALUES (:m, :w, :l, 1, :t), (:m, :l, :w, 0, :t)",
            {"m": match_id, "w": winner_id, "l": loser_id, "t": played_at})


def recent_matches(conn: sqlite3.Connection, player_id: int, limit: int = 20) -> list[MatchRow]:
    """Return the player's latest matches, newest first.

    Each row is (match_id, played_at, tournament_id, tournament_name, opponent_id, result),
    where result is 'W' or 'L'.
    """
    sql = """
        SELECT mp.match_id, mp.played_at, t.tournament_id, t.name, mp.opponent_id,
               CASE WHEN mp.is_win = 1 THEN 'W' ELSE 'L' END AS result
        FROM match_players AS mp
        JOIN matches AS m ON m.match_id = mp.match_id
        JOIN tournaments AS t ON t.tournament_id = m.tournament_id
        WHERE mp.player_id = :player_id
        ORDER BY mp.played_at DESC, mp.match_id DESC
        LIMIT :limit
    """
    return conn.execute(sql, {"player_id": _positive(player_id, "player_id"),
                              "limit": _positive(limit, "limit")}).fetchall()


def tournament_bracket(conn: sqlite3.Connection,
                       tournament_id: int) -> list[tuple[int, int, int, int, int, int]]:
    """Return one row per match, by round and then by match number.

    Each row is (round_no, match_no, match_id, player_1, player_2, winner_id), where
    player_1 is the smaller of the two player ids.
    """
    # Each match has two mirrored rows, and the last condition keeps exactly one of them.
    sql = """
        SELECT m.round_no, m.match_no, m.match_id, mp.player_id, mp.opponent_id,
               CASE WHEN mp.is_win = 1 THEN mp.player_id ELSE mp.opponent_id END AS winner_id
        FROM matches AS m
        JOIN match_players AS mp ON mp.match_id = m.match_id
        WHERE m.tournament_id = :tournament_id
          AND mp.player_id < mp.opponent_id
        ORDER BY m.round_no, m.match_no
    """
    return conn.execute(sql, {"tournament_id": _positive(tournament_id, "tournament_id")}
                        ).fetchall()


def _rate_parameters(start: str, end: str, k: int, min_matches: int) -> dict[str, object]:
    if _time(start, "start") > _time(end, "end"):
        raise ValueError("start must not be after end")
    return {"start": start, "end": end, "k": _positive(k, "k"),
            "min_matches": _positive(min_matches, "min_matches")}


def top_players(conn: sqlite3.Connection, start: str, end: str, k: int,
                min_matches: int = 1) -> list[tuple[int, int, int, float]]:
    """Return (player_id, wins, games, win_rate) for the k best win rates, best first.

    Only matches with start <= played_at < end count.
    """
    sql = f"""
        WITH {_RATES}
        SELECT player_id, wins, games, win_rate
        FROM rates
        ORDER BY win_rate DESC, games DESC, player_id
        LIMIT :k
    """
    return conn.execute(sql, _rate_parameters(start, end, k, min_matches)).fetchall()


def top_players_with_ties(conn: sqlite3.Connection, start: str, end: str, k: int,
                          min_matches: int = 1) -> list[tuple[int, int, int, int, float]]:
    """Variant 1: Return (place, player_id, wins, games, win_rate) and keep every tie at the cut."""
    sql = f"""
        WITH {_RATES},
        ranked AS (
            SELECT RANK() OVER (ORDER BY win_rate DESC, games DESC) AS place,
                   player_id, wins, games, win_rate
            FROM rates
        )
        SELECT place, player_id, wins, games, win_rate
        FROM ranked
        WHERE place <= :k
        ORDER BY place, player_id
    """
    return conn.execute(sql, _rate_parameters(start, end, k, min_matches)).fetchall()


def older_matches(conn: sqlite3.Connection, player_id: int, last_played_at: str,
                  last_match_id: int, limit: int = 20) -> list[MatchRow]:
    """Variant 2: Return the matches that follow the given last row of the previous page."""
    # The pair comparison uses the same order as ORDER BY, so no row repeats or goes missing.
    sql = """
        SELECT mp.match_id, mp.played_at, t.tournament_id, t.name, mp.opponent_id,
               CASE WHEN mp.is_win = 1 THEN 'W' ELSE 'L' END AS result
        FROM match_players AS mp
        JOIN matches AS m ON m.match_id = mp.match_id
        JOIN tournaments AS t ON t.tournament_id = m.tournament_id
        WHERE mp.player_id = :player_id
          AND (mp.played_at, mp.match_id) < (:last_played_at, :last_match_id)
        ORDER BY mp.played_at DESC, mp.match_id DESC
        LIMIT :limit
    """
    return conn.execute(sql, {"player_id": _positive(player_id, "player_id"),
                              "last_played_at": _time(last_played_at, "last_played_at"),
                              "last_match_id": _positive(last_match_id, "last_match_id"),
                              "limit": _positive(limit, "limit")}).fetchall()


def head_to_head(conn: sqlite3.Connection, player_id: int, opponent_id: int) -> tuple[int, int]:
    """Variant 3: Return (wins, losses) of player_id against opponent_id over all matches."""
    if _positive(player_id, "player_id") == _positive(opponent_id, "opponent_id"):
        raise ValueError("the two players must differ")
    # SUM over no rows is NULL, so COALESCE turns it into 0.
    sql = """
        SELECT COALESCE(SUM(is_win), 0), COALESCE(SUM(1 - is_win), 0)
        FROM match_players
        WHERE player_id = ? AND opponent_id = ?
    """
    return conn.execute(sql, (player_id, opponent_id)).fetchone()


def change_match_time(conn: sqlite3.Connection, match_id: int, played_at: str) -> None:
    """Variant 4: Return nothing after correcting the time of a match, or raise ValueError."""
    _positive(match_id, "match_id")
    _time(played_at, "played_at")
    with _all_or_nothing(conn):
        # ON UPDATE CASCADE carries the new time to both rows of match_players.
        cursor = conn.execute("UPDATE matches SET played_at = ? WHERE match_id = ?",
                              (played_at, match_id))
        if cursor.rowcount == 0:
            raise ValueError("no such match")
