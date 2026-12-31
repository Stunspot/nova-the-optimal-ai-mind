"""Regression tests for the FTS keying drift check in the knowledge bridge.

A healthy index needs chunks and chunks_fts to hold the same ids, keyed 1:1. Equal
row counts are not enough: one missing chunk plus one orphaned FTS row keeps the
counts level, and a later insert can take the orphaned rowid and fail.
"""

from __future__ import annotations

import importlib.util
import sqlite3
from pathlib import Path

import pytest

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "nova-operations"
    / "scripts"
    / "knowledge_bridge.py"
)


def load_kb():
    spec = importlib.util.spec_from_file_location("knowledge_bridge", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


kb = load_kb()


def fresh_index(tmp_path: Path) -> sqlite3.Connection:
    return kb.open_index(tmp_path / "estate")


def add_chunk(conn: sqlite3.Connection, body: str, *, fts: bool = True) -> int:
    cur = conn.execute(
        "INSERT INTO chunks(path, collection_id, heading, start_line, end_line, body) "
        "VALUES ('f.md', 'wiki', 'h', 1, 1, ?)",
        (body,),
    )
    cid = cur.lastrowid
    if fts:
        conn.execute(
            "INSERT INTO chunks_fts(rowid, chunk_id, collection_id, path, heading, body) "
            "VALUES (?, ?, 'wiki', 'f.md', 'h', ?)",
            (cid, cid, body),
        )
    return cid


def set_marker(conn: sqlite3.Connection, value: str | None) -> None:
    conn.execute("DELETE FROM meta WHERE key = 'fts_rowid_version'")
    if value is not None:
        conn.execute("INSERT INTO meta VALUES ('fts_rowid_version', ?)", (value,))


def ids(conn: sqlite3.Connection) -> tuple[list[int], list[tuple[int, int]]]:
    chunks = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks ORDER BY chunk_id")]
    fts = [
        (r[0], r[1])
        for r in conn.execute("SELECT rowid, chunk_id FROM chunks_fts ORDER BY rowid")
    ]
    return chunks, fts


def test_missing_marker_triggers_rebuild(tmp_path):
    conn = fresh_index(tmp_path)
    add_chunk(conn, "alpha")
    set_marker(conn, None)
    assert kb._fts_migrated(conn) is False


def test_healthy_index_is_left_alone(tmp_path):
    conn = fresh_index(tmp_path)
    add_chunk(conn, "alpha")
    add_chunk(conn, "beta")
    kb._ensure_fts_rowid(conn)
    assert kb._fts_migrated(conn) is True
    assert ids(conn) == ([1, 2], [(1, 1), (2, 2)])


def test_rowid_keyed_to_other_chunk_is_detected(tmp_path):
    conn = fresh_index(tmp_path)
    a = add_chunk(conn, "alpha", fts=False)
    b = add_chunk(conn, "beta", fts=False)
    conn.execute(
        "INSERT INTO chunks_fts(rowid, chunk_id, collection_id, path, heading, body) "
        "VALUES (?, ?, 'wiki', 'f.md', 'h', 'alpha')",
        (b, a),
    )
    set_marker(conn, kb.FTS_ROWID_VERSION)
    assert kb._fts_migrated(conn) is False


def mask_state(conn: sqlite3.Connection) -> None:
    """chunks {1,2,4}, fts {(1,1),(2,2),(5,5)}: equal counts, ids differ.

    Chunk 4 has no FTS row and FTS row 5 has no chunk. sqlite_sequence sits at 4,
    so the next inserted chunk gets id 5 and would collide with the orphan.
    """
    for body in ("alpha", "beta", "gamma", "delta"):
        add_chunk(conn, body)
    conn.execute("DELETE FROM chunks WHERE chunk_id = 3")
    conn.execute("DELETE FROM chunks_fts WHERE rowid = 3")
    conn.execute("DELETE FROM chunks_fts WHERE rowid = 4")
    conn.execute(
        "INSERT INTO chunks_fts(rowid, chunk_id, collection_id, path, heading, body) "
        "VALUES (5, 5, 'wiki', 'f.md', 'h', 'ghost')"
    )
    set_marker(conn, kb.FTS_ROWID_VERSION)


def test_equal_counts_with_orphan_is_detected(tmp_path):
    """The P2 case: counts equal, no rowid <> chunk_id, yet the id sets differ."""
    conn = fresh_index(tmp_path)
    mask_state(conn)

    counts = conn.execute(
        "SELECT (SELECT COUNT(*) FROM chunks), (SELECT COUNT(*) FROM chunks_fts)"
    ).fetchone()
    assert tuple(counts) == (3, 3)
    assert conn.execute("SELECT COUNT(*) FROM chunks_fts WHERE rowid <> chunk_id").fetchone()[0] == 0

    assert kb._fts_migrated(conn) is False


def test_refresh_after_orphan_does_not_collide(tmp_path):
    """The rebuild runs first, so the next insert takes rowid 5 cleanly."""
    conn = fresh_index(tmp_path)
    mask_state(conn)

    kb._ensure_fts_rowid(conn)
    assert kb._fts_migrated(conn) is True

    new_id = add_chunk(conn, "epsilon")
    assert new_id == 5  # the id that would have collided with the orphan
    chunks, fts = ids(conn)
    assert chunks == [1, 2, 4, 5]
    assert fts == [(1, 1), (2, 2), (4, 4), (5, 5)]
    assert kb._fts_migrated(conn) is True


def test_plain_insert_into_orphaned_rowid_raises(tmp_path):
    """Documents why the rebuild is required: FTS5 has no OR REPLACE here."""
    conn = fresh_index(tmp_path)
    add_chunk(conn, "alpha")
    conn.execute(
        "INSERT INTO chunks_fts(rowid, chunk_id, collection_id, path, heading, body) "
        "VALUES (2, 2, 'wiki', 'f.md', 'h', 'ghost')"
    )
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO chunks_fts(rowid, chunk_id, collection_id, path, heading, body) "
            "VALUES (2, 2, 'wiki', 'f.md', 'h', 'alpha')"
        )
