#!/usr/bin/env python3
"""Portable Per-Turn Peripheral Whisper Hook for NovaRAG (`novarag_hook.py`).

Cross-platform (Windows / macOS / Linux), Python 3.10+ stdlib only, zero hardcoded
host paths, and ZERO heavy imports before early-exit (`invocationNum >= 1`, banter,
short turns, or clean_room exit immediately with `{}` and exit code 0).

Contracts:
  - Harnesses: `antigravity` (strict PreInvocation `systemMessage.systemMessage`
    protojson with `<USER_REQUEST>` strip), `claude-code`, `codex`, `gemini-cli`,
    and `cli` / `generic-json`.
  - Default audience: `off_prem` (fail-closed; stdin payload may only narrow below
    CLI `--audience`, never widen).
  - State isolation: `<estate_root>/derived/novarag/hook-state/<conv_hash>.json`,
    3-turn source cooldown (with breakthrough exemption for unseen P1 Capabilities
    and contrary/rationale/standing_hold hits), and `seen_unit_ids` deduplication.
  - NetMAT output ceiling: `<= 3` pointers, `<= 140` tokens (`<= 520` chars),
    intact open handles (never truncating mid-handle).
  - Fail-open: gracefully falls back to `instant` if Ollama/BYO API is unavailable,
    and returns `{}` with exit code 0 on any unexpected error.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from typing import Any

# Heavy stdlib modules (sqlite3, socket, hashlib, pathlib, struct, math, ssl,
# http.client) and optional numpy are strictly lazy-loaded AFTER early-exit gates!

MAX_STDIN_BYTES = 65536
MAX_RAW_SLICE = 4096
MAX_PROMPT_CHARS = 360
MIN_PROMPT_CHARS = 16
MAX_WHISPER_CHARS = 520  # <= 140 tokens hard ceiling
MAX_SEEN_IDS = 200
COOLDOWN_TURNS = 3
DEFAULT_OLLAMA_NUM_CTX = 2048

NETMAT_HEADER = "[NovaRAG periphery · advisory pointers only — inspect primary before citing]"
_AUD_RANK = {"clean_room": 0, "off_prem": 1, "local": 2}

_BANTER_RE = re.compile(
    r"^\s*(?:yeah|yes|yep|yup|no|nope|ok|okay|k|sure|cool|nice|great|awesome|perfect|sweet|got it|"
    r"thanks|thank you|thx|ty|lgtm|looks good|sounds good|go ahead|do it|do that|yeah do that|"
    r"ship it|looks good ship it|make it so|proceed|continue|carry on|agreed|right on|word|bet|"
    r"good call|all good|fine by me|let'?s go|let'?s do it|hello|hi|hey|yo|morning|gm|good morning)"
    r"[\s!.,?]*$",
    re.I,
)
_CODE_BLOCK_RE = re.compile(r"```.*?```", re.S)
_TAG_STRIP_RE = re.compile(r"<[^>]{1,160}>")
_TOKEN_RE = re.compile(r"[A-Za-z0-9]{2,}")
_HIGH_SPEC_RE = re.compile(
    r"(?:[A-Z][a-z]+[A-Z][A-Za-z0-9]*|[A-Za-z0-9]+[-_][A-Za-z0-9_-]+|"
    r"\b(?:P[0-3]|EP|S-\d{4}|H-\d{4})[-:][A-Za-z0-9_-]+\b|"
    r"[A-Za-z0-9]+\.(?:py|md|json|sqlite3?|toml|yaml|yml)\b)"
)
_TITLE_BADGE_SUFFIX_RE = re.compile(r"(?:\s*\[[^\]]+\])+\s*$")
_STOPWORDS = frozenset(
    {
        "a", "an", "and", "are", "as", "at", "be", "been", "being", "but", "by", "can", "could",
        "did", "do", "does", "done", "for", "from", "get", "got", "had", "has", "have", "he",
        "her", "here", "him", "his", "how", "i", "if", "in", "into", "is", "it", "its", "just",
        "let", "me", "more", "most", "my", "no", "not", "now", "of", "on", "one", "only", "or",
        "our", "out", "over", "put", "run", "see", "she", "should", "so", "some", "still", "such",
        "take", "than", "that", "the", "their", "them", "then", "there", "these", "they", "this",
        "those", "through", "to", "too", "up", "us", "use", "very", "want", "was", "we", "were",
        "what", "when", "where", "which", "who", "why", "will", "with", "would", "yes", "yet",
        "you", "your", "about", "after", "all", "also", "any", "back", "check", "going", "good",
        "great", "hey", "know", "like", "look", "make", "need", "okay", "please", "right", "show",
        "sure", "tell", "thanks", "thing", "think", "time", "today", "way", "well", "work", "yeah",
    }
)


def _clean_prompt(raw: str) -> str:
    txt = str(raw or "")[:MAX_RAW_SLICE]
    m = re.search(r"<USER_REQUEST>\s*(.*?)\s*</USER_REQUEST>", txt, re.S)
    if m:
        txt = m.group(1)
    txt = _CODE_BLOCK_RE.sub(" ", txt)
    txt = _TAG_STRIP_RE.sub(" ", txt)
    txt = re.sub(r"\s+", " ", txt).strip()
    if len(txt) > MAX_PROMPT_CHARS:
        txt = txt[:MAX_PROMPT_CHARS].rsplit(" ", 1)[0]
    return txt


def _clamp_audience(cli_aud: str, payload_aud: Any) -> str:
    base = cli_aud.strip().lower() if cli_aud else "off_prem"
    if base not in _AUD_RANK:
        base = "off_prem"
    if not payload_aud:
        return base
    req = str(payload_aud).strip().lower()
    if req in _AUD_RANK and _AUD_RANK[req] < _AUD_RANK[base]:
        return req
    return base


def _tokenize_fast(cleaned: str) -> tuple[list[str], set[str]]:
    high_spec = {m.group(0).lower() for m in _HIGH_SPEC_RE.finditer(cleaned)}
    terms: list[str] = []
    seen: set[str] = set()
    for tok in _TOKEN_RE.findall(cleaned):
        low = tok.lower()
        if len(low) < 2 or low in _STOPWORDS:
            continue
        if low not in seen:
            seen.add(low)
            terms.append(low)
        if len(terms) >= 16:
            break
    return terms, high_spec


def _parse_cli_args(argv: list[str]) -> dict[str, Any]:
    """Tiny zero-import CLI parser avoiding `import argparse` on early exits."""
    opts: dict[str, Any] = {
        "estate_root": None,
        "harness": "antigravity",
        "audience": "off_prem",
        "prompt": None,
        "conv_id": "",
        "ollama_url": None,
    }
    i = 0
    n = len(argv)
    while i < n:
        arg = argv[i]
        key = None
        val = None
        if arg.startswith("--"):
            if "=" in arg:
                key, val = arg[2:].split("=", 1)
            else:
                key = arg[2:]
                if i + 1 < n and not argv[i + 1].startswith("--"):
                    val = argv[i + 1]
                    i += 1
        if key == "estate-root" and val is not None:
            opts["estate_root"] = val
        elif key == "harness" and val is not None:
            opts["harness"] = val.strip().lower()
        elif key == "audience" and val is not None:
            opts["audience"] = val.strip().lower()
        elif key == "prompt" and val is not None:
            opts["prompt"] = val
        elif key in ("conv-id", "session-id", "conversation-id") and val is not None:
            opts["conv_id"] = val
        elif key == "ollama-url" and val is not None:
            opts["ollama_url"] = val
        i += 1
    return opts


def _resolve_estate_root_portable(explicit: str | None) -> str:
    if explicit and explicit.strip():
        return os.path.abspath(os.path.expanduser(explicit.strip()))
    env_root = os.environ.get("NOVA_DATA_ROOT")
    if env_root and env_root.strip():
        return os.path.abspath(os.path.expanduser(env_root.strip()))

    # Platform current-estate.json locator (zero hardcoded drive letters!)
    if sys.platform == "win32":
        base = os.environ.get("LOCALAPPDATA") or os.path.join(os.path.expanduser("~"), "AppData", "Local")
        loc_path = os.path.join(base, "Collaborative Dynamics", "Nova Operations", "current-estate.json")
        default_root = os.path.join(base, "Collaborative Dynamics", "Nova")
    elif sys.platform == "darwin":
        base = os.path.join(os.path.expanduser("~"), "Library", "Application Support")
        loc_path = os.path.join(base, "Collaborative Dynamics", "Nova Operations", "current-estate.json")
        default_root = os.path.join(base, "Collaborative Dynamics", "Nova")
    else:
        cfg_base = os.environ.get("XDG_CONFIG_HOME") or os.path.join(os.path.expanduser("~"), ".config")
        data_base = os.environ.get("XDG_DATA_HOME") or os.path.join(os.path.expanduser("~"), ".local", "share")
        loc_path = os.path.join(cfg_base, "collaborative-dynamics", "nova", "current-estate.json")
        default_root = os.path.join(data_base, "collaborative-dynamics", "nova")

    if os.path.isfile(loc_path):
        try:
            with open(loc_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            if isinstance(data, dict) and isinstance(data.get("root"), str) and data["root"].strip():
                return os.path.abspath(os.path.expanduser(data["root"].strip()))
        except (OSError, ValueError):
            pass
    return os.path.abspath(default_root)


def _state_file_path(derived_dir: str, conv_id: str) -> str:
    import hashlib  # Lazy import after early exit

    cid_hash = hashlib.sha256(str(conv_id or "default").encode("utf-8")).hexdigest()[:16]
    return os.path.join(derived_dir, "hook-state", f"{cid_hash}.json")


def _load_state(path: str, conv_id: str) -> dict[str, Any]:
    default = {
        "conv_id": conv_id,
        "turn": 0,
        "last_prompt_hash": "",
        "seen_unit_ids": [],
        "cooldowns": {},
    }
    if not os.path.isfile(path):
        return default
    try:
        with open(path, "r", encoding="utf-8") as fh:
            d = json.load(fh)
        if isinstance(d, dict) and d.get("conv_id") == conv_id:
            return {**default, **d}
    except (OSError, ValueError):
        pass
    return default


def _save_state(path: str, state: dict[str, Any]) -> None:
    try:
        os.makedirs(os.path.dirname(path), exist_ok=True)
        tmp = f"{path}.{os.getpid()}.tmp"
        with open(tmp, "w", encoding="utf-8", newline="\n") as fh:
            json.dump(state, fh, separators=(",", ":"))
        os.replace(tmp, path)
    except OSError:
        pass


def _format_whisper(slots: list[dict[str, Any]]) -> str:
    """Format <=3 NetMAT pointer lines strictly <=140 tokens with intact open handles."""
    if not slots:
        return ""
    lines = [NETMAT_HEADER]
    total = len(NETMAT_HEADER)
    max_line_chars = 158
    for s in slots[:3]:
        role = s.get("slot_role") or "memory"
        pl = s.get("plane") or "P2"
        raw_title = str(s.get("title") or "").strip()
        title = _TITLE_BADGE_SUFFIX_RE.sub("", raw_title).strip() or raw_title
        badge_raw = s.get("status_badge")
        badge = f" [{badge_raw}]" if badge_raw and badge_raw != "active" else (" [active]" if pl == "P1" else "")
        handle = str(s.get("invoke_handle") or s.get("native_locator") or "").strip().replace("\\", "/")
        if not handle:
            handle = str(s.get("cluster_id") or "")
        parent = f" (via {s['parent_doorway_id']})" if (pl == "P1" and s.get("parent_doorway_id")) else ""

        prefix = f"- [nr:{role}|{pl}] "
        t_cur = title if len(title) <= 44 else (title[:43].rstrip() + "…")
        line = f"{prefix}{t_cur}{badge} -> {handle}{parent}"
        # Drop optional parent before trimming title; NEVER slice `handle`!
        if len(line) > max_line_chars and parent:
            line = f"{prefix}{t_cur}{badge} -> {handle}"
        if len(line) > max_line_chars:
            avail_t = max(14, max_line_chars - len(prefix) - len(badge) - len(" -> ") - len(handle))
            t_short = title if len(title) <= avail_t else (title[: max(10, avail_t - 1)].rstrip() + "…")
            line = f"{prefix}{t_short}{badge} -> {handle}"

        if total + len(line) + 1 > MAX_WHISPER_CHARS:
            rem = MAX_WHISPER_CHARS - total - 1
            avail_t = rem - len(prefix) - len(badge) - len(" -> ") - len(handle)
            if avail_t >= 14:
                t_tight = title if len(title) <= avail_t else (title[: avail_t - 1].rstrip() + "…")
                line = f"{prefix}{t_tight}{badge} -> {handle}"
            else:
                break
        if total + len(line) + 1 > MAX_WHISPER_CHARS:
            break
        lines.append(line)
        total += len(line) + 1
    return "\n".join(lines) if len(lines) > 1 else ""


def _arbitrate_slots(
    candidates: list[dict[str, Any]],
    *,
    seen_ids: set[str],
    cooldowns: dict[str, int],
    turn: int,
    audience: str,
) -> list[dict[str, Any]]:
    """Select <=3 high-signal slots with dedup, 3-turn cooldown, and breakthrough exemption."""
    eligible: list[dict[str, Any]] = []
    for c in candidates:
        if audience == "off_prem" and int(c.get("compartment_rk", 0)) != 0:
            continue
        cid = str(c.get("cluster_id") or "")
        if not cid or cid in seen_ids:
            continue
        ep_role = str(c.get("epistemic_role") or "normal")
        is_breakthrough = (c.get("plane") == "P1") or (ep_role in ("contrary", "rationale", "standing_hold")) or (c.get("slot_role") == "contrary")
        if not is_breakthrough:
            skey = str(c.get("source_key") or "")
            pdoor = str(c.get("parent_doorway_id") or "")
            if skey and (turn - int(cooldowns.get(skey, -999))) < COOLDOWN_TURNS:
                continue
            if pdoor and (turn - int(cooldowns.get(pdoor, -999))) < COOLDOWN_TURNS:
                continue
        eligible.append(c)

    if not eligible:
        return []

    chosen: list[dict[str, Any]] = []
    chosen_ids: set[str] = set()

    def _pick(pred, role_name: str) -> None:
        for item in eligible:
            cid = item["cluster_id"]
            if cid in chosen_ids:
                continue
            if pred(item):
                chosen.append({**item, "slot_role": item.get("slot_role") or role_name})
                chosen_ids.add(cid)
                return

    # Slot 1: P1 capability or P0 doorway
    _pick(lambda x: x.get("plane") == "P1", "capability")
    if not chosen:
        _pick(lambda x: x.get("plane") == "P0", "doorway")
    # Slot 2: P2 working knowledge
    _pick(lambda x: x.get("plane") == "P2" and x.get("epistemic_role") not in ("contrary", "rationale"), "memory")
    # Slot 3: Contrary/rationale/standing_hold or P3 archive resonance
    _pick(lambda x: x.get("slot_role") == "contrary" or x.get("epistemic_role") in ("contrary", "rationale", "standing_hold"), "contrary")
    if len(chosen) < 3:
        _pick(lambda x: x.get("plane") == "P3", "resonance")
    # Backfill remaining up to 3 from top eligible hits
    for item in eligible:
        if len(chosen) >= 3:
            break
        cid = item["cluster_id"]
        if cid not in chosen_ids:
            role = "capability" if item.get("plane") == "P1" else ("doorway" if item.get("plane") == "P0" else "memory")
            chosen.append({**item, "slot_role": item.get("slot_role") or role})
            chosen_ids.add(cid)
    return chosen[:3]


def _wrap_output(harness: str, text: str, meta: dict[str, Any]) -> dict[str, Any]:
    if not text:
        return {}
    if harness == "antigravity":
        return {"injectSteps": [{"systemMessage": {"systemMessage": text}}]}
    if harness in ("claude-code", "codex"):
        return {
            "hookSpecificOutput": {
                "hookEventName": "UserPromptSubmit",
                "additionalContext": text,
            }
        }
    if harness == "gemini-cli":
        return {
            "hookSpecificOutput": {
                "hookEventName": "BeforeAgent",
                "additionalContext": text,
            }
        }
    return {"injected": True, "whisper": text, **meta}


def evaluate_hook(
    prompt: str,
    *,
    estate_root_str: str,
    harness: str,
    audience: str,
    conv_id: str = "",
    ollama_url_override: str | None = None,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    if audience == "clean_room":
        return {}
    cleaned = _clean_prompt(prompt)
    if len(cleaned) < MIN_PROMPT_CHARS or _BANTER_RE.match(cleaned):
        return {}
    terms, high_spec = _tokenize_fast(cleaned)
    if len(terms) < 2 and not high_spec:
        return {}

    derived_dir = os.path.join(estate_root_str, "derived", "novarag")
    state_json = os.path.join(derived_dir, "novarag_state.json")
    if not os.path.isfile(state_json):
        return {}

    import hashlib  # Lazy import after early-exit
    from pathlib import Path  # Lazy import after early-exit

    prompt_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:16]
    conv_state_path = _state_file_path(derived_dir, conv_id)
    conv_state = _load_state(conv_state_path, conv_id)
    if conv_id and conv_state.get("last_prompt_hash") == prompt_hash:
        return {}

    turn = int(conv_state.get("turn") or 0) + 1
    seen_ids = set(conv_state.get("seen_unit_ids") or [])
    cooldowns = dict(conv_state.get("cooldowns") or {})

    # Lazy import engine ONLY after every early-exit gate has cleared
    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import novarag_engine as nre  # noqa: WPS433

    dock_res = nre.dock_query(
        Path(estate_root_str),
        cleaned,
        audience=audience,
        plane="all",
        limit=8,
        mode="auto",
        ollama_url_override=ollama_url_override,
        strict_overlap=True,
    )
    hits = dock_res.get("hits") or []
    slots = _arbitrate_slots(
        hits,
        seen_ids=seen_ids,
        cooldowns=cooldowns,
        turn=turn,
        audience=audience,
    )
    whisper = _format_whisper(slots)
    if not whisper:
        return {}

    for s in slots:
        seen_ids.add(str(s["cluster_id"]))
        if s.get("source_key"):
            cooldowns[str(s["source_key"])] = turn
        if s.get("parent_doorway_id"):
            cooldowns[str(s["parent_doorway_id"])] = turn

    conv_state["turn"] = turn
    conv_state["last_prompt_hash"] = prompt_hash
    conv_state["seen_unit_ids"] = list(seen_ids)[-MAX_SEEN_IDS:]
    conv_state["cooldowns"] = cooldowns
    _save_state(conv_state_path, conv_state)

    meta = {
        "retrieval_mode": dock_res.get("retrieval_mode"),
        "fallback_used": dock_res.get("fallback_used", False),
        "elapsed_ms": round((time.perf_counter() - t0) * 1000.0, 2),
    }
    return _wrap_output(harness, whisper, meta)


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    try:
        if os.environ.get("NOVA_NOVARAG_HOOK", "1").strip().lower() in ("0", "false", "off", "no"):
            print("{}")
            return 0

        opts = _parse_cli_args(sys.argv[1:] if argv is None else argv)
        harness = opts["harness"]
        cli_aud = opts["audience"]

        if harness == "cli" and opts["prompt"] is not None:
            prompt = str(opts["prompt"])
            conv_id = str(opts["conv_id"] or "")
            eff_aud = _clamp_audience(cli_aud, None)
        else:
            raw_in = sys.stdin.read(MAX_STDIN_BYTES)
            payload = json.loads(raw_in) if raw_in.strip() else {}
            if not isinstance(payload, dict):
                print("{}")
                return 0
            if harness == "antigravity":
                # Zero-cost early exit on tool-call continuations (invocationNum >= 1); tolerate null/non-int cleanly!
                raw_inv = payload.get("invocationNum")
                try:
                    inv_num = 0 if raw_inv is None else int(raw_inv)
                except (TypeError, ValueError):
                    inv_num = 0
                if inv_num != 0:
                    print("{}")
                    return 0
                prompt = str(payload.get("lastUserInput") or "")
                conv_id = str(payload.get("conversationId") or opts["conv_id"] or "")
                eff_aud = _clamp_audience(cli_aud, payload.get("audience"))
            else:
                prompt = str(
                    payload.get("prompt")
                    or payload.get("user_prompt")
                    or payload.get("input")
                    or payload.get("lastUserInput")
                    or payload.get("query")
                    or ""
                )
                conv_id = str(
                    payload.get("session_id")
                    or payload.get("conversation_id")
                    or payload.get("conversationId")
                    or payload.get("thread_id")
                    or opts["conv_id"]
                    or ""
                )
                eff_aud = _clamp_audience(cli_aud, payload.get("audience"))

        # Fast pre-import early exit for banter / empty / clean_room
        if eff_aud == "clean_room":
            print("{}")
            return 0
        cleaned_fast = _clean_prompt(prompt)
        if len(cleaned_fast) < MIN_PROMPT_CHARS or _BANTER_RE.match(cleaned_fast):
            print("{}")
            return 0

        estate_root = _resolve_estate_root_portable(opts["estate_root"])
        out = evaluate_hook(
            prompt,
            estate_root_str=estate_root,
            harness=harness,
            audience=eff_aud,
            conv_id=conv_id,
            ollama_url_override=opts["ollama_url"],
        )
        print(json.dumps(out, ensure_ascii=False))
        return 0
    except Exception:
        # Strict fail-open: never break or stall a host turn
        print("{}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
