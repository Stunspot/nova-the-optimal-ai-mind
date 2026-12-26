#!/usr/bin/env python3
"""Portable NovaRAG — 4-Plane Compiled-Cognition Memory Engine & Hardware Recon CLI.

Cross-platform (Windows / macOS / Linux), Python 3.10+ stdlib only (optional numpy
accelerator with full pure-Python math parity fallback, zero required third-party
packages, zero hardcoded host paths). Works identically in Nova Free (28 skills /
68 Prompt Archive tools) and Nova Emergent (72 skills / 118 Prompt Archive tools).

Planes:
  P0  Doorways (Fieldcraft Map continents, Giles store doorways with static
      privacy stubs for dunbar/corkboard/restricted stores, Knowledge collections)
  P1  Model-Free Arm's Reach Capabilities (active Self/plugin skills, all 19 MIND
      v2.0.0 Faculty Cores, all working Prompt Archive tools)
  P2  Working Knowledge & Continuity (Our Wiki notes, Harness Rationale & Watch
      Triggers contrary/rationale seats, Trance & Open Reveries + crystals,
      Standing Decisions & Holds, user Yammerknit crystals in crystals/{ordinary,local}/)
  P3  Deep Archive declarative mounts via memory/novarag/registry.json

Dual Physical Privacy Compartments:
  derived/novarag/novarag_ordinary.gNNNN.sqlite3  (compartment == 'ordinary' ONLY)
  derived/novarag/novarag_local.gNNNN.sqlite3     (ordinary + local_only; ZERO restricted)

Three Portable Memory Rigs (estate/memory-rig.json):
  instant  Instant Local (0 MB, FTS5 BM25 + typed 1-hop Relational Mesh, <1s sync)
  ollama   Private Local Semantic (loopback-only raw-socket HTTP bypassing HTTP_PROXY,
           uniform options={"num_ctx": 2048}, CSLS 2*cos - rT + MAD-Z, fail-open)
  byo_api  Cloud-Assisted Semantic (stdlib HTTPS to Gemini/OpenAI, key from env/HKCU/
           <root>/local-secrets/<provider>.key, hard code-level privacy fence:
           ONLY ordinary crystals ever cross the wire; local_only strictly on-device)
"""

from __future__ import annotations

import argparse
import ctypes
import datetime as dt
import hashlib
import http.client
import importlib.util
import ipaddress
import json
import math
import os
import platform
import re
import shutil
import socket
import sqlite3
import ssl
import stat
import struct
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
from pathlib import Path
from typing import Any

_NUMPY_CHECKED = False
_NUMPY_MOD: Any = None


def _get_numpy() -> Any:
    global _NUMPY_CHECKED, _NUMPY_MOD
    if not _NUMPY_CHECKED:
        _NUMPY_CHECKED = True
        try:
            import numpy as _np  # type: ignore

            _NUMPY_MOD = _np
        except ImportError:
            _NUMPY_MOD = None
    return _NUMPY_MOD


def _numpy_available() -> bool:
    if _NUMPY_CHECKED:
        return _NUMPY_MOD is not None
    try:
        return importlib.util.find_spec("numpy") is not None
    except (ImportError, ValueError):
        return False


ENGINE_VERSION = "1.0.0"
RIG_SCHEMA = "nova-memory-rig/v1"
STATE_SCHEMA = "nova-novarag-state/v1"
REGISTRY_SCHEMA = "nova-novarag-registry/v1"
RECON_SCHEMA = "nova-recon/v1"
PLANES = ("P0", "P1", "P2", "P3")
VALID_RIGS = ("instant", "ollama", "byo_api")
VALID_AUDIENCES = ("off_prem", "local", "clean_room")
VALID_REL_TYPES = ("contradicts", "reframes", "supports", "applies_to", "child_of", "related_to")

DEFAULT_OLLAMA_URL = "http://127.0.0.1:11434"
DEFAULT_OLLAMA_MODEL = "qwen3-embedding:0.6b"
DEFAULT_OLLAMA_NUM_CTX = 2048
DEFAULT_BYO_MODELS = {
    "gemini": "gemini-embedding-001",
    "openai": "text-embedding-3-small",
}
DEFAULT_BYO_ENV_VARS = {
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "openai": ("OPENAI_API_KEY",),
}
SUPERSEDED_EMBEDDING_MODELS = frozenset(
    {
        "nomic-embed-text",
        "all-minilm",
        "mxbai-embed-large",
        "bge-small-en",
        "bge-base-en",
        "snowflake-arctic-embed",
        "text-embedding-ada-002",
        "embedding-001",
        "text-embedding-004",
    }
)
QUERY_INSTRUCT = (
    "Given a user turn or task, retrieve matching Nova memory doorways, "
    "executable capabilities, playbooks, episodes, or cognitive mechanisms."
)

# Per-plane CSLS + MAD-Z and lexical baselines
PLANE_BASELINES: dict[str, dict[str, float]] = {
    "P0": {"tau_cos": 0.34, "tau_csls": 0.24, "tau_z": 2.1, "sigma_min": 0.035, "tau_lex": 2.4},
    "P1": {"tau_cos": 0.35, "tau_csls": 0.25, "tau_z": 2.3, "sigma_min": 0.035, "tau_lex": 2.4},
    "P2": {"tau_cos": 0.34, "tau_csls": 0.25, "tau_z": 2.2, "sigma_min": 0.035, "tau_lex": 2.4},
    "P3": {"tau_cos": 0.35, "tau_csls": 0.26, "tau_z": 2.4, "sigma_min": 0.035, "tau_lex": 2.6},
}

# Compartment classification aliases
RESTRICTED_ALIASES = frozenset({"restricted", "sensitive", "secret", "confidential"})
LOCAL_ONLY_ALIASES = frozenset({"local_only", "local-only", "private", "limited"})
ORDINARY_ALIASES = frozenset({"ordinary", "public"})
RANK_TO_COMPARTMENT = {0: "ordinary", 1: "local_only", 2: "restricted"}

PRIVACY_STUB_STORES = frozenset(
    {"dunbar", "corkboard", "private", "secrets", "local-secrets", "credentials", "passwords"}
)
STATIC_PRIVACY_STUBS: dict[str, dict[str, str]] = {
    "dunbar": {
        "title": "Dunbar (People Memory — Category Stub)",
        "summary": "User-governed relational memory for people and interaction context. Private details stay strictly inside Dunbar; query via nova_estate.py run dunbar when authorized.",
        "echo": "dunbar people contacts relationships person recall",
        "invoke_handle": "nova_estate.py run dunbar -- --help",
    },
    "corkboard": {
        "title": "Corkboard (Personal Pinboard — Category Stub)",
        "summary": "Strictly user-personal low-priority reminder pinboard. Touched only on explicit user pin, check, or unpin requests via nova_estate.py run corkboard.",
        "echo": "corkboard personal reminders pinboard pinned items",
        "invoke_handle": "nova_estate.py run corkboard -- --help",
    },
}

PUBLIC_EMAIL_ALLOWLIST = frozenset(
    {
        "stunspot@collaborative-dynamics.com",
        "stunspot@collaborativedynamics.ai",
        "contact@collaborative-dynamics.com",
        "nova@collaborative-dynamics.com",
        "board@collaborative-dynamics.com",
        "support@collaborative-dynamics.com",
    }
)
PUBLIC_EMAIL_DOMAINS = frozenset({"example.com", "example.org", "example.net", "localhost", "test.local"})
SENSITIVE_FILENAMES = (".env", ".pem", ".key", ".p12", ".pfx", "dpapi", "secret", "credentials", "token")

# Hard secrets -> rank 2 (restricted, dropped from BOTH shards)
HARD_SECRET_RE = re.compile(
    r"(?:-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----|"
    r"(?<![A-Za-z0-9])sk-[A-Za-z0-9_-]{24,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])sk-proj-[A-Za-z0-9_-]{24,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])ghp_[A-Za-z0-9]{30,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{30,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{30,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])xox[baprs]-[0-9A-Za-z-]{16,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])|"
    r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d))"
)

# Local-only PII / private paths -> rank 1 (demoted to local_only)
PRIVATE_PATH_RE = re.compile(
    r"(?:local-secrets[/\\]|private-state[/\\]|[/\\]\.private(?:[/\\]|$)|"
    r"memory[/\\]dunbar[/\\]people\.sqlite3)",
    re.I,
)
TAX_WALLET_PII_RE = re.compile(
    r"(?:\bbc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{25,}\b|"
    r"\bEIN\s*[:#]?\s*\d{2}-\d{7}\b|"
    r"\brouting\s*(?:number|#|no\.?)?\s*[:#]?\s*\d{9}\b)",
    re.I,
)
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
PHONE_RE = re.compile(
    r"(?<!\d)(?:\+?1[-.\s])?(?:\(\d{3}\)[-.\s]?|\b[2-9]\d{2}[-.\s])\d{3}[-.\s]\d{4}(?!\d)"
)

INLINE_COMPARTMENT_RE = re.compile(
    r"<!--\s*(?:compartment|sensitivity|visibility|privacy)\s*:\s*[\"']?([A-Za-z0-9_-]+)[\"']?\s*-->",
    re.I,
)
BARE_HEADER_COMPARTMENT_RE = re.compile(
    r"^\s*(?:compartment|sensitivity|visibility|privacy)\s*:\s*[\"']?([A-Za-z0-9_-]+)[\"']?\s*(?:#.*)?$",
    re.I,
)
CUES_COMMENT_RE = re.compile(r"<!--\s*cues\s*:\s*(.*?)\s*-->", re.I | re.S)
FENCE_RE = re.compile(r"(`{3,})[^\n]*\n.*?\n\1", re.S)
HTML_COMMENT_RE = re.compile(r"<!--.*?-->", re.S)
NUMBERED_CONTINENT_RE = re.compile(r"^\s*\d+\.\s+\*\*([^*]+)\*\*\s*[—–\-:]\s*(.+)$")
TOKEN_RE = re.compile(r"[A-Za-z0-9]{2,}")
HIGH_SPEC_RE = re.compile(
    r"(?:[A-Z][a-z]+[A-Z][A-Za-z0-9]*|[A-Za-z0-9]+[-_][A-Za-z0-9_-]+|"
    r"\b(?:P[0-3]|EP|S-\d{4}|H-\d{4})[-:][A-Za-z0-9_-]+\b|"
    r"[A-Za-z0-9]+\.(?:py|md|json|sqlite3?|toml|yaml|yml)\b)"
)
ENV_VAR_NAME_RE = re.compile(r"^[A-Z][A-Z0-9_]{1,63}$")
BYO_MODEL_NAME_RE = re.compile(r"^[A-Za-z0-9._-]{1,128}$")
FORBIDDEN_ENV_VAR_PREFIXES = (
    "AIZA",
    "SK_",
    "SK-",
    "GHP_",
    "GHO_",
    "GITHUB_PAT_",
    "AKIA",
    "ASIA",
    "XOX",
    "BEARER",
    "YA29",
)
GEN_SHARD_RE = re.compile(r"^novarag_(?:ordinary|local)\.g(\d{4,})\.sqlite3$", re.I)

STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
        "did", "do", "does", "done", "for", "from", "get", "got", "had", "has", "have", "he",
        "her", "here", "him", "his", "how", "if", "in", "into", "is", "it", "its", "just",
        "let", "me", "more", "most", "my", "no", "not", "now", "of", "on", "one", "only", "or",
        "our", "out", "over", "put", "run", "see", "she", "should", "so", "some", "still", "such",
        "take", "than", "that", "the", "their", "them", "then", "there", "these", "they", "this",
        "those", "through", "to", "too", "up", "us", "use", "very", "want", "was", "we", "were",
        "what", "when", "where", "which", "who", "why", "will", "with", "would", "yes", "yet",
        "you", "your", "about", "after", "all", "also", "any", "back", "good", "great", "hey",
        "know", "like", "look", "make", "need", "okay", "please", "right", "show", "sure",
        "tell", "thanks", "thing", "think", "time", "today", "way", "well", "work", "yeah",
    }
)

_CREATE_NO_WINDOW = getattr(subprocess, "CREATE_NO_WINDOW", 0)
_REPARSE_ATTRIBUTE = 0x400


class NovaRAGError(RuntimeError):
    """Structured engine error with stable machine code."""

    def __init__(self, message: str, *, code: str = "NOVARAG_ERROR") -> None:
        super().__init__(message)
        self.code = code


class PrivacyFenceError(NovaRAGError):
    """Raised if any non-ordinary record ever attempts to cross the cloud API boundary."""

    def __init__(self, message: str) -> None:
        super().__init__(message, code="PRIVACY_FENCE_VIOLATION")


# ---------------------------------------------------------------------------
# Basic Helpers & Atomic I/O
# ---------------------------------------------------------------------------

def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat().replace("+00:00", "Z")


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def sha256_text(text: str) -> str:
    return sha256_bytes(text.encode("utf-8"))


def slugify(value: str, max_len: int = 64) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9]+", "-", str(value or "").strip().lower()).strip("-")
    return cleaned[:max_len] or "item"


def _os_replace_with_retry(src: Path, dst: Path) -> None:
    for attempt in range(10):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(0.015 * (attempt + 1))


def atomic_write_bytes(path: Path, raw: bytes, *, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_path = Path(tmp_name)
    try:
        if mode is not None and os.name != "nt":
            try:
                os.fchmod(fd, mode)
            except OSError:
                pass
        with os.fdopen(fd, "wb") as fh:
            fh.write(raw)
            fh.flush()
            os.fsync(fh.fileno())
        _os_replace_with_retry(tmp_path, path)
        if mode is not None and os.name != "nt":
            try:
                os.chmod(path, mode)
            except OSError:
                pass
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    raw = (json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False) + "\n").encode("utf-8")
    atomic_write_bytes(path, raw)


def read_json_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def is_link_or_reparse(path: Path) -> bool:
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            return True
        if getattr(st, "st_file_attributes", 0) & _REPARSE_ATTRIBUTE:
            return True
        return False
    except OSError:
        return False


def is_sensitive_filename(name: str) -> bool:
    low = name.lower()
    return any(pat in low for pat in SENSITIVE_FILENAMES)


def platform_default_root() -> Path:
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "Collaborative Dynamics" / "Nova"
        return Path.home() / "AppData" / "Local" / "Collaborative Dynamics" / "Nova"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Collaborative Dynamics" / "Nova"
    base = os.environ.get("XDG_DATA_HOME")
    anchor = Path(base).expanduser() if base else Path.home() / ".local" / "share"
    return anchor / "collaborative-dynamics" / "nova"


def current_estate_locator_path() -> Path:
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("LOCALAPPDATA")
        anchor = Path(base) if base else Path.home() / "AppData" / "Local"
        return anchor / "Collaborative Dynamics" / "Nova Operations" / "current-estate.json"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Collaborative Dynamics" / "Nova Operations" / "current-estate.json"
    base = os.environ.get("XDG_CONFIG_HOME")
    anchor = Path(base).expanduser() if base else Path.home() / ".config"
    return anchor / "collaborative-dynamics" / "nova" / "current-estate.json"


def resolve_estate_root(explicit: str | None) -> Path:
    if explicit:
        return Path(explicit).expanduser().resolve(strict=False)
    env_root = os.environ.get("NOVA_DATA_ROOT")
    if env_root and env_root.strip():
        return Path(env_root).expanduser().resolve(strict=False)
    loc = read_json_optional(current_estate_locator_path())
    if loc and isinstance(loc.get("root"), str) and loc["root"].strip():
        return Path(loc["root"]).expanduser().resolve(strict=False)
    return platform_default_root().resolve(strict=False)


def detect_plugin_skills_root() -> Path | None:
    cand = Path(__file__).resolve().parents[2]
    if (cand / "nova-operations").is_dir():
        return cand
    # Workbench layout: <wb>/nova-operations/scripts/novarag_engine.py
    wb = Path(__file__).resolve().parents[2]
    if (wb / "mind" / "faculty-cores").is_dir():
        return wb
    return None


def novarag_home_dir(estate_root: Path) -> Path:
    return estate_root / "memory" / "novarag"


def novarag_derived_dir(estate_root: Path) -> Path:
    return estate_root / "derived" / "novarag"


def memory_rig_path(estate_root: Path) -> Path:
    return estate_root / "estate" / "memory-rig.json"


def local_secrets_dir(estate_root: Path) -> Path:
    # Strictly OUTSIDE Our Wiki/, memory/, and estate/ so backups NEVER include secrets!
    return estate_root / "local-secrets"


# ---------------------------------------------------------------------------
# Unbounded YAML Frontmatter Parser & Privacy Sanitizer
# ---------------------------------------------------------------------------

def parse_yaml_frontmatter_unbounded(text: str) -> tuple[dict[str, Any], str]:
    """Parse YAML frontmatter of arbitrary length (zero line cap!) using Python stdlib."""
    clean = text.removeprefix("\ufeff")
    lines = clean.splitlines()
    if not lines or lines[0].strip() != "---":
        return {}, clean

    end_idx: int | None = None
    for idx in range(1, len(lines)):
        stripped = lines[idx].strip()
        if stripped in ("---", "..."):
            end_idx = idx
            break
    if end_idx is None:
        return {}, clean

    meta: dict[str, Any] = {}
    fm_lines = lines[1:end_idx]
    i = 0
    while i < len(fm_lines):
        raw_line = fm_lines[i]
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("#"):
            i += 1
            continue
        if ":" not in raw_line or raw_line.startswith((" ", "\t", "-")):
            i += 1
            continue

        key_part, val_part = raw_line.split(":", 1)
        key = key_part.strip().lower()
        val = val_part.strip()
        i += 1
        if not key:
            continue

        # Block scalar (| or >)
        if val in ("|", ">", "|-", ">-", "|+", ">+"):
            block_lines: list[str] = []
            while i < len(fm_lines):
                nxt = fm_lines[i]
                if nxt.startswith((" ", "\t")) or not nxt.strip():
                    block_lines.append(nxt.strip())
                    i += 1
                else:
                    break
            sep = "\n" if val.startswith("|") else " "
            meta[key] = sep.join(block_lines).strip()
            continue

        # Multi-line YAML sequence (`key:\n  - item1\n  - item2`)
        if not val:
            seq: list[str] = []
            while i < len(fm_lines):
                nxt = fm_lines[i]
                nst = nxt.strip()
                if not nst or nst.startswith("#"):
                    i += 1
                    continue
                if nst.startswith("- "):
                    item = _unquote_scalar(nst[2:].strip())
                    if item:
                        seq.append(item)
                    i += 1
                elif nxt.startswith((" ", "\t")) and ":" in nst:
                    # Nested map entry formatted as string if needed
                    seq.append(nst)
                    i += 1
                else:
                    break
            if seq:
                meta[key] = seq
            continue

        # Inline list `[a, b, c]`
        if val.startswith("[") and val.endswith("]"):
            try:
                parsed = json.loads(val)
                if isinstance(parsed, list):
                    meta[key] = [str(x).strip() for x in parsed if str(x).strip()]
                    continue
            except ValueError:
                pass
            inner = val[1:-1].strip()
            meta[key] = [_unquote_scalar(x.strip()) for x in inner.split(",") if x.strip()]
            continue

        # Strip unquoted trailing comment
        if not (val.startswith('"') or val.startswith("'")) and " #" in val:
            val = val.split(" #", 1)[0].strip()

        meta[key] = _unquote_scalar(val)

    rest = "\n".join(lines[end_idx + 1 :]).lstrip("\r\n")
    return meta, rest


def _unquote_scalar(raw: str) -> str:
    s = raw.strip()
    if len(s) >= 2 and s[0] == '"' and s[-1] == '"':
        try:
            decoded = json.loads(s)
            if isinstance(decoded, str):
                return decoded
        except ValueError:
            return s[1:-1]
    if len(s) >= 2 and s[0] == "'" and s[-1] == "'":
        return s[1:-1]
    return s


def classify_compartment_alias(raw: Any) -> int:
    if raw is None:
        return 0
    val = str(raw).strip().lower()
    if not val or val in ("none", "null"):
        return 0
    if val in RESTRICTED_ALIASES:
        return 2
    if val in LOCAL_ONLY_ALIASES:
        return 1
    if val in ORDINARY_ALIASES:
        return 0
    # Fail CLOSED to local_only on any unrecognized non-empty compartment/privacy label (Invariant C-4)
    return 1


def _load_dunbar_names_readonly(estate_root: Path) -> set[str]:
    """Read multi-word contact names from Dunbar read-only (NEVER immutable=1 on WAL DB)."""
    db = estate_root / "memory" / "dunbar" / "people.sqlite3"
    if not db.is_file():
        return set()
    names: set[str] = set()
    try:
        uri = f"{db.resolve().as_uri()}?mode=ro"
        conn = sqlite3.connect(uri, uri=True, timeout=2.0)
        try:
            conn.execute("PRAGMA busy_timeout=2000")
            tables = {r[0].lower() for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            for tbl in ("people", "persons", "contacts"):
                if tbl not in tables:
                    continue
                cols = {r[1].lower() for r in conn.execute(f"PRAGMA table_info({tbl})")}
                for col in ("display_name", "full_name", "name"):
                    if col in cols:
                        for (val,) in conn.execute(f"SELECT {col} FROM {tbl}"):
                            s = " ".join(str(val or "").split()).strip().lower()
                            # Multi-word names only to prevent false positives on common words
                            if " " in s and len(s) >= 6:
                                names.add(s)
        finally:
            conn.close()
    except sqlite3.DatabaseError:
        return set()
    return names


def classify_and_screen_text(
    text: str,
    fm: dict[str, Any],
    *,
    floor_rank: int = 0,
    dunbar_names: set[str] | None = None,
) -> tuple[int, list[str]]:
    """Monotonic compartment rank: 0=ordinary, 1=local_only, 2=restricted (dropped)."""
    reasons: list[str] = []
    rank = max(0, min(2, int(floor_rank)))
    if rank == 1:
        reasons.append("folder_local_floor")
    elif rank == 2:
        reasons.append("folder_restricted_floor")

    for k in ("compartment", "sensitivity", "visibility", "privacy"):
        if k in fm:
            r = classify_compartment_alias(fm.get(k))
            if r > rank:
                rank = r
                reasons.append(f"frontmatter_{k}")

    for m in INLINE_COMPARTMENT_RE.finditer(text):
        r = classify_compartment_alias(m.group(1))
        if r > rank:
            rank = r
            reasons.append("inline_tag")

    for ln in text.splitlines()[:20]:
        if ln.lstrip().startswith("##"):
            break
        bm = BARE_HEADER_COMPARTMENT_RE.match(ln)
        if bm:
            r = classify_compartment_alias(bm.group(1))
            if r > rank:
                rank = r
                reasons.append("bare_header")

    if HARD_SECRET_RE.search(text):
        rank = 2
        reasons.append("hard_secret_pattern")
        return rank, reasons

    if rank == 0:
        if PRIVATE_PATH_RE.search(text):
            rank = 1
            reasons.append("private_path_pattern")
        elif TAX_WALLET_PII_RE.search(text):
            rank = 1
            reasons.append("tax_wallet_pii")
        else:
            for pm in PHONE_RE.finditer(text):
                digits = re.sub(r"\D", "", pm.group(0))
                area = digits[1:4] if (len(digits) == 11 and digits.startswith("1")) else digits[:3]
                if area not in ("800", "888", "877", "866", "855", "844", "833"):
                    rank = 1
                    reasons.append("pii_phone")
                    break
            if rank == 0:
                for em in EMAIL_RE.finditer(text):
                    addr = em.group(1).lower()
                    dom = addr.split("@", 1)[1] if "@" in addr else ""
                    if addr not in PUBLIC_EMAIL_ALLOWLIST and dom not in PUBLIC_EMAIL_DOMAINS:
                        rank = 1
                        reasons.append("pii_email")
                        break

        if rank == 0 and dunbar_names:
            low = text.lower()
            for nm in dunbar_names:
                if nm in low:
                    rank = 1
                    reasons.append("dunbar_entity_match")
                    break

    return rank, reasons


# ---------------------------------------------------------------------------
# Rig Config & Secret Store (Zero Secrets Inside estate/ / Our Wiki/ / memory/)
# ---------------------------------------------------------------------------

def _map_key_source_enum(raw_source: str | None) -> str:
    src = str(raw_source or "").strip().lower()
    if not src or src in ("none", "missing", "not_applicable"):
        return "none"
    if src.startswith("env:") or src == "env_var":
        return "env_var"
    if src.startswith("hkcu_env:") or src == "winreg_hkcu":
        return "winreg_hkcu"
    if src == "os_keychain":
        return "os_keychain"
    if src == "dpapi_file":
        return "dpapi_file"
    if src.startswith("local-secrets/") or src == "local_secret_0600":
        return "local_secret_0600"
    return "none"


def default_memory_rig() -> dict[str, Any]:
    return {
        "schema": RIG_SCHEMA,
        "active_rig": "instant",
        "active_gear": "instant",
        "desired_rig": "instant",
        "desired_gear": "instant",
        "status": "active",
        "provider": "instant",
        "model": "fts5-relational",
        "num_ctx": DEFAULT_OLLAMA_NUM_CTX,
        "ollama_url": DEFAULT_OLLAMA_URL,
        "endpoint_url": None,
        "key_source": "none",
        "api_key_env_var": None,
        "privacy_fence": "local_only->instant_local_only",
        "derived_index_path": "derived/novarag",
        "last_verified_at": None,
        "updated_at": utc_now(),
    }


def load_memory_rig(estate_root: Path) -> dict[str, Any]:
    existing = read_json_optional(memory_rig_path(estate_root))
    base = default_memory_rig()
    if existing:
        base.update(existing)
    rig = str(base.get("active_rig") or base.get("active_gear") or "instant").strip().lower()
    if rig == "gear2":
        rig = "instant"
    if rig not in VALID_RIGS:
        rig = "instant"
    desired = str(base.get("desired_gear") or base.get("desired_rig") or rig).strip().lower()
    if desired == "gear2":
        desired = "instant"
    if desired not in VALID_RIGS:
        desired = rig
    base["active_rig"] = rig
    base["active_gear"] = rig
    base["desired_rig"] = desired
    base["desired_gear"] = desired
    base["num_ctx"] = DEFAULT_OLLAMA_NUM_CTX
    base["key_source"] = _map_key_source_enum(base.get("key_source"))
    base["privacy_fence"] = "local_only->instant_local_only"
    if not base.get("derived_index_path"):
        base["derived_index_path"] = "derived/novarag"
    return base


def save_memory_rig(estate_root: Path, rig_cfg: dict[str, Any]) -> dict[str, Any]:
    clean = dict(rig_cfg)
    clean["schema"] = RIG_SCHEMA
    rig = str(clean.get("active_rig") or clean.get("active_gear") or "instant").strip().lower()
    if rig == "gear2":
        rig = "instant"
    if rig not in VALID_RIGS:
        rig = "instant"
    desired = str(clean.get("desired_gear") or clean.get("desired_rig") or rig).strip().lower()
    if desired == "gear2":
        desired = "instant"
    if desired not in VALID_RIGS:
        desired = rig
    clean["active_rig"] = rig
    clean["active_gear"] = rig
    clean["desired_rig"] = desired
    clean["desired_gear"] = desired
    clean["key_source"] = _map_key_source_enum(clean.get("key_source"))
    clean["privacy_fence"] = "local_only->instant_local_only"
    if not clean.get("derived_index_path"):
        clean["derived_index_path"] = "derived/novarag"
    clean["updated_at"] = utc_now()
    # Defense-in-depth: never persist any raw API key field
    for forbidden in ("api_key", "secret", "token", "raw_key", "key_value"):
        clean.pop(forbidden, None)
    atomic_write_json(memory_rig_path(estate_root), clean)
    return clean


def _read_windows_hkcu_env(var_name: str) -> str | None:
    if platform.system() != "Windows":
        return None
    try:
        import winreg  # type: ignore

        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ) as handle:
            val, _ = winreg.QueryValueEx(handle, var_name)
            s = str(val).strip()
            return s or None
    except OSError:
        return None


def _env_var_present_bool(var_name: str) -> bool:
    raw = os.environ.get(var_name)
    if raw and raw.strip():
        return True
    hkcu = _read_windows_hkcu_env(var_name)
    return bool(hkcu and hkcu.strip())


def _validate_api_key_strict(raw_key: str) -> str:
    """Validate BYO API key contains only printable ASCII with zero CR/LF, control chars, or whitespace.

    NEVER echoes or interpolates the raw key value in any error message!
    """
    if not raw_key:
        raise NovaRAGError("API key is empty", code="INVALID_API_KEY")
    if any(ord(c) < 0x21 or ord(c) > 0x7E for c in raw_key):
        raise NovaRAGError(
            "API key contains forbidden control characters, newlines, non-ASCII, or whitespace",
            code="INVALID_API_KEY",
        )
    return raw_key


def _validate_api_key_env_name(raw_name: str) -> str:
    """Strictly validate an env-var NAME (uppercase POSIX identifier, never a raw secret token)."""
    name = str(raw_name or "")
    if (
        not ENV_VAR_NAME_RE.match(name)
        or HARD_SECRET_RE.search(name)
        or name.upper().startswith(FORBIDDEN_ENV_VAR_PREFIXES)
    ):
        raise NovaRAGError(
            "--api-key-env must be an uppercase environment variable name (e.g. GEMINI_API_KEY), NEVER a raw API key or secret token",
            code="INVALID_ENV_VAR_NAME",
        )
    return name


def _validate_byo_model_name(raw_model: str) -> str:
    """Strictly validate BYO cloud model identifier before URL path interpolation."""
    model = str(raw_model or "").strip()
    if not model or ".." in model or not BYO_MODEL_NAME_RE.match(model):
        raise NovaRAGError(
            "Invalid BYO embedding model name (allowed: ASCII letters, digits, '.', '_', '-'; no '..' or URL chars)",
            code="INVALID_MODEL",
        )
    return model


def resolve_byo_api_key(
    estate_root: Path,
    provider: str,
    api_key_env_var: str | None = None,
) -> tuple[str | None, str]:
    """Resolve BYO API key without logging or persisting it.

    Precedence:
      - When `api_key_env_var` is explicitly specified:
          1. os.environ[api_key_env_var] (then default env vars)
          2. Windows HKCU\\Environment (zero IDE restart)
          3. <estate_root>/local-secrets/<provider>.key
      - When `api_key_env_var` is None (e.g., user ran `memory set-key`):
          1. <estate_root>/local-secrets/<provider>.key (explicit estate key wins over ambient HKCU)
          2. os.environ default env vars
          3. Windows HKCU\\Environment default env vars
    """
    prov = provider.strip().lower()
    secret_file = local_secrets_dir(estate_root) / f"{prov}.key"

    def _read_local_secret() -> tuple[str | None, str]:
        if secret_file.is_file() and not is_link_or_reparse(secret_file):
            try:
                raw = secret_file.read_text(encoding="utf-8")
                if raw.endswith("\r\n"):
                    raw = raw[:-2]
                elif raw.endswith("\n"):
                    raw = raw[:-1]
                if raw:
                    return raw, f"local-secrets/{prov}.key"
            except OSError:
                pass
        return None, "missing"

    if not api_key_env_var:
        sec_val, sec_src = _read_local_secret()
        if sec_val:
            return sec_val, sec_src

    env_candidates: list[str] = []
    if api_key_env_var and ENV_VAR_NAME_RE.match(api_key_env_var):
        env_candidates.append(api_key_env_var)
    for default_var in DEFAULT_BYO_ENV_VARS.get(prov, ()):
        if default_var not in env_candidates:
            env_candidates.append(default_var)

    for var in env_candidates:
        val = os.environ.get(var)
        if val:
            return val, f"env:{var}"
    for var in env_candidates:
        val = _read_windows_hkcu_env(var)
        if val:
            return val, f"hkcu_env:{var}"

    return _read_local_secret()


# ---------------------------------------------------------------------------
# Loopback-Only Raw-Socket Ollama Transport (Proxy-Immune, Uniform num_ctx=2048)
# ---------------------------------------------------------------------------

def _has_control_or_whitespace(value: str) -> bool:
    return any(ord(c) < 0x20 or ord(c) == 0x7F or c.isspace() for c in value)


def _has_non_ascii_or_control_or_ws(value: str) -> bool:
    return any(ord(c) < 0x21 or ord(c) > 0x7E for c in value)


def parse_loopback_endpoint(raw_url: str | None = DEFAULT_OLLAMA_URL) -> dict[str, Any]:
    """Validate Ollama URL strictly to loopback http://127.0.0.1 or http://[::1]."""
    raw_s = DEFAULT_OLLAMA_URL if raw_url is None else str(raw_url)
    if any(ord(c) < 0x20 or ord(c) >= 0x7F for c in raw_s):
        raise NovaRAGError("Control or non-ASCII characters in Ollama URL are forbidden", code="REMOTE_BLOCKED")
    val = raw_s.strip()
    if not val or _has_non_ascii_or_control_or_ws(val):
        raise NovaRAGError("Empty, non-ASCII, or whitespace-containing Ollama URL is forbidden", code="REMOTE_BLOCKED")
    if "?" in val or "#" in val:
        raise NovaRAGError("Query or fragment in Ollama base URL is forbidden", code="REMOTE_BLOCKED")
    if "://" not in val:
        val = "http://" + val
    try:
        parsed = urllib.parse.urlsplit(val)
    except ValueError as exc:
        raise NovaRAGError("Malformed Ollama URL", code="REMOTE_BLOCKED") from exc
    if parsed.scheme.lower() != "http":
        raise NovaRAGError(
            f"Loopback Ollama transport requires http:// (got {parsed.scheme!r})",
            code="REMOTE_BLOCKED",
        )
    if parsed.username or parsed.password or "@" in parsed.netloc:
        raise NovaRAGError("Embedded credentials in Ollama URL are forbidden", code="REMOTE_BLOCKED")
    if parsed.query or parsed.fragment:
        raise NovaRAGError("Query or fragment in Ollama base URL is forbidden", code="REMOTE_BLOCKED")
    if _has_non_ascii_or_control_or_ws(parsed.path):
        raise NovaRAGError("Invalid characters in Ollama path are forbidden", code="REMOTE_BLOCKED")
    if not parsed.hostname:
        raise NovaRAGError("Missing Ollama hostname", code="REMOTE_BLOCKED")
    raw_host = parsed.hostname.strip().lower()
    if raw_host in ("0.0.0.0", "::"):
        raise NovaRAGError(f"Unspecified bind address blocked as Ollama endpoint: {raw_host}", code="REMOTE_BLOCKED")
    try:
        port = parsed.port or 11434
    except ValueError as exc:
        raise NovaRAGError("Invalid port in Ollama URL", code="REMOTE_BLOCKED") from exc
    if not (1 <= port <= 65535):
        raise NovaRAGError(f"Out-of-range port: {port}", code="REMOTE_BLOCKED")

    addrs: list[tuple[int, str]] = []
    try:
        ip = ipaddress.ip_address(raw_host)
        check_ip = getattr(ip, "ipv4_mapped", None) or ip
        if not check_ip.is_loopback:
            raise NovaRAGError(f"Non-loopback Ollama host blocked: {raw_host}", code="REMOTE_BLOCKED")
        fam = socket.AF_INET6 if ip.version == 6 else socket.AF_INET
        addrs.append((fam, str(ip)))
    except ValueError:
        try:
            infos = socket.getaddrinfo(raw_host, port, type=socket.SOCK_STREAM)
        except OSError as exc:
            raise NovaRAGError(f"Cannot resolve loopback host {raw_host!r}: {exc}", code="REMOTE_BLOCKED") from exc
        for fam, _, _, _, sockaddr in infos:
            ip_s = sockaddr[0].split("%", 1)[0]
            ip = ipaddress.ip_address(ip_s)
            check_ip = getattr(ip, "ipv4_mapped", None) or ip
            if not check_ip.is_loopback:
                raise NovaRAGError(
                    f"Host {raw_host!r} resolved to non-loopback address {ip_s}",
                    code="REMOTE_BLOCKED",
                )
            addrs.append((fam, ip_s))
    if not addrs:
        raise NovaRAGError(f"No loopback address for {raw_host!r}", code="REMOTE_BLOCKED")
    addrs.sort(key=lambda pair: 0 if pair[0] == socket.AF_INET else 1)
    fam, ip_s = addrs[0]
    host_hdr = f"[{ip_s}]:{port}" if ":" in ip_s else f"{ip_s}:{port}"
    return {
        "family": fam,
        "ip": ip_s,
        "port": port,
        "host_header": host_hdr,
        "base_path": parsed.path.rstrip("/"),
        "base_url": f"http://{host_hdr}{parsed.path.rstrip('/')}",
    }


def _decode_chunked(raw: bytes) -> bytes:
    out = bytearray()
    pos, n = 0, len(raw)
    while True:
        le = raw.find(b"\r\n", pos)
        if le < 0:
            raise NovaRAGError("Malformed chunked HTTP response", code="MALFORMED_HTTP")
        size_token = raw[pos:le].split(b";", 1)[0].strip()
        try:
            sz = int(size_token, 16)
        except ValueError as exc:
            raise NovaRAGError("Invalid chunk size in chunked HTTP response", code="MALFORMED_HTTP") from exc
        if sz < 0:
            raise NovaRAGError("Negative chunk size in chunked HTTP response", code="MALFORMED_HTTP")
        pos = le + 2
        if sz == 0:
            return bytes(out)
        if pos + sz + 2 > n:
            raise NovaRAGError("Truncated chunked HTTP response", code="MALFORMED_HTTP")
        out.extend(raw[pos : pos + sz])
        pos += sz + 2


def loopback_http_json(
    ollama_url: str | None,
    method: str,
    path: str,
    payload: dict[str, Any] | None = None,
    *,
    timeout_s: float = 5.0,
) -> tuple[int, Any]:
    """Raw loopback TCP HTTP/1.1 JSON call — completely immune to HTTP_PROXY/HTTPS_PROXY."""
    ep = parse_loopback_endpoint(ollama_url)
    if _has_non_ascii_or_control_or_ws(path) or not path.startswith("/"):
        raise NovaRAGError("Invalid HTTP request path for loopback Ollama call", code="REMOTE_BLOCKED")
    req_target = f"{ep['base_path']}{path}"
    if _has_non_ascii_or_control_or_ws(req_target):
        raise NovaRAGError("Invalid HTTP request target for loopback Ollama call", code="REMOTE_BLOCKED")
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8") if payload is not None else None
    deadline = time.monotonic() + max(0.02, float(timeout_s))
    sock = socket.socket(ep["family"], socket.SOCK_STREAM)
    try:
        sock.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        sock.settimeout(max(0.01, deadline - time.monotonic()))
        sock.connect((ep["ip"], ep["port"]))
        hdrs = [
            f"{method} {req_target} HTTP/1.1",
            f"Host: {ep['host_header']}",
            "Connection: close",
            "Accept: application/json",
        ]
        if body is not None:
            hdrs.append("Content-Type: application/json")
            hdrs.append(f"Content-Length: {len(body)}")
        try:
            req = ("\r\n".join(hdrs) + "\r\n\r\n").encode("ascii") + (body or b"")
        except UnicodeEncodeError as exc:
            raise NovaRAGError("Non-ASCII characters in loopback HTTP request headers", code="MALFORMED_HTTP") from exc
        sock.settimeout(max(0.01, deadline - time.monotonic()))
        sock.sendall(req)

        buf = bytearray()
        hdr_end = -1
        cl: int | None = None
        chunked = False
        while True:
            rem = deadline - time.monotonic()
            if rem <= 0:
                raise NovaRAGError("Loopback HTTP deadline expired", code="TIMEOUT")
            sock.settimeout(max(0.01, rem))
            part = sock.recv(65536)
            if not part:
                break
            buf.extend(part)
            if hdr_end < 0:
                idx = buf.find(b"\r\n\r\n")
                if idx >= 0:
                    hdr_end = idx
                    for ln in buf[:idx].decode("latin-1", errors="replace").split("\r\n")[1:]:
                        if ":" not in ln:
                            continue
                        k, v = ln.split(":", 1)
                        kl = k.strip().lower()
                        if kl == "content-length":
                            try:
                                cl = int(v.strip())
                            except ValueError:
                                cl = None
                        elif kl == "transfer-encoding" and "chunked" in v.lower():
                            chunked = True
            if hdr_end >= 0:
                blen = len(buf) - (hdr_end + 4)
                if cl is not None and blen >= cl:
                    break
                if chunked and (buf.endswith(b"\r\n0\r\n\r\n") or (blen >= 5 and buf[hdr_end + 4 :] == b"0\r\n\r\n")):
                    break
    except NovaRAGError:
        raise
    except (OSError, TimeoutError) as exc:
        code = "TIMEOUT" if isinstance(exc, (socket.timeout, TimeoutError)) else "OLLAMA_UNAVAILABLE"
        raise NovaRAGError(f"Ollama loopback call failed: {exc}", code=code) from exc
    finally:
        try:
            sock.close()
        except OSError:
            pass

    if hdr_end < 0:
        raise NovaRAGError("Incomplete HTTP headers from Ollama", code="MALFORMED_HTTP")
    status_parts = buf[:hdr_end].split(b"\r\n", 1)[0].decode("latin-1", errors="replace").split(" ", 2)
    if len(status_parts) < 2 or not status_parts[0].upper().startswith("HTTP/"):
        raise NovaRAGError("Malformed HTTP status line from Ollama", code="MALFORMED_HTTP")
    try:
        status = int(status_parts[1])
    except ValueError as exc:
        raise NovaRAGError("Non-integer HTTP status from Ollama", code="MALFORMED_HTTP") from exc
    if 300 <= status < 400:
        raise NovaRAGError(f"HTTP redirect blocked ({status})", code="REDIRECT_BLOCKED")
    raw_body = bytes(buf[hdr_end + 4 :])
    decoded = _decode_chunked(raw_body) if chunked else (raw_body[:cl] if cl is not None else raw_body)
    if not decoded:
        return status, {}
    try:
        return status, json.loads(decoded.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise NovaRAGError(f"Invalid JSON from Ollama (status={status}): {exc}", code="MALFORMED_JSON") from exc


def model_name_matches(target: str, candidate: str) -> bool:
    t, c = target.strip().lower(), candidate.strip().lower()
    if not t or not c:
        return False
    return c == t or c == f"{t}:latest" or f"{c}:latest" == t or (":" not in t and c.split(":", 1)[0] == t)


def embed_ollama(
    texts: list[str],
    *,
    ollama_url: str = DEFAULT_OLLAMA_URL,
    model: str = DEFAULT_OLLAMA_MODEL,
    num_ctx: int = DEFAULT_OLLAMA_NUM_CTX,
    timeout_s: float = 60.0,
    batch_size: int = 32,
) -> list[list[float]]:
    """Embed texts via loopback Ollama with uniform options={"num_ctx": 2048}."""
    if not texts:
        return []
    out: list[list[float]] = []
    step = max(1, int(batch_size))
    for i in range(0, len(texts), step):
        batch = texts[i : i + step]
        payload = {
            "model": model,
            "input": batch,
            "options": {"num_ctx": int(num_ctx)},
        }
        status, data = loopback_http_json(ollama_url, "POST", "/api/embed", payload, timeout_s=timeout_s)
        if status != 200:
            err = data.get("error") if isinstance(data, dict) else str(data)
            raise NovaRAGError(f"Ollama /api/embed HTTP {status}: {err}", code="OLLAMA_HTTP_ERROR")
        embs = data.get("embeddings") if isinstance(data, dict) else None
        if not isinstance(embs, list) or len(embs) != len(batch):
            raise NovaRAGError("Ollama returned invalid embedding count", code="EMBEDDING_COUNT_MISMATCH")
        try:
            for vec in embs:
                if not isinstance(vec, list) or not vec:
                    raise ValueError("empty or non-list vector")
                floats = [float(x) for x in vec]
                if not all(math.isfinite(x) for x in floats):
                    raise ValueError("non-finite embedding value")
                out.append(floats)
        except (TypeError, ValueError) as exc:
            raise NovaRAGError("Ollama returned malformed embedding vector schema", code="EMBEDDING_SCHEMA_ERROR") from exc
    return out


# ---------------------------------------------------------------------------
# Stdlib HTTPS BYO Cloud Embedding Client (HARD Code-Level Privacy Fence)
# ---------------------------------------------------------------------------

def _validate_https_endpoint(url: str) -> urllib.parse.SplitResult:
    raw_s = str(url or "")
    if any(ord(c) < 0x20 or ord(c) >= 0x7F for c in raw_s):
        raise NovaRAGError("Control or non-ASCII characters in BYO HTTPS endpoint are forbidden", code="INVALID_ENDPOINT")
    clean = raw_s.strip()
    if not clean or _has_non_ascii_or_control_or_ws(clean):
        raise NovaRAGError("Empty, non-ASCII, or whitespace-containing BYO HTTPS endpoint is forbidden", code="INVALID_ENDPOINT")
    if "?" in clean or "#" in clean:
        raise NovaRAGError("Query strings and fragments in BYO HTTPS endpoint are forbidden", code="INVALID_ENDPOINT")
    try:
        parsed = urllib.parse.urlsplit(clean)
    except ValueError as exc:
        raise NovaRAGError("Malformed BYO HTTPS endpoint URL", code="INVALID_ENDPOINT") from exc
    if parsed.scheme.lower() != "https":
        raise NovaRAGError(f"BYO cloud embedder strictly requires https:// (got {parsed.scheme!r})", code="HTTPS_REQUIRED")
    if parsed.username or parsed.password or "@" in parsed.netloc:
        raise NovaRAGError("Embedded credentials in BYO HTTPS endpoint are forbidden", code="INVALID_ENDPOINT")
    if parsed.query or parsed.fragment:
        raise NovaRAGError("Query strings and fragments in BYO HTTPS endpoint are forbidden", code="INVALID_ENDPOINT")
    if not parsed.hostname:
        raise NovaRAGError("BYO cloud endpoint missing hostname", code="INVALID_ENDPOINT")
    try:
        port = parsed.port
    except ValueError as exc:
        raise NovaRAGError("Invalid port in BYO HTTPS endpoint", code="INVALID_ENDPOINT") from exc
    if port is not None and not (1 <= port <= 65535):
        raise NovaRAGError("Out-of-range port in BYO HTTPS endpoint", code="INVALID_ENDPOINT")
    return parsed


def _build_byo_ssl_context() -> ssl.SSLContext:
    ca_bundle = os.environ.get("NOVA_NOVARAG_BYO_CA_BUNDLE", "").strip()
    if ca_bundle and Path(ca_bundle).is_file():
        return ssl.create_default_context(cafile=ca_bundle)
    return ssl.create_default_context()


def _https_post_json(
    url: str,
    headers: dict[str, str],
    payload: dict[str, Any],
    *,
    timeout_s: float = 30.0,
) -> tuple[int, Any]:
    parsed = _validate_https_endpoint(url)
    ctx = _build_byo_ssl_context()
    port = parsed.port or 443
    path = parsed.path or "/"
    body = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    req_headers = {
        "Content-Type": "application/json",
        "Accept": "application/json",
        "Content-Length": str(len(body)),
        **headers,
    }
    conn = http.client.HTTPSConnection(parsed.hostname, port, timeout=timeout_s, context=ctx)
    try:
        conn.request("POST", path, body=body, headers=req_headers)
        resp = conn.getresponse()
        raw = resp.read(32 * 1024 * 1024)
        status = int(resp.status)
    except (OSError, http.client.HTTPException, ssl.SSLError, ValueError) as exc:
        # NEVER include exc text, headers, or keys in error messages!
        raise NovaRAGError(
            f"BYO HTTPS embed request failed ({type(exc).__name__})",
            code="HTTPS_REQUEST_ERROR",
        ) from None
    finally:
        try:
            conn.close()
        except OSError:
            pass

    if not raw:
        return status, {}
    try:
        return status, json.loads(raw.decode("utf-8"))
    except (UnicodeDecodeError, ValueError) as exc:
        raise NovaRAGError(f"BYO HTTPS invalid JSON (status={status})", code="MALFORMED_JSON") from exc


def embed_byo_api_records(
    records: list[dict[str, Any]],
    *,
    estate_root: Path,
    provider: str = "gemini",
    model: str | None = None,
    api_key_env_var: str | None = None,
    endpoint_url: str | None = None,
    timeout_s: float = 30.0,
    batch_size: int = 32,
) -> list[list[float]]:
    """Embed ONLY ordinary records over HTTPS.

    HARD CODE-LEVEL PRIVACY FENCE: Every item MUST declare
    compartment == 'ordinary' AND compartment_rk == 0. Raises PrivacyFenceError
    before opening any socket if a single non-ordinary item is passed.
    """
    if not records:
        return []
    for idx, rec in enumerate(records):
        if rec.get("compartment") != "ordinary" or int(rec.get("compartment_rk", 99)) != 0:
            raise PrivacyFenceError(
                f"Blocked non-ordinary record at index {idx} (compartment={rec.get('compartment')!r}, "
                f"rk={rec.get('compartment_rk')!r}) from crossing BYO cloud API boundary!"
            )
        if HARD_SECRET_RE.search(str(rec.get("text") or "")):
            raise PrivacyFenceError(
                f"Blocked hard-secret pattern at index {idx} from crossing BYO cloud API boundary!"
            )

    prov = provider.strip().lower()
    if prov not in DEFAULT_BYO_MODELS:
        raise NovaRAGError(f"Unsupported BYO provider: {prov!r} (expected gemini or openai)", code="UNSUPPORTED_PROVIDER")
    eff_model = _validate_byo_model_name(model or DEFAULT_BYO_MODELS[prov])
    raw_api_key, _ = resolve_byo_api_key(estate_root, prov, api_key_env_var)
    if not raw_api_key:
        raise NovaRAGError(f"No API key configured for BYO provider {prov!r}", code="API_KEY_MISSING")
    api_key = _validate_api_key_strict(raw_api_key)

    texts = [str(r["text"]) for r in records]
    out: list[list[float]] = []
    step = max(1, int(batch_size))
    for i in range(0, len(texts), step):
        batch = texts[i : i + step]
        if prov == "gemini":
            url = (
                endpoint_url.replace("{model}", eff_model)
                if endpoint_url
                else f"https://generativelanguage.googleapis.com/v1beta/models/{eff_model}:batchEmbedContents"
            )
            payload = {
                "requests": [
                    {"model": f"models/{eff_model}", "content": {"parts": [{"text": t}]}}
                    for t in batch
                ]
            }
            headers = {"x-goog-api-key": api_key}
            status, data = _https_post_json(url, headers, payload, timeout_s=timeout_s)
            if status != 200 or not isinstance(data, dict):
                raise NovaRAGError(f"Gemini embed HTTP {status}", code="BYO_HTTP_ERROR")
            embs = data.get("embeddings")
            try:
                if isinstance(embs, list) and len(embs) == len(batch):
                    for item in embs:
                        if not isinstance(item, dict) or not isinstance(item.get("values"), list) or not item["values"]:
                            raise ValueError("malformed Gemini embedding item")
                        floats = [float(x) for x in item["values"]]
                        if not all(math.isfinite(x) for x in floats):
                            raise ValueError("non-finite embedding value")
                        out.append(floats)
                elif isinstance(data.get("embedding"), dict) and len(batch) == 1:
                    vals = data["embedding"].get("values")
                    if not isinstance(vals, list) or not vals:
                        raise ValueError("malformed Gemini single embedding")
                    floats = [float(x) for x in vals]
                    if not all(math.isfinite(x) for x in floats):
                        raise ValueError("non-finite embedding value")
                    out.append(floats)
                else:
                    raise NovaRAGError("Gemini returned unexpected embedding structure", code="EMBEDDING_COUNT_MISMATCH")
            except NovaRAGError:
                raise
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                raise NovaRAGError("Gemini returned malformed embedding schema", code="EMBEDDING_SCHEMA_ERROR") from exc
        else:
            url = endpoint_url or "https://api.openai.com/v1/embeddings"
            payload = {"model": eff_model, "input": batch}
            headers = {"Authorization": f"Bearer {api_key}"}
            status, data = _https_post_json(url, headers, payload, timeout_s=timeout_s)
            if status != 200 or not isinstance(data, dict):
                raise NovaRAGError(f"OpenAI embed HTTP {status}", code="BYO_HTTP_ERROR")
            items = data.get("data")
            if not isinstance(items, list) or len(items) != len(batch):
                raise NovaRAGError("OpenAI returned unexpected embedding count", code="EMBEDDING_COUNT_MISMATCH")
            try:
                if not all(isinstance(it, dict) for it in items):
                    raise TypeError("non-dict OpenAI embedding item")
                items_sorted = sorted(items, key=lambda it: int(it.get("index", 0)))
                for it in items_sorted:
                    raw_vec = it.get("embedding")
                    if not isinstance(raw_vec, list) or not raw_vec:
                        raise ValueError("malformed OpenAI embedding vector")
                    floats = [float(x) for x in raw_vec]
                    if not all(math.isfinite(x) for x in floats):
                        raise ValueError("non-finite embedding value")
                    out.append(floats)
            except (KeyError, TypeError, ValueError, AttributeError) as exc:
                raise NovaRAGError("OpenAI returned malformed embedding schema", code="EMBEDDING_SCHEMA_ERROR") from exc
    return out


# ---------------------------------------------------------------------------
# Pure-Python + Optional NumPy Vector / CSLS / MAD-Z Math
# ---------------------------------------------------------------------------

def normalize_vec_py(vec: list[float]) -> list[float]:
    norm = math.sqrt(sum(x * x for x in vec))
    if norm <= 1e-12:
        return [0.0] * len(vec)
    return [x / norm for x in vec]


def pack_f16_row(vec: list[float]) -> bytes:
    clamped = [max(-65504.0, min(65504.0, float(x))) for x in vec]
    return struct.pack(f"<{len(clamped)}e", *clamped)


def pack_f32_list(vals: list[float]) -> bytes:
    return struct.pack(f"<{len(vals)}f", *[float(x) for x in vals])


def compute_plane_hubness_and_blobs(
    vecs: list[list[float]],
    *,
    force_pure_python: bool = False,
) -> tuple[list[float], bytes, bytes, int]:
    """Return `(hubness_r_list, hubness_f32_blob, matrix_f16_blob, dim)` for a plane."""
    n = len(vecs)
    if n == 0:
        return [], b"", b"", 0
    dim = len(vecs[0])
    np = None if force_pure_python else _get_numpy()
    use_np = np is not None
    if use_np:
        mat = np.asarray(vecs, dtype=np.float32)
        norms = np.linalg.norm(mat, axis=1, keepdims=True)
        norms = np.where(norms > 1e-12, norms, 1.0)
        mat = mat / norms
        if n <= 1:
            r_t = np.zeros((n,), dtype=np.float32)
        else:
            sim = mat @ mat.T
            np.fill_diagonal(sim, -2.0)
            k = min(10, n - 1)
            if k < n:
                part = np.partition(sim, -k, axis=1)[:, -k:]
            else:
                part = sim
            r_t = np.mean(part, axis=1).astype(np.float32)
        mat_f16 = mat.astype(np.dtype("<f2"))
        return [float(x) for x in r_t], r_t.astype(np.dtype("<f4")).tobytes(), mat_f16.tobytes(), dim

    # Pure-Python exact fallback
    normed = [normalize_vec_py(v) for v in vecs]
    r_list: list[float] = []
    if n <= 1:
        r_list = [0.0] * n
    else:
        k = min(10, n - 1)
        for i in range(n):
            vi = normed[i]
            sims = [sum(a * b for a, b in zip(vi, normed[j])) for j in range(n) if j != i]
            sims.sort(reverse=True)
            r_list.append(sum(sims[:k]) / k)
    mat_bytes = b"".join(pack_f16_row(v) for v in normed)
    return r_list, pack_f32_list(r_list), mat_bytes, dim


def score_plane_matrix(
    q_vec_raw: list[float],
    dim: int,
    rcount: int,
    dtype_str: str,
    hubness_blob: bytes,
    matrix_blob: bytes,
    sigma_min: float = 0.035,
    *,
    force_pure_python: bool = False,
) -> tuple[list[float], list[float], list[float]]:
    """Compute `(cos_list, csls_list, z_list)` using CSLS `2*cos - rT` + MAD-Z."""
    if rcount == 0 or dim == 0:
        return [], [], []
    np = None if force_pure_python else _get_numpy()
    use_np = np is not None
    if use_np:
        q = np.asarray(q_vec_raw, dtype=np.float32)
        qn = float(np.linalg.norm(q))
        if qn > 1e-12:
            q = q / qn
        dt_m = np.dtype("<f2") if dtype_str == "float16" else np.dtype("<f4")
        mat = np.frombuffer(matrix_blob, dtype=dt_m).reshape(rcount, dim).astype(np.float32)
        r_t = np.frombuffer(hubness_blob, dtype=np.dtype("<f4"))
        cos_arr = mat @ q
        csls_arr = 2.0 * cos_arr - r_t
        med = float(np.median(csls_arr))
        mad = float(np.median(np.abs(csls_arr - med)))
        denom = max(1.4826 * mad, sigma_min)
        z_arr = (csls_arr - med) / denom
        return [float(x) for x in cos_arr], [float(x) for x in csls_arr], [float(x) for x in z_arr]

    # Pure-Python exact fallback
    q = normalize_vec_py(q_vec_raw)
    r_t = list(struct.unpack(f"<{rcount}f", hubness_blob))
    fmt = f"<{dim}e" if dtype_str == "float16" else f"<{dim}f"
    stride = dim * (2 if dtype_str == "float16" else 4)
    cos_list: list[float] = []
    csls_list: list[float] = []
    for i in range(rcount):
        vec = struct.unpack_from(fmt, matrix_blob, i * stride)
        sc = sum(a * b for a, b in zip(q, vec))
        cos_list.append(sc)
        csls_list.append(2.0 * sc - r_t[i])
    sc_sorted = sorted(csls_list)
    mid = rcount // 2
    med = sc_sorted[mid] if rcount % 2 else 0.5 * (sc_sorted[mid - 1] + sc_sorted[mid])
    devs = sorted(abs(x - med) for x in csls_list)
    mad = devs[mid] if rcount % 2 else 0.5 * (devs[mid - 1] + devs[mid])
    denom = max(1.4826 * mad, sigma_min)
    z_list = [(x - med) / denom for x in csls_list]
    return cos_list, csls_list, z_list


# ---------------------------------------------------------------------------
# 4-Plane Deterministic Compiler (Zero Mutation of User Markdown Files!)
# ---------------------------------------------------------------------------

def _ensure_novarag_dirs_and_configs(estate_root: Path) -> tuple[Path, Path]:
    nhome = novarag_home_dir(estate_root)
    nderived = novarag_derived_dir(estate_root)
    (nhome / "crystals" / "ordinary").mkdir(parents=True, exist_ok=True)
    (nhome / "crystals" / "local").mkdir(parents=True, exist_ok=True)
    (nhome / "compiled").mkdir(parents=True, exist_ok=True)
    nderived.mkdir(parents=True, exist_ok=True)

    reg_path = nhome / "registry.json"
    if not reg_path.is_file():
        atomic_write_json(
            reg_path,
            {
                "schema": REGISTRY_SCHEMA,
                "updated_at": utc_now(),
                "mounts": [],
            },
        )
    if not memory_rig_path(estate_root).is_file():
        save_memory_rig(estate_root, default_memory_rig())
    return nhome, nderived


def _route_continent_id(text: str, continent_ids: list[str]) -> str | None:
    if not continent_ids:
        return None
    low = text.lower()
    hints = (
        (("prompt", "phial", "craft", "standing", "how nova works", "visual", "tone"), ("craft", "rhythm")),
        (("self", "host", "automation", "schedule", "hygiene", "cli", "mcp", "skill"), ("self", "automation", "host")),
        (("knowledge", "wiki", "lucerna", "research", "tool", "library", "prompt-archive"), ("knowledge", "tool")),
        (("worldline", "trance", "continuity", "watch", "rationale", "time", "reverie"), ("time", "consolidation", "memory")),
        (("dunbar", "corkboard", "project", "commonplace", "giles", "recipe", "wealth"), ("structured", "owner", "external")),
        (("collaborative dynamics", "stunspot", "provenance", "about"), ("provenance", "maker")),
    )
    for kws, target_words in hints:
        if any(kw in low for kw in kws):
            for cid in continent_ids:
                cl = cid.lower()
                if any(tw in cl for tw in target_words):
                    return cid
    return continent_ids[0]


def _compile_p0_doorways(
    estate_root: Path,
    dunbar_names: set[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str], dict[str, int]]:
    units: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    continent_ids: list[str] = []
    stats = {"dropped_restricted": 0, "demoted_local": 0}

    # 1. Continents from Fieldcraft Map.md (screened through universal privacy gate)
    fmap = estate_root / "Our Wiki" / "Notes" / "Fieldcraft Map.md"
    if fmap.is_file():
        raw = fmap.read_text(encoding="utf-8", errors="replace")
        fm_map, body_map = parse_yaml_frontmatter_unbounded(raw)
        map_rk, _ = classify_and_screen_text(raw, fm_map, floor_rank=0, dunbar_names=dunbar_names)
        if map_rk >= 2:
            stats["dropped_restricted"] += 1
        else:
            cues_m = CUES_COMMENT_RE.search(body_map)
            map_cues = cues_m.group(1).strip() if cues_m else ""
            for line in body_map.splitlines():
                m = NUMBERED_CONTINENT_RE.match(line)
                if not m:
                    continue
                line_rk, _ = classify_and_screen_text(line, fm_map, floor_rank=map_rk, dunbar_names=dunbar_names)
                if line_rk >= 2:
                    stats["dropped_restricted"] += 1
                    continue
                if line_rk == 1:
                    stats["demoted_local"] += 1
                title = m.group(1).strip()
                desc = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", m.group(2).strip())
                cid = f"P0:continent:{slugify(title)}"
                continent_ids.append(cid)
                units.append(
                    {
                        "cluster_id": cid,
                        "source_key": "fieldcraft-map",
                        "rel_path": "Our Wiki/Notes/Fieldcraft Map.md",
                        "abs_path": fmap.as_posix(),
                        "compartment": RANK_TO_COMPARTMENT[line_rk],
                        "compartment_rk": line_rk,
                        "tier": 0,
                        "plane": "P0",
                        "producer": "fieldcraft_map",
                        "domain_path": f"p0/continent/{slugify(title)}",
                        "parent_doorway_id": None,
                        "status": "evergreen",
                        "salience_class": "evergreen",
                        "epistemic_role": "normal",
                        "stub_policy": "full",
                        "status_badge": "local" if line_rk == 1 else "continent",
                        "title": title,
                        "sigil_stack": "🧭",
                        "semantic_shard": f"{title}: {desc}",
                        "rag_echo_shard": f"{title.lower()}, {map_cues}",
                        "echo_vector_field": desc[:260],
                        "latent_function": "Top-level Fieldcraft Map routing continent.",
                        "formatted_payload": f"{title} — {desc}",
                        "native_locator": fmap.as_posix(),
                        "invoke_handle": "wiki:Notes/Fieldcraft Map.md",
                        "source_fingerprint": sha256_text(raw),
                    }
                )

    if not continent_ids:
        defaults = [
            ("Craft & Standing Holds", "Working craft defaults, tone, visual standards, and standing user decisions."),
            ("Self & Host Mechanics", "Active skills, host tools, runtime hardware, and automations."),
            ("Living Knowledge & Tool Rack", "Our Wiki, Prompt Archive tools, and mounted local collections."),
            ("Time & Continuity", "Worldline timeline, Trance consolidation, and Watch Triggers."),
            ("Structured Stores", "Giles catalog, Commonplace, Project Records, and gated private stores."),
        ]
        for title, desc in defaults:
            cid = f"P0:continent:{slugify(title)}"
            continent_ids.append(cid)
            units.append(
                {
                    "cluster_id": cid,
                    "source_key": "fieldcraft-default",
                    "rel_path": "Our Wiki/Notes/Fieldcraft Map.md",
                    "abs_path": fmap.as_posix(),
                    "compartment": "ordinary",
                    "compartment_rk": 0,
                    "tier": 0,
                    "plane": "P0",
                    "producer": "fieldcraft_map",
                    "domain_path": f"p0/continent/{slugify(title)}",
                    "parent_doorway_id": None,
                    "status": "evergreen",
                    "salience_class": "evergreen",
                    "epistemic_role": "normal",
                    "stub_policy": "full",
                    "status_badge": "continent",
                    "title": title,
                    "sigil_stack": "🧭",
                    "semantic_shard": f"{title}: {desc}",
                    "rag_echo_shard": title.lower(),
                    "echo_vector_field": desc,
                    "latent_function": "Default Fieldcraft routing continent.",
                    "formatted_payload": f"{title} — {desc}",
                    "native_locator": fmap.as_posix(),
                    "invoke_handle": "wiki:Notes/Fieldcraft Map.md",
                    "source_fingerprint": sha256_text(title + desc),
                }
            )

    # 2. Giles store doorways with safe static privacy stubs
    giles_path = estate_root / "knowledge" / "giles" / "catalog.json"
    emitted_stubs: set[str] = set()
    giles_data = read_json_optional(giles_path)
    if giles_data and isinstance(giles_data.get("stores"), list):
        for store in giles_data["stores"]:
            if not isinstance(store, dict):
                continue
            sid = slugify(str(store.get("id") or store.get("name") or "store"))
            sens_rk = max(
                classify_compartment_alias(store.get("sensitivity")),
                classify_compartment_alias(store.get("compartment")),
                classify_compartment_alias(store.get("visibility")),
                classify_compartment_alias(store.get("privacy")),
            )
            name = str(store.get("name") or sid).strip()
            summary = str(store.get("summary") or "").strip()
            use_when = " ".join(str(x) for x in (store.get("use_when") or []) if isinstance(x, str))
            aliases = ", ".join(str(x) for x in (store.get("aliases") or []) if isinstance(x, str))
            topics = ", ".join(str(x) for x in (store.get("topics") or []) if isinstance(x, str))
            store_blob = f"{name}\n{summary}\n{use_when}\n{store.get('location') or ''}"
            screen_rk, _ = classify_and_screen_text(store_blob, {}, floor_rank=sens_rk, dunbar_names=dunbar_names)
            is_stub = (sid in PRIVACY_STUB_STORES) or (screen_rk >= 1)
            if is_stub:
                emitted_stubs.add(sid)
                stub = STATIC_PRIVACY_STUBS.get(
                    sid,
                    {
                        "title": f"{sid.title()} (Private Store — Category Stub)",
                        "summary": f"Protected store '{sid}'. Private contents are never compiled into ordinary doorways; inspect directly through its authorized owner.",
                        "echo": f"{sid} private store category stub",
                        "invoke_handle": f"nova_estate.py run giles -- list",
                    },
                )
                parent_id = _route_continent_id(stub["title"] + " " + stub["echo"], continent_ids)
                cid = f"P0:giles:{sid}"
                units.append(
                    {
                        "cluster_id": cid,
                        "source_key": f"giles-stub:{sid}",
                        "rel_path": "knowledge/giles/catalog.json",
                        "abs_path": giles_path.as_posix(),
                        "compartment": "ordinary",
                        "compartment_rk": 0,
                        "tier": 1,
                        "plane": "P0",
                        "producer": "giles_privacy_stub",
                        "domain_path": f"p0/giles/{sid}",
                        "parent_doorway_id": parent_id,
                        "status": "evergreen",
                        "salience_class": "evergreen",
                        "epistemic_role": "normal",
                        "stub_policy": "category_only_static",
                        "status_badge": "gated",
                        "title": stub["title"],
                        "sigil_stack": "🔒",
                        "semantic_shard": stub["summary"],
                        "rag_echo_shard": stub["echo"],
                        "echo_vector_field": stub["summary"],
                        "latent_function": "Static category-only privacy doorway stub.",
                        "formatted_payload": stub["summary"],
                        "native_locator": "static:privacy-stub",
                        "invoke_handle": stub["invoke_handle"],
                        "source_fingerprint": sha256_text(stub["summary"]),
                    }
                )
                if parent_id:
                    edges.append({"from_cluster_id": cid, "to_cluster_id": parent_id, "rel_type": "child_of", "weight": 0.9, "note": "giles stub"})
                continue

            sem = f"{name}: {summary}. {use_when}".strip()
            parent_id = _route_continent_id(f"{name} {topics} {summary}", continent_ids)
            cid = f"P0:giles:{sid}"
            units.append(
                {
                    "cluster_id": cid,
                    "source_key": f"giles:{sid}",
                    "rel_path": "knowledge/giles/catalog.json",
                    "abs_path": giles_path.as_posix(),
                    "compartment": "ordinary",
                    "compartment_rk": 0,
                    "tier": 1,
                    "plane": "P0",
                    "producer": "giles_catalog",
                    "domain_path": f"p0/giles/{sid}",
                    "parent_doorway_id": parent_id,
                    "status": "evergreen",
                    "salience_class": "evergreen",
                    "epistemic_role": "normal",
                    "stub_policy": "full",
                    "status_badge": "store",
                    "title": f"{name} (Giles Store)",
                    "sigil_stack": "📚",
                    "semantic_shard": sem[:1200],
                    "rag_echo_shard": f"{name.lower()}, {aliases}, {topics}".strip(", "),
                    "echo_vector_field": summary[:300],
                    "latent_function": f"Giles library route to {name}.",
                    "formatted_payload": sem[:1400],
                    "native_locator": str(store.get("location") or giles_path.as_posix()),
                    "invoke_handle": f"nova_estate.py run giles -- list",
                    "source_fingerprint": sha256_text(sem),
                }
            )
            if parent_id:
                edges.append({"from_cluster_id": cid, "to_cluster_id": parent_id, "rel_type": "child_of", "weight": 0.9, "note": "giles store"})

    # Always guarantee static privacy stubs for dunbar and corkboard
    for stub_id, stub in STATIC_PRIVACY_STUBS.items():
        if stub_id in emitted_stubs:
            continue
        parent_id = _route_continent_id(stub["title"] + " " + stub["echo"], continent_ids)
        cid = f"P0:giles:{stub_id}"
        units.append(
            {
                "cluster_id": cid,
                "source_key": f"giles-stub:{stub_id}",
                "rel_path": "knowledge/giles/catalog.json",
                "abs_path": giles_path.as_posix(),
                "compartment": "ordinary",
                "compartment_rk": 0,
                "tier": 1,
                "plane": "P0",
                "producer": "giles_privacy_stub",
                "domain_path": f"p0/giles/{stub_id}",
                "parent_doorway_id": parent_id,
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "category_only_static",
                "status_badge": "gated",
                "title": stub["title"],
                "sigil_stack": "🔒",
                "semantic_shard": stub["summary"],
                "rag_echo_shard": stub["echo"],
                "echo_vector_field": stub["summary"],
                "latent_function": "Static category-only privacy doorway stub.",
                "formatted_payload": stub["summary"],
                "native_locator": "static:privacy-stub",
                "invoke_handle": stub["invoke_handle"],
                "source_fingerprint": sha256_text(stub["summary"]),
            }
        )
        if parent_id:
            edges.append({"from_cluster_id": cid, "to_cluster_id": parent_id, "rel_type": "child_of", "weight": 0.9, "note": "static privacy stub"})

    # 3. Knowledge collections from derived/knowledge/sources.json
    sources_path = estate_root / "derived" / "knowledge" / "sources.json"
    sources_data = read_json_optional(sources_path)
    if sources_data and isinstance(sources_data.get("collections"), list):
        for col in sources_data["collections"]:
            if not isinstance(col, dict) or not col.get("id"):
                continue
            col_id = slugify(str(col["id"]))
            name = str(col.get("name") or col_id).strip()
            role = str(col.get("role") or "").strip()
            col_floor = max(
                classify_compartment_alias(col.get("sensitivity")),
                classify_compartment_alias(col.get("compartment")),
                classify_compartment_alias(col.get("visibility")),
                classify_compartment_alias(col.get("privacy")),
            )
            col_rk, _ = classify_and_screen_text(f"{name}\n{role}", {}, floor_rank=col_floor, dunbar_names=dunbar_names)
            if col_rk >= 2:
                stats["dropped_restricted"] += 1
                continue
            if col_rk == 1:
                stats["demoted_local"] += 1
            parent_id = _route_continent_id(f"knowledge {name} {role}", continent_ids)
            cid = f"P0:collection:{col_id}"
            units.append(
                {
                    "cluster_id": cid,
                    "source_key": f"knowledge-col:{col_id}",
                    "rel_path": "derived/knowledge/sources.json",
                    "abs_path": sources_path.as_posix(),
                    "compartment": RANK_TO_COMPARTMENT[col_rk],
                    "compartment_rk": col_rk,
                    "tier": 1,
                    "plane": "P0",
                    "producer": "knowledge_collection",
                    "domain_path": f"p0/collection/{col_id}",
                    "parent_doorway_id": parent_id,
                    "status": "evergreen",
                    "salience_class": "evergreen",
                    "epistemic_role": "normal",
                    "stub_policy": "full",
                    "status_badge": "local" if col_rk == 1 else "collection",
                    "title": f"{name} (Knowledge Collection)",
                    "sigil_stack": "🔎",
                    "semantic_shard": f"{name} ({col_id}): {role}",
                    "rag_echo_shard": f"{col_id}, {name.lower()}, knowledge search, collection",
                    "echo_vector_field": role[:300],
                    "latent_function": f"Scoped Knowledge Bridge search collection '{col_id}'.",
                    "formatted_payload": f"{name}: {role}",
                    "native_locator": str(col.get("root") or sources_path.as_posix()),
                    "invoke_handle": f'nova_estate.py run knowledge -- search "<query>" --scope {col_id}',
                    "source_fingerprint": sha256_text(f"{col_id}|{name}|{role}"),
                }
            )
            if parent_id:
                edges.append({"from_cluster_id": cid, "to_cluster_id": parent_id, "rel_type": "child_of", "weight": 0.9, "note": "knowledge collection"})

    return units, edges, continent_ids, stats


def _harvest_skill_scent(location: str) -> str:
    p = Path(location)
    skill_md = p if p.name.lower() == "skill.md" else (p / "SKILL.md")
    if not skill_md.is_file():
        return ""
    try:
        raw = skill_md.read_text(encoding="utf-8", errors="replace")[:1536]
    except OSError:
        return ""
    fm, body = parse_yaml_frontmatter_unbounded(raw)
    desc = str(fm.get("description") or "").strip()
    headings = [ln.lstrip("#").strip() for ln in body.splitlines() if ln.startswith("#")][:6]
    snippet = " ".join(ln.strip() for ln in body.splitlines() if ln.strip() and not ln.startswith("#"))[:420]
    parts = [x for x in (desc, "; ".join(headings), snippet) if x]
    return " | ".join(parts)


def _compile_p1_capabilities(
    estate_root: Path,
    continent_ids: list[str],
    dunbar_names: set[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    units: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    seen_skills: set[str] = set()
    seen_faculties: set[str] = set()
    stats = {"dropped_restricted": 0, "demoted_local": 0}

    # 1. Active skills & faculty cores from Self (memory/self/self.sqlite3)
    self_db = estate_root / "memory" / "self" / "self.sqlite3"
    if self_db.is_file():
        try:
            conn = sqlite3.connect(f"{self_db.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
            conn.row_factory = sqlite3.Row
            try:
                conn.execute("PRAGMA busy_timeout=2000")
                for row in conn.execute(
                    "SELECT id, name, kind, presence, summary, location, calls, tags "
                    "FROM nodes WHERE kind IN ('skill', 'faculty_core') AND presence = 'active'"
                ):
                    nid = str(row["id"])
                    kind = str(row["kind"])
                    name = str(row["name"] or nid)
                    summary = str(row["summary"] or "")
                    loc = str(row["location"] or "")
                    tags = str(row["tags"] or "")
                    if kind == "skill":
                        slug = slugify(nid.split(":", 1)[1] if ":" in nid else name)
                        if slug in seen_skills:
                            continue
                        seen_skills.add(slug)
                        scent = _harvest_skill_scent(loc)
                        sem = f"{name} ({slug}): {summary}. {scent}".strip()[:1400]
                        skill_fm: dict[str, Any] = {}
                        skill_p = Path(loc)
                        skill_md_f = skill_p if skill_p.name.lower() == "skill.md" else (skill_p / "SKILL.md")
                        if skill_md_f.is_file():
                            try:
                                skill_fm, _ = parse_yaml_frontmatter_unbounded(skill_md_f.read_text(encoding="utf-8", errors="replace")[:4096])
                            except OSError:
                                skill_fm = {}
                        sk_rk, _ = classify_and_screen_text(sem, skill_fm, floor_rank=0, dunbar_names=dunbar_names)
                        if sk_rk >= 2:
                            stats["dropped_restricted"] += 1
                            continue
                        if sk_rk == 1:
                            stats["demoted_local"] += 1
                        parent_id = _route_continent_id(f"skill {slug} {summary} {tags}", continent_ids)
                        cid = f"P1:skill:{slug}"
                        units.append(
                            {
                                "cluster_id": cid,
                                "source_key": f"skill:{slug}",
                                "rel_path": f"skills/{slug}/SKILL.md",
                                "abs_path": loc or f"skills/{slug}/SKILL.md",
                                "compartment": RANK_TO_COMPARTMENT[sk_rk],
                                "compartment_rk": sk_rk,
                                "tier": 1,
                                "plane": "P1",
                                "producer": "self_skill",
                                "domain_path": f"p1/skill/{slug}",
                                "parent_doorway_id": parent_id,
                                "status": "active",
                                "salience_class": "evergreen",
                                "epistemic_role": "normal",
                                "stub_policy": "full",
                                "status_badge": "local" if sk_rk == 1 else "active",
                                "title": name,
                                "sigil_stack": "⚙️",
                                "semantic_shard": sem,
                                "rag_echo_shard": f"{slug}, {name.lower()}, {tags}",
                                "echo_vector_field": summary[:300],
                                "latent_function": f"Active agent skill '{slug}'.",
                                "formatted_payload": sem,
                                "native_locator": loc or f"skills/{slug}/SKILL.md",
                                "invoke_handle": f"skill:{slug}",
                                "source_fingerprint": sha256_text(sem),
                            }
                        )
                        if parent_id:
                            edges.append({"from_cluster_id": cid, "to_cluster_id": parent_id, "rel_type": "child_of", "weight": 0.8, "note": "skill doorway"})
                    elif kind == "faculty_core":
                        slug = slugify(nid.split(":", 1)[1] if ":" in nid else name)
                        if slug in seen_faculties:
                            continue
                        seen_faculties.add(slug)
                        parent_id = _route_continent_id("memory continuity mind cognition", continent_ids)
                        cid = f"P1:faculty:{slug}"
                        sem = f"MIND v2.0.0 Faculty Core [{slug}] ({name}): {summary}"
                        units.append(
                            {
                                "cluster_id": cid,
                                "source_key": f"faculty:{slug}",
                                "rel_path": f"skills/nova/references/mind/faculty-cores/{slug}.core.md",
                                "abs_path": loc or f"faculty-cores/{slug}.core.md",
                                "compartment": "ordinary",
                                "compartment_rk": 0,
                                "tier": 1,
                                "plane": "P1",
                                "producer": "mind_faculty",
                                "domain_path": f"p1/faculty/{slug}",
                                "parent_doorway_id": parent_id,
                                "status": "evergreen",
                                "salience_class": "evergreen",
                                "epistemic_role": "normal",
                                "stub_policy": "full",
                                "status_badge": "faculty",
                                "title": f"MIND Faculty: {name}",
                                "sigil_stack": "🧠",
                                "semantic_shard": sem[:1200],
                                "rag_echo_shard": f"{slug}, {name.lower()}, mind faculty core, {tags}",
                                "echo_vector_field": summary[:300],
                                "latent_function": f"Resident MIND v2.0.0 cognitive faculty [{slug}].",
                                "formatted_payload": sem[:1400],
                                "native_locator": loc or f"faculty:{slug}",
                                "invoke_handle": f"faculty:{slug}",
                                "source_fingerprint": sha256_text(sem),
                            }
                        )
            finally:
                conn.close()
        except sqlite3.DatabaseError:
            pass

    # 2. Direct plugin skills/ & MIND faculty-cores fallback (ensures complete P1 even before Self runs!)
    plugin_root = detect_plugin_skills_root()
    if plugin_root and plugin_root.is_dir():
        for child in sorted(plugin_root.iterdir()):
            skill_md = child / "SKILL.md"
            if not (child.is_dir() and skill_md.is_file()):
                continue
            slug = slugify(child.name)
            if slug in seen_skills:
                continue
            seen_skills.add(slug)
            scent = _harvest_skill_scent(skill_md.as_posix())
            raw_head = skill_md.read_text(encoding="utf-8", errors="replace")[:4096]
            fm, _ = parse_yaml_frontmatter_unbounded(raw_head)
            name = str(fm.get("name") or slug).strip()
            desc = str(fm.get("description") or "").strip()
            sem = f"{name} ({slug}): {desc}. {scent}".strip()[:1400]
            sk_rk, _ = classify_and_screen_text(sem, fm, floor_rank=0, dunbar_names=dunbar_names)
            if sk_rk >= 2:
                stats["dropped_restricted"] += 1
                continue
            if sk_rk == 1:
                stats["demoted_local"] += 1
            parent_id = _route_continent_id(f"skill {slug} {desc}", continent_ids)
            cid = f"P1:skill:{slug}"
            units.append(
                {
                    "cluster_id": cid,
                    "source_key": f"skill:{slug}",
                    "rel_path": f"skills/{slug}/SKILL.md",
                    "abs_path": skill_md.as_posix(),
                    "compartment": RANK_TO_COMPARTMENT[sk_rk],
                    "compartment_rk": sk_rk,
                    "tier": 1,
                    "plane": "P1",
                    "producer": "plugin_skill",
                    "domain_path": f"p1/skill/{slug}",
                    "parent_doorway_id": parent_id,
                    "status": "active",
                    "salience_class": "evergreen",
                    "epistemic_role": "normal",
                    "stub_policy": "full",
                    "status_badge": "local" if sk_rk == 1 else "active",
                    "title": name,
                    "sigil_stack": "⚙️",
                    "semantic_shard": sem,
                    "rag_echo_shard": f"{slug}, {name.lower()}, skill",
                    "echo_vector_field": desc[:300],
                    "latent_function": f"Bundled Nova skill '{slug}'.",
                    "formatted_payload": sem,
                    "native_locator": skill_md.as_posix(),
                    "invoke_handle": f"skill:{slug}",
                    "source_fingerprint": sha256_text(sem),
                }
            )
            if parent_id:
                edges.append({"from_cluster_id": cid, "to_cluster_id": parent_id, "rel_type": "child_of", "weight": 0.8, "note": "bundled skill"})

        # MIND v2.0.0 19 Faculty Cores (from installed plugin OR workbench layout)
        core_dirs = [
            plugin_root / "nova" / "references" / "mind" / "faculty-cores",
            plugin_root / "mind" / "faculty-cores",
        ]
        reg_files = [
            plugin_root / "nova" / "references" / "mind" / "core-registry.json",
            plugin_root / "mind" / "core-registry.json",
        ]
        reg_aliases: dict[str, tuple[str, list[str]]] = {}
        for rf in reg_files:
            rdata = read_json_optional(rf)
            if rdata and isinstance(rdata.get("cores"), list):
                for c in rdata["cores"]:
                    if isinstance(c, dict) and c.get("id"):
                        reg_aliases[str(c["id"])] = (
                            str(c.get("display_name") or c["id"]),
                            [str(a) for a in (c.get("aliases") or []) if isinstance(a, str)],
                        )
                break

        for cdir in core_dirs:
            if not cdir.is_dir():
                continue
            for cf in sorted(cdir.glob("*.core.md")):
                slug = cf.name[: -len(".core.md")]
                if slug in seen_faculties:
                    continue
                seen_faculties.add(slug)
                raw = cf.read_text(encoding="utf-8", errors="replace")[:1536]
                disp, aliases = reg_aliases.get(slug, (slug.replace("-", " ").title(), []))
                first_lines = " ".join(
                    ln.strip() for ln in raw.splitlines() if ln.strip() and not ln.startswith("#")
                )[:420]
                sem = f"MIND v2.0.0 Faculty Core [{slug}] ({disp}): {first_lines}"
                parent_id = _route_continent_id("memory continuity mind cognition", continent_ids)
                cid = f"P1:faculty:{slug}"
                units.append(
                    {
                        "cluster_id": cid,
                        "source_key": f"faculty:{slug}",
                        "rel_path": f"skills/nova/references/mind/faculty-cores/{cf.name}",
                        "abs_path": cf.as_posix(),
                        "compartment": "ordinary",
                        "compartment_rk": 0,
                        "tier": 1,
                        "plane": "P1",
                        "producer": "mind_faculty",
                        "domain_path": f"p1/faculty/{slug}",
                        "parent_doorway_id": parent_id,
                        "status": "evergreen",
                        "salience_class": "evergreen",
                        "epistemic_role": "normal",
                        "stub_policy": "full",
                        "status_badge": "faculty",
                        "title": f"MIND Faculty: {disp}",
                        "sigil_stack": "🧠",
                        "semantic_shard": sem[:1200],
                        "rag_echo_shard": ", ".join([slug, disp.lower(), "mind faculty core", *aliases]),
                        "echo_vector_field": first_lines[:300],
                        "latent_function": f"Resident MIND v2.0.0 cognitive faculty [{slug}].",
                        "formatted_payload": sem[:1400],
                        "native_locator": cf.as_posix(),
                        "invoke_handle": f"faculty:{slug}",
                        "source_fingerprint": sha256_text(sem),
                    }
                )
            break

    # 3. Working Prompt Archive tools (68 Free / 118 Emergent / custom user Phials)
    pa_entries = estate_root / "Our Wiki" / "Notes" / "Prompt Archive" / "Entries"
    if pa_entries.is_dir():
        parent_pa = _route_continent_id("prompt archive working tool rack phial", continent_ids)
        for md in sorted(pa_entries.glob("*.md")):
            if is_link_or_reparse(md) or is_sensitive_filename(md.name):
                continue
            try:
                raw = md.read_text(encoding="utf-8", errors="replace")
            except OSError:
                continue
            fm, rest = parse_yaml_frontmatter_unbounded(raw)
            pa_rk, _ = classify_and_screen_text(raw, fm, floor_rank=0, dunbar_names=dunbar_names)
            if pa_rk >= 2:
                stats["dropped_restricted"] += 1
                continue
            if pa_rk == 1:
                stats["demoted_local"] += 1
            title = str(fm.get("title") or md.stem.split(" -- ", 1)[0]).strip()
            aid = str(fm.get("archive_id") or slugify(title))
            subjects = fm.get("subjects") if isinstance(fm.get("subjects"), list) else []
            tags = fm.get("tags") if isinstance(fm.get("tags"), list) else []
            aliases = fm.get("aliases") if isinstance(fm.get("aliases"), list) else []
            header_part = re.split(r"<!--\s*prompt-archive:exact:start\s*-->", rest, maxsplit=1)[0]
            summary = ""
            for ln in header_part.splitlines()[:30]:
                s = ln.strip()
                if s and not s.startswith(("#", "---", ">", "!", "*", "-", "[", "<!--", "```")):
                    summary = s[:280]
                    break
            body_preview = re.sub(r"\s+", " ", FENCE_RE.sub(lambda m: m.group(0)[:600], rest)).strip()[:520]
            sem = f"{title} ({', '.join(str(x) for x in subjects)}): {summary or body_preview}"
            echo = ", ".join(
                dict.fromkeys(
                    x.strip().lower()
                    for x in [title, *[str(a) for a in aliases], *[str(s) for s in subjects], *[str(t) for t in tags], "phial", "prompt archive", "tool"]
                    if x and str(x).strip()
                )
            )
            cid = f"P1:prompt:{slugify(aid)}"
            rel_posix = f"Our Wiki/Notes/Prompt Archive/Entries/{md.name}"
            units.append(
                {
                    "cluster_id": cid,
                    "source_key": f"prompt:{md.name}",
                    "rel_path": rel_posix,
                    "abs_path": md.as_posix(),
                    "compartment": RANK_TO_COMPARTMENT[pa_rk],
                    "compartment_rk": pa_rk,
                    "tier": 1,
                    "plane": "P1",
                    "producer": "prompt_archive",
                    "domain_path": f"p1/prompt/{slugify(title)}",
                    "parent_doorway_id": parent_pa,
                    "status": "active",
                    "salience_class": "evergreen",
                    "epistemic_role": "normal",
                    "stub_policy": "full",
                    "status_badge": "local" if pa_rk == 1 else "tool",
                    "title": title,
                    "sigil_stack": "🧪",
                    "semantic_shard": sem[:1200],
                    "rag_echo_shard": echo[:500],
                    "echo_vector_field": (summary or body_preview)[:300],
                    "latent_function": f"Prompt Archive working tool '{title}'.",
                    "formatted_payload": f"{title}\n{summary}\n{body_preview}"[:1400],
                    "native_locator": md.as_posix(),
                    "invoke_handle": f"wiki:Notes/Prompt Archive/Entries/{md.name}",
                    "source_fingerprint": sha256_text(raw),
                }
            )
            if parent_pa:
                edges.append({"from_cluster_id": cid, "to_cluster_id": parent_pa, "rel_type": "child_of", "weight": 0.7, "note": "prompt archive"})

    return units, edges, stats


def _parse_h3_sections(markdown_text: str) -> list[tuple[str, str]]:
    """Extract real ### sections after stripping HTML comments and fenced example blocks."""
    cleaned = HTML_COMMENT_RE.sub("", markdown_text)
    cleaned = FENCE_RE.sub("", cleaned)
    sections: list[tuple[str, str]] = []
    cur_title: str | None = None
    cur_lines: list[str] = []
    for ln in cleaned.splitlines():
        st = ln.strip()
        if st.startswith("### "):
            if cur_title:
                body = "\n".join(cur_lines).strip()
                if body:
                    sections.append((cur_title, body))
            cur_title = st[4:].strip()
            cur_lines = []
        elif st.startswith("## "):
            if cur_title:
                body = "\n".join(cur_lines).strip()
                if body:
                    sections.append((cur_title, body))
            cur_title = None
            cur_lines = []
        elif cur_title is not None:
            if st and not (st.startswith("*(") and st.endswith(")*")):
                cur_lines.append(ln)
    if cur_title:
        body = "\n".join(cur_lines).strip()
        if body:
            sections.append((cur_title, body))
    return sections


def _parse_yammerknit_markdown(
    md_path: Path,
    *,
    rel_path: str,
    floor_rank: int,
    default_plane: str,
    default_producer: str,
    dunbar_names: set[str],
    continent_ids: list[str],
) -> tuple[dict[str, Any] | None, list[dict[str, Any]], int]:
    """Parse a Markdown / Yammerknit crystal file with unbounded frontmatter & privacy gate."""
    try:
        raw = md_path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return None, [], 0
    fm, body = parse_yaml_frontmatter_unbounded(raw)
    rk, reasons = classify_and_screen_text(raw, fm, floor_rank=floor_rank, dunbar_names=dunbar_names)
    if rk >= 2:
        return None, [], 2  # Restricted / secret -> dropped from ALL shards!

    plane = str(fm.get("plane") or default_plane).upper()
    if plane not in PLANES:
        plane = default_plane
    title = str(fm.get("title") or "").strip()
    if not title:
        for ln in body.splitlines()[:20]:
            if ln.startswith("# "):
                title = ln[2:].strip()
                break
    if not title:
        title = md_path.stem

    cid = str(fm.get("cluster_id") or fm.get("id") or f"{plane}:{default_producer}:{slugify(rel_path)}").strip()
    ep_role = str(fm.get("epistemic_role") or "normal").strip().lower()
    if ep_role not in ("normal", "contrary", "rationale", "standing_hold"):
        ep_role = "normal"
    salience = str(fm.get("salience_class") or "evergreen").strip().lower()
    if salience not in ("evergreen", "rolling"):
        salience = "evergreen"
    status = str(fm.get("status") or "active").strip().lower()
    if status not in ("active", "superseded", "composted", "evergreen"):
        status = "active"

    # Extract optional Yammerknit structured sections if present
    cues_m = CUES_COMMENT_RE.search(body)
    cues_txt = cues_m.group(1).strip() if cues_m else ""
    sec_map: dict[str, str] = {}
    cur_h = ""
    buf: list[str] = []
    for ln in body.splitlines():
        if ln.startswith("## "):
            if cur_h:
                sec_map[cur_h] = "\n".join(buf).strip()
            cur_h = ln[3:].strip().lower()
            buf = []
        else:
            buf.append(ln)
    if cur_h:
        sec_map[cur_h] = "\n".join(buf).strip()

    semantic = (
        sec_map.get("semantic shard")
        or sec_map.get("summary")
        or str(fm.get("summary") or "")
        or re.sub(r"\s+", " ", HTML_COMMENT_RE.sub("", body)).strip()[:1200]
    )
    tags_raw = fm.get("tags")
    tags_str = ", ".join(str(t) for t in tags_raw) if isinstance(tags_raw, list) else str(tags_raw or "")
    echo = (
        sec_map.get("rag echo shard")
        or sec_map.get("echo shard")
        or ", ".join(x for x in (title.lower(), cues_txt, tags_str) if x)
    )
    evf = sec_map.get("echo vector field") or semantic[:320]
    latent = sec_map.get("latent function") or str(fm.get("latent_function") or f"{default_producer} crystal.")
    payload = sec_map.get("formatted payload") or body[:1600]
    invoke = str(fm.get("invoke_handle") or (f"wiki:{rel_path[len('Our Wiki/'):]}" if rel_path.startswith("Our Wiki/") else rel_path))
    parent_id = str(fm.get("parent_doorway_id") or "") or _route_continent_id(f"{title} {echo} {semantic[:200]}", continent_ids)

    unit = {
        "cluster_id": cid,
        "source_key": f"{default_producer}:{rel_path}",
        "rel_path": rel_path,
        "abs_path": md_path.as_posix(),
        "compartment": RANK_TO_COMPARTMENT[rk],
        "compartment_rk": rk,
        "tier": 2 if plane in ("P2", "P3") else (0 if plane == "P0" else 1),
        "plane": plane,
        "producer": str(fm.get("producer") or default_producer),
        "domain_path": str(fm.get("domain_path") or f"{plane.lower()}/{default_producer}/{slugify(title)}"),
        "parent_doorway_id": parent_id,
        "status": status,
        "salience_class": salience,
        "epistemic_role": ep_role,
        "stub_policy": "full",
        "status_badge": ep_role if ep_role != "normal" else ("local" if rk == 1 else None),
        "title": title,
        "sigil_stack": str(fm.get("sigil_stack") or fm.get("sigil") or "💠"),
        "semantic_shard": semantic[:1500],
        "rag_echo_shard": echo[:600],
        "echo_vector_field": evf[:400],
        "latent_function": latent[:400],
        "formatted_payload": payload[:1800],
        "native_locator": md_path.as_posix(),
        "invoke_handle": invoke,
        "source_fingerprint": sha256_text(raw),
        "screen_reasons": reasons,
    }

    parsed_edges: list[dict[str, Any]] = []
    for rel in ("contradicts", "reframes", "supports", "applies_to", "related_to"):
        targets = fm.get(rel)
        if isinstance(targets, str) and targets.strip():
            targets = [targets.strip()]
        if isinstance(targets, list):
            for tgt in targets:
                ts = str(tgt).strip()
                if ts:
                    parsed_edges.append(
                        {"from_cluster_id": cid, "to_cluster_id": ts, "rel_type": rel, "weight": 1.0, "note": "frontmatter"}
                    )
    return unit, parsed_edges, rk


def _compile_p2_and_p3(
    estate_root: Path,
    continent_ids: list[str],
    dunbar_names: set[str],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]], dict[str, int]]:
    units: list[dict[str, Any]] = []
    edges: list[dict[str, Any]] = []
    stats = {"dropped_restricted": 0, "demoted_local": 0, "p3_mounts_loaded": 0}

    wiki_root = estate_root / "Our Wiki"
    notes_dir = wiki_root / "Notes"

    # 1. Top-level Wiki anchors + Notes/*.md (excluding Prompt Archive/)
    wiki_files: list[Path] = []
    for anchor_name in ("Home.md", "About Collaborative Dynamics and Nova.md"):
        p = wiki_root / anchor_name
        if p.is_file():
            wiki_files.append(p)
    if notes_dir.is_dir():
        for cur_str, dirs, files in os.walk(notes_dir, topdown=True, followlinks=False):
            cur = Path(cur_str)
            dirs[:] = sorted(
                d for d in dirs
                if d.lower() not in {"prompt archive", ".obsidian", ".nova", ".trash"}
                and not d.startswith(".")
                and not is_link_or_reparse(cur / d)
            )
            for fname in sorted(files):
                if not fname.lower().endswith(".md") or fname.startswith(".") or is_sensitive_filename(fname):
                    continue
                fp = cur / fname
                if not is_link_or_reparse(fp):
                    wiki_files.append(fp)

    for fp in wiki_files:
        rel_posix = fp.relative_to(estate_root).as_posix()
        unit, pedges, rk = _parse_yammerknit_markdown(
            fp,
            rel_path=rel_posix,
            floor_rank=0,
            default_plane="P2",
            default_producer="our_wiki",
            dunbar_names=dunbar_names,
            continent_ids=continent_ids,
        )
        if rk >= 2 or unit is None:
            stats["dropped_restricted"] += 1
            continue
        if rk == 1:
            stats["demoted_local"] += 1

        # Special epistemic tagging & section extraction for operational ledgers
        fname_low = fp.name.lower()
        raw_txt = fp.read_text(encoding="utf-8", errors="replace")
        if fname_low == "harness rationale and watch triggers.md":
            unit["epistemic_role"] = "rationale"
            unit["status_badge"] = "rationale"
            for sec_title, sec_body in _parse_h3_sections(raw_txt):
                srk, _ = classify_and_screen_text(sec_title + "\n" + sec_body, {}, floor_rank=rk, dunbar_names=dunbar_names)
                if srk >= 2:
                    stats["dropped_restricted"] += 1
                    continue
                is_contrary = any(w in (sec_title + " " + sec_body).lower() for w in ("contrary", "avoid", "never", "pitfall", "reframe", "override", "warning"))
                role = "contrary" if is_contrary else "rationale"
                scid = f"P2:rationale:{slugify(sec_title)}"
                units.append(
                    {
                        **unit,
                        "cluster_id": scid,
                        "source_key": f"rationale:{slugify(sec_title)}",
                        "compartment": RANK_TO_COMPARTMENT[srk],
                        "compartment_rk": srk,
                        "producer": "watch_triggers",
                        "epistemic_role": role,
                        "status_badge": role,
                        "title": sec_title,
                        "sigil_stack": "⚠️",
                        "semantic_shard": f"{sec_title}: {sec_body[:1100]}",
                        "rag_echo_shard": f"watch trigger, rationale, {sec_title.lower()}",
                        "echo_vector_field": sec_body[:300],
                        "latent_function": "Harness rationale / contrary watch trigger.",
                        "formatted_payload": f"### {sec_title}\n{sec_body}"[:1400],
                    }
                )
                edges.append({"from_cluster_id": scid, "to_cluster_id": unit["cluster_id"], "rel_type": "reframes", "weight": 0.9, "note": "watch trigger"})
        elif fname_low == "standing decisions and holds.md":
            unit["epistemic_role"] = "standing_hold"
            unit["status_badge"] = "hold"
            for sec_title, sec_body in _parse_h3_sections(raw_txt):
                srk, _ = classify_and_screen_text(sec_title + "\n" + sec_body, {}, floor_rank=rk, dunbar_names=dunbar_names)
                if srk >= 2:
                    stats["dropped_restricted"] += 1
                    continue
                scid = f"P2:hold:{slugify(sec_title)}"
                units.append(
                    {
                        **unit,
                        "cluster_id": scid,
                        "source_key": f"standing-hold:{slugify(sec_title)}",
                        "compartment": RANK_TO_COMPARTMENT[srk],
                        "compartment_rk": srk,
                        "producer": "standing_holds",
                        "epistemic_role": "standing_hold",
                        "status_badge": "hold",
                        "title": sec_title,
                        "sigil_stack": "🛑",
                        "semantic_shard": f"Standing Hold — {sec_title}: {sec_body[:1100]}",
                        "rag_echo_shard": f"standing hold, settled decision, {sec_title.lower()}",
                        "echo_vector_field": sec_body[:300],
                        "latent_function": "Settled user standing hold; honor without recreating Groundhog Day.",
                        "formatted_payload": f"### {sec_title}\n{sec_body}"[:1400],
                    }
                )
                edges.append({"from_cluster_id": scid, "to_cluster_id": unit["cluster_id"], "rel_type": "applies_to", "weight": 0.9, "note": "standing hold"})
        elif fname_low == "trance and open reveries.md":
            for sec_title, sec_body in _parse_h3_sections(raw_txt):
                srk, _ = classify_and_screen_text(sec_title + "\n" + sec_body, {}, floor_rank=rk, dunbar_names=dunbar_names)
                if srk >= 2:
                    stats["dropped_restricted"] += 1
                    continue
                is_seed = sec_title.startswith("S-")
                scid = f"P2:trance:{slugify(sec_title)}"
                units.append(
                    {
                        **unit,
                        "cluster_id": scid,
                        "source_key": f"trance-reverie:{slugify(sec_title)}",
                        "compartment": RANK_TO_COMPARTMENT[srk],
                        "compartment_rk": srk,
                        "producer": "trance_reveries",
                        "salience_class": "rolling" if is_seed else "evergreen",
                        "status_badge": "seed" if is_seed else "hypothesis",
                        "title": sec_title,
                        "sigil_stack": "🌙",
                        "semantic_shard": f"{sec_title}: {sec_body[:1100]}",
                        "rag_echo_shard": f"trance, reverie, {'seed' if is_seed else 'hypothesis'}, {sec_title.lower()}",
                        "echo_vector_field": sec_body[:300],
                        "latent_function": "Active Trance hippocampal seed or working hypothesis.",
                        "formatted_payload": f"### {sec_title}\n{sec_body}"[:1400],
                    }
                )
                edges.append({"from_cluster_id": scid, "to_cluster_id": unit["cluster_id"], "rel_type": "supports", "weight": 0.85, "note": "trance bench"})

        units.append(unit)
        edges.extend(pedges)

    # 2. Trance consolidation crystals (`memory/trance/crystals.jsonl`)
    tc_path = estate_root / "memory" / "trance" / "crystals.jsonl"
    if tc_path.is_file():
        for idx, raw_ln in enumerate(tc_path.read_text(encoding="utf-8", errors="replace").splitlines()):
            ln = raw_ln.strip()
            if not ln:
                continue
            try:
                obj = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            title = str(obj.get("title") or f"Trance Crystal {idx + 1}").strip()
            mech = str(obj.get("mechanism") or "").strip()
            ccue = str(obj.get("contrary_cue") or "").strip()
            exp = str(obj.get("expectation") or "").strip()
            blob = f"{title}\n{mech}\nContrary cue: {ccue}\nExpectation: {exp}"
            rk, _ = classify_and_screen_text(blob, {}, floor_rank=0, dunbar_names=dunbar_names)
            if rk >= 2:
                stats["dropped_restricted"] += 1
                continue
            if rk == 1:
                stats["demoted_local"] += 1
            cid = f"P2:trance-crystal:{slugify(str(obj.get('crystal_id') or title))}"
            units.append(
                {
                    "cluster_id": cid,
                    "source_key": f"trance-crystal:{idx}",
                    "rel_path": "memory/trance/crystals.jsonl",
                    "abs_path": tc_path.as_posix(),
                    "compartment": RANK_TO_COMPARTMENT[rk],
                    "compartment_rk": rk,
                    "tier": 2,
                    "plane": "P2",
                    "producer": "trance_crystal",
                    "domain_path": f"p2/trance/{slugify(title)}",
                    "parent_doorway_id": _route_continent_id("trance consolidation memory", continent_ids),
                    "status": "evergreen",
                    "salience_class": "evergreen",
                    "epistemic_role": "rationale",
                    "stub_policy": "full",
                    "status_badge": "crystal",
                    "title": title,
                    "sigil_stack": "💎",
                    "semantic_shard": f"{title}: {mech}",
                    "rag_echo_shard": f"trance crystal, {title.lower()}, {ccue.lower()[:160]}",
                    "echo_vector_field": mech[:300],
                    "latent_function": f"Contrary cue: {ccue}" if ccue else "Graduated Trance consolidation crystal.",
                    "formatted_payload": blob[:1500],
                    "native_locator": tc_path.as_posix(),
                    "invoke_handle": "memory/trance/crystals.jsonl",
                    "source_fingerprint": sha256_text(blob),
                }
            )

    # 3. User-authored Yammerknit crystals in memory/novarag/crystals/{ordinary,local}/
    crystals_base = novarag_home_dir(estate_root) / "crystals"
    for sub, floor_rk in (("ordinary", 0), ("local", 1)):
        cdir = crystals_base / sub
        if not cdir.is_dir():
            continue
        for md in sorted(cdir.rglob("*.md")):
            if is_link_or_reparse(md) or is_sensitive_filename(md.name):
                continue
            rel_posix = md.relative_to(estate_root).as_posix()
            unit, pedges, rk = _parse_yammerknit_markdown(
                md,
                rel_path=rel_posix,
                floor_rank=floor_rk,
                default_plane="P2",
                default_producer=f"user_crystal_{sub}",
                dunbar_names=dunbar_names,
                continent_ids=continent_ids,
            )
            if rk >= 2 or unit is None:
                stats["dropped_restricted"] += 1
                continue
            if rk == 1 and floor_rk == 0:
                stats["demoted_local"] += 1
            units.append(unit)
            edges.extend(pedges)

    # 4. P3 Deep Archive declarative mounts (memory/novarag/registry.json)
    reg_data = read_json_optional(novarag_home_dir(estate_root) / "registry.json")
    if reg_data and isinstance(reg_data.get("mounts"), list):
        for mnt in reg_data["mounts"]:
            if not isinstance(mnt, dict) or mnt.get("enabled", True) is False:
                continue
            mid = slugify(str(mnt.get("id") or "mount"))
            raw_path = str(mnt.get("path") or "").strip()
            if not raw_path:
                continue
            mpath = Path(raw_path).expanduser()
            if not mpath.is_absolute():
                mpath = (estate_root / mpath).resolve(strict=False)
            floor_rk = max(
                classify_compartment_alias(mnt.get("compartment")),
                classify_compartment_alias(mnt.get("sensitivity")),
                classify_compartment_alias(mnt.get("visibility")),
                classify_compartment_alias(mnt.get("privacy")),
            )
            if floor_rk >= 2:
                stats["dropped_restricted"] += 1
                continue
            kind = str(mnt.get("kind") or ("sqlite_shard" if mpath.suffix.lower() in (".sqlite", ".sqlite3", ".db") else "markdown_dir")).lower()
            plane = str(mnt.get("plane") or "P3").upper()
            if plane not in PLANES:
                plane = "P3"

            if kind == "markdown_dir" and mpath.is_dir() and not is_link_or_reparse(mpath):
                stats["p3_mounts_loaded"] += 1
                for md in sorted(mpath.rglob("*.md")):
                    if is_link_or_reparse(md) or is_sensitive_filename(md.name):
                        continue
                    rel_posix = f"mount/{mid}/{md.relative_to(mpath).as_posix()}"
                    unit, pedges, rk = _parse_yammerknit_markdown(
                        md,
                        rel_path=rel_posix,
                        floor_rank=floor_rk,
                        default_plane=plane,
                        default_producer=f"mount_{mid}",
                        dunbar_names=dunbar_names,
                        continent_ids=continent_ids,
                    )
                    if rk >= 2 or unit is None:
                        stats["dropped_restricted"] += 1
                        continue
                    if rk == 1 and floor_rk == 0:
                        stats["demoted_local"] += 1
                    units.append(unit)
                    edges.extend(pedges)
            elif kind == "sqlite_shard" and mpath.is_file() and not is_link_or_reparse(mpath):
                try:
                    sconn = sqlite3.connect(f"{mpath.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
                    sconn.row_factory = sqlite3.Row
                    try:
                        tables = {r[0] for r in sconn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
                        if "clusters" in tables:
                            stats["p3_mounts_loaded"] += 1
                            cols = {r[1] for r in sconn.execute("PRAGMA table_info(clusters)")}
                            for row in sconn.execute("SELECT * FROM clusters LIMIT 2000"):
                                rd = dict(row)
                                row_rk = max(
                                    floor_rk,
                                    int(rd.get("compartment_rk", 0)) if "compartment_rk" in cols else 0,
                                    classify_compartment_alias(rd.get("compartment")),
                                )
                                title = str(rd.get("title") or rd.get("cluster_id") or "Archive Item")
                                sem = str(rd.get("semantic_shard") or title)
                                echo = str(rd.get("rag_echo_shard") or "")
                                screen_rk, _ = classify_and_screen_text(f"{title}\n{sem}\n{echo}", {}, floor_rank=row_rk, dunbar_names=dunbar_names)
                                if screen_rk >= 2:
                                    stats["dropped_restricted"] += 1
                                    continue
                                cid = f"{plane}:mount:{mid}:{slugify(str(rd.get('cluster_id') or title))}"
                                units.append(
                                    {
                                        "cluster_id": cid,
                                        "source_key": f"mount:{mid}:{rd.get('source_key') or cid}",
                                        "rel_path": f"mount/{mid}/{rd.get('source_key') or cid}",
                                        "abs_path": mpath.as_posix(),
                                        "compartment": RANK_TO_COMPARTMENT[screen_rk],
                                        "compartment_rk": screen_rk,
                                        "tier": 2,
                                        "plane": plane,
                                        "producer": f"mount_{mid}",
                                        "domain_path": f"{plane.lower()}/mount/{mid}",
                                        "parent_doorway_id": _route_continent_id(f"archive research {title}", continent_ids),
                                        "status": "active",
                                        "salience_class": "evergreen",
                                        "epistemic_role": "normal",
                                        "stub_policy": "full",
                                        "status_badge": mid,
                                        "title": title,
                                        "sigil_stack": str(rd.get("sigil_stack") or "🧵"),
                                        "semantic_shard": sem[:1500],
                                        "rag_echo_shard": echo[:600],
                                        "echo_vector_field": str(rd.get("echo_vector_field") or sem[:300]),
                                        "latent_function": str(rd.get("latent_function") or f"Mounted P3 archive crystal ({mid})."),
                                        "formatted_payload": str(rd.get("formatted_payload") or sem[:1500]),
                                        "native_locator": mpath.as_posix(),
                                        "invoke_handle": f"mount:{mid}:{rd.get('cluster_id') or cid}",
                                        "source_fingerprint": sha256_text(sem),
                                    }
                                )
                    finally:
                        sconn.close()
                except sqlite3.DatabaseError:
                    pass

    return units, edges, stats


def compile_estate(estate_root: Path) -> dict[str, Any]:
    """Deterministically compile P0/P1/P2/P3 into memory/novarag/compiled/ without mutating user files."""
    t0 = time.perf_counter()
    nhome, _ = _ensure_novarag_dirs_and_configs(estate_root)
    dunbar_names = _load_dunbar_names_readonly(estate_root)

    p0_units, p0_edges, continent_ids, p0_stats = _compile_p0_doorways(estate_root, dunbar_names)
    p1_units, p1_edges, p1_stats = _compile_p1_capabilities(estate_root, continent_ids, dunbar_names)
    p23_units, p23_edges, p23_stats = _compile_p2_and_p3(estate_root, continent_ids, dunbar_names)
    agg_stats = {
        "dropped_restricted": p0_stats["dropped_restricted"] + p1_stats["dropped_restricted"] + p23_stats["dropped_restricted"],
        "demoted_local": p0_stats["demoted_local"] + p1_stats["demoted_local"] + p23_stats["demoted_local"],
        "p3_mounts_loaded": p23_stats["p3_mounts_loaded"],
    }

    # Deduplicate by cluster_id (deterministic order)
    by_id: dict[str, dict[str, Any]] = {}
    for u in (*p0_units, *p1_units, *p23_units):
        by_id[u["cluster_id"]] = u

    all_units = list(by_id.values())
    all_edges: list[dict[str, Any]] = []
    seen_e: set[tuple[str, str, str]] = set()
    for e in (*p0_edges, *p1_edges, *p23_edges):
        frm = str(e.get("from_cluster_id") or "")
        to = str(e.get("to_cluster_id") or "")
        rel = str(e.get("rel_type") or "related_to")
        if rel not in VALID_REL_TYPES:
            rel = "related_to"
        if frm in by_id and to in by_id and frm != to:
            key = (frm, to, rel)
            if key not in seen_e:
                seen_e.add(key)
                all_edges.append(
                    {
                        "from_cluster_id": frm,
                        "to_cluster_id": to,
                        "rel_type": rel,
                        "weight": float(e.get("weight", 1.0)),
                        "note": str(e.get("note", "")),
                    }
                )

    plane_counts = {p: sum(1 for u in all_units if u["plane"] == p) for p in PLANES}
    comp_counts = {
        "ordinary": sum(1 for u in all_units if int(u["compartment_rk"]) == 0),
        "local_only": sum(1 for u in all_units if int(u["compartment_rk"]) == 1),
    }

    compiled_payload = {
        "schema": "nova-novarag-compiled/v1",
        "compiled_at": utc_now(),
        "estate_root": estate_root.as_posix(),
        "plane_counts": plane_counts,
        "compartment_counts": comp_counts,
        "stats": agg_stats,
        "units": all_units,
        "edges": all_edges,
    }
    compiled_dir = nhome / "compiled"
    atomic_write_json(compiled_dir / "compiled_units.json", compiled_payload)

    # Emit compact human-readable ATLAS.md (never touches user files in Our Wiki/)
    atlas_lines = [
        "# NovaRAG Compiled Atlas (Generated — Do Not Hand-Edit)",
        "",
        f"- Compiled at: `{compiled_payload['compiled_at']}`",
        f"- Planes: P0={plane_counts['P0']}, P1={plane_counts['P1']}, P2={plane_counts['P2']}, P3={plane_counts['P3']}",
        f"- Compartments: ordinary={comp_counts['ordinary']}, local_only={comp_counts['local_only']} (restricted dropped={agg_stats['dropped_restricted']})",
        "",
        "## P0 Doorways",
    ]
    for u in all_units:
        if u["plane"] == "P0":
            atlas_lines.append(f"- `{u['cluster_id']}` — **{u['title']}** (`{u['stub_policy']}`)")
    atomic_write_bytes(compiled_dir / "ATLAS.md", ("\n".join(atlas_lines) + "\n").encode("utf-8"))

    return {
        "schema": "nova-novarag-compile/v1",
        "ok": True,
        "estate_root": estate_root.as_posix(),
        "compiled_file": (compiled_dir / "compiled_units.json").as_posix(),
        "total_units": len(all_units),
        "total_edges": len(all_edges),
        "plane_counts": plane_counts,
        "compartment_counts": comp_counts,
        "dropped_restricted": agg_stats["dropped_restricted"],
        "demoted_local": agg_stats["demoted_local"],
        "p3_mounts_loaded": agg_stats["p3_mounts_loaded"],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


# ---------------------------------------------------------------------------
# Dual Physical Immutable Shard Builder (`sync`)
# ---------------------------------------------------------------------------

SHARD_DDL = """
PRAGMA foreign_keys = ON;
PRAGMA journal_mode = DELETE;

CREATE TABLE meta (
    key TEXT PRIMARY KEY,
    value TEXT NOT NULL
);

CREATE TABLE sources (
    source_key TEXT PRIMARY KEY,
    rel_path TEXT NOT NULL,
    abs_path TEXT NOT NULL,
    title TEXT NOT NULL,
    compartment TEXT NOT NULL CHECK (compartment IN ('ordinary', 'local_only')),
    compartment_rk INTEGER NOT NULL CHECK (compartment_rk IN (0, 1)),
    sha256 TEXT NOT NULL,
    is_active INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);

CREATE TABLE clusters (
    cluster_id TEXT PRIMARY KEY,
    source_key TEXT NOT NULL REFERENCES sources(source_key) ON DELETE CASCADE,
    ordinal INTEGER NOT NULL DEFAULT 0,
    compartment TEXT NOT NULL CHECK (compartment IN ('ordinary', 'local_only')),
    compartment_rk INTEGER NOT NULL CHECK (compartment_rk IN (0, 1)),
    title TEXT NOT NULL,
    sigil_stack TEXT NOT NULL DEFAULT '',
    semantic_shard TEXT NOT NULL,
    rag_echo_shard TEXT NOT NULL DEFAULT '',
    echo_vector_field TEXT NOT NULL DEFAULT '',
    latent_function TEXT NOT NULL DEFAULT '',
    formatted_payload TEXT NOT NULL DEFAULT ''
);

CREATE TABLE crystal_meta (
    cluster_id TEXT PRIMARY KEY REFERENCES clusters(cluster_id) ON DELETE CASCADE,
    source_key TEXT NOT NULL REFERENCES sources(source_key) ON DELETE CASCADE,
    tier INTEGER NOT NULL CHECK (tier IN (0, 1, 2)),
    plane TEXT NOT NULL CHECK (plane IN ('P0', 'P1', 'P2', 'P3')),
    producer TEXT NOT NULL,
    domain_path TEXT NOT NULL,
    parent_doorway_id TEXT,
    status TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'superseded', 'composted', 'evergreen')),
    salience_class TEXT NOT NULL DEFAULT 'evergreen' CHECK (salience_class IN ('evergreen', 'rolling')),
    epistemic_role TEXT NOT NULL DEFAULT 'normal' CHECK (epistemic_role IN ('normal', 'contrary', 'rationale', 'standing_hold')),
    stub_policy TEXT NOT NULL DEFAULT 'full' CHECK (stub_policy IN ('full', 'category_only_static')),
    status_badge TEXT,
    native_locator TEXT NOT NULL,
    invoke_handle TEXT,
    source_fingerprint TEXT,
    stale_source INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE edges (
    edge_id INTEGER PRIMARY KEY AUTOINCREMENT,
    from_cluster_id TEXT NOT NULL REFERENCES clusters(cluster_id) ON DELETE CASCADE,
    to_cluster_id TEXT NOT NULL REFERENCES clusters(cluster_id) ON DELETE CASCADE,
    rel_type TEXT NOT NULL CHECK (rel_type IN ('contradicts', 'reframes', 'supports', 'applies_to', 'child_of', 'related_to')),
    weight REAL NOT NULL DEFAULT 1.0,
    note TEXT NOT NULL DEFAULT '',
    UNIQUE(from_cluster_id, to_cluster_id, rel_type)
);

CREATE VIRTUAL TABLE clusters_fts USING fts5(
    cluster_id UNINDEXED,
    source_key UNINDEXED,
    plane UNINDEXED,
    title,
    semantic_shard,
    rag_echo_shard,
    echo_vector_field,
    latent_function,
    formatted_payload,
    invoke_handle,
    tokenize='unicode61'
);

CREATE TABLE vectors (
    cluster_id TEXT PRIMARY KEY REFERENCES clusters(cluster_id) ON DELETE CASCADE,
    dim INTEGER NOT NULL,
    dtype TEXT NOT NULL,
    vec_blob BLOB NOT NULL,
    hubness_r REAL NOT NULL DEFAULT 0.0,
    provider TEXT NOT NULL,
    model TEXT NOT NULL
);

CREATE TABLE plane_matrices (
    plane TEXT NOT NULL CHECK (plane IN ('P0', 'P1', 'P2', 'P3')),
    face TEXT NOT NULL,
    dim INTEGER NOT NULL,
    dtype TEXT NOT NULL,
    row_count INTEGER NOT NULL,
    cluster_ids_json TEXT NOT NULL,
    hubness_blob BLOB NOT NULL,
    matrix_blob BLOB NOT NULL,
    baseline_json TEXT NOT NULL,
    PRIMARY KEY (plane, face)
);

CREATE INDEX idx_cm_plane_status ON crystal_meta(plane, status, epistemic_role);
CREATE INDEX idx_cm_parent ON crystal_meta(parent_doorway_id, plane);
CREATE INDEX idx_edges_from ON edges(from_cluster_id);
CREATE INDEX idx_edges_to ON edges(to_cluster_id);
"""


def _embed_text_for_unit(u: dict[str, Any]) -> str:
    parts = [
        f"[{u['plane']}] {u['title']}",
        u.get("semantic_shard", ""),
        u.get("rag_echo_shard", ""),
        u.get("latent_function", ""),
    ]
    return "\n".join(p.strip() for p in parts if p and p.strip())[:2400]


def _build_single_shard(
    out_path: Path,
    *,
    shard_kind: str,
    max_rk: int,
    units: list[dict[str, Any]],
    edges: list[dict[str, Any]],
    vectors_by_cid: dict[str, list[float]],
    provider: str,
    model: str,
    generation: int,
    extra_meta: dict[str, str],
) -> dict[str, Any]:
    """Build one immutable DELETE-mode shard atomically with FK=0 and compartment verification."""
    out_path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{out_path.name}.", suffix=".tmp", dir=str(out_path.parent))
    os.close(fd)
    tmp_path = Path(tmp_name)

    filtered_units = [u for u in units if int(u["compartment_rk"]) <= max_rk]
    valid_ids = {u["cluster_id"] for u in filtered_units}
    filtered_edges = [
        e for e in edges
        if e["from_cluster_id"] in valid_ids and e["to_cluster_id"] in valid_ids
    ]

    now = utc_now()
    try:
        conn = sqlite3.connect(str(tmp_path))
        try:
            conn.execute("PRAGMA synchronous = OFF")
            conn.execute("PRAGMA temp_store = MEMORY")
            conn.executescript(SHARD_DDL)
            conn.execute("PRAGMA foreign_keys = ON")

            # Insert sources (deduped by source_key, keeping max compartment_rk within shard cap)
            seen_src: dict[str, dict[str, Any]] = {}
            for u in filtered_units:
                sk = u["source_key"]
                rk = int(u["compartment_rk"])
                if rk > max_rk:
                    raise PrivacyFenceError(f"Compartment violation in {shard_kind}: {u['cluster_id']} rk={rk} > {max_rk}")
                if sk not in seen_src or rk > seen_src[sk]["compartment_rk"]:
                    seen_src[sk] = {
                        "source_key": sk,
                        "rel_path": u["rel_path"],
                        "abs_path": u["abs_path"],
                        "title": u["title"],
                        "compartment": RANK_TO_COMPARTMENT[rk],
                        "compartment_rk": rk,
                        "sha256": u.get("source_fingerprint") or sha256_text(u["semantic_shard"]),
                    }
            conn.executemany(
                "INSERT INTO sources VALUES (?, ?, ?, ?, ?, ?, ?, 1, ?)",
                [
                    (s["source_key"], s["rel_path"], s["abs_path"], s["title"], s["compartment"], s["compartment_rk"], s["sha256"], now)
                    for s in seen_src.values()
                ],
            )

            for idx, u in enumerate(filtered_units):
                rk = int(u["compartment_rk"])
                conn.execute(
                    "INSERT INTO clusters VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        u["cluster_id"],
                        u["source_key"],
                        idx,
                        RANK_TO_COMPARTMENT[rk],
                        rk,
                        u["title"],
                        u.get("sigil_stack", ""),
                        u.get("semantic_shard", ""),
                        u.get("rag_echo_shard", ""),
                        u.get("echo_vector_field", ""),
                        u.get("latent_function", ""),
                        u.get("formatted_payload", ""),
                    ),
                )
                conn.execute(
                    "INSERT INTO crystal_meta VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, 0, ?)",
                    (
                        u["cluster_id"],
                        u["source_key"],
                        int(u.get("tier", 2)),
                        u["plane"],
                        u.get("producer", "novarag"),
                        u.get("domain_path", ""),
                        u.get("parent_doorway_id"),
                        u.get("status", "active"),
                        u.get("salience_class", "evergreen"),
                        u.get("epistemic_role", "normal"),
                        u.get("stub_policy", "full"),
                        u.get("status_badge"),
                        u.get("native_locator", ""),
                        u.get("invoke_handle"),
                        u.get("source_fingerprint"),
                        now,
                    ),
                )
                conn.execute(
                    "INSERT INTO clusters_fts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        u["cluster_id"],
                        u["source_key"],
                        u["plane"],
                        u["title"],
                        u.get("semantic_shard", ""),
                        u.get("rag_echo_shard", ""),
                        u.get("echo_vector_field", ""),
                        u.get("latent_function", ""),
                        u.get("formatted_payload", ""),
                        u.get("invoke_handle") or "",
                    ),
                )

            for e in filtered_edges:
                conn.execute(
                    "INSERT OR IGNORE INTO edges (from_cluster_id, to_cluster_id, rel_type, weight, note) VALUES (?, ?, ?, ?, ?)",
                    (e["from_cluster_id"], e["to_cluster_id"], e["rel_type"], float(e.get("weight", 1.0)), e.get("note", "")),
                )

            # Pack per-plane vector matrices + CSLS hubness r_T
            vector_count = 0
            for pl in PLANES:
                pl_units = [u for u in filtered_units if u["plane"] == pl and u["cluster_id"] in vectors_by_cid]
                if not pl_units:
                    continue
                cids = [u["cluster_id"] for u in pl_units]
                vecs = [vectors_by_cid[cid] for cid in cids]
                hub_list, hub_blob, mat_blob, dim = compute_plane_hubness_and_blobs(vecs)
                for cid, raw_v, r_val in zip(cids, vecs, hub_list):
                    nv = normalize_vec_py(raw_v)
                    conn.execute(
                        "INSERT INTO vectors VALUES (?, ?, ?, ?, ?, ?, ?)",
                        (cid, dim, "float16", pack_f16_row(nv), float(r_val), provider, model),
                    )
                    vector_count += 1
                conn.execute(
                    "INSERT INTO plane_matrices VALUES (?, 'composite', ?, 'float16', ?, ?, ?, ?, ?)",
                    (
                        pl,
                        dim,
                        len(cids),
                        json.dumps(cids, ensure_ascii=False),
                        hub_blob,
                        mat_blob,
                        json.dumps(PLANE_BASELINES[pl]),
                    ),
                )

            meta_rows = {
                "schema": "novarag-portable-shard/v1",
                "engine_version": ENGINE_VERSION,
                "shard_kind": shard_kind,
                "generation": str(generation),
                "provider": provider,
                "model": model,
                "vector_count": str(vector_count),
                "built_at": now,
                **extra_meta,
            }
            conn.executemany("INSERT OR REPLACE INTO meta VALUES (?, ?)", list(meta_rows.items()))
            conn.commit()

            # Hard integrity & compartment verification BEFORE swap
            fk_rows = conn.execute("PRAGMA foreign_key_check").fetchall()
            if fk_rows:
                raise NovaRAGError(f"Foreign key check failed on {shard_kind}: {len(fk_rows)} error(s)", code="FK_CHECK_FAILED")
            max_obs = conn.execute("SELECT COALESCE(MAX(compartment_rk), 0) FROM clusters").fetchone()[0]
            if int(max_obs) > max_rk:
                raise PrivacyFenceError(f"Compartment check failed on {shard_kind}: max_rk={max_obs} > {max_rk}")
            jm = conn.execute("PRAGMA journal_mode=DELETE").fetchone()[0]
        finally:
            conn.close()

        os.replace(tmp_path, out_path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise

    plane_counts = {p: sum(1 for u in filtered_units if u["plane"] == p) for p in PLANES}
    return {
        "db_path": out_path.as_posix(),
        "shard_kind": shard_kind,
        "generation": generation,
        "cluster_count": len(filtered_units),
        "edge_count": len(filtered_edges),
        "vector_count": vector_count,
        "plane_counts": plane_counts,
        "max_compartment_rk": int(max_obs),
        "foreign_key_errors": 0,
        "journal_mode": str(jm).lower(),
    }


def _prune_old_generations(derived_dir: Path, keep_paths: set[Path], current_gen: int) -> int:
    keep_res = {p.resolve() for p in keep_paths}
    pruned = 0
    for item in derived_dir.iterdir():
        if not item.is_file():
            continue
        m = GEN_SHARD_RE.match(item.name)
        if not m:
            continue
        if int(m.group(1)) < (current_gen - 2) and item.resolve() not in keep_res:
            try:
                item.unlink(missing_ok=True)
                pruned += 1
            except OSError:
                pass
    return pruned


def sync_estate(
    estate_root: Path,
    *,
    rig_override: str | None = None,
    provider_override: str | None = None,
    model_override: str | None = None,
    ollama_url_override: str | None = None,
    endpoint_override: str | None = None,
    skip_compile: bool = False,
    strict: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    nhome, nderived = _ensure_novarag_dirs_and_configs(estate_root)

    compiled_file = nhome / "compiled" / "compiled_units.json"
    compile_receipt: dict[str, Any] | None = None
    if not skip_compile or not compiled_file.is_file():
        compile_receipt = compile_estate(estate_root)
    compiled = read_json_optional(compiled_file)
    if not compiled or not isinstance(compiled.get("units"), list):
        raise NovaRAGError("Compiled units missing; run compile first", code="COMPILE_MISSING")
    units: list[dict[str, Any]] = compiled["units"]
    edges: list[dict[str, Any]] = compiled.get("edges") or []

    rig_cfg = load_memory_rig(estate_root)
    eff_rig = (rig_override or rig_cfg["active_rig"]).strip().lower()
    if eff_rig == "gear2":
        eff_rig = "instant"
    eff_provider = (provider_override or rig_cfg.get("provider") or eff_rig).strip().lower()
    eff_model = model_override or rig_cfg.get("model")
    eff_ollama_url = ollama_url_override or os.environ.get("NOVA_NOVARAG_OLLAMA_URL") or rig_cfg.get("ollama_url") or DEFAULT_OLLAMA_URL
    eff_endpoint = endpoint_override or rig_cfg.get("endpoint_url")
    eff_api_env = rig_cfg.get("api_key_env_var")

    vectors_ordinary: dict[str, list[float]] = {}
    vectors_local: dict[str, list[float]] = {}
    fallback_used = False
    fallback_reason = ""
    actual_provider = "instant"
    actual_model = "fts5-relational"

    if eff_rig == "ollama":
        omodel = eff_model or DEFAULT_OLLAMA_MODEL
        try:
            ord_units = [u for u in units if int(u["compartment_rk"]) == 0]
            loc_only_units = [u for u in units if int(u["compartment_rk"]) == 1]
            if ord_units:
                ord_vecs = embed_ollama(
                    [_embed_text_for_unit(u) for u in ord_units],
                    ollama_url=eff_ollama_url,
                    model=omodel,
                    num_ctx=DEFAULT_OLLAMA_NUM_CTX,
                )
                for u, v in zip(ord_units, ord_vecs):
                    vectors_ordinary[u["cluster_id"]] = v
                    vectors_local[u["cluster_id"]] = v
            if loc_only_units:
                loc_vecs = embed_ollama(
                    [_embed_text_for_unit(u) for u in loc_only_units],
                    ollama_url=eff_ollama_url,
                    model=omodel,
                    num_ctx=DEFAULT_OLLAMA_NUM_CTX,
                )
                for u, v in zip(loc_only_units, loc_vecs):
                    vectors_local[u["cluster_id"]] = v
            actual_provider = "ollama"
            actual_model = omodel
        except NovaRAGError as exc:
            if strict:
                raise
            fallback_used = True
            fallback_reason = f"{exc.code}: {exc}"
            vectors_ordinary.clear()
            vectors_local.clear()

    elif eff_rig == "byo_api":
        bprov = eff_provider if eff_provider in DEFAULT_BYO_MODELS else "gemini"
        bmodel = eff_model or DEFAULT_BYO_MODELS[bprov]
        try:
            # HARD CODE-LEVEL PRIVACY FENCE: ONLY ordinary (rk==0) records are passed!
            ord_records = [
                {
                    "cluster_id": u["cluster_id"],
                    "compartment": u["compartment"],
                    "compartment_rk": int(u["compartment_rk"]),
                    "text": _embed_text_for_unit(u),
                }
                for u in units
                if u.get("compartment") == "ordinary" and int(u.get("compartment_rk", 99)) == 0
            ]
            if ord_records:
                ord_vecs = embed_byo_api_records(
                    ord_records,
                    estate_root=estate_root,
                    provider=bprov,
                    model=bmodel,
                    api_key_env_var=eff_api_env,
                    endpoint_url=eff_endpoint,
                )
                for rec, v in zip(ord_records, ord_vecs):
                    vectors_ordinary[rec["cluster_id"]] = v
                    vectors_local[rec["cluster_id"]] = v
            # local_only crystals are NEVER sent over the wire — retrieved strictly on-device via instant!
            actual_provider = f"byo_api:{bprov}"
            actual_model = bmodel
        except PrivacyFenceError:
            raise
        except NovaRAGError as exc:
            if strict:
                raise
            fallback_used = True
            fallback_reason = f"{exc.code}: {exc}"
            vectors_ordinary.clear()
            vectors_local.clear()

    prev_state = read_json_optional(nderived / "novarag_state.json") or {}
    next_gen = int(prev_state.get("generation") or 0) + 1
    ord_path = nderived / f"novarag_ordinary.g{next_gen:04d}.sqlite3"
    loc_path = nderived / f"novarag_local.g{next_gen:04d}.sqlite3"

    extra_meta = {
        "rig": eff_rig,
        "num_ctx": str(DEFAULT_OLLAMA_NUM_CTX),
        "privacy_fence": "local_only->instant_local_only",
    }
    ord_info = _build_single_shard(
        ord_path,
        shard_kind="ordinary",
        max_rk=0,
        units=units,
        edges=edges,
        vectors_by_cid=vectors_ordinary,
        provider=actual_provider,
        model=actual_model,
        generation=next_gen,
        extra_meta=extra_meta,
    )
    loc_info = _build_single_shard(
        loc_path,
        shard_kind="local",
        max_rk=1,
        units=units,
        edges=edges,
        vectors_by_cid=vectors_local,
        provider=actual_provider,
        model=actual_model,
        generation=next_gen,
        extra_meta=extra_meta,
    )

    state_payload = {
        "schema": STATE_SCHEMA,
        "engine_version": ENGINE_VERSION,
        "estate_root": estate_root.as_posix(),
        "generation": next_gen,
        "updated_at": utc_now(),
        "active_rig": eff_rig,
        "provider": actual_provider,
        "model": actual_model,
        "num_ctx": DEFAULT_OLLAMA_NUM_CTX,
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason,
        "shards": {
            "ordinary": ord_info,
            "local": loc_info,
        },
    }
    atomic_write_json(nderived / "novarag_state.json", state_payload)
    pruned = _prune_old_generations(nderived, {ord_path, loc_path}, next_gen)

    # Update estate/memory-rig.json truth (derived_index_path, last_verified_at, key_source, status)
    # without clobbering desired_gear / pending_install when active_rig == "instant"!
    try:
        rel_ord = ord_path.relative_to(estate_root).as_posix()
    except ValueError:
        rel_ord = ord_path.as_posix()
    rig_updated = dict(rig_cfg)
    rig_updated["derived_index_path"] = rel_ord
    if eff_rig == "byo_api":
        bprov_key = eff_provider if eff_provider in DEFAULT_BYO_MODELS else "gemini"
        _, raw_ksrc = resolve_byo_api_key(estate_root, bprov_key, eff_api_env)
        rig_updated["key_source"] = _map_key_source_enum(raw_ksrc)
    else:
        rig_updated["key_source"] = "none"
    if rig_override is None or rig_override == rig_cfg["active_rig"]:
        if fallback_used:
            rig_updated["status"] = "fallback_instant_local"
        else:
            preserve_pending = (
                rig_updated.get("active_rig") == "instant"
                and rig_updated.get("status") == "pending_install"
                and rig_updated.get("desired_gear") not in (None, "", "instant")
            )
            if not preserve_pending:
                rig_updated["status"] = "active"
            rig_updated["last_verified_at"] = utc_now()
    save_memory_rig(estate_root, rig_updated)

    return {
        "schema": "nova-novarag-sync/v1",
        "ok": True,
        "generation": next_gen,
        "active_rig": eff_rig,
        "provider": actual_provider,
        "model": actual_model,
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason or None,
        "shards": state_payload["shards"],
        "pruned_generations": pruned,
        "compile": compile_receipt,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


# ---------------------------------------------------------------------------
# Read-Only Query Engine (`dock`, `browse`, `drill`, `slice`, `status`)
# ---------------------------------------------------------------------------

def open_shard_ro(db_path: Path) -> sqlite3.Connection:
    uri = f"{db_path.resolve().as_uri()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, timeout=5.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA busy_timeout=5000")
    return conn


def resolve_active_shard(estate_root: Path, audience: str = "off_prem") -> tuple[Path, str, dict[str, Any]]:
    aud = str(audience or "off_prem").strip().lower()
    if aud not in VALID_AUDIENCES:
        raise NovaRAGError(f"Invalid audience: {audience!r}", code="INVALID_AUDIENCE")
    shard_kind = "ordinary" if aud in ("off_prem", "clean_room") else "local"
    state_p = novarag_derived_dir(estate_root) / "novarag_state.json"
    state = read_json_optional(state_p)
    if not state:
        raise NovaRAGError(f"NovaRAG state missing at {state_p}; run sync first", code="INDEX_NOT_FOUND")
    sinfo = (state.get("shards") or {}).get(shard_kind) or {}
    db_str = sinfo.get("db_path")
    if not db_str or not Path(db_str).is_file():
        raise NovaRAGError(f"Active '{shard_kind}' shard missing on disk", code="INDEX_NOT_FOUND")
    return Path(db_str), shard_kind, state


def tokenize_query(text: str) -> tuple[list[str], set[str]]:
    raw_tokens = TOKEN_RE.findall(text or "")
    high_spec = {m.group(0).lower() for m in HIGH_SPEC_RE.finditer(text or "")}
    terms: list[str] = []
    seen: set[str] = set()
    for tok in raw_tokens:
        low = tok.lower().strip("._-")
        if len(low) < 2 or low in STOPWORDS:
            continue
        if low not in seen:
            seen.add(low)
            terms.append(low)
        if len(terms) >= 16:
            break
    return terms, high_spec


def _fetch_clusters(conn: sqlite3.Connection, cids: list[str]) -> dict[str, dict[str, Any]]:
    if not cids:
        return {}
    ph = ",".join("?" for _ in cids)
    sql = f"""
        SELECT c.cluster_id, c.source_key, c.compartment, c.compartment_rk, c.title,
               c.sigil_stack, c.semantic_shard, c.rag_echo_shard, c.echo_vector_field,
               c.latent_function, c.formatted_payload,
               cm.tier, cm.plane, cm.producer, cm.domain_path, cm.parent_doorway_id,
               cm.status, cm.salience_class, cm.epistemic_role, cm.stub_policy,
               cm.status_badge, cm.native_locator, cm.invoke_handle
        FROM clusters c
        JOIN crystal_meta cm ON cm.cluster_id = c.cluster_id
        WHERE c.cluster_id IN ({ph})
    """
    return {r["cluster_id"]: dict(r) for r in conn.execute(sql, cids)}


def _dock_instant_fts(
    conn: sqlite3.Connection,
    query: str,
    *,
    plane_filter: str | None = None,
    limit: int = 6,
    strict_overlap: bool = False,
) -> list[dict[str, Any]]:
    terms, high_spec = tokenize_query(query)
    if not terms:
        return []
    fts_parts = [f'"{t}"*' if len(t) >= 4 else f'"{t}"' for t in terms]
    fts_expr = " OR ".join(fts_parts)
    where_plane = " AND cm.plane = ?" if plane_filter and plane_filter != "all" else ""
    params: list[Any] = [fts_expr]
    if where_plane:
        params.append(plane_filter)
    params.append(max(24, limit * 4))

    bm25_expr = "bm25(clusters_fts, 0.0, 0.0, 0.0, 3.0, 2.0, 2.5, 1.5, 2.0, 1.0, 0.8)"
    try:
        rows = conn.execute(
            f"SELECT c.cluster_id, c.source_key, c.compartment, c.compartment_rk, c.title, "
            f"       c.sigil_stack, c.semantic_shard, c.rag_echo_shard, c.echo_vector_field, "
            f"       c.latent_function, c.formatted_payload, "
            f"       cm.tier, cm.plane, cm.producer, cm.domain_path, cm.parent_doorway_id, "
            f"       cm.status, cm.salience_class, cm.epistemic_role, cm.stub_policy, "
            f"       cm.status_badge, cm.native_locator, cm.invoke_handle, "
            f"       {bm25_expr} AS bm25_raw "
            f"FROM clusters_fts "
            f"JOIN clusters c ON c.cluster_id = clusters_fts.cluster_id "
            f"JOIN crystal_meta cm ON cm.cluster_id = c.cluster_id "
            f"WHERE clusters_fts MATCH ? AND cm.status IN ('active', 'evergreen'){where_plane} "
            f"ORDER BY bm25_raw ASC LIMIT ?",
            params,
        ).fetchall()
    except sqlite3.OperationalError:
        return []

    sqrt_n = math.sqrt(max(1, len(terms)))
    direct_hits: list[dict[str, Any]] = []
    seen_cids: set[str] = set()
    for r in rows:
        rec = dict(r)
        blob = " ".join(
            str(rec.get(k) or "")
            for k in ("title", "semantic_shard", "rag_echo_shard", "echo_vector_field", "latent_function", "formatted_payload", "invoke_handle")
        ).lower()
        matched = [t for t in terms if (t in blob)]
        if strict_overlap and len(terms) >= 2 and len(matched) < 2 and not any(t in high_spec for t in matched):
            continue
        b_norm = (-float(rec["bm25_raw"])) / sqrt_n
        score = round(b_norm * (1.0 + 0.15 * len(matched)), 4)
        rec["score"] = score
        rec["bm25_norm"] = round(b_norm, 4)
        rec["via"] = "instant:fts5"
        rec["excerpt"] = (rec.get("semantic_shard") or "")[:220]
        direct_hits.append(rec)
        seen_cids.add(rec["cluster_id"])

    direct_hits.sort(key=lambda h: (-float(h["score"]), h["cluster_id"]))

    # 1-hop Typed Relational Mesh expansion (`contradicts`/`reframes`/`supports`/`applies_to`)
    hop_hits: list[dict[str, Any]] = []
    seed_ids = [h["cluster_id"] for h in direct_hits[:4]]
    if seed_ids:
        ph = ",".join("?" for _ in seed_ids)
        erows = conn.execute(
            f"SELECT from_cluster_id, to_cluster_id, rel_type, weight FROM edges "
            f"WHERE (from_cluster_id IN ({ph}) OR to_cluster_id IN ({ph})) "
            f"AND rel_type IN ('contradicts', 'reframes', 'supports', 'applies_to') "
            f"ORDER BY weight DESC LIMIT 16",
            [*seed_ids, *seed_ids],
        ).fetchall()
        peer_entries: list[tuple[str, str, float]] = []
        for er in erows:
            for peer in (er["from_cluster_id"], er["to_cluster_id"]):
                if peer and peer not in seen_cids:
                    peer_entries.append((peer, str(er["rel_type"]), float(er["weight"])))
                    seen_cids.add(peer)
        if peer_entries:
            precs = _fetch_clusters(conn, [p[0] for p in peer_entries])
            base_score = float(direct_hits[0]["score"]) * 0.72 if direct_hits else 1.0
            for pid, rel, weight in peer_entries:
                prec = precs.get(pid)
                if not prec:
                    continue
                if plane_filter and plane_filter != "all" and prec["plane"] != plane_filter:
                    continue
                prec["score"] = round(base_score * min(1.0, weight), 4)
                prec["via"] = f"edge:{rel}"
                prec["edge_rel"] = rel
                if rel in ("contradicts", "reframes"):
                    prec["slot_role"] = "contrary"
                prec["excerpt"] = (prec.get("semantic_shard") or "")[:220]
                hop_hits.append(prec)

    combined = direct_hits[: max(1, limit - min(2, len(hop_hits)))] + hop_hits[:2]
    if len(combined) < limit:
        extras = [h for h in direct_hits if h["cluster_id"] not in {x["cluster_id"] for x in combined}]
        combined.extend(extras[: limit - len(combined)])
    return combined[:limit]


def _dock_vector_csls(
    conn: sqlite3.Connection,
    q_vec: list[float],
    *,
    plane_filter: str | None = None,
    limit: int = 6,
    force_pure_python: bool = False,
) -> list[dict[str, Any]]:
    target_planes = (plane_filter,) if (plane_filter and plane_filter != "all") else PLANES
    ph = ",".join("?" for _ in target_planes)
    rows = conn.execute(
        f"SELECT plane, dim, dtype, row_count, cluster_ids_json, hubness_blob, matrix_blob, baseline_json "
        f"FROM plane_matrices WHERE face = 'composite' AND plane IN ({ph})",
        list(target_planes),
    ).fetchall()
    if not rows:
        return []

    hits: list[dict[str, Any]] = []
    for row in rows:
        pl = row["plane"]
        dim = int(row["dim"])
        rcount = int(row["row_count"])
        if rcount == 0 or dim != len(q_vec):
            continue
        cids = json.loads(row["cluster_ids_json"])
        base = json.loads(row["baseline_json"])
        tau_cos = float(base.get("tau_cos", 0.34))
        tau_csls = float(base.get("tau_csls", 0.24))
        tau_z = float(base.get("tau_z", 2.1))
        sigma_min = float(base.get("sigma_min", 0.035))

        cos_l, csls_l, z_l = score_plane_matrix(
            q_vec,
            dim,
            rcount,
            row["dtype"],
            row["hubness_blob"],
            row["matrix_blob"],
            sigma_min=sigma_min,
            force_pure_python=force_pure_python,
        )
        order = sorted(range(rcount), key=lambda i: (-z_l[i], -csls_l[i], cids[i]))[: max(limit * 2, 12)]
        recs = _fetch_clusters(conn, [cids[i] for i in order])
        for idx in order:
            cid = cids[idx]
            rec = recs.get(cid)
            if not rec:
                continue
            sc, scsls, sz = cos_l[idx], csls_l[idx], z_l[idx]
            if rcount >= 4:
                cleared = (sc >= tau_cos) and (scsls >= tau_csls) and (sz >= tau_z)
            else:
                cleared = (sc >= max(tau_cos, 0.42)) and (scsls >= tau_csls)
            if not cleared:
                continue
            rec["raw_cosine"] = round(sc, 6)
            rec["csls_p"] = round(scsls, 6)
            rec["z_p"] = round(sz, 4)
            rec["score"] = round(sz if rcount >= 4 else (scsls * 5.0), 4)
            rec["via"] = "vector:csls"
            rec["excerpt"] = (rec.get("semantic_shard") or "")[:220]
            hits.append(rec)

    hits.sort(key=lambda h: (-float(h["score"]), -float(h.get("csls_p", 0.0)), h["cluster_id"]))
    return hits[:limit]


def _norm_provider_for_rig(rig: str, raw_provider: Any) -> str:
    p = str(raw_provider or "").strip().lower()
    if p.startswith("byo_api:"):
        p = p.split(":", 1)[1]
    if rig == "ollama":
        return p or "ollama"
    if rig == "byo_api":
        return p if p in DEFAULT_BYO_MODELS else ""
    return "instant"


def dock_query(
    estate_root: Path,
    query: str,
    *,
    audience: str = "off_prem",
    plane: str = "all",
    limit: int = 6,
    mode: str = "auto",
    ollama_url_override: str | None = None,
    endpoint_override: str | None = None,
    strict_overlap: bool = False,
    force_pure_python: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    aud = str(audience or "off_prem").strip().lower()
    if aud not in VALID_AUDIENCES:
        raise NovaRAGError(f"Unsupported audience: {audience!r}", code="INVALID_AUDIENCE")
    if aud == "clean_room":
        return {
            "schema": "nova-novarag-dock/v1",
            "ok": True,
            "query": query,
            "audience": aud,
            "shard": "none",
            "effective_rig": "instant",
            "retrieval_mode": "clean_room_silent",
            "rig_resync_pending": False,
            "query_privacy_fenced": False,
            "query_privacy_fence_reason": None,
            "fallback_used": False,
            "hits": [],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    shard_path, shard_kind, state = resolve_active_shard(estate_root, aud)
    # VR-F01: estate/memory-rig.json is strictly authoritative over stale novarag_state.json!
    rig_cfg = load_memory_rig(estate_root)
    eff_rig = str(rig_cfg["active_rig"]).lower()
    if eff_rig == "gear2":
        eff_rig = "instant"
    state_rig = str(state.get("active_rig") or "instant").lower()
    if state_rig == "gear2":
        state_rig = "instant"
    rig_prov = _norm_provider_for_rig(eff_rig, rig_cfg.get("provider"))
    state_prov = _norm_provider_for_rig(state_rig, state.get("provider"))
    rig_model = str(rig_cfg.get("model") or "").strip()
    state_model = str(state.get("model") or "").strip()

    conn = open_shard_ro(shard_path)
    try:
        has_matrices = conn.execute("SELECT COUNT(*) FROM plane_matrices").fetchone()[0] > 0
        vec_hits: list[dict[str, Any]] = []
        fallback_used = False
        fallback_reason = ""
        query_privacy_fenced = False
        query_privacy_fence_reason = ""
        rig_resync_pending = False
        effective_rig = eff_rig
        retrieval_mode = "instant"

        if eff_rig == "instant":
            # Strictly on-device when memory-rig.json is set to instant (0 outbound calls!)
            effective_rig = "instant"
            retrieval_mode = "instant"
        elif mode != "lexical" and eff_rig in ("ollama", "byo_api"):
            shard_matches_rig = (
                has_matrices
                and state_rig == eff_rig
                and state_prov == rig_prov
                and state_model == rig_model
                and not bool(state.get("fallback_used"))
            )
            if not shard_matches_rig:
                rig_resync_pending = True
                effective_rig = "instant"
                retrieval_mode = "instant_pending_resync"
            else:
                try:
                    if eff_rig == "ollama":
                        ourl = ollama_url_override or os.environ.get("NOVA_NOVARAG_OLLAMA_URL") or rig_cfg.get("ollama_url") or DEFAULT_OLLAMA_URL
                        omodel = rig_model or DEFAULT_OLLAMA_MODEL
                        q_text = f"Instruct: {QUERY_INSTRUCT}\nQuery: {query}"
                        q_vecs = embed_ollama([q_text], ollama_url=ourl, model=omodel, num_ctx=DEFAULT_OLLAMA_NUM_CTX, timeout_s=5.0)
                        vec_hits = _dock_vector_csls(conn, q_vecs[0], plane_filter=plane, limit=limit, force_pure_python=force_pure_python)
                        retrieval_mode = "ollama:csls"
                    elif eff_rig == "byo_api":
                        # HARD QUERY-SIDE PRIVACY FENCE (TF-F01): NEVER transmit local-audience or
                        # secret/PII/Dunbar-flagged queries to cloud BYO embedding APIs!
                        if aud == "local":
                            query_privacy_fenced = True
                            query_privacy_fence_reason = "local_audience_on_device_only"
                            effective_rig = "instant"
                            retrieval_mode = "instant_local_privacy_fence"
                        else:
                            dunbar_names = _load_dunbar_names_readonly(estate_root)
                            q_rk, q_reasons = classify_and_screen_text(query, {}, floor_rank=0, dunbar_names=dunbar_names)
                            if q_rk >= 1:
                                query_privacy_fenced = True
                                query_privacy_fence_reason = ",".join(q_reasons) or "sensitive_query"
                                effective_rig = "instant"
                                retrieval_mode = "instant_local_privacy_fence"
                            else:
                                bprov = rig_prov if rig_prov in DEFAULT_BYO_MODELS else "gemini"
                                bmodel = rig_model or DEFAULT_BYO_MODELS[bprov]
                                ep = endpoint_override or rig_cfg.get("endpoint_url")
                                q_vecs = embed_byo_api_records(
                                    [{"compartment": "ordinary", "compartment_rk": 0, "text": query}],
                                    estate_root=estate_root,
                                    provider=bprov,
                                    model=bmodel,
                                    api_key_env_var=rig_cfg.get("api_key_env_var"),
                                    endpoint_url=ep,
                                    timeout_s=10.0,
                                )
                                vec_hits = _dock_vector_csls(conn, q_vecs[0], plane_filter=plane, limit=limit, force_pure_python=force_pure_python)
                                retrieval_mode = f"byo_api:{bprov}:csls"
                except NovaRAGError as exc:
                    fallback_used = True
                    fallback_reason = f"{exc.code}: {exc}"
                    effective_rig = "instant"
                    retrieval_mode = "instant_fallback"

        inst_hits = _dock_instant_fts(conn, query, plane_filter=plane, limit=limit, strict_overlap=strict_overlap)

        # Merge: vector hits lead when available, while BYO local_only & lexical/edge hits fuse seamlessly!
        merged: list[dict[str, Any]] = []
        seen: set[str] = set()
        for h in vec_hits:
            if aud == "off_prem" and int(h.get("compartment_rk", 0)) != 0:
                continue
            if h["cluster_id"] not in seen:
                merged.append(h)
                seen.add(h["cluster_id"])
        for h in inst_hits:
            if aud == "off_prem" and int(h.get("compartment_rk", 0)) != 0:
                continue
            if h["cluster_id"] not in seen:
                merged.append(h)
                seen.add(h["cluster_id"])
        # Preserve on-device local_only hits when audience == local in byo_api mode even if vector hits filled limit
        if aud == "local" and eff_rig == "byo_api":
            local_inst = [h for h in inst_hits if int(h.get("compartment_rk", 0)) == 1]
            if local_inst and not any(int(x.get("compartment_rk", 0)) == 1 for x in merged[:limit]):
                merged = merged[: max(1, limit - 1)] + [local_inst[0]]
        final_hits = merged[:limit]
    finally:
        conn.close()

    return {
        "schema": "nova-novarag-dock/v1",
        "ok": True,
        "query": query,
        "audience": aud,
        "plane": plane,
        "shard": shard_kind,
        "shard_path": shard_path.as_posix(),
        "effective_rig": effective_rig,
        "retrieval_mode": retrieval_mode,
        "rig_resync_pending": rig_resync_pending,
        "query_privacy_fenced": query_privacy_fenced,
        "query_privacy_fence_reason": query_privacy_fence_reason or None,
        "fallback_used": fallback_used,
        "fallback_reason": fallback_reason or None,
        "count": len(final_hits),
        "hits": final_hits,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def browse_shard(
    estate_root: Path,
    *,
    plane: str | None = None,
    doorway_id: str | None = None,
    audience: str = "off_prem",
) -> dict[str, Any]:
    shard_path, shard_kind, _ = resolve_active_shard(estate_root, audience)
    conn = open_shard_ro(shard_path)
    try:
        if doorway_id:
            rows = conn.execute(
                "SELECT c.cluster_id, c.title, c.compartment, cm.plane, cm.tier, cm.producer, "
                "       cm.epistemic_role, cm.stub_policy, cm.invoke_handle, cm.native_locator "
                "FROM clusters c JOIN crystal_meta cm ON cm.cluster_id = c.cluster_id "
                "WHERE cm.parent_doorway_id = ? ORDER BY cm.plane, cm.tier, c.title",
                (doorway_id,),
            ).fetchall()
            level = "children"
        elif plane and plane != "all":
            rows = conn.execute(
                "SELECT c.cluster_id, c.title, c.compartment, cm.plane, cm.tier, cm.producer, "
                "       cm.epistemic_role, cm.stub_policy, cm.invoke_handle, cm.native_locator "
                "FROM clusters c JOIN crystal_meta cm ON cm.cluster_id = c.cluster_id "
                "WHERE cm.plane = ? ORDER BY cm.tier, c.title",
                (plane,),
            ).fetchall()
            level = f"plane:{plane}"
        else:
            rows = conn.execute(
                "SELECT c.cluster_id, c.title, c.compartment, cm.plane, cm.tier, cm.producer, "
                "       cm.epistemic_role, cm.stub_policy, cm.invoke_handle, cm.native_locator, "
                "       (SELECT COUNT(*) FROM crystal_meta ch WHERE ch.parent_doorway_id = c.cluster_id) AS child_count "
                "FROM clusters c JOIN crystal_meta cm ON cm.cluster_id = c.cluster_id "
                "WHERE cm.plane = 'P0' ORDER BY cm.tier, c.title"
            ).fetchall()
            level = "doorways"
        nodes = [dict(r) for r in rows]
    finally:
        conn.close()
    return {
        "schema": "nova-novarag-browse/v1",
        "ok": True,
        "shard": shard_kind,
        "level": level,
        "doorway_id": doorway_id,
        "plane": plane or "P0",
        "count": len(nodes),
        "nodes": nodes,
    }


def drill_cluster(estate_root: Path, cluster_id: str, *, audience: str = "off_prem") -> dict[str, Any]:
    shard_path, shard_kind, _ = resolve_active_shard(estate_root, audience)
    conn = open_shard_ro(shard_path)
    try:
        recs = _fetch_clusters(conn, [cluster_id])
        rec = recs.get(cluster_id)
        if not rec:
            raise NovaRAGError(f"Cluster not found in '{shard_kind}' shard: {cluster_id}", code="CLUSTER_NOT_FOUND")
        out_edges = [
            dict(r)
            for r in conn.execute(
                "SELECT to_cluster_id AS target, rel_type, weight, note FROM edges WHERE from_cluster_id = ?",
                (cluster_id,),
            ).fetchall()
        ]
        in_edges = [
            dict(r)
            for r in conn.execute(
                "SELECT from_cluster_id AS source, rel_type, weight, note FROM edges WHERE to_cluster_id = ?",
                (cluster_id,),
            ).fetchall()
        ]
    finally:
        conn.close()
    return {
        "schema": "nova-novarag-drill/v1",
        "ok": True,
        "shard": shard_kind,
        "cluster": rec,
        "outgoing_edges": out_edges,
        "incoming_edges": in_edges,
    }


def slice_ordinary_shard(
    estate_root: Path,
    *,
    topic: str,
    out_path: Path,
    limit: int = 40,
    plane: str = "all",
) -> dict[str, Any]:
    """Export a standalone portable ordinary-only SQLite slice (FK=0, max_rk=0, journal_mode=DELETE)."""
    t0 = time.perf_counter()
    # Strictly source ONLY from the ordinary shard!
    shard_path, _, state = resolve_active_shard(estate_root, audience="off_prem")
    conn = open_shard_ro(shard_path)
    try:
        seed_hits = _dock_instant_fts(conn, topic, plane_filter=plane, limit=limit, strict_overlap=False)
        selected_ids: list[str] = [h["cluster_id"] for h in seed_hits if int(h.get("compartment_rk", 0)) == 0]
        selected_set = set(selected_ids)

        # Include parent P0 doorways & 1-hop ordinary edges up to limit
        for h in list(seed_hits):
            pid = h.get("parent_doorway_id")
            if pid and pid not in selected_set and len(selected_ids) < limit:
                selected_ids.append(pid)
                selected_set.add(pid)
        if selected_ids and len(selected_ids) < limit:
            ph = ",".join("?" for _ in selected_ids)
            for er in conn.execute(
                f"SELECT from_cluster_id, to_cluster_id FROM edges WHERE from_cluster_id IN ({ph}) OR to_cluster_id IN ({ph})",
                [*selected_ids, *selected_ids],
            ):
                for cid in (er["from_cluster_id"], er["to_cluster_id"]):
                    if cid not in selected_set and len(selected_ids) < limit:
                        selected_ids.append(cid)
                        selected_set.add(cid)

        recs = _fetch_clusters(conn, selected_ids)
        ordinary_units = [r for r in recs.values() if int(r["compartment_rk"]) == 0]
        ord_ids = {u["cluster_id"] for u in ordinary_units}

        # Populate source fields from sources table
        src_map = {
            r["source_key"]: dict(r)
            for r in conn.execute("SELECT source_key, rel_path, abs_path, sha256 FROM sources")
        }
        for u in ordinary_units:
            sm = src_map.get(u["source_key"], {})
            u["rel_path"] = sm.get("rel_path", u.get("native_locator", ""))
            u["abs_path"] = sm.get("abs_path", u.get("native_locator", ""))
            u["source_fingerprint"] = sm.get("sha256")

        slice_edges: list[dict[str, Any]] = []
        if ord_ids:
            ph = ",".join("?" for _ in ord_ids)
            for er in conn.execute(
                f"SELECT from_cluster_id, to_cluster_id, rel_type, weight, note FROM edges "
                f"WHERE from_cluster_id IN ({ph}) AND to_cluster_id IN ({ph})",
                [*ord_ids, *ord_ids],
            ):
                slice_edges.append(dict(er))

        # Copy vectors if present in source shard
        vecs_by_cid: dict[str, list[float]] = {}
        if ord_ids:
            ph = ",".join("?" for _ in ord_ids)
            for vr in conn.execute(f"SELECT cluster_id, dim, dtype, vec_blob FROM vectors WHERE cluster_id IN ({ph})", list(ord_ids)):
                fmt = f"<{vr['dim']}e" if vr["dtype"] == "float16" else f"<{vr['dim']}f"
                vecs_by_cid[vr["cluster_id"]] = list(struct.unpack(fmt, vr["vec_blob"]))
    finally:
        conn.close()

    info = _build_single_shard(
        out_path.expanduser().resolve(strict=False),
        shard_kind="ordinary",
        max_rk=0,
        units=ordinary_units,
        edges=slice_edges,
        vectors_by_cid=vecs_by_cid,
        provider=str(state.get("provider") or "instant"),
        model=str(state.get("model") or "fts5-relational"),
        generation=int(state.get("generation") or 1),
        extra_meta={"slice_topic": topic, "sliced_from": shard_path.name},
    )
    return {
        "schema": "nova-novarag-slice/v1",
        "ok": True,
        "topic": topic,
        "out": info["db_path"],
        "cluster_count": info["cluster_count"],
        "edge_count": info["edge_count"],
        "vector_count": info["vector_count"],
        "foreign_key_errors": info["foreign_key_errors"],
        "max_compartment_rk": info["max_compartment_rk"],
        "journal_mode": info["journal_mode"],
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def status_estate(estate_root: Path, *, check_drift: bool = False) -> dict[str, Any]:
    rig_cfg = load_memory_rig(estate_root)
    nderived = novarag_derived_dir(estate_root)
    state = read_json_optional(nderived / "novarag_state.json")
    drift_files: list[str] = []
    if check_drift and state:
        last_iso = str(state.get("updated_at") or "")
        try:
            last_ts = dt.datetime.fromisoformat(last_iso.replace("Z", "+00:00")).timestamp()
        except ValueError:
            last_ts = 0.0
        check_dirs = [
            estate_root / "Our Wiki" / "Notes",
            novarag_home_dir(estate_root) / "crystals",
        ]
        for cdir in check_dirs:
            if not cdir.is_dir():
                continue
            for md in cdir.rglob("*.md"):
                try:
                    if md.stat().st_mtime > last_ts + 0.5:
                        drift_files.append(md.relative_to(estate_root).as_posix())
                except OSError:
                    continue

    return {
        "schema": "nova-novarag-status/v1",
        "ok": True,
        "estate_root": estate_root.as_posix(),
        "initialized": state is not None,
        "memory_rig": rig_cfg,
        "state": state,
        "drift_checked": check_drift,
        "drifted_count": len(drift_files),
        "drifted_files": sorted(drift_files)[:30],
    }


# ---------------------------------------------------------------------------
# Passive Cross-OS Hardware Recon (`nova-recon/v1`, <250ms target, Zero Leaks!)
# ---------------------------------------------------------------------------

def _probe_ram_gb() -> tuple[float, float]:
    system = platform.system()
    if system == "Windows":
        class MEMORYSTATUSEX(ctypes.Structure):
            _fields_ = [
                ("dwLength", ctypes.c_ulong),
                ("dwMemoryLoad", ctypes.c_ulong),
                ("ullTotalPhys", ctypes.c_ulonglong),
                ("ullAvailPhys", ctypes.c_ulonglong),
                ("ullTotalPageFile", ctypes.c_ulonglong),
                ("ullAvailPageFile", ctypes.c_ulonglong),
                ("ullTotalVirtual", ctypes.c_ulonglong),
                ("ullAvailVirtual", ctypes.c_ulonglong),
                ("ullAvailExtendedVirtual", ctypes.c_ulonglong),
            ]
        try:
            st = MEMORYSTATUSEX()
            st.dwLength = ctypes.sizeof(MEMORYSTATUSEX)
            if ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(st)):
                return round(st.ullTotalPhys / (1024**3), 2), round(st.ullAvailPhys / (1024**3), 2)
        except Exception:
            return 0.0, 0.0
    elif system == "Darwin":
        try:
            proc = subprocess.run(["sysctl", "-n", "hw.memsize"], capture_output=True, text=True, timeout=1.0)
            if proc.returncode == 0 and proc.stdout.strip().isdigit():
                tot = int(proc.stdout.strip()) / (1024**3)
                return round(tot, 2), round(tot * 0.5, 2)
        except (OSError, subprocess.SubprocessError):
            return 0.0, 0.0
    else:
        meminfo = Path("/proc/meminfo")
        if meminfo.is_file():
            tot_kb = avail_kb = 0
            for ln in meminfo.read_text(encoding="utf-8", errors="replace").splitlines():
                if ln.startswith("MemTotal:"):
                    tot_kb = int(ln.split()[1])
                elif ln.startswith("MemAvailable:"):
                    avail_kb = int(ln.split()[1])
            return round(tot_kb / (1024**2), 2), round(avail_kb / (1024**2), 2)
    return 0.0, 0.0


def _probe_gpu_nvml(system: str) -> dict[str, Any] | None:
    """Fast (~15ms) zero-subprocess NVML GPU probe via pure-stdlib ctypes (Windows & Linux)."""
    lib_candidates: list[str] = []
    if system == "Windows":
        lib_candidates.append("nvml.dll")
        pf = os.environ.get("ProgramFiles", "")
        if pf:
            nvsmi_dll = Path(pf) / "NVIDIA Corporation" / "NVSMI" / "nvml.dll"
            if nvsmi_dll.is_file():
                lib_candidates.append(str(nvsmi_dll))
    elif system == "Linux":
        lib_candidates.extend(["libnvidia-ml.so.1", "libnvidia-ml.so"])
    else:
        return None

    nv = None
    for cand in lib_candidates:
        try:
            nv = ctypes.CDLL(cand)
            break
        except OSError:
            continue
    if nv is None:
        return None

    class _NvmlMemory(ctypes.Structure):
        _fields_ = [
            ("total", ctypes.c_ulonglong),
            ("free", ctypes.c_ulonglong),
            ("used", ctypes.c_ulonglong),
        ]

    initialized = False
    try:
        nv.nvmlInit_v2.argtypes = []
        nv.nvmlInit_v2.restype = ctypes.c_int
        nv.nvmlShutdown.argtypes = []
        nv.nvmlShutdown.restype = ctypes.c_int
        nv.nvmlDeviceGetCount_v2.argtypes = [ctypes.POINTER(ctypes.c_uint)]
        nv.nvmlDeviceGetCount_v2.restype = ctypes.c_int
        nv.nvmlDeviceGetHandleByIndex_v2.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
        nv.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int
        nv.nvmlDeviceGetName.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
        nv.nvmlDeviceGetName.restype = ctypes.c_int
        nv.nvmlDeviceGetMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_NvmlMemory)]
        nv.nvmlDeviceGetMemoryInfo.restype = ctypes.c_int

        if nv.nvmlInit_v2() != 0:
            return None
        initialized = True
        cnt = ctypes.c_uint(0)
        if nv.nvmlDeviceGetCount_v2(ctypes.byref(cnt)) != 0 or cnt.value == 0:
            return None

        best: dict[str, Any] | None = None
        for idx in range(min(int(cnt.value), 16)):
            handle = ctypes.c_void_p()
            if nv.nvmlDeviceGetHandleByIndex_v2(idx, ctypes.byref(handle)) != 0:
                continue
            buf = ctypes.create_string_buffer(128)
            if nv.nvmlDeviceGetName(handle, buf, 128) != 0:
                continue
            mem = _NvmlMemory()
            if nv.nvmlDeviceGetMemoryInfo(handle, ctypes.byref(mem)) != 0:
                continue
            tot_gb = round(mem.total / (1024**3), 2)
            free_gb = round(mem.free / (1024**3), 2)
            if best is None or tot_gb > best["vram_total_gb"]:
                best = {
                    "detected": True,
                    "vendor": "nvidia",
                    "name": buf.value.decode("utf-8", errors="replace").strip(),
                    "vram_total_gb": tot_gb,
                    "vram_free_gb": free_gb,
                    "capable": tot_gb >= 4.0,
                }
        return best
    except Exception:
        return None
    finally:
        if initialized:
            try:
                nv.nvmlShutdown()
            except Exception:
                pass


def _probe_gpu(system: str, apple_silicon: bool, ram_gb: float) -> dict[str, Any]:
    if apple_silicon:
        return {
            "detected": True,
            "vendor": "apple",
            "name": "Apple Silicon (Metal Unified Memory)",
            "vram_total_gb": ram_gb,
            "vram_free_gb": round(ram_gb * 0.5, 2),
            "capable": ram_gb >= 16.0,
        }
    nvml_gpu = _probe_gpu_nvml(system)
    if nvml_gpu is not None:
        return nvml_gpu
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return {"detected": False, "vendor": None, "name": None, "vram_total_gb": 0.0, "vram_free_gb": 0.0, "capable": False}
    try:
        proc = subprocess.run(
            [nvsmi, "--query-gpu=name,memory.total,memory.free", "--format=csv,noheader,nounits"],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=1.5,
            creationflags=_CREATE_NO_WINDOW if system == "Windows" else 0,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            best = None
            for ln in proc.stdout.strip().splitlines():
                parts = [p.strip() for p in ln.split(",")]
                if len(parts) >= 3 and parts[1].isdigit() and parts[2].isdigit():
                    tot_gb = round(int(parts[1]) / 1024.0, 2)
                    free_gb = round(int(parts[2]) / 1024.0, 2)
                    if best is None or tot_gb > best["vram_total_gb"]:
                        best = {
                            "detected": True,
                            "vendor": "nvidia",
                            "name": parts[0],
                            "vram_total_gb": tot_gb,
                            "vram_free_gb": free_gb,
                            "capable": tot_gb >= 4.0,
                        }
            if best:
                return best
    except (OSError, subprocess.SubprocessError):
        pass
    return {"detected": False, "vendor": None, "name": None, "vram_total_gb": 0.0, "vram_free_gb": 0.0, "capable": False}


def _find_ollama_binary() -> bool:
    if shutil.which("ollama"):
        return True
    system = platform.system()
    cands: list[Path] = []
    if system == "Windows":
        la = os.environ.get("LOCALAPPDATA", "")
        if la:
            cands.append(Path(la) / "Programs" / "Ollama" / "ollama.exe")
    elif system == "Darwin":
        cands.extend([Path("/Applications/Ollama.app/Contents/Resources/ollama"), Path("/usr/local/bin/ollama"), Path("/opt/homebrew/bin/ollama")])
    else:
        cands.extend([Path("/usr/local/bin/ollama"), Path("/usr/bin/ollama")])
    return any(c.is_file() for c in cands)


def _probe_ollama_4state(ollama_url: str, target_model: str = DEFAULT_OLLAMA_MODEL) -> dict[str, Any]:
    """160ms loopback-only raw-socket probe (proxy-immune): ready|running_no_model|installed_stopped|absent."""
    t0 = time.perf_counter()
    try:
        status, data = loopback_http_json(ollama_url, "GET", "/api/tags", timeout_s=0.16)
        if status == 200 and isinstance(data, dict):
            models = [
                str(m.get("name") or m.get("model") or "").strip()
                for m in (data.get("models") or [])
                if isinstance(m, dict) and (m.get("name") or m.get("model"))
            ]
            has_model = any(model_name_matches(target_model, m) for m in models)
            return {
                "state": "ready" if has_model else "running_no_model",
                "reachable": True,
                "url": ollama_url,
                "target_model": target_model,
                "has_target_model": has_model,
                "installed_models": models[:25],
                "probe_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
    except NovaRAGError:
        pass
    binary_present = _find_ollama_binary()
    return {
        "state": "installed_stopped" if binary_present else "absent",
        "reachable": False,
        "url": ollama_url,
        "target_model": target_model,
        "has_target_model": False,
        "installed_models": [],
        "probe_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def _probe_disk_free_gb(estate_root: Path) -> float:
    cur = estate_root
    while not cur.exists() and cur.parent != cur:
        cur = cur.parent
    try:
        usage = shutil.disk_usage(cur)
        return round(usage.free / (1024**3), 2)
    except OSError:
        return 0.0


def _probe_python_health(system: str) -> dict[str, Any]:
    ver = f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro}"
    win_stub = system == "Windows" and ("windowsapps" in sys.executable.lower())
    xcode_clt_ok: bool | None = None
    if system == "Darwin":
        try:
            p = subprocess.run(["xcode-select", "-p"], capture_output=True, text=True, timeout=0.5)
            xcode_clt_ok = p.returncode == 0
        except (OSError, subprocess.SubprocessError):
            xcode_clt_ok = False
    return {
        "version": ver,
        "supported_310_plus": sys.version_info >= (3, 10),
        "numpy_available": _numpy_available(),
        "windows_store_stub": win_stub,
        "macos_xcode_clt_ok": xcode_clt_ok,
    }


def recommend_memory_rig(
    *,
    ram_gb: float,
    disk_free_gb: float,
    gpu: dict[str, Any],
    apple_silicon: bool,
    ollama: dict[str, Any],
    api_keys_present: dict[str, bool],
) -> dict[str, Any]:
    """Deterministic hardware-aware Memory Rig recommendation (DESIGN-HANDOFF §5 Matrix)."""
    ostate = str(ollama.get("state") or "absent")
    capable_silicon = (
        ram_gb >= 16.0
        and disk_free_gb >= 3.0
        and (apple_silicon or bool(gpu.get("capable")))
    )
    has_gemini = bool(api_keys_present.get("GEMINI_API_KEY") or api_keys_present.get("GOOGLE_API_KEY") or api_keys_present.get("local_secret_gemini"))
    has_openai = bool(api_keys_present.get("OPENAI_API_KEY") or api_keys_present.get("local_secret_openai"))
    any_api_key = has_gemini or has_openai

    if ostate == "ready" and ram_gb >= 8.0:
        return {
            "rig": "ollama",
            "display_name": "Private Local Semantic",
            "profile_id": "ollama_ready",
            "rationale": (
                "Ollama is already running locally with qwen3-embedding:0.6b ready—zero download, "
                "100% private on-device semantic recall (~875 MB footprint at num_ctx=2048), "
                "with Instant Local always backing it up."
            ),
            "alternatives": ["instant", "byo_api"],
        }
    if capable_silicon and ostate in ("running_no_model", "installed_stopped"):
        return {
            "rig": "ollama",
            "display_name": "Private Local Semantic",
            "profile_id": "capable_silicon_ollama_installed",
            "rationale": (
                f"Your machine ({ram_gb:.0f} GB RAM, {gpu.get('name') or 'capable silicon'}) has plenty of headroom "
                "and Ollama is already installed. One 639 MB pull of qwen3-embedding:0.6b (~875 MB active at num_ctx=2048) "
                "unlocks 100% private local semantic recall while Instant Local stays active immediately."
            ),
            "alternatives": ["instant", "byo_api"],
        }
    if capable_silicon and ostate == "absent":
        return {
            "rig": "ollama",
            "display_name": "Private Local Semantic",
            "profile_id": "capable_silicon_no_ollama",
            "rationale": (
                f"Your machine ({ram_gb:.0f} GB RAM, {gpu.get('name') or 'capable silicon'}) is built for 100% private "
                "local semantic recall with Ollama (639 MB pull, ~875 MB active), though Ollama isn't installed yet. "
                "Instant Local is already live right now—we can install Ollama together or flip it on anytime later."
            ),
            "alternatives": ["instant", "byo_api"],
        }
    if any_api_key:
        prov_label = "OpenAI" if has_openai and not has_gemini else ("Gemini" if has_gemini else "OpenAI")
        measured_note = (
            "Measured with Instant Local FTS5 hybrid (`text-embedding-3-small`), it reaches strong overall recall "
            "and triples conceptual drift reach at 0 MB local RAM (~250 ms/query); Private Local Semantic via Ollama "
            "remains strongest offline on unseen zero-overlap leaps."
            if prov_label == "OpenAI"
            else "Supported wire provider at 0 MB local RAM (empirical parity score unmeasured pending funded bench; "
            "Private Local Semantic via Ollama remains strongest offline on unseen zero-overlap leaps)."
        )
        return {
            "rig": "byo_api",
            "display_name": "Cloud-Assisted Semantic",
            "profile_id": "thin_with_api_key",
            "suggested_provider": "gemini" if has_gemini else "openai",
            "rationale": (
                f"Keeps this machine light (0 MB local model RAM/download) using your existing {prov_label} API key "
                f"only on explicit opt-in, while enforcing a hard on-device fence so local_only notes never leave your machine. "
                f"{measured_note} Instant Local is also live offline with zero API calls."
            ),
            "alternatives": ["instant", "ollama"],
        }
    return {
        "rig": "instant",
        "display_name": "Instant Local",
        "profile_id": "instant_bedrock",
        "rationale": (
            "Zero downloads, zero API keys, <1 s sync, and 100% offline SQLite FTS5 + typed Relational Mesh recall—"
            "runs anywhere Python 3 runs, and you can switch to Ollama or a cloud API key losslessly anytime."
        ),
        "alternatives": ["ollama", "byo_api"],
    }


def _detect_superseded_embedding_model(estate_root: Path, rig_cfg: dict[str, Any]) -> dict[str, Any]:
    state = read_json_optional(novarag_derived_dir(estate_root) / "novarag_state.json") or {}
    candidates = [
        (str(rig_cfg.get("provider") or ""), str(rig_cfg.get("model") or "")),
        (str(state.get("provider") or ""), str(state.get("model") or "")),
    ]
    for prov, model in candidates:
        low = model.strip().lower()
        base_name = low.split(":", 1)[0]
        if low in SUPERSEDED_EMBEDDING_MODELS or base_name in SUPERSEDED_EMBEDDING_MODELS:
            rec_model = (
                DEFAULT_BYO_MODELS["openai"]
                if "openai" in prov.lower() or base_name.startswith("text-embedding-")
                else (
                    DEFAULT_BYO_MODELS["gemini"]
                    if "gemini" in prov.lower() or base_name in ("embedding-001", "text-embedding-004")
                    else DEFAULT_OLLAMA_MODEL
                )
            )
            return {
                "detected": True,
                "current_model": model,
                "recommended_model": rec_model,
                "re_index_lossless": True,
            }
    return {"detected": False, "current_model": str(rig_cfg.get("model") or ""), "recommended_model": None, "re_index_lossless": True}


def run_recon(estate_root: Path, *, ollama_url_override: str | None = None) -> dict[str, Any]:
    """Passive, read-only cross-OS hardware & memory-rig probe (never reads secret values!)."""
    t0 = time.perf_counter()
    system = platform.system()
    arch = platform.machine()
    apple_silicon = system == "Darwin" and arch.lower() in ("arm64", "aarch64")
    wsl2 = False
    if system == "Linux":
        pv = Path("/proc/version")
        if pv.is_file():
            try:
                wsl2 = "microsoft" in pv.read_text(encoding="utf-8", errors="replace").lower()
            except OSError:
                wsl2 = False

    ram_gb, ram_avail_gb = _probe_ram_gb()
    disk_free_gb = _probe_disk_free_gb(estate_root)
    py_info = _probe_python_health(system)

    rig_cfg = load_memory_rig(estate_root) if memory_rig_path(estate_root).is_file() else default_memory_rig()
    ourl = ollama_url_override or os.environ.get("NOVA_NOVARAG_OLLAMA_URL") or rig_cfg.get("ollama_url") or DEFAULT_OLLAMA_URL

    # Run GPU probe and loopback Ollama probe concurrently so total recon stays <250ms
    gpu_box: list[dict[str, Any]] = []
    ollama_box: list[dict[str, Any]] = []

    def _run_gpu() -> None:
        gpu_box.append(_probe_gpu(system, apple_silicon, ram_gb))

    def _run_ollama() -> None:
        ollama_box.append(_probe_ollama_4state(ourl, DEFAULT_OLLAMA_MODEL))

    t_gpu = threading.Thread(target=_run_gpu, daemon=True)
    t_ol = threading.Thread(target=_run_ollama, daemon=True)
    t_gpu.start()
    t_ol.start()
    t_gpu.join(timeout=1.6)
    t_ol.join(timeout=0.5)
    gpu = gpu_box[0] if gpu_box else {"detected": False, "vendor": None, "name": None, "vram_total_gb": 0.0, "vram_free_gb": 0.0, "capable": False}
    ollama = ollama_box[0] if ollama_box else {"state": "absent", "reachable": False, "url": ourl, "target_model": DEFAULT_OLLAMA_MODEL, "has_target_model": False, "installed_models": [], "probe_ms": 0.0}
    superseded = _detect_superseded_embedding_model(estate_root, rig_cfg)

    # STRICT BOOLEAN ONLY — NEVER read, store, or return raw secret values!
    sec_dir = local_secrets_dir(estate_root)
    api_keys_present = {
        "GEMINI_API_KEY": _env_var_present_bool("GEMINI_API_KEY"),
        "GOOGLE_API_KEY": _env_var_present_bool("GOOGLE_API_KEY"),
        "OPENAI_API_KEY": _env_var_present_bool("OPENAI_API_KEY"),
        "local_secret_gemini": (sec_dir / "gemini.key").is_file() and (sec_dir / "gemini.key").stat().st_size > 0,
        "local_secret_openai": (sec_dir / "openai.key").is_file() and (sec_dir / "openai.key").stat().st_size > 0,
    }

    rec = recommend_memory_rig(
        ram_gb=ram_gb,
        disk_free_gb=disk_free_gb,
        gpu=gpu,
        apple_silicon=apple_silicon,
        ollama=ollama,
        api_keys_present=api_keys_present,
    )

    return {
        "schema": RECON_SCHEMA,
        "ok": True,
        "probed_at": utc_now(),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        "estate_root": estate_root.as_posix(),
        "hardware": {
            "os": system,
            "release": platform.release(),
            "arch": arch,
            "apple_silicon": apple_silicon,
            "wsl2": wsl2,
            "cpu_count": os.cpu_count() or 1,
            "ram_gb": ram_gb,
            "ram_avail_gb": ram_avail_gb,
            "disk_free_gb": disk_free_gb,
            "gpu": gpu,
        },
        "python": py_info,
        "ollama": ollama,
        "api_keys_present": api_keys_present,
        "superseded_embedding_model": superseded,
        "recommendation": rec,
        "what_i_checked": (
            "Passive read-only check of OS/RAM/GPU, free disk at estate root, Python version, "
            "loopback Ollama (127.0.0.1:11434), and boolean env-var presence only—zero outbound "
            "network calls, zero secret reads, zero personal-folder scans."
        ),
    }


# ---------------------------------------------------------------------------
# Memory Rig Management (`memory status|recommend|switch|test|set-key`)
# ---------------------------------------------------------------------------

def cmd_memory(args: argparse.Namespace, estate_root: Path) -> dict[str, Any]:
    action = args.memory_cmd
    if action == "status":
        rig = load_memory_rig(estate_root)
        st = read_json_optional(novarag_derived_dir(estate_root) / "novarag_state.json")
        key_configured = False
        if rig["active_rig"] == "byo_api":
            prov = str(rig.get("provider") or "gemini")
            val, src = resolve_byo_api_key(estate_root, prov, rig.get("api_key_env_var"))
            key_configured = bool(val)
            key_source = src
            rig["key_source"] = _map_key_source_enum(src)
        else:
            key_source = "not_applicable"
            rig["key_source"] = "none"
        return {
            "schema": "nova-memory-status/v1",
            "ok": True,
            "estate_root": estate_root.as_posix(),
            "rig": rig,
            "key_configured": key_configured,
            "key_source": key_source,
            "state": st,
        }

    if action == "recommend":
        recon = run_recon(estate_root, ollama_url_override=args.ollama_url)
        return {
            "schema": "nova-memory-recommend/v1",
            "ok": True,
            "recommendation": recon["recommendation"],
            "hardware": recon["hardware"],
            "ollama": recon["ollama"],
            "api_keys_present": recon["api_keys_present"],
            "superseded_embedding_model": recon["superseded_embedding_model"],
            "what_i_checked": recon["what_i_checked"],
        }

    if action == "set-key":
        prov = args.provider.strip().lower()
        if prov not in DEFAULT_BYO_MODELS:
            raise NovaRAGError(f"Unsupported provider: {prov!r}", code="UNSUPPORTED_PROVIDER")
        if not args.key_stdin:
            if not sys.stdin.isatty():
                raise NovaRAGError(
                    "Non-interactive stdin detected: run `nova_estate.py memory set-key --provider "
                    f"{prov}` in your own local terminal or pipe via `--key-stdin` (never paste keys in chat)",
                    code="NON_TTY_STDIN_REQUIRED",
                )
            raise NovaRAGError("Pass --key-stdin and pipe the secret key on stdin (never pass secrets as CLI arguments)", code="STDIN_REQUIRED")
        raw_in = sys.stdin.read()
        if raw_in.endswith("\r\n"):
            raw_in = raw_in[:-2]
        elif raw_in.endswith("\n"):
            raw_in = raw_in[:-1]
        if not raw_in:
            raise NovaRAGError("Empty API key on stdin", code="EMPTY_KEY")
        raw_key = _validate_api_key_strict(raw_in)
        sec_path = local_secrets_dir(estate_root) / f"{prov}.key"
        atomic_write_bytes(sec_path, (raw_key + "\n").encode("utf-8"), mode=0o600)
        if memory_rig_path(estate_root).is_file():
            cur_rig = load_memory_rig(estate_root)
            if cur_rig.get("active_rig") == "byo_api" and cur_rig.get("provider") == prov:
                cur_rig["api_key_env_var"] = None
                cur_rig["key_source"] = "local_secret_0600"
                save_memory_rig(estate_root, cur_rig)
        return {
            "schema": "nova-memory-set-key/v1",
            "ok": True,
            "provider": prov,
            "key_source": "local_secret_0600",
            "stored_in": f"local-secrets/{prov}.key",
            "key_length": len(raw_key),
            "excluded_from_wiki_and_backups": True,
        }

    if action == "switch":
        target = args.rig.strip().lower()
        if target == "gear2":
            target = "instant"
        if target not in VALID_RIGS:
            raise NovaRAGError(f"Unsupported memory rig: {target!r}", code="INVALID_RIG")

        rig = load_memory_rig(estate_root)
        rig["num_ctx"] = DEFAULT_OLLAMA_NUM_CTX
        pending_install = bool(getattr(args, "pending_install", False))

        if pending_install and target != "instant":
            rig["active_rig"] = "instant"
            rig["active_gear"] = "instant"
            rig["desired_rig"] = target
            rig["desired_gear"] = target
            rig["status"] = "pending_install"
            if target == "ollama":
                ourl = args.ollama_url or rig.get("ollama_url") or DEFAULT_OLLAMA_URL
                ep = parse_loopback_endpoint(ourl)
                rig["provider"] = "ollama"
                rig["model"] = args.model or DEFAULT_OLLAMA_MODEL
                rig["ollama_url"] = ep["base_url"]
                rig["key_source"] = "none"
                rig["api_key_env_var"] = None
            else:
                prov = (args.provider or "gemini").strip().lower()
                if prov not in DEFAULT_BYO_MODELS:
                    raise NovaRAGError(f"Unsupported BYO provider: {prov!r}", code="UNSUPPORTED_PROVIDER")
                rig["provider"] = prov
                rig["model"] = _validate_byo_model_name(args.model or DEFAULT_BYO_MODELS[prov])
                rig["key_source"] = "none"
            saved = save_memory_rig(estate_root, rig)
            return {
                "schema": "nova-memory-switch/v1",
                "ok": True,
                "rig": saved,
                "sync": None,
            }

        rig["active_rig"] = target
        rig["active_gear"] = target
        rig["desired_rig"] = target
        rig["desired_gear"] = target
        rig["status"] = "active"

        if target == "instant":
            rig["provider"] = "instant"
            rig["model"] = "fts5-relational"
            rig["endpoint_url"] = None
            rig["api_key_env_var"] = None
            rig["key_source"] = "none"
        elif target == "ollama":
            ourl = args.ollama_url or rig.get("ollama_url") or DEFAULT_OLLAMA_URL
            ep = parse_loopback_endpoint(ourl)  # Rejects non-loopback immediately!
            rig["provider"] = "ollama"
            rig["model"] = args.model or DEFAULT_OLLAMA_MODEL
            rig["ollama_url"] = ep["base_url"]
            rig["endpoint_url"] = None
            rig["api_key_env_var"] = None
            rig["key_source"] = "none"
        elif target == "byo_api":
            prov = (args.provider or "gemini").strip().lower()
            if prov not in DEFAULT_BYO_MODELS:
                raise NovaRAGError(f"Unsupported BYO provider: {prov!r}", code="UNSUPPORTED_PROVIDER")
            if args.api_key_env:
                rig["api_key_env_var"] = _validate_api_key_env_name(args.api_key_env)
            elif (local_secrets_dir(estate_root) / f"{prov}.key").is_file():
                rig["api_key_env_var"] = None
            else:
                rig["api_key_env_var"] = DEFAULT_BYO_ENV_VARS[prov][0]
            if args.endpoint:
                _validate_https_endpoint(args.endpoint)
                rig["endpoint_url"] = args.endpoint.strip()
            else:
                rig["endpoint_url"] = None
            rig["provider"] = prov
            rig["model"] = _validate_byo_model_name(args.model or DEFAULT_BYO_MODELS[prov])
            _, raw_ksrc = resolve_byo_api_key(estate_root, prov, rig.get("api_key_env_var"))
            rig["key_source"] = _map_key_source_enum(raw_ksrc)

        saved = save_memory_rig(estate_root, rig)
        sync_rec = None
        if args.sync:
            sync_rec = sync_estate(estate_root)
            saved = load_memory_rig(estate_root)
        return {
            "schema": "nova-memory-switch/v1",
            "ok": True,
            "rig": saved,
            "sync": sync_rec,
        }

    if action == "test":
        t0 = time.perf_counter()
        rig = load_memory_rig(estate_root)
        active = rig["active_rig"]
        if active == "instant":
            shard_path, shard_kind, _ = resolve_active_shard(estate_root, "off_prem")
            conn = open_shard_ro(shard_path)
            try:
                cnt = conn.execute("SELECT COUNT(*) FROM clusters").fetchone()[0]
            finally:
                conn.close()
            try:
                rig["derived_index_path"] = shard_path.relative_to(estate_root).as_posix()
            except ValueError:
                pass
            rig["last_verified_at"] = utc_now()
            save_memory_rig(estate_root, rig)
            return {
                "schema": "nova-memory-test/v1",
                "ok": True,
                "rig": "instant",
                "shard": shard_kind,
                "cluster_count": cnt,
                "last_verified_at": rig["last_verified_at"],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        if active == "ollama":
            ourl = args.ollama_url or os.environ.get("NOVA_NOVARAG_OLLAMA_URL") or rig.get("ollama_url") or DEFAULT_OLLAMA_URL
            omodel = str(rig.get("model") or DEFAULT_OLLAMA_MODEL)
            vecs = embed_ollama(["nova memory check"], ollama_url=ourl, model=omodel, num_ctx=DEFAULT_OLLAMA_NUM_CTX, timeout_s=10.0)
            rig["last_verified_at"] = utc_now()
            rig["status"] = "active"
            save_memory_rig(estate_root, rig)
            return {
                "schema": "nova-memory-test/v1",
                "ok": True,
                "rig": "ollama",
                "url": ourl,
                "model": omodel,
                "num_ctx": DEFAULT_OLLAMA_NUM_CTX,
                "dim": len(vecs[0]),
                "last_verified_at": rig["last_verified_at"],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        if active == "byo_api":
            prov = str(rig.get("provider") or "gemini")
            bmodel = str(rig.get("model") or DEFAULT_BYO_MODELS.get(prov, "gemini-embedding-001"))
            ep = args.endpoint or rig.get("endpoint_url")
            vecs = embed_byo_api_records(
                [{"compartment": "ordinary", "compartment_rk": 0, "text": "nova memory check"}],
                estate_root=estate_root,
                provider=prov,
                model=bmodel,
                api_key_env_var=rig.get("api_key_env_var"),
                endpoint_url=ep,
                timeout_s=15.0,
            )
            _, raw_ksrc = resolve_byo_api_key(estate_root, prov, rig.get("api_key_env_var"))
            rig["key_source"] = _map_key_source_enum(raw_ksrc)
            rig["last_verified_at"] = utc_now()
            rig["status"] = "active"
            save_memory_rig(estate_root, rig)
            return {
                "schema": "nova-memory-test/v1",
                "ok": True,
                "rig": "byo_api",
                "provider": prov,
                "model": bmodel,
                "dim": len(vecs[0]),
                "key_source": rig["key_source"],
                "privacy_fence": "local_only->instant_local_only",
                "last_verified_at": rig["last_verified_at"],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }

    raise NovaRAGError(f"Unknown memory action: {action!r}", code="UNKNOWN_COMMAND")


# ---------------------------------------------------------------------------
# CLI Entrypoint
# ---------------------------------------------------------------------------

def _emit(payload: dict[str, Any], as_json: bool) -> None:
    if as_json:
        print(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False))
        return
    schema = payload.get("schema", "")
    if schema == "nova-novarag-dock/v1":
        print(f"NovaRAG dock [{payload.get('shard')} | {payload.get('retrieval_mode')} | {payload.get('elapsed_ms')} ms] -> {payload.get('count')} hit(s)")
        for h in payload.get("hits") or []:
            role = h.get("slot_role") or h.get("plane")
            print(f"  - [{role}|{h.get('plane')}] {h.get('title')} (score={h.get('score')} via={h.get('via')}) -> {h.get('invoke_handle') or h.get('native_locator')}")
        return
    if schema == "nova-novarag-browse/v1":
        print(f"NovaRAG browse [{payload.get('shard')} | {payload.get('level')}] -> {payload.get('count')} node(s)")
        for n in payload.get("nodes") or []:
            print(f"  - [{n.get('plane')}] {n.get('title')} -> {n.get('cluster_id')}")
        return
    print(json.dumps(payload, indent=2, ensure_ascii=False, allow_nan=False))


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Portable NovaRAG 4-Plane Memory Engine & Hardware Recon CLI")
    p.add_argument("--estate-root", help="Override NOVA_DATA_ROOT")
    p.add_argument("--json", action="store_true", dest="as_json")

    sub = p.add_subparsers(dest="command", required=True)

    for cmd_name in ("init", "compile"):
        pc = sub.add_parser(cmd_name, help="Deterministically compile P0/P1/P2/P3 crystals into memory/novarag/")
        pc.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    ps = sub.add_parser("sync", help="Build dual immutable ordinary/local SQLite shards")
    ps.add_argument("--rig", choices=VALID_RIGS, default=None)
    ps.add_argument("--provider", default=None)
    ps.add_argument("--model", default=None)
    ps.add_argument("--ollama-url", default=None)
    ps.add_argument("--endpoint", default=None)
    ps.add_argument("--skip-compile", action="store_true")
    ps.add_argument("--strict", action="store_true")
    ps.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pd = sub.add_parser("dock", help="Query active immutable shard across P0-P3")
    pd.add_argument("query")
    pd.add_argument("--audience", default="off_prem", choices=VALID_AUDIENCES)
    pd.add_argument("--plane", default="all", choices=("all", *PLANES))
    pd.add_argument("--limit", type=int, default=6)
    pd.add_argument("--mode", default="auto", choices=("auto", "vector", "lexical"))
    pd.add_argument("--ollama-url", default=None)
    pd.add_argument("--endpoint", default=None)
    pd.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pb = sub.add_parser("browse", help="Top-down P0 doorways or plane listing")
    pb.add_argument("--plane", default=None, choices=("all", *PLANES))
    pb.add_argument("--doorway", default=None)
    pb.add_argument("--audience", default="off_prem", choices=VALID_AUDIENCES)
    pb.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    for name in ("drill", "open"):
        pdr = sub.add_parser(name, help="Progressive-disclosure detail inspection of one cluster")
        pdr.add_argument("cluster_id")
        pdr.add_argument("--audience", default="off_prem", choices=VALID_AUDIENCES)
        pdr.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    psl = sub.add_parser("slice", help="Export a portable ordinary-only SQLite slice")
    psl.add_argument("--topic", "--query", dest="topic", required=True)
    psl.add_argument("--out", required=True)
    psl.add_argument("--limit", type=int, default=40)
    psl.add_argument("--plane", default="all", choices=("all", *PLANES))
    psl.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pst = sub.add_parser("status", help="Inspect shard health, active rig, and optional source drift")
    pst.add_argument("--drift", action="store_true")
    pst.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    prc = sub.add_parser("recon", help="Passive cross-OS hardware & memory-rig probe (nova-recon/v1)")
    prc.add_argument("--ollama-url", default=None)
    prc.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pm = sub.add_parser("memory", help="Manage portable Memory Rig (status|recommend|switch|test|set-key)")
    pm.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)
    msub = pm.add_subparsers(dest="memory_cmd", required=True)

    pms = msub.add_parser("status")
    pms.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pmr = msub.add_parser("recommend")
    pmr.add_argument("--ollama-url", default=None)
    pmr.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pmsw = msub.add_parser("switch")
    pmsw.add_argument("rig", choices=("instant", "gear2", "ollama", "byo_api"))
    pmsw.add_argument("--provider", default=None)
    pmsw.add_argument("--model", default=None)
    pmsw.add_argument("--api-key-env", default=None)
    pmsw.add_argument("--ollama-url", default=None)
    pmsw.add_argument("--endpoint", default=None)
    pmsw.add_argument("--pending-install", action="store_true")
    pmsw.add_argument("--sync", action="store_true")
    pmsw.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pmt = msub.add_parser("test")
    pmt.add_argument("--ollama-url", default=None)
    pmt.add_argument("--endpoint", default=None)
    pmt.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    pmk = msub.add_parser("set-key")
    pmk.add_argument("--provider", required=True, choices=("gemini", "openai"))
    pmk.add_argument("--key-stdin", action="store_true")
    pmk.add_argument("--json", action="store_true", dest="as_json", default=argparse.SUPPRESS)

    return p


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    args = build_parser().parse_args(argv)
    estate_root = resolve_estate_root(args.estate_root)
    as_json = bool(getattr(args, "as_json", False))

    try:
        if args.command in ("init", "compile"):
            res = compile_estate(estate_root)
        elif args.command == "sync":
            res = sync_estate(
                estate_root,
                rig_override=args.rig,
                provider_override=args.provider,
                model_override=args.model,
                ollama_url_override=args.ollama_url,
                endpoint_override=args.endpoint,
                skip_compile=args.skip_compile,
                strict=args.strict,
            )
        elif args.command == "dock":
            res = dock_query(
                estate_root,
                args.query,
                audience=args.audience,
                plane=args.plane,
                limit=args.limit,
                mode=args.mode,
                ollama_url_override=args.ollama_url,
                endpoint_override=args.endpoint,
            )
        elif args.command == "browse":
            res = browse_shard(estate_root, plane=args.plane, doorway_id=args.doorway, audience=args.audience)
        elif args.command in ("drill", "open"):
            res = drill_cluster(estate_root, args.cluster_id, audience=args.audience)
        elif args.command == "slice":
            res = slice_ordinary_shard(estate_root, topic=args.topic, out_path=Path(args.out), limit=args.limit, plane=args.plane)
        elif args.command == "status":
            res = status_estate(estate_root, check_drift=args.drift)
        elif args.command == "recon":
            res = run_recon(estate_root, ollama_url_override=args.ollama_url)
        elif args.command == "memory":
            res = cmd_memory(args, estate_root)
        else:
            raise NovaRAGError(f"Unknown command: {args.command}", code="UNKNOWN_COMMAND")
        _emit(res, as_json)
        return 0
    except NovaRAGError as exc:
        err = {"ok": False, "code": exc.code, "error": str(exc)}
        print(json.dumps(err, ensure_ascii=False), file=sys.stderr)
        return 2
    except Exception as exc:
        err = {"ok": False, "code": "UNEXPECTED_ERROR", "error": f"{type(exc).__name__}: {exc}"}
        print(json.dumps(err, ensure_ascii=False), file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
