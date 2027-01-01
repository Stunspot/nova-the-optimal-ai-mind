#!/usr/bin/env python3
"""Cross-platform Zero-Form Observatory Workshop Stage for Nova v7.1.1.

Serves a lightweight local HTTP + SSE companion stage (127.0.0.1 ephemeral port)
rendering Nova's Grand Staircase Observatory Workshop Living Overture, privacy-
scrubbed Workshop & Rig Nameplate, Upgrade Preservation Seal, and durable
`file://` Prompt Library launcher.

Chat (or terminal) owns 100% of onboarding negotiation, hardware Memory Rig
co-design, and consent via `nova_estate.py configure --answers`. This stage has
ZERO forms and updates live via passive 500 ms `stat()` mtime polling on
`estate/wake-state.json` and `estate/memory-rig.json`.

Modes:
  - Live wake:   python -B wake_stage.py [--root <estate_root>] [--detached] [--receipt-file <path>]
  - Replay log:  python -B wake_stage.py --events-file <wake-events.ndjson>
  - Demo show:   python -B wake_stage.py --demo
"""

from __future__ import annotations

import argparse
import hmac
import importlib.util
import json
import mimetypes
import os
import platform
import queue
import re
import secrets
import stat
import subprocess
import sys
import tempfile
import threading
import time
import urllib.parse
import webbrowser
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import Any

SCRIPT_DIR = Path(__file__).resolve().parent
ASSETS_DIR = SCRIPT_DIR.parent / "assets" / "wake-stage"
STARTER_PL_DIR = SCRIPT_DIR.parent / "assets" / "starter-wiki" / "Attachments" / "Prompt Library"
ESTATE_PY = SCRIPT_DIR / "nova_estate.py"
LAUNCH_DETACHED_PY = SCRIPT_DIR / "launch_detached.py"

REPARSE_ATTRIBUTE = 0x400

GEAR_DISPLAY_NAMES = {
    "instant": "Instant Local",
    "ollama": "Private Local Semantic",
    "byo_api": "Cloud-Assisted Semantic",
}
FLAVOR_DISPLAY_NAMES = {
    "greenfield": "First Wake",
    "brownfield": "Brownfield Coexistence",
    "legacy_upgrade": "Legacy Reunion Upgrade",
    "edition_upgrade": "Free -> Emergent Graduation",
    "host_join": "Multi-Host Join",
    "point_refresh": "Point Refresh",
    "fresh_birth": "First Wake",
    "upgrade_or_refresh": "Upgrade Wake",
}
STATUS_DISPLAY_SUFFIX = {
    "active": "Active",
    "pending_install": "Pending Local Install",
    "pending_resync": "Sync Pending",
    "fallback_instant_local": "Instant Local Fallback",
}
USER_PATH_SCRUB_RE = re.compile(
    r"(?:[A-Za-z]:[/\\]+Users[/\\]+[^/\\\"\'\s,;)\]]+|[/\\]+Users[/\\]+[^/\\\"\'\s,;)\]]+|[/\\]+home[/\\]+[^/\\\"\'\s,;)\]]+)",
    re.I,
)
PATH_USER_SCRUB_POSIX_RE = re.compile(r"(?:[A-Za-z]:/Users/[^/]+|/Users/[^/]+|/home/[^/]+)", re.I)


def _is_emergent_edition() -> bool:
    return (SCRIPT_DIR.parents[1] / "lucerna" / "scripts" / "teacher.py").is_file()


def _edition_meta() -> tuple[str, int]:
    return ("Nova Emergent", 118) if _is_emergent_edition() else ("Nova Free", 68)


def _home_prefix_candidates() -> list[Path]:
    out: list[Path] = []
    seen: set[str] = set()
    raws: list[Path] = []
    try:
        raws.append(Path.home().expanduser())
    except OSError:
        pass
    for env_key in ("USERPROFILE", "HOME"):
        val = os.environ.get(env_key, "").strip()
        if val:
            raws.append(Path(val).expanduser())
    for p in raws:
        key = str(p).casefold() if os.name == "nt" else str(p)
        if key and key not in seen:
            seen.add(key)
            out.append(p)
    return out


def _mask_home_path(raw: str | Path | None) -> str:
    """Scrub OS usernames & home directory prefixes for screenshot-safe Nameplate display."""
    if raw is None:
        return ""
    text = str(raw).strip()
    if not text or text.startswith("("):
        return text
    norm = text.replace("\\", "/")
    for hp in _home_prefix_candidates():
        try:
            home_posix = hp.as_posix().rstrip("/")
        except OSError:
            continue
        if not home_posix or home_posix == "/":
            continue
        if os.name == "nt":
            if norm.casefold() == home_posix.casefold():
                return "~"
            if norm.casefold().startswith((home_posix + "/").casefold()):
                return "~/" + norm[len(home_posix) + 1 :]
        else:
            if norm == home_posix:
                return "~"
            if norm.startswith(home_posix + "/"):
                return "~/" + norm[len(home_posix) + 1 :]
    return PATH_USER_SCRUB_POSIX_RE.sub("~", norm)


def _scrub_text(text: str) -> str:
    """Scrub OS home prefixes and /Users/<name> or /home/<name> segments from arbitrary SSE/HTTP strings."""
    if not text:
        return text
    out = text
    re_flags = re.I if os.name == "nt" else 0
    for hp in _home_prefix_candidates():
        variants: list[str] = []
        try:
            hp_posix = hp.as_posix().rstrip("/")
            if hp_posix and hp_posix != "/":
                variants.append(hp_posix)
            hp_native = str(hp).rstrip("\\/")
            if hp_native and hp_native not in variants and hp_native not in ("/", "\\"):
                variants.append(hp_native)
                hp_esc = hp_native.replace("\\", "\\\\")
                if hp_esc not in variants:
                    variants.append(hp_esc)
            try:
                hp_uri = hp.resolve(strict=False).as_uri().rstrip("/")
                if hp_uri and hp_uri not in variants:
                    variants.append(hp_uri)
            except (OSError, ValueError):
                pass
        except OSError:
            continue
        for variant in sorted(variants, key=len, reverse=True):
            out = re.sub(re.escape(variant), lambda _m: "~", out, flags=re_flags)
    # Handle single-line standalone path strings (including usernames containing spaces)
    if "\n" not in out and "\r" not in out and not out.startswith(("http://", "https://")):
        if re.match(r"^(?:[A-Za-z]:[/\\]|/)", out):
            out = _mask_home_path(out)
    out = USER_PATH_SCRUB_RE.sub("~", out)
    return out


def _scrub_obj(val: Any) -> Any:
    """Recursively scrub home paths & OS usernames from JSON-serializable payloads."""
    if isinstance(val, str):
        return _scrub_text(val)
    if isinstance(val, dict):
        return {k: _scrub_obj(v) for k, v in val.items()}
    if isinstance(val, list):
        return [_scrub_obj(v) for v in val]
    if isinstance(val, tuple):
        return [_scrub_obj(v) for v in val]
    return val


def _read_json_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        val = json.loads(path.read_text(encoding="utf-8"))
        return val if isinstance(val, dict) else None
    except (OSError, ValueError):
        return None


def _atomic_write_json(path: Path, payload: dict[str, Any], *, mode: int | None = None) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = (json.dumps(payload, indent=2, ensure_ascii=False) + "\n").encode("utf-8")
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
        os.replace(tmp_path, path)
    except BaseException:
        tmp_path.unlink(missing_ok=True)
        raise


def _stat_sig(path: Path | None) -> tuple[int, int]:
    if path is None:
        return (0, 0)
    try:
        st = path.stat()
        return (int(st.st_mtime_ns), int(st.st_size))
    except OSError:
        return (0, 0)


def _is_link_or_reparse(path: Path) -> bool:
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            return True
        if getattr(st, "st_file_attributes", 0) & REPARSE_ATTRIBUTE:
            return True
        return False
    except OSError:
        return True


def _assert_confined_plain_file(target: Path, container: Path) -> Path:
    c_res = container.resolve()
    t_res = target.resolve()
    t_res.relative_to(c_res)
    cur = target
    while True:
        if _is_link_or_reparse(cur):
            raise ValueError(f"Refusing symlink or reparse edge: {cur}")
        if cur.resolve() == c_res or cur.parent == cur:
            break
        cur = cur.parent
    if not t_res.is_file():
        raise FileNotFoundError(f"Prompt Library index not found: {t_res}")
    return t_res


def _detect_browser_skip_reason(args: argparse.Namespace) -> str | None:
    if args.no_browser:
        return "no_browser_flag"
    host_env = str(getattr(args, "host_env", "") or "").strip().lower()
    env = os.environ
    if host_env == "antigravity" or any(k.startswith(("ANTIGRAVITY_", "AGY_")) for k in env):
        return "antigravity_no_hijack"
    if env.get("SSH_CONNECTION") or env.get("SSH_TTY") or env.get("SSH_CLIENT"):
        return "ssh_session"
    if env.get("REMOTE_CONTAINERS") or env.get("CODESPACES"):
        return "devcontainer"
    if platform.system() == "Linux":
        pv = Path("/proc/version")
        if pv.is_file():
            try:
                if "microsoft" in pv.read_text(encoding="utf-8", errors="replace").lower():
                    return "wsl2"
            except OSError:
                pass
        if not (env.get("DISPLAY") or env.get("WAYLAND_DISPLAY")):
            return "headless_linux"
    return None


def _build_nameplate(
    *,
    edition: str,
    prompt_count: int,
    wake_state: dict[str, Any] | None,
    memory_rig: dict[str, Any] | None,
    demo: bool = False,
) -> dict[str, Any]:
    ws = wake_state if isinstance(wake_state, dict) else {}
    mr = memory_rig if isinstance(memory_rig, dict) else {}
    dossier = ws.get("arrival_dossier") if isinstance(ws.get("arrival_dossier"), dict) else {}
    pres = dossier.get("preservation_preview") if isinstance(dossier.get("preservation_preview"), dict) else {}
    ws_rig_sum = ws.get("memory_rig_summary") if isinstance(ws.get("memory_rig_summary"), dict) else {}

    eff_edition = str(ws.get("edition") or edition)
    flavor = str(dossier.get("arrival_flavor") or ws.get("mode") or "greenfield")
    flavor_label = FLAVOR_DISPLAY_NAMES.get(flavor, "First Wake")

    active_gear = str(mr.get("active_gear") or mr.get("active_rig") or ws_rig_sum.get("active_gear") or ws.get("novarag_rig") or "instant").strip().lower()
    if active_gear == "gear2":
        active_gear = "instant"
    desired_gear = str(mr.get("desired_gear") or mr.get("desired_rig") or ws_rig_sum.get("desired_gear") or active_gear).strip().lower()
    if desired_gear == "gear2":
        desired_gear = "instant"
    rig_status = str(mr.get("status") or ws_rig_sum.get("status") or "active").strip().lower()
    active_name = GEAR_DISPLAY_NAMES.get(active_gear, "Instant Local")
    desired_name = GEAR_DISPLAY_NAMES.get(desired_gear, active_name)
    status_label = STATUS_DISPLAY_SUFFIX.get(rig_status, "Active")
    if rig_status == "pending_install" and desired_gear != active_gear:
        rig_pill_text = f"{active_name} ({desired_name} pending install)"
    elif rig_status == "fallback_instant_local":
        rig_pill_text = f"{active_name} (Fallback active)"
    else:
        rig_pill_text = f"{active_name} · {status_label}"

    masked_path = "(Demo Workshop)" if demo else _mask_home_path(ws.get("our_wiki_dir") or ws.get("root") or "~/Our Wiki")
    show_seal = flavor in ("legacy_upgrade", "edition_upgrade", "point_refresh", "host_join", "upgrade_or_refresh")
    rollback_masked = _mask_home_path(ws.get("snapshot_dir") or dossier.get("rollback_dir")) if (ws.get("snapshot_dir") or dossier.get("rollback_dir")) else None

    return {
        "edition": eff_edition,
        "version": str(ws.get("product_version") or "7.1.1"),
        "arrival_flavor": flavor,
        "flavor_label": flavor_label,
        "active_harness": str(dossier.get("active_harness") or "local"),
        "masked_wiki_path": masked_path,
        "healthy": ws.get("healthy"),
        "prompt_archive_count": ws.get("prompt_archive_count") if ws.get("prompt_archive_count") is not None else prompt_count,
        "self_nodes": ws.get("self_nodes"),
        "self_edges": ws.get("self_edges"),
        "memory_rig": {
            "active_gear": active_gear,
            "desired_gear": desired_gear,
            "display_name": active_name,
            "desired_display_name": desired_name,
            "status": rig_status,
            "pill_text": rig_pill_text,
            "provider": str(mr.get("provider") or ws_rig_sum.get("provider") or active_gear),
            "model": str(mr.get("model") or ws_rig_sum.get("model") or "fts5-relational"),
            "last_verified_at": mr.get("last_verified_at"),
        },
        "preservation_seal": {
            "visible": show_seal,
            "worldline_episodes": int(pres.get("worldline_episodes") or 0),
            "edited_wiki_notes": int(pres.get("edited_wiki_notes") or 0),
            "prompt_archive_entries": int(pres.get("prompt_archive_entries") or ws.get("prompt_archive_count") or prompt_count),
            "rollback_saved": bool(rollback_masked),
            "rollback_path": rollback_masked,
        },
        "what_i_checked": str(
            dossier.get("what_i_checked")
            or "Passive read-only check of OS/RAM/GPU, estate free disk, Python runtime, loopback Ollama (127.0.0.1:11434), and boolean env-var presence only—zero outbound network calls, zero secret reads, zero personal-folder scans."
        ),
        "handoff_summary": str(ws.get("handoff_summary") or ""),
        "updated_at": str(ws.get("updated_at") or mr.get("updated_at") or ws.get("wake_completed_at") or ""),
    }


def _demo_events() -> list[dict[str, Any]]:
    edition, prompt_count = _edition_meta()
    return [
        {
            "schema": "nova-wake-event/v1",
            "phase": "waking",
            "beat": "hello",
            "progress": 0.12,
            "caption": f"Mmm… big stretch. Coming down the stairs—let's turn the lights on for {edition} v7.1.1.",
            "metrics": {"edition": edition, "version": "7.1.1", "mode": "fresh_birth", "arrival_flavor": "greenfield"},
        },
        {
            "schema": "nova-wake-event/v1",
            "phase": "incorporating",
            "beat": "curious",
            "progress": 0.34,
            "caption": f"Warming up the library alcove—setting out your wiki, craft defaults, and {prompt_count} real tools.",
            "metrics": {},
        },
        {
            "schema": "nova-wake-event/v1",
            "phase": "stretching",
            "beat": "zoom",
            "progress": 0.56,
            "caption": "Checking out the drafting bench—getting my bearings on your tools, skills, and clean boundaries.",
            "metrics": {},
        },
        {
            "schema": "nova-wake-event/v1",
            "phase": "indexing",
            "beat": "focus",
            "progress": 0.76,
            "caption": f"Shelves are lit—{prompt_count} working tools racked and ready (zero filler), search and Instant Local memory awake.",
            "metrics": {"self_nodes": 142, "self_edges": 188},
        },
        {
            "schema": "nova-wake-event/v1",
            "phase": "verifying",
            "beat": "review",
            "progress": 0.90,
            "caption": "Quick walk-around under the observatory arch—verifying every wire before I hand you the keys.",
            "metrics": {},
        },
        {
            "schema": "nova-wake-event/v1",
            "phase": "ready",
            "beat": "celebrate",
            "progress": 1.0,
            "caption": f"Lights are on, shelves are stocked, and I didn't break a stick of your furniture. {edition} v7.1.1 is yours.",
            "metrics": {"healthy": True, "open_question_count": 0},
        },
    ]


def _demo_receipt() -> dict[str, Any]:
    edition, prompt_count = _edition_meta()
    ws = {
        "schema": "nova-wake-state/v2",
        "edition": edition,
        "product_version": "7.1.1",
        "mode": "fresh_birth",
        "healthy": True,
        "root": "(Demo Workshop)",
        "our_wiki_dir": "(Demo Our Wiki)",
        "self_nodes": 142,
        "self_edges": 188,
        "prompt_archive_count": prompt_count,
        "novarag_rig": "instant",
        "open_questions": [],
        "pending_automation_intents": [],
    }
    return {
        "demo_mode": True,
        "wake_state": ws,
        "nameplate": _build_nameplate(edition=edition, prompt_count=prompt_count, wake_state=ws, memory_rig=None, demo=True),
        "knowledge_init": {"indexed_docs": prompt_count + 18},
        "trance_init": {"ok": True},
    }


def _scrub_receipt_for_sse(receipt: dict[str, Any], *, edition: str, prompt_count: int, estate_root: Path | None, demo: bool) -> dict[str, Any]:
    """Build screenshot-safe SSE complete payload containing strictly scrubbed UI fields only."""
    raw_ws = receipt.get("wake_state") if isinstance(receipt.get("wake_state"), dict) else {}
    ws: dict[str, Any] = _scrub_obj(dict(raw_ws)) if not demo else dict(raw_ws)
    if not demo:
        for pk in ("root", "our_wiki_dir", "prompt_library_html", "snapshot_dir"):
            if raw_ws.get(pk):
                ws[pk] = _mask_home_path(raw_ws[pk])
        if isinstance(raw_ws.get("arrival_dossier"), dict):
            dos = _scrub_obj(dict(raw_ws["arrival_dossier"]))
            if raw_ws["arrival_dossier"].get("rollback_dir"):
                dos["rollback_dir"] = _mask_home_path(raw_ws["arrival_dossier"]["rollback_dir"])
            ws["arrival_dossier"] = dos
    mr = _read_json_optional(estate_root / "estate" / "memory-rig.json") if (estate_root and not demo) else None
    kn_raw = receipt.get("knowledge_init") if isinstance(receipt.get("knowledge_init"), dict) else {}
    kn_summary: dict[str, Any] = {}
    for k in ("indexed_docs", "total_docs", "documents"):
        if k in kn_raw:
            kn_summary[k] = kn_raw[k]
    tr_raw = receipt.get("trance_init") if isinstance(receipt.get("trance_init"), dict) else {}
    tr_summary: dict[str, Any] = {"ok": bool(tr_raw.get("ok"))} if tr_raw else {}
    nameplate = _build_nameplate(
        edition=edition,
        prompt_count=prompt_count,
        wake_state=ws,
        memory_rig=mr,
        demo=demo,
    )
    return {
        "demo_mode": bool(demo or receipt.get("demo_mode")),
        "wake_state": ws,
        "nameplate": _scrub_obj(nameplate) if not demo else nameplate,
        "knowledge_init": kn_summary,
        "trance_init": tr_summary,
    }


class WakeHub:
    def __init__(self, args: argparse.Namespace, *, browser_skip_reason: str | None = None) -> None:
        self.args = args
        self.browser_skip_reason = browser_skip_reason
        self.csrf_token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.history: list[tuple[str, dict[str, Any]]] = []
        self.subscribers: list[queue.Queue[tuple[str, dict[str, Any]]]] = []
        self.final_receipt: dict[str, Any] | None = None
        self.done_event = threading.Event()
        self.worker_started = False
        self.watcher_started = False
        self.resolved_estate_root: Path | None = (
            Path(args.root).expanduser().resolve(strict=False) if args.root else None
        )
        self.edition, self.prompt_count = _edition_meta()

    def _estate_root_path(self) -> Path | None:
        if self.resolved_estate_root is not None:
            return self.resolved_estate_root
        ws = (self.final_receipt or {}).get("wake_state") if isinstance(self.final_receipt, dict) else None
        if isinstance(ws, dict):
            root_str = ws.get("root")
            if isinstance(root_str, str) and root_str.strip() and not root_str.startswith("("):
                return Path(root_str).expanduser().resolve(strict=False)
        return None

    def resolve_prompt_library_dir(self) -> Path | None:
        ws = (self.final_receipt or {}).get("wake_state") if isinstance(self.final_receipt, dict) else None
        if isinstance(ws, dict):
            pl_html = ws.get("prompt_library_html")
            if isinstance(pl_html, str) and pl_html.strip() and not pl_html.startswith("~"):
                p = Path(pl_html).parent
                if p.is_dir():
                    return p.resolve()
        er = self._estate_root_path()
        if er is not None:
            cand = er / "Our Wiki" / "Attachments" / "Prompt Library"
            if cand.is_dir():
                return cand.resolve()
        if self.args.demo and STARTER_PL_DIR.is_dir():
            return STARTER_PL_DIR.resolve()
        return None

    def current_nameplate(self) -> dict[str, Any]:
        if self.args.demo:
            return _demo_receipt()["nameplate"]
        er = self._estate_root_path()
        ws = _read_json_optional(er / "estate" / "wake-state.json") if er else None
        if ws is None and isinstance(self.final_receipt, dict) and isinstance(self.final_receipt.get("wake_state"), dict):
            ws = self.final_receipt["wake_state"]
        mr = _read_json_optional(er / "estate" / "memory-rig.json") if er else None
        return _build_nameplate(
            edition=self.edition,
            prompt_count=self.prompt_count,
            wake_state=ws,
            memory_rig=mr,
            demo=False,
        )

    def publish(self, event_type: str, payload: dict[str, Any]) -> None:
        with self.lock:
            self.history.append((event_type, payload))
            for q in list(self.subscribers):
                q.put((event_type, payload))

    def subscribe(self) -> queue.Queue[tuple[str, dict[str, Any]]]:
        q: queue.Queue[tuple[str, dict[str, Any]]] = queue.Queue()
        with self.lock:
            for item in self.history:
                q.put(item)
            self.subscribers.append(q)
        return q

    def unsubscribe(self, q: queue.Queue[tuple[str, dict[str, Any]]]) -> None:
        with self.lock:
            if q in self.subscribers:
                self.subscribers.remove(q)

    def start_worker_once(self) -> bool:
        with self.lock:
            if self.worker_started:
                return False
            self.worker_started = True
        t = threading.Thread(target=self._run_worker, daemon=True)
        t.start()
        return True

    def start_watcher_once(self, *, initial_sig: tuple[tuple[int, int], tuple[int, int]] | None = None) -> None:
        if self.args.demo or self.args.events_file:
            return
        with self.lock:
            if self.watcher_started:
                return
            self.watcher_started = True
        t = threading.Thread(target=self._watch_estate_files, kwargs={"initial_sig": initial_sig}, daemon=True)
        t.start()

    def _watch_estate_files(
        self,
        *,
        initial_sig: tuple[tuple[int, int], tuple[int, int]] | None = None,
    ) -> None:
        """Passive 500 ms stat() mtime watcher on wake-state.json & memory-rig.json (post-complete only)."""
        poll_s = max(0.1, float(getattr(self.args, "poll_interval", 0.5) or 0.5))
        last_sig: tuple[tuple[int, int], tuple[int, int]] | None = initial_sig
        while not self.done_event.is_set():
            er = self._estate_root_path()
            if er is not None:
                ws_p = er / "estate" / "wake-state.json"
                mr_p = er / "estate" / "memory-rig.json"
                cur_sig = (_stat_sig(ws_p), _stat_sig(mr_p))
                if last_sig is None:
                    last_sig = cur_sig
                elif cur_sig != last_sig:
                    last_sig = cur_sig
                    ws = _read_json_optional(ws_p)
                    mr = _read_json_optional(mr_p)
                    if ws is not None or mr is not None:
                        np_obj = _scrub_obj(
                            _build_nameplate(
                                edition=self.edition,
                                prompt_count=self.prompt_count,
                                wake_state=ws,
                                memory_rig=mr,
                                demo=False,
                            )
                        )
                        self.publish(
                            "state_update",
                            {
                                "schema": "nova-wake-state-update/v1",
                                "nameplate": np_obj,
                                "healthy": np_obj.get("healthy"),
                            },
                        )
            self.done_event.wait(timeout=poll_s)

    def open_prompt_library(self) -> dict[str, Any]:
        if self.args.demo or self.args.events_file:
            return {"ok": True, "mode": "demo_http", "opened": False, "url": "/prompt-library/index.html"}
        er = self._estate_root_path()
        if er is None:
            return {"ok": False, "error": "Estate root not ready yet"}
        pl_dir = er / "Our Wiki" / "Attachments" / "Prompt Library"
        pl_index = pl_dir / "index.html"
        try:
            verified = _assert_confined_plain_file(pl_index, pl_dir)
        except (OSError, ValueError) as exc:
            return {"ok": False, "error": _scrub_text(str(exc))}
        file_url = verified.as_uri()
        masked = _mask_home_path(verified)
        if self.args.no_browser or self.browser_skip_reason is not None:
            return {
                "ok": True,
                "mode": "file_url_only",
                "opened": False,
                "file_url": file_url,
                "path": masked,
                "reason": self.browser_skip_reason or "no_browser_flag",
            }
        proc = subprocess.run(
            [sys.executable, "-B", "-X", "utf8", str(LAUNCH_DETACHED_PY), "--open", str(verified)],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
        )
        ok = proc.returncode == 0
        return {
            "ok": ok,
            "mode": "file_detached",
            "opened": ok,
            "file_url": file_url,
            "path": masked,
            "error": None if ok else (proc.stderr.strip() or proc.stdout.strip() or f"launch_detached rc={proc.returncode}"),
        }

    def _run_worker(self) -> None:
        beat_delay = max(0.0, float(self.args.beat_delay))
        if self.args.demo:
            for ev in _demo_events():
                self.publish("wake", ev)
                time.sleep(beat_delay)
            rec = _demo_receipt()
            self.final_receipt = rec
            self.publish("complete", rec)
            return

        if self.args.events_file:
            ef = Path(self.args.events_file).expanduser().resolve()
            if not ef.is_file():
                self.publish("error_event", {"message": _scrub_text(f"Events file not found: {ef}")})
                return
            for line in ef.read_text(encoding="utf-8-sig").splitlines():
                line = line.strip()
                if not line:
                    continue
                try:
                    ev = json.loads(line)
                    self.publish("wake", _scrub_obj(ev))
                    time.sleep(beat_delay)
                except json.JSONDecodeError:
                    pass
            ws = {
                "schema": "nova-wake-state/v2",
                "edition": self.edition,
                "product_version": "7.1.1",
                "healthy": True,
                "prompt_archive_count": self.prompt_count,
            }
            rec = {
                "demo_mode": True,
                "wake_state": ws,
                "nameplate": _build_nameplate(edition=self.edition, prompt_count=self.prompt_count, wake_state=ws, memory_rig=None, demo=True),
            }
            self.final_receipt = rec
            self.publish("complete", rec)
            return

        # Live wake execution via nova_estate.py wake --stream-events
        cmd = [sys.executable, "-B", "-X", "utf8", str(ESTATE_PY), "wake", "--stream-events"]
        if self.args.root:
            cmd.extend(["--root", self.args.root])
        if self.args.user:
            cmd.extend(["--user", self.args.user])
        if self.args.apply_user_environment:
            cmd.append("--apply-user-environment")

        proc = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
            encoding="utf-8",
            errors="replace",
            bufsize=1,
        )
        assert proc.stderr is not None and proc.stdout is not None
        stdout_chunks: list[str] = []
        non_event_stderr: list[str] = []

        def read_stdout() -> None:
            stdout_chunks.append(proc.stdout.read())  # type: ignore[union-attr]

        out_t = threading.Thread(target=read_stdout, daemon=True)
        out_t.start()

        last_emit = 0.0
        for raw_line in proc.stderr:
            line = raw_line.strip()
            if not line:
                continue
            try:
                ev = json.loads(line)
            except json.JSONDecodeError:
                non_event_stderr.append(line)
                continue
            if isinstance(ev, dict) and ev.get("schema") == "nova-wake-event/v1":
                gap = beat_delay - (time.monotonic() - last_emit)
                if last_emit and gap > 0:
                    time.sleep(gap)
                self.publish("wake", _scrub_obj(ev))
                last_emit = time.monotonic()
            else:
                non_event_stderr.append(line)

        proc.wait()
        out_t.join(timeout=5)
        raw_out = "".join(stdout_chunks).strip()
        raw_err = "\n".join(non_event_stderr).strip()
        try:
            receipt = json.loads(raw_out) if raw_out else {}
        except json.JSONDecodeError:
            receipt = {"raw_output": raw_out}

        has_wake_state = isinstance(receipt, dict) and isinstance(receipt.get("wake_state"), dict)
        if proc.returncode not in (0, 2) or receipt.get("ok") is False or not has_wake_state:
            err_msg = ""
            if isinstance(receipt, dict):
                err_msg = str(receipt.get("message") or receipt.get("error") or "")
            if not err_msg and raw_err:
                try:
                    err_obj = json.loads(raw_err)
                    err_msg = str(err_obj.get("message") or err_obj.get("error") or raw_err)
                except json.JSONDecodeError:
                    err_msg = raw_err
            if not err_msg:
                err_msg = raw_out or f"wake exited {proc.returncode} without a valid wake_state receipt"
            self.publish("error_event", {"message": _scrub_text(err_msg)[:1200], "exit_code": proc.returncode})
        else:
            ws_raw = receipt["wake_state"]
            if self.resolved_estate_root is None and isinstance(ws_raw.get("root"), str) and ws_raw["root"].strip():
                self.resolved_estate_root = Path(ws_raw["root"]).expanduser().resolve(strict=False)
            self.final_receipt = receipt
            er = self._estate_root_path()
            sse_payload = _scrub_receipt_for_sse(
                receipt,
                edition=self.edition,
                prompt_count=self.prompt_count,
                estate_root=er,
                demo=False,
            )
            initial_sig = (
                (_stat_sig(er / "estate" / "wake-state.json"), _stat_sig(er / "estate" / "memory-rig.json"))
                if er is not None
                else None
            )
            self.publish("complete", sse_payload)
            self.start_watcher_once(initial_sig=initial_sig)


def make_handler(hub: WakeHub, *, bound_port_ref: list[int]) -> type[BaseHTTPRequestHandler]:
    edition, prompt_count = _edition_meta()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt: str, *args: Any) -> None:
            return

        def _send_bytes(self, raw: bytes, content_type: str, status: int = 200) -> None:
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(raw)))
            self.send_header("Cache-Control", "no-store")
            self.send_header("X-Content-Type-Options", "nosniff")
            self.end_headers()
            self.wfile.write(raw)

        def _send_json(self, obj: dict[str, Any], status: int = 200) -> None:
            self._send_bytes(json.dumps(obj, ensure_ascii=False).encode("utf-8"), "application/json", status=status)

        def _check_host(self) -> bool:
            port = bound_port_ref[0]
            host_hdr = str(self.headers.get("Host") or "").strip().lower()
            allowed = {f"127.0.0.1:{port}", f"localhost:{port}"}
            if host_hdr not in allowed:
                self._send_json({"ok": False, "error": "forbidden_host"}, status=HTTPStatus.FORBIDDEN)
                return False
            return True

        def _check_post_security(self) -> bool:
            if not self._check_host():
                return False
            port = bound_port_ref[0]
            origin = str(self.headers.get("Origin") or "").strip().lower()
            if origin and origin not in {f"http://127.0.0.1:{port}", f"http://localhost:{port}"}:
                self._send_json({"ok": False, "error": "forbidden_origin"}, status=HTTPStatus.FORBIDDEN)
                return False
            supplied = str(self.headers.get("X-Nova-CSRF") or "")
            if not supplied or not hmac.compare_digest(supplied, hub.csrf_token):
                self._send_json({"ok": False, "error": "invalid_csrf_token"}, status=HTTPStatus.FORBIDDEN)
                return False
            return True

        def do_GET(self) -> None:
            if not self._check_host():
                return
            parsed = urllib.parse.urlsplit(self.path)
            path = parsed.path

            if path in ("/", "/index.html"):
                html_path = ASSETS_DIR / "index.html"
                self._send_bytes(html_path.read_bytes(), "text/html; charset=utf-8")
                return

            if path == "/api/config":
                cfg = {
                    "edition": edition,
                    "version": "7.1.1",
                    "prompt_count": prompt_count,
                    "demo": bool(hub.args.demo),
                    "autoplay": True,
                    "worker_started": hub.worker_started,
                    "zero_form": True,
                    "csrf_token": hub.csrf_token,
                    "nameplate": _scrub_obj(hub.current_nameplate()),
                }
                self._send_json(cfg)
                return

            if path.startswith("/assets/"):
                name = Path(path[len("/assets/"):]).name
                asset = ASSETS_DIR / name
                if not asset.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                ctype = (
                    "image/webp" if name.endswith(".webp")
                    else "image/png" if name.endswith(".png")
                    else "application/octet-stream"
                )
                self._send_bytes(asset.read_bytes(), ctype)
                return

            if path == "/prompt-library" or path.startswith("/prompt-library/"):
                # Demo-mode convenience viewer; live estates open durable file:// via POST /api/open-library
                if not hub.args.demo and not hub.args.events_file:
                    self._send_json(
                        {"ok": False, "error": "Use POST /api/open-library for the permanent file:// Prompt Library"},
                        status=HTTPStatus.NOT_FOUND,
                    )
                    return
                pl_dir = hub.resolve_prompt_library_dir()
                if pl_dir is None:
                    self.send_error(HTTPStatus.NOT_FOUND, "Prompt Library not available")
                    return
                if path == "/prompt-library":
                    self.send_response(HTTPStatus.FOUND)
                    self.send_header("Location", "/prompt-library/index.html")
                    self.end_headers()
                    return
                rel = urllib.parse.unquote(path[len("/prompt-library/"):]).lstrip("/") or "index.html"
                target = (pl_dir / rel).resolve()
                try:
                    target.relative_to(pl_dir)
                except ValueError:
                    self.send_error(HTTPStatus.FORBIDDEN)
                    return
                if not target.is_file():
                    self.send_error(HTTPStatus.NOT_FOUND)
                    return
                ctype, _ = mimetypes.guess_type(target.name)
                if target.suffix == ".js":
                    ctype = "application/javascript; charset=utf-8"
                elif target.suffix == ".css":
                    ctype = "text/css; charset=utf-8"
                elif target.suffix == ".html":
                    ctype = "text/html; charset=utf-8"
                self._send_bytes(target.read_bytes(), ctype or "application/octet-stream")
                return

            if path == "/health":
                self._send_json({"ok": True})
                return

            if path == "/events":
                hub.start_worker_once()
                self.send_response(200)
                self.send_header("Content-Type", "text/event-stream; charset=utf-8")
                self.send_header("Cache-Control", "no-cache")
                self.send_header("Connection", "keep-alive")
                self.end_headers()
                q = hub.subscribe()
                try:
                    while not hub.done_event.is_set():
                        try:
                            ev_type, payload = q.get(timeout=0.5)
                        except queue.Empty:
                            self.wfile.write(b": ping\n\n")
                            self.wfile.flush()
                            continue
                        chunk = f"event: {ev_type}\ndata: {json.dumps(payload, ensure_ascii=False)}\n\n".encode("utf-8")
                        self.wfile.write(chunk)
                        self.wfile.flush()
                except (BrokenPipeError, ConnectionResetError, OSError):
                    pass
                finally:
                    hub.unsubscribe(q)
                return

            self.send_error(HTTPStatus.NOT_FOUND)

        def do_POST(self) -> None:
            if not self._check_post_security():
                return
            length = int(self.headers.get("Content-Length", "0") or 0)
            if length > 0:
                self.rfile.read(min(length, 65536))
            path = urllib.parse.urlsplit(self.path).path

            if path == "/api/start":
                started = hub.start_worker_once()
                self._send_json({"ok": True, "started": started})
                return

            if path == "/api/open-library":
                res = hub.open_prompt_library()
                self._send_json(res, status=200 if res.get("ok") else 400)
                return

            if path == "/api/done":
                self._send_json({"ok": True})
                hub.done_event.set()
                return

            # Zero-Form HTTP boundary: /api/answers is intentionally absent (404).
            self._send_json({"ok": False, "error": "not_found"}, status=HTTPStatus.NOT_FOUND)

    return Handler


def _load_detached_pid_checker():
    spec = importlib.util.spec_from_file_location("nova_ops_launch_detached", str(LAUNCH_DETACHED_PY))
    if spec is None or spec.loader is None:
        return lambda _pid: True
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return getattr(mod, "_is_pid_alive", lambda _pid: True)


def _spawn_detached_stage(args: argparse.Namespace) -> int:
    if args.receipt_file:
        receipt_path = Path(args.receipt_file).expanduser().resolve(strict=False)
    elif args.root:
        receipt_path = Path(args.root).expanduser().resolve(strict=False) / "derived" / f"wake-stage-receipt-{os.getpid()}.json"
    else:
        receipt_path = Path(tempfile.gettempdir()) / f"nova-wake-stage-receipt-{os.getpid()}-{secrets.token_hex(4)}.json"
    receipt_path.parent.mkdir(parents=True, exist_ok=True)
    receipt_path.unlink(missing_ok=True)

    child_cmd = [
        sys.executable,
        "-B",
        "-u",
        "-X",
        "utf8",
        str(Path(__file__).resolve()),
        "--receipt-file",
        str(receipt_path),
        "--beat-delay",
        str(args.beat_delay),
        "--port",
        str(args.port),
        "--timeout",
        str(args.timeout),
        "--poll-interval",
        str(args.poll_interval),
    ]
    if args.root:
        child_cmd.extend(["--root", args.root])
    if args.user:
        child_cmd.extend(["--user", args.user])
    if args.apply_user_environment:
        child_cmd.append("--apply-user-environment")
    if args.events_file:
        child_cmd.extend(["--events-file", args.events_file])
    if args.demo:
        child_cmd.append("--demo")
    if args.no_browser:
        child_cmd.append("--no-browser")
    if args.host_env:
        child_cmd.extend(["--host-env", args.host_env])

    proc = subprocess.run(
        [sys.executable, "-B", "-X", "utf8", str(LAUNCH_DETACHED_PY), "--cmd", *child_cmd],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
    )
    if proc.returncode != 0:
        print(
            json.dumps({"ok": False, "error": proc.stderr.strip() or proc.stdout.strip() or f"launch_detached rc={proc.returncode}"}),
            flush=True,
        )
        return 1
    try:
        launch_info = json.loads(proc.stdout)
    except ValueError:
        print(json.dumps({"ok": False, "error": f"Invalid launch_detached output: {proc.stdout[:240]}"}), flush=True)
        return 1
    child_pid = int(launch_info.get("pid") or 0)
    is_alive = _load_detached_pid_checker()

    deadline = time.monotonic() + 12.0
    receipt: dict[str, Any] | None = None
    while time.monotonic() < deadline:
        rec = _read_json_optional(receipt_path)
        if rec and rec.get("url") and rec.get("port"):
            receipt = rec
            break
        if child_pid > 0 and not is_alive(child_pid):
            break
        time.sleep(0.08)

    if receipt is None:
        print(
            json.dumps(
                {
                    "ok": False,
                    "error": "Detached wake_stage child exited or timed out before writing startup receipt",
                    "pid": child_pid,
                    "alive": is_alive(child_pid) if child_pid > 0 else False,
                    "receipt_file": str(receipt_path),
                }
            ),
            flush=True,
        )
        return 1

    receipt["detached"] = True
    receipt["spawn_method"] = launch_info.get("spawn_method")
    receipt["receipt_file"] = str(receipt_path)
    print(json.dumps(receipt, ensure_ascii=False), flush=True)
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--root", help="Nova estate root directory")
    ap.add_argument("--user", default="local-user", help="User label for fresh birth")
    ap.add_argument("--apply-user-environment", action="store_true")
    ap.add_argument("--events-file", help="Replay a recorded nova-wake-event/v1 NDJSON file")
    ap.add_argument("--demo", action="store_true", help="Run scripted First-Wake choreography demo")
    ap.add_argument("--autoplay", action="store_true", help="Accepted for backward compatibility (stage always auto-starts)")
    ap.add_argument("--beat-delay", type=float, default=1.25, help="Minimum seconds between animation beats")
    ap.add_argument("--poll-interval", type=float, default=0.5, help="Seconds between passive stat() mtime checks (default: 0.5)")
    ap.add_argument("--port", type=int, default=0, help="Localhost port (0 = ephemeral)")
    ap.add_argument("--no-browser", action="store_true", help="Print URL without opening system browser")
    ap.add_argument("--host-env", default="", help="Optional host hint (e.g., antigravity, ssh, headless)")
    ap.add_argument("--detached", action="store_true", help="Spawn outliving detached server via launch_detached.py")
    ap.add_argument("--receipt-file", help="Write atomic startup receipt JSON (url, port, pid, csrf_token) here")
    ap.add_argument("--timeout", type=int, default=300, help="Auto-shutdown seconds if user does not close stage")
    args = ap.parse_args()

    if args.no_browser and sys.stdout is None and not args.receipt_file:
        return 2  # No way to deliver the only launch URL.

    if not (ASSETS_DIR / "index.html").is_file():
        if sys.stdout is not None:
            print(json.dumps({"ok": False, "error": f"Missing wake-stage assets at {ASSETS_DIR}"}), flush=True)
        return 2

    if args.detached:
        return _spawn_detached_stage(args)

    skip_reason = _detect_browser_skip_reason(args)
    hub = WakeHub(args, browser_skip_reason=skip_reason)
    bound_port_ref = [0]
    server = ThreadingHTTPServer(("127.0.0.1", args.port), make_handler(hub, bound_port_ref=bound_port_ref))
    port = server.server_address[1]
    bound_port_ref[0] = port
    url = f"http://127.0.0.1:{port}/"

    srv_thread = threading.Thread(target=server.serve_forever, daemon=True)
    srv_thread.start()

    # Zero curtain deadlock: start real wake immediately on launch (mtime watcher starts strictly post-complete!)
    hub.start_worker_once()

    browser_opened = False
    if skip_reason is None:
        try:
            webbrowser.open(url)
            browser_opened = True
        except Exception:
            browser_opened = False

    startup_receipt = {
        "schema": "nova-wake-stage/v2",
        "url": url,
        "port": port,
        "pid": os.getpid(),
        "demo": bool(args.demo),
        "autoplay": True,
        "zero_form": True,
        "csrf_token": hub.csrf_token,
        "browser_opened": browser_opened,
        "browser_skip_reason": skip_reason,
    }
    if args.receipt_file:
        _atomic_write_json(Path(args.receipt_file).expanduser().resolve(strict=False), startup_receipt, mode=0o600)

    if sys.stdout is not None:
        print(json.dumps(startup_receipt, ensure_ascii=False), flush=True)

    try:
        hub.done_event.wait(timeout=args.timeout)
    except KeyboardInterrupt:
        pass
    finally:
        hub.done_event.set()
        server.shutdown()
        server.server_close()

    if hub.final_receipt is not None and sys.stdout is not None:
        print(json.dumps(hub.final_receipt, ensure_ascii=False), flush=True)
    return 0


if __name__ == "__main__":
    # Keep redirected JSON and wake events readable on legacy Windows code pages.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
