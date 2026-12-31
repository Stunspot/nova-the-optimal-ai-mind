#!/usr/bin/env python3
"""Nova Knowledge Bridge — portable, zero-dependency lexical FTS5 search, safe wiki capture, and live Prompt Archive rebuild.

Cross-platform (Windows / macOS / Linux), Python 3.10+ stdlib only.
Works identically in both Nova Emergent v7.1.0 and Nova Free v7.1.0 without external packages
or hardcoded paths. Source files stay with their owners; indexes are disposable.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import math
import os
import re
import sqlite3
import stat as stat_mod
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

SOURCES_SCHEMA = "nova-knowledge-sources/v1"
ENGINE_VERSION = "2.1.0"

DEFAULT_EXTENSIONS = (".md", ".txt")
MAX_FILE_BYTES = 2 * 1024 * 1024
DEFAULT_EXCLUDED_DIRS = {
    ".git",
    ".hg",
    ".svn",
    ".obsidian",
    ".nova",
    ".trash",
    "__pycache__",
    "node_modules",
    ".venv",
    "venv",
    "attachments",
    "backups",
    "backup",
}
SENSITIVE_NAME_PATTERNS = (
    ".env",
    ".pem",
    ".key",
    ".p12",
    ".pfx",
    "dpapi",
    "secret",
    "credentials",
    "token",
)

TOKEN_RE = re.compile(r"[A-Za-z0-9_]{2,}")
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)")
MDLINK_RE = re.compile(r"\[[^\]]+\]\(([^)#]+)\)")
HEADING_RE = re.compile(r"^(#{1,4})\s+(.+?)\s*$")
STALE_LIFECYCLE_RE = re.compile(r"\b(superseded|archived|deprecated|retired|dormant)\b", re.IGNORECASE)


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def _os_replace_with_retry(src: Path, dst: Path) -> None:
    for attempt in range(10):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(0.015 * (attempt + 1))


def atomic_write_bytes(path: Path, raw: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        with os.fdopen(fd, "wb") as handle:
            handle.write(raw)
            handle.flush()
            os.fsync(handle.fileno())
        _os_replace_with_retry(tmp_path, path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
    atomic_write_bytes(path, raw)


def read_json_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def resolve_estate_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve(strict=False)
    env_root = os.environ.get("NOVA_DATA_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve(strict=False)
    raise RuntimeError("No NOVA_DATA_ROOT set; pass --estate-root")


def knowledge_dir(estate_root: Path) -> Path:
    return estate_root / "derived" / "knowledge"


def default_sources(estate_root: Path) -> dict[str, Any]:
    collections: list[dict[str, Any]] = [
        {
            "id": "wiki",
            "name": "Our Wiki",
            "root": (estate_root / "Our Wiki").as_posix(),
            "role": "Shared living notebook: domain explanations, house conventions, provenance, and Trance reveries.",
            "extensions": list(DEFAULT_EXTENSIONS),
            "exclude_dirs": ["Attachments", ".obsidian", ".nova", "Prompt Archive"],
            "refresh_policy": "on-use",
        },
        {
            "id": "prompt-archive",
            "name": "Prompt Archive",
            "root": (estate_root / "Our Wiki" / "Notes" / "Prompt Archive").as_posix(),
            "role": "Working prompt toolset: exact archived prompts, phials, personas, and browse guides.",
            "extensions": [".md"],
            "exclude_dirs": [],
            "refresh_policy": "on-use",
            "refresh_min_interval_s": 300,
        },
    ]
    lucerna_dir = estate_root / "knowledge" / "lucerna"
    if lucerna_dir.is_dir():
        collections.append(
            {
                "id": "lucerna",
                "name": "Lucerna Reading Copies",
                "root": lucerna_dir.as_posix(),
                "role": "Markdown reading copies and syntheses under Lucerna.",
                "extensions": [".md", ".txt"],
                "exclude_dirs": [],
                "refresh_policy": "on-use",
            }
        )
    return {
        "schema": SOURCES_SCHEMA,
        "version": ENGINE_VERSION,
        "updated_at": utc_now(),
        "collections": collections,
    }


def ensure_sources(estate_root: Path, config_path: Path | None = None) -> tuple[Path, dict[str, Any], bool]:
    cfg_path = config_path or (knowledge_dir(estate_root) / "sources.json")
    existing = read_json_optional(cfg_path)
    if existing is not None and isinstance(existing.get("collections"), list):
        excluded = {
            str(x).strip()
            for x in (existing.get("excluded_collection_ids") or [])
            if isinstance(x, str) and x.strip()
        }
        existing_ids = {
            str(c.get("id") or "").strip()
            for c in existing["collections"]
            if isinstance(c, dict) and c.get("id")
        }
        added = False
        for col in default_sources(estate_root)["collections"]:
            cid = str(col.get("id") or "").strip()
            if cid and cid not in existing_ids and cid not in excluded:
                existing["collections"].append(col)
                existing_ids.add(cid)
                added = True
        if added:
            existing["updated_at"] = utc_now()
            atomic_json(cfg_path, existing)
        return cfg_path, existing, False
    cfg = default_sources(estate_root)
    atomic_json(cfg_path, cfg)
    return cfg_path, cfg, True


def is_sensitive_filename(name: str) -> bool:
    low = name.lower()
    return any(pat in low for pat in SENSITIVE_NAME_PATTERNS)


def is_link_or_reparse(path: Path) -> bool:
    try:
        if path.is_symlink():
            return True
        st = os.lstat(path)
        attrs = getattr(st, "st_file_attributes", 0)
        return bool(attrs & 0x400)
    except OSError:
        return True


def iter_collection_files_with_stat(col: dict[str, Any]) -> list[tuple[Path, os.stat_result]]:
    """Single-pass os.scandir() traversal returning `(canonical_path, lstat_result)` with zero extra stat/resolve per file."""
    raw_root = Path(col["root"]).expanduser()
    if not raw_root.is_dir() or is_link_or_reparse(raw_root):
        return []
    root = raw_root.resolve(strict=False)
    exts = {e.lower() for e in col.get("extensions", DEFAULT_EXTENSIONS)}
    excludes = DEFAULT_EXCLUDED_DIRS | {str(d).lower() for d in col.get("exclude_dirs", [])}
    include_files = col.get("include_files")
    if isinstance(include_files, list) and include_files:
        out: list[tuple[Path, os.stat_result]] = []
        for fname in include_files:
            p = root / fname
            if is_sensitive_filename(p.name):
                continue
            # Reject symlinks/reparse points across every intermediate segment from root -> leaf and enforce containment
            rel_parts = Path(fname).parts
            cur_chk = root
            blocked = False
            for seg in rel_parts:
                if seg in ("", ".", ".."):
                    blocked = True
                    break
                cur_chk = cur_chk / seg
                if is_link_or_reparse(cur_chk):
                    blocked = True
                    break
            if blocked:
                continue
            try:
                p.resolve(strict=False).relative_to(root)
                st = os.lstat(p)
            except (OSError, ValueError):
                continue
            if not stat_mod.S_ISREG(st.st_mode) or st.st_size > MAX_FILE_BYTES:
                continue
            out.append((p, st))
        out.sort(key=lambda item: item[0].as_posix())
        return out

    results: list[tuple[Path, os.stat_result]] = []
    stack: list[Path] = [root]
    while stack:
        cur = stack.pop()
        subdirs: list[Path] = []
        files: list[tuple[Path, os.stat_result]] = []
        try:
            with os.scandir(cur) as it:
                for entry in it:
                    name = entry.name
                    if name.startswith("."):
                        continue
                    try:
                        if entry.is_symlink():
                            continue
                        st = entry.stat(follow_symlinks=False)
                    except OSError:
                        continue
                    if getattr(st, "st_file_attributes", 0) & 0x400:
                        continue
                    mode = st.st_mode
                    if stat_mod.S_ISDIR(mode):
                        if name.lower() not in excludes:
                            subdirs.append(Path(entry.path))
                    elif stat_mod.S_ISREG(mode):
                        if is_sensitive_filename(name):
                            continue
                        dot = name.rfind(".")
                        ext = name[dot:].lower() if dot >= 0 else ""
                        if ext not in exts or st.st_size > MAX_FILE_BYTES:
                            continue
                        files.append((Path(entry.path), st))
        except OSError:
            continue
        files.sort(key=lambda item: item[0].name)
        results.extend(files)
        subdirs.sort(key=lambda p: p.name, reverse=True)
        stack.extend(subdirs)
    return results


def iter_collection_files(col: dict[str, Any]) -> list[Path]:
    return [p for p, _ in iter_collection_files_with_stat(col)]


def chunk_document(text: str, default_title: str) -> list[dict[str, Any]]:
    lines = text.splitlines()
    if not lines:
        return []
    chunks: list[dict[str, Any]] = []
    cur_heading = default_title
    buf: list[str] = []
    start_line = 1
    max_lines = 45

    def flush(end_line: int) -> None:
        nonlocal buf
        body = "\n".join(buf).strip()
        if body:
            chunks.append(
                {
                    "heading": cur_heading,
                    "start_line": start_line,
                    "end_line": end_line,
                    "body": body,
                }
            )
        buf = []

    for idx, line in enumerate(lines, start=1):
        m = HEADING_RE.match(line)
        if m:
            if buf:
                flush(idx - 1)
            cur_heading = m.group(2).strip()
            start_line = idx
            buf.append(line)
        else:
            if not buf:
                start_line = idx
            buf.append(line)
            if len(buf) >= max_lines:
                flush(idx)
    if buf:
        flush(len(lines))
    return chunks


def detect_lifecycle(path: Path, text: str) -> str:
    head = text[:800]
    if "dormant archive" in path.name.lower() or "superseded" in path.as_posix().lower():
        return "archived"
    if STALE_LIFECYCLE_RE.search(head) and ("status:" in head.lower() or "lifecycle:" in head.lower()):
        return "archived"
    return "active"


def _configure_sqlite_wal(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA busy_timeout=5000")
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
    except sqlite3.OperationalError:
        pass


_REQUIRED_SCHEMA_OBJECTS = (
    "meta",
    "files",
    "chunks",
    "chunks_fts",
    "idx_files_collection",
    "idx_chunks_path",
    "idx_chunks_collection",
)


def _has_complete_schema(conn: sqlite3.Connection) -> bool:
    placeholders = ",".join("?" for _ in _REQUIRED_SCHEMA_OBJECTS)
    try:
        cnt = conn.execute(
            f"SELECT COUNT(*) FROM sqlite_master WHERE name IN ({placeholders})",
            _REQUIRED_SCHEMA_OBJECTS,
        ).fetchone()[0]
        return int(cnt) == len(_REQUIRED_SCHEMA_OBJECTS)
    except sqlite3.DatabaseError:
        return False


def open_index(estate_root: Path, *, readonly: bool = False) -> sqlite3.Connection:
    kdir = knowledge_dir(estate_root)
    db_path = kdir / "knowledge.sqlite3"
    if readonly and db_path.is_file():
        conn = sqlite3.connect(str(db_path), timeout=5.0)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA busy_timeout=5000")
        if _has_complete_schema(conn):
            conn.execute("PRAGMA query_only=ON")
            return conn
        conn.close()

    kdir.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    if _has_complete_schema(conn):
        if readonly:
            conn.execute("PRAGMA query_only=ON")
        else:
            try:
                conn.execute("PRAGMA synchronous=NORMAL")
            except sqlite3.OperationalError:
                pass
        return conn
    _configure_sqlite_wal(conn)
    for attempt in range(8):
        try:
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS files (
                    path TEXT PRIMARY KEY,
                    collection_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    mtime_ns INTEGER NOT NULL,
                    size_bytes INTEGER NOT NULL,
                    lifecycle TEXT NOT NULL,
                    indexed_at TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS chunks (
                    chunk_id INTEGER PRIMARY KEY AUTOINCREMENT,
                    path TEXT NOT NULL,
                    collection_id TEXT NOT NULL,
                    heading TEXT NOT NULL,
                    start_line INTEGER NOT NULL,
                    end_line INTEGER NOT NULL,
                    body TEXT NOT NULL
                );
                CREATE INDEX IF NOT EXISTS idx_files_collection ON files(collection_id);
                CREATE INDEX IF NOT EXISTS idx_chunks_path ON chunks(path);
                CREATE INDEX IF NOT EXISTS idx_chunks_collection ON chunks(collection_id);
                CREATE VIRTUAL TABLE IF NOT EXISTS chunks_fts USING fts5(
                    chunk_id UNINDEXED,
                    collection_id UNINDEXED,
                    path,
                    heading,
                    body,
                    tokenize='unicode61'
                );
                """
            )
            break
        except sqlite3.OperationalError as exc:
            if ("locked" in str(exc).lower() or "busy" in str(exc).lower()) and attempt < 7:
                time.sleep(0.05 * (attempt + 1))
                continue
            conn.close()
            raise
    if readonly:
        conn.execute("PRAGMA query_only=ON")
    return conn


def _delete_chunks_fts_by_ids(conn: sqlite3.Connection, cids: list[int]) -> None:
    """Delete FTS5 rows in O(log N) via aligned rowid, falling back safely for legacy unaligned rows."""
    if not cids:
        return
    aligned: list[tuple[int]] = []
    legacy: list[tuple[int]] = []
    for cid in cids:
        row = conn.execute("SELECT chunk_id FROM chunks_fts WHERE rowid = ?", (cid,)).fetchone()
        if row is not None and row[0] == cid:
            aligned.append((cid,))
        else:
            legacy.append((cid,))
    if aligned:
        conn.executemany("DELETE FROM chunks_fts WHERE rowid = ?", aligned)
    if legacy:
        conn.executemany("DELETE FROM chunks_fts WHERE chunk_id = ?", legacy)


def _is_default_search(col: dict[str, Any]) -> bool:
    """Return True unless the collection explicitly opts out with default_search: false."""
    return col.get("default_search", True) is not False


def _parse_min_interval_s(col: dict[str, Any]) -> float:
    """Safely parse optional per-collection refresh_min_interval_s (default 0.0; ignores invalid/non-scalar JSON)."""
    raw = col.get("refresh_min_interval_s", 0)
    if isinstance(raw, bool) or not isinstance(raw, (int, float, str)):
        return 0.0
    try:
        val = float(raw)
    except (ValueError, TypeError):
        return 0.0
    if not math.isfinite(val) or val <= 0.0:
        return 0.0
    return val


def _select_search_collections(
    cfg: dict[str, Any],
    *,
    scope: str | None,
    include_all: bool,
) -> tuple[list[dict[str, Any]], list[str]]:
    cols = [c for c in cfg.get("collections", []) if isinstance(c, dict) and c.get("id")]
    if scope:
        matched = [c for c in cols if c.get("id") == scope]
        if not matched:
            raise RuntimeError(f"Unknown collection scope: {scope}")
        return matched, []
    if include_all:
        return cols, []
    active = [c for c in cols if _is_default_search(c)]
    skipped = [str(c["id"]) for c in cols if not _is_default_search(c)]
    return active, skipped


def refresh_collections(
    estate_root: Path,
    cfg: dict[str, Any],
    *,
    scope: str | None = None,
    target_ids: list[str] | None = None,
    force: bool = False,
    respect_ttl: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    cols = cfg.get("collections", [])
    if scope is not None:
        targets = [c for c in cols if c.get("id") == scope]
        if not targets:
            raise RuntimeError(f"Unknown collection scope: {scope}")
    elif target_ids is not None:
        allowed = set(target_ids)
        targets = [c for c in cols if str(c.get("id") or "") in allowed]
    else:
        targets = list(cols)

    if not targets:
        return {
            "schema": "nova-knowledge-refresh/v1",
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "collections": {},
        }

    # Phase 1: Lock-free read-only snapshot, os.scandir() diff, and file read/chunking OUTSIDE BEGIN IMMEDIATE.
    # Guarantees steady-state 0-change searches acquire ZERO SQLite write locks!
    conn_ro = open_index(estate_root, readonly=True)
    try:
        meta_ro = dict(conn_ro.execute("SELECT key, value FROM meta").fetchall())
        now_epoch = time.time()
        summary_pre: dict[str, Any] = {}
        pending_plans: list[dict[str, Any]] = []

        for col in targets:
            cid = str(col["id"])
            root = Path(col["root"]).expanduser()
            min_interval = _parse_min_interval_s(col)
            if respect_ttl and not force and min_interval > 0.0:
                try:
                    last_ts = float(meta_ro.get(f"last_refresh_ts:{cid}", "0"))
                except (ValueError, TypeError):
                    last_ts = 0.0
                if (now_epoch - last_ts) < min_interval:
                    summary_pre[cid] = {
                        "available": root.is_dir(),
                        "root": root.as_posix(),
                        "ttl_skipped": True,
                        "indexed": 0,
                        "skipped": 0,
                        "removed": 0,
                    }
                    continue
            if not root.is_dir():
                summary_pre[cid] = {"available": False, "root": root.as_posix(), "indexed": 0, "skipped": 0, "removed": 0}
                continue

            existing_rows = {
                r["path"]: (r["mtime_ns"], r["size_bytes"], r["sha256"])
                for r in conn_ro.execute(
                    "SELECT path, mtime_ns, size_bytes, sha256 FROM files WHERE collection_id = ?",
                    (cid,),
                ).fetchall()
            }
            disk_entries = iter_collection_files_with_stat(col)
            disk_map = {p.as_posix(): (p, st) for p, st in disk_entries}
            removed_paths = sorted(set(existing_rows) - set(disk_map))

            prepared_updates: list[dict[str, Any]] = []
            skipped = 0
            for norm_path, (p, st) in disk_map.items():
                prev = existing_rows.get(norm_path)
                if not force and prev and prev[0] == st.st_mtime_ns and prev[1] == st.st_size:
                    skipped += 1
                    continue
                try:
                    raw = p.read_bytes()
                except OSError:
                    continue
                digest = sha256_bytes(raw)
                text = raw.decode("utf-8", errors="replace")
                title = p.stem
                for line in text.splitlines()[:25]:
                    m = HEADING_RE.match(line)
                    if m and m.group(1) == "#":
                        title = m.group(2).strip()
                        break
                lifecycle = detect_lifecycle(p, text)
                prepared_updates.append(
                    {
                        "path": norm_path,
                        "title": title,
                        "sha256": digest,
                        "mtime_ns": st.st_mtime_ns,
                        "size_bytes": st.st_size,
                        "lifecycle": lifecycle,
                        "chunks": chunk_document(text, title),
                    }
                )

            has_prev_stamp = f"last_refresh:{cid}" in meta_ro and f"last_refresh_ts:{cid}" in meta_ro
            needs_write = bool(removed_paths or prepared_updates or min_interval > 0.0 or not has_prev_stamp or force)
            if not needs_write:
                summary_pre[cid] = {
                    "available": True,
                    "root": root.as_posix(),
                    "total_files": len(disk_map),
                    "indexed": 0,
                    "skipped": skipped,
                    "removed": 0,
                }
            else:
                pending_plans.append(
                    {
                        "cid": cid,
                        "root": root.as_posix(),
                        "total_files": len(disk_map),
                        "skipped": skipped,
                        "removed_paths": removed_paths,
                        "updates": prepared_updates,
                    }
                )
    finally:
        conn_ro.close()

    if not pending_plans:
        return {
            "schema": "nova-knowledge-refresh/v1",
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "collections": summary_pre,
        }

    # Phase 2: Short, purely in-memory -> SQLite write transaction ONLY for collections with mutations or TTL stamps.
    last_exc: Exception | None = None
    for attempt in range(10):
        conn = open_index(estate_root)
        summary = dict(summary_pre)
        try:
            conn.isolation_level = None
            conn.execute("BEGIN IMMEDIATE")
            now = utc_now()
            for plan in pending_plans:
                cid = plan["cid"]
                removed = 0
                for old_path in plan["removed_paths"]:
                    cids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE path = ?", (old_path,)).fetchall()]
                    _delete_chunks_fts_by_ids(conn, cids)
                    conn.execute("DELETE FROM chunks WHERE path = ?", (old_path,))
                    conn.execute("DELETE FROM files WHERE path = ?", (old_path,))
                    removed += 1

                indexed = 0
                for upd in plan["updates"]:
                    norm_path = upd["path"]
                    old_cids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE path = ?", (norm_path,)).fetchall()]
                    _delete_chunks_fts_by_ids(conn, old_cids)
                    conn.execute("DELETE FROM chunks WHERE path = ?", (norm_path,))
                    conn.execute(
                        "INSERT OR REPLACE INTO files VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
                        (norm_path, cid, upd["title"], upd["sha256"], upd["mtime_ns"], upd["size_bytes"], upd["lifecycle"], now),
                    )
                    for ch in upd["chunks"]:
                        cur = conn.execute(
                            "INSERT INTO chunks (path, collection_id, heading, start_line, end_line, body) VALUES (?, ?, ?, ?, ?, ?)",
                            (norm_path, cid, ch["heading"], ch["start_line"], ch["end_line"], ch["body"]),
                        )
                        conn.execute(
                            "INSERT INTO chunks_fts (rowid, chunk_id, collection_id, path, heading, body) VALUES (?, ?, ?, ?, ?, ?)",
                            (cur.lastrowid, cur.lastrowid, cid, norm_path, ch["heading"], ch["body"]),
                        )
                    indexed += 1

                # Always stamp both ISO and epoch refresh markers when writing so TTL resets cleanly even on 0-change runs.
                conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (f"last_refresh:{cid}", now))
                conn.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (f"last_refresh_ts:{cid}", f"{time.time():.3f}"))
                summary[cid] = {
                    "available": True,
                    "root": plan["root"],
                    "total_files": plan["total_files"],
                    "indexed": indexed,
                    "skipped": plan["skipped"],
                    "removed": removed,
                }
            conn.execute("COMMIT")
            return {
                "schema": "nova-knowledge-refresh/v1",
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                "collections": summary,
            }
        except sqlite3.OperationalError as exc:
            last_exc = exc
            try:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            if ("locked" in str(exc).lower() or "busy" in str(exc).lower()) and attempt < 9:
                time.sleep(0.05 * (attempt + 1))
                continue
            raise
        except BaseException:
            try:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            conn.close()
    assert last_exc is not None
    raise last_exc


def build_fts_query(query: str, expand: str | None = None, mode: str = "and") -> str:
    quoted = re.findall(r'"([^"]+)"', query)
    remainder = re.sub(r'"[^"]+"', " ", query)
    parts: list[str] = [f'"{q.strip()}"' for q in quoted if q.strip()]
    base_tokens = TOKEN_RE.findall(remainder.lower())
    joiner = " AND " if mode == "and" else " OR "
    if base_tokens:
        parts.append("(" + joiner.join(f'"{t}"*' for t in base_tokens[:14]) + ")")
    expr = " AND ".join(parts) if parts else ""
    if expand:
        exp_tokens = TOKEN_RE.findall(expand.lower())
        if exp_tokens:
            exp_clause = " OR ".join(f'"{t}"*' for t in exp_tokens[:10])
            expr = f"({expr}) OR ({exp_clause})" if expr else exp_clause
    return expr


def verify_live_hash(path_str: str, expected_sha: str) -> tuple[bool, str | None]:
    p = Path(path_str)
    if not p.is_file():
        return False, "missing"
    try:
        actual = sha256_bytes(p.read_bytes())
    except OSError:
        return False, "unreadable"
    if actual != expected_sha:
        return False, "changed_since_index"
    return True, actual


def cmd_search(args: argparse.Namespace, estate_root: Path, cfg: dict[str, Any]) -> int:
    t0 = time.perf_counter()
    include_all = bool(getattr(args, "all", False))
    force_refresh = bool(getattr(args, "refresh", False))
    skip_refresh = bool(getattr(args, "no_refresh", False))
    active_cols, skipped_default = _select_search_collections(cfg, scope=args.scope, include_all=include_all)
    active_ids = [str(c["id"]) for c in active_cols]

    refresh_receipt: dict[str, Any] | None = None
    if not skip_refresh and active_ids:
        refresh_receipt = refresh_collections(
            estate_root,
            cfg,
            scope=args.scope,
            target_ids=None if args.scope else active_ids,
            force=False,
            respect_ttl=not force_refresh,
        )

    conn = open_index(estate_root, readonly=True)
    try:
        if args.scope:
            where_scope = " AND c.collection_id = ?"
            params_scope: list[Any] = [args.scope]
        elif skipped_default:
            if not active_ids:
                where_scope = " AND 1 = 0"
                params_scope = []
            else:
                placeholders = ", ".join("?" for _ in active_ids)
                where_scope = f" AND c.collection_id IN ({placeholders})"
                params_scope = list(active_ids)
        else:
            where_scope = ""
            params_scope = []

        def run_query(mode: str) -> list[sqlite3.Row]:
            expr = build_fts_query(args.query, args.expand, mode=mode)
            if not expr:
                return []
            order_lifecycle = "" if args.history else "CASE f.lifecycle WHEN 'active' THEN 0 ELSE 1 END, "
            sql = (
                "SELECT c.chunk_id, c.path, c.collection_id, c.heading, c.start_line, c.end_line, "
                "c.body, f.title, f.sha256, f.lifecycle, bm25(chunks_fts) AS rank "
                "FROM chunks_fts "
                "JOIN chunks c ON c.chunk_id = chunks_fts.chunk_id "
                "JOIN files f ON f.path = c.path "
                f"WHERE chunks_fts MATCH ?{where_scope} "
                f"ORDER BY {order_lifecycle}rank "
                "LIMIT ?"
            )
            return conn.execute(sql, [expr, *params_scope, args.limit * 2]).fetchall()

        mode = "fts-and"
        rows = run_query("and")
        if not rows:
            mode = "fts-or"
            rows = run_query("or")

        hits: list[dict[str, Any]] = []
        withheld: list[dict[str, str]] = []
        for r in rows:
            if len(hits) >= args.limit:
                break
            ok, reason = verify_live_hash(r["path"], r["sha256"])
            if not ok:
                withheld.append({"path": r["path"], "reason": str(reason)})
                continue
            snippet = r["body"][:360].replace("\r\n", "\n").strip()
            hits.append(
                {
                    "collection": r["collection_id"],
                    "path": r["path"],
                    "title": r["title"],
                    "heading": r["heading"],
                    "start_line": r["start_line"],
                    "end_line": r["end_line"],
                    "sha256": r["sha256"],
                    "lifecycle": r["lifecycle"],
                    "snippet": snippet,
                }
            )
        payload = {
            "schema": "nova-knowledge-search/v1",
            "query": args.query,
            "scope": args.scope,
            "include_all": include_all,
            "skipped_default": skipped_default,
            "refresh_skipped": skip_refresh,
            "ttl_skipped": [
                cid
                for cid, info in ((refresh_receipt or {}).get("collections") or {}).items()
                if isinstance(info, dict) and info.get("ttl_skipped")
            ],
            "mode": mode,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "count": len(hits),
            "hits": hits,
            "withheld_stale": withheld,
        }
    finally:
        conn.close()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(f"KNOWLEDGE SEARCH '{args.query}' ({len(hits)} hit(s) in {payload['elapsed_ms']} ms | {mode})")
    if skipped_default:
        print(f"  (skipped by default: {', '.join(skipped_default)}; pass --all or --scope <id> to include)")
    for h in hits:
        print(f"  [{h['collection']}] {h['title']} — {h['heading']} (L{h['start_line']}-L{h['end_line']})")
        print(f"     path: {h['path']}")
        first = h["snippet"].splitlines()[0] if h["snippet"] else ""
        print(f"     {first[:160]}")
    return 0


def cmd_open(args: argparse.Namespace, estate_root: Path) -> int:
    p = Path(args.path).expanduser().resolve(strict=False)
    if not p.is_file():
        print(json.dumps({"error": "missing_file", "path": p.as_posix()}))
        return 2
    raw = p.read_bytes()
    actual_sha = sha256_bytes(raw)
    lines = raw.decode("utf-8", errors="replace").splitlines()
    start = max(1, args.start or 1)
    end = min(len(lines), args.end or len(lines))
    content = "\n".join(lines[start - 1 : end])

    conn = open_index(estate_root, readonly=True)
    try:
        row = conn.execute("SELECT sha256 FROM files WHERE path = ?", (p.as_posix(),)).fetchone()
        changed = bool(row and row["sha256"] != actual_sha)
    finally:
        conn.close()

    if args.json:
        print(
            json.dumps(
                {
                    "schema": "nova-knowledge-open/v1",
                    "path": p.as_posix(),
                    "sha256": actual_sha,
                    "changed_since_index": changed,
                    "start_line": start,
                    "end_line": end,
                    "total_lines": len(lines),
                    "content": content,
                },
                indent=2,
                ensure_ascii=False,
            )
        )
    else:
        print(content)
    return 0


def cmd_related(args: argparse.Namespace, estate_root: Path) -> int:
    p = Path(args.path).expanduser().resolve(strict=False)
    if not p.is_file():
        print(json.dumps({"error": "missing_file", "path": p.as_posix()}))
        return 2
    text = p.read_text(encoding="utf-8", errors="replace")
    authored = sorted(set(WIKILINK_RE.findall(text) + [m for m in MDLINK_RE.findall(text) if not m.startswith(("http://", "https://", "mailto:"))]))
    tokens = [t for t in TOKEN_RE.findall(p.stem.lower() + " " + text[:800].lower()) if len(t) >= 4]
    query_terms = " ".join(dict.fromkeys(tokens[:8]))
    leads: list[dict[str, Any]] = []
    if query_terms:
        conn = open_index(estate_root, readonly=True)
        try:
            expr = build_fts_query(query_terms, mode="or")
            rows = conn.execute(
                "SELECT DISTINCT f.path, f.title, f.collection_id FROM chunks_fts "
                "JOIN chunks c ON c.chunk_id = chunks_fts.chunk_id "
                "JOIN files f ON f.path = c.path "
                "WHERE chunks_fts MATCH ? AND f.path != ? LIMIT ?",
                (expr, p.as_posix(), args.limit),
            ).fetchall()
            leads = [dict(r) for r in rows]
        finally:
            conn.close()
    print(
        json.dumps(
            {
                "schema": "nova-knowledge-related/v1",
                "path": p.as_posix(),
                "authored_links": authored,
                "lexical_leads": leads,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_context(args: argparse.Namespace, estate_root: Path, cfg: dict[str, Any]) -> int:
    # Reuse search logic and pack cited excerpts up to --max-chars
    include_all = bool(getattr(args, "all", False))
    force_refresh = bool(getattr(args, "refresh", False))
    skip_refresh = bool(getattr(args, "no_refresh", False))
    active_cols, skipped_default = _select_search_collections(cfg, scope=args.scope, include_all=include_all)
    active_ids = [str(c["id"]) for c in active_cols]
    if not skip_refresh and active_ids:
        refresh_collections(
            estate_root,
            cfg,
            scope=args.scope,
            target_ids=None if args.scope else active_ids,
            force=False,
            respect_ttl=not force_refresh,
        )
    conn = open_index(estate_root, readonly=True)
    try:
        if args.scope:
            where_scope = " AND c.collection_id = ?"
            params_scope: list[Any] = [args.scope]
        elif skipped_default:
            if not active_ids:
                where_scope = " AND 1 = 0"
                params_scope = []
            else:
                placeholders = ", ".join("?" for _ in active_ids)
                where_scope = f" AND c.collection_id IN ({placeholders})"
                params_scope = list(active_ids)
        else:
            where_scope = ""
            params_scope = []
        expr = build_fts_query(args.query, mode="and")
        rows = conn.execute(
            "SELECT c.path, c.collection_id, c.heading, c.start_line, c.end_line, c.body, f.title, f.sha256 "
            "FROM chunks_fts JOIN chunks c ON c.chunk_id = chunks_fts.chunk_id "
            "JOIN files f ON f.path = c.path "
            f"WHERE chunks_fts MATCH ?{where_scope} ORDER BY bm25(chunks_fts) LIMIT 20",
            [expr, *params_scope],
        ).fetchall() if expr else []
        if not rows and expr:
            expr = build_fts_query(args.query, mode="or")
            rows = conn.execute(
                "SELECT c.path, c.collection_id, c.heading, c.start_line, c.end_line, c.body, f.title, f.sha256 "
                "FROM chunks_fts JOIN chunks c ON c.chunk_id = chunks_fts.chunk_id "
                "JOIN files f ON f.path = c.path "
                f"WHERE chunks_fts MATCH ?{where_scope} ORDER BY bm25(chunks_fts) LIMIT 20",
                [expr, *params_scope],
            ).fetchall()
    finally:
        conn.close()

    blocks: list[dict[str, Any]] = []
    omitted = 0
    used = 0
    for r in rows:
        ok, _ = verify_live_hash(r["path"], r["sha256"])
        if not ok:
            omitted += 1
            continue
        body = r["body"].strip()
        if used + len(body) > args.max_chars:
            omitted += 1
            continue
        blocks.append(
            {
                "collection": r["collection_id"],
                "path": r["path"],
                "title": r["title"],
                "heading": r["heading"],
                "lines": f"L{r['start_line']}-L{r['end_line']}",
                "body": body,
            }
        )
        used += len(body)

    print(
        json.dumps(
            {
                "schema": "nova-knowledge-context/v1",
                "query": args.query,
                "skipped_default": skipped_default,
                "max_chars": args.max_chars,
                "used_chars": used,
                "included_count": len(blocks),
                "omitted_count": omitted,
                "blocks": blocks,
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_capture(args: argparse.Namespace, estate_root: Path, cfg: dict[str, Any]) -> int:
    safe_title = re.sub(r'[<>:"/\\|?*]+', "", args.title).strip()
    if not safe_title:
        raise RuntimeError("Note title cannot be empty")
    target_dir = estate_root / "Our Wiki" / args.folder
    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{safe_title}.md"
    if target.exists():
        raise RuntimeError(f"Refusing to overwrite existing wiki note: {target}")
    body = Path(args.body_file).read_text(encoding="utf-8")
    if not body.lstrip().startswith("# "):
        body = f"# {safe_title}\n\n" + body
    if not body.endswith("\n"):
        body += "\n"
    atomic_write_bytes(target, body.encode("utf-8"))
    refresh_collections(estate_root, cfg, scope="wiki", force=False)
    print(
        json.dumps(
            {
                "schema": "nova-knowledge-capture/v1",
                "created": target.as_posix(),
                "sha256": sha256_bytes(body.encode("utf-8")),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_add_source(args: argparse.Namespace, estate_root: Path, cfg_path: Path, cfg: dict[str, Any]) -> int:
    cid = re.sub(r"[^a-z0-9_-]+", "-", args.id.lower()).strip("-")
    if not cid:
        raise RuntimeError("Collection ID must contain letters or digits")
    root = Path(args.path).expanduser().resolve(strict=False)
    if not root.is_dir():
        raise RuntimeError(f"Source directory does not exist: {root}")
    cols = [c for c in cfg.get("collections", []) if c.get("id") != cid]
    new_col: dict[str, Any] = {
        "id": cid,
        "name": args.name or root.name,
        "root": root.as_posix(),
        "role": args.role,
        "extensions": list(DEFAULT_EXTENSIONS),
        "exclude_dirs": [],
        "refresh_policy": "on-use",
    }
    if getattr(args, "no_default_search", False):
        new_col["default_search"] = False
    min_iv = float(getattr(args, "refresh_min_interval_s", 0.0) or 0.0)
    if math.isfinite(min_iv) and min_iv > 0.0:
        new_col["refresh_min_interval_s"] = min_iv
    cols.append(new_col)
    cfg["collections"] = cols
    excl = [
        str(x).strip()
        for x in (cfg.get("excluded_collection_ids") or [])
        if isinstance(x, str) and str(x).strip() and str(x).strip() != cid
    ]
    if excl or "excluded_collection_ids" in cfg:
        cfg["excluded_collection_ids"] = sorted(set(excl))
    cfg["updated_at"] = utc_now()
    atomic_json(cfg_path, cfg)
    receipt = refresh_collections(estate_root, cfg, scope=cid, force=False)
    print(json.dumps({"schema": "nova-knowledge-add-source/v1", "id": cid, "root": root.as_posix(), "refresh": receipt}, indent=2, ensure_ascii=False))
    return 0


def cmd_remove_source(args: argparse.Namespace, estate_root: Path, cfg_path: Path, cfg: dict[str, Any]) -> int:
    before = len(cfg.get("collections", []))
    cfg["collections"] = [c for c in cfg.get("collections", []) if c.get("id") != args.id]
    removed = before - len(cfg["collections"])
    excl = {
        str(x).strip()
        for x in (cfg.get("excluded_collection_ids") or [])
        if isinstance(x, str) and str(x).strip()
    }
    if removed or args.id in {"lucerna", "wiki", "prompt-archive"}:
        excl.add(str(args.id).strip())
        cfg["excluded_collection_ids"] = sorted(excl)
        cfg["updated_at"] = utc_now()
        atomic_json(cfg_path, cfg)
    if removed:
        conn = open_index(estate_root)
        try:
            cids = [r[0] for r in conn.execute("SELECT chunk_id FROM chunks WHERE collection_id = ?", (args.id,)).fetchall()]
            _delete_chunks_fts_by_ids(conn, cids)
            conn.execute("DELETE FROM chunks WHERE collection_id = ?", (args.id,))
            conn.execute("DELETE FROM files WHERE collection_id = ?", (args.id,))
            conn.commit()
        finally:
            conn.close()
    print(json.dumps({"schema": "nova-knowledge-remove-source/v1", "id": args.id, "removed": removed}, indent=2, ensure_ascii=False))
    return 0


def _parse_yaml_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse lightweight YAML frontmatter emitted by Prompt Archive entries (stdlib only)."""
    if not text.startswith("---"):
        return {}, text
    lines = text.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, text
    end_idx = None
    for i in range(1, min(len(lines), 80)):
        if lines[i].strip() == "---":
            end_idx = i
            break
    if end_idx is None:
        return {}, text
    meta: dict[str, Any] = {}
    for line in lines[1:end_idx]:
        if ":" not in line:
            continue
        k, v = line.split(":", 1)
        k = k.strip().lower()
        v = v.strip()
        if not k or not v:
            continue
        if v.startswith("[") and v.endswith("]"):
            try:
                parsed = json.loads(v)
                if isinstance(parsed, list):
                    meta[k] = [str(x).strip() for x in parsed if str(x).strip()]
                    continue
            except json.JSONDecodeError:
                inner = v[1:-1].strip()
                meta[k] = [x.strip().strip('"').strip("'") for x in inner.split(",") if x.strip()]
                continue
        if (v.startswith('"') and v.endswith('"')) or (v.startswith("'") and v.endswith("'")):
            try:
                meta[k] = json.loads(v) if v.startswith('"') else v[1:-1]
            except json.JSONDecodeError:
                meta[k] = v[1:-1]
        else:
            meta[k] = v
    rest = "\n".join(lines[end_idx + 1 :]).lstrip("\n")
    return meta, rest


def _extract_exact_archive_text(body_without_fm: str) -> str:
    """Extract exact prompt text from prompt-archive markers if present, else return body."""
    m = re.search(
        r"<!--\s*prompt-archive:exact:start\s*-->\s*(`{3,})[^\n]*\n(.*?)\n\1\s*<!--\s*prompt-archive:exact:end\s*-->",
        body_without_fm,
        flags=re.DOTALL,
    )
    if m:
        return m.group(2) + "\n"
    return body_without_fm


def _extract_annotations(body_without_fm: str) -> str:
    m = re.search(
        r"<!--\s*prompt-archive:annotations:start\s*-->(.*?)<!--\s*prompt-archive:annotations:end\s*-->",
        body_without_fm,
        flags=re.DOTALL,
    )
    if not m:
        return ""
    note = m.group(1).strip()
    if note.startswith("Add usage notes, examples, observations, and links here."):
        return ""
    return note


def _load_existing_library_js(data_js_path: Path) -> dict[str, Any] | None:
    if not data_js_path.is_file():
        return None
    try:
        raw = data_js_path.read_text(encoding="utf-8", errors="replace").strip()
        if "=" not in raw:
            return None
        json_part = raw.split("=", 1)[1].strip().rstrip(";").strip()
        parsed = json.loads(json_part)
        return parsed if isinstance(parsed, dict) else None
    except (OSError, json.JSONDecodeError):
        return None


def cmd_rebuild_prompts(args: argparse.Namespace, estate_root: Path, cfg: dict[str, Any]) -> int:
    """Rebuild Prompt Archive SQLite FTS5 index, JSON metadata, and offline HTML Prompt Library data.js."""
    t0 = time.perf_counter()
    wiki_root = estate_root / "Our Wiki"
    entries_dir = wiki_root / "Notes" / "Prompt Archive" / "Entries"
    if not entries_dir.is_dir():
        print(json.dumps({"schema": "nova-prompt-archive-rebuild/v1", "status": "no_entries_dir", "path": entries_dir.as_posix()}))
        return 0

    lib_dir = wiki_root / "Attachments" / "Prompt Library"
    existing_lib = _load_existing_library_js(lib_dir / "data.js") or {}
    existing_by_id: dict[str, dict[str, Any]] = {}
    existing_by_note: dict[str, dict[str, Any]] = {}
    for prev in existing_lib.get("entries", []) if isinstance(existing_lib.get("entries"), list) else []:
        if isinstance(prev, dict):
            if prev.get("id"):
                existing_by_id[str(prev["id"])] = prev
            if prev.get("note"):
                existing_by_note[str(prev["note"])] = prev

    records: list[dict[str, Any]] = []
    viewer_entries: list[dict[str, Any]] = []
    topic_counts: dict[str, int] = {}
    kind_counts: dict[str, int] = {}
    all_roots: set[str] = set()

    for md in sorted(entries_dir.glob("*.md")):
        raw = md.read_bytes()
        text = raw.decode("utf-8", errors="replace")
        # Ignore a Windows UTF-8 signature only for frontmatter recognition.
        # Keep the original text for SQLite and the raw bytes for its digest.
        fm, rest = _parse_yaml_frontmatter(text.removeprefix("\ufeff"))
        rel_note = md.relative_to(wiki_root).as_posix()

        default_title = md.stem.split("--")[0].strip()
        fm_title = str(fm.get("title") or "").strip()
        title = fm_title or default_title
        title_locked = bool(fm_title)
        summary = ""
        category = "General"
        tags: list[str] = [str(t) for t in fm.get("tags", [])] if isinstance(fm.get("tags"), list) else []
        header_section = re.split(r"<!--\s*prompt-archive:exact:start\s*-->", rest, maxsplit=1)[0]
        for line in header_section.splitlines()[:40]:
            s = line.strip()
            if s.startswith("```"):
                break
            if s.startswith("# ") and not title_locked:
                title = s[2:].strip()
                title_locked = True
            elif s.lower().startswith("**category:**") or s.lower().startswith("category:"):
                category = s.split(":", 1)[1].strip().strip("*")
            elif s.lower().startswith("**tags:**") or s.lower().startswith("tags:"):
                tags = [t.strip().strip("`") for t in s.split(":", 1)[1].split(",") if t.strip()]
            elif not summary and s and not s.startswith(("#", "---", ">", "!", "*", "-", "[", "<!--")):
                summary = s[:260]

        exact_body = _extract_exact_archive_text(rest)
        # The owner may have edited the text without changing the original frontmatter.
        body_sha = sha256_bytes(exact_body.encode("utf-8"))
        rec_id = str(fm.get("archive_id") or ("p-" + hashlib.sha256(md.name.encode("utf-8")).hexdigest()[:20]))
        prev = existing_by_id.get(rec_id) or existing_by_note.get(rel_note) or {}

        topics = fm.get("subjects") if isinstance(fm.get("subjects"), list) and fm.get("subjects") else prev.get("topics")
        if not isinstance(topics, list) or not topics:
            topics = [category]
        else:
            topics = [str(t) for t in topics]
        if category == "General" and topics:
            category = topics[0]

        roots = fm.get("source_collections") if isinstance(fm.get("source_collections"), list) and fm.get("source_collections") else prev.get("roots")
        if not isinstance(roots, list) or not roots:
            roots = ["Our Wiki Prompt Archive"]
        else:
            roots = [str(r) for r in roots]

        aliases = fm.get("aliases") if isinstance(fm.get("aliases"), list) and fm.get("aliases") else prev.get("aliases")
        if not isinstance(aliases, list) or not aliases:
            aliases = [title]
        else:
            aliases = [str(a) for a in aliases]

        kind = str(fm.get("entry_type") or prev.get("kind") or "Prompt")
        form = str(fm.get("prompt_form") or prev.get("form") or "")
        preview = re.sub(r"\s+", " ", exact_body).strip()[:220]
        annotations = _extract_annotations(rest) or str(prev.get("wiki_annotations") or "")

        sources = prev.get("sources")
        # Regenerate a single whole-note pointer with the current name and body.
        # Preserve separate original sources, excerpts and snapshots as provenance.
        if isinstance(sources, list) and len(sources) == 1 and isinstance(sources[0], dict):
            source = sources[0]
            if (
                source.get("path") == prev.get("note")
                and source.get("start") == 0
                and source.get("end") == len(prev.get("body") or "")
                and source.get("source_sha256") == prev.get("body_sha256")
                and not source.get("snapshot")
            ):
                sources = [dict(source, path=rel_note, end=len(exact_body), source_sha256=body_sha)]
        if not isinstance(sources, list) or not sources:
            sources = [
                {
                    "root": roots[0],
                    "path": rel_note,
                    "start": 0,
                    "end": len(exact_body),
                    "encoding": "utf-8",
                    "confidence": "exact",
                    "source_sha256": body_sha,
                }
            ]

        for t in topics:
            topic_counts[t] = topic_counts.get(t, 0) + 1
        kind_counts[kind] = kind_counts.get(kind, 0) + 1
        all_roots.update(roots)

        records.append(
            {
                "id": rec_id,
                "title": title,
                "file": md.name,
                "rel_path": rel_note,
                "category": category,
                "tags": tags,
                "summary": summary or title,
                "sha256": sha256_bytes(raw),
                "bytes": len(raw),
                "characters": len(exact_body),
                "body": text,
            }
        )

        v_entry: dict[str, Any] = {
            "id": rec_id,
            "title": title,
            "aliases": aliases,
            "tags": [t for t in tags if t != "prompt-archive"],
            "kind": kind,
            "form": form,
            "topics": topics,
            "roots": roots,
            "body": exact_body,
            "characters": len(exact_body),
            "body_sha256": body_sha,
            "context": str(prev.get("context") or ""),
            "parts": prev.get("parts") if isinstance(prev.get("parts"), list) else [],
            "parents": prev.get("parents") if isinstance(prev.get("parents"), list) else [],
            "children": prev.get("children") if isinstance(prev.get("children"), list) else [],
            "similar": prev.get("similar") if isinstance(prev.get("similar"), list) else [],
            "sources": sources,
            "note": rel_note,
            "preview": preview,
        }
        if isinstance(prev.get("label"), dict):
            lbl_img = str(prev["label"].get("image") or "")
            if lbl_img and (lib_dir / lbl_img).is_file():
                v_entry["label"] = prev["label"]
        else:
            img_m = re.search(r"!\[([^\]]*)\]\([^)]*?(labels/[A-Za-z0-9][A-Za-z0-9._-]*\.(?:png|jpe?g|webp))\)", rest, flags=re.IGNORECASE)
            if img_m and (lib_dir / img_m.group(2)).is_file():
                v_entry["label"] = {"image": img_m.group(2), "alt": img_m.group(1) or title}
        desc = str(prev.get("description") or summary or "")
        if desc:
            v_entry["description"] = desc
        if annotations:
            v_entry["wiki_annotations"] = annotations
        viewer_entries.append(v_entry)

    pa_meta_dir = wiki_root / ".nova" / "prompt-archive"
    pa_meta_dir.mkdir(parents=True, exist_ok=True)

    # In-place WAL transactional SQLite rebuild (Windows concurrent-reader safe)
    db_path = pa_meta_dir / "library.sqlite3"
    for attempt in range(10):
        conn = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
        try:
            _configure_sqlite_wal(conn)
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS entries (
                    id TEXT PRIMARY KEY,
                    title TEXT NOT NULL,
                    file TEXT NOT NULL,
                    rel_path TEXT NOT NULL,
                    category TEXT NOT NULL,
                    tags TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    sha256 TEXT NOT NULL,
                    body TEXT NOT NULL
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS entries_fts USING fts5(
                    id UNINDEXED, title, category, tags, summary, body,
                    tokenize='unicode61'
                );
                """
            )
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM entries")
            conn.execute("DELETE FROM entries_fts")
            for rec in records:
                tag_str = ", ".join(rec["tags"])
                conn.execute(
                    "INSERT INTO entries VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (rec["id"], rec["title"], rec["file"], rec["rel_path"], rec["category"], tag_str, rec["summary"], rec["sha256"], rec["body"]),
                )
                conn.execute(
                    "INSERT INTO entries_fts VALUES (?, ?, ?, ?, ?, ?)",
                    (rec["id"], rec["title"], rec["category"], tag_str, rec["summary"], rec["body"]),
                )
            conn.execute("COMMIT")
            break
        except sqlite3.OperationalError as exc:
            try:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            if ("locked" in str(exc).lower() or "busy" in str(exc).lower()) and attempt < 9:
                time.sleep(0.05 * (attempt + 1))
                continue
            raise
        except sqlite3.DatabaseError:
            try:
                conn.close()
            except sqlite3.Error:
                pass
            if attempt == 0:
                for p_clean in (db_path, Path(str(db_path) + "-wal"), Path(str(db_path) + "-shm")):
                    p_clean.unlink(missing_ok=True)
                continue
            raise
        except BaseException:
            try:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            raise
        finally:
            try:
                conn.close()
            except sqlite3.Error:
                pass

    compact_entries = [{k: v for k, v in rec.items() if k != "body"} for rec in records]
    now = utc_now()
    atomic_json(pa_meta_dir / "entries.json", {"updated_at": now, "count": len(records), "entries": compact_entries})
    atomic_json(
        pa_meta_dir / "summary.json",
        {
            "updated_at": now,
            "count": len(records),
            "categories": sorted({r["category"] for r in records}),
        },
    )

    # Update offline Prompt Library data.js in the exact window.PROMPT_LIBRARY schema library.js consumes
    data_js_updated = False
    if lib_dir.is_dir() and args.update_html_data:
        prev_summary = existing_lib.get("summary") if isinstance(existing_lib.get("summary"), dict) else {}
        if (estate_root / "knowledge" / "lucerna").is_dir() or len(viewer_entries) >= 100:
            edition = "Nova Emergent"
        else:
            edition = str(prev_summary.get("edition") or "Nova Free")
        lib_payload = {
            "summary": {
                "date": now[:10],
                "edition": edition,
                "roots": max(1, len(all_roots)),
                "files": len(viewer_entries),
                "dispositions": {"imported": len(viewer_entries)},
                "entries": len(viewer_entries),
                "kinds": kind_counts,
            },
            "entries": viewer_entries,
            "topicCounts": topic_counts,
        }
        js_payload = "window.PROMPT_LIBRARY = " + json.dumps(lib_payload, ensure_ascii=False) + ";\n"
        atomic_write_bytes(lib_dir / "data.js", js_payload.encode("utf-8"))
        data_js_updated = True

    refresh_collections(estate_root, cfg, scope="prompt-archive", force=False)
    print(
        json.dumps(
            {
                "schema": "nova-prompt-archive-rebuild/v1",
                "count": len(records),
                "sqlite": db_path.as_posix(),
                "data_js_updated": data_js_updated,
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_status(args: argparse.Namespace, estate_root: Path, cfg_path: Path, cfg: dict[str, Any]) -> int:
    conn = open_index(estate_root, readonly=True)
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        cols_status = []
        for col in cfg.get("collections", []):
            cid = str(col["id"])
            root = Path(col["root"]).expanduser()
            file_count = conn.execute("SELECT COUNT(*) FROM files WHERE collection_id = ?", (cid,)).fetchone()[0]
            chunk_count = conn.execute("SELECT COUNT(*) FROM chunks WHERE collection_id = ?", (cid,)).fetchone()[0]
            cols_status.append(
                {
                    "id": cid,
                    "name": col.get("name", cid),
                    "root": root.as_posix(),
                    "available": root.is_dir(),
                    "role": col.get("role", ""),
                    "default_search": _is_default_search(col),
                    "refresh_min_interval_s": _parse_min_interval_s(col),
                    "indexed_files": file_count,
                    "indexed_chunks": chunk_count,
                    "last_refresh": meta.get(f"last_refresh:{cid}"),
                }
            )
    finally:
        conn.close()
    payload = {
        "schema": "nova-knowledge-status/v1",
        "config": cfg_path.as_posix(),
        "index_db": (knowledge_dir(estate_root) / "knowledge.sqlite3").as_posix(),
        "collections": cols_status,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Nova Knowledge Bridge — portable FTS5 search, safe wiki capture, and Prompt Archive rebuild")
    p.add_argument("--estate-root", help="Override NOVA_DATA_ROOT")
    p.add_argument("--config", help="Override sources.json path")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Bootstrap sources.json if absent and index configured collections")
    sub.add_parser("status", help="Show configured collections and index counts")

    sp = sub.add_parser("refresh", help="Refresh lexical index for one or all collections")
    sp.add_argument("--scope")
    sp.add_argument("--force", action="store_true")

    sp = sub.add_parser("search", help="Scoped BM25 lexical search with live-hash verification")
    sp.add_argument("query")
    sp.add_argument("--scope")
    sp.add_argument("--all", action="store_true", help="Include collections marked default_search: false")
    sp.add_argument("--expand")
    sp.add_argument("--limit", type=int, default=10)
    sp.add_argument("--history", action="store_true")
    ref_grp = sp.add_mutually_exclusive_group()
    ref_grp.add_argument("--refresh", action="store_true", help="Bypass per-collection refresh_min_interval_s TTL")
    ref_grp.add_argument("--no-refresh", action="store_true", help="Query existing index without walking disk first")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("open", help="Read live original source text with hash verification")
    sp.add_argument("path")
    sp.add_argument("--start", type=int)
    sp.add_argument("--end", type=int)
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("related", help="Show authored links and lexical similarity leads")
    sp.add_argument("path")
    sp.add_argument("--limit", type=int, default=8)

    sp = sub.add_parser("context", help="Assemble a bounded, line-cited context packet")
    sp.add_argument("query")
    sp.add_argument("--scope")
    sp.add_argument("--all", action="store_true", help="Include collections marked default_search: false")
    ctx_ref = sp.add_mutually_exclusive_group()
    ctx_ref.add_argument("--refresh", action="store_true", help="Bypass per-collection refresh_min_interval_s TTL")
    ctx_ref.add_argument("--no-refresh", action="store_true", help="Query existing index without walking disk first")
    sp.add_argument("--max-chars", type=int, default=12000)

    sp = sub.add_parser("capture", help="Atomically create a new Our Wiki note without overwriting")
    sp.add_argument("title")
    sp.add_argument("--body-file", required=True)
    sp.add_argument("--folder", default="Notes")

    sp = sub.add_parser("add-source", help="Mount an additional text/Markdown collection into sources.json")
    sp.add_argument("id")
    sp.add_argument("path")
    sp.add_argument("--role", required=True)
    sp.add_argument("--name")
    sp.add_argument("--no-default-search", action="store_true", help="Exclude from unscoped default searches unless --all or --scope is passed")
    sp.add_argument("--refresh-min-interval-s", type=float, default=0.0, help="Optional TTL seconds to debounce synchronous refresh on search")

    sp = sub.add_parser("remove-source", help="Unmount a collection from sources.json and purge its disposable index")
    sp.add_argument("id")

    sp = sub.add_parser("rebuild-prompts", help="Rebuild Prompt Archive SQLite FTS index and metadata")
    sp.add_argument("--update-html-data", action="store_true", help="Also regenerate Attachments/Prompt Library/data.js")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    estate_root = resolve_estate_root(args.estate_root)
    cfg_override = Path(args.config).expanduser().resolve(strict=False) if args.config else None
    cfg_path, cfg, created = ensure_sources(estate_root, cfg_override)

    if args.command == "init":
        receipt = refresh_collections(estate_root, cfg, force=False)
        print(json.dumps({"schema": "nova-knowledge-init/v1", "sources_created": created, "config": cfg_path.as_posix(), "refresh": receipt}, indent=2, ensure_ascii=False))
        return 0
    if args.command == "status":
        return cmd_status(args, estate_root, cfg_path, cfg)
    if args.command == "refresh":
        print(json.dumps(refresh_collections(estate_root, cfg, scope=args.scope, force=args.force), indent=2, ensure_ascii=False))
        return 0
    if args.command == "search":
        return cmd_search(args, estate_root, cfg)
    if args.command == "open":
        return cmd_open(args, estate_root)
    if args.command == "related":
        return cmd_related(args, estate_root)
    if args.command == "context":
        return cmd_context(args, estate_root, cfg)
    if args.command == "capture":
        return cmd_capture(args, estate_root, cfg)
    if args.command == "add-source":
        return cmd_add_source(args, estate_root, cfg_path, cfg)
    if args.command == "remove-source":
        return cmd_remove_source(args, estate_root, cfg_path, cfg)
    if args.command == "rebuild-prompts":
        return cmd_rebuild_prompts(args, estate_root, cfg)
    return 1


if __name__ == "__main__":
    import sys
    # Keep redirected JSON and wake events readable on legacy Windows code pages.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
