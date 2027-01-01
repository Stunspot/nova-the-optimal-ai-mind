#!/usr/bin/env python3
"""NovaRAG Passive Organ Interchange, Morphology Compilers & Engage Firewall (`novarag_organs.py`).

Canonical authoring master:
  skills/nova-operations/scripts/novarag_organs.py
Mirrored byte-identically into sovereign native estates:
  integrations/novarag/novarag_organs.py

Hard Architecture & Security Invariants:
- 100% Python 3.10+ stdlib ONLY: ZERO HTTP (`urllib`/`http`/`socket`), ZERO `subprocess`,
  ZERO `numpy`, ZERO `loom_rag` import, ZERO shell execution on mount/sync/engage/hook.
- `novarag-organ/v1` is strictly passive declarative metadata. Unknown fields are ignored
  cleanly for forward compatibility; `pool.mode == "federated_shard"` runs as `canopy_only`
  in v2.0 (Stage-2a reserved).
- Windows-safe strict relative path containment (`ARCH2-02`): rejects UNC, `is_absolute()`,
  `.drive` (`C:foo`), `.root` (`\\foo`/`/foo`), `..` segments, symlinks, NTFS junctions /
  reparse points (`FILE_ATTRIBUTE_REPARSE_POINT`), and resolved escapes outside `organ_root`.
- `novarag-registry/v2` separates a sovereign native estate's internal system planes in `"mounts"` from
  user-plugged external organs in top-level `"organs": [...]` (reading legacy non-system
  `"mounts"` transparently).
- Universal `engage_organ()` privacy firewall (`C-1..C-7`, `ARCH2-02`): `clean_room` returns
  silent empty hits; `local_only` / `stub_only` / `dunbar` / `homelife` fail closed unless
  `audience == "local"`; `cartridge_sqlite` enforces `PRAGMA query_only=ON; PRAGMA trusted_schema=OFF;`
  and `compartment_rk <= ceiling_rk`; `markdown_tree` screens every file/excerpt through C-4/C-5.
- Cross-schema `cartridge_sqlite` (`ARCH2-01`) dynamically introspects `clusters`/`clusters_fts`/
  `crystal_meta`/`sources` so native `slice` <-> Portable Cartridge round-trips work identically.
- Rule-of-Three Reference Organs (`ARCH2-06`): Archive Loom (default-ON `inline_p3`, 0 `P_canopy`
  rows while inline), Lucerna (`<500 ms` zero-LLM Forest compiler NEVER touching `documents.body`),
  and Dunbar (zero-read C-3 `stub_only` in `ordinary`; `<50 ms` `?mode=ro` Rolodex in `local`
  covering 100% of active non-restricted contacts incl. `unplaced` + `HARD_SECRET_RE` drop).
"""
from __future__ import annotations

from collections import Counter, defaultdict
import datetime as dt
import hashlib
import json
import math
import os
from pathlib import Path
import re
import sqlite3
import stat
import tempfile
import time
from typing import Any

ORGAN_SCHEMA = "novarag-organ/v1"
REGISTRY_V2_SCHEMA = "novarag-registry/v2"
VALID_AUDIENCES = frozenset({"off_prem", "local", "clean_room"})
VALID_ADAPTERS = frozenset(
    {
        "hot_pool",
        "lucerna_sqlite",
        "dunbar_sqlite",
        "cartridge_sqlite",
        "markdown_tree",
        "advisory_only",
        "omnara_dossiers",
        "datameistro_sqlite",
        "project_records",
    }
)
VALID_ATTACHMENT_MODES = frozenset({"inline_p3", "canopy_only", "stub_only"})
VALID_POOL_MODES = frozenset({"inline_p3", "canopy_only", "stub_only", "federated_shard"})

MAX_CANOPY_GLOBAL = 250
MAX_CANOPY_PER_ORGAN = 24
MIN_CANOPY_PER_ORGAN = 4
MAX_INLINE_ORGANS = 3
MAX_INLINE_CLUSTERS_TOTAL = 4500
MAX_SINGLE_INLINE_CLUSTERS = 3000
MAX_ARCHIVE_LOOM_INLINE_CLUSTERS = 3500
MAX_MARKDOWN_INLINE_FILES = 1500
MAX_DUNBAR_CANOPY_CARDS = 11
MAX_PROJECT_RECORDS_CANOPY_CARDS = 24
MAX_PURSUITS_CANOPY_CARDS = 12
MAX_PRAXIS_CANOPY_CARDS = 24

# Internal sovereign-estate system plane mount IDs preserved untouched in registry `"mounts"` (`ARCH2-05`)
SYSTEM_MOUNT_IDS = frozenset(
    {
        "doorways_continents",
        "doorways_giles",
        "doorways_capabilities",
        "wiki_ordinary",
        "wiki_local",
        "wiki_live_ordinary",
        "wiki_live_local",
        "lucerna_dossiers",
        "continuity_ordinary",
        "continuity_local",
        "trance_ordinary",
        "trance_local",
        "worldline_ordinary",
        "worldline_local",
        "worldline_live_ordinary",
        "worldline_live_local",
        "commonplace_local",
        "commonplace_live_local",
    }
)

DEFAULT_EXCLUDE_DIRS = frozenset(
    {".git", "__pycache__", "node_modules", ".archive-loom", "originals", "transcripts", ".venv", "venv"}
)

_REPARSE_ATTRIBUTE = 0x400

_PLANE_CANONICAL_MAP: dict[str, str] = {
    "p0": "P0",
    "p1": "P1",
    "p2": "P2",
    "p_canopy": "P_canopy",
    "p-canopy": "P_canopy",
    "canopy": "P_canopy",
    "p3": "P3",
}

RESTRICTED_ALIASES = frozenset({"restricted", "sensitive", "secret", "confidential"})
LOCAL_ONLY_ALIASES = frozenset({"local_only", "local-only", "private", "limited"})
ORDINARY_ALIASES = frozenset({"ordinary", "public"})
RANK_TO_COMPARTMENT = {0: "ordinary", 1: "local_only", 2: "restricted"}

_HARD_SECRET_FAST_RE = re.compile(
    r"-----BEGIN |sk[-_]|ghp_|github_pat_|AIza|xox|AKIA|\d{3}-\d{2}-\d{4}"
)
HARD_SECRET_RE = re.compile(
    r"(?:-----BEGIN (?:RSA |EC |DSA |OPENSSH |PGP )?PRIVATE KEY-----|"
    r"(?<![A-Za-z0-9])sk-(?:proj|svcacct|admin|None|ant-api\d*|ant)-[A-Za-z0-9_-]{24,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])sk-(?:[A-Za-z0-9_]{1,20}-){0,3}[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])sk-(?:[A-Za-z0-9_]{1,20}-){1,3}(?=[A-Za-z0-9_]*(?:\d|[A-Z]))[A-Za-z0-9_]{20,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])sk-(?=[A-Za-z0-9_-]{24})(?:[A-Za-z0-9_]{1,16}-){0,3}"
    r"(?:(?=[A-Za-z0-9_]*[A-Za-z])(?=[A-Za-z0-9_]*(?:\d|[A-Z]))[A-Za-z0-9_]{7,}-){1,3}"
    r"(?=[A-Za-z0-9_]*[A-Za-z])(?=[A-Za-z0-9_]*(?:\d|[A-Z]))[A-Za-z0-9_]{7,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])sk-[A-Za-z0-9]{24,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])sk_(?:live|test)_[A-Za-z0-9]{24,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])ghp_[A-Za-z0-9]{30,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])github_pat_[A-Za-z0-9_]{30,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])AIza[0-9A-Za-z_-]{30,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])xox[baprs]-[0-9A-Za-z-]{16,}(?![A-Za-z0-9])|"
    r"(?<![A-Za-z0-9])AKIA[0-9A-Z]{16}(?![A-Za-z0-9])|"
    r"(?<!\d)\d{3}-\d{2}-\d{4}(?!\d))"
)
PRIVATE_PATH_RE = re.compile(
    r"(?:local-secrets[/\\]|private-state[/\\]|[/\\]\.private(?:[/\\]|$)|"
    r"memory[/\\]dunbar[/\\]people\.sqlite3)",
    re.I,
)
TAX_WALLET_PII_RE = re.compile(
    r"(?:\bbc1[qpzry9x8gf2tvdw0s3jn54khce6mua7l]{25,}\b|"
    r"\bEIN\s*[:#]?\s*\d{2}-\d{7}\b|"
    r"\bIRS\s+ACS\s+Case\s+ID\s*[:#]?\s*\d{6,}\b|"
    r"\brouting\s*(?:number|#|no\.?)?\s*[:#]?\s*\d{9}\b|"
    r"(?:bitcoin|btc|wallet)\s+(?:address\s+)?[13][a-km-zA-HJ-NP-Z1-9]{25,34}\b)",
    re.I,
)
EMAIL_RE = re.compile(r"\b([A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,})\b")
PHONE_RE = re.compile(
    r"(?:(?<!\d)(?:\+?1[-.\s])?(?:\(\d{3}\)[-.\s]?|\b[2-9]\d{2}[-.\s])\d{3}[-.\s]\d{4}(?!\d)|"
    r"(?<!\d)\+[2-9]\d{1,2}[\s.-]\d{2,4}[\s.-]\d{2,4}(?:[\s.-]\d{2,4})?(?!\d))"
)
PUBLIC_EMAIL_ALLOWLIST = frozenset(
    {
        "stunspot@collaborative-dynamics.com",
        "nova@collaborative-dynamics.com",
        "board@collaborative-dynamics.com",
        "support@collaborative-dynamics.com",
        "hello@collaborative-dynamics.com",
    }
)
INLINE_COMPARTMENT_RE = re.compile(
    r"<!--\s*(?:compartment|sensitivity|visibility|privacy)\s*:\s*[\"']?([A-Za-z0-9_-]+)[\"']?\s*-->",
    re.I,
)
BARE_HEADER_COMPARTMENT_RE = re.compile(
    r"^\s*(?:compartment|sensitivity|visibility|privacy)\s*:\s*[\"']?([A-Za-z0-9_-]+)[\"']?\s*(?:#.*)?$",
    re.I | re.M,
)
YAML_KV_RE = re.compile(r"^([A-Za-z0-9_.-]+)\s*:\s*(.*)$")
WIKILINK_RE = re.compile(r"\[\[([^\]|#]+)(?:[|#][^\]]*)?\]\]")
TOKEN_RE = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{1,}")
STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
        "did", "do", "does", "done", "for", "from", "get", "had", "has", "have", "he", "her",
        "here", "him", "his", "how", "if", "in", "into", "is", "it", "its", "just", "me", "more",
        "most", "my", "no", "not", "now", "of", "on", "one", "only", "or", "our", "out", "over",
        "she", "should", "so", "some", "still", "such", "than", "that", "the", "their", "them",
        "then", "there", "these", "they", "this", "those", "through", "to", "too", "up", "us",
        "use", "very", "was", "we", "were", "what", "when", "where", "which", "who", "why",
        "will", "with", "would", "you", "your", "using", "based", "via", "paper", "papers",
        "study", "method", "methods", "approach", "model", "models", "system", "systems",
        "analysis", "results", "new", "show", "data", "large", "two", "three", "between",
    }
)


class OrganError(RuntimeError):
    """Structured passive-organ error with stable machine code."""

    def __init__(self, message: str, *, code: str = "ORGAN_ERROR", detail: dict[str, Any] | None = None) -> None:
        super().__init__(message)
        self.code = code
        self.detail = dict(detail) if isinstance(detail, dict) else {}


# ---------------------------------------------------------------------------
# Basic Pure-Stdlib Helpers
# ---------------------------------------------------------------------------

def utc_now() -> str:
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def normalize_plane(raw: object, default: str = "P3", *, allow_all: bool = False) -> str:
    key = str(raw or "").strip().lower()
    if allow_all and key == "all":
        return "all"
    return _PLANE_CANONICAL_MAP.get(key, default)


def slugify_organ_id(raw: str, max_len: int = 48) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "_", str(raw or "").strip().lower()).strip("_")
    cleaned = re.sub(r"_+", "_", cleaned)
    return (cleaned[:max_len].strip("_")) or "organ"


def slugify_filename(raw: str, max_len: int = 56) -> str:
    cleaned = re.sub(r"[^a-z0-9]+", "-", str(raw or "").strip().lower()).strip("-")
    return (cleaned[:max_len].strip("-")) or "item"


def classify_compartment_alias(raw: Any) -> int:
    if raw is None:
        return 0
    s = str(raw).strip().lower()
    if not s:
        return 0
    if s in RESTRICTED_ALIASES:
        return 2
    if s in LOCAL_ONLY_ALIASES:
        return 1
    if s in ORDINARY_ALIASES:
        return 0
    return 1  # Fail closed on unrecognized sensitivity label


def compute_canopy_budget(item_count: int) -> int:
    """Log-bounded per-organ canopy budget B_o = min(24, max(4, ceil(2 * log2(1 + N_o))))."""
    n = max(0, int(item_count))
    if n <= 0:
        return MIN_CANOPY_PER_ORGAN
    return min(MAX_CANOPY_PER_ORGAN, max(MIN_CANOPY_PER_ORGAN, int(math.ceil(2.0 * math.log2(1.0 + n)))))


def _clean_prose(text: str, max_len: int = 440) -> str:
    s = re.sub(r"\[([^\]]+)\]\([^)]+\)", r"\1", text or "")
    s = re.sub(r"[`*_]{1,3}", "", s)
    s = re.sub(r"\s+", " ", s).strip()
    if len(s) > max_len:
        s = s[: max_len - 1].rsplit(" ", 1)[0] + "…"
    return s


def _yaml_escape(val: Any) -> str:
    if val is None:
        return "null"
    if isinstance(val, bool):
        return "true" if val else "false"
    if isinstance(val, int):
        return str(val)
    if isinstance(val, list):
        return json.dumps(val, ensure_ascii=False)
    s = str(val).replace("\r", " ").replace("\n", " ").strip()
    if not s:
        return '""'
    if any(ch in s for ch in (":", "#", "[", "]", "{", "}", '"', "'", ",", "&", "*", "!", "|", ">", "%", "@", "`")) or s[0] in {"-", "?", " "}:
        return json.dumps(s, ensure_ascii=False)
    return s


def render_crystal_md(
    *,
    frontmatter: dict[str, Any],
    doc_title: str,
    clusters: list[dict[str, str]],
) -> str:
    """Render a standard Yammerknit Markdown crystal readable by BOTH sovereign native and portable engines."""
    lines = ["---"]
    for k, v in frontmatter.items():
        lines.append(f"{k}: {_yaml_escape(v)}")
    lines.append("---")
    lines.append(f"# {doc_title}")
    lines.append("")
    lines.append("## Insight Clusters")
    lines.append("")
    for idx, cl in enumerate(clusters, 1):
        lines.append(f"### Cluster {idx}: {cl['title']}")
        if cl.get("sigil_stack"):
            lines.append(f"- **Sigil Stack:** `{cl['sigil_stack']}`")
        lines.append(f"- **Semantic Shard:** {cl['semantic_shard']}")
        lines.append(f"- **Latent Function Summary:** {cl['latent_function']}")
        if cl.get("rag_echo_shard"):
            lines.append(f"- **RAG Echo Shard:** {cl['rag_echo_shard']}")
        if cl.get("echo_vector_field"):
            lines.append(f"- **Echo Vector Field:** {cl['echo_vector_field']}")
        if cl.get("formatted_payload"):
            lines.append(f"- **Formatted Payload:** {cl['formatted_payload']}")
        lines.append("")
    return "\n".join(lines).rstrip() + "\n"


def _write_if_changed(path: Path, content: str) -> bool:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.is_file():
        try:
            if path.read_text(encoding="utf-8") == content:
                return False
        except OSError:
            pass
    path.write_text(content, encoding="utf-8", newline="\n")
    return True


def _prune_stale_md(directory: Path, expected_names: set[str]) -> int:
    if not directory.is_dir():
        return 0
    removed = 0
    for f in directory.glob("*.md"):
        if f.name not in expected_names:
            try:
                f.unlink()
                removed += 1
            except OSError:
                pass
    return removed


def _atomic_write_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, tmp_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".tmp", dir=str(path.parent))
    tmp_p = Path(tmp_name)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2, allow_nan=False)
            fh.write("\n")
            fh.flush()
            os.fsync(fh.fileno())
        for attempt in range(8):
            try:
                os.replace(tmp_p, path)
                break
            except PermissionError:
                if attempt == 7:
                    raise
                time.sleep(0.03 * (attempt + 1))
    finally:
        if tmp_p.exists():
            try:
                tmp_p.unlink()
            except OSError:
                pass


# ---------------------------------------------------------------------------
# C-4 Unbounded YAML Frontmatter & C-5 Self-Contained Privacy Screening
# ---------------------------------------------------------------------------

def _parse_yaml_scalar(raw: str) -> Any:
    s = raw.strip()
    if not s or s.lower() in {"null", "~", "none"}:
        return None
    if s.lower() == "true":
        return True
    if s.lower() == "false":
        return False
    if s[0] not in {"'", '"', "[", "{"} and " #" in s:
        s = s.split(" #", 1)[0].strip()
    if len(s) >= 2 and s[0] == s[-1] and s[0] in {"'", '"'}:
        return s[1:-1]
    if s.startswith("[") and s.endswith("]"):
        try:
            return json.loads(s)
        except ValueError:
            inner = s[1:-1].strip()
            return [_parse_yaml_scalar(p) for p in inner.split(",")] if inner else []
    if re.fullmatch(r"-?\d+", s):
        return int(s)
    return s


def parse_unbounded_frontmatter(text: str) -> tuple[dict[str, Any], str]:
    """Parse unbounded YAML frontmatter cleanly (C-4: zero 40-line cap!)."""
    if not text:
        return {}, ""
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    idx = 0
    while idx < len(lines) and not lines[idx].strip():
        idx += 1
    if idx >= len(lines) or lines[idx].strip() != "---":
        return {}, text
    end_fm = -1
    for pos in range(idx + 1, len(lines)):
        if lines[pos].strip() in {"---", "..."}:
            end_fm = pos
            break
    if end_fm < 0:
        return {}, text
    fm: dict[str, Any] = {}
    cur_list_key: str | None = None
    for ln in lines[idx + 1 : end_fm]:
        st = ln.strip()
        if not st or st.startswith("#"):
            continue
        if cur_list_key and (ln.startswith("  -") or ln.startswith("\t-") or st.startswith("- ")):
            item = st[1:].strip()
            if item:
                fm.setdefault(cur_list_key, []).append(_parse_yaml_scalar(item))
            continue
        cur_list_key = None
        m = YAML_KV_RE.match(ln)
        if not m:
            continue
        k = m.group(1).strip().lower()
        rv = m.group(2).strip()
        if not rv:
            fm[k] = []
            cur_list_key = k
        else:
            fm[k] = _parse_yaml_scalar(rv)
    return fm, "\n".join(lines[end_fm + 1 :])


def screen_text_privacy(
    text: str,
    *,
    fm: dict[str, Any] | None = None,
    floor_rank: int = 0,
    dunbar_names: set[str] | None = None,
) -> tuple[int, list[str]]:
    """Universal C-4/C-5 screening returning `(effective_rank, reason_codes)` with ZERO matched literals."""
    rk = max(0, int(floor_rank))
    reasons: list[str] = []
    if fm:
        for k in ("compartment", "sensitivity", "visibility", "privacy"):
            if k in fm and fm[k] is not None:
                frk = classify_compartment_alias(fm[k])
                if frk > rk:
                    rk = frk
                    reasons.append(f"frontmatter_{k}")
    if text:
        for m in INLINE_COMPARTMENT_RE.finditer(text):
            irk = classify_compartment_alias(m.group(1))
            if irk > rk:
                rk = irk
                reasons.append("inline_compartment_tag")
        for m in BARE_HEADER_COMPARTMENT_RE.finditer(text[:4000]):
            brk = classify_compartment_alias(m.group(1))
            if brk > rk:
                rk = brk
                reasons.append("bare_header_compartment")
        if _HARD_SECRET_FAST_RE.search(text) and HARD_SECRET_RE.search(text):
            rk = 2
            reasons.append("secret_pattern")
        if rk == 0:
            if PRIVATE_PATH_RE.search(text):
                rk = max(rk, 1)
                reasons.append("private_path")
            if TAX_WALLET_PII_RE.search(text):
                rk = max(rk, 1)
                reasons.append("pii_tax_or_wallet")
            for em in EMAIL_RE.finditer(text):
                if em.group(1).lower() not in PUBLIC_EMAIL_ALLOWLIST:
                    rk = max(rk, 1)
                    reasons.append("pii_phone_or_email")
                    break
            if PHONE_RE.search(text):
                rk = max(rk, 1)
                reasons.append("pii_phone_or_email")
            if dunbar_names:
                low = text.lower()
                for dn in dunbar_names:
                    if len(dn) >= 5 and re.search(rf"(?<!\w){re.escape(dn)}(?!\w)", low):
                        rk = max(rk, 1)
                        reasons.append("dunbar_entity_match")
                        break
    return rk, sorted(set(reasons))


# ---------------------------------------------------------------------------
# Windows-Safe Strict Relative Path Containment (`Q-7`, `ARCH2-02`)
# ---------------------------------------------------------------------------

def is_link_or_reparse(path: Path) -> bool:
    """Detect POSIX symlinks AND Windows symlinks / NTFS junctions / reparse points."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if stat.S_ISLNK(st.st_mode):
        return True
    attrs = getattr(st, "st_file_attributes", 0)
    if attrs and (attrs & _REPARSE_ATTRIBUTE):
        return True
    return False


def has_link_or_reparse_in_chain(path: Path) -> bool:
    """Walk lexical parent chain checking every component for symlink/reparse points."""
    cur = path
    visited: set[str] = set()
    while True:
        key = str(cur)
        if key in visited:
            break
        visited.add(key)
        if is_link_or_reparse(cur):
            return True
        parent = cur.parent
        if parent == cur:
            break
        cur = parent
    return False


def has_relative_link_or_reparse(root: Path, rel_path: str) -> bool:
    """Lexical segment-by-segment symlink/junction guard under `root`."""
    cur = root
    norm = str(rel_path or "").replace("\\", "/")
    for seg in norm.split("/"):
        if not seg or seg == ".":
            continue
        cur = cur / seg
        if is_link_or_reparse(cur):
            return True
    return False


def validate_organ_relpath(organ_root: Path, raw_rel: str, *, field_name: str = "path") -> Path:
    """Strictly validate a relative path declared inside `organ.json` (`ARCH2-02`).

    Rejects:
      - empty strings, control characters, NUL bytes
      - UNC paths (`\\\\server\\share`, `//server/share`)
      - absolute paths, Windows drive-relative (`C:foo`), and rooted (`\\foo`, `/foo`)
      - `..` traversal in any segment (POSIX or Windows separators)
      - symlinks / NTFS junctions at any lexical segment under `organ_root`
      - any resolved target escaping `organ_root.resolve()`
    """
    raw = str(raw_rel or "")
    if not raw.strip():
        raise OrganError(f"organ.json field '{field_name}' is empty", code="INVALID_PATH")
    if any(ord(c) < 0x20 for c in raw):
        raise OrganError(f"organ.json field '{field_name}' contains control characters", code="INVALID_PATH")
    trimmed = raw.strip()
    if trimmed.startswith(("\\\\", "//")):
        raise OrganError(f"UNC path forbidden in organ.json '{field_name}': {trimmed!r}", code="PATH_TRAVERSAL")
    # Check both native Path AND Windows-style drive/root prefixes regardless of host OS
    p = Path(trimmed)
    if (
        p.is_absolute()
        or bool(p.drive)
        or bool(p.root)
        or trimmed.startswith(("/", "\\"))
        or (len(trimmed) >= 2 and trimmed[1] == ":" and trimmed[0].isalpha())
    ):
        raise OrganError(
            f"Absolute, drive-relative, or rooted path forbidden in organ.json '{field_name}': {trimmed!r}",
            code="PATH_TRAVERSAL",
        )
    segs = [s for s in re.split(r"[/\\]+", trimmed) if s != ""]
    if ".." in p.parts or ".." in segs:
        raise OrganError(f"Parent traversal ('..') forbidden in organ.json '{field_name}': {trimmed!r}", code="PATH_TRAVERSAL")

    if has_relative_link_or_reparse(organ_root, trimmed):
        raise OrganError(
            f"Symlink or reparse point forbidden in organ.json '{field_name}': {trimmed!r}",
            code="PATH_TRAVERSAL",
        )
    root_res = organ_root.resolve(strict=False)
    cand = (organ_root / Path(*segs)).resolve(strict=False) if segs else root_res
    try:
        cand.relative_to(root_res)
    except ValueError as exc:
        raise OrganError(
            f"Resolved path escapes organ root in '{field_name}': {trimmed!r}",
            code="PATH_TRAVERSAL",
        ) from exc
    return cand


# ---------------------------------------------------------------------------
# Archive / Reference Organ Detection Helpers
# ---------------------------------------------------------------------------

def detect_archive_loom_vault(path: Path) -> tuple[Path, Path | None, Path] | None:
    """Return `(vault_root, state_json_or_none, meshes_dir)` if `path` is an Archive Loom vault."""
    if not path.is_dir() or is_link_or_reparse(path):
        return None
    st = path / ".archive-loom" / "state.json"
    m1 = path / "Archive Loom" / "Meshes"
    if st.is_file() and m1.is_dir():
        return path, st, m1
    m2 = path / "Meshes"
    if m2.is_dir():
        parent_st = path.parent / ".archive-loom" / "state.json"
        if parent_st.is_file():
            return path.parent, parent_st, m2
        return path, None, m2
    if path.name.lower() == "meshes" and any(path.glob("**/r*.md")):
        parent_st = path.parent.parent / ".archive-loom" / "state.json"
        if parent_st.is_file():
            return path.parent.parent, parent_st, path
        return path.parent, None, path
    return None


def _is_sqlite_file(path: Path) -> bool:
    return path.is_file() and path.suffix.lower() in {".sqlite", ".sqlite3", ".db"}


def _detect_sqlite_organ_kind(db_path: Path) -> str:
    """Identify whether a SQLite file is Lucerna, Dunbar, or a generic Cartridge shard."""
    if not db_path.is_file() or is_link_or_reparse(db_path):
        return "unknown"
    try:
        conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=1.5)
        try:
            conn.execute("PRAGMA query_only = ON;")
            conn.execute("PRAGMA trusted_schema = OFF;")
            conn.execute("PRAGMA busy_timeout = 1500;")
            tables = {str(r[0]) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
            if {"library_metadata", "research_collections", "collection_documents"}.issubset(tables):
                return "lucerna_sqlite"
            if {"people", "aliases", "items"}.issubset(tables):
                return "dunbar_sqlite"
            if "clusters" in tables:
                return "cartridge_sqlite"
        finally:
            conn.close()
    except sqlite3.DatabaseError:
        return "unknown"
    return "unknown"


# ---------------------------------------------------------------------------
# `novarag-organ/v1` Parser, Validator & Zero-Config Auto-Synthesizer
# ---------------------------------------------------------------------------

def load_and_validate_organ_manifest(
    organ_path: Path,
    *,
    explicit_id: str | None = None,
    explicit_compartment: str | None = None,
    explicit_plane: str | None = None,
    explicit_mode: str | None = None,
    exclude_dirs: list[str] | None = None,
) -> dict[str, Any]:
    """Load passive `organ.json` OR synthesize an in-memory `novarag-organ/v1` descriptor.

    NEVER writes into `organ_path`. Rejects symlinks/reparse points, `restricted`
    compartments, unsupported adapters, and unsafe relative paths (`ARCH2-02`).
    """
    if has_link_or_reparse_in_chain(organ_path):
        raise OrganError(f"Refusing symlink/reparse organ path: {organ_path}", code="PATH_TRAVERSAL")
    target = organ_path.resolve(strict=False)
    if not target.exists():
        raise OrganError(f"Organ target not found: {target}", code="ORGAN_NOT_FOUND")

    # Case A: Packaged directory with passive `organ.json`
    manifest_file = (target / "organ.json") if target.is_dir() else None
    if manifest_file is not None and manifest_file.exists():
        if is_link_or_reparse(manifest_file):
            raise OrganError(f"organ.json cannot be a symlink/reparse point: {manifest_file}", code="PATH_TRAVERSAL")
        try:
            raw_doc = json.loads(manifest_file.read_text(encoding="utf-8-sig"))
        except (OSError, ValueError) as exc:
            raise OrganError(f"Invalid organ.json at {manifest_file}: {exc}", code="INVALID_ORGAN") from exc
        if not isinstance(raw_doc, dict):
            raise OrganError("organ.json root must be a JSON object", code="INVALID_ORGAN")
        schema = str(raw_doc.get("schema") or "").strip()
        if schema != ORGAN_SCHEMA:
            raise OrganError(f"Unsupported organ schema {schema!r}; expected {ORGAN_SCHEMA!r}", code="INVALID_ORGAN")

        oid = slugify_organ_id(explicit_id or str(raw_doc.get("organ_id") or target.name))
        # C-4 Strict Monotonicity (`P2-D1`): explicit_compartment may ONLY escalate, NEVER downgrade `organ.json`!
        doc_comp_rk = max(
            classify_compartment_alias(raw_doc.get("compartment") or "ordinary"),
            classify_compartment_alias(raw_doc.get("sensitivity")) if raw_doc.get("sensitivity") is not None else 0,
            classify_compartment_alias(raw_doc.get("visibility")) if raw_doc.get("visibility") is not None else 0,
            classify_compartment_alias(raw_doc.get("privacy")) if raw_doc.get("privacy") is not None else 0,
        )
        exp_comp_rk = classify_compartment_alias(explicit_compartment) if explicit_compartment else 0
        comp_rk = max(doc_comp_rk, exp_comp_rk)
        if comp_rk >= 2:
            raise OrganError(f"Refusing restricted compartment organ '{oid}'", code="PRIVACY_VIOLATION")
        comp_norm = RANK_TO_COMPARTMENT[comp_rk]

        canopy_cfg = raw_doc.get("canopy") if isinstance(raw_doc.get("canopy"), dict) else {}
        pool_cfg = raw_doc.get("pool") if isinstance(raw_doc.get("pool"), dict) else {}
        engage_cfg = raw_doc.get("engage") if isinstance(raw_doc.get("engage"), dict) else {}
        se_cfg = raw_doc.get("soft_eyes") if isinstance(raw_doc.get("soft_eyes"), dict) else {}

        canopy_rel = canopy_cfg.get("path")
        canopy_resolved = validate_organ_relpath(target, str(canopy_rel), field_name="canopy.path") if canopy_rel else None
        pool_rel = pool_cfg.get("path")
        pool_resolved = validate_organ_relpath(target, str(pool_rel), field_name="pool.path") if pool_rel else None
        interior_rel = engage_cfg.get("interior_db")
        interior_resolved = (
            validate_organ_relpath(target, str(interior_rel), field_name="engage.interior_db")
            if interior_rel
            else None
        )

        adapter = str(engage_cfg.get("adapter") or "advisory_only").strip().lower()
        if adapter not in VALID_ADAPTERS:
            raise OrganError(
                f"Unsupported passive engage adapter {adapter!r}; allowed: {sorted(VALID_ADAPTERS)}",
                code="UNSUPPORTED_ADAPTER",
            )

        raw_mode = str(explicit_mode or pool_cfg.get("mode") or "canopy_only").strip().lower()
        if raw_mode not in VALID_POOL_MODES:
            raise OrganError(f"Unsupported pool.mode {raw_mode!r}", code="INVALID_ORGAN")
        reserved_mode = raw_mode if raw_mode == "federated_shard" else None
        eff_mode = "canopy_only" if raw_mode == "federated_shard" else raw_mode

        raw_max_nodes = canopy_cfg.get("max_nodes", MAX_CANOPY_PER_ORGAN)
        try:
            max_nodes = min(MAX_CANOPY_PER_ORGAN, max(MIN_CANOPY_PER_ORGAN, int(raw_max_nodes)))
        except (TypeError, ValueError):
            max_nodes = MAX_CANOPY_PER_ORGAN

        amb_pol = str(raw_doc.get("ambient_policy") or "proactive").strip().lower()
        if amb_pol not in {"proactive", "explicit_mention_only", "never"}:
            amb_pol = "proactive"

        dname = str(raw_doc.get("display_name") or oid.replace("_", " ").title()).strip()
        return {
            "schema": ORGAN_SCHEMA,
            "organ_id": oid,
            "display_name": dname,
            "version": str(raw_doc.get("version") or "1.0.0"),
            "morphology": str(raw_doc.get("morphology") or "yammerknit_pool").strip(),
            "compartment": comp_norm,
            "compartment_rk": comp_rk,
            "ambient_policy": amb_pol,
            "parent_continent": str(raw_doc.get("parent_continent") or "P0:research-archives-pipelines").strip(),
            "root_path": target.as_posix(),
            "has_manifest": True,
            "canopy": {
                "path": str(canopy_rel) if canopy_rel else None,
                "resolved_path": canopy_resolved.as_posix() if canopy_resolved else None,
                "format": str(canopy_cfg.get("format") or "yammerknit_md"),
                "max_nodes": max_nodes,
            },
            "pool": {
                "mode": eff_mode,
                "reserved_mode": reserved_mode,
                "path": str(pool_rel) if pool_rel else None,
                "resolved_path": pool_resolved.as_posix() if pool_resolved else None,
                "max_inline_clusters": int(pool_cfg.get("max_inline_clusters") or 0),
                "exclude_dirs": sorted(
                    set(DEFAULT_EXCLUDE_DIRS)
                    | {str(x).strip() for x in (pool_cfg.get("exclude_dirs") or []) if str(x).strip()}
                    | {str(x).strip() for x in (exclude_dirs or []) if str(x).strip()}
                ),
            },
            "engage": {
                "adapter": adapter,
                "interior_db": str(interior_rel) if interior_rel else None,
                "resolved_interior_db": interior_resolved.as_posix() if interior_resolved else None,
                "advisory_hint": str(engage_cfg.get("advisory_hint") or f'engage {oid} "<query>"'),
            },
            "soft_eyes": {
                "brain_label": str(se_cfg.get("brain_label") or dname),
                "unit_noun": str(se_cfg.get("unit_noun") or "cards"),
                "sigil": str(se_cfg.get("sigil") or "🧭"),
            },
        }

    # Case B: Zero-config auto-synthesis (NEVER writes organ.json into user's directory!)
    comp_rk = classify_compartment_alias(explicit_compartment or "ordinary")
    if comp_rk >= 2:
        raise OrganError("Refusing restricted compartment organ", code="PRIVACY_VIOLATION")
    comp_norm = RANK_TO_COMPARTMENT[comp_rk]

    if _is_sqlite_file(target):
        skind = _detect_sqlite_organ_kind(target)
        if skind == "lucerna_sqlite":
            oid = slugify_organ_id(explicit_id or "lucerna")
            return {
                "schema": ORGAN_SCHEMA,
                "organ_id": oid,
                "display_name": "Lucerna Research Forest",
                "version": "1.0.0",
                "morphology": "forest",
                "compartment": comp_norm,
                "compartment_rk": comp_rk,
                "ambient_policy": "proactive",
                "parent_continent": "P0:research-archives-pipelines",
                "root_path": target.as_posix(),
                "has_manifest": False,
                "canopy": {"path": None, "resolved_path": None, "format": "yammerknit_md", "max_nodes": MAX_CANOPY_PER_ORGAN},
                "pool": {"mode": "canopy_only", "reserved_mode": None, "path": None, "resolved_path": None, "max_inline_clusters": 0, "exclude_dirs": sorted(DEFAULT_EXCLUDE_DIRS)},
                "engage": {"adapter": "lucerna_sqlite", "interior_db": target.name, "resolved_interior_db": target.as_posix(), "advisory_hint": f'engage {oid} "<query>"'},
                "soft_eyes": {"brain_label": "Papers-Brain", "unit_noun": "ridges", "sigil": "🌲"},
            }
        if skind == "dunbar_sqlite":
            oid = slugify_organ_id(explicit_id or "dunbar")
            return {
                "schema": ORGAN_SCHEMA,
                "organ_id": oid,
                "display_name": "Dunbar People & Correspondence Rolodex",
                "version": "1.0.0",
                "morphology": "rolodex",
                "compartment": "local_only",
                "compartment_rk": 1,
                "ambient_policy": "proactive",
                "parent_continent": "P0:people-communications-relationships",
                "root_path": target.as_posix(),
                "has_manifest": False,
                "canopy": {"path": None, "resolved_path": None, "format": "yammerknit_md", "max_nodes": MAX_DUNBAR_CANOPY_CARDS},
                "pool": {"mode": "canopy_only", "reserved_mode": None, "path": None, "resolved_path": None, "max_inline_clusters": 0, "exclude_dirs": sorted(DEFAULT_EXCLUDE_DIRS)},
                "engage": {"adapter": "dunbar_sqlite", "interior_db": target.name, "resolved_interior_db": target.as_posix(), "advisory_hint": f'engage {oid} "<query>" --audience local'},
                "soft_eyes": {"brain_label": "Rolodex", "unit_noun": "contacts", "sigil": "📇"},
            }
        if skind == "cartridge_sqlite":
            oid = slugify_organ_id(explicit_id or target.stem)
            dname = oid.replace("_", " ").title()
            return {
                "schema": ORGAN_SCHEMA,
                "organ_id": oid,
                "display_name": f"{dname} Cartridge",
                "version": "1.0.0",
                "morphology": "catalog",
                "compartment": comp_norm,
                "compartment_rk": comp_rk,
                "ambient_policy": "proactive",
                "parent_continent": "P0:research-archives-pipelines",
                "root_path": target.as_posix(),
                "has_manifest": False,
                "canopy": {"path": None, "resolved_path": None, "format": "yammerknit_md", "max_nodes": MAX_CANOPY_PER_ORGAN},
                "pool": {"mode": explicit_mode or "canopy_only", "reserved_mode": None, "path": None, "resolved_path": None, "max_inline_clusters": 0, "exclude_dirs": sorted(DEFAULT_EXCLUDE_DIRS)},
                "engage": {"adapter": "cartridge_sqlite", "interior_db": target.name, "resolved_interior_db": target.as_posix(), "advisory_hint": f'engage {oid} "<query>"'},
                "soft_eyes": {"brain_label": dname, "unit_noun": "items", "sigil": "💾"},
            }
        raise OrganError(f"Unrecognized SQLite file (missing clusters/library_metadata/people): {target}", code="INVALID_ORGAN")

    if not target.is_dir():
        raise OrganError(f"Unsupported organ target (expected directory or .sqlite3): {target}", code="INVALID_PATH")

    # Archive Loom vault auto-detection
    al_info = detect_archive_loom_vault(target)
    if al_info is not None:
        vroot, _, _ = al_info
        oid = slugify_organ_id(explicit_id or "archive_loom")
        return {
            "schema": ORGAN_SCHEMA,
            "organ_id": oid,
            "display_name": "Archive Loom Concept Web",
            "version": "1.0.0",
            "morphology": "mycelial_web",
            "compartment": comp_norm,
            "compartment_rk": comp_rk,
            "ambient_policy": "proactive",
            "parent_continent": "P0:research-archives-pipelines",
            "root_path": vroot.as_posix(),
            "has_manifest": False,
            "canopy": {"path": None, "resolved_path": None, "format": "yammerknit_md", "max_nodes": MAX_CANOPY_PER_ORGAN},
            "pool": {
                "mode": explicit_mode or "inline_p3",
                "reserved_mode": None,
                "path": ".",
                "resolved_path": vroot.as_posix(),
                "max_inline_clusters": MAX_ARCHIVE_LOOM_INLINE_CLUSTERS,
                "exclude_dirs": sorted(DEFAULT_EXCLUDE_DIRS),
            },
            "engage": {"adapter": "hot_pool", "interior_db": None, "resolved_interior_db": None, "advisory_hint": f'engage {oid} "<query>"'},
            "soft_eyes": {"brain_label": "YouTube-Brain", "unit_noun": "meshes", "sigil": "🧵"},
        }

    # Generic zero-config living Markdown folder (or folder containing a .sqlite3 cartridge)
    oid = slugify_organ_id(explicit_id or target.name)
    dname = oid.replace("_", " ").title()
    excl = sorted(set(DEFAULT_EXCLUDE_DIRS) | {str(x).strip() for x in (exclude_dirs or []) if str(x).strip()})
    md_count = count_safe_markdown_files(target, exclude_dirs=set(excl), cap=MAX_MARKDOWN_INLINE_FILES + 5)
    norm_pl = normalize_plane(explicit_plane, default="P3") if explicit_plane else None
    if explicit_mode in VALID_ATTACHMENT_MODES:
        eff_mode = str(explicit_mode)
    elif norm_pl == "P_canopy":
        eff_mode = "canopy_only"
    else:
        eff_mode = "inline_p3" if md_count <= MAX_MARKDOWN_INLINE_FILES else "canopy_only"

    return {
        "schema": ORGAN_SCHEMA,
        "organ_id": oid,
        "display_name": dname,
        "version": "1.0.0",
        "morphology": "yammerknit_pool" if eff_mode == "inline_p3" else "markdown_tree",
        "compartment": comp_norm,
        "compartment_rk": comp_rk,
        "ambient_policy": "proactive",
        "parent_continent": "P0:research-archives-pipelines",
        "root_path": target.as_posix(),
        "has_manifest": False,
        "canopy": {"path": None, "resolved_path": None, "format": "yammerknit_md", "max_nodes": compute_canopy_budget(md_count)},
        "pool": {
            "mode": eff_mode,
            "reserved_mode": None,
            "path": ".",
            "resolved_path": target.as_posix(),
            "max_inline_clusters": MAX_SINGLE_INLINE_CLUSTERS if eff_mode == "inline_p3" else 0,
            "exclude_dirs": excl,
        },
        "engage": {
            "adapter": "hot_pool" if eff_mode == "inline_p3" else "markdown_tree",
            "interior_db": None,
            "resolved_interior_db": None,
            "advisory_hint": f'engage {oid} "<query>"',
        },
        "soft_eyes": {"brain_label": dname, "unit_noun": "notes", "sigil": "📂"},
    }


def iter_safe_markdown_files(
    root: Path,
    *,
    exclude_dirs: set[str] | None = None,
    cap: int | None = None,
) -> list[Path]:
    """Iteratively collect safe non-symlink `.md` files under `root`."""
    excl = {d.lower() for d in (exclude_dirs or DEFAULT_EXCLUDE_DIRS)}
    out: list[Path] = []
    if not root.is_dir() or is_link_or_reparse(root):
        return out
    stack = [root]
    while stack:
        cur = stack.pop()
        try:
            entries = sorted(os.scandir(cur), key=lambda e: e.name.lower())
        except OSError:
            continue
        dirs_next: list[Path] = []
        for ent in entries:
            p = Path(ent.path)
            if is_link_or_reparse(p):
                continue
            try:
                is_d = ent.is_dir(follow_symlinks=False)
                is_f = ent.is_file(follow_symlinks=False)
            except OSError:
                continue
            if is_d:
                if ent.name.lower() in excl or ent.name.startswith("."):
                    continue
                dirs_next.append(p)
            elif is_f and ent.name.lower().endswith(".md"):
                out.append(p)
                if cap is not None and len(out) >= cap:
                    return out
        for d in reversed(dirs_next):
            stack.append(d)
    return out


def count_safe_markdown_files(root: Path, *, exclude_dirs: set[str] | None = None, cap: int = 5000) -> int:
    return len(iter_safe_markdown_files(root, exclude_dirs=exclude_dirs, cap=cap))


def check_organ_health(target_path: Path) -> dict[str, Any]:
    """Passive `organ-check` validator (zero execution, zero mutations)."""
    errors: list[str] = []
    warnings: list[str] = []
    descriptor: dict[str, Any] | None = None
    try:
        descriptor = load_and_validate_organ_manifest(target_path)
    except OrganError as exc:
        errors.append(f"{exc.code}: {exc}")
        return {"ok": False, "path": str(target_path), "errors": errors, "warnings": warnings, "descriptor": None}

    if descriptor.get("pool", {}).get("reserved_mode") == "federated_shard":
        warnings.append("pool.mode='federated_shard' is reserved for Stage 2a; running as 'canopy_only' in v2.0.")
    can_p = descriptor["canopy"].get("resolved_path")
    if can_p and not Path(can_p).exists():
        errors.append(f"Declared canopy.path does not exist: {can_p}")
    int_p = descriptor["engage"].get("resolved_interior_db")
    if int_p:
        ip = Path(int_p)
        if not ip.is_file():
            errors.append(f"Declared engage.interior_db does not exist: {int_p}")
        elif descriptor["engage"]["adapter"] == "cartridge_sqlite":
            try:
                con = _open_cartridge_ro(ip)
                con.close()
            except Exception as exc:
                errors.append(f"Unreadable cartridge_sqlite interior DB: {exc}")
    return {
        "ok": len(errors) == 0,
        "organ_id": descriptor["organ_id"],
        "path": descriptor["root_path"],
        "has_manifest": descriptor["has_manifest"],
        "compartment": descriptor["compartment"],
        "mode": descriptor["pool"]["mode"],
        "adapter": descriptor["engage"]["adapter"],
        "errors": errors,
        "warnings": warnings,
        "descriptor": descriptor,
    }


# ---------------------------------------------------------------------------
# `novarag-registry/v2` Management (System Mounts vs Plugged Organs)
# ---------------------------------------------------------------------------

def default_registry_path(estate_root: Path) -> Path:
    return estate_root / "memory" / "novarag" / "registry.json"


def load_registry_v2(registry_path: Path) -> dict[str, Any]:
    """Read v1 or v2 `registry.json` cleanly without mutating or losing native system mounts."""
    if not registry_path.is_file():
        return {
            "schema": REGISTRY_V2_SCHEMA,
            "mounts": [],
            "organs": [],
            "disabled_auto_mounts": [],
            "wiki_compartment_overrides": {},
            "static_doorway_stubs": [],
        }
    try:
        data = json.loads(registry_path.read_text(encoding="utf-8-sig"))
        if not isinstance(data, dict):
            data = {}
    except (OSError, ValueError):
        data = {}
    out = dict(data)
    out.setdefault("schema", REGISTRY_V2_SCHEMA)
    if not isinstance(out.get("mounts"), list):
        out["mounts"] = []
    if not isinstance(out.get("organs"), list):
        out["organs"] = []
    if not isinstance(out.get("disabled_auto_mounts"), list):
        out["disabled_auto_mounts"] = []
    return out


def is_system_plane_mount(entry: dict[str, Any]) -> bool:
    if not isinstance(entry, dict):
        return True
    if entry.get("system_plane") is True:
        return True
    mid = str(entry.get("id") or "").strip().lower()
    return mid in SYSTEM_MOUNT_IDS


def list_registry_organs(
    registry: dict[str, Any],
    *,
    estate_root: Path | None = None,
) -> list[dict[str, Any]]:
    """Return user/external organs from top-level `"organs"` + legacy non-system `"mounts"` (`ARCH2-05`).

    Internal native system plane mounts (`doorways_*`, `wiki_*`, `continuity_*`, `trance_*`,
    `worldline_*`, `commonplace_local`, `lucerna_dossiers`) are NEVER exposed as user organs.
    """
    organs: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    seen_paths: set[str] = set()

    def _norm_path(raw: str) -> str:
        if not raw:
            return ""
        p = Path(raw).expanduser()
        if estate_root is not None and not p.is_absolute():
            p = estate_root / p
        return p.resolve(strict=False).as_posix().lower()

    for raw_list, source_kind in ((registry.get("organs") or [], "organs"), (registry.get("mounts") or [], "legacy_mount")):
        for item in raw_list:
            if not isinstance(item, dict):
                continue
            if source_kind == "legacy_mount" and is_system_plane_mount(item):
                continue
            if item.get("enabled", True) is False:
                continue
            raw_p = str(item.get("path") or item.get("root") or "").strip()
            oid = slugify_organ_id(str(item.get("organ_id") or item.get("id") or Path(raw_p).stem or "organ"))
            pkey = _norm_path(raw_p)
            if oid in seen_ids or (pkey and pkey in seen_paths):
                continue
            seen_ids.add(oid)
            if pkey:
                seen_paths.add(pkey)
            rec = dict(item)
            rec["organ_id"] = oid
            rec["id"] = oid
            rec["path"] = raw_p
            rec.setdefault("compartment", "ordinary")
            rec.setdefault("enabled", True)
            rec["_registry_source"] = source_kind
            organs.append(rec)
    return organs


def plug_organ(
    estate_root: Path,
    raw_path: str,
    *,
    organ_id: str | None = None,
    compartment: str | None = None,
    plane: str | None = None,
    mode: str | None = None,
    exclude_dirs: list[str] | None = None,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """Plug an organ (directory, `organ.json` bundle, Archive Loom, Lucerna, Dunbar, or Cartridge) into `registry.json` (`novarag-registry/v2`)."""
    raw_s = str(raw_path or "").strip()
    if not raw_s:
        raise OrganError("Organ path is required", code="INVALID_PATH")
    raw_p = Path(raw_s).expanduser()
    lexical_p = raw_p if raw_p.is_absolute() else (estate_root / raw_p)
    desc = load_and_validate_organ_manifest(
        lexical_p,
        explicit_id=organ_id,
        explicit_compartment=compartment,
        explicit_plane=plane,
        explicit_mode=mode,
        exclude_dirs=exclude_dirs,
    )
    if organ_id:
        oid = slugify_organ_id(organ_id)
    elif desc["engage"]["adapter"] == "hot_pool" and detect_archive_loom_vault(lexical_p) is not None:
        # Avoid clobbering an existing primary `archive_loom` pointing to a DIFFERENT vault path!
        existing_al_paths = set()
        for item in list_registry_organs(load_registry_v2(registry_path or default_registry_path(estate_root)), estate_root=estate_root):
            if item["organ_id"] == "archive_loom" and item.get("path"):
                existing_al_paths.add(Path(str(item["path"])).resolve(strict=False).as_posix().lower())
        for cand in (estate_root / "archive", estate_root / "archive" / "Archive Loom"):
            al = detect_archive_loom_vault(cand)
            if al is not None:
                existing_al_paths.add(al[0].as_posix().lower())
        norm_self = desc["root_path"].lower()
        if existing_al_paths and norm_self not in existing_al_paths:
            oid = slugify_organ_id(f"archive_loom_{lexical_p.name}")
            desc["organ_id"] = oid
        else:
            oid = desc["organ_id"]
    else:
        oid = desc["organ_id"]
    reg_p = registry_path or default_registry_path(estate_root)
    reg = load_registry_v2(reg_p)
    reg["schema"] = REGISTRY_V2_SCHEMA
    norm_root = desc["root_path"].lower()
    inferred_kind = (
        "archive_loom"
        if detect_archive_loom_vault(Path(desc["root_path"])) is not None
        else ("sqlite_shard" if Path(desc["root_path"]).is_file() else "markdown_dir")
    )

    new_entry = {
        "organ_id": oid,
        "id": oid,
        "display_name": desc["display_name"],
        "path": desc["root_path"],
        "root": desc["root_path"],
        "kind": inferred_kind,
        "morphology": desc["morphology"],
        "attachment_mode": desc["pool"]["mode"],
        "plane": "P3" if desc["pool"]["mode"] == "inline_p3" else "P_canopy",
        "compartment": desc["compartment"],
        "engage_adapter": desc["engage"]["adapter"],
        "brain_label": desc["soft_eyes"]["brain_label"],
        "unit_noun": desc["soft_eyes"]["unit_noun"],
        "parent_continent": desc["parent_continent"],
        "exclude_dirs": desc["pool"]["exclude_dirs"],
        "enabled": True,
        "has_manifest": desc["has_manifest"],
        "added_at": utc_now(),
    }

    updated_organs: list[dict[str, Any]] = []
    replaced = False
    for existing in reg.get("organs") or []:
        if not isinstance(existing, dict):
            continue
        e_oid = slugify_organ_id(str(existing.get("organ_id") or existing.get("id") or ""))
        e_path = str(existing.get("path") or existing.get("root") or "").strip().lower()
        if e_oid == oid or (e_path and e_path == norm_root):
            updated_organs.append(new_entry)
            replaced = True
        else:
            updated_organs.append(existing)
    if not replaced:
        updated_organs.append(new_entry)
    reg["organs"] = updated_organs

    # Remove from disabled_auto_mounts if re-plugging
    disabled = [
        x for x in (reg.get("disabled_auto_mounts") or [])
        if slugify_organ_id(str(x)) != oid
    ]
    reg["disabled_auto_mounts"] = disabled
    reg["updated_at"] = utc_now()
    _atomic_write_json(reg_p, reg)

    return {
        "schema": "nova-novarag-plug/v2",
        "ok": True,
        "action": "updated" if replaced else "plugged",
        "organ_id": oid,
        "organ": new_entry,
        "mount": new_entry,
        "descriptor": desc,
        "registry_path": reg_p.as_posix(),
    }


def unplug_organ(
    estate_root: Path,
    target: str,
    *,
    registry_path: Path | None = None,
) -> dict[str, Any]:
    """Unplug a plugged or auto-discovered external organ without touching internal native system planes."""
    tgt = str(target or "").strip()
    if not tgt:
        raise OrganError("Target organ_id or path is required", code="INVALID_PATH")
    tgt_oid = slugify_organ_id(tgt)
    tgt_path_low = (
        Path(tgt).expanduser().resolve(strict=False).as_posix().lower()
        if ("/" in tgt or "\\" in tgt or Path(tgt).exists())
        else ""
    )
    if tgt_oid in SYSTEM_MOUNT_IDS:
        raise OrganError(f"Refusing to unplug internal system plane '{tgt_oid}'", code="SYSTEM_PLANE_PROTECTED")

    reg_p = registry_path or default_registry_path(estate_root)
    reg = load_registry_v2(reg_p)
    reg["schema"] = REGISTRY_V2_SCHEMA

    removed_ids: list[str] = []
    kept_organs: list[dict[str, Any]] = []
    for item in reg.get("organs") or []:
        if not isinstance(item, dict):
            continue
        oid = slugify_organ_id(str(item.get("organ_id") or item.get("id") or ""))
        ep = str(item.get("path") or item.get("root") or "").strip().lower()
        if oid == tgt_oid or (tgt_path_low and ep == tgt_path_low):
            removed_ids.append(oid)
        else:
            kept_organs.append(item)
    reg["organs"] = kept_organs

    # Also remove matching non-system legacy mount entry (NEVER touching SYSTEM_MOUNT_IDS!)
    kept_mounts: list[dict[str, Any]] = []
    for item in reg.get("mounts") or []:
        if not isinstance(item, dict):
            continue
        if is_system_plane_mount(item):
            kept_mounts.append(item)
            continue
        oid = slugify_organ_id(str(item.get("organ_id") or item.get("id") or ""))
        ep = str(item.get("path") or item.get("root") or "").strip().lower()
        if oid == tgt_oid or (tgt_path_low and ep == tgt_path_low):
            removed_ids.append(oid)
        else:
            kept_mounts.append(item)
    reg["mounts"] = kept_mounts

    # If unplugging an auto-discovered reference organ (by id OR path), record in disabled_auto_mounts
    disabled = {slugify_organ_id(str(x)) for x in (reg.get("disabled_auto_mounts") or []) if str(x).strip()}
    auto_disabled = False
    _auto_organ_ids = {
        "archive_loom",
        "lucerna",
        "dunbar",
        "omnara_research",
        "praxis_ledger",
        "project_records",
        "pursuits",
    }
    if tgt_oid in _auto_organ_ids:
        disabled.add(tgt_oid)
        auto_disabled = True
    elif tgt_path_low:
        for cand in (estate_root / "archive", estate_root / "archive" / "Archive Loom"):
            al = detect_archive_loom_vault(cand)
            if al is not None and al[0].as_posix().lower() == tgt_path_low:
                disabled.add("archive_loom")
                auto_disabled = True
                break
    if "archive_loom" in removed_ids:
        disabled.add("archive_loom")
        auto_disabled = True
    reg["disabled_auto_mounts"] = sorted(disabled)
    reg["updated_at"] = utc_now()
    _atomic_write_json(reg_p, reg)

    return {
        "schema": "nova-novarag-unplug/v2",
        "ok": True,
        "target": tgt,
        "removed": sorted(set(removed_ids)),
        "removed_count": len(set(removed_ids)),
        "auto_discovery_disabled": auto_disabled,
        "disabled_auto_mounts": reg["disabled_auto_mounts"],
        "registry_path": reg_p.as_posix(),
    }


def list_organs_status(
    estate_root: Path,
    *,
    registry_path: Path | None = None,
    derived_dir: Path | None = None,
    lucerna_db_path: Path | None = None,
    dunbar_db_path: Path | None = None,
) -> dict[str, Any]:
    """List external/plugged + auto-discovered organs (`mounts` verb) without exposing system planes."""
    reg_p = registry_path or default_registry_path(estate_root)
    reg = load_registry_v2(reg_p)
    disabled = {slugify_organ_id(str(x)) for x in (reg.get("disabled_auto_mounts") or []) if str(x).strip()}
    entries: list[dict[str, Any]] = []
    seen_ids: set[str] = set()

    for item in list_registry_organs(reg, estate_root=estate_root):
        oid = item["organ_id"]
        seen_ids.add(oid)
        raw_p = str(item.get("path") or item.get("root") or "")
        p = Path(raw_p).expanduser() if raw_p else None
        if p is not None and not p.is_absolute():
            p = estate_root / p
        exists = bool(p is not None and p.exists())
        inferred_kind = str(item.get("kind") or "")
        if not inferred_kind:
            if p is not None and detect_archive_loom_vault(p) is not None:
                inferred_kind = "archive_loom"
            elif p is not None and p.suffix.lower() in {".sqlite", ".sqlite3", ".db"}:
                inferred_kind = "sqlite_shard"
            else:
                inferred_kind = "markdown_dir"
        entries.append(
            {
                "organ_id": oid,
                "id": oid,
                "display_name": item.get("display_name") or oid.replace("_", " ").title(),
                "path": p.resolve(strict=False).as_posix() if p is not None else raw_p,
                "kind": inferred_kind,
                "morphology": item.get("morphology") or "yammerknit_pool",
                "attachment_mode": item.get("attachment_mode") or ("inline_p3" if normalize_plane(item.get("plane"), default="P3") == "P3" else "canopy_only"),
                "plane": normalize_plane(item.get("plane"), default="P3"),
                "compartment": item.get("compartment") or "ordinary",
                "engage_adapter": item.get("engage_adapter") or "hot_pool",
                "status": "active" if exists else "detached",
                "exists": exists,
                "auto_discovered": bool(item.get("auto_discovered", False)),
            }
        )

    # Auto-discovered Archive Loom
    if "archive_loom" not in seen_ids and "archive_loom" not in disabled:
        for cand in (estate_root / "archive", estate_root / "archive" / "Archive Loom"):
            al = detect_archive_loom_vault(cand)
            if al is not None:
                seen_ids.add("archive_loom")
                entries.append(
                    {
                        "organ_id": "archive_loom",
                        "id": "archive_loom",
                        "display_name": "Archive Loom Concept Web",
                        "path": al[0].as_posix(),
                        "kind": "archive_loom",
                        "morphology": "mycelial_web",
                        "attachment_mode": "inline_p3",
                        "plane": "P3",
                        "compartment": "ordinary",
                        "engage_adapter": "hot_pool",
                        "status": "active",
                        "exists": True,
                        "auto_discovered": True,
                    }
                )
                break

    # Auto-discovered Lucerna
    if "lucerna" not in seen_ids and "lucerna" not in disabled:
        ldb = resolve_lucerna_db_path(estate_root, explicit=lucerna_db_path)
        if ldb is not None and ldb.is_file():
            seen_ids.add("lucerna")
            entries.append(
                {
                    "organ_id": "lucerna",
                    "id": "lucerna",
                    "display_name": "Lucerna Research Forest",
                    "path": ldb.as_posix(),
                    "kind": "sqlite_shard",
                    "morphology": "forest",
                    "attachment_mode": "canopy_only",
                    "plane": "P_canopy",
                    "compartment": "ordinary",
                    "engage_adapter": "lucerna_sqlite",
                    "status": "active",
                    "exists": True,
                    "auto_discovered": True,
                }
            )

    # Auto-discovered Dunbar (reported strictly as category metadata, zero DB reads!)
    if "dunbar" not in seen_ids and "dunbar" not in disabled:
        ddb = resolve_dunbar_db_path(estate_root, explicit=dunbar_db_path)
        if ddb is not None and ddb.is_file():
            seen_ids.add("dunbar")
            entries.append(
                {
                    "organ_id": "dunbar",
                    "id": "dunbar",
                    "display_name": "Dunbar People & Correspondence Rolodex",
                    "path": ddb.as_posix(),
                    "kind": "sqlite_shard",
                    "morphology": "rolodex",
                    "attachment_mode": "stub_only",
                    "plane": "P_canopy",
                    "compartment": "local_only",
                    "engage_adapter": "dunbar_sqlite",
                    "status": "active",
                    "exists": True,
                    "auto_discovered": True,
                }
            )

    # Auto-discovered Omnara Research & Dossiers (strictly inside estate_root or explicit registry extra_research_roots)
    if "omnara_research" not in seen_ids and "omnara_research" not in disabled:
        rroots = resolve_research_roots(estate_root, registry=reg)
        if rroots:
            seen_ids.add("omnara_research")
            entries.append(
                {
                    "organ_id": "omnara_research",
                    "id": "omnara_research",
                    "display_name": "Omnara Research & Dossiers",
                    "path": rroots[0].as_posix(),
                    "kind": "research_dossiers",
                    "morphology": "dossier_atlas",
                    "attachment_mode": "canopy_only",
                    "plane": "P_canopy",
                    "compartment": "ordinary",
                    "engage_adapter": "omnara_dossiers",
                    "status": "active",
                    "exists": True,
                    "auto_discovered": True,
                }
            )

    # Auto-discovered Praxis Mine Ledger (SQLite store OR standalone praxis-mine folders inside resolved research roots)
    if "praxis_ledger" not in seen_ids and "praxis_ledger" not in disabled:
        pdb = resolve_praxis_db_path(estate_root)
        praxis_folder_hit = None
        if pdb is None:
            for rr in resolve_research_roots(estate_root, registry=reg):
                try:
                    for ent in os.scandir(rr):
                        if not ent.name.startswith(".") and _is_praxis_folder_name(ent.name):
                            dp = Path(ent.path)
                            if dp.is_dir() and not is_link_or_reparse(dp):
                                if any((dp / af).is_file() and not is_link_or_reparse(dp / af) for af in _PRAXIS_FOLDER_ANCHORS):
                                    praxis_folder_hit = dp
                                    break
                except OSError:
                    continue
                if praxis_folder_hit is not None:
                    break
        if (pdb is not None and pdb.is_file()) or praxis_folder_hit is not None:
            seen_ids.add("praxis_ledger")
            entries.append(
                {
                    "organ_id": "praxis_ledger",
                    "id": "praxis_ledger",
                    "display_name": "Praxis Mine Ledger",
                    "path": (pdb or praxis_folder_hit).as_posix(),
                    "kind": "sqlite_shard" if pdb is not None else "research_dossiers",
                    "morphology": "decision_ledger",
                    "attachment_mode": "canopy_only",
                    "plane": "P_canopy",
                    "compartment": "ordinary",
                    "engage_adapter": "datameistro_sqlite",
                    "status": "active",
                    "exists": True,
                    "auto_discovered": True,
                }
            )

    # Auto-discovered Project Records & Architecture Ledger (strictly local_only; zero interior reads!)
    if "project_records" not in seen_ids and "project_records" not in disabled:
        pr_root = resolve_project_records_root(estate_root)
        arch_root = resolve_architecture_root(estate_root)
        if (pr_root is not None and pr_root.is_dir()) or (arch_root is not None and arch_root.is_dir()):
            seen_ids.add("project_records")
            entries.append(
                {
                    "organ_id": "project_records",
                    "id": "project_records",
                    "display_name": "Project Control & Architecture Ledger",
                    "path": (pr_root or arch_root).as_posix(),
                    "kind": "project_records",
                    "morphology": "project_ledger",
                    "attachment_mode": "stub_only",
                    "plane": "P_canopy",
                    "compartment": "local_only",
                    "engage_adapter": "project_records",
                    "status": "active",
                    "exists": True,
                    "auto_discovered": True,
                }
            )

    # Auto-discovered Pursuits & Skill Growth Ledger (strictly local_only; zero interior reads!)
    if "pursuits" not in seen_ids and "pursuits" not in disabled:
        ps_db = resolve_pursuits_db_path(estate_root)
        if ps_db is not None and ps_db.is_file():
            seen_ids.add("pursuits")
            entries.append(
                {
                    "organ_id": "pursuits",
                    "id": "pursuits",
                    "display_name": "Striving Pursuits & Skill Growth",
                    "path": ps_db.as_posix(),
                    "kind": "sqlite_shard",
                    "morphology": "pursuit_ledger",
                    "attachment_mode": "stub_only",
                    "plane": "P_canopy",
                    "compartment": "local_only",
                    "engage_adapter": "datameistro_sqlite",
                    "status": "active",
                    "exists": True,
                    "auto_discovered": True,
                }
            )

    return {
        "schema": "nova-novarag-mounts/v2",
        "ok": True,
        "estate_root": estate_root.as_posix(),
        "registry_path": reg_p.as_posix(),
        "count": len(entries),
        "organs": entries,
        "mounts": entries,  # Legacy key alias for smooth v1->v2 tooling transition
        "disabled_auto_mounts": sorted(disabled),
    }


def plan_organ_attachments(
    organ_specs: list[dict[str, Any]],
    *,
    cluster_counts_by_organ: dict[str, int],
) -> dict[str, dict[str, Any]]:
    """Enforce `M_inline <= 3`, `sum N_inline <= 4,500`, single-organ caps, and global `P_canopy <= 250`."""
    # Sort so archive_loom gets first inline priority, then smallest deterministic organ_id
    ordered = sorted(
        organ_specs,
        key=lambda o: (0 if o["organ_id"] == "archive_loom" else 1, o["organ_id"]),
    )
    inline_count = 0
    inline_clusters_sum = 0
    plan: dict[str, dict[str, Any]] = {}

    for o in ordered:
        oid = o["organ_id"]
        req_mode = str(o.get("attachment_mode") or "canopy_only")
        n_items = int(cluster_counts_by_organ.get(oid, 0))
        grad_reason: str | None = None
        eff_mode = req_mode
        if req_mode == "inline_p3":
            single_cap = MAX_ARCHIVE_LOOM_INLINE_CLUSTERS if oid == "archive_loom" else MAX_SINGLE_INLINE_CLUSTERS
            if n_items > single_cap:
                eff_mode = "canopy_only"
                grad_reason = f"graduated_to_canopy:single_organ_cap({n_items}>{single_cap})"
            elif inline_count >= MAX_INLINE_ORGANS:
                eff_mode = "canopy_only"
                grad_reason = f"graduated_to_canopy:max_inline_organs({inline_count}>={MAX_INLINE_ORGANS})"
            elif (inline_clusters_sum + n_items) > MAX_INLINE_CLUSTERS_TOTAL:
                eff_mode = "canopy_only"
                grad_reason = f"graduated_to_canopy:total_inline_budget({inline_clusters_sum}+{n_items}>{MAX_INLINE_CLUSTERS_TOTAL})"
            else:
                inline_count += 1
                inline_clusters_sum += n_items

        canopy_budget = 0 if eff_mode in {"inline_p3", "stub_only"} else compute_canopy_budget(n_items)
        plan[oid] = {
            "organ_id": oid,
            "requested_mode": req_mode,
            "effective_mode": eff_mode,
            "canopy_budget": canopy_budget,
            "graduation_reason": grad_reason,
            "item_count": n_items,
        }

    # Global P_canopy <= 250 enforcement
    total_can = sum(p["canopy_budget"] for p in plan.values())
    if total_can > MAX_CANOPY_GLOBAL:
        scale = MAX_CANOPY_GLOBAL / float(total_can)
        for p in plan.values():
            if p["canopy_budget"] > 0:
                p["canopy_budget"] = max(MIN_CANOPY_PER_ORGAN, int(math.floor(p["canopy_budget"] * scale)))
    return plan


# ---------------------------------------------------------------------------
# Reference Organ Path Resolvers
# ---------------------------------------------------------------------------

def resolve_lucerna_db_path(estate_root: Path, *, explicit: Path | str | None = None) -> Path | None:
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    env_p = os.environ.get("NOVA_LUCERNA_DB", "").strip()
    if env_p:
        cands.append(Path(env_p))
    cands.extend(
        [
            estate_root / "knowledge" / "lucerna" / "workspace.sqlite3",
            estate_root.parent / "Research" / "Lucerna" / "workspace.sqlite3",
        ]
    )
    for c in cands:
        if c.is_file() and not is_link_or_reparse(c):
            return c.resolve()
    return None


def resolve_dunbar_db_path(estate_root: Path, *, explicit: Path | str | None = None) -> Path | None:
    cands: list[Path] = []
    if explicit:
        cands.append(Path(explicit))
    env_p = os.environ.get("DUNBAR_STORE", "").strip()
    if env_p:
        cands.append(Path(env_p))
    cands.append(estate_root / "memory" / "dunbar" / "people.sqlite3")
    for c in cands:
        if c.is_file() and not is_link_or_reparse(c):
            return c.resolve()
    return None


def resolve_research_roots(
    estate_root: Path,
    *,
    explicit: list[Path | str] | None = None,
    registry: dict[str, Any] | None = None,
) -> list[Path]:
    """Resolve research dossier roots strictly inside `estate_root / 'research'` unless explicitly configured.

    NEVER crawls `estate_root.parent / 'Research'` automatically on customer/portable installs; extra
    outside-estate roots require explicit `explicit` args or explicit `registry['extra_research_roots']`.
    """
    cands: list[Path] = []
    if explicit:
        cands.extend(Path(x) for x in explicit if x)
    else:
        cands.append(estate_root / "research")
        if isinstance(registry, dict):
            for raw_extra in registry.get("extra_research_roots") or []:
                s = str(raw_extra or "").strip()
                if s:
                    ep = Path(s).expanduser()
                    cands.append(ep if ep.is_absolute() else (estate_root / ep))
    out: list[Path] = []
    seen: set[str] = set()
    for c in cands:
        if c.is_dir() and not is_link_or_reparse(c) and not has_link_or_reparse_in_chain(c):
            rp = c.resolve()
            key = os.path.normcase(str(rp))
            if key not in seen:
                seen.add(key)
                out.append(rp)
    return out


def resolve_praxis_db_path(estate_root: Path, *, explicit: Path | str | None = None) -> Path | None:
    cands = [Path(explicit)] if explicit else [estate_root / "research" / "praxis-ledger" / "stores" / "praxis_mine.sqlite"]
    for c in cands:
        if c.is_file() and not is_link_or_reparse(c) and not has_link_or_reparse_in_chain(c):
            return c.resolve()
    return None


def resolve_project_records_root(estate_root: Path, *, explicit: Path | str | None = None) -> Path | None:
    cands = [Path(explicit)] if explicit else [estate_root / "projects" / "project-records"]
    for c in cands:
        if c.is_dir() and not is_link_or_reparse(c) and not has_link_or_reparse_in_chain(c):
            return c.resolve()
    return None


def resolve_architecture_root(estate_root: Path, *, explicit: Path | str | None = None) -> Path | None:
    cands = [Path(explicit)] if explicit else [estate_root / "projects" / "architecture"]
    for c in cands:
        if c.is_dir() and not is_link_or_reparse(c) and not has_link_or_reparse_in_chain(c):
            return c.resolve()
    return None


def resolve_pursuits_db_path(estate_root: Path, *, explicit: Path | str | None = None) -> Path | None:
    cands = [Path(explicit)] if explicit else [estate_root / "memory" / "pursuits" / "skill_growth_completions.sqlite"]
    for c in cands:
        if c.is_file() and not is_link_or_reparse(c) and not has_link_or_reparse_in_chain(c):
            return c.resolve()
    return None


# ---------------------------------------------------------------------------
# Tier-2 Deterministic Morphology Compilers (Rule-of-Three + Living Markdown + Cartridge)
# ---------------------------------------------------------------------------

def _tfidf_top_terms(docs: list[str], top_k: int = 8) -> list[str]:
    """Pure-stdlib fast TF-IDF keyword extraction for untagged sub-clusters."""
    tf: Counter[str] = Counter()
    df: Counter[str] = Counter()
    for text in docs:
        toks = [t.lower() for t in TOKEN_RE.findall(text or "") if len(t) >= 3 and t.lower() not in STOPWORDS and not t.isdigit()]
        tf.update(toks)
        df.update(set(toks))
    n_docs = max(1, len(docs))
    scored = []
    for tok, cnt in tf.items():
        if cnt < 2 and n_docs >= 5:
            continue
        idf = math.log((1.0 + n_docs) / (1.0 + df[tok])) + 1.0
        scored.append((cnt * idf, tok))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [t for _, t in scored[:top_k]]


def _parse_lucerna_atlas_overlay(wiki_root: Path | None) -> tuple[dict[str, str], int | None]:
    """Optional Tier-3 editorial overlay from `Our Wiki/Notes/Lucerna Forest Atlas.md` (never gates Tier-2!)."""
    if wiki_root is None:
        return {}, None
    atlas_p = wiki_root / "Notes" / "Lucerna Forest Atlas.md"
    if not atlas_p.is_file() or is_link_or_reparse(atlas_p):
        return {}, None
    try:
        raw = atlas_p.read_text(encoding="utf-8-sig", errors="replace")
    except OSError:
        return {}, None
    atlas_doc_count: int | None = None
    m_cnt = re.search(r"(\d[\d,]{2,5})\s+(?:retained\s+)?(?:documents|papers|sources)", raw, re.I)
    if m_cnt:
        try:
            atlas_doc_count = int(m_cnt.group(1).replace(",", ""))
        except ValueError:
            atlas_doc_count = None
    notes_by_ridge: dict[str, str] = {}
    cur_key: str | None = None
    buf: list[str] = []
    for ln in raw.splitlines():
        m_h = re.match(r"^#{2,3}\s+.*?(Ridge\s+[IVX]+)\b(.*)$", ln, re.I)
        if m_h:
            if cur_key and buf:
                notes_by_ridge[cur_key] = _clean_prose(" ".join(buf), 220)
            cur_key = m_h.group(1).lower()
            buf = []
        elif cur_key and ln.strip() and not ln.strip().startswith("#"):
            buf.append(ln.strip())
    if cur_key and buf:
        notes_by_ridge[cur_key] = _clean_prose(" ".join(buf), 220)
    return notes_by_ridge, atlas_doc_count


def compile_lucerna_canopy(
    lucerna_db_path: Path,
    *,
    novarag_home: Path,
    wiki_root: Path | None = None,
    organ_id: str = "lucerna",
    max_canopy: int = MAX_CANOPY_PER_ORGAN,
) -> dict[str, Any]:
    """<500 ms deterministic Tier-2 Lucerna Forest compiler (`ARCH2-06`).

    Reads ONLY `library_metadata`, `research_collections`, `collection_documents`,
    `catalogue_overrides`, `library_discovery`, and `research_dossiers` — NEVER touching
    `documents` or `documents.body`!
    """
    t0 = time.perf_counter()
    if not lucerna_db_path.is_file() or is_link_or_reparse(lucerna_db_path):
        return {
            "ok": False,
            "organ_id": organ_id,
            "organ_status": "detached",
            "total_docs": 0,
            "canopy_count": 0,
            "gate_path": None,
            "canopy_dir": None,
            "organ_row": {
                "organ_id": organ_id,
                "display_name": "Lucerna Research Forest",
                "brain_label": "Papers-Brain",
                "unit_noun": "ridges",
                "morphology": "forest",
                "attachment_mode": "canopy_only",
                "compartment": "ordinary",
                "compartment_rk": 0,
                "parent_continent": "P0:research-archives-pipelines",
                "item_count": 0,
                "canopy_count": 0,
                "inline_count": 0,
                "engage_adapter": "lucerna_sqlite",
                "engage_hint": f'engage {organ_id} "<query>"',
                "organ_status": "detached",
                "source_fingerprint": None,
                "updated_at": utc_now(),
            },
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    # WAL-safe read-only connection (NEVER immutable=1 on live WAL DB!)
    conn = sqlite3.connect(f"{lucerna_db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("PRAGMA trusted_schema = OFF;")
        conn.execute("PRAGMA busy_timeout = 2000;")

        # 1. Total docs & metadata map (fast: ~23 ms on 2,950 docs; ZERO `documents.body` reads!)
        meta_by_doc: dict[str, tuple[str, str]] = {}
        for r in conn.execute("SELECT document_id, title, summary FROM library_metadata"):
            meta_by_doc[str(r["document_id"])] = (str(r["title"] or ""), str(r["summary"] or ""))
        total_docs = len(meta_by_doc)

        # 2. Collections + membership
        cols_info: list[dict[str, Any]] = []
        col_docs: dict[str, list[str]] = defaultdict(list)
        for r in conn.execute("SELECT collection_id, document_id FROM collection_documents"):
            col_docs[str(r["collection_id"])].append(str(r["document_id"]))
        for r in conn.execute("SELECT id, title, description FROM research_collections ORDER BY title ASC"):
            cid = str(r["id"])
            dids = col_docs.get(cid, [])
            cols_info.append(
                {
                    "id": cid,
                    "title": str(r["title"] or cid),
                    "description": str(r["description"] or ""),
                    "doc_ids": dids,
                    "doc_count": len(dids),
                }
            )

        # 3. Research dossiers (all 6 ridges)
        dossiers: list[dict[str, Any]] = []
        try:
            for r in conn.execute("SELECT id, body, revision FROM research_dossiers ORDER BY id ASC"):
                try:
                    bd = json.loads(str(r["body"] or "{}"))
                except ValueError:
                    continue
                if not isinstance(bd, dict):
                    continue
                dids = bd.get("document_ids") or bd.get("documents") or []
                claims_raw = bd.get("claims") or []
                claim_snippets: list[str] = []
                for c in claims_raw[:4]:
                    if isinstance(c, dict):
                        txt = str(c.get("claim") or c.get("statement") or c.get("text") or c.get("title") or "").strip()
                    else:
                        txt = str(c or "").strip()
                    if txt:
                        claim_snippets.append(_clean_prose(txt, 140))
                dossiers.append(
                    {
                        "id": str(r["id"]),
                        "title": str(bd.get("title") or r["id"]).strip(),
                        "question": _clean_prose(str(bd.get("question") or ""), 240),
                        "claims": claim_snippets,
                        "doc_count": len(dids),
                        "revision": int(r["revision"] or 0),
                    }
                )
        except sqlite3.OperationalError:
            dossiers = []

        # 4. Subject / subtopic labels from catalogue_overrides + library_discovery
        #    (Strictly scoped to mega-collection docs so cold HDD avoids scanning non-mega discovery payloads!)
        mega_doc_ids = {did for c in cols_info if c["doc_count"] >= 200 for did in c["doc_ids"]}
        doc_subjects: dict[str, list[str]] = defaultdict(list)
        doc_subtopics: dict[str, list[str]] = defaultdict(list)

        def _ingest_taxonomy_body(did: str, bstr: Any) -> None:
            try:
                bd = json.loads(str(bstr or "{}"))
            except ValueError:
                return
            if not isinstance(bd, dict):
                return
            for item in (bd.get("subjects") or []):
                lbl = (
                    str(item.get("label") or "").strip()
                    if isinstance(item, dict) and str(item.get("basis") or "").lower() != "not-assessed"
                    else (str(item or "").strip() if not isinstance(item, dict) else "")
                )
                if lbl and "not assessed" not in lbl.lower() and lbl not in doc_subjects[did]:
                    doc_subjects[did].append(lbl)
            for field in ("subtopics", "methods"):
                for item in (bd.get(field) or []):
                    lbl = (
                        str(item.get("label") or "").strip()
                        if isinstance(item, dict) and str(item.get("basis") or "").lower() != "not-assessed"
                        else (str(item or "").strip() if not isinstance(item, dict) else "")
                    )
                    if lbl and "not assessed" not in lbl.lower() and lbl not in doc_subtopics[did]:
                        doc_subtopics[did].append(lbl)

        if mega_doc_ids:
            try:
                for did, bstr in conn.execute("SELECT document_id, body FROM catalogue_overrides"):
                    s_did = str(did)
                    if s_did in mega_doc_ids:
                        _ingest_taxonomy_body(s_did, bstr)
            except sqlite3.OperationalError:
                pass
            try:
                # Fetch C-level json_extract labels for ALL mega docs (`P2-D2`) so subtopics[0] enriches
                # even docs whose catalogue_overrides only carried a coarse umbrella subject!
                for did, s0, sb0, s1, sb1, st0, stb0, st1, stb1 in conn.execute(
                    "SELECT document_id, "
                    "json_extract(body, '$.subjects[0].label'), json_extract(body, '$.subjects[0].basis'), "
                    "json_extract(body, '$.subjects[1].label'), json_extract(body, '$.subjects[1].basis'), "
                    "json_extract(body, '$.subtopics[0].label'), json_extract(body, '$.subtopics[0].basis'), "
                    "json_extract(body, '$.subtopics[1].label'), json_extract(body, '$.subtopics[1].basis') "
                    "FROM library_discovery"
                ):
                    s_did = str(did)
                    if s_did not in mega_doc_ids:
                        continue
                    for lbl, basis in ((s0, sb0), (s1, sb1)):
                        if lbl and str(basis or "").lower() != "not-assessed" and "not assessed" not in str(lbl).lower():
                            ls = str(lbl).strip()
                            if ls and ls not in doc_subjects[s_did]:
                                doc_subjects[s_did].append(ls)
                    for lbl, basis in ((st0, stb0), (st1, stb1)):
                        if lbl and str(basis or "").lower() != "not-assessed" and "not assessed" not in str(lbl).lower():
                            ls = str(lbl).strip()
                            if ls and ls not in doc_subtopics[s_did]:
                                doc_subtopics[s_did].append(ls)
            except sqlite3.OperationalError:
                pass
    finally:
        conn.close()

    st = lucerna_db_path.stat()
    db_fp = f"sha256:{sha256_text(f'{lucerna_db_path.name}:{st.st_mtime_ns}:{st.st_size}:{total_docs}')}"
    atlas_overlay, atlas_doc_count = _parse_lucerna_atlas_overlay(wiki_root)
    delta_stamp = ""
    if atlas_doc_count is not None and total_docs > atlas_doc_count:
        delta_stamp = f" [+{total_docs - atlas_doc_count} docs since last synthesis]"

    budget = min(int(max_canopy), compute_canopy_budget(total_docs))
    canopy_dir = novarag_home / "canopies" / organ_id / "ordinary"
    canopy_dir.mkdir(parents=True, exist_ok=True)
    expected_canopy: set[str] = set()
    written = 0

    def _emit_canopy_card(
        *,
        slug_key: str,
        title: str,
        shard_text: str,
        latent: str,
        echo: str,
        leaf_mass: int,
        native_loc: str,
        engage_q: str,
        fp_seed: str,
    ) -> None:
        nonlocal written
        fname = f"{slugify_filename(slug_key, max_len=60)}.md"
        expected_canopy.add(fname)
        md = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "forest",
                "domain_path": f"canopy/{organ_id}/{slugify_filename(slug_key, max_len=48)}",
                "parent_doorway_id": "P0:research-archives-pipelines",
                "compartment": "ordinary",
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "ambient_policy": "proactive",
                "leaf_mass": int(leaf_mass),
                "source_title": title,
                "source_channel": "Lucerna",
                "status_badge": "active",
                "native_locator": native_loc,
                "watershed_unit_id": f"lucerna:{slugify_filename(slug_key, max_len=48)}",
                "invoke_handle": f'engage {organ_id} "{engage_q}"',
                "source_fingerprint": f"sha256:{sha256_text(fp_seed)}",
            },
            doc_title=f"Lucerna Canopy: {title}",
            clusters=[
                {
                    "title": title,
                    "sigil_stack": "⟨🌲🎓⟩",
                    "semantic_shard": shard_text,
                    "latent_function": latent,
                    "rag_echo_shard": echo,
                    "echo_vector_field": f"P0:research-archives-pipelines, organ:{organ_id}, papers-brain",
                    "formatted_payload": f"Lucerna ridge ({int(leaf_mass)} papers) · `engage {organ_id} \"{engage_q}\"`",
                }
            ],
        )
        if _write_if_changed(canopy_dir / fname, md):
            written += 1

    # Card Group 1: All Research Dossiers (6 ridges)
    cards_emitted = 0
    for dos in dossiers:
        if cards_emitted >= budget:
            break
        ridge_match = re.search(r"Ridge\s+[IVX]+", dos["title"], re.I)
        ov_note = atlas_overlay.get(ridge_match.group(0).lower(), "") if ridge_match else ""
        claims_str = " ".join(dos["claims"][:3])
        shard_txt = _clean_prose(
            f"{dos['question']} {claims_str} {ov_note} ({dos['doc_count']} papers in Lucerna research dossier.{delta_stamp})",
            520,
        )
        _emit_canopy_card(
            slug_key=f"dossier-{dos['title']}",
            title=dos["title"],
            shard_text=shard_txt,
            latent=f"Enter Lucerna research dossier '{dos['title']}' ({dos['doc_count']} linked papers) via Papers-Brain.",
            echo=f"lucerna, dossier, papers, {dos['title']}, {claims_str[:120]}",
            leaf_mass=dos["doc_count"],
            native_loc=f"lucerna:dossier:{dos['id']}",
            engage_q=dos["title"][:64],
            fp_seed=f"{dos['id']}:{dos['revision']}:{dos['doc_count']}:{dos['title']}",
        )
        cards_emitted += 1

    # Partition collections: mid-sized (10..199), mega (>=200), hamlets (<=9)
    mid_cols = [c for c in cols_info if 10 <= c["doc_count"] < 200]
    mega_cols = [c for c in cols_info if c["doc_count"] >= 200]
    hamlet_cols = [c for c in cols_info if c["doc_count"] < 10]
    reserve_for_hamlet = 1 if hamlet_cols else 0
    mid_cols.sort(key=lambda c: (-c["doc_count"], c["title"]))

    # Card Group 2: Mid-sized collections
    for col in mid_cols:
        if cards_emitted >= (budget - reserve_for_hamlet):
            break
        sample_titles = [meta_by_doc[d][0] for d in col["doc_ids"][:6] if d in meta_by_doc and meta_by_doc[d][0]]
        desc = _clean_prose(col["description"] or col["title"], 300)
        shard_txt = _clean_prose(
            f"{desc} ({col['doc_count']} papers in Lucerna. Sample papers: {'; '.join(sample_titles[:4])}.)",
            520,
        )
        _emit_canopy_card(
            slug_key=f"col-{col['title']}",
            title=col["title"],
            shard_text=shard_txt,
            latent=f"Engage Lucerna collection '{col['title']}' ({col['doc_count']} papers).",
            echo=f"lucerna, collection, academic papers, {col['title']}, {', '.join(sample_titles[:3])}",
            leaf_mass=col["doc_count"],
            native_loc=f"lucerna:collection:{col['id']}",
            engage_q=col["title"][:64],
            fp_seed=f"{col['id']}:{col['doc_count']}:{col['title']}:{desc}",
        )
        cards_emitted += 1

    # Card Group 3: Auto-split Mega-Collections (>=200 docs) via catalogue_overrides / library_discovery / TF-IDF
    remaining_for_mega = max(0, (budget - reserve_for_hamlet) - cards_emitted)
    if remaining_for_mega > 0 and mega_cols:
        # Allocate slots across mega-collections proportionally (at least 1 per mega-collection if possible)
        total_mega_docs = max(1, sum(c["doc_count"] for c in mega_cols))
        mega_slots: dict[str, int] = {}
        assigned = 0
        for idx, mc in enumerate(mega_cols):
            if idx == len(mega_cols) - 1:
                sl = max(1, remaining_for_mega - assigned)
            else:
                sl = max(1, int(round(remaining_for_mega * (mc["doc_count"] / total_mega_docs))))
                sl = min(sl, max(1, remaining_for_mega - assigned - (len(mega_cols) - 1 - idx)))
            mega_slots[mc["id"]] = sl
            assigned += sl

        for mc in mega_cols:
            slots_here = mega_slots.get(mc["id"], 0)
            if slots_here <= 0 or cards_emitted >= (budget - reserve_for_hamlet):
                break
            mc_total = max(1, len(mc["doc_ids"]))
            umbrella_thresh = 0.75 * mc_total
            subj_df: Counter[str] = Counter()
            subt_df: Counter[str] = Counter()
            for did in mc["doc_ids"]:
                for lbl in set(doc_subjects.get(did) or []):
                    subj_df[lbl] += 1
                for lbl in set(doc_subtopics.get(did) or []):
                    subt_df[lbl] += 1
            umbrella_subjs = {lbl for lbl, cnt in subj_df.items() if cnt >= umbrella_thresh}
            umbrella_subts = {lbl for lbl, cnt in subt_df.items() if cnt >= umbrella_thresh}

            # Partition by first non-umbrella specific subject (subjects[1:] when subjects[0] is an umbrella),
            # falling back to first non-umbrella subtopic (`P2-D2`)!
            subj_buckets: dict[str, list[str]] = defaultdict(list)
            untagged_docs: list[str] = []
            for did in mc["doc_ids"]:
                chosen_lbl: str | None = None
                for lbl in (doc_subjects.get(did) or []):
                    if lbl not in umbrella_subjs:
                        chosen_lbl = lbl
                        break
                if chosen_lbl is None:
                    for lbl in (doc_subtopics.get(did) or []):
                        if lbl not in umbrella_subts:
                            chosen_lbl = lbl
                            break
                if chosen_lbl is not None:
                    subj_buckets[chosen_lbl].append(did)
                else:
                    untagged_docs.append(did)

            # Enforce minimum bucket floor (>= 10 docs) so zero 1-4 paper crumbs steal canopy slots!
            min_bucket_floor = 10
            qualifying_buckets = [(lbl, dids) for lbl, dids in subj_buckets.items() if len(dids) >= min_bucket_floor]
            qualifying_buckets.sort(key=lambda kv: (-len(kv[1]), kv[0]))

            if qualifying_buckets:
                top_subjs = qualifying_buckets[:slots_here]
                for subj_lbl, s_dids in top_subjs:
                    if cards_emitted >= (budget - reserve_for_hamlet):
                        break
                    sample_t = [meta_by_doc[d][0] for d in s_dids[:5] if d in meta_by_doc and meta_by_doc[d][0]]
                    kws = _tfidf_top_terms(
                        [f"{meta_by_doc[d][0]} {meta_by_doc[d][1]}" for d in s_dids[:120] if d in meta_by_doc],
                        top_k=8,
                    )
                    title = f"{subj_lbl} ({mc['title'].split('—')[0].strip()})"
                    shard_txt = _clean_prose(
                        f"Lucerna subject canopy under {mc['title']}: {subj_lbl} ({len(s_dids)} papers). "
                        f"Key themes: {', '.join(kws)}. Representative papers: {'; '.join(sample_t[:3])}.",
                        520,
                    )
                    _emit_canopy_card(
                        slug_key=f"subj-{mc['id'][:8]}-{subj_lbl}",
                        title=title,
                        shard_text=shard_txt,
                        latent=f"Drill into {len(s_dids)} Lucerna papers on {subj_lbl}.",
                        echo=f"lucerna, {subj_lbl}, {', '.join(kws)}, {mc['title']}",
                        leaf_mass=len(s_dids),
                        native_loc=f"lucerna:subject:{mc['id']}:{slugify_filename(subj_lbl)}",
                        engage_q=subj_lbl[:64],
                        fp_seed=f"{mc['id']}:{subj_lbl}:{len(s_dids)}",
                    )
                    cards_emitted += 1
            elif untagged_docs:
                # Deterministic TF-IDF partition for untagged mega-collections (e.g. OpenAI Mathematics)
                all_texts = [f"{meta_by_doc[d][0]} {meta_by_doc[d][1]}" for d in untagged_docs if d in meta_by_doc]
                kws = _tfidf_top_terms(all_texts, top_k=12)
                sample_t = [meta_by_doc[d][0] for d in untagged_docs[:6] if d in meta_by_doc and meta_by_doc[d][0]]
                shard_txt = _clean_prose(
                    f"{_clean_prose(mc['description'] or mc['title'], 240)} ({len(untagged_docs)} papers). "
                    f"Core topics: {', '.join(kws[:10])}. Sample papers: {'; '.join(sample_t[:4])}.",
                    520,
                )
                _emit_canopy_card(
                    slug_key=f"mega-{mc['title']}",
                    title=mc["title"],
                    shard_text=shard_txt,
                    latent=f"Engage Lucerna mega-collection '{mc['title']}' ({len(untagged_docs)} papers).",
                    echo=f"lucerna, mathematics, {', '.join(kws)}, {mc['title']}",
                    leaf_mass=len(untagged_docs),
                    native_loc=f"lucerna:collection:{mc['id']}",
                    engage_q=mc["title"].split("—")[0].strip()[:64],
                    fp_seed=f"{mc['id']}:{len(untagged_docs)}:{','.join(kws[:6])}",
                )
                cards_emitted += 1

    # Card Group 4: Roll up <=9-doc hamlets into 1 Long-Tail & Curiosity Shelves card
    if hamlet_cols and cards_emitted < budget:
        h_total = sum(c["doc_count"] for c in hamlet_cols)
        h_names = [f"{c['title']} ({c['doc_count']})" for c in hamlet_cols]
        shard_txt = _clean_prose(
            f"Smaller curated Lucerna shelves ({h_total} papers across {len(hamlet_cols)} collections): "
            + "; ".join(h_names) + ".",
            520,
        )
        _emit_canopy_card(
            slug_key="long-tail-curiosity-shelves",
            title="Long-Tail & Curiosity Shelves (Lucerna)",
            shard_text=shard_txt,
            latent=f"Locate smaller specialist Lucerna shelves ({h_total} papers).",
            echo="lucerna, " + ", ".join(c["title"] for c in hamlet_cols),
            leaf_mass=h_total,
            native_loc="lucerna:hamlets",
            engage_q=hamlet_cols[0]["title"][:48],
            fp_seed="hamlets:" + "|".join(h_names),
        )
        cards_emitted += 1

    pruned = _prune_stale_md(canopy_dir, expected_canopy)

    # Emit 1 P0 Highway Interchange City Gate card
    gate_dir = novarag_home / "doorways" / "giles"
    gate_dir.mkdir(parents=True, exist_ok=True)
    gate_path = gate_dir / f"organ-gate-{slugify_filename(organ_id)}.md"
    gate_md = render_crystal_md(
        frontmatter={
            "novarag_tier": 1,
            "novarag_plane": "P0",
            "producer": "doorways_giles",
            "organ_id": organ_id,
            "morphology": "forest",
            "domain_path": f"doorway/organ/{organ_id}",
            "parent_doorway_id": "P0:research-archives-pipelines",
            "compartment": "ordinary",
            "status": "evergreen",
            "salience_class": "evergreen",
            "epistemic_role": "normal",
            "stub_policy": "full",
            "ambient_policy": "proactive",
            "leaf_mass": total_docs,
            "source_title": "Lucerna Research Forest",
            "source_channel": "Lucerna",
            "status_badge": "active",
            "native_locator": lucerna_db_path.as_posix(),
            "watershed_unit_id": f"organ:{organ_id}",
            "invoke_handle": f'engage {organ_id} "<query>"',
            "source_fingerprint": db_fp,
        },
        doc_title=f"Organ City Gate: Lucerna Research Forest ({total_docs} Papers)",
        clusters=[
            {
                "title": f"Lucerna Research Forest ({total_docs} retained papers, {cards_emitted} canopy ridges)",
                "sigil_stack": "⟨🌲📚⟩",
                "semantic_shard": (
                    f"Deep academic paper library ({total_docs} papers across {len(cols_info)} collections and "
                    f"{len(dossiers)} research dossiers{delta_stamp}). Engage Papers-Brain for FTS5 full-text "
                    f"paper lookup, citation claims, math proofs, GPU kernels, AAWSAP DIRDs, and consciousness/AI literature."
                ),
                "latent_function": "Provide O(1) P0 highway entry into Lucerna Research Forest.",
                "rag_echo_shard": "lucerna, papers-brain, academic library, arxiv papers, research forest, literature review, research dossiers",
                "echo_vector_field": f"P0:research-archives-pipelines, organ:{organ_id}, giles:lucerna",
                "formatted_payload": f"Lucerna ({total_docs} papers, {cards_emitted} ridges) · `engage {organ_id} \"<query>\"`",
            }
        ],
    )
    _write_if_changed(gate_path, gate_md)

    organ_row = {
        "organ_id": organ_id,
        "display_name": "Lucerna Research Forest",
        "brain_label": "Papers-Brain",
        "unit_noun": "ridges",
        "morphology": "forest",
        "attachment_mode": "canopy_only",
        "compartment": "ordinary",
        "compartment_rk": 0,
        "parent_continent": "P0:research-archives-pipelines",
        "item_count": total_docs,
        "canopy_count": cards_emitted,
        "inline_count": 0,
        "engage_adapter": "lucerna_sqlite",
        "engage_hint": f'engage {organ_id} "<query>"',
        "organ_status": "active",
        "source_fingerprint": db_fp,
        "updated_at": utc_now(),
    }
    return {
        "ok": True,
        "organ_id": organ_id,
        "organ_status": "active",
        "total_docs": total_docs,
        "collections_count": len(cols_info),
        "dossiers_count": len(dossiers),
        "canopy_count": cards_emitted,
        "written": written,
        "pruned": pruned,
        "gate_path": gate_path.as_posix(),
        "canopy_dir": canopy_dir.as_posix(),
        "organ_row": organ_row,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def compile_dunbar_local_canopy(
    dunbar_db_path: Path,
    *,
    novarag_home: Path,
    organ_id: str = "dunbar",
    max_cards: int = MAX_DUNBAR_CANOPY_CARDS,
) -> dict[str, Any]:
    """<50 ms local-only Tier-2 Dunbar Rolodex compiler (`B-2`, `ARCH2-06`).

    STRICTLY FOR `novarag_local` ONLY! NEVER call when building `novarag_ordinary`!
    - Opens `?mode=ro` with `PRAGMA busy_timeout=2000; PRAGMA query_only=ON;` (NEVER `immutable=1`!).
    - Covers ALL active non-restricted contacts (`status='active'` AND `LOWER(sensitivity)!='restricted'`),
      including `unplaced` contacts (17/21 live!), via circle cards + active project/open_loop/context hubs
      + `Active Contacts (Unplaced)` rollup (`<= 11` cards total).
    - Excludes `superseded` and `restricted` items/relations and drops any snippet matching `HARD_SECRET_RE`.
    """
    t0 = time.perf_counter()
    if not dunbar_db_path.is_file() or is_link_or_reparse(dunbar_db_path):
        return {
            "ok": False,
            "organ_id": organ_id,
            "organ_status": "detached",
            "active_contacts": 0,
            "contacts_covered": 0,
            "canopy_count": 0,
            "canopy_dir": None,
            "organ_row_local": None,
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    conn = sqlite3.connect(f"{dunbar_db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("PRAGMA trusted_schema = OFF;")
        conn.execute("PRAGMA busy_timeout = 2000;")

        people_rows = [
            dict(r)
            for r in conn.execute(
                "SELECT person_id, display_name, full_name, circle, status, sensitivity, summary "
                "FROM people "
                "WHERE LOWER(COALESCE(status, '')) = 'active' "
                "AND LOWER(COALESCE(sensitivity, 'private')) != 'restricted' "
                "ORDER BY display_name ASC"
            )
        ]
        # Screen people against HARD_SECRET_RE (rk=2 dropped unconditionally!)
        safe_people: list[dict[str, Any]] = []
        people_by_id: dict[str, dict[str, Any]] = {}
        for p in people_rows:
            p_blob = f"{p.get('display_name') or ''} {p.get('full_name') or ''} {p.get('summary') or ''}"
            if HARD_SECRET_RE.search(p_blob):
                continue
            safe_people.append(p)
            people_by_id[str(p["person_id"])] = p

        aliases_by_pid: dict[str, list[str]] = defaultdict(list)
        for r in conn.execute("SELECT person_id, alias FROM aliases"):
            pid = str(r["person_id"])
            al = str(r["alias"] or "").strip()
            if pid in people_by_id and al and not HARD_SECRET_RE.search(al):
                aliases_by_pid[pid].append(al)

        items_by_pid: dict[str, list[dict[str, Any]]] = defaultdict(list)
        for r in conn.execute(
            "SELECT item_id, person_id, category, text, status, sensitivity, importance "
            "FROM items "
            "WHERE LOWER(COALESCE(status, '')) = 'active' "
            "AND LOWER(COALESCE(sensitivity, 'private')) != 'restricted' "
            "ORDER BY importance DESC, recorded_at DESC"
        ):
            pid = str(r["person_id"])
            txt = str(r["text"] or "").strip()
            if pid not in people_by_id or not txt or HARD_SECRET_RE.search(txt):
                continue
            items_by_pid[pid].append(dict(r))

        rels_by_pid: dict[str, list[str]] = defaultdict(list)
        try:
            for r in conn.execute(
                "SELECT subject_person_id, object_person_id, relation_type, text, status, sensitivity "
                "FROM relations "
                "WHERE LOWER(COALESCE(status, 'active')) = 'active' "
                "AND LOWER(COALESCE(sensitivity, 'private')) != 'restricted'"
            ):
                sp, op = str(r["subject_person_id"]), str(r["object_person_id"])
                if sp in people_by_id and op in people_by_id:
                    rel_txt = f"{people_by_id[sp]['display_name']} -{r['relation_type']}-> {people_by_id[op]['display_name']}"
                    if not HARD_SECRET_RE.search(rel_txt + " " + str(r["text"] or "")):
                        rels_by_pid[sp].append(rel_txt)
                        rels_by_pid[op].append(rel_txt)
        except sqlite3.OperationalError:
            pass
    finally:
        conn.close()

    st = dunbar_db_path.stat()
    db_fp = f"sha256:{sha256_text(f'{dunbar_db_path.name}:{st.st_mtime_ns}:{st.st_size}:{len(safe_people)}')}"
    canopy_dir = novarag_home / "canopies" / organ_id / "local"
    canopy_dir.mkdir(parents=True, exist_ok=True)
    expected: set[str] = set()
    written = 0
    covered_pids: set[str] = set()
    cards_emitted = 0

    def _person_blurb(p: dict[str, Any]) -> str:
        pid = str(p["person_id"])
        name = str(p["display_name"]).strip()
        als = aliases_by_pid.get(pid, [])[:2]
        al_s = f" ({', '.join(als)})" if als else ""
        top_items = [
            _clean_prose(it["text"], 90)
            for it in items_by_pid.get(pid, [])
            if it["category"] in {"project", "open_loop", "context", "relationship"}
        ][:2]
        if not top_items and p.get("summary"):
            top_items = [_clean_prose(str(p["summary"]), 90)]
        detail = f": {'; '.join(top_items)}" if top_items else ""
        return f"{name}{al_s}{detail}"

    def _emit_rolodex_card(slug_key: str, title: str, members: list[dict[str, Any]], theme_desc: str) -> None:
        nonlocal written, cards_emitted
        if not members or cards_emitted >= max_cards:
            return
        blurbs = [_person_blurb(m) for m in members]
        names = [str(m["display_name"]).strip() for m in members]
        all_aliases = [al for m in members for al in aliases_by_pid.get(str(m["person_id"]), [])[:3]]
        rels = sorted({rl for m in members for rl in rels_by_pid.get(str(m["person_id"]), [])})[:4]
        shard_txt = _clean_prose(
            f"{theme_desc} ({len(members)} active contacts): " + " | ".join(blurbs)
            + (f" Relations: {'; '.join(rels)}." if rels else ""),
            720,
        )
        # Hard secret screen before writing ANY card!
        if HARD_SECRET_RE.search(shard_txt) or HARD_SECRET_RE.search(title):
            return
        for m in members:
            covered_pids.add(str(m["person_id"]))
        fname = f"rolodex-{slugify_filename(slug_key, max_len=52)}.md"
        expected.add(fname)
        md = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "rolodex",
                "domain_path": f"canopy/{organ_id}/{slugify_filename(slug_key, max_len=40)}",
                "parent_doorway_id": "P0:people-communications-relationships",
                "compartment": "local_only",
                "status": "active",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "ambient_policy": "proactive",
                "leaf_mass": len(members),
                "source_title": title,
                "source_channel": "Dunbar",
                "status_badge": "local_only",
                "native_locator": dunbar_db_path.as_posix(),
                "watershed_unit_id": f"dunbar:canopy:{slugify_filename(slug_key, max_len=40)}",
                "invoke_handle": f'engage {organ_id} "{names[0]}" --audience local',
                "source_fingerprint": f"meta:{sha256_text(title + ':' + ','.join(names))[:24]}",
            },
            doc_title=f"Dunbar Rolodex: {title}",
            clusters=[
                {
                    "title": title,
                    "sigil_stack": "⟨📇🔒⟩",
                    "semantic_shard": shard_txt,
                    "latent_function": f"Local-only relational Rolodex hub covering {len(members)} active Dunbar contacts.",
                    "rag_echo_shard": _clean_prose(f"dunbar, rolodex, people, {', '.join(names)}, {', '.join(all_aliases[:10])}", 360),
                    "echo_vector_field": f"P0:people-communications-relationships, organ:{organ_id}, local_only",
                    "formatted_payload": f"[local_only] Dunbar Rolodex ({len(members)} contacts) · `engage {organ_id} \"<name>\" --audience local`",
                }
            ],
        )
        if _write_if_changed(canopy_dir / fname, md):
            written += 1
        cards_emitted += 1

    # 1. Circle cards for placed active contacts (`support-5`, `network-150`, `acquaintance-500`)
    circle_labels = [
        ("support-5", "Support-5 Inner Circle"),
        ("network-150", "Network-150 Collaborators"),
        ("acquaintance-500", "Acquaintance-500 Contacts"),
    ]
    unplaced_people: list[dict[str, Any]] = []
    by_circle: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for p in safe_people:
        cir = str(p.get("circle") or "unplaced").strip().lower()
        if cir in {"support-5", "network-150", "acquaintance-500"}:
            by_circle[cir].append(p)
        else:
            unplaced_people.append(p)

    for cir_key, cir_title in circle_labels:
        if by_circle.get(cir_key):
            _emit_rolodex_card(cir_key, cir_title, by_circle[cir_key], f"Dunbar {cir_title}")

    # 2. Group unplaced active contacts by active project/open_loop/context hubs, ALWAYS reserving 1 card for complete rollup!
    if unplaced_people:
        with_open_loops = [
            p for p in unplaced_people
            if any(it["category"] in {"open_loop", "project"} for it in items_by_pid.get(str(p["person_id"]), []))
        ]
        with_context_only = [
            p for p in unplaced_people
            if p not in with_open_loops and any(it["category"] in {"context", "relationship", "interaction"} for it in items_by_pid.get(str(p["person_id"]), []))
        ]
        remaining_unplaced = [p for p in unplaced_people if p not in with_open_loops and p not in with_context_only]

        # Split larger unplaced groups into clean <=6-person hub cards within remaining budget (leaving 1 slot for rollup)
        hub_groups: list[tuple[str, str, list[dict[str, Any]], str]] = []
        if with_open_loops:
            for idx in range(0, len(with_open_loops), 5):
                chunk = with_open_loops[idx : idx + 5]
                sfx = f" #{idx // 5 + 1}" if len(with_open_loops) > 5 else ""
                hub_groups.append((f"active-loops-{idx // 5 + 1}", f"Active Projects & Open Loops{sfx}", chunk, "Active project and open-loop contacts"))
        if with_context_only:
            for idx in range(0, len(with_context_only), 6):
                chunk = with_context_only[idx : idx + 6]
                sfx = f" #{idx // 6 + 1}" if len(with_context_only) > 6 else ""
                hub_groups.append((f"active-context-{idx // 6 + 1}", f"Active Correspondents & Context{sfx}", chunk, "Active correspondents with interaction context"))

        for skey, title, members, desc in hub_groups:
            if cards_emitted >= (max_cards - 1):
                break
            _emit_rolodex_card(skey, title, members, desc)

        # Guarantee 100% coverage of EVERY active non-restricted contact (zero silent drops!)
        uncovered = [p for p in safe_people if str(p["person_id"]) not in covered_pids]
        if uncovered:
            _emit_rolodex_card(
                "unplaced-rollup",
                "Active Contacts (Unplaced)",
                uncovered,
                "Additional active unplaced Dunbar contacts",
            )
        elif remaining_unplaced:
            # All already covered above
            pass

    pruned = _prune_stale_md(canopy_dir, expected)
    organ_row_local = {
        "organ_id": organ_id,
        "display_name": "Dunbar People & Correspondence Rolodex",
        "brain_label": "Rolodex",
        "unit_noun": "contacts",
        "morphology": "rolodex",
        "attachment_mode": "canopy_only",
        "compartment": "local_only",
        "compartment_rk": 1,
        "parent_continent": "P0:people-communications-relationships",
        "item_count": len(safe_people),
        "canopy_count": cards_emitted,
        "inline_count": 0,
        "engage_adapter": "dunbar_sqlite",
        "engage_hint": f'engage {organ_id} "<name>" --audience local',
        "organ_status": "active",
        "source_fingerprint": db_fp,
        "updated_at": utc_now(),
    }
    return {
        "ok": True,
        "organ_id": organ_id,
        "organ_status": "active",
        "active_contacts": len(safe_people),
        "contacts_covered": len(covered_pids),
        "canopy_count": cards_emitted,
        "written": written,
        "pruned": pruned,
        "canopy_dir": canopy_dir.as_posix(),
        "organ_row_local": organ_row_local,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


_RESEARCH_SKIP_DIRS = frozenset(
    {
        "praxis-ledger",
        "papers",
        "lucerna",
        "library",
        "tmp",
        "models",
        "prompts",
        "conversations",
    }
)

_DOSSIER_ANCHOR_FILES = (
    "report.md",
    "REPORT.md",
    "brief.md",
    "INDEX.md",
    "RESEARCH-AND-PROTOCOL.md",
    "01-corpus-overview.md",
    "00-REVIEW-GUIDE.md",
    "README.md",
)

_PRAXIS_FOLDER_ANCHORS = ("MINE.md", "LEDGER.md", "INTEGRATED.md", "INTEGRATION.md", "MECHANISMS.md")


def _is_praxis_folder_name(name: str) -> bool:
    low = name.lower()
    return ("praxis" in low) or low.endswith("-mine") or ("-mine-" in low) or low.startswith("markitdown-")


def _effective_research_skip_dirs(
    registry: dict[str, Any] | None = None,
    extra_skip_dirs: set[str] | list[str] | None = None,
) -> set[str]:
    skips = set(_RESEARCH_SKIP_DIRS)
    if isinstance(registry, dict):
        for x in registry.get("research_skip_dirs") or []:
            s = str(x or "").strip().lower()
            if s:
                skips.add(s)
    if extra_skip_dirs:
        for x in extra_skip_dirs:
            s = str(x or "").strip().lower()
            if s:
                skips.add(s)
    return skips


def _classify_sensitivity_fail_closed(raw: Any, *, allow_internal_as_ordinary: bool = False) -> int:
    """Fail-closed sensitivity ranker: restricted->2, allowed ordinary->0, anything else non-empty->1."""
    s = str(raw or "").strip().lower()
    if not s:
        return 0
    if s in RESTRICTED_ALIASES:
        return 2
    allowed_ord = ORDINARY_ALIASES | ({"internal"} if allow_internal_as_ordinary else set())
    if s in allowed_ord:
        return 0
    return 1


def _classify_dict_compartment_fail_closed(obj: dict[str, Any], *, allow_internal_as_ordinary: bool = False) -> int:
    if not isinstance(obj, dict):
        return 0
    best = 0
    for key in ("compartment", "sensitivity", "visibility", "privacy"):
        if key in obj and obj.get(key) is not None and str(obj.get(key)).strip():
            best = max(best, _classify_sensitivity_fail_closed(obj.get(key), allow_internal_as_ordinary=allow_internal_as_ordinary))
    return best


def _locator_file_path(path: Path | str | None) -> Path | None:
    """Resolve a `native_locator` to its filesystem path, stripping only a trailing `#fragment` (preserving `#` inside directory names)."""
    if not path:
        return None
    s = str(path).strip()
    if not s:
        return None
    p_full = Path(s)
    if p_full.is_file():
        return p_full
    if "#" in s:
        head, tail = s.rsplit("#", 1)
        if "/" not in tail and "\\" not in tail and head.strip():
            return Path(head.strip())
    return p_full


def _file_sha256_or_meta(path: Path | str | None, fallback_seed: str) -> str:
    p = _locator_file_path(path)
    if p is not None:
        if p.is_file() and not is_link_or_reparse(p):
            try:
                if p.stat().st_size <= 2 * 1024 * 1024:
                    h = hashlib.sha256()
                    with p.open("rb") as fh:
                        for chunk in iter(lambda: fh.read(65536), b""):
                            h.update(chunk)
                    return "sha256:" + h.hexdigest()
            except OSError:
                pass
    return f"meta:{sha256_text(fallback_seed)[:24]}"


def _extract_md_heading_and_lead_from_text(raw: str, max_chars: int = 420) -> tuple[dict[str, Any], str, str]:
    fm, body = parse_unbounded_frontmatter(raw)
    title = str(fm.get("title") or "").strip()
    if not title:
        for ln in body.splitlines()[:25]:
            s = ln.strip()
            if s.startswith("# "):
                title = s[2:].strip()
                break
    paras: list[str] = []
    in_fence = False
    for block in body.split("\n\n"):
        b = block.strip()
        if not b:
            continue
        if b.startswith("```"):
            in_fence = not in_fence
            continue
        if in_fence or b.startswith("#") or b.startswith("---") or b.startswith("|"):
            continue
        cleaned = _clean_prose(b, max_chars)
        if len(cleaned) >= 25:
            paras.append(cleaned)
        if sum(len(x) for x in paras) >= max_chars:
            break
    lead = _clean_prose(" ".join(paras), max_chars) if paras else _clean_prose(body, max_chars)
    return fm, title, lead


def _extract_md_heading_and_lead(path: Path, max_chars: int = 420, read_bytes: int = 16384) -> tuple[str, str]:
    try:
        raw = path.read_text(encoding="utf-8-sig", errors="replace")[:read_bytes]
    except OSError:
        return "", ""
    _, title, lead = _extract_md_heading_and_lead_from_text(raw, max_chars=max_chars)
    return title, lead


def compile_omnara_research_canopy(
    estate_root: Path,
    *,
    novarag_home: Path,
    research_roots: list[Path | str] | None = None,
    registry: dict[str, Any] | None = None,
    extra_skip_dirs: set[str] | list[str] | None = None,
    organ_id: str = "omnara_research",
    max_cards: int = MAX_CANOPY_PER_ORGAN,
    screen_fn: Any = None,
) -> dict[str, Any]:
    """Compile `<200 ms` zero-LLM `P_canopy` cards over Omnara research campaigns & structured dossiers."""
    t0 = time.perf_counter()
    roots = resolve_research_roots(estate_root, explicit=research_roots, registry=registry)
    skip_dirs = _effective_research_skip_dirs(registry, extra_skip_dirs)
    ord_dir = novarag_home / "canopies" / organ_id / "ordinary"
    loc_dir = novarag_home / "canopies" / organ_id / "local"
    ord_dir.mkdir(parents=True, exist_ok=True)
    loc_dir.mkdir(parents=True, exist_ok=True)

    candidates: list[dict[str, Any]] = []
    seen_slugs: set[str] = set()
    for rroot in roots:
        try:
            entries = sorted(os.scandir(rroot), key=lambda e: e.name.lower())
        except OSError:
            continue
        for ent in entries:
            if ent.name.startswith("."):
                continue
            low_name = ent.name.lower()
            if low_name in skip_dirs or _is_praxis_folder_name(ent.name):
                continue
            dp = Path(ent.path)
            if is_link_or_reparse(dp) or not dp.is_dir():
                continue
            try:
                child_names = {c.name for c in os.scandir(dp)}
            except OSError:
                continue

            is_omnara = "campaign.json" in child_names
            anchor_file: Path | None = None
            for af in _DOSSIER_ANCHOR_FILES:
                if af in child_names:
                    cand_p = dp / af
                    if cand_p.is_file() and not is_link_or_reparse(cand_p):
                        anchor_file = cand_p
                        break
            if not is_omnara and anchor_file is None:
                continue

            title = ""
            inquiry = ""
            status = "dossier"
            phase = ""
            updated_at = ""
            cj_raw = ""
            cj_floor_rk = 0
            if is_omnara:
                cj_p = dp / "campaign.json"
                if cj_p.is_file() and not is_link_or_reparse(cj_p):
                    try:
                        cj_raw = cj_p.read_text(encoding="utf-8-sig", errors="replace")[:32768]
                        cj = json.loads(cj_raw)
                        if isinstance(cj, dict):
                            cj_floor_rk = max(cj_floor_rk, _classify_dict_compartment_fail_closed(cj))
                            title = str(cj.get("title") or "").strip()
                            inquiry = str(cj.get("canonical_inquiry") or "").strip()
                            status = str(cj.get("status") or "campaign").strip()
                            phase = str(cj.get("phase") or "").strip()
                            updated_at = str(cj.get("updated_at") or cj.get("created_at") or "").strip()
                    except (OSError, ValueError):
                        pass

            # Single unified 16KB raw buffer: BOTH screening AND lead extraction operate on exact same bytes!
            raw_anchor_buf = ""
            anchor_fm: dict[str, Any] = {}
            md_title = ""
            md_lead = ""
            if anchor_file and anchor_file.is_file():
                try:
                    raw_anchor_buf = anchor_file.read_text(encoding="utf-8-sig", errors="replace")[:16384]
                except OSError:
                    raw_anchor_buf = ""
                anchor_fm, md_title, md_lead = _extract_md_heading_and_lead_from_text(raw_anchor_buf, 420)
            if str(anchor_fm.get("novarag_knit") or "").strip().lower() == "skip":
                continue

            title = title or md_title or ent.name.replace("-", " ").replace("_", " ").title()
            summary = _clean_prose(f"{inquiry} {md_lead}".strip() or title, 480)
            raw_screen_blob = f"{title}\n{inquiry}\n{raw_anchor_buf}\n{cj_raw}"
            leaf_mass = sum(
                1 for cn in child_names if cn.lower().endswith((".md", ".json", ".pdf", ".html")) and not cn.startswith(".")
            )
            try:
                mtime = dp.stat().st_mtime
            except OSError:
                mtime = 0.0

            slug = slugify_filename(ent.name, max_len=52)
            if slug in seen_slugs:
                slug = f"{slug}-{sha256_text(dp.as_posix())[:6]}"
            seen_slugs.add(slug)

            candidates.append(
                {
                    "slug": slug,
                    "dir_name": ent.name,
                    "path": dp,
                    "anchor": anchor_file or (dp / "campaign.json"),
                    "anchor_fm": anchor_fm,
                    "cj_floor_rk": cj_floor_rk,
                    "is_omnara": is_omnara,
                    "priority": 0 if is_omnara else 1,
                    "title": title,
                    "inquiry": inquiry,
                    "status": status,
                    "phase": phase,
                    "updated_at": updated_at,
                    "summary": summary,
                    "raw_screen": raw_screen_blob,
                    "leaf_mass": max(1, leaf_mass),
                    "mtime": mtime,
                }
            )

    candidates.sort(key=lambda x: (x["priority"], -float(x["mtime"]), x["slug"]))
    selected = candidates[: max(1, int(max_cards))]

    exp_ord: set[str] = set()
    exp_loc: set[str] = set()
    written = 0
    ord_count = 0
    loc_count = 0

    for item in selected:
        raw_screen = str(item.get("raw_screen") or f"{item['title']}\n{item['inquiry']}\n{item['summary']}")
        rk_priv, _ = screen_text_privacy(raw_screen, fm=item.get("anchor_fm"), floor_rank=int(item.get("cj_floor_rk") or 0))
        rk_ext = 0
        if callable(screen_fn):
            try:
                rk_ext = int(screen_fn(raw_screen)[0])
            except Exception:
                rk_ext = 1  # Fail closed to local_only on external screener failure
        eff_rk = max(rk_priv, rk_ext)
        if eff_rk >= 2:
            continue

        comp_str = "local_only" if eff_rk == 1 else "ordinary"
        target_dir = loc_dir if eff_rk == 1 else ord_dir
        exp_set = exp_loc if eff_rk == 1 else exp_ord
        fname = f"dossier-{item['slug']}.md"
        exp_set.add(fname)

        kind_lbl = "Omnara Deep Research Campaign" if item["is_omnara"] else "Research Dossier"
        phase_sfx = f" · {item['phase']}" if item["phase"] else ""
        phase_bit = f" ({item['status']}{phase_sfx})" if item["is_omnara"] else ""
        terms = _tfidf_top_terms([item["title"], item["inquiry"], item["summary"]], top_k=8)
        echo_str = ", ".join(dict.fromkeys([item["title"], item["dir_name"], "omnara" if item["is_omnara"] else "research dossier", *terms]))
        q_hint = " ".join(terms[:3]) if terms else item["dir_name"].replace("-", " ")
        eng_sfx = " --audience local" if eff_rk == 1 else ""
        engage_cmd = f'engage {organ_id} "{q_hint}"{eng_sfx}'

        md = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "dossier_atlas",
                "ambient_policy": "proactive",
                "leaf_mass": item["leaf_mass"],
                "domain_path": f"organ/{organ_id}/{item['slug']}",
                "parent_doorway_id": "P0:research-archives-pipelines",
                "compartment": comp_str,
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "status_badge": "active",
                "native_locator": item["anchor"].as_posix(),
                "watershed_unit_id": f"{organ_id}:{item['dir_name']}",
                "invoke_handle": engage_cmd,
                "source_fingerprint": _file_sha256_or_meta(item["anchor"], item["dir_name"] + ":" + item["summary"]),
            },
            doc_title=f"Research-Brain: {item['title']}",
            clusters=[
                {
                    "title": item["title"],
                    "sigil_stack": "⟨🔎📚⟩" if item["is_omnara"] else "⟨📄🧭⟩",
                    "semantic_shard": f"{kind_lbl}{phase_bit}. {item['summary']}",
                    "latent_function": f"Recognize retained {kind_lbl.lower()} `{item['dir_name']}` ({item['leaf_mass']} artifacts) and open its full report via `{engage_cmd}`.",
                    "rag_echo_shard": echo_str[:320],
                    "echo_vector_field": f"P0:research-archives-pipelines, organ:{organ_id}",
                    "formatted_payload": f"{item['title']} ({kind_lbl}) -> `{item['anchor'].as_posix()}`",
                }
            ],
        )
        if _write_if_changed(target_dir / fname, md):
            written += 1
        if eff_rk == 1:
            loc_count += 1
        else:
            ord_count += 1

    pruned = _prune_stale_md(ord_dir, exp_ord) + _prune_stale_md(loc_dir, exp_loc)
    return {
        "ok": True,
        "organ_id": organ_id,
        "total_dossiers": len(candidates),
        "canopy_ordinary": ord_count,
        "canopy_local": loc_count,
        "written": written,
        "pruned": pruned,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def compile_praxis_ledger_canopy(
    estate_root: Path,
    *,
    novarag_home: Path,
    praxis_db_path: Path | str | None = None,
    research_roots: list[Path | str] | None = None,
    registry: dict[str, Any] | None = None,
    organ_id: str = "praxis_ledger",
    max_cards: int = MAX_PRAXIS_CANOPY_CARDS,
    screen_fn: Any = None,
) -> dict[str, Any]:
    """Compile `<100 ms` zero-LLM `P_canopy` cards over Praxis Mine SQLite ledger + standalone mine folders."""
    t0 = time.perf_counter()
    db_p = resolve_praxis_db_path(estate_root, explicit=praxis_db_path)
    roots = resolve_research_roots(estate_root, explicit=research_roots, registry=registry)
    ord_dir = novarag_home / "canopies" / organ_id / "ordinary"
    loc_dir = novarag_home / "canopies" / organ_id / "local"
    ord_dir.mkdir(parents=True, exist_ok=True)
    loc_dir.mkdir(parents=True, exist_ok=True)

    cards_spec: list[dict[str, Any]] = []
    seen_keys: set[str] = set()

    if db_p is not None and db_p.is_file():
        conn = _open_live_ro(db_p)
        try:
            has_ds = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ds_records'").fetchone() is not None
            if has_ds:
                rows = conn.execute(
                    """
                    SELECT r.record_id, r.record_type, r.status, r.sensitivity, r.updated_at, v.payload_json
                    FROM ds_records r
                    JOIN ds_record_versions v
                      ON r.record_id = v.record_id AND r.current_version = v.version
                    WHERE r.status = 'active'
                    """
                ).fetchall()
                eval_by_ckey: dict[str, tuple[int, dict[str, Any], str]] = {}
                src_by_skey: dict[str, tuple[int, dict[str, Any], str]] = {}
                cand_rows: list[tuple[str, int, str, dict[str, Any], str]] = []
                for row in rows:
                    raw_pj = str(row["payload_json"] or "")
                    row_rk = _classify_sensitivity_fail_closed(row["sensitivity"], allow_internal_as_ordinary=True)
                    if HARD_SECRET_RE.search(raw_pj):
                        row_rk = 2
                    try:
                        payload = json.loads(raw_pj or "{}")
                    except ValueError:
                        continue
                    if not isinstance(payload, dict):
                        continue
                    row_rk = max(row_rk, _classify_dict_compartment_fail_closed(payload, allow_internal_as_ordinary=True))
                    rt = str(row["record_type"] or "")
                    if rt == "evaluation":
                        ck = str(payload.get("candidate_key") or "").strip()
                        if ck:
                            # Never merge restricted evaluations; propagate local_only rank monotonically
                            if row_rk < 2:
                                prev_rk = eval_by_ckey[ck][0] if ck in eval_by_ckey else 0
                                eval_by_ckey[ck] = (max(prev_rk, row_rk), payload, raw_pj)
                    elif rt == "source":
                        sk = str(payload.get("source_key") or "").strip()
                        if sk and row_rk < 2:
                            prev_rk = src_by_skey[sk][0] if sk in src_by_skey else 0
                            src_by_skey[sk] = (max(prev_rk, row_rk), payload, raw_pj)
                    elif rt == "candidate":
                        cand_rows.append((str(row["record_id"]), row_rk, str(row["updated_at"] or ""), payload, raw_pj))

                for rid, cand_rk, upd, cand, cand_raw_pj in sorted(cand_rows, key=lambda x: (x[2], x[0]), reverse=True):
                    if cand_rk >= 2:
                        continue
                    ck = str(cand.get("candidate_key") or rid).strip()
                    title = str(cand.get("title") or ck).strip()
                    ev_rk, ev, ev_raw_pj = eval_by_ckey.get(ck) or (0, {}, "")
                    src_rk, src, src_raw_pj = src_by_skey.get(str(cand.get("source_key") or "")) or (0, {}, "")
                    merged_rk = max(cand_rk, ev_rk, src_rk)
                    if merged_rk >= 2:
                        continue
                    verdict = str(ev.get("disposition") or cand.get("candidate_status") or "evaluated").strip()
                    lic = str(cand.get("license") or "").strip()
                    summary = str(cand.get("summary") or "").strip()
                    cap_delta = str(ev.get("capability_delta") or "").strip()
                    next_test = str(ev.get("next_test") or "").strip()
                    tags = [str(t) for t in (cand.get("tags") or []) if str(t).strip()]
                    prose_parts = [f"Praxis verdict: {verdict.upper()}."]
                    if lic:
                        prose_parts.append(f"License: {lic}.")
                    if summary:
                        prose_parts.append(summary)
                    if cap_delta and cap_delta.lower() not in summary.lower():
                        prose_parts.append(f"Capability delta: {cap_delta}")
                    if next_test:
                        prose_parts.append(f"Next check: {next_test}")
                    prose_raw = " ".join(prose_parts)
                    seen_keys.add(slugify_filename(ck))
                    cards_spec.append(
                        {
                            "slug": slugify_filename(ck, max_len=48),
                            "unit_id": f"{organ_id}:{ck}",
                            "title": f"{title} ({verdict})",
                            "body": _clean_prose(prose_raw, 480),
                            "raw_screen": f"{title}\n{prose_raw}\n{' '.join(tags)}\n{cand_raw_pj[:4096]}\n{ev_raw_pj[:4096]}\n{src_raw_pj[:2048]}",
                            "fm": None,
                            "tags": tags,
                            "locator": db_p.as_posix(),
                            "hint_q": title.split()[0] if title.split() else ck,
                            "floor_rk": merged_rk,
                            "leaf_mass": 2 if ev else 1,
                        }
                    )
        finally:
            conn.close()

    # Also harvest standalone praxis-mine folders (`MINE.md` / `LEDGER.md` / `INTEGRATED.md`)
    for rroot in roots:
        try:
            entries = sorted(os.scandir(rroot), key=lambda e: e.name.lower())
        except OSError:
            continue
        for ent in entries:
            if ent.name.startswith(".") or not _is_praxis_folder_name(ent.name):
                continue
            dp = Path(ent.path)
            if is_link_or_reparse(dp) or not dp.is_dir():
                continue
            anchor = None
            for af in _PRAXIS_FOLDER_ANCHORS:
                cand_p = dp / af
                if cand_p.is_file() and not is_link_or_reparse(cand_p):
                    anchor = cand_p
                    break
            if anchor is None:
                continue
            slug = slugify_filename(ent.name, max_len=48)
            if slug in seen_keys:
                continue
            seen_keys.add(slug)
            # Single unified 16KB buffer for BOTH raw screening AND heading/lead extraction
            try:
                raw_mine = anchor.read_text(encoding="utf-8-sig", errors="replace")[:16384]
            except OSError:
                raw_mine = ""
            mine_fm, md_t, md_lead = _extract_md_heading_and_lead_from_text(raw_mine, 420)
            if str(mine_fm.get("novarag_knit") or "").strip().lower() == "skip":
                continue
            title = md_t or ent.name.replace("-", " ").title()
            cards_spec.append(
                {
                    "slug": slug,
                    "unit_id": f"{organ_id}:folder:{ent.name}",
                    "title": title,
                    "body": _clean_prose(f"Standalone Praxis Mine dossier ({ent.name}). {md_lead}", 480),
                    "raw_screen": f"{title}\n{raw_mine}",
                    "fm": mine_fm,
                    "tags": ["praxis-mine", ent.name],
                    "locator": anchor.as_posix(),
                    "hint_q": ent.name.replace("-", " "),
                    "floor_rk": 0,
                    "leaf_mass": 1,
                }
            )

    exp_ord: set[str] = set()
    exp_loc: set[str] = set()
    written = 0
    ord_count = 0
    loc_count = 0

    for item in cards_spec[: max(1, int(max_cards))]:
        raw_screen = str(item.get("raw_screen") or f"{item['title']}\n{item['body']}")
        rk_priv, _ = screen_text_privacy(raw_screen, fm=item.get("fm"), floor_rank=int(item["floor_rk"]))
        rk_ext = 0
        if callable(screen_fn):
            try:
                rk_ext = int(screen_fn(raw_screen)[0])
            except Exception:
                rk_ext = 1  # Fail closed to local_only on external screener failure
        eff_rk = max(rk_priv, rk_ext)
        if eff_rk >= 2:
            continue

        comp_str = "local_only" if eff_rk == 1 else "ordinary"
        target_dir = loc_dir if eff_rk == 1 else ord_dir
        exp_set = exp_loc if eff_rk == 1 else exp_ord
        fname = f"praxis-{item['slug']}.md"
        exp_set.add(fname)

        eng_sfx = " --audience local" if eff_rk == 1 else ""
        engage_cmd = f'engage {organ_id} "{item["hint_q"]}"{eng_sfx}'
        terms = _tfidf_top_terms([item["title"], item["body"]], top_k=6)
        echo_str = ", ".join(dict.fromkeys([item["title"], "praxis mine", *item["tags"], *terms]))

        md = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "decision_ledger",
                "ambient_policy": "proactive",
                "leaf_mass": int(item["leaf_mass"]),
                "domain_path": f"organ/{organ_id}/{item['slug']}",
                "parent_doorway_id": "P0:research-archives-pipelines",
                "compartment": comp_str,
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "status_badge": "active",
                "native_locator": item["locator"],
                "watershed_unit_id": item["unit_id"],
                "invoke_handle": engage_cmd,
                "source_fingerprint": _file_sha256_or_meta(item["locator"], item["unit_id"] + ":" + item["body"]),
            },
            doc_title=f"Praxis-Brain: {item['title']}",
            clusters=[
                {
                    "title": item["title"],
                    "sigil_stack": "⟨🔬⚖️⟩",
                    "semantic_shard": item["body"],
                    "latent_function": f"Recall prior Praxis Mine evaluation `{item['title']}` before re-evaluating the same external tool or repo.",
                    "rag_echo_shard": echo_str[:320],
                    "echo_vector_field": f"P0:research-archives-pipelines, organ:{organ_id}",
                    "formatted_payload": f"{item['title']} -> `{engage_cmd}`",
                }
            ],
        )
        if _write_if_changed(target_dir / fname, md):
            written += 1
        if eff_rk == 1:
            loc_count += 1
        else:
            ord_count += 1

    pruned = _prune_stale_md(ord_dir, exp_ord) + _prune_stale_md(loc_dir, exp_loc)
    return {
        "ok": True,
        "organ_id": organ_id,
        "total_items": len(cards_spec),
        "canopy_ordinary": ord_count,
        "canopy_local": loc_count,
        "written": written,
        "pruned": pruned,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def compile_project_records_local_canopy(
    estate_root: Path,
    *,
    novarag_home: Path,
    project_records_root: Path | str | None = None,
    architecture_root: Path | str | None = None,
    organ_id: str = "project_records",
    max_cards: int = MAX_PROJECT_RECORDS_CANOPY_CARDS,
) -> dict[str, Any]:
    """Compile strictly `local_only` `P_canopy` cards over Dennis project-control records + BUILD architecture dossiers.

    C-1/C-2/C-3: NEVER writes to `ordinary/`. Drops any record matching `HARD_SECRET_RE`.
    Guarantees 100% coverage of active projects, closed projects, and architecture dossiers within `<= max_cards`.
    """
    t0 = time.perf_counter()
    pr_root = resolve_project_records_root(estate_root, explicit=project_records_root)
    arch_root = resolve_architecture_root(estate_root, explicit=architecture_root)
    loc_dir = novarag_home / "canopies" / organ_id / "local"
    loc_dir.mkdir(parents=True, exist_ok=True)

    active_projects: list[dict[str, Any]] = []
    closed_projects: list[dict[str, Any]] = []
    arch_dossiers: list[dict[str, Any]] = []

    if pr_root is not None and (pr_root / "projects").is_dir():
        p_base = pr_root / "projects"
        for ent in sorted(os.scandir(p_base), key=lambda e: e.name.lower()):
            if ent.name.startswith("."):
                continue
            dp = Path(ent.path)
            pc = dp / "project-control.json"
            if is_link_or_reparse(dp) or not pc.is_file() or is_link_or_reparse(pc):
                continue
            try:
                raw_txt = pc.read_text(encoding="utf-8-sig", errors="replace")
                if screen_text_privacy(raw_txt, floor_rank=1)[0] >= 2:
                    continue
                data = json.loads(raw_txt)
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            proj = data.get("project") if isinstance(data.get("project"), dict) else {}
            cur = data.get("current") if isinstance(data.get("current"), dict) else {}
            # Enforce C-1: restricted project records NEVER enter even local shard
            if max(
                _classify_dict_compartment_fail_closed(data),
                _classify_dict_compartment_fail_closed(proj),
                _classify_dict_compartment_fail_closed(cur),
            ) >= 2:
                continue
            pid = str(proj.get("id") or ent.name).strip()
            name = str(proj.get("name") or ent.name).strip()
            status = str(proj.get("status") or "active").strip().lower()
            outcome = _clean_prose(str(proj.get("outcome") or ""), 240)
            posture = str(cur.get("posture") or "").strip()
            purpose = _clean_prose(str(cur.get("purpose_connection") or ""), 240)
            next_act = _clean_prose(str(cur.get("next_action") or ""), 220)
            upd = str(proj.get("updated_at") or cur.get("as_of") or "")
            rec = {
                "id": pid,
                "dir_name": ent.name,
                "name": name,
                "status": status,
                "posture": posture,
                "outcome": outcome,
                "purpose": purpose,
                "next_action": next_act,
                "updated_at": upd,
                "locator": pc.as_posix(),
            }
            if status == "closed":
                closed_projects.append(rec)
            else:
                active_projects.append(rec)

    if arch_root is not None and arch_root.is_dir():
        for ent in sorted(os.scandir(arch_root), key=lambda e: e.name.lower()):
            if ent.name.startswith("."):
                continue
            dp = Path(ent.path)
            if is_link_or_reparse(dp) or not dp.is_dir():
                continue
            anchor = None
            for af in ("BUILD-RECORD.md", "DESIGN-HANDOFF.md", "DESIGN-BIBLE.md", "BRAID-WORK-RECORD.md", "VERIFICATION-REPORT.md"):
                cand = dp / af
                if cand.is_file() and not is_link_or_reparse(cand):
                    anchor = cand
                    break
            if anchor is None:
                continue
            # Single unified 16KB raw buffer: screen BOTH secrets AND restricted markers/frontmatter before lead extraction
            try:
                raw_arch = anchor.read_text(encoding="utf-8-sig", errors="replace")[:16384]
            except OSError:
                raw_arch = ""
            arch_fm, md_t, md_lead = _extract_md_heading_and_lead_from_text(raw_arch, 320)
            if str(arch_fm.get("novarag_knit") or "").strip().lower() == "skip":
                continue
            if screen_text_privacy(raw_arch, fm=arch_fm, floor_rank=1)[0] >= 2:
                continue
            arch_dossiers.append(
                {
                    "id": ent.name,
                    "name": md_t or ent.name.replace("-", " ").title(),
                    "summary": md_lead or ent.name,
                    "locator": anchor.as_posix(),
                    "mtime": anchor.stat().st_mtime,
                }
            )

    active_projects.sort(key=lambda x: (x["updated_at"], x["name"]), reverse=True)
    arch_dossiers.sort(key=lambda x: (-float(x["mtime"]), x["id"]))

    expected: set[str] = set()
    written = 0
    cards_emitted = 0

    def _emit_proj_card(slug_key: str, title: str, body: str, echo_terms: list[str], locator: str, unit_id: str, leaf_mass: int, hint_q: str) -> None:
        nonlocal written, cards_emitted
        fname = f"proj-{slugify_filename(slug_key, max_len=48)}.md"
        expected.add(fname)
        engage_cmd = f'engage {organ_id} "{hint_q}" --audience local'
        md = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "project_ledger",
                "ambient_policy": "proactive",
                "leaf_mass": max(1, int(leaf_mass)),
                "domain_path": f"organ/{organ_id}/{slugify_filename(slug_key)}",
                "parent_doorway_id": "P0:company-commerce-strategy",
                "compartment": "local_only",
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "status_badge": "local_only",
                "native_locator": locator,
                "watershed_unit_id": unit_id,
                "invoke_handle": engage_cmd,
                "source_fingerprint": _file_sha256_or_meta(locator, unit_id + ":" + body),
            },
            doc_title=f"Projects-Brain: {title}",
            clusters=[
                {
                    "title": title,
                    "sigil_stack": "⟨📐🗂️🔒⟩",
                    "semantic_shard": _clean_prose(body, 520),
                    "latent_function": f"Recall tracked project state, milestones, and architecture record for `{title}` locally.",
                    "rag_echo_shard": ", ".join(dict.fromkeys([title, "project record", *echo_terms]))[:320],
                    "echo_vector_field": f"P0:company-commerce-strategy, organ:{organ_id}",
                    "formatted_payload": f"{title} -> `{engage_cmd}`",
                }
            ],
        )
        if _write_if_changed(loc_dir / fname, md):
            written += 1
        cards_emitted += 1

    # Reserve 1 slot for closed rollup (if any) and up to 5 slots for architecture dossiers
    closed_reserve = 1 if closed_projects else 0
    arch_reserve = min(len(arch_dossiers), max(1 if arch_dossiers else 0, min(6, max_cards // 4)))
    active_budget = max(1, int(max_cards) - closed_reserve - arch_reserve)

    # Emit individual cards for top active/proposed projects; roll any overflow into one compact card
    indiv_active = active_projects[: max(0, active_budget - (1 if len(active_projects) > active_budget else 0))]
    overflow_active = active_projects[len(indiv_active) :]

    for p in indiv_active:
        posture_bit = f" ({p['posture']})" if p["posture"] else ""
        body = f"Status: {p['status']}{posture_bit}. {p['outcome']} {p['purpose']} Next: {p['next_action']}"
        _emit_proj_card(
            p["dir_name"],
            p["name"],
            body,
            [p["dir_name"], p["status"], p["posture"]],
            p["locator"],
            f"{organ_id}:{p['id']}",
            1,
            p["dir_name"].replace("-", " "),
        )

    if overflow_active:
        names = "; ".join(f"{p['name']} [{p['status']}]" for p in overflow_active)
        _emit_proj_card(
            "active-projects-rollup",
            f"Additional Tracked Projects ({len(overflow_active)})",
            f"Additional active/proposed Dennis project records: {names}",
            [p["name"] for p in overflow_active],
            (pr_root / "store.json").as_posix() if pr_root else "",
            f"{organ_id}:active-rollup",
            len(overflow_active),
            "active project",
        )

    if closed_projects:
        c_names = "; ".join(f"{p['name']} ({p['dir_name']})" for p in closed_projects)
        _emit_proj_card(
            "closed-projects-rollup",
            f"Closed Dennis Project Records ({len(closed_projects)})",
            f"Completed/closed tracked projects: {c_names}",
            [p["name"] for p in closed_projects],
            (pr_root / "store.json").as_posix() if pr_root else "",
            f"{organ_id}:closed-rollup",
            len(closed_projects),
            "closed project",
        )

    # Emit architecture BUILD dossiers in remaining slots (rollup any overflow so 100% are covered)
    rem_slots = max(0, int(max_cards) - cards_emitted)
    if arch_dossiers and rem_slots > 0:
        indiv_arch = arch_dossiers[: max(0, rem_slots - (1 if len(arch_dossiers) > rem_slots else 0))]
        overflow_arch = arch_dossiers[len(indiv_arch) :]
        for a in indiv_arch:
            _emit_proj_card(
                f"arch-{a['id']}",
                f"Architecture Dossier: {a['name']}",
                f"BUILD/CONCEIVE architecture record (`projects/architecture/{a['id']}`). {a['summary']}",
                [a["id"], "architecture", "build", "conceive", "braid"],
                a["locator"],
                f"{organ_id}:arch:{a['id']}",
                1,
                a["id"].replace("-", " "),
            )
        if overflow_arch:
            a_names = "; ".join(f"{a['name']} ({a['id']})" for a in overflow_arch)
            _emit_proj_card(
                "arch-dossiers-rollup",
                f"Additional Architecture Dossiers ({len(overflow_arch)})",
                f"Additional BUILD/CONCEIVE design records: {a_names}",
                [a["id"] for a in overflow_arch],
                arch_root.as_posix() if arch_root else "",
                f"{organ_id}:arch-rollup",
                len(overflow_arch),
                "architecture",
            )

    pruned = _prune_stale_md(loc_dir, expected)
    return {
        "ok": True,
        "organ_id": organ_id,
        "projects_total": len(active_projects) + len(closed_projects),
        "architecture_total": len(arch_dossiers),
        "canopy_count": cards_emitted,
        "written": written,
        "pruned": pruned,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def compile_pursuits_local_canopy(
    estate_root: Path,
    *,
    novarag_home: Path,
    pursuits_db_path: Path | str | None = None,
    organ_id: str = "pursuits",
    max_cards: int = MAX_PURSUITS_CANOPY_CARDS,
) -> dict[str, Any]:
    """Compile strictly `local_only` `P_canopy` cards over `memory/pursuits/skill_growth_completions.sqlite`.

    C-1/C-2/C-3: NEVER writes to `ordinary/`. Drops restricted rows & `HARD_SECRET_RE` matches.
    """
    t0 = time.perf_counter()
    db_p = resolve_pursuits_db_path(estate_root, explicit=pursuits_db_path)
    loc_dir = novarag_home / "canopies" / organ_id / "local"
    loc_dir.mkdir(parents=True, exist_ok=True)
    if db_p is None or not db_p.is_file():
        pruned = _prune_stale_md(loc_dir, set())
        return {"ok": True, "organ_id": organ_id, "pursuits_total": 0, "pursuits_covered": 0, "canopy_count": 0, "written": 0, "pruned": pruned, "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2)}

    conn = _open_live_ro(db_p)
    skill_growth: list[dict[str, Any]] = []
    striving: list[dict[str, Any]] = []
    try:
        has_ds = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ds_records'").fetchone() is not None
        if has_ds:
            rows = conn.execute(
                """
                SELECT r.record_id, r.record_type, r.status, r.sensitivity, r.updated_at, v.payload_json
                FROM ds_records r
                JOIN ds_record_versions v
                  ON r.record_id = v.record_id AND r.current_version = v.version
                WHERE r.status = 'active'
                ORDER BY r.updated_at DESC
                """
            ).fetchall()
            for row in rows:
                if _classify_sensitivity_fail_closed(row["sensitivity"], allow_internal_as_ordinary=True) >= 2:
                    continue
                raw_pj = str(row["payload_json"] or "")
                if HARD_SECRET_RE.search(raw_pj) or screen_text_privacy(raw_pj, floor_rank=1)[0] >= 2:
                    continue
                try:
                    payload = json.loads(raw_pj)
                except ValueError:
                    continue
                if not isinstance(payload, dict):
                    continue
                if _classify_dict_compartment_fail_closed(payload, allow_internal_as_ordinary=True) >= 2:
                    continue
                title = str(payload.get("title") or row["record_id"]).strip()
                outcome = str(payload.get("outcome_status") or "").strip()
                verif = _clean_prose(str(payload.get("verification_summary") or payload.get("notes") or ""), 140)
                rec = {
                    "id": str(row["record_id"]),
                    "type": str(row["record_type"]),
                    "title": title,
                    "outcome": outcome,
                    "summary": verif,
                    "updated_at": str(row["updated_at"] or ""),
                }
                if rec["type"] == "skill_growth_completion":
                    skill_growth.append(rec)
                else:
                    striving.append(rec)
    finally:
        conn.close()

    expected: set[str] = set()
    written = 0
    cards_emitted = 0
    covered = 0

    def _emit_pursuit_card(slug_key: str, title: str, members: list[dict[str, Any]], desc: str) -> None:
        nonlocal written, cards_emitted, covered
        if not members:
            return
        fname = f"pursuit-{slugify_filename(slug_key, max_len=48)}.md"
        expected.add(fname)
        items_txt = "; ".join(
            f"{m['title']}" + (f" [{m['outcome']}]" if m["outcome"] else "") for m in members
        )
        first_q = members[0]["title"].split()[0] if members[0]["title"].split() else slug_key
        engage_cmd = f'engage {organ_id} "{first_q}" --audience local'
        terms = _tfidf_top_terms([m["title"] + " " + m["summary"] for m in members], top_k=8)
        md = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "pursuit_ledger",
                "ambient_policy": "proactive",
                "leaf_mass": len(members),
                "domain_path": f"organ/{organ_id}/{slugify_filename(slug_key)}",
                "parent_doorway_id": "P0:memory-continuity-cognition",
                "compartment": "local_only",
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "status_badge": "local_only",
                "native_locator": db_p.as_posix(),
                "watershed_unit_id": f"{organ_id}:{slug_key}",
                "invoke_handle": engage_cmd,
                "source_fingerprint": _file_sha256_or_meta(db_p, slug_key + ":" + items_txt),
            },
            doc_title=f"Pursuits-Brain: {title}",
            clusters=[
                {
                    "title": title,
                    "sigil_stack": "⟨🏹🌱🔒⟩",
                    "semantic_shard": _clean_prose(f"{desc} ({len(members)} records): {items_txt}", 540),
                    "latent_function": f"Recall prior striving pursuits and completed capability builds in `{title}` locally.",
                    "rag_echo_shard": ", ".join(dict.fromkeys([title, "striving pursuit", "skill growth", *terms]))[:320],
                    "echo_vector_field": f"P0:memory-continuity-cognition, organ:{organ_id}",
                    "formatted_payload": f"{title} ({len(members)} pursuits) -> `{engage_cmd}`",
                }
            ],
        )
        if _write_if_changed(loc_dir / fname, md):
            written += 1
        cards_emitted += 1
        covered += len(members)

    if skill_growth:
        _emit_pursuit_card("skill-growth-completions", "Skill Growth Completions", skill_growth, "Completed Nova skill-growth records")

    rem_slots = max(1, int(max_cards) - cards_emitted)
    if striving:
        chunk_size = max(5, math.ceil(len(striving) / rem_slots))
        for idx in range(0, len(striving), chunk_size):
            chunk = striving[idx : idx + chunk_size]
            batch_no = (idx // chunk_size) + 1
            date_span = sorted({m["updated_at"][:10] for m in chunk if m["updated_at"]})
            span_lbl = f" ({date_span[0]}..{date_span[-1]})" if len(date_span) >= 2 else (f" ({date_span[0]})" if date_span else "")
            _emit_pursuit_card(
                f"striving-batch-{batch_no:02d}",
                f"Striving Pursuits Archive #{batch_no}{span_lbl}",
                chunk,
                "Recorded striving pursuits",
            )

    pruned = _prune_stale_md(loc_dir, expected)
    return {
        "ok": True,
        "organ_id": organ_id,
        "pursuits_total": len(skill_growth) + len(striving),
        "pursuits_covered": covered,
        "canopy_count": cards_emitted,
        "written": written,
        "pruned": pruned,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def extract_markdown_folder_edges(
    folder_root: Path,
    units: list[dict[str, Any]],
    *,
    exclude_dirs: set[str] | None = None,
    max_edges: int = 800,
) -> list[dict[str, Any]]:
    """Deterministic `<50 ms` stdlib Markdown edge extractor (`[[wikilinks]]`, YAML tags, folder siblings).

    Gives zero-GPU `instant` laptops true Soft-Eyes convergence over mounted Markdown folders!
    """
    if len(units) < 2:
        return []
    by_stem: dict[str, dict[str, Any]] = {}
    by_rel: dict[str, dict[str, Any]] = {}
    by_folder: dict[str, list[dict[str, Any]]] = defaultdict(list)
    by_tag: dict[str, list[dict[str, Any]]] = defaultdict(list)

    for u in units:
        ap = Path(str(u.get("abs_path") or ""))
        stem = ap.stem.lower()
        if stem and stem not in by_stem:
            by_stem[stem] = u
        rp = str(u.get("rel_path") or "").replace("\\", "/").lower()
        if rp:
            by_rel[rp] = u
            by_rel[rp.removesuffix(".md")] = u
        folder_key = ap.parent.as_posix().lower() if ap.parent else ""
        if folder_key:
            by_folder[folder_key].append(u)

    edges: list[dict[str, Any]] = []
    seen_pairs: set[tuple[str, str, str]] = set()

    def _add_edge(u_from: dict[str, Any], u_to: dict[str, Any], rel_type: str, note: str, weight: float) -> None:
        if len(edges) >= max_edges:
            return
        if u_from["cluster_id"] == u_to["cluster_id"] or u_from["source_key"] == u_to["source_key"]:
            return
        key = (u_from["cluster_id"], u_to["cluster_id"], rel_type)
        if key in seen_pairs:
            return
        seen_pairs.add(key)
        erk = max(int(u_from.get("compartment_rk", 0)), int(u_to.get("compartment_rk", 0)))
        edges.append(
            {
                "from_cluster_id": u_from["cluster_id"],
                "to_cluster_id": u_to["cluster_id"],
                "from_ref": u_from["title"],
                "to_ref": u_to["title"],
                "from_source_id": u_from.get("source_key"),
                "to_source_id": u_to.get("source_key"),
                "from_label": u_from["title"],
                "to_label": u_to["title"],
                "rel_type": rel_type,
                "explanation": note,
                "note": note,
                "weight": weight,
                "origin": "markdown_organ_graph",
                "source_key": u_from["source_key"],
                "compartment_rk": erk,
            }
        )

    # 1. Wikilinks + YAML tags (read first unit per unique abs_path once)
    scanned_paths: set[str] = set()
    for u in units:
        ap_str = str(u.get("abs_path") or "")
        if not ap_str or ap_str in scanned_paths:
            continue
        scanned_paths.add(ap_str)
        ap = Path(ap_str)
        if not ap.is_file() or is_link_or_reparse(ap):
            continue
        try:
            raw = ap.read_text(encoding="utf-8-sig", errors="replace")[:32768]
        except OSError:
            continue
        fm, body = parse_unbounded_frontmatter(raw)
        raw_tags = fm.get("tags")
        if isinstance(raw_tags, list):
            for t in raw_tags[:12]:
                tl = str(t).strip().lower()
                if len(tl) >= 2:
                    by_tag[tl].append(u)
        elif isinstance(raw_tags, str) and raw_tags.strip():
            for t in raw_tags.split(",")[:12]:
                tl = t.strip().lower()
                if len(tl) >= 2:
                    by_tag[tl].append(u)

        for wm in WIKILINK_RE.finditer(body):
            tgt_raw = wm.group(1).strip().lower().replace("\\", "/")
            tgt = by_stem.get(Path(tgt_raw).stem.lower()) or by_rel.get(tgt_raw)
            if tgt is not None:
                _add_edge(u, tgt, "related_to", f"wikilink:{tgt_raw}", 0.9)

    # 2. Shared YAML tags (bounded per tag)
    for tag, tag_units in sorted(by_tag.items()):
        if len(tag_units) < 2 or len(tag_units) > 25:
            continue
        for i in range(len(tag_units)):
            for j in range(i + 1, min(len(tag_units), i + 5)):
                _add_edge(tag_units[i], tag_units[j], "related_to", f"shared_tag:{tag}", 0.75)

    # 3. Folder siblings (bounded clique window of 4 per subfolder)
    for _, sibs in sorted(by_folder.items()):
        if len(sibs) < 2 or len(sibs) > 40:
            continue
        for i in range(len(sibs)):
            for j in range(i + 1, min(len(sibs), i + 4)):
                _add_edge(sibs[i], sibs[j], "related_to", "folder_sibling", 0.55)

    return edges


def compile_generic_markdown_canopy(
    organ_root: Path,
    *,
    novarag_home: Path,
    organ_id: str,
    display_name: str,
    compartment: str = "ordinary",
    exclude_dirs: set[str] | None = None,
    max_canopy: int = MAX_CANOPY_PER_ORGAN,
) -> dict[str, Any]:
    """Deterministic Tier-2 Canopy compiler for `canopy_only` living Markdown folders."""
    t0 = time.perf_counter()
    comp_rk = min(1, classify_compartment_alias(compartment))
    comp_dir = "local" if comp_rk == 1 else "ordinary"
    canopy_dir = novarag_home / "canopies" / organ_id / comp_dir
    canopy_dir.mkdir(parents=True, exist_ok=True)

    md_files = iter_safe_markdown_files(organ_root, exclude_dirs=exclude_dirs or set(DEFAULT_EXCLUDE_DIRS))
    by_folder: dict[str, list[tuple[Path, str, str]]] = defaultdict(list)
    valid_files = 0
    for md in md_files:
        try:
            head = md.read_text(encoding="utf-8-sig", errors="replace")[:4000]
        except OSError:
            continue
        fm, body = parse_unbounded_frontmatter(head)
        rk, _ = screen_text_privacy(head, fm=fm, floor_rank=comp_rk)
        if rk >= 2 or rk > comp_rk:
            continue
        valid_files += 1
        rel = md.relative_to(organ_root).as_posix()
        top_folder = rel.split("/", 1)[0] if "/" in rel else "_root"
        title = str(fm.get("title") or "").strip()
        if not title:
            for ln in body.splitlines()[:15]:
                if ln.startswith("# "):
                    title = ln[2:].strip()
                    break
        title = title or md.stem
        by_folder[top_folder].append((md, title, _clean_prose(body[:500], 180)))

    budget = min(int(max_canopy), compute_canopy_budget(valid_files))
    expected: set[str] = set()
    written = 0
    cards_emitted = 0
    for folder, entries in sorted(by_folder.items(), key=lambda kv: (-len(kv[1]), kv[0]))[:budget]:
        titles = [e[1] for e in entries[:8]]
        kws = _tfidf_top_terms([f"{e[1]} {e[2]}" for e in entries[:60]], top_k=8)
        card_title = f"{display_name}: {folder.replace('_', ' ').title()}" if folder != "_root" else f"{display_name} Overview"
        shard_txt = _clean_prose(
            f"Folder canopy '{folder}' in {display_name} ({len(entries)} notes). "
            f"Topics: {', '.join(kws)}. Notes: {'; '.join(titles[:5])}.",
            520,
        )
        fname = f"folder-{slugify_filename(folder, max_len=52)}.md"
        expected.add(fname)
        md_txt = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "markdown_tree",
                "domain_path": f"canopy/{organ_id}/{slugify_filename(folder)}",
                "parent_doorway_id": "P0:research-archives-pipelines",
                "compartment": RANK_TO_COMPARTMENT[comp_rk],
                "status": "active",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "ambient_policy": "proactive",
                "leaf_mass": len(entries),
                "source_title": card_title,
                "source_channel": display_name,
                "status_badge": "local_only" if comp_rk == 1 else "active",
                "native_locator": (organ_root / folder).as_posix() if folder != "_root" else organ_root.as_posix(),
                "watershed_unit_id": f"organ:{organ_id}:folder:{slugify_filename(folder)}",
                "invoke_handle": f'engage {organ_id} "{folder}"',
                "source_fingerprint": f"sha256:{sha256_text(card_title + ':' + str(len(entries)))}",
            },
            doc_title=card_title,
            clusters=[
                {
                    "title": card_title,
                    "sigil_stack": "⟨📂🧭⟩",
                    "semantic_shard": shard_txt,
                    "latent_function": f"Point into folder '{folder}' inside mounted organ '{organ_id}'.",
                    "rag_echo_shard": _clean_prose(f"{organ_id}, {folder}, {', '.join(kws)}, {', '.join(titles[:4])}", 320),
                    "echo_vector_field": f"P0:research-archives-pipelines, organ:{organ_id}",
                    "formatted_payload": f"{display_name} ({len(entries)} notes) · `engage {organ_id} \"{folder}\"`",
                }
            ],
        )
        if _write_if_changed(canopy_dir / fname, md_txt):
            written += 1
        cards_emitted += 1

    pruned = _prune_stale_md(canopy_dir, expected)
    return {
        "ok": True,
        "organ_id": organ_id,
        "item_count": valid_files,
        "canopy_count": cards_emitted,
        "written": written,
        "pruned": pruned,
        "canopy_dir": canopy_dir.as_posix(),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


def compile_cartridge_canopy(
    db_path: Path,
    *,
    novarag_home: Path,
    organ_id: str,
    display_name: str,
    compartment: str = "ordinary",
    ceiling_rk: int = 0,
    max_canopy: int = MAX_CANOPY_PER_ORGAN,
) -> dict[str, Any]:
    """Synthesize Tier-2 `P_canopy` cards from a bare SQLite Cartridge (`PRAGMA query_only=ON; trusted_schema=OFF;`)."""
    t0 = time.perf_counter()
    comp_rk = min(1, classify_compartment_alias(compartment))
    if comp_rk > ceiling_rk:
        return {"ok": True, "organ_id": organ_id, "item_count": 0, "canopy_count": 0, "canopy_dir": None}

    comp_dir = "local" if comp_rk == 1 else "ordinary"
    canopy_dir = novarag_home / "canopies" / organ_id / comp_dir
    canopy_dir.mkdir(parents=True, exist_ok=True)

    conn = _open_cartridge_ro(db_path)
    try:
        cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(clusters)")}
        has_rk = "compartment_rk" in cols
        where = "WHERE compartment_rk <= ?" if has_rk else ""
        params = [ceiling_rk] if has_rk else []
        rows = [
            dict(r)
            for r in conn.execute(
                f"SELECT cluster_id, title, semantic_shard, rag_echo_shard FROM clusters {where} ORDER BY cluster_id ASC LIMIT 1200",
                params,
            )
        ]
    finally:
        conn.close()

    safe_rows = []
    for r in rows:
        rk_s, _ = screen_text_privacy(f"{r.get('title') or ''}\n{r.get('semantic_shard') or ''}", floor_rank=comp_rk)
        if rk_s >= 2 or rk_s > ceiling_rk:
            continue
        safe_rows.append(r)

    budget = min(int(max_canopy), compute_canopy_budget(len(safe_rows)))
    # Chunk into balanced topic canopy cards
    chunk_sz = max(1, int(math.ceil(len(safe_rows) / max(1, budget)))) if safe_rows else 1
    expected: set[str] = set()
    written = 0
    cards_emitted = 0
    for idx in range(0, len(safe_rows), chunk_sz):
        if cards_emitted >= budget:
            break
        grp = safe_rows[idx : idx + chunk_sz]
        titles = [str(g.get("title") or g["cluster_id"]) for g in grp[:6]]
        kws = _tfidf_top_terms([f"{g.get('title') or ''} {g.get('semantic_shard') or ''}" for g in grp], top_k=8)
        lead_lbl = titles[0][:48] if titles else f"Slice {cards_emitted + 1}"
        card_title = f"{display_name}: {lead_lbl}"
        shard_txt = _clean_prose(
            f"Cartridge section ({len(grp)} clusters in {display_name}): {'; '.join(titles[:5])}. "
            f"Themes: {', '.join(kws)}.",
            520,
        )
        fname = f"cart-{cards_emitted + 1:02d}-{slugify_filename(lead_lbl, max_len=40)}.md"
        expected.add(fname)
        md_txt = render_crystal_md(
            frontmatter={
                "novarag_tier": 1,
                "novarag_plane": "P_canopy",
                "producer": f"{organ_id}_canopy",
                "organ_id": organ_id,
                "morphology": "catalog",
                "domain_path": f"canopy/{organ_id}/part-{cards_emitted + 1:02d}",
                "parent_doorway_id": "P0:research-archives-pipelines",
                "compartment": RANK_TO_COMPARTMENT[comp_rk],
                "status": "evergreen",
                "salience_class": "evergreen",
                "epistemic_role": "normal",
                "stub_policy": "full",
                "ambient_policy": "proactive",
                "leaf_mass": len(grp),
                "source_title": card_title,
                "source_channel": display_name,
                "status_badge": "local_only" if comp_rk == 1 else "active",
                "native_locator": db_path.as_posix(),
                "watershed_unit_id": f"organ:{organ_id}:part-{cards_emitted + 1:02d}",
                "invoke_handle": f'engage {organ_id} "{lead_lbl[:40]}"',
                "source_fingerprint": f"sha256:{sha256_text(card_title + ':' + str(len(grp)))}",
            },
            doc_title=card_title,
            clusters=[
                {
                    "title": card_title,
                    "sigil_stack": "⟨💾🧭⟩",
                    "semantic_shard": shard_txt,
                    "latent_function": f"Route query into {display_name} cartridge section ({len(grp)} clusters).",
                    "rag_echo_shard": _clean_prose(f"{organ_id}, {', '.join(kws)}, {', '.join(titles[:4])}", 320),
                    "echo_vector_field": f"P0:research-archives-pipelines, organ:{organ_id}",
                    "formatted_payload": f"Cartridge `{organ_id}` ({len(grp)} items) · `engage {organ_id} \"<query>\"`",
                }
            ],
        )
        if _write_if_changed(canopy_dir / fname, md_txt):
            written += 1
        cards_emitted += 1

    pruned = _prune_stale_md(canopy_dir, expected)
    return {
        "ok": True,
        "organ_id": organ_id,
        "item_count": len(safe_rows),
        "canopy_count": cards_emitted,
        "written": written,
        "pruned": pruned,
        "canopy_dir": canopy_dir.as_posix(),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


# ---------------------------------------------------------------------------
# Cross-Schema `cartridge_sqlite` & Universal `engage_organ()` Privacy Firewall
# ---------------------------------------------------------------------------

def _open_cartridge_ro(db_path: Path) -> sqlite3.Connection:
    """Open any SQLite cartridge strictly read-only with `PRAGMA query_only=ON; trusted_schema=OFF;` (`ARCH2-01`)."""
    p = db_path.expanduser().resolve()
    has_wal = Path(str(p) + "-wal").exists() or Path(str(p) + "-shm").exists()
    uri = f"{p.as_uri()}?mode=ro" if has_wal else f"{p.as_uri()}?mode=ro&immutable=1"
    conn = sqlite3.connect(uri, uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON;")
    conn.execute("PRAGMA trusted_schema = OFF;")
    conn.execute("PRAGMA busy_timeout = 2000;")
    return conn


def _tokenize_fts_terms(query: str, max_terms: int = 12) -> list[str]:
    out: list[str] = []
    seen: set[str] = set()
    for m in TOKEN_RE.finditer(query or ""):
        raw = m.group(0).lower()
        for sub in re.sub(r"[^a-z0-9_]", " ", raw).split():
            if len(sub) >= 2 and sub not in STOPWORDS and sub not in seen:
                seen.add(sub)
                out.append(sub)
                if len(out) >= max_terms:
                    return out
    return out


def _engage_cartridge_sqlite(
    db_path: Path,
    query: str,
    *,
    organ_id: str,
    organ_compartment_rk: int,
    ceiling_rk: int,
    limit: int = 8,
    filter_organ_id: str | None = None,
) -> list[dict[str, Any]]:
    """Cross-schema read-only SQLite cartridge search working identically on native AND Portable shards (`ARCH2-01`, `ARCH2-02`)."""
    conn = _open_cartridge_ro(db_path)
    try:
        tables = {str(r[0]) for r in conn.execute("SELECT name FROM sqlite_master WHERE type='table'")}
        if "clusters" not in tables:
            return []
        cl_cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(clusters)")}
        has_fts = "clusters_fts" in tables
        has_cm = "crystal_meta" in tables
        has_src = "sources" in tables
        cm_cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(crystal_meta)")} if has_cm else set()
        src_cols = {str(r[1]) for r in conn.execute("PRAGMA table_info(sources)")} if has_src else set()

        has_rk_col = "compartment_rk" in cl_cols
        # Fail closed if compartment_rk column is absent AND organ is not strictly ordinary!
        if not has_rk_col and organ_compartment_rk > 0 and ceiling_rk == 0:
            raise OrganError(
                f"Cartridge '{organ_id}' lacks compartment_rk column under off_prem ceiling",
                code="COMPARTMENT_VIOLATION",
            )

        terms = _tokenize_fts_terms(query)
        common_cols = [c for c in ("cluster_id", "source_key", "title", "semantic_shard", "rag_echo_shard", "latent_function", "formatted_payload", "compartment", "compartment_rk") if c in cl_cols]
        sel_parts = [f"c.{c}" for c in common_cols]
        joins = []
        where_parts = []
        params: list[Any] = []

        if has_cm:
            joins.append("LEFT JOIN crystal_meta cm ON cm.cluster_id = c.cluster_id")
            for cm_c in ("plane", "organ_id", "invoke_handle", "native_locator", "status", "source_title", "source_channel"):
                if cm_c in cm_cols:
                    sel_parts.append(f"cm.{cm_c}")
            if "status" in cm_cols:
                where_parts.append("(cm.status IS NULL OR cm.status IN ('active', 'evergreen'))")
            if filter_organ_id and "organ_id" in cm_cols:
                where_parts.append("cm.organ_id = ?")
                params.append(filter_organ_id)
        if has_src and "source_key" in cl_cols:
            joins.append("LEFT JOIN sources s ON s.source_key = c.source_key")
            if "is_active" in src_cols:
                where_parts.append("(s.is_active IS NULL OR s.is_active = 1)")
        if has_rk_col:
            where_parts.append("c.compartment_rk <= ?")
            params.append(ceiling_rk)

        raw_rows: list[dict[str, Any]] = []
        if has_fts and terms:
            fts_expr = " OR ".join(f'"{t}"' for t in terms)
            # Zero-arg `bm25(clusters_fts)` is schema-agnostic across native and Portable FTS5 definitions!
            where_sql = (" AND " + " AND ".join(where_parts)) if where_parts else ""
            sql = (
                f"WITH fts AS ("
                f"  SELECT cluster_id, bm25(clusters_fts) AS bm25_raw "
                f"  FROM clusters_fts WHERE clusters_fts MATCH ? "
                f"  ORDER BY bm25_raw ASC LIMIT 256"
                f") "
                f"SELECT {', '.join(sel_parts)}, fts.bm25_raw "
                f"FROM fts JOIN clusters c ON c.cluster_id = fts.cluster_id "
                f"{' '.join(joins)} "
                f"WHERE 1=1{where_sql} "
                f"ORDER BY fts.bm25_raw ASC LIMIT ?"
            )
            try:
                raw_rows = [dict(r) for r in conn.execute(sql, [fts_expr, *params, max(limit * 4, 32)])]
            except sqlite3.OperationalError:
                raw_rows = []

        if not raw_rows:
            # Fallback LIKE scan over title / semantic_shard
            where_all = list(where_parts)
            p_all = list(params)
            if terms:
                like_clauses = []
                for t in terms[:5]:
                    esc = t.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
                    like_clauses.append("(LOWER(c.title) LIKE ? ESCAPE '\\' OR LOWER(c.semantic_shard) LIKE ? ESCAPE '\\')")
                    p_all.extend([f"%{esc}%", f"%{esc}%"])
                where_all.append("(" + " OR ".join(like_clauses) + ")")
            w_sql = (" WHERE " + " AND ".join(where_all)) if where_all else ""
            sql = (
                f"SELECT {', '.join(sel_parts)}, 0.0 AS bm25_raw "
                f"FROM clusters c {' '.join(joins)}{w_sql} LIMIT ?"
            )
            raw_rows = [dict(r) for r in conn.execute(sql, [*p_all, max(limit * 4, 32)])]

        hits: list[dict[str, Any]] = []
        for r in raw_rows:
            row_rk = int(r.get("compartment_rk", organ_compartment_rk) or 0)
            if row_rk > ceiling_rk:
                continue
            blob = "\n".join(str(r.get(k) or "") for k in ("title", "semantic_shard", "rag_echo_shard", "formatted_payload"))
            scr_rk, _ = screen_text_privacy(blob, floor_rank=row_rk)
            # Drop rk>=2 ALWAYS (even under local); drop rk==1 under off_prem!
            if scr_rk >= 2 or scr_rk > ceiling_rk:
                continue
            bm_score = max(0.0, -float(r.get("bm25_raw") or 0.0))
            title_low = str(r.get("title") or "").lower()
            title_bonus = sum(1.5 for t in terms if t in title_low)
            hits.append(
                {
                    "cluster_id": r["cluster_id"],
                    "organ_id": r.get("organ_id") or organ_id,
                    "plane": r.get("plane") or "P3",
                    "title": str(r.get("title") or r["cluster_id"]),
                    "source_title": r.get("source_title"),
                    "source_channel": r.get("source_channel"),
                    "excerpt": _clean_prose(str(r.get("semantic_shard") or r.get("formatted_payload") or ""), 280),
                    "invoke_handle": r.get("invoke_handle") or r.get("native_locator") or r["cluster_id"],
                    "compartment": RANK_TO_COMPARTMENT[min(1, scr_rk)],
                    "score": round(bm_score + title_bonus, 4),
                }
            )
        hits.sort(key=lambda h: (-float(h["score"]), h["cluster_id"]))
        return hits[:limit]
    finally:
        conn.close()


def _engage_lucerna_sqlite(
    db_path: Path,
    query: str,
    *,
    organ_id: str,
    limit: int = 8,
    collection: str | None = None,
    subject: str | None = None,
    dossier: str | None = None,
) -> list[dict[str, Any]]:
    """Native read-only Lucerna `source_search` FTS5 + `library_metadata`/`research_dossiers` forest drill."""
    conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("PRAGMA trusted_schema = OFF;")
        conn.execute("PRAGMA busy_timeout = 2000;")

        terms = _tokenize_fts_terms(query)
        allowed_doc_ids: set[str] | None = None

        # Optional `--collection` filter
        if collection:
            col_q = collection.strip().lower()
            col_ids = [
                str(r["id"])
                for r in conn.execute("SELECT id, title FROM research_collections")
                if col_q in str(r["id"]).lower() or col_q in str(r["title"]).lower()
            ]
            if not col_ids:
                return []
            ph = ",".join("?" for _ in col_ids)
            allowed_doc_ids = {str(r[0]) for r in conn.execute(f"SELECT document_id FROM collection_documents WHERE collection_id IN ({ph})", col_ids)}

        # Optional `--dossier` filter (`P2-D3`: unmatched dossier returns [] immediately!)
        dossier_hits: list[dict[str, Any]] = []
        dossier_docs_map: dict[str, set[str]] = {}
        matched_dossier = False
        try:
            for r in conn.execute("SELECT id, body FROM research_dossiers"):
                try:
                    bd = json.loads(str(r["body"] or "{}"))
                except ValueError:
                    continue
                d_title = str(bd.get("title") or r["id"])
                d_q = str(bd.get("question") or "")
                d_docs = [str(x) for x in (bd.get("document_ids") or [])]
                if dossier:
                    dq = dossier.strip().lower()
                    if dq not in str(r["id"]).lower() and dq not in d_title.lower():
                        continue
                    matched_dossier = True
                    allowed_doc_ids = set(d_docs) if allowed_doc_ids is None else (allowed_doc_ids & set(d_docs))
                blob = f"{d_title} {d_q}".lower()
                ov = sum(1 for t in terms if t in blob)
                if ov >= 1 or dossier:
                    dossier_docs_map[str(r["id"])] = set(d_docs)
                    dossier_hits.append(
                        {
                            "kind": "dossier",
                            "id": str(r["id"]),
                            "organ_id": organ_id,
                            "title": d_title,
                            "excerpt": _clean_prose(d_q, 240),
                            "leaf_mass": len(d_docs),
                            "score": round(10.0 + ov * 2.0, 3),
                        }
                    )
        except sqlite3.OperationalError:
            pass
        if dossier and not matched_dossier:
            return []

        # Optional `--subject` filter (`P2-D3`: unmatched subject or empty intersection returns [] immediately!)
        if subject:
            subj_q = subject.strip().lower()
            subj_docs: set[str] = set()
            for tbl in ("catalogue_overrides", "library_discovery"):
                try:
                    for did, bstr in conn.execute(f"SELECT document_id, body FROM {tbl}"):
                        if subj_q in str(bstr or "").lower():
                            subj_docs.add(str(did))
                except sqlite3.OperationalError:
                    continue
            allowed_doc_ids = subj_docs if allowed_doc_ids is None else (allowed_doc_ids & subj_docs)

        if allowed_doc_ids is not None:
            if not allowed_doc_ids:
                return []
            # When scoped by collection/subject/dossier, keep only dossiers whose docs intersect allowed_doc_ids!
            dossier_hits = [
                dh for dh in dossier_hits
                if dossier_docs_map.get(str(dh.get("id") or ""), set()) & allowed_doc_ids
            ]

        doc_hits: dict[str, dict[str, Any]] = {}
        # Fast path when narrowed to a small collection/dossier/subject (<=120 docs):
        # score directly over `library_metadata` first (avoids scanning 1.65 GB FTS5 for 37 docs!)
        if allowed_doc_ids is not None and len(allowed_doc_ids) <= 120:
            ph = ",".join("?" for _ in allowed_doc_ids)
            for r in conn.execute(
                f"SELECT document_id, title, summary, authors, arxiv_id FROM library_metadata WHERE document_id IN ({ph})",
                sorted(allowed_doc_ids),
            ):
                did = str(r["document_id"])
                blob = f"{r['title'] or ''} {r['summary'] or ''}".lower()
                ov = sum(1 for t in terms if t in blob)
                if terms and ov == 0:
                    continue
                doc_hits[did] = {
                    "kind": "document",
                    "document_id": did,
                    "organ_id": organ_id,
                    "title": str(r["title"] or did),
                    "authors": str(r["authors"] or ""),
                    "arxiv_id": r["arxiv_id"],
                    "section_title": "",
                    "excerpt": _clean_prose(str(r["summary"] or ""), 260),
                    "score": round(4.0 + float(ov) * 2.5, 4),
                }

        # 1. Native `source_search` FTS5 full-text drill (AND-first `rank` CTE avoids full-corpus OR sort on 1.65 GB DB!)
        if terms and len(doc_hits) < limit:
            fts_candidates: list[tuple[str, bool]] = []
            if len(terms) >= 2:
                fts_candidates.append((" ".join(f'"{t}"' for t in terms[:6]), True))
                # Pairwise fallback with the longest/most specific 2 terms
                by_len = sorted(terms, key=lambda t: (-len(t), t))
                pair_expr = f'"{by_len[0]}" "{by_len[1]}"'
                if pair_expr != fts_candidates[0][0]:
                    fts_candidates.append((pair_expr, True))
                fts_candidates.append((" OR ".join(f'"{t}"' for t in terms[:6]), False))
            else:
                fts_candidates.append((f'"{terms[0]}"', True))

            for fts_expr, use_rank_order in fts_candidates:
                if len(doc_hits) >= limit:
                    break
                try:
                    if use_rank_order:
                        sql_fts = (
                            "WITH fts AS ("
                            "  SELECT document_id, section_title, substr(text, 1, 260) AS snippet, rank AS bm25_raw "
                            "  FROM source_search WHERE source_search MATCH ? "
                            "  ORDER BY rank LIMIT 48"
                            ") "
                            "SELECT fts.document_id, fts.section_title, fts.snippet, fts.bm25_raw, "
                            "       lm.title, lm.summary, lm.authors, lm.arxiv_id "
                            "FROM fts JOIN library_metadata lm ON lm.document_id = fts.document_id"
                        )
                    else:
                        # Bounded OR scan without sorting 100k+ blocks on spinning HDD; score hits in Python
                        sql_fts = (
                            "WITH fts AS ("
                            "  SELECT document_id, section_title, substr(text, 1, 260) AS snippet, 0.0 AS bm25_raw "
                            "  FROM source_search WHERE source_search MATCH ? LIMIT 64"
                            ") "
                            "SELECT fts.document_id, fts.section_title, fts.snippet, fts.bm25_raw, "
                            "       lm.title, lm.summary, lm.authors, lm.arxiv_id "
                            "FROM fts JOIN library_metadata lm ON lm.document_id = fts.document_id"
                        )
                    rows = conn.execute(sql_fts, (fts_expr,)).fetchall()
                    for r in rows:
                        did = str(r["document_id"])
                        if allowed_doc_ids is not None and did not in allowed_doc_ids:
                            continue
                        snip_txt = str(r["snippet"] or r["summary"] or "")
                        blob_low = f"{r['title'] or ''} {r['section_title'] or ''} {snip_txt}".lower()
                        term_ov = sum(1 for t in terms if t in blob_low)
                        base_sc = max(0.0, -float(r["bm25_raw"] or 0.0)) if use_rank_order else 0.0
                        sc = base_sc + term_ov * 2.0 + (4.0 if use_rank_order else 0.0)
                        if did not in doc_hits or sc > doc_hits[did]["score"]:
                            doc_hits[did] = {
                                "kind": "document",
                                "document_id": did,
                                "organ_id": organ_id,
                                "title": str(r["title"] or did),
                                "authors": str(r["authors"] or ""),
                                "arxiv_id": r["arxiv_id"],
                                "section_title": str(r["section_title"] or ""),
                                "excerpt": _clean_prose(snip_txt, 260),
                                "score": round(sc, 4),
                            }
                except sqlite3.OperationalError:
                    continue

        # 2. Metadata title/summary fallback (ensures collection/subject/title queries always match cleanly)
        if len(doc_hits) < limit:
            for r in conn.execute("SELECT document_id, title, summary, authors, arxiv_id FROM library_metadata"):
                did = str(r["document_id"])
                if did in doc_hits:
                    continue
                if allowed_doc_ids is not None and did not in allowed_doc_ids:
                    continue
                blob = f"{r['title'] or ''} {r['summary'] or ''}".lower()
                ov = sum(1 for t in terms if t in blob)
                if terms and ov == 0:
                    continue
                doc_hits[did] = {
                    "kind": "document",
                    "document_id": did,
                    "organ_id": organ_id,
                    "title": str(r["title"] or did),
                    "authors": str(r["authors"] or ""),
                    "arxiv_id": r["arxiv_id"],
                    "section_title": "",
                    "excerpt": _clean_prose(str(r["summary"] or ""), 260),
                    "score": round(float(ov) * 1.5, 4),
                }

        combined = sorted(
            [*dossier_hits[:2], *doc_hits.values()],
            key=lambda h: (-float(h["score"]), str(h.get("title") or "")),
        )
        return combined[:limit]
    finally:
        conn.close()


def _engage_dunbar_sqlite(
    db_path: Path,
    query: str,
    *,
    organ_id: str,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Local-only Dunbar Rolodex search (`audience == 'local'` enforced upstream!)."""
    conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA query_only = ON;")
        conn.execute("PRAGMA trusted_schema = OFF;")
        conn.execute("PRAGMA busy_timeout = 2000;")

        terms = _tokenize_fts_terms(query)
        q_low = (query or "").strip().lower()
        people_by_id: dict[str, dict[str, Any]] = {}
        for r in conn.execute(
            "SELECT person_id, display_name, full_name, circle, status, sensitivity, summary "
            "FROM people "
            "WHERE LOWER(COALESCE(status, '')) = 'active' "
            "AND LOWER(COALESCE(sensitivity, 'private')) != 'restricted'"
        ):
            pd = dict(r)
            if HARD_SECRET_RE.search(f"{pd.get('display_name') or ''} {pd.get('summary') or ''}"):
                continue
            people_by_id[str(pd["person_id"])] = pd

        aliases_by_pid: dict[str, list[str]] = defaultdict(list)
        for r in conn.execute("SELECT person_id, alias FROM aliases"):
            pid = str(r["person_id"])
            al = str(r["alias"] or "").strip()
            if pid in people_by_id and al and not HARD_SECRET_RE.search(al):
                aliases_by_pid[pid].append(al)

        matched_scores: dict[str, float] = {}
        matched_snippets: dict[str, list[str]] = defaultdict(list)

        # 1. Name / alias / summary match
        for pid, p in people_by_id.items():
            blob = " ".join(
                [str(p.get("display_name") or ""), str(p.get("full_name") or ""), str(p.get("summary") or ""), *aliases_by_pid.get(pid, [])]
            ).lower()
            if q_low and q_low in blob:
                matched_scores[pid] = matched_scores.get(pid, 0.0) + 8.0
            else:
                ov = sum(1 for t in terms if t in blob)
                if ov > 0:
                    matched_scores[pid] = matched_scores.get(pid, 0.0) + 3.0 * ov

        # 2. Active non-restricted items_fts match
        if terms:
            fts_expr = " OR ".join(f'"{t}"' for t in terms)
            try:
                for r in conn.execute(
                    "SELECT f.item_id, f.person_id, i.category, i.text, bm25(items_fts) AS bm "
                    "FROM items_fts f JOIN items i ON i.item_id = f.item_id "
                    "WHERE items_fts MATCH ? "
                    "AND LOWER(COALESCE(i.status, '')) = 'active' "
                    "AND LOWER(COALESCE(i.sensitivity, 'private')) != 'restricted' "
                    "ORDER BY bm ASC LIMIT 40",
                    (fts_expr,),
                ):
                    pid = str(r["person_id"])
                    txt = str(r["text"] or "")
                    if pid not in people_by_id or HARD_SECRET_RE.search(txt):
                        continue
                    matched_scores[pid] = matched_scores.get(pid, 0.0) + max(0.5, -float(r["bm"] or 0.0))
                    if len(matched_snippets[pid]) < 3:
                        matched_snippets[pid].append(f"[{r['category']}] {_clean_prose(txt, 140)}")
            except sqlite3.OperationalError:
                pass

        hits: list[dict[str, Any]] = []
        for pid, sc in sorted(matched_scores.items(), key=lambda kv: (-kv[1], kv[0]))[:limit]:
            p = people_by_id[pid]
            snips = matched_snippets.get(pid) or ([_clean_prose(str(p.get("summary") or ""), 160)] if p.get("summary") else [])
            hits.append(
                {
                    "person_id": pid,
                    "organ_id": organ_id,
                    "display_name": p["display_name"],
                    "circle": p["circle"],
                    "aliases": aliases_by_pid.get(pid, [])[:5],
                    "excerpt": " | ".join(snips),
                    "compartment": "local_only",
                    "score": round(sc, 4),
                }
            )
        return hits
    finally:
        conn.close()


def _engage_markdown_tree(
    organ_root: Path,
    query: str,
    *,
    organ_id: str,
    organ_compartment_rk: int,
    ceiling_rk: int,
    exclude_dirs: set[str] | None = None,
    limit: int = 8,
    wall_budget_ms: float = 1500.0,
) -> list[dict[str, Any]]:
    """Direct Markdown tree search with mandatory C-4/C-5 screening and symlink rejection (`ARCH2-02`)."""
    t0 = time.perf_counter()
    terms = _tokenize_fts_terms(query)
    if not terms or not organ_root.is_dir() or is_link_or_reparse(organ_root):
        return []
    hits: list[dict[str, Any]] = []
    for md in iter_safe_markdown_files(organ_root, exclude_dirs=exclude_dirs or set(DEFAULT_EXCLUDE_DIRS)):
        if ((time.perf_counter() - t0) * 1000.0) > wall_budget_ms:
            break
        try:
            raw = md.read_text(encoding="utf-8-sig", errors="replace")[:65536]
        except OSError:
            continue
        fm, body = parse_unbounded_frontmatter(raw)
        eff_rk, _ = screen_text_privacy(raw, fm=fm, floor_rank=organ_compartment_rk)
        # Drop rk>=2 ALWAYS (even under local); drop rk==1 unless audience=="local"!
        if eff_rk >= 2 or eff_rk > ceiling_rk:
            continue
        low = raw.lower()
        matched_t = [t for t in terms if t in low]
        if not matched_t:
            continue
        title = str(fm.get("title") or "").strip()
        if not title:
            for ln in body.splitlines()[:15]:
                if ln.startswith("# "):
                    title = ln[2:].strip()
                    break
        title = title or md.stem
        rel = md.relative_to(organ_root).as_posix()
        # Find best matching paragraph
        excerpt = _clean_prose(body[:400], 240)
        for para in body.split("\n\n"):
            if any(t in para.lower() for t in matched_t):
                excerpt = _clean_prose(para, 240)
                break
        sc = float(len(matched_t)) * 2.0 + sum(1.0 for t in matched_t if t in title.lower())
        hits.append(
            {
                "organ_id": organ_id,
                "title": title,
                "rel_path": rel,
                "native_locator": md.as_posix(),
                "excerpt": excerpt,
                "compartment": RANK_TO_COMPARTMENT[min(1, eff_rk)],
                "score": round(sc, 4),
            }
        )
    hits.sort(key=lambda h: (-float(h["score"]), h["rel_path"]))
    return hits[:limit]


def _engage_omnara_dossiers(
    roots: list[Path],
    query: str,
    *,
    organ_id: str,
    ceiling_rk: int,
    skip_dirs: set[str] | None = None,
    limit: int = 8,
    wall_budget_ms: float = 1500.0,
) -> list[dict[str, Any]]:
    """Read-only search across Omnara campaigns & research dossiers with C-4/C-5 screening."""
    t0 = time.perf_counter()
    terms = _tokenize_fts_terms(query)
    if not terms or not roots:
        return []
    eff_skips = skip_dirs if skip_dirs is not None else set(_RESEARCH_SKIP_DIRS)
    hits: list[dict[str, Any]] = []
    for rroot in roots:
        if is_link_or_reparse(rroot) or not rroot.is_dir():
            continue
        try:
            entries = sorted(os.scandir(rroot), key=lambda e: e.name.lower())
        except OSError:
            continue
        for ent in entries:
            if ((time.perf_counter() - t0) * 1000.0) > wall_budget_ms:
                break
            if ent.name.startswith(".") or ent.name.lower() in eff_skips or _is_praxis_folder_name(ent.name):
                continue
            dp = Path(ent.path)
            if is_link_or_reparse(dp) or not dp.is_dir():
                continue
            title = ""
            inquiry = ""
            status = "dossier"
            cj_raw = ""
            cj_floor_rk = 0
            cj_p = dp / "campaign.json"
            if cj_p.is_file() and not is_link_or_reparse(cj_p):
                try:
                    cj_raw = cj_p.read_text(encoding="utf-8-sig", errors="replace")[:32768]
                    cj = json.loads(cj_raw)
                    if isinstance(cj, dict):
                        cj_floor_rk = max(cj_floor_rk, _classify_dict_compartment_fail_closed(cj))
                        title = str(cj.get("title") or "").strip()
                        inquiry = str(cj.get("canonical_inquiry") or "").strip()
                        status = str(cj.get("status") or "campaign").strip()
                except (OSError, ValueError):
                    pass
            anchor = None
            raw_doc = ""
            doc_fm: dict[str, Any] = {}
            for af in _DOSSIER_ANCHOR_FILES:
                cand = dp / af
                if cand.is_file() and not is_link_or_reparse(cand):
                    anchor = cand
                    try:
                        raw_doc = cand.read_text(encoding="utf-8-sig", errors="replace")[:65536]
                    except OSError:
                        raw_doc = ""
                    doc_fm, _ = parse_unbounded_frontmatter(raw_doc)
                    break
            if not title and anchor is None:
                continue
            if str(doc_fm.get("novarag_knit") or "").strip().lower() == "skip":
                continue
            blob = f"{ent.name}\n{title}\n{inquiry}\n{cj_raw}\n{raw_doc}"
            eff_rk, _ = screen_text_privacy(blob, fm=doc_fm, floor_rank=cj_floor_rk)
            if eff_rk >= 2 or eff_rk > ceiling_rk:
                continue
            low = blob.lower()
            matched = [t for t in terms if t in low]
            if not matched:
                continue
            title = title or ent.name
            excerpt = _clean_prose(inquiry or raw_doc[:400], 260)
            for para in raw_doc.split("\n\n"):
                if any(t in para.lower() for t in matched):
                    excerpt = _clean_prose(para, 260)
                    break
            sc = float(len(matched)) * 2.0 + sum(1.5 for t in matched if t in title.lower())
            hits.append(
                {
                    "organ_id": organ_id,
                    "dossier_id": ent.name,
                    "title": title,
                    "status": status,
                    "native_locator": (anchor or cj_p).as_posix(),
                    "excerpt": excerpt,
                    "compartment": RANK_TO_COMPARTMENT[min(1, eff_rk)],
                    "score": round(sc, 4),
                }
            )
    hits.sort(key=lambda h: (-float(h["score"]), h["dossier_id"]))
    return hits[:limit]


def _engage_datameistro_sqlite(
    db_path: Path | None,
    query: str,
    *,
    organ_id: str,
    organ_compartment_rk: int,
    ceiling_rk: int,
    companion_roots: list[Path] | None = None,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Read-only search over Datameistro `ds_records`/`ds_record_versions` SQLite (+ optional praxis mine dirs)."""
    terms = _tokenize_fts_terms(query)
    if not terms:
        return []
    hits: list[dict[str, Any]] = []
    if db_path is not None and db_path.is_file() and not is_link_or_reparse(db_path):
        conn = _open_live_ro(db_path)
        try:
            has_ds = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ds_records'").fetchone() is not None
            if has_ds:
                rows = conn.execute(
                    """
                    SELECT r.record_id, r.record_type, r.status, r.sensitivity, r.updated_at, v.payload_json
                    FROM ds_records r
                    JOIN ds_record_versions v
                      ON r.record_id = v.record_id AND r.current_version = v.version
                    WHERE r.status = 'active'
                    """
                ).fetchall()
                for row in rows:
                    row_sens_rk = _classify_sensitivity_fail_closed(row["sensitivity"], allow_internal_as_ordinary=(organ_compartment_rk == 0))
                    if row_sens_rk >= 2:
                        continue
                    floor_rk = max(organ_compartment_rk, row_sens_rk)
                    raw_pj = str(row["payload_json"] or "")
                    if HARD_SECRET_RE.search(raw_pj):
                        continue
                    try:
                        payload = json.loads(raw_pj)
                    except ValueError:
                        continue
                    if not isinstance(payload, dict):
                        continue
                    floor_rk = max(floor_rk, _classify_dict_compartment_fail_closed(payload, allow_internal_as_ordinary=(organ_compartment_rk == 0)))
                    if floor_rk >= 2 or floor_rk > ceiling_rk:
                        continue
                    title = str(
                        payload.get("title")
                        or payload.get("candidate_key")
                        or payload.get("pursuit_key")
                        or payload.get("source_key")
                        or row["record_id"]
                    ).strip()
                    summ = _clean_prose(
                        " ".join(
                            str(payload.get(k) or "")
                            for k in ("disposition", "candidate_status", "outcome_status", "summary", "capability_delta", "verification_summary", "notes")
                        ),
                        300,
                    )
                    blob = f"{title}\n{row['record_type']}\n{summ}\n{raw_pj[:2000]}"
                    eff_rk, _ = screen_text_privacy(blob, floor_rank=floor_rk)
                    if eff_rk >= 2 or eff_rk > ceiling_rk:
                        continue
                    low = blob.lower()
                    matched = [t for t in terms if t in low]
                    if not matched:
                        continue
                    sc = float(len(matched)) * 2.0 + sum(1.5 for t in matched if t in title.lower())
                    hits.append(
                        {
                            "organ_id": organ_id,
                            "record_id": str(row["record_id"]),
                            "record_type": str(row["record_type"]),
                            "title": title,
                            "disposition": str(payload.get("disposition") or payload.get("candidate_status") or payload.get("outcome_status") or ""),
                            "native_locator": db_path.as_posix(),
                            "excerpt": summ,
                            "compartment": RANK_TO_COMPARTMENT[min(1, eff_rk)],
                            "score": round(sc, 4),
                        }
                    )
        finally:
            conn.close()

    if companion_roots:
        for rroot in companion_roots:
            if is_link_or_reparse(rroot) or not rroot.is_dir():
                continue
            try:
                entries = sorted(os.scandir(rroot), key=lambda e: e.name.lower())
            except OSError:
                continue
            for ent in entries:
                if ent.name.startswith(".") or not _is_praxis_folder_name(ent.name):
                    continue
                dp = Path(ent.path)
                if is_link_or_reparse(dp) or not dp.is_dir():
                    continue
                anchor = next((dp / af for af in _PRAXIS_FOLDER_ANCHORS if (dp / af).is_file() and not is_link_or_reparse(dp / af)), None)
                if anchor is None:
                    continue
                try:
                    raw_txt = anchor.read_text(encoding="utf-8-sig", errors="replace")[:32768]
                except OSError:
                    continue
                mine_fm, md_t, md_lead = _extract_md_heading_and_lead_from_text(raw_txt, 240)
                if str(mine_fm.get("novarag_knit") or "").strip().lower() == "skip":
                    continue
                eff_rk, _ = screen_text_privacy(raw_txt, fm=mine_fm, floor_rank=organ_compartment_rk)
                if eff_rk >= 2 or eff_rk > ceiling_rk:
                    continue
                low = (ent.name + "\n" + raw_txt).lower()
                matched = [t for t in terms if t in low]
                if not matched:
                    continue
                sc = float(len(matched)) * 2.0 + sum(1.0 for t in matched if t in (md_t or ent.name).lower())
                hits.append(
                    {
                        "organ_id": organ_id,
                        "record_id": f"folder:{ent.name}",
                        "record_type": "praxis_folder",
                        "title": md_t or ent.name,
                        "disposition": "dossier",
                        "native_locator": anchor.as_posix(),
                        "excerpt": md_lead,
                        "compartment": RANK_TO_COMPARTMENT[min(1, eff_rk)],
                        "score": round(sc, 4),
                    }
                )

    hits.sort(key=lambda h: (-float(h["score"]), h["record_id"]))
    return hits[:limit]


def _engage_project_records(
    projects_root: Path | None,
    architecture_root: Path | None,
    query: str,
    *,
    organ_id: str,
    limit: int = 8,
) -> list[dict[str, Any]]:
    """Strictly `local_only` read-only search across Dennis project-control records + architecture BUILD dossiers."""
    terms = _tokenize_fts_terms(query)
    if not terms:
        return []
    hits: list[dict[str, Any]] = []
    if projects_root is not None and (projects_root / "projects").is_dir():
        for ent in sorted(os.scandir(projects_root / "projects"), key=lambda e: e.name.lower()):
            if ent.name.startswith("."):
                continue
            dp = Path(ent.path)
            pc = dp / "project-control.json"
            if is_link_or_reparse(dp) or not pc.is_file() or is_link_or_reparse(pc):
                continue
            try:
                raw_txt = pc.read_text(encoding="utf-8-sig", errors="replace")
                if HARD_SECRET_RE.search(raw_txt):
                    continue
                data = json.loads(raw_txt)
            except (OSError, ValueError):
                continue
            if not isinstance(data, dict):
                continue
            proj = data.get("project") if isinstance(data.get("project"), dict) else {}
            cur = data.get("current") if isinstance(data.get("current"), dict) else {}
            if max(
                _classify_dict_compartment_fail_closed(data),
                _classify_dict_compartment_fail_closed(proj),
                _classify_dict_compartment_fail_closed(cur),
            ) >= 2:
                continue
            if screen_text_privacy(raw_txt, floor_rank=1)[0] >= 2:
                continue
            name = str(proj.get("name") or ent.name).strip()
            status = str(proj.get("status") or "active").strip()
            posture = str(cur.get("posture") or "").strip()
            blob = " ".join(
                str(x or "")
                for x in (
                    ent.name,
                    name,
                    status,
                    posture,
                    proj.get("outcome"),
                    cur.get("purpose_connection"),
                    cur.get("next_action"),
                    cur.get("next_decision"),
                )
            )
            low = blob.lower()
            matched = [t for t in terms if t in low]
            if not matched:
                continue
            sc = float(len(matched)) * 2.0 + sum(1.5 for t in matched if t in name.lower())
            hits.append(
                {
                    "organ_id": organ_id,
                    "kind": "project_control",
                    "project_id": str(proj.get("id") or ent.name),
                    "title": name,
                    "status": status,
                    "posture": posture,
                    "native_locator": pc.as_posix(),
                    "excerpt": _clean_prose(f"{cur.get('purpose_connection') or proj.get('outcome') or ''} Next: {cur.get('next_action') or ''}", 280),
                    "compartment": "local_only",
                    "score": round(sc, 4),
                }
            )

    if architecture_root is not None and architecture_root.is_dir():
        for ent in sorted(os.scandir(architecture_root), key=lambda e: e.name.lower()):
            if ent.name.startswith("."):
                continue
            dp = Path(ent.path)
            if is_link_or_reparse(dp) or not dp.is_dir():
                continue
            anchor = next(
                (
                    dp / af
                    for af in ("BUILD-RECORD.md", "DESIGN-HANDOFF.md", "DESIGN-BIBLE.md", "BRAID-WORK-RECORD.md", "VERIFICATION-REPORT.md")
                    if (dp / af).is_file() and not is_link_or_reparse(dp / af)
                ),
                None,
            )
            if anchor is None:
                continue
            try:
                raw_txt = anchor.read_text(encoding="utf-8-sig", errors="replace")[:32768]
            except OSError:
                continue
            arch_fm, md_t, md_lead = _extract_md_heading_and_lead_from_text(raw_txt, 260)
            if str(arch_fm.get("novarag_knit") or "").strip().lower() == "skip":
                continue
            if screen_text_privacy(raw_txt, fm=arch_fm, floor_rank=1)[0] >= 2:
                continue
            low = (ent.name + "\n" + raw_txt).lower()
            matched = [t for t in terms if t in low]
            if not matched:
                continue
            sc = float(len(matched)) * 2.0 + sum(1.5 for t in matched if t in (md_t or ent.name).lower())
            hits.append(
                {
                    "organ_id": organ_id,
                    "kind": "architecture_dossier",
                    "project_id": f"arch:{ent.name}",
                    "title": md_t or ent.name,
                    "status": "architecture",
                    "posture": "dossier",
                    "native_locator": anchor.as_posix(),
                    "excerpt": md_lead,
                    "compartment": "local_only",
                    "score": round(sc, 4),
                }
            )

    hits.sort(key=lambda h: (-float(h["score"]), h["project_id"]))
    return hits[:limit]


def _resolve_active_estate_shard(derived_dir: Path, audience: str) -> Path | None:
    st_p = derived_dir / "novarag_state.json"
    if not st_p.is_file():
        return None
    try:
        st = json.loads(st_p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    sk = "local" if audience == "local" else "ordinary"
    db_s = ((st.get("shards") or {}).get(sk) or {}).get("db_path")
    if db_s and Path(db_s).is_file():
        return Path(db_s)
    return None


def engage_organ(
    organ_id_or_target: str,
    query: str,
    *,
    estate_root: Path,
    derived_dir: Path | None = None,
    audience: str = "off_prem",
    limit: int = 8,
    collection: str | None = None,
    subject: str | None = None,
    dossier: str | None = None,
    registry_path: Path | None = None,
    lucerna_db_path: Path | None = None,
    dunbar_db_path: Path | None = None,
    check_freshness: bool = True,
) -> dict[str, Any]:
    """Stateless `novarag engage <organ> "<query>"` with universal privacy firewall (`ARCH2-01`, `ARCH2-02`)."""
    t0 = time.perf_counter()
    aud = str(audience or "off_prem").strip().lower()
    if aud not in VALID_AUDIENCES:
        raise OrganError(f"Unsupported audience {audience!r}", code="INVALID_AUDIENCE")

    oid = slugify_organ_id(organ_id_or_target)
    # C-7 Clean-room silence (zero interior reads!)
    if aud == "clean_room":
        return {
            "schema": "nova-novarag-engage/v2",
            "ok": True,
            "organ_id": oid,
            "query": query,
            "audience": aud,
            "silent": True,
            "count": 0,
            "hits": [],
            "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
        }

    ceiling_rk = 1 if aud == "local" else 0
    ddir = derived_dir or (estate_root / "derived" / "novarag")
    reg_p = registry_path or default_registry_path(estate_root)
    reg = load_registry_v2(reg_p)

    # 1. Resolve organ metadata from registry / built-ins / active shard
    reg_organs = {o["organ_id"]: o for o in list_registry_organs(reg, estate_root=estate_root)}
    organ_entry = reg_organs.get(oid)

    adapter = ""
    organ_root: Path | None = None
    interior_db: Path | None = None
    organ_comp_rk = 0
    attachment_mode = "canopy_only"
    advisory_hint = f'engage {oid} "<query>"'
    exclude_dirs = set(DEFAULT_EXCLUDE_DIRS)

    if organ_entry is not None:
        organ_comp_rk = classify_compartment_alias(organ_entry.get("compartment") or "ordinary")
        attachment_mode = str(organ_entry.get("attachment_mode") or "canopy_only")
        raw_p = str(organ_entry.get("path") or organ_entry.get("root") or "").strip()
        if raw_p:
            rp = Path(raw_p).expanduser()
            organ_root = (rp if rp.is_absolute() else (estate_root / rp)).resolve(strict=False)
        if organ_entry.get("exclude_dirs"):
            exclude_dirs |= {str(x).strip() for x in organ_entry["exclude_dirs"] if str(x).strip()}
        if organ_root is not None and not organ_root.exists():
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": f"Organ '{oid}' path is currently offline/detached: {organ_root}",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        if organ_root is not None:
            desc = load_and_validate_organ_manifest(organ_root, explicit_id=oid, explicit_compartment=organ_entry.get("compartment"))
            organ_comp_rk = max(organ_comp_rk, int(desc["compartment_rk"]))
            adapter = desc["engage"]["adapter"]
            advisory_hint = desc["engage"]["advisory_hint"]
            if desc["engage"].get("resolved_interior_db"):
                interior_db = Path(desc["engage"]["resolved_interior_db"])
            if desc["pool"].get("exclude_dirs"):
                exclude_dirs |= set(desc["pool"]["exclude_dirs"])
            if organ_entry.get("engage_adapter") in VALID_ADAPTERS:
                adapter = str(organ_entry["engage_adapter"])
    elif oid == "lucerna":
        interior_db = resolve_lucerna_db_path(estate_root, explicit=lucerna_db_path)
        adapter = "lucerna_sqlite"
        organ_comp_rk = 0
    elif oid == "dunbar":
        interior_db = resolve_dunbar_db_path(estate_root, explicit=dunbar_db_path)
        adapter = "dunbar_sqlite"
        organ_comp_rk = 1
        attachment_mode = "stub_only"
    elif oid == "homelife":
        adapter = "advisory_only"
        organ_comp_rk = 2
        attachment_mode = "stub_only"
    elif oid == "archive_loom":
        adapter = "hot_pool"
        organ_comp_rk = 0
        attachment_mode = "inline_p3"
    elif oid == "omnara_research":
        adapter = "omnara_dossiers"
        organ_comp_rk = 0
        attachment_mode = "canopy_only"
    elif oid == "praxis_ledger":
        interior_db = resolve_praxis_db_path(estate_root)
        adapter = "datameistro_sqlite"
        organ_comp_rk = 0
        attachment_mode = "canopy_only"
    elif oid == "project_records":
        adapter = "project_records"
        organ_comp_rk = 1
        attachment_mode = "stub_only"
    elif oid == "pursuits":
        interior_db = resolve_pursuits_db_path(estate_root)
        adapter = "datameistro_sqlite"
        organ_comp_rk = 1
        attachment_mode = "stub_only"
    else:
        # Check active shard organs table as last fallback (e.g. hot_pool organ)
        sh_p = _resolve_active_estate_shard(ddir, aud)
        if sh_p is not None:
            conn = _open_cartridge_ro(sh_p)
            try:
                has_org = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='organs'").fetchone() is not None
                if has_org:
                    row = conn.execute("SELECT * FROM organs WHERE organ_id = ?", (oid,)).fetchone()
                    if row:
                        rd = dict(row)
                        if rd.get("organ_status") == "detached":
                            return {
                                "schema": "nova-novarag-engage/v2",
                                "ok": False,
                                "code": "ORGAN_DETACHED",
                                "organ_id": oid,
                                "audience": aud,
                                "count": 0,
                                "hits": [],
                                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
                            }
                        organ_comp_rk = int(rd.get("compartment_rk", 0))
                        attachment_mode = str(rd.get("attachment_mode") or "canopy_only")
                        adapter = str(rd.get("engage_adapter") or "hot_pool")
                        advisory_hint = str(rd.get("engage_hint") or advisory_hint)
            finally:
                conn.close()
        if not adapter:
            raise OrganError(f"Unknown or unmounted organ: {oid!r}", code="ORGAN_NOT_FOUND")

    # 2. UNIVERSAL PRIVACY FIREWALL (`ARCH2-02`):
    #    - Any restricted organ (`rk >= 2` or `homelife`) blocked ALWAYS!
    #    - Any `local_only` / `stub_only` / `dunbar` organ fails closed unless `audience == "local"`!
    if organ_comp_rk >= 2 or oid == "homelife":
        raise OrganError(
            f"Organ '{oid}' is restricted and cannot be engaged through NovaRAG",
            code="COMPARTMENT_VIOLATION",
        )
    if (
        organ_comp_rk >= 1
        or attachment_mode == "stub_only"
        or adapter in {"dunbar_sqlite", "project_records"}
        or oid in {"dunbar", "project_records", "pursuits"}
    ) and aud != "local":
        raise OrganError(
            f"Organ '{oid}' is local_only/private; pass `--audience local` to inspect locally",
            code="COMPARTMENT_VIOLATION",
        )

    # 3. Dispatch strictly to audited read-only internal adapter (ZERO shell execution!)
    hits: list[dict[str, Any]] = []
    if adapter == "lucerna_sqlite":
        if interior_db is None or not interior_db.is_file():
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": "Lucerna workspace.sqlite3 not found on host",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_lucerna_sqlite(
            interior_db,
            query,
            organ_id=oid,
            limit=limit,
            collection=collection,
            subject=subject,
            dossier=dossier,
        )
    elif adapter == "dunbar_sqlite":
        if interior_db is None or not interior_db.is_file():
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": "Dunbar people.sqlite3 not found on host",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_dunbar_sqlite(interior_db, query, organ_id=oid, limit=limit)
    elif adapter == "cartridge_sqlite":
        if interior_db is None or not interior_db.is_file():
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": f"Cartridge SQLite DB not found for '{oid}'",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_cartridge_sqlite(
            interior_db,
            query,
            organ_id=oid,
            organ_compartment_rk=organ_comp_rk,
            ceiling_rk=ceiling_rk,
            limit=limit,
        )
    elif adapter == "markdown_tree":
        if organ_root is None or not organ_root.is_dir():
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_markdown_tree(
            organ_root,
            query,
            organ_id=oid,
            organ_compartment_rk=organ_comp_rk,
            ceiling_rk=ceiling_rk,
            exclude_dirs=exclude_dirs,
            limit=limit,
        )
    elif adapter == "hot_pool":
        sh_p = _resolve_active_estate_shard(ddir, aud)
        if sh_p is not None and sh_p.is_file():
            hits = _engage_cartridge_sqlite(
                sh_p,
                query,
                organ_id=oid,
                organ_compartment_rk=organ_comp_rk,
                ceiling_rk=ceiling_rk,
                limit=limit,
                filter_organ_id=oid,
            )
    elif adapter == "omnara_dossiers":
        rroots = [organ_root] if (organ_root is not None and organ_root.is_dir()) else resolve_research_roots(estate_root, registry=reg)
        if not rroots:
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": "No research dossier roots found on host",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_omnara_dossiers(
            rroots,
            query,
            organ_id=oid,
            ceiling_rk=ceiling_rk,
            skip_dirs=_effective_research_skip_dirs(reg),
            limit=limit,
        )
    elif adapter == "datameistro_sqlite":
        comp_roots = resolve_research_roots(estate_root, registry=reg) if oid == "praxis_ledger" else None
        if (interior_db is None or not interior_db.is_file()) and not comp_roots:
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": f"Datameistro SQLite DB not found for '{oid}'",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_datameistro_sqlite(
            interior_db,
            query,
            organ_id=oid,
            organ_compartment_rk=organ_comp_rk,
            ceiling_rk=ceiling_rk,
            companion_roots=comp_roots,
            limit=limit,
        )
    elif adapter == "project_records":
        pr_root = resolve_project_records_root(estate_root)
        arch_root = resolve_architecture_root(estate_root)
        if pr_root is None and arch_root is None:
            return {
                "schema": "nova-novarag-engage/v2",
                "ok": False,
                "code": "ORGAN_DETACHED",
                "organ_id": oid,
                "audience": aud,
                "error": "No project-records or architecture directories found on host",
                "count": 0,
                "hits": [],
                "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            }
        hits = _engage_project_records(
            pr_root,
            arch_root,
            query,
            organ_id=oid,
            limit=limit,
        )
    elif adapter == "advisory_only":
        hits = [{"organ_id": oid, "advisory": advisory_hint, "note": "Passive advisory organ; inspect via native CLI."}]

    freshness_info: dict[str, Any] | None = None
    freshness_notice: str | None = None
    if check_freshness and oid not in {"dunbar", "project_records", "pursuits"}:
        try:
            freshness_info = check_organs_freshness(
                estate_root,
                wall_budget_ms=30.0,
                registry_path=reg_p,
                derived_dir=ddir,
                lucerna_db_path=lucerna_db_path,
                dunbar_db_path=dunbar_db_path,
                organ_filter=oid,
            )
            if oid in (freshness_info.get("drifted_organs") or []):
                freshness_notice = f"[{oid} drifted — run novarag sync]"
        except Exception:
            freshness_info = None

    return {
        "schema": "nova-novarag-engage/v2",
        "ok": True,
        "organ_id": oid,
        "adapter": adapter,
        "query": query,
        "audience": aud,
        "count": len(hits),
        "hits": hits,
        "freshness": freshness_info,
        "freshness_notice": freshness_notice,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


# ---------------------------------------------------------------------------
# Bounded `<= 30 ms` Wall-Capped Freshness Check (`Q-10`, `ARCH2-07`)
# ---------------------------------------------------------------------------

def check_organs_freshness(
    estate_root: Path,
    *,
    wall_budget_ms: float = 30.0,
    registry_path: Path | None = None,
    derived_dir: Path | None = None,
    lucerna_db_path: Path | None = None,
    dunbar_db_path: Path | None = None,
    organ_filter: str | None = None,
) -> dict[str, Any]:
    """Fail-open `<= 30 ms` mtime freshness check across plugged & built-in organs (`ARCH2-07`).

    - Single-file `stat()` for SQLite/state organs (Lucerna, Archive Loom `state.json`, Cartridges).
    - Wall-capped `os.scandir` for `markdown_tree` folders (halts cleanly when `wall_budget_ms` expires).
    - NEVER reads private Dunbar DB unless explicitly authorized; strictly metadata-only mtime check.
    """
    t0 = time.perf_counter()
    deadline = t0 + max(0.005, float(wall_budget_ms) / 1000.0)
    ddir = derived_dir or (estate_root / "derived" / "novarag")
    st_p = ddir / "novarag_state.json"
    built_mtime_ns = 0
    if st_p.is_file():
        try:
            built_mtime_ns = st_p.stat().st_mtime_ns
        except OSError:
            built_mtime_ns = 0

    status_info = list_organs_status(
        estate_root,
        registry_path=registry_path,
        derived_dir=ddir,
        lucerna_db_path=lucerna_db_path,
        dunbar_db_path=dunbar_db_path,
    )
    drifted: list[str] = []
    detached: list[str] = []
    checked = 0
    budget_hit = False

    filter_oid = slugify_organ_id(organ_filter) if organ_filter else None
    for org in status_info.get("organs") or []:
        if time.perf_counter() >= deadline:
            budget_hit = True
            break
        oid = str(org["organ_id"])
        if filter_oid and oid != filter_oid:
            continue
        # C-3 hygiene: never stat local-only private DBs on ordinary orient pass
        if oid in {"dunbar", "project_records", "pursuits"}:
            continue
        p = Path(str(org.get("path") or ""))
        if is_link_or_reparse(p) or has_link_or_reparse_in_chain(p):
            continue
        if not p.exists():
            detached.append(oid)
            continue
        checked += 1
        max_mt = 0
        if p.is_file():
            try:
                max_mt = p.stat().st_mtime_ns
            except OSError:
                continue
        elif p.is_dir():
            al = detect_archive_loom_vault(p)
            if al is not None and al[1] is not None and al[1].is_file():
                try:
                    max_mt = al[1].stat().st_mtime_ns
                except OSError:
                    max_mt = 0
            else:
                # Wall-capped scandir with strict symlink & Windows NTFS junction guard (`P2-D4`)
                stack = [p]
                while stack:
                    if time.perf_counter() >= deadline:
                        budget_hit = True
                        break
                    cur = stack.pop()
                    if is_link_or_reparse(cur):
                        continue
                    try:
                        for ent in os.scandir(cur):
                            if time.perf_counter() >= deadline:
                                budget_hit = True
                                break
                            if ent.name.startswith(".") or ent.name.lower() in DEFAULT_EXCLUDE_DIRS:
                                continue
                            ent_p = Path(ent.path)
                            if is_link_or_reparse(ent_p):
                                continue
                            try:
                                if ent.is_dir(follow_symlinks=False):
                                    stack.append(ent_p)
                                elif ent.is_file(follow_symlinks=False) and ent.name.lower().endswith(".md"):
                                    mt = ent.stat(follow_symlinks=False).st_mtime_ns
                                    if mt > max_mt:
                                        max_mt = mt
                            except OSError:
                                continue
                    except OSError:
                        continue
        if built_mtime_ns > 0 and max_mt > built_mtime_ns:
            drifted.append(oid)

    return {
        "ok": True,
        "checked": checked,
        "drifted_organs": drifted,
        "detached_organs": detached,
        "budget_exhausted": budget_hit,
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }


# ---------------------------------------------------------------------------
# Native Intra-Organ Structural Edge Projection (Wiki, Lucerna, Praxis, Omnara,
# Worldline, Commonplace, Dunbar, Project Records, Pursuits)
# ---------------------------------------------------------------------------

def _iter_balanced_md_links(text: str) -> list[str]:
    """Extract `[label](target.md)` targets safely even when filenames contain balanced `(...)`."""
    out: list[str] = []
    n = len(text)
    i = 0
    while i < n:
        p = text.find("](", i)
        if p == -1:
            break
        j = p + 2
        depth = 1
        while j < n and depth > 0:
            ch = text[j]
            if ch == "(":
                depth += 1
            elif ch == ")":
                depth -= 1
                if depth == 0:
                    break
            elif ch in ("\n", "\r"):
                break
            j += 1
        if depth == 0:
            raw_tgt = text[p + 2 : j].strip()
            if raw_tgt.startswith("<") and raw_tgt.endswith(">"):
                raw_tgt = raw_tgt[1:-1].strip()
            out.append(raw_tgt)
            i = j + 1
        else:
            i = p + 2
    return out


def _pct_unquote(s: str) -> str:
    """Pure-stdlib UTF-8 percent-decoder (avoids importing `urllib` in pure-stdlib AST gate)."""
    if "%" not in s:
        return s
    return re.sub(
        r"(?:%[0-9A-Fa-f]{2})+",
        lambda m: bytes(int(h, 16) for h in m.group(0).split("%")[1:]).decode("utf-8", errors="replace"),
        s,
    )


def _open_live_ro(db_path: Path) -> sqlite3.Connection:
    """Open a live (potentially WAL-mode) SQLite store strictly read-only WITHOUT `immutable=1`."""
    conn = sqlite3.connect(f"{db_path.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA query_only = ON;")
    conn.execute("PRAGMA trusted_schema = OFF;")
    conn.execute("PRAGMA busy_timeout = 2000;")
    return conn


def extract_native_organ_structural_edges(
    clusters: list[dict[str, Any]],
    *,
    estate_root: Path,
    ceiling_rk: int = 0,
    lucerna_db_path: Path | str | None = None,
    dunbar_db_path: Path | str | None = None,
    praxis_db_path: Path | str | None = None,
    commonplace_home: Path | str | None = None,
    registry: dict[str, Any] | None = None,
    max_edges: int = 1200,
) -> list[dict[str, Any]]:
    """Deterministically project genuine native intra-organ structural links into shard `edges`.

    C-1/C-2/C-3 privacy invariant:
    - Strictly filters every cluster to `compartment_rk <= ceiling_rk`.
    - When `ceiling_rk == 0` (`ordinary`), NEVER opens Dunbar, Commonplace, Project Records,
      or Pursuits native stores.
    - Guarantees every emitted edge references valid `cluster_id` and `source_key` present in `clusters`.
    """
    def _cm(c: dict[str, Any]) -> dict[str, Any]:
        return c.get("_cmeta") if isinstance(c.get("_cmeta"), dict) else c

    def _is_active(c: dict[str, Any]) -> bool:
        st = c.get("_status") or _cm(c).get("status") or c.get("status")
        return st in {"active", "evergreen"}

    eligible = [
        c for c in clusters
        if int(c.get("compartment_rk", 0)) <= ceiling_rk
        and _is_active(c)
    ]
    if len(eligible) < 2:
        return []

    edges: list[dict[str, Any]] = []
    seen: set[tuple[str, str, str]] = set()

    def _add(
        c_from: dict[str, Any],
        c_to: dict[str, Any],
        *,
        rel_type: str,
        explanation: str,
        origin: str,
    ) -> None:
        if len(edges) >= max_edges:
            return
        fid = str(c_from["cluster_id"])
        tid = str(c_to["cluster_id"])
        if fid == tid:
            return
        erk = max(int(c_from.get("compartment_rk", 0)), int(c_to.get("compartment_rk", 0)))
        if erk > ceiling_rk:
            return
        key = (fid, tid, rel_type)
        if key in seen:
            return
        seen.add(key)
        edges.append(
            {
                "from_ref": str(c_from.get("title") or fid)[:180],
                "to_ref": str(c_to.get("title") or tid)[:180],
                "from_source_id": c_from.get("source_key"),
                "to_source_id": c_to.get("source_key"),
                "from_cluster_id": fid,
                "to_cluster_id": tid,
                "from_label": str(c_from.get("title") or fid)[:180],
                "to_label": str(c_to.get("title") or tid)[:180],
                "rel_type": rel_type,
                "explanation": _clean_prose(explanation, 220),
                "origin": origin,
                "source_key": c_from["source_key"],
                "compartment_rk": erk,
            }
        )

    # 1. OUR WIKI INTERNAL MARKDOWN LINK GRAPH (`origin = 'wiki_links'`)
    wiki_by_stem: dict[str, dict[str, Any]] = {}
    wiki_by_loc: dict[str, dict[str, Any]] = {}
    wiki_clusters: list[tuple[Path, dict[str, Any]]] = []
    seen_wiki_paths: set[str] = set()
    for c in eligible:
        cm = _cm(c)
        prod = str(cm.get("producer") or "")
        if not (prod.startswith("wiki_") or prod == "our_wiki"):
            continue
        lp = _locator_file_path(cm.get("native_locator"))
        if lp is None:
            continue
        stem_k = lp.stem.lower()
        loc_k = lp.as_posix().lower()
        # Prefer first/authored cluster per note as canonical anchor
        if stem_k and (stem_k not in wiki_by_stem or prod in {"wiki_ordinary", "wiki_local"}):
            wiki_by_stem[stem_k] = c
        if loc_k not in wiki_by_loc or prod in {"wiki_ordinary", "wiki_local"}:
            wiki_by_loc[loc_k] = c
        if loc_k not in seen_wiki_paths and lp.is_file() and not is_link_or_reparse(lp):
            seen_wiki_paths.add(loc_k)
            wiki_clusters.append((lp, c))

    for lp, src_c in wiki_clusters:
        try:
            raw = lp.read_text(encoding="utf-8-sig", errors="replace")[:65536]
        except OSError:
            continue
        # [[wikilinks]]
        for wm in WIKILINK_RE.finditer(raw):
            tgt_stem = Path(wm.group(1).strip().replace("\\", "/")).stem.lower()
            tgt_c = wiki_by_stem.get(tgt_stem)
            if tgt_c is not None and tgt_c["source_key"] != src_c["source_key"]:
                _add(src_c, tgt_c, rel_type="links_to", explanation=f"Our Wiki wikilink from {lp.name}", origin="wiki_links")
        # [label](target.md) with balanced-paren support
        for raw_tgt in _iter_balanced_md_links(raw):
            if raw_tgt.startswith(("http://", "https://", "codex://", "mailto:")):
                continue
            cleaned = _pct_unquote(raw_tgt.split("#", 1)[0]).strip()
            if not cleaned.lower().endswith(".md"):
                continue
            tgt_stem = Path(cleaned.replace("\\", "/")).stem.lower()
            tgt_c = wiki_by_stem.get(tgt_stem)
            if tgt_c is not None and tgt_c["source_key"] != src_c["source_key"]:
                _add(src_c, tgt_c, rel_type="links_to", explanation=f"Our Wiki link from {lp.name}", origin="wiki_links")

    # 2. WORLDLINE ROLLING CHRONOLOGICAL SPINE (`origin = 'worldline_chronology'`)
    for comp_rk_target, live_prod, base_prod in (
        (0, "worldline_live_ordinary", "worldline_ordinary"),
        (1, "worldline_live_local", "worldline_local"),
    ):
        if comp_rk_target > ceiling_rk:
            continue
        wl_live = sorted(
            [c for c in eligible if str(_cm(c).get("producer") or "") == live_prod],
            key=lambda c: str(_cm(c).get("domain_path") or c.get("source_key") or ""),
        )
        for i in range(len(wl_live) - 1):
            _add(
                wl_live[i],
                wl_live[i + 1],
                rel_type="chronological_next",
                explanation="Adjacent rolling Worldline timeline window.",
                origin="worldline_chronology",
            )
        wl_base = [c for c in eligible if str(_cm(c).get("producer") or "") == base_prod]
        if wl_live and wl_base:
            _add(
                wl_live[-1],
                wl_base[0],
                rel_type="continues_timeline",
                explanation="Rolling Worldline delta continues archival Worldline history.",
                origin="worldline_chronology",
            )

    # 3. LUCERNA RESEARCH FOREST BRIDGES (`origin = 'lucerna_forest'`)
    luc_ridges = [c for c in eligible if str(c.get("_organ_id") or _cm(c).get("organ_id") or "") == "lucerna" and str(c.get("_plane") or _cm(c).get("plane") or "") == "P_canopy"]
    luc_dossiers = [c for c in eligible if str(_cm(c).get("producer") or "") == "lucerna_dossiers"]
    luc_db = Path(lucerna_db_path) if lucerna_db_path else resolve_lucerna_db_path(estate_root)
    if luc_ridges and luc_db is not None and luc_db.is_file() and not is_link_or_reparse(luc_db):
        # Match Lucerna ridge clusters to collection titles / dossiers via read-only workspace.sqlite3
        ridge_by_slug: dict[str, dict[str, Any]] = {}
        for rc in luc_ridges:
            dp_s = str(_cm(rc).get("domain_path") or "").lower()
            slug_part = dp_s.rsplit("/", 1)[-1]
            if slug_part:
                ridge_by_slug[slug_part] = rc
            ridge_by_slug[slugify_filename(str(rc.get("title") or ""), max_len=48)] = rc
        dossier_by_id: dict[str, dict[str, Any]] = {}
        for dc in luc_dossiers:
            wuid = str(_cm(dc).get("watershed_unit_id") or "")
            if ":" in wuid:
                dossier_by_id[wuid.rsplit(":", 1)[-1]] = dc
            loc_s = str(_cm(dc).get("native_locator") or "")
            loc_p = _locator_file_path(loc_s)
            if loc_p is not None:
                dossier_by_id[loc_p.stem] = dc
        try:
            conn = _open_live_ro(luc_db)
            try:
                # Map document_id -> set of ridge clusters via research_collections + research_dossiers
                doc_to_ridges: dict[str, list[dict[str, Any]]] = defaultdict(list)
                coll_map: dict[str, dict[str, Any]] = {}
                for row in conn.execute("SELECT id, title FROM research_collections"):
                    c_slug = slugify_filename(str(row["title"] or ""), max_len=48)
                    matched = ridge_by_slug.get(c_slug)
                    if matched is None:
                        c_toks = set(re.findall(r"[a-z0-9]{4,}", str(row["title"] or "").lower()))
                        best_ov, best_r = 0, None
                        for rc in luc_ridges:
                            r_toks = set(re.findall(r"[a-z0-9]{4,}", str(rc.get("title") or "").lower()))
                            ov = len(c_toks & r_toks)
                            if ov > best_ov:
                                best_ov, best_r = ov, rc
                        if best_ov >= 2:
                            matched = best_r
                    if matched is not None:
                        coll_map[str(row["id"])] = matched
                for row in conn.execute("SELECT collection_id, document_id FROM collection_documents"):
                    rc = coll_map.get(str(row["collection_id"]))
                    if rc is not None:
                        doc_to_ridges[str(row["document_id"])].append(rc)

                # Project real cross-ridge `concept_connections`
                pair_counts: dict[tuple[str, str], tuple[dict[str, Any], dict[str, Any], int, str]] = {}
                for row in conn.execute("SELECT document_id, body FROM concept_connections"):
                    try:
                        b = json.loads(str(row["body"] or "{}"))
                    except ValueError:
                        continue
                    fdoc = str((b.get("from") or {}).get("document_id") or row["document_id"] or "")
                    tdoc = str((b.get("to") or {}).get("document_id") or "")
                    rel_lbl = str(b.get("relation") or "concept_bridge")
                    if not fdoc or not tdoc or fdoc == tdoc:
                        continue
                    for r1 in doc_to_ridges.get(fdoc, []):
                        for r2 in doc_to_ridges.get(tdoc, []):
                            if r1["cluster_id"] == r2["cluster_id"]:
                                continue
                            pk = (min(r1["cluster_id"], r2["cluster_id"]), max(r1["cluster_id"], r2["cluster_id"]))
                            prev = pair_counts.get(pk)
                            if prev is None:
                                pair_counts[pk] = (r1, r2, 1, rel_lbl)
                            else:
                                pair_counts[pk] = (prev[0], prev[1], prev[2] + 1, prev[3])
                for r1, r2, cnt, rlbl in sorted(pair_counts.values(), key=lambda x: -x[2])[:60]:
                    _add(
                        r1,
                        r2,
                        rel_type="concept_bridge",
                        explanation=f"Lucerna Forest {cnt} cross-ridge concept connections ({rlbl}).",
                        origin="lucerna_forest",
                    )

                # Project research_dossiers -> overlapping Lucerna ridges
                for row in conn.execute("SELECT id, body FROM research_dossiers"):
                    did = str(row["id"])
                    try:
                        b = json.loads(str(row["body"] or "{}"))
                    except ValueError:
                        continue
                    d_title = str(b.get("title") or did)
                    d_docs = [str(x) for x in (b.get("document_ids") or []) if str(x)]
                    ridge_hits: dict[str, tuple[dict[str, Any], int]] = {}
                    for d_id in d_docs:
                        for rc in doc_to_ridges.get(d_id, []):
                            prev = ridge_hits.get(rc["cluster_id"])
                            ridge_hits[rc["cluster_id"]] = (rc, (prev[1] + 1) if prev else 1)
                    d_cl = dossier_by_id.get(did)
                    ranked_ridges = sorted(ridge_hits.values(), key=lambda x: -x[1])[:4]
                    if d_cl is not None:
                        for rc, hits_n in ranked_ridges:
                            _add(
                                d_cl,
                                rc,
                                rel_type="dossier_covers_ridge",
                                explanation=f"Lucerna dossier '{d_title}' spans {hits_n} works in ridge.",
                                origin="lucerna_forest",
                            )
                    # Connect top co-covered ridges inside the same dossier
                    for i in range(len(ranked_ridges)):
                        for j in range(i + 1, len(ranked_ridges)):
                            _add(
                                ranked_ridges[i][0],
                                ranked_ridges[j][0],
                                rel_type="shared_dossier",
                                explanation=f"Co-anchored in Lucerna dossier '{d_title}'.",
                                origin="lucerna_forest",
                            )
            finally:
                conn.close()
        except (sqlite3.DatabaseError, OSError):
            pass

    # 4. PRAXIS LEDGER NATIVE `ds_relations` & DOMAIN SIBLINGS (`origin = 'praxis_ledger'`)
    praxis_cards = [c for c in eligible if str(c.get("_organ_id") or _cm(c).get("organ_id") or "") == "praxis_ledger"]
    if len(praxis_cards) >= 2:
        px_by_wuid: dict[str, dict[str, Any]] = {}
        px_by_tag: dict[str, list[dict[str, Any]]] = defaultdict(list)
        _px_noise = {
            "praxis mine", "praxis-mine", "pilot", "adapt", "reject", "monitor", "integrate",
            "acceptance", "installationstate", "local", "tool", "tools", "repo", "github",
        }
        for pc in praxis_cards:
            wuid = str(_cm(pc).get("watershed_unit_id") or "")
            if wuid:
                px_by_wuid[wuid] = pc
                if ":" in wuid:
                    px_by_wuid[wuid.rsplit(":", 1)[-1]] = pc
            echo = str(pc.get("rag_echo_shard") or "").lower()
            for tok in [t.strip() for t in echo.split(",")]:
                if len(tok) < 3 or tok in _px_noise or re.fullmatch(r"\d{4}-\d{2}-\d{2}", tok):
                    continue
                px_by_tag[tok].append(pc)
        # Project native shared-manifest / batch `ds_relations` from praxis_mine.sqlite when present
        px_db = Path(praxis_db_path) if praxis_db_path else resolve_praxis_db_path(estate_root)
        if px_db is not None and px_db.is_file() and not is_link_or_reparse(px_db):
            try:
                pconn = _open_live_ro(px_db)
                try:
                    rid_to_ckey: dict[str, str] = {}
                    for r in pconn.execute(
                        "SELECT r.record_id, r.sensitivity, v.payload_json FROM ds_records r "
                        "JOIN ds_record_versions v ON r.record_id = v.record_id AND r.current_version = v.version "
                        "WHERE r.status = 'active' AND r.record_type = 'candidate'"
                    ):
                        if _classify_sensitivity_fail_closed(r["sensitivity"], allow_internal_as_ordinary=True) > ceiling_rk:
                            continue
                        try:
                            pl = json.loads(str(r["payload_json"] or "{}"))
                        except ValueError:
                            continue
                        ck = str(pl.get("candidate_key") or r["record_id"]).strip()
                        if ck:
                            rid_to_ckey[str(r["record_id"])] = ck
                    by_manifest: dict[str, list[dict[str, Any]]] = defaultdict(list)
                    has_rel = pconn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='ds_relations'").fetchone() is not None
                    if has_rel:
                        for r in pconn.execute("SELECT relation_type, from_record_id, to_record_id, provenance_json FROM ds_relations WHERE status = 'active'"):
                            if str(r["relation_type"] or "") == "source_contains_candidate":
                                ck = rid_to_ckey.get(str(r["to_record_id"]))
                                card = px_by_wuid.get(ck) if ck else None
                                if card is None:
                                    continue
                                try:
                                    prov = json.loads(str(r["provenance_json"] or "{}"))
                                except ValueError:
                                    prov = {}
                                m_sha = str(prov.get("manifest_sha256") or "")
                                if m_sha:
                                    by_manifest[m_sha].append(card)
                    for m_sha, grp in sorted(by_manifest.items()):
                        if 2 <= len(grp) <= 10:
                            for i in range(len(grp)):
                                for j in range(i + 1, len(grp)):
                                    _add(
                                        grp[i],
                                        grp[j],
                                        rel_type="praxis_batch_sibling",
                                        explanation="Evaluated together in the same Praxis Mine intake manifest.",
                                        origin="praxis_ledger",
                                    )
                finally:
                    pconn.close()
            except (sqlite3.DatabaseError, OSError):
                pass
        for tag, group in sorted(px_by_tag.items()):
            if 2 <= len(group) <= 8:
                for i in range(len(group)):
                    for j in range(i + 1, len(group)):
                        _add(
                            group[i],
                            group[j],
                            rel_type="praxis_domain_sibling",
                            explanation=f"Shared Praxis Mine evaluation domain '{tag}'.",
                            origin="praxis_ledger",
                        )

    # 5. OMNARA RESEARCH INTERNAL LINEAGE & DOMAIN-FAMILY LINKS (`origin = 'omnara_lineage'`)
    omnara_cards = [c for c in eligible if str(c.get("_organ_id") or _cm(c).get("organ_id") or "") == "omnara_research"]
    if len(omnara_cards) >= 2:
        om_by_slug: dict[str, dict[str, Any]] = {}
        om_tokens: list[tuple[dict[str, Any], set[str], str]] = []
        _om_stop = {
            "omnara", "research", "dossier", "campaign", "analysis", "report", "study",
            "model", "models", "2026", "2025", "system", "systems", "about", "nova",
            "evidence", "from", "that", "this", "with", "into", "what", "their", "they",
            "which", "because", "when", "does", "have", "been", "will", "more", "also",
            "only", "than", "such", "behavior", "review", "current", "local", "using",
        }
        for oc in omnara_cards:
            wuid = str(_cm(oc).get("watershed_unit_id") or "")
            dname = wuid.split(":", 1)[1] if ":" in wuid else ""
            if dname:
                om_by_slug[dname.lower()] = oc
            blob = f"{oc.get('title') or ''} {oc.get('rag_echo_shard') or ''} {dname}"
            toks = {t for t in re.findall(r"[a-z]{4,}", blob.lower()) if t not in _om_stop}
            om_tokens.append((oc, toks, dname.lower()))
        # Explicit cross-campaign slug mentions inside anchor reports + strong shared topic overlap (>=3 distinct domain tokens)
        for oc, toks_a, dname_a in om_tokens:
            lp = _locator_file_path(_cm(oc).get("native_locator"))
            if lp is not None:
                if lp.is_file() and not is_link_or_reparse(lp):
                    try:
                        raw_a = lp.read_text(encoding="utf-8-sig", errors="replace")[:32768].lower()
                    except OSError:
                        raw_a = ""
                    for slug_b, target_c in om_by_slug.items():
                        if slug_b != dname_a and len(slug_b) >= 6 and slug_b in raw_a:
                            _add(oc, target_c, rel_type="cites_campaign", explanation=f"Campaign explicitly references '{slug_b}'.", origin="omnara_lineage")
        for i in range(len(om_tokens)):
            oc_a, toks_a, _ = om_tokens[i]
            for j in range(i + 1, len(om_tokens)):
                oc_b, toks_b, _ = om_tokens[j]
                ov = sorted(toks_a & toks_b)
                if len(ov) >= 3:
                    _add(
                        oc_a,
                        oc_b,
                        rel_type="related_campaign",
                        explanation=f"Shared Omnara inquiry themes: {', '.join(ov[:5])}.",
                        origin="omnara_lineage",
                    )

    # 6. LOCAL-ONLY NATIVE ORGAN EDGES (strictly gated on `ceiling_rk >= 1` — ZERO ordinary reads!)
    if ceiling_rk >= 1:
        # 6a. Commonplace native `relations`
        cp_cards = [c for c in eligible if str(_cm(c).get("producer") or "").startswith("commonplace_")]
        cp_dir = Path(commonplace_home) if commonplace_home else (estate_root / "memory" / "commonplace")
        cur_cp = cp_dir / "CURRENT.json"
        if cp_cards and cur_cp.is_file() and not is_link_or_reparse(cur_cp):
            try:
                cur_obj = json.loads(cur_cp.read_text(encoding="utf-8-sig", errors="replace"))
                snap_rel = str(cur_obj.get("snapshot") or "").strip()
                snap_p = validate_organ_relpath(cp_dir, snap_rel, field_name="snapshot") if snap_rel else None
                if snap_p and snap_p.is_file():
                    snap_obj = json.loads(snap_p.read_text(encoding="utf-8-sig", errors="replace"))
                    recs = snap_obj.get("records") if isinstance(snap_obj, dict) else {}
                    if isinstance(recs, dict):
                        rec_to_cl: dict[str, dict[str, Any]] = {}
                        for cc in cp_cards:
                            blob = f"{_cm(cc).get('watershed_unit_id') or ''} {cc.get('title') or ''} {cc.get('semantic_shard') or ''} {cc.get('formatted_payload') or ''}".lower()
                            for rid in recs:
                                if str(rid).lower() in blob and rid not in rec_to_cl:
                                    rec_to_cl[rid] = cc
                        for rid, rdata in recs.items():
                            if not isinstance(rdata, dict) or rid not in rec_to_cl:
                                continue
                            if _classify_dict_compartment_fail_closed(rdata) >= 2:
                                continue
                            c_from = rec_to_cl[rid]
                            for rel in (rdata.get("relations") or []):
                                if not isinstance(rel, dict):
                                    continue
                                tgt_rid = str(rel.get("target_id") or rel.get("to") or rel.get("record_id") or "")
                                tgt_data = recs.get(tgt_rid)
                                if isinstance(tgt_data, dict) and _classify_dict_compartment_fail_closed(tgt_data) >= 2:
                                    continue
                                rel_kind = str(rel.get("type") or rel.get("relation") or "related_to")
                                c_to = rec_to_cl.get(tgt_rid)
                                if c_to is not None and c_to["cluster_id"] != c_from["cluster_id"]:
                                    _add(
                                        c_from,
                                        c_to,
                                        rel_type=rel_kind,
                                        explanation=f"Commonplace native relation {rid} -> {tgt_rid}.",
                                        origin="commonplace_relations",
                                    )
            except (OSError, ValueError, OrganError):
                pass

        # 6b. Dunbar native `relations` (strictly local shard, requires explicit dunbar_db_path!)
        dun_cards = [c for c in eligible if str(c.get("_organ_id") or _cm(c).get("organ_id") or "") == "dunbar"]
        if dun_cards and dunbar_db_path:
            dp = Path(dunbar_db_path)
            if dp.is_file() and not is_link_or_reparse(dp):
                try:
                    dconn = _open_live_ro(dp)
                    try:
                        p_names: dict[str, tuple[str, re.Pattern[str]]] = {}
                        for r in dconn.execute(
                            "SELECT person_id, display_name, sensitivity FROM people WHERE LOWER(COALESCE(status,''))='active'"
                        ):
                            if _classify_sensitivity_fail_closed(r["sensitivity"]) >= 2:
                                continue
                            pname = str(r["display_name"] or "").strip()
                            if len(pname) >= 3:
                                p_names[str(r["person_id"])] = (pname, re.compile(r"\b" + re.escape(pname.lower()) + r"\b"))
                        pid_to_card: dict[str, dict[str, Any]] = {}
                        # Match member names against `rag_echo_shard` first using word boundaries
                        # (contains ONLY this hub's own members, never cross-hub "Relations: A -> B" strings)!
                        for dc in dun_cards:
                            echo_low = str(dc.get("rag_echo_shard") or "").lower()
                            for pid, (_pn, pat) in p_names.items():
                                if pid not in pid_to_card and pat.search(echo_low):
                                    pid_to_card[pid] = dc
                        for dc in dun_cards:
                            blob = str(dc.get("semantic_shard") or "").lower()
                            for pid, (_pn, pat) in p_names.items():
                                if pid not in pid_to_card and pat.search(blob):
                                    pid_to_card[pid] = dc
                        for r in dconn.execute(
                            "SELECT subject_person_id, object_person_id, relation_type, sensitivity FROM relations "
                            "WHERE LOWER(COALESCE(status,'active'))='active'"
                        ):
                            if _classify_sensitivity_fail_closed(r["sensitivity"]) >= 2:
                                continue
                            c1 = pid_to_card.get(str(r["subject_person_id"]))
                            c2 = pid_to_card.get(str(r["object_person_id"]))
                            if c1 is not None and c2 is not None and c1["cluster_id"] != c2["cluster_id"]:
                                _add(
                                    c1,
                                    c2,
                                    rel_type=str(r["relation_type"] or "related_contact"),
                                    explanation="Dunbar native contact relation across Rolodex hubs.",
                                    origin="dunbar_relations",
                                )
                    finally:
                        dconn.close()
                except (sqlite3.DatabaseError, OSError):
                    pass

        # 6c. Project Records <-> Architecture Dossiers internal links
        proj_cards = [c for c in eligible if str(c.get("_organ_id") or _cm(c).get("organ_id") or "") == "project_records"]
        if len(proj_cards) >= 2:
            _pr_stop = {"project", "record", "records", "architecture", "dossier", "build", "conceive", "braid", "active", "closed", "nova", "status", "local"}
            pr_toks = [
                (
                    pc,
                    {t for t in re.findall(r"[a-z]{4,}", f"{pc.get('title') or ''} {pc.get('rag_echo_shard') or ''}".lower()) if t not in _pr_stop},
                )
                for pc in proj_cards
            ]
            for i in range(len(pr_toks)):
                for j in range(i + 1, len(pr_toks)):
                    ov = sorted(pr_toks[i][1] & pr_toks[j][1])
                    if len(ov) >= 2:
                        _add(
                            pr_toks[i][0],
                            pr_toks[j][0],
                            rel_type="related_project",
                            explanation=f"Shared project/architecture scope: {', '.join(ov[:4])}.",
                            origin="project_records",
                        )

        # 6d. Pursuits sequential arc & skill-growth links
        pur_cards = sorted(
            [c for c in eligible if str(c.get("_organ_id") or _cm(c).get("organ_id") or "") == "pursuits"],
            key=lambda c: str(_cm(c).get("domain_path") or c.get("source_key") or ""),
        )
        sg_cards = [c for c in pur_cards if "skill-growth" in str(_cm(c).get("domain_path") or "")]
        st_cards = [c for c in pur_cards if c not in sg_cards]
        for i in range(len(st_cards) - 1):
            _add(
                st_cards[i],
                st_cards[i + 1],
                rel_type="pursuit_arc_next",
                explanation="Sequential striving pursuit archive batch.",
                origin="pursuits_ledger",
            )
        if sg_cards and st_cards:
            _add(
                sg_cards[0],
                st_cards[0],
                rel_type="capability_growth_arc",
                explanation="Skill-growth completions linked to recent striving pursuits.",
                origin="pursuits_ledger",
            )

    return edges
