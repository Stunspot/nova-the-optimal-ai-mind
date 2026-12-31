#!/usr/bin/env python3
"""Portable Per-Turn Soft-Eyes Peripheral Whisper Hook for NovaRAG (`novarag_hook.py`).

Cross-platform (Windows / macOS / Linux), Python 3.10+ stdlib only, zero hardcoded
host paths, ZERO `novarag_organs` imports (`H-2`), and ZERO heavy imports before
early-exit (`invocationNum >= 1`, banter, short turns, cron prefixes, or `clean_room`
exit immediately with `{}` and exit code 0).

Contracts (`v2.0` Soft-Eyes Metropolis):
  - Harnesses: `antigravity` (strict PreInvocation `systemMessage.systemMessage`
    protojson with `<USER_REQUEST>` strip), `claude-code`, `codex`, `gemini-cli`,
    and `cli` / `generic-json`.
  - Default audience: `off_prem` (fail-closed; stdin payload may only narrow below
    CLI `--audience`, never widen).
  - Sovereign native delegation (`ARCH2-01`): cleanly delegates to
    `integrations/novarag/novarag_hook.py` post-early-exit when present.
  - Strict H-2 lazy import (`ARCH2-07`): `novarag_soft_eyes.py` is lazy-imported
    STRICTLY AFTER all early-exit gates AND ONLY when `>= 1` hit cleared Stage 1.
  - Portable Gear-1 parity (`ARCH2-03`): in `ollama`/`byo_api` vector mode, extracts
    `<= 8` surviving vectors + `r_T` directly from `plane_matrices` and supplies them
    to `novarag_soft_eyes.py` for in-RAM semantic bond confirmation (`<= 28` pairs)
    so `DRIFT` / `ANCHOR+CHORUS` fire cleanly without a `precomputed_bonds` table!
  - State isolation: `<estate_root>/derived/novarag/hook-state/<conv_hash>.json`,
    `neighborhood_key` `Jaccard >= 0.5` 3-turn cooldown (unshown `DRIFT`/`ORGAN_GLOW`
    peers NEVER added to `seen_unit_ids`), `active_organs_prev` newly-converging
    hysteresis exemption, and reserved `"engaged_organs": {}` (Stage-2b held).
  - Exact Soft-Eyes budgets (`520/580/780` ch, `140/155/210` tok, `<=3/5` lines),
    verbatim-resolvable portable `drill_token`, and dynamic `nova_estate.py` CLI
    resolver footer ONLY when `drill:` or `engage:` appears.
"""

from __future__ import annotations

import json
import os
import re
import sys
import time
from typing import Any

# Heavy stdlib modules (sqlite3, socket, hashlib, pathlib, struct, math, ssl,
# http.client) and `novarag_engine` / `novarag_soft_eyes` are strictly lazy-loaded
# AFTER early-exit gates! `novarag_organs` is NEVER imported by this hook!

MAX_STDIN_BYTES = 65536
MAX_RAW_SLICE = 4096
MAX_PROMPT_CHARS = 360
MIN_PROMPT_CHARS = 16
MAX_WHISPER_CHARS = 780  # SoftEyes max (SHARP/FORK<=520, ANCHOR+CHORUS<=580, DRIFT/HYBRID<=780)
MAX_SEEN_IDS = 200
COOLDOWN_TURNS = 3
TAU_STAY = 0.72
BASIN_HYSTERESIS_DELTA = 0.75
DEFAULT_OLLAMA_NUM_CTX = 2048

NETMAT_HEADER = "[SoftEyes · sharp · stay in flow; inspect before citing]"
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
_DEFAULT_ORGAN_META: dict[str, dict[str, Any]] = {
    "archive_loom": {"display_name": "Archive Loom", "brain_label": "YouTube-Brain", "unit_noun": "meshes"},
    "lucerna": {"display_name": "Lucerna", "brain_label": "Papers-Brain", "unit_noun": "ridges"},
    "dunbar": {"display_name": "Dunbar", "brain_label": "Rolodex", "unit_noun": "contacts"},
}


def _log_portable_telemetry(
    estate_root_str: str,
    audience: str,
    conv_id: str,
    retrieval_mode: str,
    elapsed_ms: float,
    posture: str,
    emitted: list[dict[str, Any]],
    *,
    silent_reason: str | None = None,
) -> None:
    """Best-effort split telemetry (`ordinary` vs `local`) including SILENT turns for live Restraint audits."""
    try:
        ddir = os.path.join(str(estate_root_str), "derived", "novarag")
        if not os.path.isdir(ddir):
            return
        fname = "hook_telemetry_local.jsonl" if audience == "local" else "hook_telemetry_ordinary.jsonl"
        rec: dict[str, Any] = {
            "ts": time.strftime("%Y-%m-%dT%H:%M:%S+00:00", time.gmtime()),
            "conv_id": str(conv_id or "default")[:48],
            "gear": retrieval_mode,
            "elapsed_ms": round(elapsed_ms, 2),
            "total_ms": round(elapsed_ms, 2),
            "posture": posture,
            "emitted": [
                {
                    "cluster_id": str(s.get("cluster_id") or ""),
                    "plane": str(s.get("plane") or ""),
                    "organ_id": str(s.get("organ_id") or ""),
                    "role": str(s.get("role") or ""),
                    "epistemic_role": str(s.get("epistemic_role") or "normal"),
                }
                for s in emitted
            ],
        }
        if silent_reason:
            rec["silent_reason"] = silent_reason
        with open(os.path.join(ddir, fname), "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(rec, ensure_ascii=False, separators=(",", ":")) + "\n")
    except OSError:
        pass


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


_QUERY_HINT_FILLER = frozenset(
    {
        "across", "analyze", "canopy", "check", "collection", "compare", "complete", "cover",
        "covers", "explain", "find", "give", "help", "inspect", "library", "list", "locate",
        "look", "papers", "point", "public", "pull", "research", "search", "show", "survey",
        "together", "using", "videos", "what", "where", "which", "academic", "fieldcraft",
    }
)


def _build_query_hint(terms: list[str], high_spec: set[str]) -> str:
    """Select crisp domain-bearing terms for `engage:` hints over leading conversational boilerplate."""
    if not terms:
        return ""
    domain = [t for t in terms if t not in _QUERY_HINT_FILLER]
    pool = domain if domain else list(terms)
    ranked = sorted(
        enumerate(pool),
        key=lambda iv: (0 if iv[1] in high_spec else 1, -min(len(iv[1]), 12), iv[0]),
    )
    chosen_idxs = sorted(idx for idx, _ in ranked[:4])
    return " ".join(pool[i] for i in chosen_idxs)


def _load_cron_prompt_prefixes(derived_dir: str) -> list[str]:
    """Pre-import cron prompt-prefix guard (`ARCH2-04`, `<1 ms`)."""
    cp_path = os.path.join(derived_dir, "cron_prompt_prefixes.json")
    if os.path.isfile(cp_path):
        try:
            with open(cp_path, "r", encoding="utf-8") as fh:
                data = json.load(fh)
            raw = data.get("prefixes") if isinstance(data, dict) else (data if isinstance(data, list) else [])
            return [str(p).strip().lower() for p in raw if isinstance(p, str) and len(p.strip()) >= 24]
        except (OSError, ValueError):
            pass
    return []


def _matches_cron_prefix(clean_prompt: str, prefixes: list[str]) -> bool:
    if not prefixes or not clean_prompt:
        return False
    norm = " ".join(clean_prompt.split()).strip().lower()
    return any(len(p) >= 24 and norm.startswith(p) for p in prefixes)


def _passes_ambient_policy(rec: dict[str, Any], clean_lower: str) -> bool:
    """Ambient-only `ambient_policy` filter (`B-3`, `ARCH2-07` — never mutates `_dock_instant_fts`!)."""
    pol = str(rec.get("ambient_policy") or "proactive").strip().lower()
    if pol == "never":
        return False
    if pol == "explicit_mention_only":
        raw_toks = rec.get("mention_tokens")
        toks: list[str] = []
        if isinstance(raw_toks, list):
            toks = [str(x).strip().lower() for x in raw_toks if str(x).strip()]
        elif isinstance(raw_toks, str) and raw_toks.strip():
            try:
                parsed = json.loads(raw_toks)
                if isinstance(parsed, list):
                    toks = [str(x).strip().lower() for x in parsed if str(x).strip()]
            except ValueError:
                toks = [t.strip().lower() for t in raw_toks.split(",") if t.strip()]
        if not toks:
            return False
        return any(re.search(rf"(?<!\w){re.escape(ph)}(?!\w)", clean_lower) for ph in toks)
    return True


def _parse_cli_args(argv: list[str]) -> dict[str, Any]:
    """Tiny zero-import CLI parser avoiding `import argparse` on early exits."""
    opts: dict[str, Any] = {
        "estate_root": None,
        "harness": "antigravity",
        "audience": "off_prem",
        "prompt": None,
        "conv_id": "",
        "ollama_url": None,
        "no_state": False,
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
                if key == "no-state":
                    opts["no_state"] = True
                    i += 1
                    continue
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
        elif key == "no-state":
            opts["no_state"] = str(val or "1").strip().lower() not in ("0", "false", "no", "off")
        i += 1
    return opts


def _resolve_estate_root_portable(explicit: str | None) -> str:
    if explicit and explicit.strip():
        return os.path.abspath(os.path.expanduser(explicit.strip()))
    env_root = os.environ.get("NOVA_DATA_ROOT")
    if env_root and env_root.strip():
        return os.path.abspath(os.path.expanduser(env_root.strip()))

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


def _resolve_portable_cli_footer() -> str:
    """Dynamically resolve sibling `nova_estate.py` for compact cross-OS CLI footer (`Q-6`)."""
    ne_abs = os.path.join(os.path.dirname(os.path.abspath(__file__)), "nova_estate.py")
    ne_str = ne_abs.replace("\\", "/")
    if os.name != "nt":
        home = os.path.expanduser("~").replace("\\", "/").rstrip("/")
        if home and ne_str.startswith(home + "/"):
            ne_str = "~" + ne_str[len(home) :]
    return f"(cli: python -B {ne_str} run novarag -- engage|drill)"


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
        "field_centroid_b64": "",
        "active_organs_prev": [],
        "engaged_organs": {},  # Reserved Stage-2b slot (always {} in v2.0)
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


def _load_organ_meta_map(conn: Any) -> dict[str, dict[str, Any]]:
    """Read organ display metadata directly from the open shard `organs` table (zero `novarag_organs` import!)."""
    out = {k: dict(v) for k, v in _DEFAULT_ORGAN_META.items()}
    try:
        has_tbl = conn.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='organs'").fetchone() is not None
        if has_tbl:
            for r in conn.execute("SELECT organ_id, display_name, brain_label, unit_noun, engage_hint FROM organs"):
                oid = str(r["organ_id"] or "").strip()
                if oid:
                    out[oid] = {
                        "display_name": str(r["display_name"] or oid.replace("_", " ").title()),
                        "brain_label": str(r["brain_label"] or oid.replace("_", " ").title()),
                        "unit_noun": str(r["unit_noun"] or "cards"),
                        "engage_hint": str(r["engage_hint"] or f'engage {oid} "<query>"'),
                    }
    except Exception:
        pass
    return out


def _build_ref_and_drill_portable(rec: dict[str, Any]) -> tuple[str, str]:
    """Derive non-imperative `(ref_handle, drill_token)` with 100% verbatim-resolvable portable `drill_token` (`ARCH2-05`).

    NEVER slices portable's shared `P3:<organ>:` prefix! Uses exact `cluster_id` (Step 1 of `drill_cluster`)
    or exact unique `loom:<rel>` / `mount:<id>:<rel>` `invoke_handle` (Step 3 of `drill_cluster`).
    """
    cid = str(rec.get("cluster_id") or "")
    pl = str(rec.get("plane") or "P2")
    ih = str(rec.get("invoke_handle") or "").strip()
    loc = str(rec.get("native_locator") or "").replace("\\", "/").strip()

    # Exact verbatim drill token: NEVER slice `P3:archive_loom:...`!
    drill_tok = ih if (ih.startswith(("loom:", "mount:")) and len(ih) < len(cid) and len(ih) <= 44) else cid

    if pl == "P1":
        if ih.startswith("skill:"):
            return ih, drill_tok
        m_sk = re.search(r"skill:([A-Za-z0-9_.-]+)", ih)
        if m_sk:
            return f"skill:{m_sk.group(1)}", drill_tok
        if cid.startswith("P1:skill:"):
            return f"skill:{cid[len('P1:skill:'):]}", drill_tok
        if cid.startswith("P1:faculty:"):
            return f"faculty:{cid[len('P1:faculty:'):]}", drill_tok
        if cid.startswith("P1:mcp:"):
            return f"mcp:{cid[len('P1:mcp:'):]}", drill_tok
    if pl == "P2":
        if ih.startswith("wiki:"):
            return ih, drill_tok
        if "Our Wiki/" in loc:
            return f"wiki:{loc.split('Our Wiki/', 1)[1]}", drill_tok
    if pl == "P0":
        if cid.startswith("P0:") and len(cid) <= 42:
            return cid, drill_tok
        if ih and len(ih) <= 42 and " " not in ih:
            return ih, drill_tok
    return "", drill_tok


def _unpack_row_vec(blob: bytes, idx: int, dim: int, dtype: str) -> list[float]:
    import math  # noqa: WPS433
    import struct  # noqa: WPS433

    esz = 2 if dtype == "float16" else 4
    fmt = f"<{dim}e" if dtype == "float16" else f"<{dim}f"
    off = idx * dim * esz
    vals = list(struct.unpack_from(fmt, blob, off))
    nrm = math.sqrt(sum(x * x for x in vals))
    if nrm > 1e-12:
        return [x / nrm for x in vals]
    return vals


def _compute_portable_edge_metrics(
    conn: Any,
    cids: list[str],
    *,
    mode: str,
) -> tuple[int, int, set[tuple[int, int]]]:
    """Compute `(L_dir, C_shared, edge_pairs)` strictly from portable `edges` table."""
    m = len(cids)
    if m < 2:
        return 0, 0, set()
    cid_to_idx = {cid: i for i, cid in enumerate(cids)}
    ph = ",".join("?" for _ in cids)
    direct_pairs: set[tuple[int, int]] = set()
    target_seeds: dict[str, set[int]] = {}
    try:
        for er in conn.execute(
            f"SELECT from_cluster_id, to_cluster_id FROM edges "
            f"WHERE from_cluster_id IN ({ph}) OR to_cluster_id IN ({ph})",
            [*cids, *cids],
        ):
            fc, tc = er["from_cluster_id"], er["to_cluster_id"]
            fi = cid_to_idx.get(fc) if fc else None
            ti = cid_to_idx.get(tc) if tc else None
            if fi is not None and ti is not None and fi != ti:
                direct_pairs.add((min(fi, ti), max(fi, ti)))
            elif mode == "lexical":
                if fi is not None and tc:
                    target_seeds.setdefault(tc, set()).add(fi)
                elif ti is not None and fc:
                    target_seeds.setdefault(fc, set()).add(ti)
    except Exception:
        pass
    c_shared = sum(1 for seeds in target_seeds.values() if len(seeds) >= 2) if mode == "lexical" else 0
    return len(direct_pairs), c_shared, direct_pairs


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
    disable_state: bool = False,
) -> dict[str, Any]:
    t0 = time.perf_counter()
    if audience == "clean_room":
        return {}
    cleaned = _clean_prompt(prompt)
    if len(cleaned) < MIN_PROMPT_CHARS or _BANTER_RE.match(cleaned):
        return {}

    derived_dir = os.path.join(estate_root_str, "derived", "novarag")
    cron_prefixes = _load_cron_prompt_prefixes(derived_dir)
    if _matches_cron_prefix(cleaned, cron_prefixes):
        return {}

    terms, high_spec = _tokenize_fast(cleaned)
    if len(terms) < 2 and not high_spec:
        return {}

    state_json = os.path.join(derived_dir, "novarag_state.json")
    if not os.path.isfile(state_json):
        return {}

    # ARCH2-01: Delegate cleanly to sovereign native hook when present
    native_hook_py = os.path.join(estate_root_str, "integrations", "novarag", "novarag_hook.py")
    if os.path.isfile(native_hook_py):
        try:
            integ_dir = os.path.join(estate_root_str, "integrations")
            if integ_dir not in sys.path:
                sys.path.insert(0, integ_dir)
            from novarag import novarag_hook as native_hk  # noqa: WPS433

            native_out, _ = native_hk.run_hook(
                harness=harness,
                cli_audience=audience,
                derived_dir=derived_dir,
                payload={
                    "lastUserInput": prompt,
                    "prompt": prompt,
                    "invocationNum": 0,
                    "conversationId": conv_id,
                    "audience": audience,
                },
                disable_state=disable_state,
            )
            return native_out if isinstance(native_out, dict) else {}
        except Exception:
            return {}

    import hashlib  # Lazy import after early-exit
    import math  # Lazy import after early-exit
    import struct  # Lazy import after early-exit
    from pathlib import Path  # Lazy import after early-exit

    prompt_hash = hashlib.sha256(cleaned.encode("utf-8")).hexdigest()[:16]
    conv_state_path = _state_file_path(derived_dir, conv_id)
    conv_state = (
        {
            "conv_id": conv_id,
            "turn": 0,
            "last_prompt_hash": "",
            "seen_unit_ids": [],
            "cooldowns": {},
            "field_centroid_b64": "",
            "active_organs_prev": [],
            "engaged_organs": {},
        }
        if disable_state
        else _load_state(conv_state_path, conv_id)
    )
    if not disable_state and conv_id and conv_state.get("last_prompt_hash") == prompt_hash:
        return {}

    turn = int(conv_state.get("turn") or 0) + 1
    seen_ids = set(conv_state.get("seen_unit_ids") or [])
    cooldowns = dict(conv_state.get("cooldowns") or {})
    active_organs_prev = {str(x) for x in (conv_state.get("active_organs_prev") or []) if str(x).strip()}
    clean_lower = cleaned.lower()

    # Lazy import portable engine ONLY after every early-exit gate has cleared
    scripts_dir = os.path.dirname(os.path.abspath(__file__))
    if scripts_dir not in sys.path:
        sys.path.insert(0, scripts_dir)
    import novarag_engine as nre  # noqa: WPS433

    est_p = Path(estate_root_str)
    shard_path, _, state = nre.resolve_active_shard(est_p, audience)
    rig_cfg = nre.load_memory_rig(est_p)
    eff_rig = str(rig_cfg.get("active_rig") or "instant").lower()
    if eff_rig == "gear2":
        eff_rig = "instant"
    state_rig = str(state.get("active_rig") or "instant").lower()
    if state_rig == "gear2":
        state_rig = "instant"
    rig_prov = nre._norm_provider_for_rig(eff_rig, rig_cfg.get("provider"))
    state_prov = nre._norm_provider_for_rig(state_rig, state.get("provider"))
    rig_model = str(rig_cfg.get("model") or "").strip()
    state_model = str(state.get("model") or "").strip()

    conn = nre.open_shard_ro(shard_path)
    try:
        has_matrices = conn.execute("SELECT COUNT(*) FROM plane_matrices").fetchone()[0] > 0
        group_bundles: list[dict[str, Any]] = []
        retrieval_mode = "instant"
        fallback_used = False

        # Attempt Gear-1 vector path on ollama/byo_api when shard matches active rig!
        q_vec: list[float] | None = None
        if eff_rig in ("ollama", "byo_api"):
            shard_matches = (
                has_matrices
                and state_rig == eff_rig
                and state_prov == rig_prov
                and state_model == rig_model
                and not bool(state.get("fallback_used"))
            )
            if shard_matches:
                try:
                    if eff_rig == "ollama":
                        ourl = (
                            ollama_url_override
                            or os.environ.get("NOVA_NOVARAG_OLLAMA_URL")
                            or rig_cfg.get("ollama_url")
                            or nre.DEFAULT_OLLAMA_URL
                        )
                        omodel = rig_model or nre.DEFAULT_OLLAMA_MODEL
                        om_mode = str(state.get("ollama_options_mode") or rig_cfg.get("ollama_options_mode") or nre.DEFAULT_OLLAMA_OPTIONS_MODE)
                        q_text = f"Instruct: {nre.QUERY_INSTRUCT}\nQuery: {cleaned}"
                        q_vec = nre.embed_ollama(
                            [q_text],
                            ollama_url=ourl,
                            model=omodel,
                            num_ctx=DEFAULT_OLLAMA_NUM_CTX,
                            ollama_options_mode=om_mode,
                            timeout_s=5.0,
                        )[0]
                        retrieval_mode = "ollama:csls"
                    elif eff_rig == "byo_api" and audience != "local":
                        dunbar_names = nre._load_dunbar_names_readonly(est_p)
                        q_rk, _ = nre.classify_and_screen_text(cleaned, {}, floor_rank=0, dunbar_names=dunbar_names)
                        if q_rk == 0:
                            bprov = rig_prov if rig_prov in nre.DEFAULT_BYO_MODELS else "gemini"
                            bmodel = rig_model or nre.DEFAULT_BYO_MODELS[bprov]
                            q_vec = nre.embed_byo_api_records(
                                [{"compartment": "ordinary", "compartment_rk": 0, "text": cleaned}],
                                estate_root=est_p,
                                provider=bprov,
                                model=bmodel,
                                api_key_env_var=rig_cfg.get("api_key_env_var"),
                                endpoint_url=rig_cfg.get("endpoint_url"),
                                timeout_s=8.0,
                            )[0]
                            retrieval_mode = f"byo_api:{bprov}:csls"
                except Exception:
                    q_vec = None
                    fallback_used = True
                    retrieval_mode = "instant_fallback"

        if q_vec is not None:
            # Pure-Python basin hysteresis check (with newly-converging organ breakthrough exemption!)
            in_same_basin = False
            prev_centroid_b64 = str(conv_state.get("field_centroid_b64") or "")
            if prev_centroid_b64:
                try:
                    import base64  # noqa: WPS433

                    c_raw = base64.b64decode(prev_centroid_b64)
                    if len(c_raw) == len(q_vec) * 4:
                        c_vec = struct.unpack(f"<{len(q_vec)}f", c_raw)
                        if sum(a * b for a, b in zip(q_vec, c_vec)) >= TAU_STAY:
                            in_same_basin = True
                except Exception:
                    pass

            pm_cols = nre._table_columns_ro(conn, "plane_matrices")
            oid_expr = "organ_id" if "organ_id" in pm_cols else "'' AS organ_id"
            pm_rows = conn.execute(
                f"SELECT plane, {oid_expr}, dim, dtype, row_count, cluster_ids_json, hubness_blob, matrix_blob, baseline_json "
                f"FROM plane_matrices WHERE face = 'composite' ORDER BY plane ASC, organ_id ASC"
            ).fetchall()
            m_inline = sum(1 for r in pm_rows if r["plane"] == "P3" and int(r["row_count"]) > 0)
            ln_m = math.log(m_inline) if m_inline > 1 else 0.0
            for pr in pm_rows:
                pl = pr["plane"]
                oid = str(pr["organ_id"] or "")
                dim, rc = int(pr["dim"]), int(pr["row_count"])
                if rc == 0 or dim != len(q_vec):
                    continue
                cids = json.loads(pr["cluster_ids_json"])
                base = dict(nre.PLANE_BASELINES.get(pl, nre.PLANE_BASELINES["P2"]))
                base.update(json.loads(pr["baseline_json"]))
                t_cos = float(base.get("tau_cos", 0.34))
                t_csls = float(base.get("tau_csls", 0.24))
                t_z = float(base.get("tau_z", 2.1))
                s_min = float(base.get("sigma_min", 0.035))
                mu_bg = float(base.get("bg_pair_mean", 0.0))
                sigma_bg = float(base.get("bg_pair_std", 0.0))
                t_bond = float(base.get("tau_bond", 0.28))
                if pl == "P3" and ln_m > 0.0:
                    t_cos += 0.01 * ln_m
                    t_csls += 0.02 * ln_m
                    t_z += 0.30 * ln_m

                cos_l, csls_l, z_l = nre.score_plane_matrix(
                    q_vec, dim, rc, pr["dtype"], pr["hubness_blob"], pr["matrix_blob"], sigma_min=s_min
                )
                rt_vals = struct.unpack(f"<{rc}f", pr["hubness_blob"])
                order = sorted(range(rc), key=lambda i: (-z_l[i], -csls_l[i], cids[i]))[:12]
                recs = nre._fetch_clusters(conn, [cids[i] for i in order])

                sub_buckets: dict[str, list[tuple[dict[str, Any], list[float], float]]] = {}
                canopy_org_counts: dict[str, int] = {}
                for idx in order:
                    cid = cids[idx]
                    rec = recs.get(cid)
                    if not rec:
                        continue
                    if audience == "off_prem" and int(rec.get("compartment_rk", 0)) != 0:
                        continue
                    if not _passes_ambient_policy(rec, clean_lower):
                        continue
                    sc, scl, sz = cos_l[idx], csls_l[idx], z_l[idx]
                    c_oid = str(rec.get("organ_id") or oid or "").strip()
                    is_new_organ = bool(c_oid) and (c_oid not in active_organs_prev)
                    is_exempt = (
                        pl == "P1"
                        or rec.get("epistemic_role") in {"contrary", "rationale", "standing_hold", "watch_trigger"}
                        or is_new_organ
                    )
                    eff_tz = t_z if (not in_same_basin or is_exempt) else (t_z + BASIN_HYSTERESIS_DELTA)
                    cleared = (sc >= t_cos and scl >= t_csls and sz >= eff_tz) if rc >= 4 else (sc >= max(t_cos, 0.42) and scl >= t_csls)
                    if not cleared:
                        continue
                    if pl == "P_canopy":
                        if canopy_org_counts.get(c_oid, 0) >= 3:
                            continue
                        canopy_org_counts[c_oid] = canopy_org_counts.get(c_oid, 0) + 1
                    ex = (sz - eff_tz) if rc >= 4 else (scl - t_csls) * 4.0
                    hit_d = {**rec, "raw_cosine": sc, "csls_p": scl, "z_p": sz, "excess_z": ex}
                    row_v = _unpack_row_vec(pr["matrix_blob"], idx, dim, pr["dtype"])
                    b_oid = c_oid if pl in ("P_canopy", "P3") else ""
                    sub_buckets.setdefault(b_oid, []).append((hit_d, row_v, float(rt_vals[idx])))

                for b_oid, items in sub_buckets.items():
                    items.sort(key=lambda t: (-t[0]["excess_z"], -t[0]["csls_p"], t[0]["cluster_id"]))
                    dedup_h: list[dict[str, Any]] = []
                    dedup_v: list[list[float]] = []
                    dedup_r: list[float] = []
                    seen_sk: set[str] = set()
                    for hd, hv, hr in items:
                        sk = str(hd.get("source_key") or hd["cluster_id"]).lower()
                        if sk in seen_sk:
                            continue
                        seen_sk.add(sk)
                        dedup_h.append(hd)
                        dedup_v.append(hv)
                        dedup_r.append(hr)
                        if len(dedup_h) >= 8:
                            break
                    if dedup_h:
                        group_bundles.append(
                            {
                                "plane": pl,
                                "organ_id": b_oid,
                                "mode": "vector",
                                "hits": dedup_h,
                                "vectors": dedup_v,
                                "hubness_r": dedup_r,  # Enables portable in-RAM Gear-1 semantic bond confirmation!
                                "mu_bg": mu_bg,
                                "sigma_bg": sigma_bg,
                                "row_count": rc,
                                "tau_csls": t_csls,
                                "tau_bond": t_bond,
                            }
                        )

        # Instant lexical path ONLY when Gear-1 vector path did not execute (instant rig, fallback, or privacy-fenced local query)
        if q_vec is None:
            inst_hits = nre._dock_instant_fts(conn, cleaned, plane_filter="all", limit=18, strict_overlap=True)
            if inst_hits:
                # Hydrate v2 columns (organ_id, ambient_policy, mention_tokens, leaf_mass, source_title, source_channel)
                full_map = nre._fetch_clusters(conn, [h["cluster_id"] for h in inst_hits])
                lex_buckets: dict[tuple[str, str], list[dict[str, Any]]] = {}
                for h in inst_hits:
                    rec = {**full_map.get(h["cluster_id"], {}), **h}
                    if audience == "off_prem" and int(rec.get("compartment_rk", 0)) != 0:
                        continue
                    if not _passes_ambient_policy(rec, clean_lower):
                        continue
                    pl = str(rec.get("plane") or "P2")
                    h_oid = str(rec.get("organ_id") or "").strip() if pl in ("P_canopy", "P3") else ""
                    rec["excess_z"] = float(rec.get("score") or 0.0) / 3.0
                    lex_buckets.setdefault((pl, h_oid), []).append(rec)
                for (pl, h_oid), hlist in lex_buckets.items():
                    hlist.sort(key=lambda x: (-float(x.get("score") or 0.0), x["cluster_id"]))
                    dedup_h = []
                    seen_sk = set()
                    for hd in hlist:
                        sk = str(hd.get("source_key") or hd["cluster_id"]).lower()
                        if sk in seen_sk:
                            continue
                        seen_sk.add(sk)
                        dedup_h.append(hd)
                        if len(dedup_h) >= (3 if pl == "P_canopy" else 8):
                            break
                    if dedup_h:
                        group_bundles.append(
                            {
                                "plane": pl,
                                "organ_id": h_oid,
                                "mode": "lexical",
                                "hits": dedup_h,
                                "vectors": None,
                                "hubness_r": None,
                                "mu_bg": 0.0,
                                "sigma_bg": 0.0,
                                "row_count": 0,
                                "tau_csls": 0.25,
                                "tau_bond": 0.28,
                            }
                        )

        # STRICT H-2 LAZY IMPORT GATE (`ARCH2-07`): NEVER import `novarag_soft_eyes` if 0 Stage-1 hits survived!
        if not group_bundles:
            if not disable_state and conv_id and os.path.isfile(conv_state_path):
                cooldowns["__neighborhoods__"] = [
                    ent for ent in (cooldowns.get("__neighborhoods__") or [])
                    if isinstance(ent, dict) and (turn - int(ent.get("turn", -999))) < COOLDOWN_TURNS
                ][-24:]
                conv_state["turn"] = turn
                conv_state["last_prompt_hash"] = prompt_hash
                conv_state["cooldowns"] = cooldowns
                conv_state["active_organs_prev"] = []
                conv_state.setdefault("engaged_organs", {})
                _save_state(conv_state_path, conv_state)
            if not disable_state:
                _log_portable_telemetry(
                    estate_root_str,
                    audience,
                    conv_id,
                    retrieval_mode,
                    (time.perf_counter() - t0) * 1000.0,
                    "SILENT",
                    [],
                    silent_reason="no_stage1_hits",
                )
            return {}

        import novarag_soft_eyes as nse  # noqa: WPS433

        organ_meta_map = _load_organ_meta_map(conn)

        def _to_cand(rec: dict[str, Any]) -> Any:
            oid = str(rec.get("organ_id") or "").strip()
            om = organ_meta_map.get(oid) or {}
            pl = str(rec.get("plane") or "P2")
            ref_h, drill_tok = _build_ref_and_drill_portable(rec)
            toks = [t for t in (drill_tok, ref_h, str(rec.get("cluster_id") or "")) if t]
            default_noun = (
                "ridges" if pl == "P_canopy"
                else ("meshes" if oid == "archive_loom"
                else ("tools" if pl == "P1"
                else ("doorways" if pl == "P0" else "notes")))
            )
            was_explicit = (
                str(rec.get("ambient_policy") or "").strip().lower() == "explicit_mention_only"
                and _passes_ambient_policy(rec, clean_lower)
            )
            return nse.CandidateSignal(
                cluster_id=str(rec.get("cluster_id") or ""),
                source_key=str(rec.get("source_key") or ""),
                plane=pl,
                organ_id=oid,
                brain_label=str(om.get("brain_label") or (oid.replace("_", " ").title() if oid else "")),
                unit_noun=str(om.get("unit_noun") or default_noun),
                title=str(rec.get("title") or ""),
                source_title=str(rec.get("source_title") or ""),
                source_channel=str(rec.get("source_channel") or ""),
                leaf_mass=int(rec.get("leaf_mass") or 0),
                epistemic_role=str(rec.get("epistemic_role") or "normal"),
                ambient_policy=str(rec.get("ambient_policy") or "proactive"),
                explicitly_mentioned=was_explicit,
                excess_score=float(rec.get("excess_z") or 0.0),
                csls_score=float(rec.get("csls_p") or 0.0),
                z_score=float(rec.get("z_p") or 0.0),
                bm25_norm=float(rec.get("bm25_norm") or 0.0),
                ref_handle=ref_h,
                drill_token=drill_tok,
                engage_handle=str(om.get("engage_hint") or ""),
                open_tokens=list(dict.fromkeys(toks))[:6],
                parent_doorway_id=str(rec.get("parent_doorway_id") or ""),
                stale_source=bool(rec.get("stale_source")),
                status_badge=str(rec.get("status_badge") or ""),
                native_locator=str(rec.get("native_locator") or ""),
                invoke_handle=str(rec.get("invoke_handle") or ""),
                compartment_rk=int(rec.get("compartment_rk") or 0),
            )

        # Find 1-hop contrary breakthrough from portable `edges` (STRICTLY P2/P0 guardrails or P2 contradicts — NEVER P3 media or unverified hunches!)
        bt_cont: Any = None
        direct_cids = [h["cluster_id"] for gb in group_bundles for h in gb["hits"]][:6]
        if direct_cids:
            dset = set(direct_cids)
            ph = ",".join("?" for _ in direct_cids)
            try:
                erows = conn.execute(
                    f"SELECT from_cluster_id, to_cluster_id, rel_type FROM edges "
                    f"WHERE (from_cluster_id IN ({ph}) OR to_cluster_id IN ({ph})) "
                    f"AND rel_type IN ('contradicts', 'reframes') LIMIT 12",
                    [*direct_cids, *direct_cids],
                ).fetchall()
                peer_rel: list[tuple[str, str]] = []
                seen_peers: set[str] = set()
                for er in erows:
                    rel_t = str(er["rel_type"] or "").strip().lower()
                    for cid in (er["from_cluster_id"], er["to_cluster_id"]):
                        if cid and cid not in dset and cid not in seen_peers:
                            seen_peers.add(cid)
                            peer_rel.append((cid, rel_t))
                if peer_rel:
                    precs = nre._fetch_clusters(conn, [p[0] for p in peer_rel])
                    for pid, rel_t in peer_rel:
                        prec = precs.get(pid)
                        if not prec or pid in seen_ids:
                            continue
                        if audience == "off_prem" and int(prec.get("compartment_rk", 0)) != 0:
                            continue
                        if not _passes_ambient_policy(prec, clean_lower):
                            continue
                        p_plane = str(prec.get("plane") or "")
                        p_role = str(prec.get("epistemic_role") or "normal").strip().lower()
                        if p_plane not in ("P2", "P0"):
                            continue
                        if p_role in {"standing_hold", "watch_trigger", "contrary"}:
                            bt_cont = _to_cand({**prec, "epistemic_role": p_role, "excess_z": 0.6})
                            break
                        if rel_t == "contradicts" and p_plane == "P2" and p_role not in {"hunch_or_scent", "anomaly_or_tell", "working_hypothesis", "liminal"}:
                            bt_cont = _to_cand({**prec, "epistemic_role": "contrary", "excess_z": 0.6})
                            break
            except Exception:
                pass

        se_groups = []
        for gb in group_bundles:
            cids_g = [h["cluster_id"] for h in gb["hits"]]
            l_dir, c_shared, edge_pairs = _compute_portable_edge_metrics(conn, cids_g, mode=gb["mode"])
            cands_g = [_to_cand(h) for h in gb["hits"]]
            om_g = organ_meta_map.get(gb["organ_id"], {}) if gb["organ_id"] else {}
            se_groups.append(
                nse.GroupInput(
                    plane=gb["plane"],
                    organ_id=gb["organ_id"],
                    organ_meta=om_g,
                    candidates=cands_g,
                    mode=gb["mode"],
                    vectors=gb["vectors"],
                    hubness_r=gb["hubness_r"],  # Portable Gear-1 in-RAM semantic bond confirmation!
                    L_graph=len(edge_pairs),
                    graph_edge_pairs=edge_pairs,
                    L_dir=l_dir,
                    C_shared=c_shared,
                    mu_bg=gb["mu_bg"],
                    sigma_bg=gb["sigma_bg"],
                    row_count=gb["row_count"],
                    tau_csls=gb["tau_csls"],
                    tau_bond=gb["tau_bond"],
                )
            )

        se_res = nse.render_soft_eyes(
            se_groups,
            seen_unit_ids=seen_ids,
            cooldowns=cooldowns,
            turn=turn,
            breakthrough_contrary=bt_cont,
            cli_resolver_footer=_resolve_portable_cli_footer(),
            active_organs_prev=active_organs_prev,
            query_hint=_build_query_hint(terms, high_spec),
        )
    finally:
        conn.close()

    whisper = se_res.whisper_text

    # Persist conversation turn + pruned cooldowns BEFORE early return on cooled silence (`P4-D2`)!
    for cid_add in se_res.seen_unit_ids_add:
        seen_ids.add(cid_add)
    for k_cd in se_res.cooldown_keys_add:
        cooldowns[str(k_cd)] = turn
    prev_nbs = [
        ent for ent in (cooldowns.get("__neighborhoods__") or [])
        if isinstance(ent, dict) and (turn - int(ent.get("turn", -999))) < COOLDOWN_TURNS
    ]
    if se_res.neighborhood_cooldowns_add:
        prev_nbs.extend(se_res.neighborhood_cooldowns_add)
    if prev_nbs or "__neighborhoods__" in cooldowns:
        cooldowns["__neighborhoods__"] = prev_nbs[-24:]

    conv_state["turn"] = turn
    conv_state["last_prompt_hash"] = prompt_hash
    conv_state["seen_unit_ids"] = list(seen_ids)[-MAX_SEEN_IDS:]
    conv_state["cooldowns"] = cooldowns
    conv_state["active_organs_prev"] = sorted(se_res.active_organs_now)
    conv_state.setdefault("engaged_organs", {})
    if q_vec is not None:
        try:
            import base64  # noqa: WPS433

            prev_b64 = str(conv_state.get("field_centroid_b64") or "")
            if prev_b64:
                raw_old = base64.b64decode(prev_b64)
                if len(raw_old) == len(q_vec) * 4:
                    old_c = struct.unpack(f"<{len(q_vec)}f", raw_old)
                    ema = [0.65 * o + 0.35 * n for o, n in zip(old_c, q_vec)]
                else:
                    ema = list(q_vec)
            else:
                ema = list(q_vec)
            en = math.sqrt(sum(x * x for x in ema))
            if en > 1e-12:
                ema = [x / en for x in ema]
            conv_state["field_centroid_b64"] = base64.b64encode(struct.pack(f"<{len(ema)}f", *ema)).decode("ascii")
        except Exception:
            pass
    if not disable_state and (whisper or (conv_id and os.path.isfile(conv_state_path))):
        _save_state(conv_state_path, conv_state)

    if not whisper:
        if not disable_state:
            _log_portable_telemetry(
                estate_root_str,
                audience,
                conv_id,
                retrieval_mode,
                (time.perf_counter() - t0) * 1000.0,
                "SILENT",
                [],
                silent_reason="cooled_or_suppressed",
            )
        return {}

    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    if not disable_state:
        _log_portable_telemetry(
            estate_root_str,
            audience,
            conv_id,
            retrieval_mode,
            elapsed_ms,
            se_res.composite_posture,
            se_res.emitted_records,
        )
    meta = {
        "retrieval_mode": retrieval_mode,
        "fallback_used": fallback_used,
        "posture": se_res.composite_posture,
        "group_postures": se_res.group_postures,
        "elapsed_ms": elapsed_ms,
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
            disable_state=bool(opts["no_state"]),
        )
        print(json.dumps(out, ensure_ascii=False))
        return 0
    except Exception:
        # Strict fail-open: never break or stall a host turn
        print("{}")
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
