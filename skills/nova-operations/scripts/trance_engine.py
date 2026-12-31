#!/usr/bin/env python3
"""Nova Trance Engine — portable hippocampal replay, salience dealer, contrastive gate, and consolidation crystals.

Cross-platform (Windows / macOS / Linux), Python 3.10+ stdlib only.
Works interactively on demand on ANY host, and supports zero-token preflight for
optional scheduled automations. Emits structured consolidation-crystal/v1 records
suitable for human review and future weight-distillation (Plato's Key) pipelines.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import stat
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

ENGINE_VERSION = "2.0.0"
STATE_SCHEMA = "nova-trance-state/v1"
CRYSTAL_SCHEMA = "consolidation-crystal/v1"
NEGATIVE_SCHEMA = "nova-trance-negative-evidence/v1"

MAX_OPEN_SEEDS = 8
MAX_WORKING_HYPOTHESES = 4
SEED_COMPOST_DAYS = 21

IMPORTANCE_KEYWORDS = {
    "correction": 2.2,
    "corrected": 2.2,
    "mistake": 2.0,
    "failed": 1.8,
    "blocker": 1.8,
    "decision": 1.9,
    "architecture": 1.7,
    "upgrade": 1.6,
    "boundary": 1.7,
    "preference": 1.6,
    "breakthrough": 2.0,
    "released": 1.6,
    "shipped": 1.5,
}

TOKEN_RE = re.compile(r"[a-z0-9]{4,}")
SEED_HEADING_RE = re.compile(r"^###\s+(S-(\d{4}-\d{2}-\d{2})[a-z0-9-]*)\s*[·:\-–—]?\s*(.*)$")
HYP_HEADING_RE = re.compile(r"^###\s+(H-(\d{4}-\d{2}-\d{2})[a-z0-9-]*)\s*[·:\-–—]?\s*(.*)$")
LIMINAL_HEADING_RE = re.compile(r"^###\s+(L-(\d{4}-\d{2}-\d{2})[a-z0-9-]*)\s*[·:\-–—]?\s*(.*)$")
DATE_TRIGGER_RE = re.compile(r"\b(?:recheck|check due|due|review by)[:\s`]+(\d{4}-\d{2}-\d{2})\b", re.IGNORECASE)


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


def utc_iso(dt: datetime | None = None) -> str:
    return (dt or utc_now()).isoformat().replace("+00:00", "Z")


def parse_iso(raw: str | None) -> datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        try:
            dt = datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
            return dt
        except ValueError:
            return None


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
        os.replace(tmp_path, path)
    except BaseException:
        try:
            tmp_path.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def append_jsonl(path: Path, record: dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    line = json.dumps(record, ensure_ascii=False) + "\n"
    with path.open("a", encoding="utf-8") as handle:
        handle.write(line)
        handle.flush()
        os.fsync(handle.fileno())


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
    raise RuntimeError("No NOVA_DATA_ROOT configured; pass --estate-root")


def trance_home(estate_root: Path) -> Path:
    return estate_root / "memory" / "trance"


def load_state(estate_root: Path) -> tuple[Path, dict[str, Any], bool]:
    tdir = trance_home(estate_root)
    tdir.mkdir(parents=True, exist_ok=True)
    spath = tdir / "state.json"
    existing = read_json_optional(spath)
    if existing is not None:
        existing.setdefault("workflows", {})
        existing.setdefault("trance_count", 0)
        return spath, existing, False
    state = {
        "schema": STATE_SCHEMA,
        "version": ENGINE_VERSION,
        "created_at": utc_iso(),
        "last_trance_at": None,
        "trance_count": 0,
        "schedule_mode": "on-demand",
        "workflows": {},
    }
    atomic_json(spath, state)
    return spath, state, True


def _is_link_or_reparse(path: Path) -> bool:
    if not os.path.lexists(path):
        return False
    try:
        st = os.lstat(path)
    except OSError:
        return True
    if stat.S_ISLNK(st.st_mode):
        return True
    return bool(getattr(st, "st_file_attributes", 0) & 0x400)


def _resolve_active_generation_episodes(cont_dir: Path) -> Path | None:
    """Resolve Continuity v2 active generation episodes.jsonl, confined within continuity-v2."""
    manifest_path = cont_dir / "manifest.json"
    if _is_link_or_reparse(manifest_path):
        return None
    manifest = read_json_optional(manifest_path)
    if not manifest:
        return None
    raw_rel = manifest.get("active_generation_path")
    if not isinstance(raw_rel, str) or not raw_rel.strip():
        return None
    rel = Path(raw_rel.strip())
    if rel.is_absolute() or not rel.parts or any(part in {"", ".", ".."} for part in rel.parts):
        return None
    cont_resolved = cont_dir.resolve(strict=False)
    cur = cont_dir
    for part in rel.parts:
        cur = cur / part
        if _is_link_or_reparse(cur):
            return None
    ep_file = cur / "episodes.jsonl"
    if _is_link_or_reparse(ep_file):
        return None
    try:
        gen_resolved = cur.resolve(strict=True)
        ep_resolved = ep_file.resolve(strict=True)
    except OSError:
        return None
    if not gen_resolved.is_relative_to(cont_resolved) or not ep_resolved.is_relative_to(cont_resolved):
        return None
    return ep_file if ep_file.is_file() else None


def _episode_candidates(cont_dir: Path) -> list[Path]:
    cont_resolved = cont_dir.resolve(strict=False)
    candidates: list[Path] = []
    seen_paths: set[Path] = set()

    def _add(path: Path) -> None:
        if "negative" in path.name.lower() or "audit" in path.name.lower():
            return
        if _is_link_or_reparse(path) or not path.is_file():
            return
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(cont_resolved) or resolved in seen_paths:
            return
        seen_paths.add(resolved)
        candidates.append(path)

    active_ep = _resolve_active_generation_episodes(cont_dir)
    if active_ep is not None:
        _add(active_ep)
    for jpath in sorted(cont_dir.glob("*.jsonl")):
        _add(jpath)
    ep_subdir = cont_dir / "episodes"
    if ep_subdir.is_dir() and not _is_link_or_reparse(ep_subdir):
        for jpath in sorted(ep_subdir.glob("*.jsonl")):
            _add(jpath)
    return candidates


def _parse_candidate_rows(candidates: list[Path]) -> tuple[list[tuple[str, dict[str, Any]]], set[str]]:
    rows: list[tuple[str, dict[str, Any]]] = []
    superseded_ids: set[str] = set()
    for jpath in candidates:
        try:
            lines = jpath.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            s = line.strip()
            if not s.startswith("{"):
                continue
            try:
                rec = json.loads(s)
            except json.JSONDecodeError:
                continue
            if not isinstance(rec, dict):
                continue
            we = rec.get("worldline_event")
            if isinstance(we, dict):
                sup = we.get("supersedes")
                if isinstance(sup, list):
                    for pid in sup:
                        if isinstance(pid, str) and pid.strip():
                            superseded_ids.add(pid.strip())
            rows.append((s, rec))
    return rows, superseded_ids


def _is_eligible_episode(rec: dict[str, Any], eid: str, superseded_ids: set[str], now: datetime) -> bool:
    if rec.get("worldline_policy") is not None:
        return False
    if "worldline_policy" in rec and not isinstance(rec.get("worldline_event"), dict) and rec.get("type") == "permission":
        return False
    if rec.get("no_retention") is True or rec.get("deleted") is True or rec.get("forgotten") is True:
        return False
    if rec.get("content") == "[forgotten]":
        return False
    raw_tags = rec.get("tags") if isinstance(rec.get("tags"), list) else []
    if any(str(t).casefold() == "forgotten" for t in raw_tags):
        return False
    sensitivity = rec.get("sensitivity")
    if sensitivity is not None and str(sensitivity).strip().casefold() != "ordinary":
        return False
    for time_key in ("valid_to", "expires_at"):
        raw_limit = rec.get(time_key)
        if raw_limit:
            limit_dt = parse_iso(str(raw_limit))
            if limit_dt is not None and limit_dt <= now:
                return False
    if eid and eid in superseded_ids:
        return False
    we = rec.get("worldline_event") if isinstance(rec.get("worldline_event"), dict) else None
    if we is not None:
        disp_raw = we.get("disposition")
        disp = str(disp_raw).strip().casefold() if disp_raw is not None else "recorded"
        if disp not in ("recorded", "corrected"):
            return False
    elif rec.get("disposition") is not None:
        disp = str(rec.get("disposition")).strip().casefold()
        if disp not in ("recorded", "corrected"):
            return False
    return True


def load_worldline_episodes(estate_root: Path) -> list[dict[str, Any]]:
    """Read-only harvest of Worldline episodes across Continuity v2 storage layouts."""
    cont_dir = Path(os.environ.get("NOVA_CONTINUITY_HOME") or (estate_root / "memory" / "continuity-v2"))
    if not cont_dir.is_dir() or _is_link_or_reparse(cont_dir):
        return []
    now = utc_now()
    candidates = _episode_candidates(cont_dir)
    parsed_rows, superseded_ids = _parse_candidate_rows(candidates)

    episodes: list[dict[str, Any]] = []
    seen_ids: set[str] = set()
    for raw_line, rec in parsed_rows:
        eid = str(rec.get("event_id") or rec.get("episode_id") or rec.get("id") or "").strip()
        if not _is_eligible_episode(rec, eid, superseded_ids, now):
            continue

        we = rec.get("worldline_event") if isinstance(rec.get("worldline_event"), dict) else {}
        content_txt = str(rec.get("content") or "").strip()
        title = str(we.get("title") or rec.get("title") or rec.get("label") or rec.get("summary") or "").strip()
        if not title and content_txt:
            collapsed = " ".join(content_txt.split())
            title = (collapsed[:179] + "…") if len(collapsed) > 180 else collapsed
        if not title and not eid:
            continue

        key = eid or hashlib.sha256(raw_line.encode("utf-8")).hexdigest()[:12]
        if key in seen_ids:
            continue
        seen_ids.add(key)

        ts_raw = (
            we.get("occurred_at")
            or rec.get("occurred_at")
            or rec.get("happened_at")
            or rec.get("captured_at")
            or rec.get("valid_from")
            or rec.get("recorded_at")
            or rec.get("created_at")
            or rec.get("timestamp")
        )
        summary = str(rec.get("summary") or rec.get("notes") or rec.get("outcome") or "").strip()
        if not summary and content_txt and content_txt != title:
            summary = content_txt

        raw_tags = rec.get("tags") if isinstance(rec.get("tags"), list) else []
        we_topics = [str(t) for t in (we.get("topics") or []) if isinstance(t, str) and t.strip()]
        rec_tags = [str(t) for t in raw_tags if isinstance(t, str) and t.strip()]
        merged_tags: list[str] = []
        for tag in we_topics + rec_tags:
            if tag not in merged_tags and tag != "worldline-event":
                merged_tags.append(tag)
        if not merged_tags and rec_tags:
            merged_tags = rec_tags

        source_ref = rec.get("source_ref") or rec.get("source_pointer") or ""
        if not source_ref and isinstance(we.get("sources"), list) and we["sources"]:
            first_src = we["sources"][0]
            if isinstance(first_src, dict):
                source_ref = first_src.get("locator") or ""
        if not source_ref and isinstance(rec.get("source"), dict):
            source_ref = rec["source"].get("locator") or ""

        episodes.append(
            {
                "id": key,
                "title": title or key,
                "summary": summary,
                "timestamp": ts_raw,
                "dt": parse_iso(str(ts_raw)) if ts_raw else None,
                "tags": merged_tags,
                "source_ref": source_ref,
                "kind": str(we.get("kind") or rec.get("kind") or rec.get("event_type") or rec.get("type") or "episode"),
            }
        )
    return episodes


def score_episode(ep: dict[str, Any], now: datetime) -> float:
    dt = ep.get("dt")
    age_days = max(0.0, (now - dt).total_seconds() / 86400.0) if dt else 3.0
    recency = 1.0 / (1.0 + (age_days / 3.0))
    text = f"{ep.get('title', '')} {ep.get('summary', '')} {' '.join(map(str, ep.get('tags', [])))}".lower()
    importance = 1.0
    for kw, weight in IMPORTANCE_KEYWORDS.items():
        if kw in text:
            importance = max(importance, weight)
    return round(recency * importance, 4)


def parse_reveries_bench(estate_root: Path, now: datetime) -> dict[str, Any]:
    bench_path = estate_root / "Our Wiki" / "Notes" / "Trance and Open Reveries.md"
    if not bench_path.is_file():
        return {
            "present": False,
            "path": bench_path.as_posix(),
            "open_seeds": [],
            "working_hypotheses": [],
            "liminal_tells": [],
            "liminal_count": 0,
            "seeds_due_compost": [],
            "due_checks": [],
        }
    text = bench_path.read_text(encoding="utf-8", errors="replace")
    seeds: list[dict[str, Any]] = []
    hyps: list[dict[str, Any]] = []
    liminals: list[dict[str, Any]] = []
    due_compost: list[dict[str, Any]] = []
    due_checks: list[dict[str, Any]] = []
    in_liminal_section = False

    for line_no, line in enumerate(text.splitlines(), start=1):
        st_ln = line.strip()
        if st_ln.startswith("## "):
            in_liminal_section = "liminal alcove" in st_ln.lower()
            continue
        lm = LIMINAL_HEADING_RE.match(st_ln)
        if lm:
            liminals.append(
                {
                    "id": lm.group(1),
                    "date": lm.group(2),
                    "title": lm.group(3).strip(),
                    "line": line_no,
                    "action_voting_weight": 0,
                }
            )
            continue
        if in_liminal_section and st_ln.startswith("### "):
            liminals.append(
                {
                    "id": f"L-line-{line_no}",
                    "date": "",
                    "title": st_ln[4:].strip(),
                    "line": line_no,
                    "action_voting_weight": 0,
                }
            )
            continue
        sm = SEED_HEADING_RE.match(st_ln)
        if sm:
            sid, dstr, title = sm.group(1), sm.group(2), sm.group(3).strip()
            dt = parse_iso(dstr)
            age_days = int((now - dt).total_seconds() // 86400) if dt else 0
            item = {"id": sid, "date": dstr, "age_days": age_days, "title": title, "line": line_no}
            seeds.append(item)
            if age_days >= SEED_COMPOST_DAYS:
                due_compost.append(item)
            continue
        hm = HYP_HEADING_RE.match(st_ln)
        if hm:
            hyps.append({"id": hm.group(1), "date": hm.group(2), "title": hm.group(3).strip(), "line": line_no})
            continue
        dm = DATE_TRIGGER_RE.search(line)
        if dm:
            due_dt = parse_iso(dm.group(1))
            if due_dt and due_dt <= now:
                due_checks.append({"due_date": dm.group(1), "line": line_no, "excerpt": st_ln[:160]})

    return {
        "present": True,
        "path": bench_path.as_posix(),
        "open_seed_count": len(seeds),
        "max_open_seeds": MAX_OPEN_SEEDS,
        "hypothesis_count": len(hyps),
        "max_hypotheses": MAX_WORKING_HYPOTHESES,
        "liminal_count": len(liminals),
        "open_seeds": seeds,
        "working_hypotheses": hyps,
        "liminal_tells": liminals,
        "seeds_due_compost": due_compost,
        "due_checks": due_checks,
    }


def scan_organs_for_trance(estate_root: Path) -> dict[str, Any]:
    """Fail-open zero-token check of sovereign memory organs for Trance preflight & intra-organ tending."""
    out: dict[str, Any] = {
        "available": False,
        "checked": 0,
        "drifted_organs": [],
        "detached_organs": [],
        "tending_guidance": [
            "Maintain native intra-organ links (2-3 sharp links at intake when genuine peers exist; 0 for N=1 loners).",
            "Park lone N=1 tells in Liminal Alcove at action_voting_weight=0 until independent parallax arrives.",
            "Preserve authored synthesis notes; queue drifted crystals for deliberate re-knitting instead of blind overwrites.",
        ],
    }
    try:
        import sys as _sys

        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in _sys.path:
            _sys.path.insert(0, scripts_dir)
        import novarag_organs as nro  # noqa: WPS433

        fr = nro.check_organs_freshness(estate_root, wall_budget_ms=50.0)
        out["available"] = True
        out["checked"] = int(fr.get("checked") or 0)
        out["drifted_organs"] = list(fr.get("drifted_organs") or [])
        out["detached_organs"] = list(fr.get("detached_organs") or [])
        out["elapsed_ms"] = float(fr.get("elapsed_ms") or 0.0)
    except Exception:
        pass
    return out


def scan_recent_wiki_arrivals(estate_root: Path, since: datetime) -> list[dict[str, Any]]:
    arrivals: list[dict[str, Any]] = []
    for label, folder in (
        ("wiki", estate_root / "Our Wiki" / "Notes"),
        ("lucerna", estate_root / "knowledge" / "lucerna"),
    ):
        if not folder.is_dir():
            continue
        for md in sorted(folder.rglob("*.md")):
            if md.name in ("Trance and Open Reveries.md", "Trance Dormant Archive.md"):
                continue
            try:
                st = md.stat()
            except OSError:
                continue
            mtime = datetime.fromtimestamp(st.st_mtime, tz=timezone.utc)
            if mtime >= since:
                arrivals.append(
                    {
                        "source": label,
                        "path": md.as_posix(),
                        "title": md.stem,
                        "modified_at": utc_iso(mtime),
                    }
                )
    arrivals.sort(key=lambda x: x["modified_at"], reverse=True)
    return arrivals[:15]


def scan_watch_triggers(estate_root: Path, now: datetime) -> dict[str, Any]:
    path = estate_root / "Our Wiki" / "Notes" / "Harness Rationale and Watch Triggers.md"
    if not path.is_file():
        return {"present": False, "path": path.as_posix(), "tripped": [], "total_date_triggers": 0}
    text = path.read_text(encoding="utf-8", errors="replace")
    tripped: list[dict[str, Any]] = []
    total = 0
    for idx, line in enumerate(text.splitlines(), start=1):
        m = DATE_TRIGGER_RE.search(line)
        if m:
            total += 1
            dstr = m.group(1)
            dt = parse_iso(dstr)
            if dt and dt <= now:
                tripped.append({"kind": "date", "due_date": dstr, "line": idx, "excerpt": line.strip()[:180]})
    return {
        "present": True,
        "path": path.as_posix(),
        "live_runtime": {
            "os": f"{platform.system()} {platform.release()}",
            "python": platform.python_version(),
            "date_utc": now.strftime("%Y-%m-%d"),
        },
        "total_date_triggers": total,
        "tripped": tripped,
    }


def cmd_init(args: argparse.Namespace, estate_root: Path) -> int:
    spath, state, created = load_state(estate_root)
    tdir = trance_home(estate_root)
    for fname in ("crystals.jsonl", "negative-evidence.jsonl"):
        p = tdir / fname
        if not p.exists():
            p.write_text("", encoding="utf-8")
    print(
        json.dumps(
            {
                "schema": "nova-trance-init/v1",
                "trance_home": tdir.as_posix(),
                "state_created": created,
                "state_path": spath.as_posix(),
                "schedule_mode": state.get("schedule_mode", "on-demand"),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def cmd_preflight(args: argparse.Namespace, estate_root: Path) -> int:
    """Zero-token deterministic check: returns should_wake=True only when real salience exists."""
    now = utc_now()
    _, state, _ = load_state(estate_root)
    last_dt = parse_iso(state.get("last_trance_at")) or (now - timedelta(days=7))

    episodes = load_worldline_episodes(estate_root)
    new_episodes = [e for e in episodes if e.get("dt") and e["dt"] > last_dt]
    arrivals = scan_recent_wiki_arrivals(estate_root, last_dt)
    bench = parse_reveries_bench(estate_root, now)
    triggers = scan_watch_triggers(estate_root, now)
    organs = scan_organs_for_trance(estate_root)

    reasons: list[str] = []
    if len(new_episodes) >= args.min_episodes:
        reasons.append(f"{len(new_episodes)} new Worldline episode(s) since last Trance")
    if arrivals:
        reasons.append(f"{len(arrivals)} recent Wiki/Lucerna arrival(s)")
    if bench.get("seeds_due_compost"):
        reasons.append(f"{len(bench['seeds_due_compost'])} Seed(s) past compost threshold")
    if bench.get("due_checks"):
        reasons.append(f"{len(bench['due_checks'])} prediction check(s) due")
    if triggers.get("tripped"):
        reasons.append(f"{len(triggers['tripped'])} Watch Trigger(s) due for re-probe")
    if organs.get("drifted_organs"):
        reasons.append(f"{len(organs['drifted_organs'])} drifted memory organ(s): {', '.join(organs['drifted_organs'])}")

    should_wake = len(reasons) > 0
    payload = {
        "schema": "nova-trance-preflight/v1",
        "should_wake": should_wake,
        "reasons": reasons,
        "last_trance_at": state.get("last_trance_at"),
        "new_episode_count": len(new_episodes),
        "recent_arrival_count": len(arrivals),
        "seeds_due_compost": len(bench.get("seeds_due_compost", [])),
        "liminal_tell_count": int(bench.get("liminal_count", 0)),
        "due_prediction_checks": len(bench.get("due_checks", [])),
        "tripped_watch_triggers": len(triggers.get("tripped", [])),
        "drifted_organs": list(organs.get("drifted_organs", [])),
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def cmd_deal(args: argparse.Namespace, estate_root: Path) -> int:
    """Deal a bounded salience hand for Nova's Trance reverie."""
    now = utc_now()
    _, state, _ = load_state(estate_root)
    recent_cutoff = now - timedelta(days=args.days)
    deep_max = now - timedelta(days=args.deep_min_days)
    deep_min = now - timedelta(days=args.deep_max_days)

    episodes = load_worldline_episodes(estate_root)
    recent_eps: list[dict[str, Any]] = []
    deep_pool: list[dict[str, Any]] = []
    for ep in episodes:
        dt = ep.get("dt")
        if dt is None or dt >= recent_cutoff:
            scored = {k: v for k, v in ep.items() if k != "dt"}
            scored["salience"] = score_episode(ep, now)
            recent_eps.append(scored)
        elif deep_min <= dt <= deep_max:
            deep_pool.append(ep)

    recent_eps.sort(key=lambda x: x["salience"], reverse=True)
    top_recent = recent_eps[: args.limit]

    # Active theme tokens for associative deep-memory draw
    active_tokens: set[str] = set()
    for ep in top_recent:
        active_tokens.update(TOKEN_RE.findall(f"{ep['title']} {ep['summary']}".lower()))

    resonant_deep: list[dict[str, Any]] = []
    for ep in deep_pool:
        ep_tokens = set(TOKEN_RE.findall(f"{ep['title']} {ep['summary']}".lower()))
        overlap = sorted(active_tokens & ep_tokens)
        if overlap:
            item = {k: v for k, v in ep.items() if k != "dt"}
            item["resonant_terms"] = overlap[:8]
            item["overlap_score"] = len(overlap)
            resonant_deep.append(item)
    resonant_deep.sort(key=lambda x: x["overlap_score"], reverse=True)

    arrivals = scan_recent_wiki_arrivals(estate_root, now - timedelta(hours=48))
    bench = parse_reveries_bench(estate_root, now)
    triggers = scan_watch_triggers(estate_root, now)
    organs = scan_organs_for_trance(estate_root)

    # Longest-uninspected rotated workflow (if any registered)
    rotated_workflow = None
    wf_map = state.get("workflows", {})
    if isinstance(wf_map, dict) and wf_map:
        wf_sorted = sorted(wf_map.items(), key=lambda kv: str(kv[1].get("last_inspected_at") or ""))
        rotated_workflow = {"id": wf_sorted[0][0], **wf_sorted[0][1]}

    payload = {
        "schema": "nova-trance-hand/v1",
        "dealt_at": utc_iso(now),
        "window_days": args.days,
        "recent_salience_hand": top_recent,
        "deep_resonant_memories": resonant_deep[:2],
        "recent_arrivals_48h": arrivals,
        "reveries_bench": bench,
        "watch_triggers": triggers,
        "organs_status": organs,
        "rotated_workflow": rotated_workflow,
    }
    print(json.dumps(payload, indent=2, ensure_ascii=False))
    return 0


def cmd_evaluate_gate(args: argparse.Namespace, estate_root: Path) -> int:
    """2-case contrastive gate with explicit inconclusive abstention and negative-evidence logging."""
    load_state(estate_root)
    episodes = [e.strip() for e in args.episodes.split(",") if e.strip()]
    issues: list[str] = []
    if len(set(episodes)) < 2:
        issues.append("Requires at least 2 distinct supporting episode/scene IDs")
    if not args.contrary_cue or len(args.contrary_cue.strip()) < 8:
        issues.append("Requires a concrete contrary_cue switching boundary")

    rescue = args.rescue_outcome
    control = args.control_outcome
    if issues:
        verdict = "reject"
    elif rescue == "pass" and control == "pass":
        verdict = "pass"
    elif rescue == "inconclusive" or control == "inconclusive":
        verdict = "inconclusive"
        issues.append("Holdout signal was inconclusive; abstain rather than promote or hard-reject")
    else:
        verdict = "reject"
        if rescue != "pass":
            issues.append(f"Rescue case did not pass ({rescue})")
        if control != "pass":
            issues.append(f"Near-neighbor control regressed ({control})")

    receipt = {
        "schema": "nova-trance-gate/v1",
        "evaluated_at": utc_iso(),
        "candidate_id": args.candidate_id,
        "title": args.title,
        "episodes": sorted(set(episodes)),
        "contrary_cue": args.contrary_cue.strip(),
        "rescue_outcome": rescue,
        "control_outcome": control,
        "verdict": verdict,
        "issues": issues,
        "logged_negative_evidence": False,
    }
    if verdict == "reject":
        append_jsonl(
            trance_home(estate_root) / "negative-evidence.jsonl",
            {
                "schema": NEGATIVE_SCHEMA,
                "recorded_at": receipt["evaluated_at"],
                "candidate_id": args.candidate_id,
                "title": args.title,
                "episodes": receipt["episodes"],
                "contrary_cue": receipt["contrary_cue"],
                "issues": issues,
                "note": args.note or "",
            },
        )
        receipt["logged_negative_evidence"] = True

    print(json.dumps(receipt, indent=2, ensure_ascii=False))
    return 0 if verdict == "pass" else (3 if verdict == "inconclusive" else 2)


def cmd_record_crystal(args: argparse.Namespace, estate_root: Path) -> int:
    """Record a provenance-bound consolidation-crystal/v1 for human review & future Plato's Key weight distillation."""
    load_state(estate_root)
    scenes = [s.strip() for s in args.scenes.split(",") if s.strip()]
    crystal_id = args.id or ("CRY-" + hashlib.sha256(f"{args.title}:{utc_iso()}".encode("utf-8")).hexdigest()[:10])
    crystal = {
        "schema": CRYSTAL_SCHEMA,
        "crystal_id": crystal_id,
        "recorded_at": utc_iso(),
        "title": args.title,
        "mechanism": args.mechanism,
        "braided_scenes": scenes,
        "contrary_cue": args.contrary_cue,
        "observable_expectation": args.expectation,
        "disposition": args.disposition,
        "rescue_example": args.rescue_example or "",
        "control_example": args.control_example or "",
    }
    cpath = trance_home(estate_root) / "crystals.jsonl"
    append_jsonl(cpath, crystal)
    print(json.dumps({"schema": "nova-trance-crystal-receipt/v1", "crystals_file": cpath.as_posix(), "crystal": crystal}, indent=2, ensure_ascii=False))
    return 0


def cmd_check_triggers(args: argparse.Namespace, estate_root: Path) -> int:
    result = scan_watch_triggers(estate_root, utc_now())
    result["schema"] = "nova-trance-triggers/v1"
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0


def cmd_mark_complete(args: argparse.Namespace, estate_root: Path) -> int:
    spath, state, _ = load_state(estate_root)
    now_iso = utc_iso()
    state["last_trance_at"] = now_iso
    state["trance_count"] = int(state.get("trance_count", 0)) + 1
    if args.workflow_id:
        wfs = state.setdefault("workflows", {})
        wf = wfs.setdefault(args.workflow_id, {})
        wf["last_inspected_at"] = now_iso
    atomic_json(spath, state)
    print(json.dumps({"schema": "nova-trance-complete/v1", "last_trance_at": now_iso, "trance_count": state["trance_count"]}, indent=2, ensure_ascii=False))
    return 0


def cmd_schedule_recipe(args: argparse.Namespace, estate_root: Path) -> int:
    estate_cmd = f'python -B -X utf8 "<nova_estate.py>" run --root "{estate_root.as_posix()}" trance --'
    recipes = {
        "generic": (
            f"# 1. Zero-token preflight (run on cron / Task Scheduler / host automation):\n"
            f"{estate_cmd} preflight\n"
            f"# 2. Only if should_wake == true, wake Nova with:\n"
            f"#    'Enter Trance: run nova_estate.py run trance -- deal --json, tend Trance and Open Reveries.md, "
            f"run check-triggers, and call mark-complete.'"
        ),
        "cron": (
            f"# Run daily at 04:45 local time (only wakes agent when preflight reports should_wake=true)\n"
            f"45 4 * * * {estate_cmd} preflight\n"
        ),
        "antigravity": (
            "Create a scheduled sidecar or /automation task that runs `nova_estate.py run trance -- preflight` first; "
            "if `should_wake` is true, run `deal --json`, tend `Our Wiki/Notes/Trance and Open Reveries.md` "
            "(max 8 Open Seeds, max 4 Working Hypotheses, 21-day composting), check Watch Triggers, and run `mark-complete`."
        ),
    }
    print(
        json.dumps(
            {
                "schema": "nova-trance-schedule-recipe/v1",
                "host": args.host,
                "recipe": recipes.get(args.host, recipes["generic"]),
            },
            indent=2,
            ensure_ascii=False,
        )
    )
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(description="Nova Trance Engine — portable hippocampal replay, salience dealer, and consolidation gate")
    p.add_argument("--estate-root", help="Override NOVA_DATA_ROOT")
    sub = p.add_subparsers(dest="command", required=True)

    sub.add_parser("init", help="Initialize Trance state, crystals.jsonl, and negative-evidence.jsonl")

    sp = sub.add_parser("preflight", help="Zero-token deterministic check for whether Trance has real salience to process")
    sp.add_argument("--min-episodes", type=int, default=1)

    sp = sub.add_parser("deal", help="Deal a salience-weighted hand of recent episodes, dormant memories, arrivals, and bench state")
    sp.add_argument("--days", type=int, default=7)
    sp.add_argument("--deep-min-days", type=int, default=21)
    sp.add_argument("--deep-max-days", type=int, default=180)
    sp.add_argument("--limit", type=int, default=8)
    sp.add_argument("--json", action="store_true")

    sp = sub.add_parser("evaluate-gate", help="Score a 2-case contrastive holdout (rescue + near-neighbor control)")
    sp.add_argument("--candidate-id", required=True)
    sp.add_argument("--title", required=True)
    sp.add_argument("--episodes", required=True, help="Comma-separated supporting episode/scene IDs (>= 2)")
    sp.add_argument("--contrary-cue", required=True, help="Explicit switching boundary where this rule does NOT apply")
    sp.add_argument("--rescue-outcome", choices=("pass", "fail", "inconclusive"), required=True)
    sp.add_argument("--control-outcome", choices=("pass", "fail", "inconclusive"), required=True)
    sp.add_argument("--note", default="")

    sp = sub.add_parser("record-crystal", help="Record a consolidation-crystal/v1 entry for human review and future weight distillation")
    sp.add_argument("--id", default="")
    sp.add_argument("--title", required=True)
    sp.add_argument("--mechanism", required=True)
    sp.add_argument("--scenes", required=True, help="Comma-separated braided scene/episode IDs")
    sp.add_argument("--contrary-cue", required=True)
    sp.add_argument("--expectation", required=True)
    sp.add_argument("--disposition", choices=("hypothesis", "graduated", "proposal", "retired"), default="graduated")
    sp.add_argument("--rescue-example", default="")
    sp.add_argument("--control-example", default="")

    sub.add_parser("check-triggers", help="Check Harness Rationale & Watch Triggers against live runtime facts and dates")

    sp = sub.add_parser("mark-complete", help="Advance last_trance_at and optional rotated workflow cursor")
    sp.add_argument("--workflow-id", default="")

    sp = sub.add_parser("schedule-recipe", help="Show optional scheduled Trance recipe for this host")
    sp.add_argument("--host", choices=("generic", "cron", "antigravity"), default="generic")
    return p


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    estate_root = resolve_estate_root(args.estate_root)
    if args.command == "init":
        return cmd_init(args, estate_root)
    if args.command == "preflight":
        return cmd_preflight(args, estate_root)
    if args.command == "deal":
        return cmd_deal(args, estate_root)
    if args.command == "evaluate-gate":
        return cmd_evaluate_gate(args, estate_root)
    if args.command == "record-crystal":
        return cmd_record_crystal(args, estate_root)
    if args.command == "check-triggers":
        return cmd_check_triggers(args, estate_root)
    if args.command == "mark-complete":
        return cmd_mark_complete(args, estate_root)
    if args.command == "schedule-recipe":
        return cmd_schedule_recipe(args, estate_root)
    return 1


if __name__ == "__main__":
    import sys
    # Keep redirected JSON and wake events readable on legacy Windows code pages.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
