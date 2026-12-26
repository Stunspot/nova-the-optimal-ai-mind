#!/usr/bin/env python3
"""Nova Self — portable, zero-dependency fractal design-pronoun graph & proprioceptive CLI.

Cross-platform (Windows / macOS / Linux), Python 3.10+ stdlib only.
Auto-discovers safe local bounds (active harness skills/plugins/MCPs, configured
Nova estate stores, runtime/OS facts, and PATH CLIs) while keeping deeper personal
folder or installed-app scanning strictly opt-in via conception.json.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

CONCEPTION_SCHEMA = "nova-self-conception/v1"
WIRING_SCHEMA = "nova-self-wiring/v1"
ENGINE_VERSION = "2.0.0"

TERRITORIES = ("systems", "praxis", "environment")
PRESENCE_STATES = ("active", "available", "gated", "parked")

CURATED_PATH_CLIS = (
    "git",
    "gh",
    "python",
    "python3",
    "uv",
    "node",
    "npm",
    "pnpm",
    "bun",
    "cargo",
    "rustc",
    "go",
    "docker",
    "kubectl",
    "ffmpeg",
    "ffprobe",
    "rg",
    "fd",
    "jq",
    "curl",
    "sqlite3",
    "ollama",
    "pandoc",
    "magick",
    "code",
    "wrangler",
    "cf",
    "claude",
    "codex",
    "gemini",
)

DEFAULT_SUBSYSTEMS = [
    {
        "id": "subsystem:cognition",
        "name": "Cognition & MIND",
        "territory": "systems",
        "summary": "Governing Nova persona, MIND v2.0.0 Prime, 19 Faculty Cores (including Self), and Trance consolidation doctrine.",
    },
    {
        "id": "subsystem:memory",
        "name": "Memory & Knowledge Estate",
        "territory": "systems",
        "summary": "Durable cognitive stores: Worldline, Our Wiki, Knowledge Bridge, Prompt Archive, Commonplace/Concordance, Dunbar, Rupert Giles, Trance, Corkboard, and Self.",
    },
    {
        "id": "subsystem:praxis",
        "name": "Active & Available Praxis",
        "territory": "praxis",
        "summary": "Installed agent skills, plugin toolkits, playbooks, and opt-in local repositories or tool benches.",
    },
    {
        "id": "subsystem:channels",
        "name": "MCP Servers & External Channels",
        "territory": "environment",
        "summary": "Configured MCP servers and external channel connectors detected on the active host harness.",
    },
    {
        "id": "subsystem:environment",
        "name": "Host & Runtime Substrate",
        "territory": "environment",
        "summary": "Operating system, CPU/hardware cues, Python runtime, shell, and available PATH command-line tools.",
    },
    {
        "id": "subsystem:governance",
        "name": "Governance, Custody & Boundaries",
        "territory": "systems",
        "summary": "Estate selector registry, Watch Triggers rationale ledger, wake state, and Self's revisable boundary.",
    },
]

FRONTMATTER_RE = re.compile(r"^---\s*\n(.*?)\n---\s*\n", re.DOTALL)
TOKEN_RE = re.compile(r"[A-Za-z0-9_]{2,}")


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def _os_replace_with_retry(src: Path, dst: Path) -> None:
    for attempt in range(10):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(0.015 * (attempt + 1))


def _configure_sqlite_wal(conn: sqlite3.Connection) -> None:
    conn.execute("PRAGMA busy_timeout=5000")
    try:
        conn.execute("PRAGMA journal_mode=WAL")
        conn.execute("PRAGMA synchronous=NORMAL")
    except sqlite3.OperationalError:
        pass


def atomic_json(path: Path, payload: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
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


def read_json_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else None
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def resolve_estate_root(explicit_estate: str | None, self_home: Path | None) -> Path | None:
    if explicit_estate:
        return Path(explicit_estate).expanduser().resolve(strict=False)
    env_root = os.environ.get("NOVA_DATA_ROOT")
    if env_root:
        return Path(env_root).expanduser().resolve(strict=False)
    if self_home and self_home.name == "self" and self_home.parent.name == "memory":
        return self_home.parent.parent
    return None


def resolve_self_home(explicit_home: str | None, estate_root: Path | None) -> Path:
    if explicit_home:
        return Path(explicit_home).expanduser().resolve(strict=False)
    env_self = os.environ.get("NOVA_SELF_HOME")
    if env_self:
        return Path(env_self).expanduser().resolve(strict=False)
    if estate_root is not None:
        return estate_root / "memory" / "self"
    raise RuntimeError("No NOVA_SELF_HOME or NOVA_DATA_ROOT configured; pass --home or --estate-root")


def detect_plugin_skills_root() -> Path | None:
    # When bundled inside skills/nova-operations/scripts/self_index.py, parents[2] is skills/
    candidate = Path(__file__).resolve().parents[2]
    if candidate.name == "skills" and (candidate / "nova-operations").is_dir():
        return candidate
    return None


BACKUP_DIR_TOKENS = {
    "backup",
    "backups",
    "rollback",
    "rollbacks",
    "bak",
    "old",
    "prev",
    "previous",
    "superseded",
    "archive",
    "archived",
    "cache",
}
NOVA_PLUGIN_NAMES = {"nova-emergent", "nova-the-optimal-ai", "nova-free"}
STANDARD_HARNESS_DOT_DIRS = {".codex", ".claude", ".cursor", ".agents", ".gemini"}


def _path_key(raw: str | Path | None) -> str:
    if not isinstance(raw, (str, Path)):
        return ""
    text = str(raw).strip()
    if not text:
        return ""
    try:
        return str(Path(text).expanduser().resolve(strict=False)).casefold()
    except OSError:
        return ""


def _lexical_key(raw: str | Path | None) -> str:
    if not isinstance(raw, (str, Path)):
        return ""
    text = str(raw).strip()
    if not text:
        return ""
    try:
        return os.path.normcase(os.path.abspath(str(Path(text).expanduser()))).casefold()
    except OSError:
        return ""


def _standard_harness_skill_candidates(home: Path | None = None) -> list[tuple[str, Path]]:
    base = home if home is not None else Path.home()
    return [
        ("antigravity-skills", base / ".gemini" / "config" / "skills"),
        ("antigravity-builtin", base / ".gemini" / "antigravity" / "builtin" / "skills"),
        ("claude-skills", base / ".claude" / "skills"),
        ("codex-skills", base / ".codex" / "skills"),
        ("cursor-skills", base / ".cursor" / "skills"),
        ("agents-skills", base / ".agents" / "skills"),
    ]


def _has_backup_or_plugin_ancestor(
    path: Path,
    *,
    stop_keys: set[str] | None = None,
    include_self: bool = False,
) -> bool:
    stops = stop_keys or set()
    to_check: list[Path] = []
    if include_self and path.name:
        if not stops or (_lexical_key(path) not in stops and _path_key(path) not in stops):
            to_check.append(path)
    for anc in path.parents:
        if not anc.name:
            break
        if stops and (_lexical_key(anc) in stops or _path_key(anc) in stops):
            break
        to_check.append(anc)
    for anc in to_check:
        if anc.name.lower() == "plugins" or _is_backup_or_rollback_dir(anc):
            return True
    return False


def _is_standard_harness_skill_root(skills_path: Path, home: Path | None = None) -> bool:
    base_home = (home if home is not None else Path.home()).expanduser()
    try:
        resolved_home = base_home.resolve(strict=False)
    except OSError:
        resolved_home = base_home
    home_stop_keys = {k for k in (_lexical_key(base_home), _path_key(resolved_home)) if k}

    lexical = skills_path.expanduser()
    lex_key = _lexical_key(lexical)
    candidates = _standard_harness_skill_candidates(base_home)
    resolved_candidates = _standard_harness_skill_candidates(resolved_home)

    # 1. Exact lexical match to any of the 6 canonical harness roots under home (or resolved home)
    #    Unconditionally True: handles ~/.gemini/config/skills, ~/.gemini/antigravity/builtin/skills,
    #    ~/.codex/skills, ~/.claude/skills, ~/.cursor/skills, ~/.agents/skills, and backup-named home dirs.
    if lex_key and any(
        _lexical_key(cand) == lex_key
        for _, cand in (*candidates, *resolved_candidates)
    ):
        return True

    try:
        resolved = lexical.resolve(strict=False)
    except OSError:
        resolved = lexical

    # 2. Resolved match to a canonical harness root (e.g., via symlink/junction):
    #    Allow dotfiles/cross-harness symlinks when lexical is `<dot-harness>/skills`,
    #    while rejecting plugins/backup/rollback ancestors up to home.
    res_key = _path_key(resolved)
    if res_key and any(_path_key(cand) == res_key for _, cand in candidates):
        is_dot_harness_skills = (
            lexical.name.lower() == "skills"
            and lexical.parent.name.lower() in STANDARD_HARNESS_DOT_DIRS
        )
        return not _has_backup_or_plugin_ancestor(
            lexical.parent,
            stop_keys=home_stop_keys,
            include_self=not is_dot_harness_skills,
        )

    # 3. Project-local dot-harness fallback (e.g., <project>/.claude/skills, <project>/.codex/skills):
    #    Require both lexical and resolved paths to be `<dot-harness>/skills` with clean ancestors.
    if (
        resolved.name.lower() == "skills"
        and lexical.name.lower() == "skills"
        and resolved.parent.name.lower() in STANDARD_HARNESS_DOT_DIRS
        and lexical.parent.name.lower() in STANDARD_HARNESS_DOT_DIRS
    ):
        return (
            not _has_backup_or_plugin_ancestor(resolved.parent, stop_keys=home_stop_keys, include_self=False)
            and not _has_backup_or_plugin_ancestor(lexical.parent, stop_keys=home_stop_keys, include_self=False)
        )
    return False


def _is_backup_or_rollback_dir(path: Path) -> bool:
    name = path.name.lower()
    if name.startswith((".", "~")):
        return True
    tokens = {t for t in re.split(r"[^a-z0-9]+", name) if t}
    return bool(tokens & BACKUP_DIR_TOKENS)


def _read_plugin_identity(plugin_root: Path) -> tuple[str, str]:
    for rel in (".codex-plugin/plugin.json", ".claude-plugin/plugin.json", "plugin.json"):
        data = read_json_optional(plugin_root / rel)
        if data:
            return str(data.get("name") or "").strip().lower(), str(data.get("version") or "").strip()
    return "", ""


def _semver_tuple(raw: str) -> tuple[int, ...] | None:
    m = re.match(r"^\s*v?(\d+(?:\.\d+)*)", str(raw or ""))
    if not m:
        return None
    return tuple(int(p) for p in m.group(1).split("."))


def _is_shadowed_nova_sibling(skills_path: Path, bundled: Path | None) -> bool:
    """Return True if skills_path belongs to a backup/rollback or another copy of the running Nova plugin."""
    if _is_standard_harness_skill_root(skills_path):
        return False
    plugin_root = skills_path.parent if skills_path.name.lower() == "skills" else skills_path
    if _is_backup_or_rollback_dir(plugin_root):
        return True
    if bundled is None:
        return False
    try:
        if skills_path.resolve(strict=False) == bundled.resolve(strict=False):
            return False
    except OSError:
        pass
    running_name, _ = _read_plugin_identity(bundled.parent)
    other_name, _ = _read_plugin_identity(plugin_root)
    if other_name and (other_name == running_name or (running_name in NOVA_PLUGIN_NAMES and other_name in NOVA_PLUGIN_NAMES)):
        return True
    # Also catch older extracted Nova roots that contain both nova + nova-operations beside the running bundle
    if (skills_path / "nova" / "SKILL.md").is_file() and (skills_path / "nova-operations" / "SKILL.md").is_file():
        return True
    return False


def discover_default_skill_roots() -> list[dict[str, Any]]:
    roots: list[dict[str, Any]] = []
    seen: set[str] = set()

    def add_root(label: str, path: Path, presence: str = "active") -> None:
        key = _path_key(path)
        if not key or key in seen or not path.is_dir():
            return
        seen.add(key)
        roots.append({"label": label, "path": path.as_posix(), "presence": presence})

    bundled = detect_plugin_skills_root()
    if bundled is not None:
        add_root("nova-bundled-skills", bundled, "active")

    home = Path.home()
    for label, p in _standard_harness_skill_candidates(home):
        add_root(label, p, "active")

    # Plugin roots across major harnesses (one level deep: <plugins>/<plugin>/skills)
    for harness_label, pdir in (
        ("antigravity-plugin", home / ".gemini" / "config" / "plugins"),
        ("claude-plugin", home / ".claude" / "plugins"),
        ("codex-plugin", home / ".codex" / "plugins"),
    ):
        if pdir.is_dir():
            try:
                for child in sorted(pdir.iterdir()):
                    skills_dir = child / "skills"
                    if child.is_dir() and skills_dir.is_dir():
                        if _is_shadowed_nova_sibling(skills_dir, bundled):
                            continue
                        add_root(f"{harness_label}:{child.name}", skills_dir, "active")
            except OSError:
                pass
    return roots


def detect_faculty_cores_dir() -> Path | None:
    bundled = detect_plugin_skills_root()
    if bundled is not None:
        candidate = bundled / "nova" / "references" / "mind" / "faculty-cores"
        if candidate.is_dir():
            return candidate
    home = Path.home()
    for base in (
        home / ".gemini" / "config" / "plugins" / "nova-emergent",
        home / ".gemini" / "config" / "plugins" / "nova-free",
        home / ".claude" / "plugins" / "nova-emergent",
        home / ".codex" / "plugins" / "nova-emergent",
    ):
        candidate = base / "skills" / "nova" / "references" / "mind" / "faculty-cores"
        if candidate.is_dir():
            return candidate
    return None


def default_conception(estate_root: Path | None) -> dict[str, Any]:
    cores_dir = detect_faculty_cores_dir()
    sources: dict[str, Any] = {
        "active_skill_roots": discover_default_skill_roots(),
        "extra_skill_roots": [],
        "repo_roots": [],
        "tool_roots": [],
        "harvest_path_clis": True,
        "harvest_installed_apps": False,
    }
    if cores_dir is not None:
        sources["faculty_cores_dir"] = cores_dir.as_posix()
    if estate_root is not None:
        sources["estate_root"] = estate_root.as_posix()
        sources["path_selectors"] = (estate_root / "estate" / "path-selectors.json").as_posix()
        sources["wiki_notes_root"] = (estate_root / "Our Wiki" / "Notes").as_posix()
        sources["knowledge_status_dir"] = (estate_root / "derived" / "knowledge").as_posix()
        sources["memory_root"] = (estate_root / "memory").as_posix()

    return {
        "schema": CONCEPTION_SCHEMA,
        "version": ENGINE_VERSION,
        "updated_at": utc_now(),
        "description": (
            "Explicit, revisable boundary of Nova's Self: active harness capabilities, "
            "Nova estate organs, runtime substrate, and opt-in user-authorized roots."
        ),
        "presence_vocabulary": {
            "active": "Live in Nova's running harness or configured estate right now.",
            "available": "On disk within reach and ready to bring into play.",
            "gated": "Reachable only across an explicit human approval, credential, or privacy boundary.",
            "parked": "Intentionally dormant, retired, or held out of active use.",
        },
        "territories": {
            "systems": "Running and stored organs that make Nova operate: MIND, memory stores, estate engines, and governance.",
            "praxis": "Ways of doing work: installed skills, playbooks, and opt-in local repositories or toolkits.",
            "environment": "Host OS, compute/hardware cues, Python runtime, PATH CLIs, and configured MCP channels.",
        },
        "subsystems": DEFAULT_SUBSYSTEMS,
        "sources": sources,
        "outside_boundary": [
            {
                "name": "External Retained Corpora (Rupert Giles's shelves)",
                "reason": "Giles is an organ of Self; the books, papers, and user archives he catalogs belong to World.",
            },
            {
                "name": "Unmounted Personal Folders",
                "reason": "Nova never silently crawls personal directories; users expand Self or Knowledge boundaries explicitly.",
            },
        ],
    }


def ensure_conception(self_home: Path, estate_root: Path | None) -> tuple[dict[str, Any], bool]:
    path = self_home / "conception.json"
    existing = read_json_optional(path)
    if existing is not None:
        # Preserve every user customization; keep the running Nova bundle pinned first and prune rollback copies.
        sources = existing.setdefault("sources", {})
        mutated = False
        if estate_root is not None:
            if "estate_root" not in sources:
                sources["estate_root"] = estate_root.as_posix()
                mutated = True
            if "path_selectors" not in sources:
                sources["path_selectors"] = (estate_root / "estate" / "path-selectors.json").as_posix()
                mutated = True
        if "subsystems" not in existing:
            existing["subsystems"] = DEFAULT_SUBSYSTEMS
            mutated = True
        bundled = detect_plugin_skills_root()
        if isinstance(sources.get("active_skill_roots"), list):
            cleaned: list[dict[str, Any]] = []
            seen_keys: set[str] = set()
            if bundled is not None:
                bundled_posix = bundled.as_posix()
                bundled_key = _path_key(bundled)
                cleaned.append({"label": "nova-bundled-skills", "path": bundled_posix, "presence": "active"})
                if bundled_key:
                    seen_keys.add(bundled_key)
            for item in sources["active_skill_roots"]:
                if not isinstance(item, dict) or not item.get("path"):
                    continue
                if bundled is not None and item.get("label") == "nova-bundled-skills":
                    continue
                p = Path(str(item["path"])).expanduser()
                k = _path_key(p)
                if not k or k in seen_keys or _is_shadowed_nova_sibling(p, bundled):
                    continue
                seen_keys.add(k)
                cleaned.append(item)
            excluded_keys = {
                _path_key(p)
                for p in sources.get("excluded_skill_roots", [])
                if isinstance(p, str) and p.strip()
            }
            extra_keys = {
                _path_key(item["path"])
                for item in sources.get("extra_skill_roots", [])
                if isinstance(item, dict) and item.get("path")
            }
            for std_label, std_path in _standard_harness_skill_candidates():
                if not std_path.is_dir():
                    continue
                sk = _path_key(std_path)
                if not sk or sk in seen_keys or sk in extra_keys or sk in excluded_keys:
                    continue
                seen_keys.add(sk)
                cleaned.append({"label": std_label, "path": std_path.as_posix(), "presence": "active"})
            if cleaned != sources["active_skill_roots"]:
                sources["active_skill_roots"] = cleaned
                mutated = True
        if mutated:
            existing["updated_at"] = utc_now()
            atomic_json(path, existing)
        return existing, False
    conception = default_conception(estate_root)
    atomic_json(path, conception)
    return conception, True


def load_wiring(self_home: Path) -> dict[str, Any]:
    path = self_home / "wiring.json"
    existing = read_json_optional(path)
    if existing is not None:
        existing.setdefault("nodes", {})
        existing.setdefault("edges", [])
        return existing
    return {"schema": WIRING_SCHEMA, "updated_at": utc_now(), "nodes": {}, "edges": []}


def save_wiring(self_home: Path, wiring: dict[str, Any]) -> None:
    wiring["schema"] = WIRING_SCHEMA
    wiring["updated_at"] = utc_now()
    atomic_json(self_home / "wiring.json", wiring)


def _iter_root_skill_files(root_spec: dict[str, Any]) -> list[Path]:
    raw_path = root_spec.get("path")
    if not raw_path:
        return []
    rpath = Path(str(raw_path)).expanduser()
    if not rpath.is_dir():
        return []
    glob_dirs = root_spec.get("glob_dirs")
    scan_dirs = [rpath / g for g in glob_dirs] if isinstance(glob_dirs, list) else [rpath]
    found: list[Path] = []
    for sdir in scan_dirs:
        if not sdir.is_dir():
            continue
        try:
            for child in sorted(sdir.iterdir()):
                skill_md = child / "SKILL.md"
                if child.is_dir() and skill_md.is_file():
                    found.append(skill_md)
        except OSError:
            pass
    return found


def _skill_node_id(skill_md: Path, parsed_name: str) -> str:
    slug = re.sub(r"[^a-z0-9_-]+", "-", parsed_name.lower()).strip("-") or skill_md.parent.name.lower()
    return f"skill:{slug}"


def parse_skill_frontmatter(skill_md: Path) -> tuple[str, str]:
    name, desc, _ = parse_skill_frontmatter_with_version(skill_md)
    return name, desc


def parse_skill_frontmatter_with_version(skill_md: Path) -> tuple[str, str, str]:
    try:
        text = skill_md.read_text(encoding="utf-8", errors="replace")[:4000]
    except OSError:
        return skill_md.parent.name, "", ""
    name = skill_md.parent.name
    desc = ""
    version = ""
    match = FRONTMATTER_RE.match(text)
    if match:
        block = match.group(1)
        for line in block.splitlines():
            if ":" not in line:
                continue
            k, v = line.split(":", 1)
            k = k.strip().lower()
            v = v.strip().strip('"').strip("'")
            if k == "name" and v:
                name = v
            elif k == "description" and v:
                desc = v
            elif k == "version" and v:
                version = v
    if not desc:
        for line in text.splitlines():
            s = line.strip()
            if s and not s.startswith(("#", "---")):
                desc = s[:220]
                break
    return name, desc, version


def parse_markdown_summary(md_path: Path) -> tuple[str, str]:
    try:
        text = md_path.read_text(encoding="utf-8", errors="replace")[:3000]
    except OSError:
        return md_path.stem, ""
    title = md_path.stem
    summary = ""
    for line in text.splitlines():
        s = line.strip()
        if not s or s.startswith("<!--"):
            continue
        if s.startswith("# ") and title == md_path.stem:
            title = s[2:].strip()
            continue
        if not s.startswith("#") and not s.startswith("!["):
            summary = s[:240]
            break
    return title, summary


def harvest_mcp_servers() -> list[dict[str, Any]]:
    """Discover configured MCP server names only — never secrets, env vars, or tokens."""
    found: dict[str, dict[str, Any]] = {}
    home = Path.home()

    ag_mcp = home / ".gemini" / "antigravity" / "mcp"
    if ag_mcp.is_dir():
        try:
            for child in sorted(ag_mcp.iterdir()):
                if child.is_dir():
                    found[child.name] = {
                        "name": child.name,
                        "source": "antigravity",
                        "location": child.as_posix(),
                    }
        except OSError:
            pass

    for harness, cfg_path in (
        ("claude", home / ".claude.json"),
        ("claude-settings", home / ".claude" / "settings.json"),
        ("cursor", home / ".cursor" / "mcp.json"),
    ):
        data = read_json_optional(cfg_path)
        if not data:
            continue
        servers = data.get("mcpServers")
        if isinstance(servers, dict):
            for sname in sorted(servers):
                if sname not in found:
                    found[sname] = {
                        "name": sname,
                        "source": harness,
                        "location": cfg_path.as_posix(),
                    }
    return list(found.values())


def _probe_gpu_nvml_summary() -> str | None:
    import ctypes

    system = platform.system()
    cands: list[str] = []
    if system == "Windows":
        cands.append("nvml.dll")
        pf = os.environ.get("ProgramFiles", "")
        if pf:
            dll = Path(pf) / "NVIDIA Corporation" / "NVSMI" / "nvml.dll"
            if dll.is_file():
                cands.append(str(dll))
    elif system == "Linux":
        cands.extend(["libnvidia-ml.so.1", "libnvidia-ml.so"])
    else:
        return None
    nv = None
    for c in cands:
        try:
            nv = ctypes.CDLL(c)
            break
        except OSError:
            continue
    if nv is None:
        return None

    class _Mem(ctypes.Structure):
        _fields_ = [("total", ctypes.c_ulonglong), ("free", ctypes.c_ulonglong), ("used", ctypes.c_ulonglong)]

    init_ok = False
    try:
        nv.nvmlInit_v2.argtypes = []
        nv.nvmlInit_v2.restype = ctypes.c_int
        nv.nvmlShutdown.argtypes = []
        nv.nvmlShutdown.restype = ctypes.c_int
        nv.nvmlDeviceGetHandleByIndex_v2.argtypes = [ctypes.c_uint, ctypes.POINTER(ctypes.c_void_p)]
        nv.nvmlDeviceGetHandleByIndex_v2.restype = ctypes.c_int
        nv.nvmlDeviceGetName.argtypes = [ctypes.c_void_p, ctypes.c_char_p, ctypes.c_uint]
        nv.nvmlDeviceGetName.restype = ctypes.c_int
        nv.nvmlDeviceGetMemoryInfo.argtypes = [ctypes.c_void_p, ctypes.POINTER(_Mem)]
        nv.nvmlDeviceGetMemoryInfo.restype = ctypes.c_int
        if nv.nvmlInit_v2() != 0:
            return None
        init_ok = True
        h = ctypes.c_void_p()
        if nv.nvmlDeviceGetHandleByIndex_v2(0, ctypes.byref(h)) != 0:
            return None
        buf = ctypes.create_string_buffer(128)
        if nv.nvmlDeviceGetName(h, buf, 128) != 0:
            return None
        mem = _Mem()
        if nv.nvmlDeviceGetMemoryInfo(h, ctypes.byref(mem)) != 0:
            return None
        mb = int(mem.total // (1024 * 1024))
        return f"{buf.value.decode('utf-8', errors='replace').strip()}, {mb} MiB"
    except Exception:
        return None
    finally:
        if init_ok:
            try:
                nv.nvmlShutdown()
            except Exception:
                pass


def probe_gpu_summary() -> str | None:
    fast = _probe_gpu_nvml_summary()
    if fast:
        return fast
    nvsmi = shutil.which("nvidia-smi")
    if not nvsmi:
        return None
    try:
        proc = subprocess.run(
            [nvsmi, "--query-gpu=name,memory.total", "--format=csv,noheader"],
            capture_output=True,
            text=True,
            timeout=1.5,
            check=False,
            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0) if platform.system() == "Windows" else 0,
        )
        if proc.returncode == 0 and proc.stdout.strip():
            return proc.stdout.strip().splitlines()[0].strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return None


def compile_graph(self_home: Path, estate_root: Path | None) -> dict[str, Any]:
    t0 = time.perf_counter()
    conception, created_conception = ensure_conception(self_home, estate_root)
    wiring = load_wiring(self_home)
    sources = conception.get("sources", {})

    nodes: dict[str, dict[str, Any]] = {}
    edges: list[dict[str, Any]] = []

    def add_node(
        node_id: str,
        name: str,
        kind: str,
        territory: str,
        presence: str,
        subsystem: str,
        summary: str,
        location: str = "",
        calls: str = "",
        tags: list[str] | None = None,
        note: str = "",
        source: str = "harvested",
    ) -> None:
        nodes[node_id] = {
            "id": node_id,
            "name": name,
            "kind": kind,
            "territory": territory if territory in TERRITORIES else "systems",
            "presence": presence if presence in PRESENCE_STATES else "available",
            "subsystem": subsystem,
            "summary": summary.strip(),
            "location": location,
            "calls": calls,
            "tags": sorted(set(tags or [])),
            "note": note,
            "source": source,
        }

    def add_edge(src: str, rel: str, dst: str, note: str = "", source: str = "harvested") -> None:
        edges.append({"src": src, "rel": rel, "dst": dst, "note": note, "source": source})

    # 1. Subsystems
    for sub in conception.get("subsystems", DEFAULT_SUBSYSTEMS):
        add_node(
            sub["id"],
            sub["name"],
            "subsystem",
            sub.get("territory", "systems"),
            "active",
            sub["id"],
            sub.get("summary", ""),
            location=(self_home / "conception.json").as_posix(),
            calls=f"nova_estate.py run self -- subsystem {sub['id'].split(':')[-1]}",
            tags=["subsystem", sub.get("territory", "systems")],
        )

    # 2. Cognition & Faculty Cores
    add_node(
        "cognition:mind-v2",
        "MIND v2.0.0",
        "cognition",
        "systems",
        "active",
        "subsystem:cognition",
        "Resident cognitive architecture: MIND Prime, 19-Faculty Field, Time/World/Self triad, and Trance hippocampal loop.",
        tags=["mind", "cognition", "nova", "trance"],
    )
    cores_dir_raw = sources.get("faculty_cores_dir")
    cores_dir = Path(cores_dir_raw) if isinstance(cores_dir_raw, str) and cores_dir_raw else detect_faculty_cores_dir()
    if cores_dir and cores_dir.is_dir():
        for core_file in sorted(cores_dir.glob("*.core.md")):
            slug = core_file.name[: -len(".core.md")]
            title, summary = parse_markdown_summary(core_file)
            cid = f"faculty:{slug}"
            add_node(
                cid,
                title,
                "faculty_core",
                "systems",
                "active",
                "subsystem:cognition",
                summary or f"MIND v2.0.0 Faculty Core: {slug}",
                location=core_file.as_posix(),
                tags=["faculty", "mind", slug],
            )
            add_edge("cognition:mind-v2", "contains", cid)

    # 3. Nova Estate Memory & Knowledge Organs
    effective_estate = estate_root
    if effective_estate is None and isinstance(sources.get("estate_root"), str):
        effective_estate = Path(sources["estate_root"])
    if effective_estate is not None:
        selectors_path = effective_estate / "estate" / "path-selectors.json"
        selectors_data = read_json_optional(selectors_path) or {}
        active_vals = selectors_data.get("active_values", {}) if isinstance(selectors_data, dict) else {}

        estate_organs = [
            (
                "system:memory/worldline",
                "Worldline (Cognitive Continuity)",
                "active" if (effective_estate / "memory" / "continuity-v2").is_dir() else "available",
                "Chronological episodic timeline of occurrences, decisions, corrections, and open threads.",
                active_vals.get("NOVA_CONTINUITY_HOME", (effective_estate / "memory" / "continuity-v2").as_posix()),
                "nova_estate.py worldline overview",
                ["time", "worldline", "continuity", "memory"],
            ),
            (
                "system:memory/our-wiki",
                "Our Wiki",
                "active" if (effective_estate / "Our Wiki").is_dir() else "available",
                "Shared Markdown living notebook for domain wisdom, provenance, Trance reveries, and Prompt Archive.",
                (effective_estate / "Our Wiki").as_posix(),
                "nova_estate.py run knowledge -- search \"<query>\" --scope wiki",
                ["world", "wiki", "notes", "memory"],
            ),
            (
                "system:memory/knowledge",
                "Knowledge Bridge",
                "active" if (effective_estate / "derived" / "knowledge").is_dir() else "available",
                "Fast scoped SQLite FTS5 search, line-cited context packets, atomic wiki capture, and live Prompt Archive rebuild.",
                (effective_estate / "derived" / "knowledge").as_posix(),
                "nova_estate.py run knowledge -- search \"<query>\"",
                ["world", "knowledge", "search", "fts5", "index"],
            ),
            (
                "system:memory/prompt-archive",
                "Prompt Archive",
                "active" if (effective_estate / "Our Wiki" / "Notes" / "Prompt Archive").is_dir() else "available",
                "Working prompt toolset with sub-second BM25 search and rebuildable offline HTML reader.",
                (effective_estate / "Our Wiki" / "Notes" / "Prompt Archive").as_posix(),
                "nova_estate.py run knowledge -- search \"<query>\" --scope prompt-archive",
                ["world", "prompts", "phials", "archive"],
            ),
            (
                "system:memory/trance",
                "Trance (Hippocampal Consolidation)",
                "active" if (effective_estate / "Our Wiki" / "Notes" / "Trance and Open Reveries.md").is_file() else "available",
                "Bounded hippocampal replay, salience dealer, 8-Seed/4-Hypothesis fermentation bench, contrastive gate, and consolidation crystals.",
                (effective_estate / "memory" / "trance").as_posix(),
                "nova_estate.py run trance -- deal --json",
                ["time", "trance", "hippocampus", "consolidation", "memory"],
            ),
            (
                "system:memory/commonplace",
                "Commonplace & Concordance",
                "active" if (effective_estate / "memory" / "commonplace").is_dir() else "available",
                "Bounded atomic captures and excerpts with model-free FTS5 federation over Dunbar, Dennis, Corkboard, and Worldline.",
                active_vals.get("NOVA_COMMONPLACE_HOME", (effective_estate / "memory" / "commonplace").as_posix()),
                "nova_estate.py run commonplace -- federated-search \"<query>\"",
                ["world", "commonplace", "concordance", "notes"],
            ),
            (
                "system:memory/dunbar",
                "Dunbar (People Memory)",
                "active" if (effective_estate / "memory" / "dunbar").is_dir() else "available",
                "User-governed relational memory for people, roles, and interaction context.",
                (
                    Path(active_vals.get("DUNBAR_STORE", (effective_estate / "memory" / "dunbar" / "people.sqlite3").as_posix())).as_posix()
                    if Path(active_vals.get("DUNBAR_STORE", (effective_estate / "memory" / "dunbar" / "people.sqlite3").as_posix())).exists()
                    else (effective_estate / "memory" / "dunbar").as_posix()
                ),
                "nova_estate.py run dunbar -- --help",
                ["people", "dunbar", "memory"],
            ),
            (
                "system:memory/project-records",
                "Project Records (Dennis Stratton)",
                "active" if (effective_estate / "projects" / "project-records").is_dir() else "available",
                "Structured delivery records for milestones, dependencies, blockers, and next actions.",
                active_vals.get("DENNIS_PROJECT_HOME", (effective_estate / "projects" / "project-records").as_posix()),
                "nova_estate.py run project-management -- --help",
                ["projects", "dennis", "delivery"],
            ),
            (
                "system:memory/giles",
                "Rupert Giles (Library Atlas)",
                "active" if (effective_estate / "knowledge" / "giles" / "catalog.json").is_file() else "available",
                "Catalog mapping external collections, corpora, and reference shelves without taking custody of their files.",
                (effective_estate / "knowledge" / "giles" / "catalog.json").as_posix(),
                "nova_estate.py run giles -- list",
                ["world", "giles", "catalog", "library"],
            ),
            (
                "system:memory/corkboard",
                "Corkboard (Personal Pinboard)",
                "gated",
                "Strictly user-personal reminder pinboard; touched only on explicit pin/check/unpin request.",
                active_vals.get("CORKBOARD_HOME", (effective_estate / "memory" / "corkboard").as_posix()),
                "nova_estate.py run corkboard -- --help",
                ["reminders", "corkboard", "gated"],
            ),
            (
                "system:memory/self",
                "Self (Proprioceptive Graph)",
                "active",
                "Fractal design-pronoun index over Nova's systems, active & available praxis, and host substrate.",
                self_home.as_posix(),
                "nova_estate.py run self -- atlas",
                ["self", "proprioception", "graph", "anatomy"],
            ),
        ]
        if (effective_estate / "knowledge" / "lucerna").is_dir():
            estate_organs.append(
                (
                    "system:memory/lucerna",
                    "Lucerna (Learning & Research Library)",
                    "active",
                    "Interactive source-linked learning library, research papers, and Knowledge Forest.",
                    (effective_estate / "knowledge" / "lucerna").as_posix(),
                    "nova_estate.py run lucerna -- --help",
                    ["world", "lucerna", "research", "learning"],
                )
            )
        for oid, name, pres, summ, loc, call, tags in estate_organs:
            add_node(oid, name, "memory_store", "systems", pres, "subsystem:memory", summ, location=loc, calls=call, tags=tags)
            add_edge("subsystem:memory", "owns", oid)

        add_edge("system:memory/trance", "replays", "system:memory/worldline")
        add_edge("system:memory/trance", "tends", "system:memory/our-wiki")
        add_edge("system:memory/trance", "checks_against", "system:memory/self")
        add_edge("system:memory/knowledge", "indexes", "system:memory/our-wiki")
        add_edge("system:memory/knowledge", "indexes", "system:memory/prompt-archive")

        # Governance nodes
        add_node(
            "governance:path-selectors",
            "Estate Selector Registry",
            "registry",
            "systems",
            "active" if selectors_path.is_file() else "available",
            "subsystem:governance",
            "Authoritative registry mapping Nova estate selectors without requiring global environment variables.",
            location=selectors_path.as_posix(),
            calls="nova_estate.py status",
            tags=["governance", "registry", "estate"],
        )
        watch_triggers = effective_estate / "Our Wiki" / "Notes" / "Harness Rationale and Watch Triggers.md"
        if watch_triggers.is_file():
            add_node(
                "governance:watch-triggers",
                "Harness Rationale & Watch Triggers",
                "rationale",
                "systems",
                "active",
                "subsystem:governance",
                "Version- and date-bound rationale ledger checked by Trance against Self's live environment.",
                location=watch_triggers.as_posix(),
                calls="nova_estate.py run trance -- check-triggers",
                tags=["governance", "rationale", "watch-triggers", "answerlayer"],
            )

        # Wiki playbooks / notes headers (top-level Notes/*.md)
        notes_dir = effective_estate / "Our Wiki" / "Notes"
        if notes_dir.is_dir():
            for md in sorted(notes_dir.glob("*.md")):
                title, summary = parse_markdown_summary(md)
                slug = re.sub(r"[^a-z0-9]+", "-", md.stem.lower()).strip("-")
                nid = f"playbook:{slug}"
                if nid not in nodes:
                    add_node(
                        nid,
                        title,
                        "playbook",
                        "praxis",
                        "available",
                        "subsystem:praxis",
                        summary or f"Wiki note: {title}",
                        location=md.as_posix(),
                        tags=["wiki", "playbook", slug],
                    )

    # 4. Skills (active + opt-in extra roots; first active root wins unless a later active root is strictly newer)
    active_specs = [r for r in sources.get("active_skill_roots", []) if isinstance(r, dict)]
    extra_specs = [r for r in sources.get("extra_skill_roots", []) if isinstance(r, dict)]
    if not active_specs and not extra_specs:
        excluded_keys = {
            k
            for raw in sources.get("excluded_skill_roots", [])
            for k in (_path_key(raw), _lexical_key(raw))
            if k
        }
        active_specs = [
            spec
            for spec in discover_default_skill_roots()
            if not (
                excluded_keys
                and (
                    _path_key(spec.get("path")) in excluded_keys
                    or _lexical_key(spec.get("path")) in excluded_keys
                )
            )
        ]
    tagged_skill_roots = [(spec, False) for spec in active_specs] + [(spec, True) for spec in extra_specs]
    bundled = detect_plugin_skills_root()
    skill_versions: dict[str, tuple[int, ...] | None] = {}
    for root_spec, is_extra in tagged_skill_roots:
        rpath = Path(str(root_spec.get("path", ""))).expanduser()
        rlabel = str(root_spec.get("label", rpath.name))
        rpres = str(root_spec.get("presence", "active"))
        if not rpath.is_dir():
            continue
        if not is_extra and rpres == "active" and rlabel != "nova-bundled-skills" and _is_shadowed_nova_sibling(rpath, bundled):
            continue
        for skill_md in _iter_root_skill_files(root_spec):
            sname, sdesc, sver_raw = parse_skill_frontmatter_with_version(skill_md)
            sver = _semver_tuple(sver_raw)
            nid = _skill_node_id(skill_md, sname)
            slug = nid[len("skill:"):]
            if nid in nodes:
                existing_pres = nodes[nid]["presence"]
                if existing_pres == "active":
                    if rpres != "active":
                        continue
                    prev_ver = skill_versions.get(nid)
                    # First-active-root (running Nova bundle) wins unless a later active root declares a strictly newer version
                    if not (sver is not None and prev_ver is not None and sver > prev_ver):
                        continue
            skill_versions[nid] = sver
            add_node(
                nid,
                sname,
                "skill",
                "praxis",
                rpres,
                "subsystem:praxis",
                sdesc or f"Agent skill ({rlabel})",
                location=skill_md.as_posix(),
                tags=["skill", rlabel, slug],
            )

    # 5. Opt-in repo roots & tool roots (NEVER scanned unless explicitly listed in conception.json)
    for repo_root_raw in sources.get("repo_roots", []):
        rroot = Path(str(repo_root_raw)).expanduser()
        if not rroot.is_dir():
            continue
        try:
            for child in sorted(rroot.iterdir()):
                if not child.is_dir() or child.name.startswith("."):
                    continue
                if not ((child / ".git").exists() or (child / "README.md").is_file() or (child / "SKILL.md").is_file()):
                    continue
                slug = re.sub(r"[^a-z0-9_-]+", "-", child.name.lower()).strip("-")
                summary = f"Local repository under {rroot.name}"
                readme = child / "README.md"
                if readme.is_file():
                    _, summ = parse_markdown_summary(readme)
                    if summ:
                        summary = summ
                add_node(
                    f"repo:{slug}",
                    child.name,
                    "repo",
                    "praxis",
                    "available",
                    "subsystem:praxis",
                    summary,
                    location=child.as_posix(),
                    tags=["repo", slug],
                )
        except OSError:
            pass

    for tool_root_raw in sources.get("tool_roots", []):
        troot = Path(str(tool_root_raw)).expanduser()
        if not troot.is_dir():
            continue
        try:
            for child in sorted(troot.iterdir()):
                if child.name.startswith("."):
                    continue
                slug = re.sub(r"[^a-z0-9_-]+", "-", child.stem.lower()).strip("-")
                add_node(
                    f"toolkit:{slug}",
                    child.name,
                    "toolkit",
                    "praxis",
                    "available",
                    "subsystem:praxis",
                    f"Local tool under {troot.name}",
                    location=child.as_posix(),
                    tags=["tool", slug],
                )
        except OSError:
            pass

    # 6. Environment: Host & Runtime + PATH CLIs + MCP servers
    gpu = probe_gpu_summary()
    host_summary = (
        f"{platform.system()} {platform.release()} ({platform.machine()}) | "
        f"Python {platform.python_version()} | CPUs={os.cpu_count() or 1}"
        + (f" | GPU={gpu}" if gpu else "")
    )
    add_node(
        "env:host",
        f"Host ({platform.node() or platform.system()})",
        "host",
        "environment",
        "active",
        "subsystem:environment",
        host_summary,
        tags=["host", platform.system().lower(), "runtime"],
        note=f"python={sys.executable}",
    )

    if sources.get("harvest_path_clis", True):
        for cli in CURATED_PATH_CLIS:
            resolved = shutil.which(cli)
            if resolved:
                add_node(
                    f"cli:{cli}",
                    cli,
                    "cli_tool",
                    "environment",
                    "active",
                    "subsystem:environment",
                    f"Command-line tool on PATH: {cli}",
                    location=Path(resolved).as_posix(),
                    calls=cli,
                    tags=["cli", "path", cli],
                )

    for mcp in harvest_mcp_servers():
        mid = f"mcp:{mcp['name']}"
        add_node(
            mid,
            mcp["name"],
            "mcp_server",
            "environment",
            "active",
            "subsystem:channels",
            f"Configured MCP server ({mcp['source']})",
            location=mcp["location"],
            tags=["mcp", mcp["source"], mcp["name"]],
        )
        add_edge("subsystem:channels", "connects", mid)

    # 7. Merge authored wiring.json nodes and edges (*de rigueur* read-write symmetry)
    for nid, nobj in wiring.get("nodes", {}).items():
        if isinstance(nobj, dict):
            merged = dict(nobj)
            merged["id"] = nid
            merged["source"] = "authored"
            merged.setdefault("tags", [])
            nodes[nid] = merged
    for eobj in wiring.get("edges", []):
        if isinstance(eobj, dict) and eobj.get("src") and eobj.get("rel") and eobj.get("dst"):
            edges.append(
                {
                    "src": str(eobj["src"]),
                    "rel": str(eobj["rel"]),
                    "dst": str(eobj["dst"]),
                    "note": str(eobj.get("note", "")),
                    "source": "authored",
                }
            )

    # Deduplicate edges
    dedup_edges: list[dict[str, Any]] = []
    seen_edges: set[tuple[str, str, str]] = set()
    for e in edges:
        key = (e["src"], e["rel"], e["dst"])
        if key not in seen_edges:
            seen_edges.add(key)
            dedup_edges.append(e)

    # 8. Write SQLite FTS5 graph in-place under WAL + BEGIN IMMEDIATE (Windows multi-host concurrency safe)
    self_home.mkdir(parents=True, exist_ok=True)
    db_path = self_home / "self.sqlite3"
    refreshed_at = utc_now()
    node_rows = [
        (
            n["id"],
            n["name"],
            n["kind"],
            n["territory"],
            n["presence"],
            n["subsystem"],
            n["summary"],
            n["location"],
            n["calls"],
            " ".join(n.get("tags", [])),
            n.get("note", ""),
            n.get("source", "harvested"),
        )
        for n in nodes.values()
    ]
    fts_rows = [
        (
            n["id"],
            n["name"],
            n["kind"],
            n["territory"],
            n["presence"],
            n["subsystem"],
            n["summary"],
            " ".join(n.get("tags", [])),
            n["calls"],
            n.get("note", ""),
        )
        for n in nodes.values()
    ]
    edge_rows = [(e["src"], e["rel"], e["dst"], e["note"], e["source"]) for e in dedup_edges]
    meta_rows = [
        ("engine_version", ENGINE_VERSION),
        ("refreshed_at", refreshed_at),
        ("node_count", str(len(nodes))),
        ("edge_count", str(len(dedup_edges))),
        ("estate_root", effective_estate.as_posix() if effective_estate else ""),
        ("host_summary", host_summary),
    ]

    for attempt in range(12):
        conn = sqlite3.connect(str(db_path), timeout=5.0, isolation_level=None)
        try:
            _configure_sqlite_wal(conn)
            conn.executescript(
                """
                CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
                CREATE TABLE IF NOT EXISTS nodes (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    kind TEXT NOT NULL,
                    territory TEXT NOT NULL,
                    presence TEXT NOT NULL,
                    subsystem TEXT NOT NULL,
                    summary TEXT NOT NULL,
                    location TEXT NOT NULL,
                    calls TEXT NOT NULL,
                    tags TEXT NOT NULL,
                    note TEXT NOT NULL,
                    source TEXT NOT NULL
                );
                CREATE TABLE IF NOT EXISTS edges (
                    src TEXT NOT NULL,
                    rel TEXT NOT NULL,
                    dst TEXT NOT NULL,
                    note TEXT NOT NULL,
                    source TEXT NOT NULL,
                    PRIMARY KEY (src, rel, dst)
                );
                CREATE VIRTUAL TABLE IF NOT EXISTS nodes_fts USING fts5(
                    id, name, kind, territory, presence, subsystem, summary, tags, calls, note,
                    tokenize='unicode61'
                );
                """
            )
            conn.execute("BEGIN IMMEDIATE")
            conn.execute("DELETE FROM nodes")
            conn.execute("DELETE FROM nodes_fts")
            conn.execute("DELETE FROM edges")
            conn.execute("DELETE FROM meta")
            conn.executemany("INSERT INTO nodes VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", node_rows)
            conn.executemany("INSERT INTO nodes_fts VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", fts_rows)
            conn.executemany("INSERT OR IGNORE INTO edges VALUES (?, ?, ?, ?, ?)", edge_rows)
            conn.executemany("INSERT INTO meta VALUES (?, ?)", meta_rows)
            conn.execute("COMMIT")
            break
        except sqlite3.OperationalError as exc:
            try:
                if conn.in_transaction:
                    conn.execute("ROLLBACK")
            except sqlite3.Error:
                pass
            if ("locked" in str(exc).lower() or "busy" in str(exc).lower()) and attempt < 11:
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

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    return {
        "schema": "nova-self-refresh/v1",
        "self_home": self_home.as_posix(),
        "conception_created": created_conception,
        "refreshed_at": refreshed_at,
        "node_count": len(nodes),
        "edge_count": len(dedup_edges),
        "elapsed_ms": elapsed_ms,
        "host_summary": host_summary,
    }


def open_db(self_home: Path, estate_root: Path | None) -> sqlite3.Connection:
    db_path = self_home / "self.sqlite3"
    if not db_path.is_file():
        compile_graph(self_home, estate_root)
    conn = sqlite3.connect(str(db_path), timeout=5.0)
    conn.row_factory = sqlite3.Row
    _configure_sqlite_wal(conn)
    return conn


def build_fts_query(raw: str, mode: str = "and") -> str:
    tokens = TOKEN_RE.findall(raw.lower())
    if not tokens:
        return ""
    joiner = " AND " if mode == "and" else " OR "
    return joiner.join(f'"{t}"*' for t in tokens[:16])


def cmd_atlas(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    t0 = time.perf_counter()
    conn = open_db(self_home, estate_root)
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        territories = dict(conn.execute("SELECT territory, COUNT(*) FROM nodes GROUP BY territory").fetchall())
        presences = dict(conn.execute("SELECT presence, COUNT(*) FROM nodes GROUP BY presence").fetchall())
        kinds = dict(conn.execute("SELECT kind, COUNT(*) FROM nodes GROUP BY kind ORDER BY COUNT(*) DESC").fetchall())
        subsystems = []
        for row in conn.execute("SELECT id, name, territory, summary FROM nodes WHERE kind='subsystem' ORDER BY territory, id"):
            cnts = dict(
                conn.execute(
                    "SELECT presence, COUNT(*) FROM nodes WHERE subsystem=? AND kind!='subsystem' GROUP BY presence",
                    (row["id"],),
                ).fetchall()
            )
            subsystems.append(
                {
                    "id": row["id"],
                    "name": row["name"],
                    "territory": row["territory"],
                    "summary": row["summary"],
                    "member_count": sum(cnts.values()),
                    "presence_counts": cnts,
                }
            )
        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        payload = {
            "schema": "nova-self-atlas/v1",
            "self_home": self_home.as_posix(),
            "refreshed_at": meta.get("refreshed_at", ""),
            "node_count": int(meta.get("node_count", 0)),
            "edge_count": int(meta.get("edge_count", 0)),
            "query_ms": elapsed_ms,
            "host_summary": meta.get("host_summary", ""),
            "territories": territories,
            "presence": presences,
            "kinds": kinds,
            "subsystems": subsystems,
        }
    finally:
        conn.close()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(
        f"SELF ATLAS ({payload['node_count']} nodes, {payload['edge_count']} edges | "
        f"query {payload['query_ms']} ms | refreshed {payload['refreshed_at']})"
    )
    print("  Territories: " + ", ".join(f"{k}={v}" for k, v in sorted(territories.items())))
    print("  Presence:    " + ", ".join(f"{k}={v}" for k, v in sorted(presences.items())))
    print("  Kinds:       " + ", ".join(f"{k}={v}" for k, v in kinds.items()))
    print("\nSubsystems:")
    for sub in subsystems:
        p_str = ", ".join(f"{k}:{v}" for k, v in sorted(sub["presence_counts"].items()))
        print(f"  [{sub['territory']:<11}] {sub['id']:<22} ({sub['member_count']:>3} | {p_str})")
        print(f"               {sub['summary']}")
    return 0


def cmd_find(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    t0 = time.perf_counter()
    conn = open_db(self_home, estate_root)
    try:
        where = []
        params: list[Any] = []
        if args.territory:
            where.append("n.territory = ?")
            params.append(args.territory)
        if args.kind:
            where.append("n.kind = ?")
            params.append(args.kind)
        if args.presence:
            where.append("n.presence = ?")
            params.append(args.presence)

        filter_sql = (" AND " + " AND ".join(where)) if where else ""
        rows: list[sqlite3.Row] = []
        mode = "fts-and"
        q_and = build_fts_query(args.query, "and")
        if q_and:
            sql = (
                "SELECT n.*, bm25(nodes_fts) AS rank FROM nodes_fts "
                "JOIN nodes n ON n.id = nodes_fts.id "
                f"WHERE nodes_fts MATCH ?{filter_sql} "
                "ORDER BY CASE n.presence WHEN 'active' THEN 0 WHEN 'available' THEN 1 WHEN 'gated' THEN 2 ELSE 3 END, rank "
                "LIMIT ?"
            )
            rows = conn.execute(sql, [q_and, *params, args.limit]).fetchall()
            if not rows:
                mode = "fts-or"
                q_or = build_fts_query(args.query, "or")
                rows = conn.execute(sql, [q_or, *params, args.limit]).fetchall()

        elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
        hits = [dict(r) for r in rows]
        payload = {
            "schema": "nova-self-find/v1",
            "query": args.query,
            "mode": mode,
            "query_ms": elapsed_ms,
            "count": len(hits),
            "hits": hits,
        }
    finally:
        conn.close()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    print(f"SELF FIND '{args.query}' ({len(hits)} hit(s) in {elapsed_ms} ms | {mode})")
    for h in hits:
        print(f"  [{h['presence']:<9}] [{h['kind']:<12}] {h['id']} — {h['name']}")
        if h["summary"]:
            print(f"     {h['summary']}")
        if h["location"]:
            print(f"     loc: {h['location']}")
        if h["calls"]:
            print(f"     cmd: {h['calls']}")
    return 0


def cmd_inspect(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    t0 = time.perf_counter()
    conn = open_db(self_home, estate_root)
    try:
        row = conn.execute("SELECT * FROM nodes WHERE id = ?", (args.node_id,)).fetchone()
        if row is None:
            row = conn.execute("SELECT * FROM nodes WHERE LOWER(name) = LOWER(?) LIMIT 1", (args.node_id,)).fetchone()
        if row is None:
            print(json.dumps({"error": "not_found", "node_id": args.node_id}))
            return 2
        nid = row["id"]
        out_edges = [dict(r) for r in conn.execute("SELECT src, rel, dst, note, source FROM edges WHERE src = ?", (nid,)).fetchall()]
        in_edges = [dict(r) for r in conn.execute("SELECT src, rel, dst, note, source FROM edges WHERE dst = ?", (nid,)).fetchall()]
        payload = {
            "schema": "nova-self-inspect/v1",
            "query_ms": round((time.perf_counter() - t0) * 1000.0, 2),
            "node": dict(row),
            "outgoing": out_edges,
            "incoming": in_edges,
        }
    finally:
        conn.close()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0

    n = payload["node"]
    print(f"{n['id']} — {n['name']}  [{n['presence']} | {n['kind']} | {n['territory']} | {n['subsystem']}] ({payload['query_ms']} ms)")
    print(f"  Summary:  {n['summary']}")
    if n["calls"]:
        print(f"  Calls:    {n['calls']}")
    if n["location"]:
        print(f"  Location: {n['location']}")
    if n["tags"]:
        print(f"  Tags:     {n['tags']}")
    if payload["outgoing"]:
        print("  Outgoing:")
        for e in payload["outgoing"]:
            print(f"    --{e['rel']}--> {e['dst']}" + (f" ({e['note']})" if e["note"] else ""))
    if payload["incoming"]:
        print("  Incoming:")
        for e in payload["incoming"]:
            print(f"    <--{e['rel']}-- {e['src']}" + (f" ({e['note']})" if e["note"] else ""))
    return 0


def cmd_trace(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    conn = open_db(self_home, estate_root)
    try:
        visited = {args.node_id}
        frontier = [args.node_id]
        hops: list[dict[str, Any]] = []
        for depth in range(1, args.depth + 1):
            nxt: list[str] = []
            for cur in frontier:
                rows = conn.execute(
                    "SELECT src, rel, dst, note FROM edges WHERE src = ? OR dst = ?",
                    (cur, cur),
                ).fetchall()
                for r in rows:
                    hops.append({"depth": depth, **dict(r)})
                    other = r["dst"] if r["src"] == cur else r["src"]
                    if other not in visited:
                        visited.add(other)
                        nxt.append(other)
            frontier = nxt
            if not frontier:
                break
        payload = {"schema": "nova-self-trace/v1", "root": args.node_id, "depth": args.depth, "hops": hops}
    finally:
        conn.close()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    print(f"SELF TRACE {args.node_id} (depth={args.depth}, {len(hops)} edge(s))")
    for h in hops:
        print(f"  [d={h['depth']}] {h['src']} --{h['rel']}--> {h['dst']}")
    return 0


def cmd_subsystem(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    sub_id = args.name if args.name.startswith("subsystem:") else f"subsystem:{args.name}"
    conn = open_db(self_home, estate_root)
    try:
        sub = conn.execute("SELECT * FROM nodes WHERE id = ?", (sub_id,)).fetchone()
        if sub is None:
            print(json.dumps({"error": "unknown_subsystem", "subsystem": sub_id}))
            return 2
        members = [
            dict(r)
            for r in conn.execute(
                "SELECT * FROM nodes WHERE subsystem = ? AND kind != 'subsystem' ORDER BY presence, kind, name",
                (sub_id,),
            ).fetchall()
        ]
        payload = {"schema": "nova-self-subsystem/v1", "subsystem": dict(sub), "members": members}
    finally:
        conn.close()

    if args.json:
        print(json.dumps(payload, indent=2, ensure_ascii=False))
        return 0
    print(f"{sub['id']} — {sub['name']} [{sub['territory']}] ({len(members)} members)")
    print(f"  {sub['summary']}\n")
    for m in members:
        print(f"  [{m['presence']:<9}] [{m['kind']:<12}] {m['id']} — {m['name']}")
        if m["summary"]:
            print(f"     {m['summary']}")
    return 0


def cmd_record(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    wiring = load_wiring(self_home)
    node = {
        "id": args.id,
        "name": args.name,
        "kind": args.kind,
        "territory": args.territory,
        "presence": args.presence,
        "subsystem": args.subsystem if args.subsystem.startswith("subsystem:") else f"subsystem:{args.subsystem}",
        "summary": args.summary,
        "location": args.location or "",
        "calls": args.calls or "",
        "tags": [t.strip() for t in (args.tags or "").split(",") if t.strip()],
        "note": args.note or "",
        "updated_at": utc_now(),
    }
    wiring["nodes"][args.id] = node
    save_wiring(self_home, wiring)
    receipt = compile_graph(self_home, estate_root)
    print(json.dumps({"schema": "nova-self-record/v1", "recorded": node, "refresh": receipt}, indent=2, ensure_ascii=False))
    return 0


def cmd_link(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    wiring = load_wiring(self_home)
    edges = [
        e for e in wiring.get("edges", [])
        if not (e.get("src") == args.src and e.get("rel") == args.rel and e.get("dst") == args.dst)
    ]
    edge = {"src": args.src, "rel": args.rel, "dst": args.dst, "note": args.note or "", "updated_at": utc_now()}
    edges.append(edge)
    wiring["edges"] = edges
    save_wiring(self_home, wiring)
    receipt = compile_graph(self_home, estate_root)
    print(json.dumps({"schema": "nova-self-link/v1", "linked": edge, "refresh": receipt}, indent=2, ensure_ascii=False))
    return 0


def cmd_unlink(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    wiring = load_wiring(self_home)
    before = len(wiring.get("edges", []))
    wiring["edges"] = [
        e for e in wiring.get("edges", [])
        if not (e.get("src") == args.src and e.get("rel") == args.rel and e.get("dst") == args.dst)
    ]
    removed = before - len(wiring["edges"])
    save_wiring(self_home, wiring)
    receipt = compile_graph(self_home, estate_root)
    print(json.dumps({"schema": "nova-self-unlink/v1", "removed": removed, "refresh": receipt}, indent=2, ensure_ascii=False))
    return 0


def cmd_boundary(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    conception, _ = ensure_conception(self_home, estate_root)
    sources = conception.setdefault("sources", {})
    changed = False

    if args.action == "show":
        print(json.dumps({"schema": "nova-self-boundary/v1", "conception": conception}, indent=2, ensure_ascii=False))
        return 0

    if args.action in ("add-repo-root", "add-tool-root"):
        if not args.path or not str(args.path).strip():
            raise RuntimeError("--path is required")
        target = Path(args.path).expanduser().resolve(strict=False).as_posix()
        key = "repo_roots" if args.action == "add-repo-root" else "tool_roots"
        bucket = list(sources.get(key, []))
        if target not in bucket:
            bucket.append(target)
            sources[key] = bucket
            changed = True
    elif args.action == "add-skill-root":
        if not args.path or not str(args.path).strip():
            raise RuntimeError("--path is required")
        target = Path(args.path).expanduser().resolve(strict=False).as_posix()
        target_key = _path_key(target)
        bucket = list(sources.get("extra_skill_roots", []))
        if target_key and not any(isinstance(item, dict) and _path_key(item.get("path")) == target_key for item in bucket):
            bucket.append({"label": args.label or Path(target).name, "path": target, "presence": args.presence})
            sources["extra_skill_roots"] = bucket
            changed = True
        excl_before = list(sources.get("excluded_skill_roots", []))
        excl_after = [x for x in excl_before if not (target_key and _path_key(x) == target_key)]
        if len(excl_after) != len(excl_before):
            sources["excluded_skill_roots"] = excl_after
            changed = True
    elif args.action == "remove-root":
        if not args.path or not str(args.path).strip():
            raise RuntimeError("--path is required")
        target = Path(args.path).expanduser().resolve(strict=False).as_posix()
        target_key = _path_key(target)
        for key in ("repo_roots", "tool_roots"):
            before = list(sources.get(key, []))
            after = [x for x in before if not (target_key and _path_key(x) == target_key)]
            if len(after) != len(before):
                sources[key] = after
                changed = True
        removed_skill_root = False
        for sk_key in ("extra_skill_roots", "active_skill_roots"):
            before_sk = list(sources.get(sk_key, []))
            after_sk = [
                x for x in before_sk
                if not (isinstance(x, dict) and target_key and _path_key(x.get("path")) == target_key)
            ]
            if len(after_sk) != len(before_sk):
                sources[sk_key] = after_sk
                changed = True
                removed_skill_root = True
        if target_key and (removed_skill_root or _is_standard_harness_skill_root(Path(target))):
            excl = list(sources.get("excluded_skill_roots", []))
            if not any(_path_key(x) == target_key for x in excl):
                excl.append(target)
                sources["excluded_skill_roots"] = excl
                changed = True

    if changed:
        conception["updated_at"] = utc_now()
        atomic_json(self_home / "conception.json", conception)
        refresh = compile_graph(self_home, estate_root)
    else:
        refresh = None
    print(json.dumps({"schema": "nova-self-boundary/v1", "changed": changed, "refresh": refresh}, indent=2, ensure_ascii=False))
    return 0


def cmd_audit(args: argparse.Namespace, self_home: Path, estate_root: Path | None) -> int:
    conn = open_db(self_home, estate_root)
    try:
        meta = dict(conn.execute("SELECT key, value FROM meta").fetchall())
        broken: list[dict[str, str]] = []
        total_checked = 0
        skill_nodes: dict[str, str] = {}
        for row in conn.execute("SELECT id, kind, presence, location FROM nodes"):
            if row["kind"] == "skill":
                skill_nodes[row["id"]] = row["location"] or ""
            loc = row["location"]
            if not loc or row["presence"] == "parked":
                continue
            total_checked += 1
            if loc.startswith("zip://"):
                zfile = loc[6:].split("!", 1)[0]
                exists = Path(zfile).is_file()
            else:
                exists = Path(loc).exists()
            if not exists:
                broken.append({"id": row["id"], "kind": row["kind"], "presence": row["presence"], "missing_path": loc})

        conception = read_json_optional(self_home / "conception.json") or {}
        sources = conception.get("sources", {}) if isinstance(conception.get("sources"), dict) else {}
        active_roots = [r for r in sources.get("active_skill_roots", []) if isinstance(r, dict) and r.get("path")]
        extra_roots = [r for r in sources.get("extra_skill_roots", []) if isinstance(r, dict) and r.get("path")]
        configured_roots = active_roots + extra_roots
        configured_keys = {_path_key(r["path"]) for r in configured_roots}
        excluded_keys = {
            _path_key(p)
            for p in sources.get("excluded_skill_roots", [])
            if isinstance(p, str) and p.strip()
        }

        unmapped_skill_roots: list[dict[str, Any]] = []
        for label, std_path in _standard_harness_skill_candidates():
            if not std_path.is_dir():
                continue
            sk = _path_key(std_path)
            if sk in configured_keys or sk in excluded_keys:
                continue
            skill_files = _iter_root_skill_files({"path": std_path.as_posix()})
            if skill_files:
                unmapped_skill_roots.append({
                    "label": label,
                    "path": std_path.as_posix(),
                    "skill_count": len(skill_files),
                })

        unindexed_skill_roots: list[dict[str, Any]] = []
        bundled = detect_plugin_skills_root()
        for rspec, is_extra in [(r, False) for r in active_roots] + [(r, True) for r in extra_roots]:
            rpres = str(rspec.get("presence", "active"))
            if rpres == "parked":
                continue
            rpath = Path(str(rspec["path"])).expanduser()
            rlabel = str(rspec.get("label", rpath.name))
            if not rpath.is_dir():
                continue
            if not is_extra and rpres == "active" and rlabel != "nova-bundled-skills" and _is_shadowed_nova_sibling(rpath, bundled):
                continue
            skill_files = _iter_root_skill_files(rspec)
            if not skill_files:
                continue
            root_key = _path_key(rpath)
            indexed_from_root = 0
            missing_ids: list[str] = []
            for skill_md in skill_files:
                sname, _ = parse_skill_frontmatter(skill_md)
                nid = _skill_node_id(skill_md, sname)
                loc = skill_nodes.get(nid)
                if loc is None:
                    missing_ids.append(nid)
                elif loc and not loc.startswith("zip://") and root_key:
                    loc_key = _path_key(loc)
                    root_prefix = root_key.rstrip("/\\") + os.sep
                    if loc_key.startswith(root_prefix):
                        indexed_from_root += 1
            if missing_ids and indexed_from_root == 0:
                unindexed_skill_roots.append({
                    "label": str(rspec.get("label", rpath.name)),
                    "path": rpath.as_posix(),
                    "missing_skill_count": len(missing_ids),
                    "sample_missing": missing_ids[:5],
                })

        healthy = (
            len(broken) == 0
            and len(unmapped_skill_roots) == 0
            and len(unindexed_skill_roots) == 0
            and int(meta.get("node_count", 0)) > 0
        )
        payload: dict[str, Any] = {
            "schema": "nova-self-audit/v1",
            "healthy": healthy,
            "self_home": self_home.as_posix(),
            "refreshed_at": meta.get("refreshed_at", ""),
            "node_count": int(meta.get("node_count", 0)),
            "edge_count": int(meta.get("edge_count", 0)),
            "paths_checked": total_checked,
            "broken_pointers": broken,
            "unmapped_skill_roots": unmapped_skill_roots,
            "unindexed_skill_roots": unindexed_skill_roots,
        }
        if unmapped_skill_roots or unindexed_skill_roots:
            payload["remediation"] = (
                "Run 'self refresh' to index discovered harness skill roots, "
                "or 'self boundary remove-root --path <path>' to exclude a root intentionally."
            )
    finally:
        conn.close()
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0 if payload["healthy"] else 2


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Nova Self — portable fractal design-pronoun graph & proprioceptive CLI")
    p.add_argument("--home", help="Override NOVA_SELF_HOME")
    p.add_argument("--estate-root", help="Override NOVA_DATA_ROOT")
    sub = p.add_subparsers(dest="command", required=True)

    sp = sub.add_parser("init", help="Bootstrap conception.json if absent and compile Self graph")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("refresh", help="Recompile Self graph incrementally while preserving authored wiring")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("atlas", help="Zoom 0: organism silhouette")
    sp.add_argument("--json", action="store_true")

    for alias in ("find", "good-for"):
        sp = sub.add_parser(alias, help="Millisecond capability/system/environment lookup")
        sp.add_argument("query")
        sp.add_argument("--territory", choices=TERRITORIES)
        sp.add_argument("--kind")
        sp.add_argument("--presence", choices=PRESENCE_STATES)
        sp.add_argument("--limit", type=int, default=12)
        sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("inspect", help="Zoom 1->2: node header + edges")
    sp.add_argument("node_id")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("trace", help="Zoom 2->3: directed flow / dependency trace")
    sp.add_argument("node_id")
    sp.add_argument("--depth", type=int, default=2)
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("subsystem", help="Zoom 1: inspect one subsystem organ")
    sp.add_argument("name")
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("record", help="De rigueur authored node upsert into wiring.json + SQLite")
    sp.add_argument("--id", required=True)
    sp.add_argument("--name", required=True)
    sp.add_argument("--kind", required=True)
    sp.add_argument("--territory", choices=TERRITORIES, required=True)
    sp.add_argument("--presence", choices=PRESENCE_STATES, default="active")
    sp.add_argument("--subsystem", default="subsystem:services")
    sp.add_argument("--summary", required=True)
    sp.add_argument("--location", default="")
    sp.add_argument("--calls", default="")
    sp.add_argument("--tags", default="")
    sp.add_argument("--note", default="")

    sp = sub.add_parser("link", help="De rigueur directed edge upsert into wiring.json + SQLite")
    sp.add_argument("--src", required=True)
    sp.add_argument("--rel", required=True)
    sp.add_argument("--dst", required=True)
    sp.add_argument("--note", default="")

    sp = sub.add_parser("unlink", help="Remove an authored edge from wiring.json + SQLite")
    sp.add_argument("--src", required=True)
    sp.add_argument("--rel", required=True)
    sp.add_argument("--dst", required=True)

    sp = sub.add_parser("boundary", help="Inspect or expand Self's revisable boundary")
    sp.add_argument("action", choices=("show", "add-repo-root", "add-skill-root", "add-tool-root", "remove-root"))
    sp.add_argument("--path")
    sp.add_argument("--label")
    sp.add_argument("--presence", choices=PRESENCE_STATES, default="available")

    sub.add_parser("audit", help="Verify pointers and graph health")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    estate_root = resolve_estate_root(args.estate_root, Path(args.home).expanduser() if args.home else None)
    self_home = resolve_self_home(args.home, estate_root)
    if estate_root is None:
        estate_root = resolve_estate_root(None, self_home)

    if args.command in ("init", "refresh"):
        receipt = compile_graph(self_home, estate_root)
        print(json.dumps(receipt, indent=2, ensure_ascii=False))
        return 0
    if args.command == "atlas":
        return cmd_atlas(args, self_home, estate_root)
    if args.command in ("find", "good-for"):
        return cmd_find(args, self_home, estate_root)
    if args.command == "inspect":
        return cmd_inspect(args, self_home, estate_root)
    if args.command == "trace":
        return cmd_trace(args, self_home, estate_root)
    if args.command == "subsystem":
        return cmd_subsystem(args, self_home, estate_root)
    if args.command == "record":
        return cmd_record(args, self_home, estate_root)
    if args.command == "link":
        return cmd_link(args, self_home, estate_root)
    if args.command == "unlink":
        return cmd_unlink(args, self_home, estate_root)
    if args.command == "boundary":
        return cmd_boundary(args, self_home, estate_root)
    if args.command == "audit":
        return cmd_audit(args, self_home, estate_root)
    return 1


if __name__ == "__main__":
    # Keep redirected JSON and wake events readable on legacy Windows code pages.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
