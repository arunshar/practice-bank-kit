"""e019: Number the events of each context, daily and after a backfill (SQL).

Every function takes an open sqlite3 connection whose tables match question.md.
"""
from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from typing import Iterable, Iterator


@contextmanager
def _atomic(conn: sqlite3.Connection) -> Iterator[None]:
    """Apply every statement in the block, or none of them."""
    conn.execute("SAVEPOINT entry_job")
    try:
        yield
    except BaseException:
        conn.execute("ROLLBACK TO entry_job")
        conn.execute("RELEASE entry_job")
        raise
    conn.execute("RELEASE entry_job")


def _check_window(start: int, end: int) -> None:
    for bound in (start, end):
        if not isinstance(bound, int) or isinstance(bound, bool):
            raise ValueError(f"window bounds must be integers, got {bound!r}")
    if start >= end:
        raise ValueError(f"empty or reversed window: [{start}, {end})")


def number_all_entries(conn: sqlite3.Connection) -> list[tuple[str, int, str]]:
    """Return (context_uuid, entry_number, entry_uuid) for every event in entries."""
    return conn.execute(
        """
        SELECT context_uuid,
               ROW_NUMBER() OVER (PARTITION BY context_uuid
                                  ORDER BY created_at, entry_uuid) AS entry_number,
               entry_uuid
        FROM entries
        ORDER BY context_uuid, entry_number
        """
    ).fetchall()


def process_day(conn: sqlite3.Connection, day_start: int, day_end: int) -> int:
    """Return the number of events of [day_start, day_end) that were newly numbered."""
    _check_window(day_start, day_end)
    with _atomic(conn):
        # The batch is stored once, so the insert and the state update see the same rows.
        conn.execute(
            """
            CREATE TEMP TABLE batch AS
            SELECT e.entry_uuid, e.context_uuid, e.created_at,
                   COALESCE(s.max_entry_number, 0)
                     + ROW_NUMBER() OVER (PARTITION BY e.context_uuid
                                          ORDER BY e.created_at, e.entry_uuid) AS entry_number
            FROM entries AS e
            LEFT JOIN context_state AS s ON s.context_uuid = e.context_uuid
            WHERE e.created_at >= ? AND e.created_at < ?
              AND NOT EXISTS (SELECT 1 FROM numbered_entries AS n
                              WHERE n.entry_uuid = e.entry_uuid)
            """,
            (day_start, day_end),
        )
        added = conn.execute(
            "INSERT INTO numbered_entries (entry_uuid, context_uuid, created_at, entry_number) "
            "SELECT entry_uuid, context_uuid, created_at, entry_number FROM batch"
        ).rowcount
        # "WHERE true" is needed by SQLite to parse an upsert that follows a SELECT.
        conn.execute(
            """
            INSERT INTO context_state (context_uuid, max_entry_number)
            SELECT context_uuid, MAX(entry_number) FROM batch WHERE true GROUP BY context_uuid
            ON CONFLICT (context_uuid)
            DO UPDATE SET max_entry_number = excluded.max_entry_number
            """
        )
        conn.execute("DROP TABLE batch")
    return added


def backfill_gap(conn: sqlite3.Connection, gap_start: int, gap_end: int) -> int:
    """Return the number of missing events of [gap_start, gap_end) that were newly numbered."""
    _check_window(gap_start, gap_end)
    with _atomic(conn):
        # Step 1: the state before the gap is the number on the last row before gap_start.
        conn.execute(
            """
            CREATE TEMP TABLE batch AS
            SELECT e.entry_uuid, e.context_uuid, e.created_at,
                   COALESCE((SELECT n.entry_number FROM numbered_entries AS n
                             WHERE n.context_uuid = e.context_uuid AND n.created_at < ?
                             ORDER BY n.created_at DESC, n.entry_uuid DESC
                             LIMIT 1), 0)
                     + ROW_NUMBER() OVER (PARTITION BY e.context_uuid
                                          ORDER BY e.created_at, e.entry_uuid) AS entry_number
            FROM entries AS e
            WHERE e.created_at >= ? AND e.created_at < ?
              AND NOT EXISTS (SELECT 1 FROM numbered_entries AS n
                              WHERE n.entry_uuid = e.entry_uuid)
            """,
            (gap_start, gap_start, gap_end),
        )
        interleaved = conn.execute(
            """
            SELECT b.context_uuid FROM batch AS b
            JOIN numbered_entries AS n
              ON n.context_uuid = b.context_uuid AND n.created_at >= ? AND n.created_at < ?
            LIMIT 1
            """,
            (gap_start, gap_end),
        ).fetchone()
        if interleaved:
            raise ValueError(f"context {interleaved[0]!r} has processed events inside the gap")
        # Step 2: move the later rows up by the count of inserted events of their context.
        conn.execute(
            """
            UPDATE numbered_entries
            SET entry_number = entry_number + c.inserted
            FROM (SELECT context_uuid, COUNT(*) AS inserted FROM batch GROUP BY context_uuid) AS c
            WHERE numbered_entries.context_uuid = c.context_uuid
              AND numbered_entries.created_at >= ?
            """,
            (gap_end,),
        )
        added = conn.execute(
            "INSERT INTO numbered_entries (entry_uuid, context_uuid, created_at, entry_number) "
            "SELECT entry_uuid, context_uuid, created_at, entry_number FROM batch"
        ).rowcount
        # Step 3: every context gains exactly the number of events that were inserted.
        conn.execute(
            """
            INSERT INTO context_state (context_uuid, max_entry_number)
            SELECT context_uuid, COUNT(*) FROM batch WHERE true GROUP BY context_uuid
            ON CONFLICT (context_uuid)
            DO UPDATE SET max_entry_number =
                context_state.max_entry_number + excluded.max_entry_number
            """
        )
        conn.execute("DROP TABLE batch")
    return added


def repair_late_events(conn: sqlite3.Connection, entry_uuids: Iterable[str]) -> int:
    """Variant 1: Return the number of late events that were newly numbered."""
    # In SQLite, CROSS JOIN keeps the small table on the outside of the loop.
    # A plain JOIN here scanned all of entries and all of numbered_entries.
    wanted = set(entry_uuids)
    with _atomic(conn):
        conn.execute("CREATE TEMP TABLE late (entry_uuid TEXT PRIMARY KEY)")
        conn.executemany("INSERT INTO late VALUES (?)", [(uuid,) for uuid in wanted])
        unknown = conn.execute(
            "SELECT entry_uuid FROM late WHERE entry_uuid NOT IN (SELECT entry_uuid FROM entries) "
            "LIMIT 1"
        ).fetchone()
        if unknown:
            raise ValueError(f"unknown entry_uuid: {unknown[0]!r}")
        conn.execute(
            """
            CREATE TEMP TABLE fresh AS
            SELECT e.entry_uuid, e.context_uuid, e.created_at
            FROM late AS l
            CROSS JOIN entries AS e ON e.entry_uuid = l.entry_uuid
            WHERE NOT EXISTS (SELECT 1 FROM numbered_entries AS n
                              WHERE n.entry_uuid = e.entry_uuid)
            """
        )
        # For each context, find the earliest late event and the number just before it.
        conn.execute(
            """
            CREATE TEMP TABLE cut AS
            SELECT f.context_uuid, f.created_at, f.entry_uuid,
                   COALESCE((SELECT n.entry_number FROM numbered_entries AS n
                             WHERE n.context_uuid = f.context_uuid
                               AND (n.created_at, n.entry_uuid) < (f.created_at, f.entry_uuid)
                             ORDER BY n.created_at DESC, n.entry_uuid DESC
                             LIMIT 1), 0) AS base
            FROM (SELECT *, ROW_NUMBER() OVER (PARTITION BY context_uuid
                                               ORDER BY created_at, entry_uuid) AS position
                  FROM fresh) AS f
            WHERE f.position = 1
            """
        )
        # Renumber only the tail of each context, from its cut point onward.
        conn.execute(
            """
            CREATE TEMP TABLE tail AS
            SELECT t.entry_uuid, t.context_uuid, t.created_at,
                   c.base + ROW_NUMBER() OVER (PARTITION BY t.context_uuid
                                               ORDER BY t.created_at, t.entry_uuid) AS entry_number
            FROM (SELECT n.entry_uuid, n.context_uuid, n.created_at
                  FROM cut AS k
                  CROSS JOIN numbered_entries AS n
                    ON n.context_uuid = k.context_uuid
                   AND (n.created_at, n.entry_uuid) > (k.created_at, k.entry_uuid)
                  UNION ALL
                  SELECT entry_uuid, context_uuid, created_at FROM fresh) AS t
            JOIN cut AS c ON c.context_uuid = t.context_uuid
            """
        )
        added = conn.execute("SELECT COUNT(*) FROM fresh").fetchone()[0]
        conn.execute(
            """
            INSERT INTO numbered_entries (entry_uuid, context_uuid, created_at, entry_number)
            SELECT entry_uuid, context_uuid, created_at, entry_number FROM tail WHERE true
            ON CONFLICT (entry_uuid) DO UPDATE SET entry_number = excluded.entry_number
            """
        )
        conn.execute(
            """
            INSERT INTO context_state (context_uuid, max_entry_number)
            SELECT context_uuid, MAX(entry_number) FROM tail WHERE true GROUP BY context_uuid
            ON CONFLICT (context_uuid)
            DO UPDATE SET max_entry_number = excluded.max_entry_number
            """
        )
        for name in ("late", "fresh", "cut", "tail"):
            conn.execute(f"DROP TABLE {name}")
    return added
