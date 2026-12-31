"""Regression tests for the FTS keying drift check in the knowledge bridge.

A healthy index needs chunks and chunks_fts to hold the same ids, keyed 1:1. Equal
row counts are not enough: one missing chunk plus one orphaned FTS row keeps the
counts level, and a later insert can take the orphaned rowid and fail.
"""

from __future__ import annotations

import importlib.util
import shutil
import sqlite3
import tempfile
import unittest
from pathlib import Path
from types import ModuleType

SCRIPT = (
    Path(__file__).resolve().parents[1]
    / "skills"
    / "nova-operations"
    / "scripts"
    / "knowledge_bridge.py"
)


def load_kb() -> ModuleType:
    spec = importlib.util.spec_from_file_location("knowledge_bridge", SCRIPT)
    assert spec and spec.loader
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


kb = load_kb()

FTS_INSERT = (
    "INSERT INTO chunks_fts(rowid, chunk_id, collection_id, path, heading, body) "
    "VALUES (?, ?, 'wiki', 'f.md', 'h', ?)"
)


class FtsDriftTest(unittest.TestCase):
    def setUp(self) -> None:
        self.tmp = Path(tempfile.mkdtemp(prefix="kb-drift-"))
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.conn = kb.open_index(self.tmp / "estate")
        self.addCleanup(self.conn.close)

    def add_chunk(self, body: str, *, fts: bool = True) -> int:
        cur = self.conn.execute(
            "INSERT INTO chunks(path, collection_id, heading, start_line, end_line, body) "
            "VALUES ('f.md', 'wiki', 'h', 1, 1, ?)",
            (body,),
        )
        cid = cur.lastrowid
        if fts:
            self.conn.execute(FTS_INSERT, (cid, cid, body))
        return cid

    def add_fts(self, rowid: int, chunk_id: int | None, body: str = "x") -> None:
        self.conn.execute(FTS_INSERT, (rowid, chunk_id, body))

    def set_marker(self, value: str | None) -> None:
        self.conn.execute("DELETE FROM meta WHERE key = 'fts_rowid_version'")
        if value is not None:
            self.conn.execute("INSERT INTO meta VALUES ('fts_rowid_version', ?)", (value,))

    def ids(self) -> tuple[list[int], list[tuple[int, int | None]]]:
        chunks = [r[0] for r in self.conn.execute("SELECT chunk_id FROM chunks ORDER BY 1")]
        rows = self.conn.execute("SELECT rowid, chunk_id FROM chunks_fts ORDER BY 1")
        fts = [(r[0], r[1]) for r in rows]
        return chunks, fts

    def mask_state(self) -> None:
        """chunks {1,2,4}, fts {(1,1),(2,2),(5,5)}: equal counts, ids differ.

        Chunk 4 has no FTS row and FTS row 5 has no chunk. sqlite_sequence sits at
        4, so the next inserted chunk gets id 5 and would hit the orphan row.
        """
        for body in ("alpha", "beta", "gamma", "delta"):
            self.add_chunk(body)
        self.conn.execute("DELETE FROM chunks WHERE chunk_id = 3")
        self.conn.execute("DELETE FROM chunks_fts WHERE rowid IN (3, 4)")
        self.add_fts(5, 5, "ghost")
        self.set_marker(kb.FTS_ROWID_VERSION)

    def test_missing_marker_triggers_rebuild(self) -> None:
        self.add_chunk("alpha")
        self.set_marker(None)
        self.assertIs(kb._fts_migrated(self.conn), False)

    def test_healthy_index_is_left_alone(self) -> None:
        """Healthy and marked: the fast path returns True without touching the index."""
        self.add_chunk("alpha")
        self.add_chunk("beta")
        kb._ensure_fts_rowid(self.conn)
        before = self.conn.total_changes
        self.assertIs(kb._fts_migrated(self.conn), True)
        self.assertEqual(self.ids(), ([1, 2], [(1, 1), (2, 2)]))
        kb._ensure_fts_rowid(self.conn)
        self.assertEqual(self.conn.total_changes, before)
        self.assertEqual(self.ids(), ([1, 2], [(1, 1), (2, 2)]))

    def test_rowid_keyed_to_other_chunk_is_detected(self) -> None:
        """Id sets match; only the keying is crossed, so membership alone would pass."""
        self.add_chunk("alpha", fts=False)
        self.add_chunk("beta", fts=False)
        self.add_fts(1, 2, "beta")
        self.add_fts(2, 1, "alpha")
        self.set_marker(kb.FTS_ROWID_VERSION)
        self.assertIs(kb._fts_migrated(self.conn), False)

    def test_null_chunk_id_is_detected(self) -> None:
        self.add_chunk("alpha", fts=False)
        self.add_fts(1, None, "alpha")
        self.set_marker(kb.FTS_ROWID_VERSION)
        self.assertIs(kb._fts_migrated(self.conn), False)

    def test_missing_fts_row_is_detected(self) -> None:
        """Counts differ and keying is clean; only the chunk-to-row lookup can catch it."""
        self.add_chunk("alpha")
        self.add_chunk("beta", fts=False)
        self.set_marker(kb.FTS_ROWID_VERSION)
        self.assertIs(kb._fts_migrated(self.conn), False)

    def test_orphan_fts_row_is_detected(self) -> None:
        """Counts differ and keying is clean; only the row-to-chunk lookup can catch it."""
        self.add_chunk("alpha")
        self.add_fts(2, 2, "ghost")
        self.set_marker(kb.FTS_ROWID_VERSION)
        self.assertIs(kb._fts_migrated(self.conn), False)

    def test_equal_counts_with_orphan_is_detected(self) -> None:
        """The reported case: counts equal, no rowid <> chunk_id, yet ids differ."""
        self.mask_state()
        counts = self.conn.execute(
            "SELECT (SELECT COUNT(*) FROM chunks), (SELECT COUNT(*) FROM chunks_fts)"
        ).fetchone()
        self.assertEqual(tuple(counts), (3, 3))
        drift = self.conn.execute("SELECT COUNT(*) FROM chunks_fts WHERE rowid <> chunk_id")
        self.assertEqual(drift.fetchone()[0], 0)
        self.assertIs(kb._fts_migrated(self.conn), False)

    def test_refresh_after_orphan_does_not_collide(self) -> None:
        """The rebuild runs first, so the next insert takes rowid 5 cleanly."""
        self.mask_state()
        kb._ensure_fts_rowid(self.conn)
        self.assertIs(kb._fts_migrated(self.conn), True)
        new_id = self.add_chunk("epsilon")
        self.assertEqual(new_id, 5)  # the id that would have hit the orphan row
        self.assertEqual(self.ids(), ([1, 2, 4, 5], [(1, 1), (2, 2), (4, 4), (5, 5)]))
        self.assertIs(kb._fts_migrated(self.conn), True)

    def test_plain_insert_into_orphaned_rowid_raises(self) -> None:
        """Documents why the rebuild is required: FTS5 has no OR REPLACE here."""
        self.add_chunk("alpha")
        self.add_fts(2, 2, "ghost")
        with self.assertRaises(sqlite3.IntegrityError):
            self.conn.execute(FTS_INSERT, (2, 2, "alpha"))


if __name__ == "__main__":
    unittest.main()
