#!/usr/bin/env python3
"""NovaRAG Soft-Eyes Attention Geometry & Wire Renderer (`novarag_soft_eyes.py`).

Canonical authoring master:
  skills/nova-operations/scripts/novarag_soft_eyes.py
Mirrored byte-identically into sovereign native estates:
  integrations/novarag/novarag_soft_eyes.py

Hard Architecture & Purity Invariants (`Q-4`, `Q-5`, `Q-6`, `Q-9`, `ARCH2-03`, `ARCH2-05`, `OBS-2`):
- 100% pure Python 3.10+ stdlib ONLY (`dataclasses`, `math`, `re`, `typing`):
  ZERO `sqlite3`, ZERO `numpy`, ZERO `loom_rag`, ZERO `novarag_organs`, ZERO HTTP/socket/subprocess!
- Strictly lazy-imported by BOTH sovereign native and portable `novarag_hook.py` ONLY AFTER all early-exit
  gates AND ONLY when `>= 1` hit cleared calibrated Stage-1 gates (`ARCH2-07`).
- Total 2x2 Dominance x Coherence partition over every group with `|H| >= 1`:
    1. `P_canopy` `ORGAN_GLOW` (`|H_organ| >= 2` OR `any(leaf_mass >= 15)`)
    2. Coherent band (`|H| >= 3` and `coherent`) -> `ANCHOR+CHORUS` if `dominant` else `DRIFT`
    3. Divergent `FORK` (`not dominant`, 2-3 distinct choices meeting margin & divergence gates)
    4. Deterministic fallback -> `SHARP` (`1-3` needles, NEVER padded!); `|H| == 0` -> `SILENT`.
- Portable Gear-1 parity (`ARCH2-03`): computes in-RAM semantic CSLS bonds (`<= 28` pairs, `<0.05 ms`)
  whenever `vectors` + `hubness_r` are supplied on shards without `precomputed_bonds`, deduplicated
  against `graph_edge_pairs`.
- Convergence-Before-`seen_unit_ids` (`OBS-2`): Stage-2 classification runs over ALL post-`source_key`-dedup
  calibrated survivors BEFORE `seen_unit_ids` filters focal lines.
- Anti-nagging `neighborhood_key = (organ_id, sorted_top_2)` cooldown with `Jaccard >= 0.5` (`ARCH2-03`):
  emitting a `DRIFT`/`ORGAN_GLOW` scent cools ONLY its `neighborhood_key` (NEVER adding unshown peers
  to `seen_unit_ids`), while a topic shift inside the same organ breaks through immediately!
- Exact header+footer-inclusive budgets (`520/580/780` chars; `140/155/210` tokens; `<=3/5` content lines),
  zero raw `->` shell arrows, zero telemetry chrome, zero titles chopped `< 36` chars, exact verbatim
  `drill_token`, and single CLI resolver footer ONLY when `drill:` or `engage:` appears.
"""
from __future__ import annotations

from dataclasses import dataclass, field
import math
import re
from typing import Any

# Hard wire budgets (entire emitted string INCLUDING header + optional CLI footer!)
BUDGETS: dict[str, tuple[int, int, int]] = {
    # posture: (max_content_lines, max_chars, max_tokens)
    "SHARP": (3, 520, 140),
    "FORK": (3, 520, 140),
    "ANCHOR+CHORUS": (3, 580, 155),
    "DRIFT": (5, 780, 210),
    "HYBRID": (5, 780, 210),
}

COOLDOWN_TURNS = 3
MIN_TITLE_CHARS = 36
MAX_GROUP_CANDIDATES = 8

# Explicit epistemic role taxonomy (backward-compatible superset of v2.0 4-role set)
VALID_EPISTEMIC_ROLES: frozenset[str] = frozenset(
    {
        "normal",
        "raw_trace",
        "anomaly_or_tell",
        "hunch_or_scent",
        "taste_or_opinion",
        "working_hypothesis",
        "derived_wisdom",
        "liminal",
        "rationale",
        "contrary",
        "watch_trigger",
        "standing_hold",
    }
)
# Strictly reserved for `⚡ Watch:` foveal tripwire (ONLY on P2/P0 operational guardrails — NEVER P3 media or unverified hunches!)
TRIPWIRE_ROLES: frozenset[str] = frozenset({"standing_hold", "watch_trigger", "contrary"})
TENTATIVE_ROLES: frozenset[str] = frozenset({"hunch_or_scent", "anomaly_or_tell", "working_hypothesis"})


def _epistemic_bullet(cand: CandidateSignal, role: str, default_bullet: str) -> str:
    """Attach subtle epistemic texture to focal cues so hunches, hypotheses, anomalies, and taste never impersonate settled holds."""
    if role in ("capability", "fork_choice"):
        return default_bullet
    er = str(cand.epistemic_role or "normal").strip().lower()
    if er == "hunch_or_scent":
        return "~ Hunch: "
    if er == "anomaly_or_tell":
        return "~ Anomaly: "
    if er == "working_hypothesis":
        return "~ Hypothesis: "
    if er == "liminal":
        return "~ Liminal: "
    if er == "taste_or_opinion":
        return "· Taste: "
    return default_bullet


def _is_suppressed_liminal(cand: CandidateSignal) -> bool:
    """Enforce N=1 liminal poise: zero proactive focal, DRIFT voting, or scent leakage unless explicitly mentioned."""
    return str(cand.epistemic_role or "").strip().lower() == "liminal" and not bool(cand.explicitly_mentioned)


def _filter_group_liminals(grp: GroupInput) -> GroupInput:
    """Strip unmentioned liminal candidates BEFORE Stage-2 classification while preserving index-aligned geometry."""
    cands = grp.candidates
    if not cands or not any(_is_suppressed_liminal(c) for c in cands):
        return grp
    keep = [i for i, c in enumerate(cands) if not _is_suppressed_liminal(c)]
    idx_map = {old_i: new_i for new_i, old_i in enumerate(keep)}
    new_vecs = [grp.vectors[i] for i in keep] if grp.vectors is not None and len(grp.vectors) == len(cands) else None
    new_hub = [grp.hubness_r[i] for i in keep] if grp.hubness_r is not None and len(grp.hubness_r) == len(cands) else None
    new_pcos = (
        [[grp.pairwise_cos[i][j] for j in keep] for i in keep]
        if grp.pairwise_cos is not None and len(grp.pairwise_cos) == len(cands)
        else None
    )
    new_edges: set[tuple[int, int]] | None = None
    new_l_graph = grp.L_graph
    if grp.graph_edge_pairs is not None:
        new_edges = set()
        for a, b in grp.graph_edge_pairs:
            if a in idx_map and b in idx_map:
                na, nb = idx_map[a], idx_map[b]
                if na != nb:
                    new_edges.add((min(na, nb), max(na, nb)))
        new_l_graph = len(new_edges)
    return GroupInput(
        plane=grp.plane,
        organ_id=grp.organ_id,
        organ_meta=grp.organ_meta,
        candidates=[cands[i] for i in keep],
        mode=grp.mode,
        vectors=new_vecs,
        pairwise_cos=new_pcos,
        hubness_r=new_hub,
        L_graph=new_l_graph,
        graph_edge_pairs=new_edges,
        L_dir=grp.L_dir if grp.graph_edge_pairs is None else len(new_edges or set()),
        C_shared=grp.C_shared,
        mu_bg=grp.mu_bg,
        sigma_bg=grp.sigma_bg,
        row_count=grp.row_count,
        tau_csls=grp.tau_csls,
        tau_bond=grp.tau_bond,
    )

_TITLE_BADGE_SUFFIX_RE = re.compile(r"(?:\s*\[[^\]]+\])+\s*$")
_PREFIX_NOISE_RE = re.compile(
    r"^(?:Skill|MCP Server|Working Phial|MIND Faculty Core|Store Doorway|Lucerna Canopy|Lucerna Collection|"
    r"Dunbar Rolodex|Organ City Gate|Sidecar|Integration)\s*:\s*",
    re.I,
)
_QUERY_SAFE_RE = re.compile(r"[^A-Za-z0-9 _/+.-]+")


# ---------------------------------------------------------------------------
# Public Pinned Data Contracts (`OBS-2`)
# ---------------------------------------------------------------------------

@dataclass
class CandidateSignal:
    cluster_id: str
    source_key: str
    plane: str
    organ_id: str
    brain_label: str
    unit_noun: str
    title: str
    source_title: str = ""
    source_channel: str = ""
    facet_label: str = ""
    leaf_mass: int = 0
    epistemic_role: str = "normal"
    ambient_policy: str = "proactive"
    explicitly_mentioned: bool = False
    excess_score: float = 0.0
    csls_score: float = 0.0
    z_score: float = 0.0
    bm25_norm: float = 0.0
    ref_handle: str = ""
    drill_token: str = ""
    engage_handle: str = ""
    open_tokens: list[str] = field(default_factory=list)
    parent_doorway_id: str = ""
    # Optional advisory metadata (never leaks raw telemetry chrome onto wire)
    stale_source: bool = False
    status_badge: str = ""
    native_locator: str = ""
    invoke_handle: str = ""
    compartment_rk: int = 0


@dataclass
class GroupInput:
    plane: str
    organ_id: str = ""
    organ_meta: dict[str, Any] = field(default_factory=dict)
    candidates: list[CandidateSignal] = field(default_factory=list)
    mode: str = "vector"  # "vector" | "lexical"
    vectors: list[list[float]] | None = None
    pairwise_cos: list[list[float]] | None = None
    hubness_r: list[float] | None = None
    L_graph: int = 0
    graph_edge_pairs: set[tuple[int, int]] | None = None
    L_dir: int = 0
    C_shared: int = 0
    mu_bg: float = 0.0
    sigma_bg: float = 0.0
    row_count: int = 0
    tau_csls: float = 0.25
    tau_bond: float = 0.28


@dataclass
class GroupClassification:
    plane: str
    organ_id: str
    organ_meta: dict[str, Any]
    posture: str  # SILENT | SHARP | FORK | ANCHOR+CHORUS | DRIFT | ORGAN_GLOW
    dominant: bool
    coherent: bool
    z_coh: float
    l_graph_eff: int
    lead_excess: float
    organ_glow: bool
    leaf_mass_total: int
    neighborhood_key: tuple[str, tuple[str, ...]]
    candidates: list[CandidateSignal]
    fork_choices: list[CandidateSignal] = field(default_factory=list)


@dataclass
class SoftEyesResult:
    whisper_text: str
    composite_posture: str  # SILENT | SHARP | FORK | ANCHOR+CHORUS | DRIFT | HYBRID
    emitted_records: list[dict[str, Any]] = field(default_factory=list)
    seen_unit_ids_add: list[str] = field(default_factory=list)
    cooldown_keys_add: list[str] = field(default_factory=list)
    neighborhood_cooldowns_add: list[dict[str, Any]] = field(default_factory=list)
    active_organs_now: set[str] = field(default_factory=set)
    group_postures: dict[str, str] = field(default_factory=dict)


# ---------------------------------------------------------------------------
# Pure Math & Dedup Helpers
# ---------------------------------------------------------------------------

def _est_tokens(text: str) -> int:
    if not text:
        return 0
    return max(len(text.split()), (len(text) + 3) // 4)


def clean_display_title(raw: str) -> str:
    t = _TITLE_BADGE_SUFFIX_RE.sub("", str(raw or "").strip()).strip()
    t = _PREFIX_NOISE_RE.sub("", t).strip()
    t = re.sub(r"\s+", " ", t)
    return t or str(raw or "").strip()


def derive_facet_label(cand: CandidateSignal, max_len: int = 28) -> str:
    raw = str(cand.facet_label or "").strip() or clean_display_title(cand.title)
    # Strip trailing parentheticals like `(AI/ML Research Reserve)` for compact peer facets
    raw = re.sub(r"\s*\([^)]{3,40}\)\s*$", "", raw).strip()
    if " · " in raw:
        # e.g. `Ridge VI · Silicon Co-Design` -> keep the descriptive half cleanly without colliding with ` · ` separator
        parts = [p.strip() for p in raw.split(" · ") if p.strip()]
        raw = parts[1] if (len(parts) >= 2 and len(parts[1]) >= 8) else " - ".join(parts)
    if " — " in raw and len(raw) > max_len:
        raw = raw.split(" — ", 1)[0].strip()
    elif ": " in raw and len(raw) > max_len:
        raw = raw.split(": ", 1)[1].strip()
    if len(raw) > max_len:
        cut = raw[: max_len - 1].rsplit(" ", 1)[0]
        cut = re.sub(r"(?:\s+(?:&|and|or|of|for|the|to|in|on|with|vs\.?)|[,;:\-&/]+)+$", "", cut, flags=re.I).strip()
        raw = (cut if len(cut) >= 10 else raw[: max_len - 1].rstrip(" ,;:-&/")) + "…"
    return raw


def dedup_group_candidates(
    candidates: list[CandidateSignal],
    *,
    vectors: list[list[float]] | None = None,
    pairwise_cos: list[list[float]] | None = None,
    hubness_r: list[float] | None = None,
    graph_edge_pairs: set[tuple[int, int]] | None = None,
    max_items: int = MAX_GROUP_CANDIDATES,
) -> tuple[
    list[CandidateSignal],
    list[list[float]] | None,
    list[list[float]] | None,
    list[float] | None,
    set[tuple[int, int]] | None,
]:
    """Deduplicate surviving candidates strictly by `source_key` (keeping <=1 cluster per doc/video)."""
    keep_idx: list[int] = []
    seen_sources: set[str] = set()
    for idx, c in enumerate(candidates):
        skey = (c.source_key or c.cluster_id).strip().lower()
        if skey in seen_sources:
            continue
        seen_sources.add(skey)
        keep_idx.append(idx)
        if len(keep_idx) >= max_items:
            break

    out_c = [candidates[i] for i in keep_idx]
    out_v = [vectors[i] for i in keep_idx] if (vectors is not None and len(vectors) == len(candidates)) else None
    out_r = [hubness_r[i] for i in keep_idx] if (hubness_r is not None and len(hubness_r) == len(candidates)) else None
    out_cos: list[list[float]] | None = None
    if pairwise_cos is not None and len(pairwise_cos) == len(candidates):
        out_cos = [[float(pairwise_cos[i][j]) for j in keep_idx] for i in keep_idx]
    out_edges: set[tuple[int, int]] | None = None
    if graph_edge_pairs is not None:
        old_to_new = {old: new for new, old in enumerate(keep_idx)}
        remapped: set[tuple[int, int]] = set()
        for a, b in graph_edge_pairs:
            if a in old_to_new and b in old_to_new:
                na, nb = old_to_new[a], old_to_new[b]
                if na != nb:
                    remapped.add((min(na, nb), max(na, nb)))
        out_edges = remapped
    return out_c, out_v, out_cos, out_r, out_edges


def _compute_pairwise_cos(
    m: int,
    vectors: list[list[float]] | None,
    pairwise_cos: list[list[float]] | None,
) -> list[list[float]] | None:
    if pairwise_cos is not None and len(pairwise_cos) >= m:
        return [[float(pairwise_cos[i][j]) for j in range(m)] for i in range(m)]
    if vectors is None or len(vectors) < m:
        return None
    # L2-normalize defensively once
    normed: list[list[float]] = []
    for i in range(m):
        v = vectors[i]
        nrm = math.sqrt(sum(x * x for x in v))
        if nrm > 1e-12:
            normed.append([x / nrm for x in v])
        else:
            normed.append([0.0] * len(v))
    mat = [[1.0 if i == j else 0.0 for j in range(m)] for i in range(m)]
    for i in range(m):
        vi = normed[i]
        for j in range(i + 1, m):
            dot = sum(a * b for a, b in zip(vi, normed[j]))
            mat[i][j] = dot
            mat[j][i] = dot
    return mat


def compute_neighborhood_key(organ_id: str, candidates: list[CandidateSignal]) -> tuple[str, tuple[str, ...]]:
    """Pin `neighborhood_key = (organ_id, sorted_top_2_source_keys_or_canopy_ids)` (`ARCH2-03`)."""
    keys: list[str] = []
    seen: set[str] = set()
    for c in candidates:
        k = (c.source_key or c.cluster_id).strip().lower()
        if k and k not in seen:
            seen.add(k)
            keys.append(k)
            if len(keys) >= 2:
                break
    return (organ_id or "", tuple(sorted(keys)))


def neighborhood_is_cooled(
    nkey: tuple[str, tuple[str, ...]],
    cooldowns: dict[str, Any],
    turn: int,
) -> bool:
    """Check 3-turn cooldown via `Jaccard(current_keys, cooled_keys) >= 0.5` on same `organ_id` (`ARCH2-03`)."""
    oid, cur_keys = nkey
    cur_set = set(cur_keys)
    if not cur_set:
        return False
    entries = cooldowns.get("__neighborhoods__")
    if not isinstance(entries, list):
        return False
    for ent in entries:
        if not isinstance(ent, dict):
            continue
        if str(ent.get("organ_id") or "") != oid:
            continue
        prev_turn = int(ent.get("turn", -999))
        if (turn - prev_turn) >= COOLDOWN_TURNS:
            continue
        prev_set = {str(x).strip().lower() for x in (ent.get("keys") or []) if str(x).strip()}
        if not prev_set:
            continue
        union = cur_set | prev_set
        jacc = len(cur_set & prev_set) / float(len(union)) if union else 0.0
        if jacc >= 0.5:
            return True
    return False


# ---------------------------------------------------------------------------
# Stage 2 — Total 2x2 Dominance x Coherence Group Classifier (`B-1`, `B-3`, `ARCH2-03`)
# ---------------------------------------------------------------------------

def classify_group(grp: GroupInput) -> GroupClassification:
    """Classify one `(plane, organ_id)` group over ALL calibrated survivors BEFORE `seen_unit_ids` (`OBS-2`)."""
    H, vecs, pcos_in, r_t, edge_pairs = dedup_group_candidates(
        grp.candidates,
        vectors=grp.vectors,
        pairwise_cos=grp.pairwise_cos,
        hubness_r=grp.hubness_r,
        graph_edge_pairs=grp.graph_edge_pairs,
    )
    m = len(H)
    oid = str(grp.organ_id or "")
    nkey = compute_neighborhood_key(oid, H)
    if m == 0:
        return GroupClassification(
            plane=grp.plane,
            organ_id=oid,
            organ_meta=dict(grp.organ_meta or {}),
            posture="SILENT",
            dominant=False,
            coherent=False,
            z_coh=0.0,
            l_graph_eff=0,
            lead_excess=0.0,
            organ_glow=False,
            leaf_mass_total=0,
            neighborhood_key=nkey,
            candidates=[],
        )

    lead_excess = float(H[0].excess_score)
    leaf_total = sum(max(0, int(c.leaf_mass or 0)) for c in H)
    pcos = _compute_pairwise_cos(m, vecs, pcos_in) if grp.mode == "vector" else None

    z_coh = 0.0
    l_graph_eff = int(grp.L_graph)
    if grp.mode == "vector":
        dominant = (
            m == 1
            or (float(H[0].z_score) - float(H[1].z_score)) >= 2.0
            or (float(H[0].csls_score) - float(H[1].csls_score)) >= 0.14
        )
        # Directional angular coherence rho_w and Z_coh (`ARCH2-03`)
        if m >= 2 and pcos is not None:
            raw_w = [max(0.01, float(c.csls_score) - float(grp.tau_csls) + 0.02) for c in H]
            w_sum = sum(raw_w) or 1.0
            w = [x / w_sum for x in raw_w]
            sum_w2 = sum(wi * wi for wi in w)
            # Exact R^2 = sum_i w_i^2 + 2 * sum_{i<j} w_i w_j cos(i, j)
            r2 = sum_w2
            for i in range(m):
                wi = w[i]
                for j in range(i + 1, m):
                    r2 += 2.0 * wi * w[j] * pcos[i][j]
            denom = 1.0 - sum_w2
            rho_w = (r2 - sum_w2) / denom if denom > 1e-9 else 0.0
            if int(grp.row_count) < 3 or (float(grp.mu_bg) == 0.0 and float(grp.sigma_bg) <= 0.0):
                z_coh = 0.0
            else:
                z_coh = (rho_w - float(grp.mu_bg)) / max(float(grp.sigma_bg), 0.02)

        # Portable Gear-1 in-RAM semantic bond confirmation (`<=28` pairs, `<0.05 ms`, `ARCH2-03`)!
        combined_pairs: set[tuple[int, int]] = set(edge_pairs or set())
        if pcos is not None and r_t is not None and len(r_t) >= m:
            for i in range(m):
                for j in range(i + 1, m):
                    c_ij = pcos[i][j]
                    csls_sym = max(2.0 * c_ij - float(r_t[j]), 2.0 * c_ij - float(r_t[i]))
                    if csls_sym >= float(grp.tau_bond):
                        combined_pairs.add((i, j))
        l_graph_eff = max(int(grp.L_graph), len(combined_pairs))
        coherent = (m >= 3) and (
            (z_coh >= 1.0 and l_graph_eff >= 2) or (z_coh >= 1.8 and l_graph_eff >= 1)
        )
    else:
        # Gear 2 / Portable `instant` parity (zero vectors!)
        b0 = max(1e-6, float(H[0].bm25_norm))
        b1 = max(0.0, float(H[1].bm25_norm)) if m >= 2 else 0.0
        dominant = (m == 1) or (b1 <= 1e-6) or ((b0 / b1) >= 1.5)
        coherent = (m >= 3) and (int(grp.L_dir) >= 1 or int(grp.C_shared) >= 2)

    # ---- Exact Total Partition Over Every Group With |H| >= 1 (`B-1`, `B-3`) ----
    # 1. P_canopy Organ Glow
    if grp.plane == "P_canopy" and (m >= 2 or any(int(c.leaf_mass or 0) >= 15 for c in H)):
        return GroupClassification(
            plane=grp.plane,
            organ_id=oid,
            organ_meta=dict(grp.organ_meta or {}),
            posture="ORGAN_GLOW",
            dominant=dominant,
            coherent=coherent,
            z_coh=round(z_coh, 4),
            l_graph_eff=l_graph_eff,
            lead_excess=lead_excess,
            organ_glow=True,
            leaf_mass_total=leaf_total,
            neighborhood_key=nkey,
            candidates=H,
        )

    # 2. Coherent Band -> ANCHOR+CHORUS or DRIFT (P1/P0 NEVER enter DRIFT; fall through to FORK/SHARP!)
    if m >= 3 and coherent:
        if dominant:
            return GroupClassification(
                plane=grp.plane,
                organ_id=oid,
                organ_meta=dict(grp.organ_meta or {}),
                posture="ANCHOR+CHORUS",
                dominant=True,
                coherent=True,
                z_coh=round(z_coh, 4),
                l_graph_eff=l_graph_eff,
                lead_excess=lead_excess,
                organ_glow=False,
                leaf_mass_total=leaf_total,
                neighborhood_key=nkey,
                candidates=H,
            )
        if grp.plane in ("P2", "P3"):
            return GroupClassification(
                plane=grp.plane,
                organ_id=oid,
                organ_meta=dict(grp.organ_meta or {}),
                posture="DRIFT",
                dominant=False,
                coherent=True,
                z_coh=round(z_coh, 4),
                l_graph_eff=l_graph_eff,
                lead_excess=lead_excess,
                organ_glow=False,
                leaf_mass_total=leaf_total,
                neighborhood_key=nkey,
                candidates=H,
            )

    # 3. Divergent Fork Band -> FORK (2-3 genuinely distinct choices breaking 1-per-plane lock!)
    if (not dominant) and m >= 2:
        fork_idxs = [0]
        b0 = max(1e-6, float(H[0].bm25_norm))
        # Plane-calibrated distinctness ceiling: preserves exact 0.55 on P2/P3/uncalibrated shards,
        # while adapting to high-mean P1/P0 skill/doorway planes where random mu_bg > 0.55!
        max_fork_cos = (
            min(0.80, max(0.55, float(grp.mu_bg) + 1.65 * max(float(grp.sigma_bg), 0.02)))
            if float(grp.mu_bg) > 0.0
            else 0.55
        )
        for j in range(1, m):
            if len(fork_idxs) >= 3:
                break
            if grp.mode == "vector":
                margin_ok = (float(H[0].z_score) - float(H[j].z_score)) <= 1.2
                if not margin_ok:
                    continue
                if pcos is not None:
                    if any(pcos[k][j] >= max_fork_cos for k in fork_idxs):
                        continue
            else:
                bj = max(1e-6, float(H[j].bm25_norm))
                if (b0 / bj) > 1.35:
                    continue
                if edge_pairs is not None:
                    if any((min(k, j), max(k, j)) in edge_pairs for k in fork_idxs):
                        continue
                if int(grp.L_dir) > 0 and edge_pairs is None:
                    continue
            fork_idxs.append(j)
        if len(fork_idxs) >= 2:
            return GroupClassification(
                plane=grp.plane,
                organ_id=oid,
                organ_meta=dict(grp.organ_meta or {}),
                posture="FORK",
                dominant=False,
                coherent=False,
                z_coh=round(z_coh, 4),
                l_graph_eff=l_graph_eff,
                lead_excess=lead_excess,
                organ_glow=False,
                leaf_mass_total=leaf_total,
                neighborhood_key=nkey,
                candidates=H,
                fork_choices=[H[i] for i in fork_idxs],
            )

    # 4. Deterministic Fallback -> SHARP (zero dead zones!)
    return GroupClassification(
        plane=grp.plane,
        organ_id=oid,
        organ_meta=dict(grp.organ_meta or {}),
        posture="SHARP",
        dominant=dominant,
        coherent=coherent,
        z_coh=round(z_coh, 4),
        l_graph_eff=l_graph_eff,
        lead_excess=lead_excess,
        organ_glow=False,
        leaf_mass_total=leaf_total,
        neighborhood_key=nkey,
        candidates=H,
    )


# ---------------------------------------------------------------------------
# Non-Imperative Wire Formatting & Exact Budget Accounting (`Q-4`, `Q-6`, `ARCH2-05`)
# ---------------------------------------------------------------------------

def _sanitize_engage_query(raw: str, max_len: int = 34) -> str:
    s = _QUERY_SAFE_RE.sub(" ", str(raw or "")).strip()
    s = re.sub(r"\s+", " ", s)
    if len(s) > max_len:
        s = s[:max_len].rsplit(" ", 1)[0].strip() or s[:max_len].strip()
    return s or "overview"


def _candidate_locator_suffix(cand: CandidateSignal) -> tuple[str, bool]:
    """Return `(suffix_str, needs_cli_footer)` strictly using `ref:` / `drill:` / `engage:` (ZERO `->` arrows!)."""
    if cand.ref_handle:
        return f" · ref: {cand.ref_handle}", False
    if cand.drill_token:
        return f" · drill: {cand.drill_token}", True
    if cand.engage_handle:
        return f" · engage: {cand.engage_handle}", True
    return f" · drill: {cand.cluster_id}", True


def _fit_title_for_budget(title: str, avail: int) -> str | None:
    """Return fitted title respecting `MIN_TITLE_CHARS` (36) whenever the original title is >=36 chars."""
    t = clean_display_title(title)
    if len(t) <= avail:
        return t
    min_req = min(len(t), MIN_TITLE_CHARS)
    if avail < min_req:
        return None
    cut = t[: max(1, avail - 1)].rsplit(" ", 1)[0].rstrip(",;:- ")
    if len(cut) < min_req - 1:
        cut = t[: max(1, avail - 1)].rstrip()
    return cut + "…"


def _format_focal_line(
    cand: CandidateSignal,
    *,
    bullet: str,
    max_chars: int,
    chorus_peers: list[CandidateSignal] | None = None,
    include_source_ctx: bool = True,
) -> tuple[str | None, bool]:
    """Render one focal anchor / fork choice / watch line strictly within `max_chars` without chopping titles <36."""
    suffix, needs_cli = _candidate_locator_suffix(cand)
    stale_tag = " [edited]" if cand.stale_source else ""
    title = clean_display_title(cand.title)

    # Optional context parenthetical (e.g. `(YouTube-Brain · 3Blue1Brown)`)
    ctx_str = ""
    if include_source_ctx and (cand.brain_label or cand.source_channel):
        parts = [p for p in (cand.brain_label, cand.source_channel) if p]
        # Avoid repeating brain label if already inside title
        if parts and parts[0].lower() not in title.lower():
            ctx_str = f" ({' · '.join(parts)})"

    # Optional inline chorus suffix for ANCHOR+CHORUS
    chorus_options: list[str] = [""]
    if chorus_peers:
        noun = cand.unit_noun or "peers"
        facets = []
        seen_f: set[str] = {title.lower()}
        for peer in chorus_peers:
            fl = derive_facet_label(peer, max_len=24)
            if fl and fl.lower() not in seen_f:
                seen_f.add(fl.lower())
                facets.append(fl)
            if len(facets) >= 3:
                break
        n_peers = len(chorus_peers)
        # Try 3 facets -> 2 facets -> 1 facet -> count only (dropping facets BEFORE shortening title!)
        chorus_options = []
        for k in range(len(facets), 0, -1):
            chorus_options.append(f" (+{n_peers} aligned {noun}: {', '.join(facets[:k])})")
        chorus_options.append(f" (+{n_peers} aligned {noun})")
        chorus_options.append("")

    # Try keeping full context + chorus first, then drop context, then trim chorus, preserving title >= 36!
    ctx_variants = [ctx_str, ""] if ctx_str else [""]
    for ch_str in chorus_options:
        for cx in ctx_variants:
            fixed_len = len(bullet) + len(cx) + len(stale_tag) + len(ch_str) + len(suffix)
            avail_t = max_chars - fixed_len
            fitted = _fit_title_for_budget(title, avail_t)
            if fitted is not None:
                return f"{bullet}{fitted}{cx}{stale_tag}{ch_str}{suffix}", needs_cli
    return None, False


def _format_scent_line(
    gc: GroupClassification,
    *,
    max_chars: int,
    query_hint: str,
    exclude_cids: set[str] | None = None,
) -> tuple[str | None, bool, str, CandidateSignal]:
    """Render one directional Soft-Eyes scent trail (`~ <BrainLabel> (...): Facet A · Facet B · engage: ...`)."""
    meta = gc.organ_meta or {}
    excl = exclude_cids or set()
    usable = [c for c in gc.candidates if c.cluster_id not in excl] or gc.candidates
    c0 = usable[0]
    oid = gc.organ_id or c0.organ_id
    fallback_brain = (
        "Capabilities" if gc.plane == "P1"
        else ("Doorways" if gc.plane == "P0" else "Working Memory")
    )
    brain = str(meta.get("brain_label") or c0.brain_label or (oid.replace("_", " ").title() if oid else fallback_brain))
    dname = str(meta.get("display_name") or (oid.replace("_", " ").title() if oid else ""))
    noun = str(meta.get("unit_noun") or c0.unit_noun or ("ridges" if gc.plane == "P_canopy" else "notes"))
    m = len(usable)

    if oid:
        eq_hint = _sanitize_engage_query(query_hint or derive_facet_label(c0, 30), max_len=30)
        engage_val = f'{oid} "{eq_hint}"'
        suffix = f" · engage: {engage_val}"
        needs_cli = True
    else:
        suffix, needs_cli = _candidate_locator_suffix(c0)
        engage_val = ""

    # Header inside line: e.g. `~ Papers-Brain (Lucerna · 3 glowing ridges, 47 papers): `
    if gc.organ_glow:
        mass_part = f", {gc.leaf_mass_total} papers" if (oid == "lucerna" and gc.leaf_mass_total > 0) else (
            f", {gc.leaf_mass_total} items" if gc.leaf_mass_total >= 10 else ""
        )
        cnt_lbl = f"{m} glowing {noun}{mass_part}" if m > 1 else f"1 glowing {noun.rstrip('s')}{mass_part}"
        head_full = f"~ {brain} ({dname} · {cnt_lbl}): " if (dname and dname.lower() != brain.lower()) else f"~ {brain} ({cnt_lbl}): "
        head_short = f"~ {brain} ({cnt_lbl}): "
    else:
        cnt_lbl = f"{m} aligned {noun}"
        head_full = f"~ {brain} ({dname} · {cnt_lbl}): " if (dname and dname.lower() != brain.lower()) else f"~ {brain} ({cnt_lbl}): "
        head_short = f"~ {brain} ({cnt_lbl}): "

    facets: list[str] = []
    seen_f: set[str] = set()
    for c in usable[:4]:
        fl = derive_facet_label(c, max_len=28)
        if fl and fl.lower() not in seen_f:
            seen_f.add(fl.lower())
            facets.append(fl)
        if len(facets) >= 3:
            break

    # Try 3 facets -> 2 facets -> 1 facet, and full header -> short header
    for head in (head_full, head_short):
        for k in range(len(facets), 0, -1):
            line = f"{head}{' · '.join(facets[:k])}{suffix}"
            if len(line) <= max_chars:
                return line, needs_cli, engage_val, c0
    # Minimal fallback keeping facet 1 >= min title
    if facets:
        avail = max_chars - len(head_short) - len(suffix)
        f0 = facets[0]
        if avail >= min(len(f0), 16):
            ft = f0 if len(f0) <= avail else (f0[: avail - 1].rstrip() + "…")
            return f"{head_short}{ft}{suffix}", needs_cli, engage_val, c0
    return None, False, engage_val, c0


def _posture_header(composite_posture: str, choice_count: int = 0) -> str:
    if composite_posture == "FORK":
        n = max(2, min(3, choice_count))
        return f"[SoftEyes · {n} choices · stay in flow; inspect before citing]"
    if composite_posture == "ANCHOR+CHORUS":
        return "[SoftEyes · anchor+chorus · stay in flow; inspect before citing]"
    if composite_posture in ("DRIFT", "HYBRID"):
        return "[SoftEyes · scent field · stay in flow; inspect before citing]"
    return "[SoftEyes · sharp · stay in flow; inspect before citing]"


def _record_for_telemetry(cand: CandidateSignal, role: str, *, engage_val: str = "") -> dict[str, Any]:
    toks = list(cand.open_tokens) if cand.open_tokens else []
    if cand.drill_token and cand.drill_token not in toks:
        toks.insert(0, cand.drill_token)
    if cand.ref_handle and cand.ref_handle not in toks:
        toks.append(cand.ref_handle)
    if engage_val and engage_val not in toks:
        toks.append(engage_val)
    return {
        "cluster_id": cand.cluster_id,
        "source_key": cand.source_key,
        "plane": cand.plane,
        "organ_id": cand.organ_id,
        "role": role,
        "epistemic_role": cand.epistemic_role,
        "title": clean_display_title(cand.title),
        "ref_handle": cand.ref_handle,
        "drill_token": cand.drill_token,
        "engage_handle": engage_val or cand.engage_handle,
        "parent_doorway_id": cand.parent_doorway_id,
        "locator": cand.native_locator,
        "open_tokens": toks[:6],
    }


# ---------------------------------------------------------------------------
# Stage 3 — Exact 5-Step Multi-Group Composite Arbitration (`Q-5`, `Q-4`, `Q-6`)
# ---------------------------------------------------------------------------

def render_soft_eyes(
    groups: list[GroupInput],
    *,
    seen_unit_ids: set[str],
    cooldowns: dict[str, Any],
    turn: int,
    breakthrough_contrary: CandidateSignal | None = None,
    breakthrough_p1: CandidateSignal | None = None,
    cli_resolver_footer: str = "",
    active_organs_prev: set[str] | None = None,
    query_hint: str = "",
) -> SoftEyesResult:
    """Run Stage-2 per-group geometry (pre-`seen_unit_ids`!) -> 5-step composite arbitration -> exact wire output."""
    _ = active_organs_prev  # Tracked symmetrically by caller & returned via `active_organs_now`

    def _focal_eligible(cand: CandidateSignal) -> bool:
        if not cand.cluster_id or cand.cluster_id in seen_unit_ids:
            return False
        # Liminal N=1 tells carry zero proactive focal/action voting weight unless explicitly mentioned
        if _is_suppressed_liminal(cand):
            return False
        is_bt = (cand.plane == "P1") or (cand.plane in ("P2", "P0") and cand.epistemic_role in TRIPWIRE_ROLES)
        if not is_bt:
            for k in (cand.source_key, cand.parent_doorway_id):
                if k and (turn - int(cooldowns.get(str(k), -999))) < COOLDOWN_TURNS:
                    return False
        return True

    def _watch_eligible(cand: CandidateSignal) -> bool:
        """Strictly enforce tripwire purity: ONLY P2/P0 standing holds, armed watch triggers, and verified P2 contrary scars."""
        if cand.plane not in ("P2", "P0"):
            return False
        if cand.epistemic_role not in TRIPWIRE_ROLES:
            return False
        return _focal_eligible(cand)

    # ---- Stage 2: Classify every group BEFORE `seen_unit_ids` focal filtering (`OBS-2`),
    #      stripping unmentioned liminal N=1 tells FIRST so they carry zero DRIFT/scent/action voting weight! ----
    classified: list[GroupClassification] = []
    group_postures: dict[str, str] = {}
    for g in groups:
        g_eff = _filter_group_liminals(g)
        gkey = f"{g_eff.plane}:{g_eff.organ_id}" if g_eff.organ_id else g_eff.plane
        if not g_eff.candidates:
            group_postures[gkey] = "SILENT"
            continue
        gc = classify_group(g_eff)
        group_postures[gkey] = gc.posture
        if gc.posture != "SILENT":
            classified.append(gc)

    if not classified and breakthrough_contrary is None and breakthrough_p1 is None:
        return SoftEyesResult(whisper_text="", composite_posture="SILENT", group_postures=group_postures)

    classified.sort(key=lambda g: (-g.lead_excess, -g.leaf_mass_total, g.plane, g.organ_id))

    # ---- Step (i): Protected Breakthroughs (`⚡ Watch:` + unseen `P1` capability) ----
    watch_cand: CandidateSignal | None = None
    if breakthrough_contrary is not None and _watch_eligible(breakthrough_contrary):
        watch_cand = breakthrough_contrary
    else:
        for gc in classified:
            for c in gc.candidates:
                if _watch_eligible(c):
                    watch_cand = c
                    break
            if watch_cand is not None:
                break

    p1_bt: CandidateSignal | None = None
    if breakthrough_p1 is not None and _focal_eligible(breakthrough_p1):
        p1_bt = breakthrough_p1
    else:
        for gc in classified:
            if gc.plane == "P1":
                for c in gc.candidates:
                    if _focal_eligible(c):
                        p1_bt = c
                        break
            if p1_bt is not None:
                break

    # Determine active groups: drop cooled DRIFT/ORGAN_GLOW BEFORE top_gc & Step (v) so cooled scents NEVER nag as SHARP!
    active_classified: list[GroupClassification] = []
    scent_groups: list[GroupClassification] = []
    for gc in classified:
        if gc.posture in ("DRIFT", "ORGAN_GLOW"):
            if not neighborhood_is_cooled(gc.neighborhood_key, cooldowns, turn):
                scent_groups.append(gc)
                active_classified.append(gc)
        else:
            active_classified.append(gc)
    scent_groups.sort(key=lambda g: (-g.lead_excess, -g.leaf_mass_total, g.organ_id))

    # Focal candidate pool (non-scent unseen leaders)
    top_gc = active_classified[0] if active_classified else None

    # ---- Select Composite Posture (Exact 5-Step Order `Q-5`) ----
    # If the #1 strongest group is a genuine P1 capability FORK strictly beating every scent group's lead_excess,
    # present the 2-3 distinct tool choices directly instead of burying Choice #2/#3 under a weaker background scent.
    top_fork_dominates = (
        top_gc is not None
        and top_gc.plane == "P1"
        and top_gc.posture == "FORK"
        and (not scent_groups or top_gc.lead_excess > scent_groups[0].lead_excess)
    )

    # Step (ii): Convergent / Multi-Organ Field
    if scent_groups and not top_fork_dominates:
        scent_take = scent_groups[:3]
        scent_group_keys = {(sg.plane, sg.organ_id) for sg in scent_take}
        scent_oids = {sg.organ_id for sg in scent_take if sg.organ_id}
        scent_cids = {c.cluster_id for sg in scent_take for c in sg.candidates}

        focal_anchors: list[tuple[CandidateSignal, str]] = []
        used_cids: set[str] = set(scent_cids)
        if watch_cand is not None:
            used_cids.add(watch_cand.cluster_id)

        # Prioritize unseen P1 capability breakthrough + top unseen focal anchor across non-scent groups (0-2 total)
        if (
            p1_bt is not None
            and p1_bt.cluster_id not in used_cids
            and (p1_bt.plane, p1_bt.organ_id) not in scent_group_keys
        ):
            focal_anchors.append((p1_bt, "capability"))
            used_cids.add(p1_bt.cluster_id)
        for gc in active_classified:
            if len(focal_anchors) >= 2:
                break
            if gc.posture in ("DRIFT", "ORGAN_GLOW"):
                continue
            if gc.plane not in ("P1", "P2", "P3", "P0"):
                continue
            if (gc.plane, gc.organ_id) in scent_group_keys or (gc.organ_id and gc.organ_id in scent_oids):
                continue
            for c in gc.candidates:
                if c.cluster_id in used_cids or not _focal_eligible(c):
                    continue
                role = "capability" if c.plane == "P1" else ("doorway" if c.plane == "P0" else ("resonance" if c.plane == "P3" else "memory"))
                focal_anchors.append((c, role))
                used_cids.add(c.cluster_id)
                break

        composite_posture = "HYBRID" if (focal_anchors or watch_cand is not None) else "DRIFT"
        max_lines, max_chars, max_toks = BUDGETS[composite_posture]
        header = _posture_header(composite_posture)

        # Reserve guaranteed seats: up to 3 scent lines + 1 watch + remaining focal anchors within `max_lines` (5)
        watch_seat = 1 if watch_cand is not None else 0
        focal_cap = max(0, max_lines - watch_seat - len(scent_take))
        focal_take = focal_anchors[: min(2, focal_cap)]

        return _pack_and_finalize(
            composite_posture=composite_posture,
            header=header,
            max_chars=max_chars,
            max_tokens=max_toks,
            cli_resolver_footer=cli_resolver_footer,
            focal_items=[(c, r, _epistemic_bullet(c, r, ("· Reach: " if r == "capability" else "● Anchor: ")), None) for c, r in focal_take],
            scent_items=scent_take,
            watch_cand=watch_cand,
            turn=turn,
            query_hint=query_hint,
            group_postures=group_postures,
        )

    # Step (iii): Divergent Fork (`FORK`)
    if top_gc is not None and top_gc.posture == "FORK":
        fork_elig = [c for c in top_gc.fork_choices if _focal_eligible(c) and (watch_cand is None or c.cluster_id != watch_cand.cluster_id)]
        if len(fork_elig) >= 2:
            # Yield 3rd fork seat ONLY if `⚡ Watch:` fired!
            max_choices = 2 if watch_cand is not None else 3
            choices = fork_elig[:max_choices]
            max_lines, max_chars, max_toks = BUDGETS["FORK"]
            header = _posture_header("FORK", choice_count=len(choices))
            focal_items = [
                (c, "fork_choice", f"{idx}. ", None)
                for idx, c in enumerate(choices, 1)
            ]
            return _pack_and_finalize(
                composite_posture="FORK",
                header=header,
                max_chars=max_chars,
                max_tokens=max_toks,
                cli_resolver_footer=cli_resolver_footer,
                focal_items=focal_items,
                scent_items=[],
                watch_cand=watch_cand,
                turn=turn,
                query_hint=query_hint,
                group_postures=group_postures,
            )

    # Step (iv): Anchor + Chorus (`ANCHOR+CHORUS`)
    if top_gc is not None and top_gc.posture == "ANCHOR+CHORUS":
        lead = top_gc.candidates[0]
        if _focal_eligible(lead):
            peers = [c for c in top_gc.candidates[1:] if c.cluster_id != lead.cluster_id]
            max_lines, max_chars, max_toks = BUDGETS["ANCHOR+CHORUS"]
            header = _posture_header("ANCHOR+CHORUS")
            used_cids = {lead.cluster_id, *(c.cluster_id for c in peers)}
            if watch_cand is not None:
                used_cids.add(watch_cand.cluster_id)
            extras: list[tuple[CandidateSignal, str, str, list[CandidateSignal] | None]] = [
                (lead, "anchor_chorus", "● ", peers)
            ]
            rem_slots = max_lines - 1 - (1 if watch_cand is not None else 0)
            if rem_slots > 0 and p1_bt is not None and p1_bt.cluster_id not in used_cids:
                extras.append((p1_bt, "capability", "· Reach: ", None))
                used_cids.add(p1_bt.cluster_id)
                rem_slots -= 1
            for gc in active_classified:
                if rem_slots <= 0:
                    break
                if gc is top_gc or gc.posture in ("DRIFT", "ORGAN_GLOW"):
                    continue
                for c in gc.candidates:
                    if c.cluster_id in used_cids or not _focal_eligible(c):
                        continue
                    role = "capability" if c.plane == "P1" else ("doorway" if c.plane == "P0" else "memory")
                    bul = _epistemic_bullet(c, role, "· Reach: " if role == "capability" else "● ")
                    extras.append((c, role, bul, None))
                    used_cids.add(c.cluster_id)
                    rem_slots -= 1
                    break
            return _pack_and_finalize(
                composite_posture="ANCHOR+CHORUS",
                header=header,
                max_chars=max_chars,
                max_tokens=max_toks,
                cli_resolver_footer=cli_resolver_footer,
                focal_items=extras,
                scent_items=[],
                watch_cand=watch_cand,
                turn=turn,
                query_hint=query_hint,
                group_postures=group_postures,
            )

    # Step (v): Sharp Focus (`SHARP` — 1-3 needles sorted by excess, NEVER padded!)
    max_lines, max_chars, max_toks = BUDGETS["SHARP"]
    header = _posture_header("SHARP")
    sharp_pool: list[CandidateSignal] = []
    seen_cids: set[str] = set()
    if watch_cand is not None:
        seen_cids.add(watch_cand.cluster_id)
    if p1_bt is not None and p1_bt.cluster_id not in seen_cids:
        sharp_pool.append(p1_bt)
        seen_cids.add(p1_bt.cluster_id)
    for gc in active_classified:
        if gc.posture in ("DRIFT", "ORGAN_GLOW"):
            continue
        for c in gc.candidates[:1]:  # At most 1 lead needle per group (never pads!)
            if c.cluster_id in seen_cids or not _focal_eligible(c):
                continue
            sharp_pool.append(c)
            seen_cids.add(c.cluster_id)

    sharp_pool.sort(key=lambda c: (-float(c.excess_score), -float(c.csls_score), c.cluster_id))
    seat_cap = max_lines - (1 if watch_cand is not None else 0)
    chosen_sharp = sharp_pool[:seat_cap]
    if not chosen_sharp and watch_cand is None:
        return SoftEyesResult(whisper_text="", composite_posture="SILENT", group_postures=group_postures)

    focal_items = [
        (
            c,
            ("capability" if c.plane == "P1" else ("doorway" if c.plane == "P0" else ("resonance" if c.plane == "P3" else "memory"))),
            _epistemic_bullet(
                c,
                ("capability" if c.plane == "P1" else ("doorway" if c.plane == "P0" else ("resonance" if c.plane == "P3" else "memory"))),
                "● ",
            ),
            None,
        )
        for c in chosen_sharp
    ]
    return _pack_and_finalize(
        composite_posture="SHARP",
        header=header,
        max_chars=max_chars,
        max_tokens=max_toks,
        cli_resolver_footer=cli_resolver_footer,
        focal_items=focal_items,
        scent_items=[],
        watch_cand=watch_cand,
        turn=turn,
        query_hint=query_hint,
        group_postures=group_postures,
    )


def _pack_and_finalize(
    *,
    composite_posture: str,
    header: str,
    max_chars: int,
    max_tokens: int,
    cli_resolver_footer: str,
    focal_items: list[tuple[CandidateSignal, str, str, list[CandidateSignal] | None]],
    scent_items: list[GroupClassification],
    watch_cand: CandidateSignal | None,
    turn: int,
    query_hint: str,
    group_postures: dict[str, str],
) -> SoftEyesResult:
    """Pack rendered content lines strictly inside header+footer-inclusive char AND token ceilings (`Q-4`, `Q-6`)."""
    footer_clean = cli_resolver_footer.strip()
    footer_cost = (1 + len(footer_clean)) if footer_clean else 0

    def _can_fit(lines_so_far: list[str], new_line: str, needs_footer: bool) -> bool:
        parts = [header, *lines_so_far, new_line]
        if needs_footer and footer_clean:
            parts.append(footer_clean)
        cand_txt = "\n".join(parts)
        return len(cand_txt) <= max_chars and _est_tokens(cand_txt) <= max_tokens

    rendered_lines: list[str] = []
    any_needs_cli = False
    emitted_records: list[dict[str, Any]] = []
    seen_add: list[str] = []
    cd_add: list[str] = []
    nb_cd_add: list[dict[str, Any]] = []
    active_organs: set[str] = set()

    # Reserve exact space for `⚡ Watch:` first so protected guardrails NEVER get squeezed out!
    watch_line: str | None = None
    watch_needs_cli = False
    if watch_cand is not None:
        w_budget = max(90, max_chars - len(header) - 1 - footer_cost)
        watch_line, watch_needs_cli = _format_focal_line(
            watch_cand,
            bullet="⚡ Watch: ",
            max_chars=min(180, w_budget),
            include_source_ctx=False,
        )

    def _rem_budget(will_need_footer: bool) -> int:
        cur_len = len(header) + sum(1 + len(ln) for ln in rendered_lines)
        w_reserve = (1 + len(watch_line)) if watch_line else 0
        f_reserve = footer_cost if (will_need_footer or watch_needs_cli) else 0
        return max_chars - cur_len - w_reserve - f_reserve - 1

    # 1. Pack focal anchors / fork choices / anchor+chorus
    focal_line_cap = 165 if len(scent_items) >= 2 else (190 if scent_items else 220)
    for cand, role, bullet, peers in focal_items:
        _, est_cli = _candidate_locator_suffix(cand)
        rem = _rem_budget(any_needs_cli or est_cli)
        if rem < 48:
            break
        ln, n_cli = _format_focal_line(
            cand,
            bullet=bullet,
            max_chars=min(focal_line_cap, rem),
            chorus_peers=peers,
            include_source_ctx=(role not in ("capability", "fork_choice")),
        )
        if ln is None:
            continue
        test_lines = [*rendered_lines, ln]
        if watch_line:
            test_lines.append(watch_line)
        if not _can_fit(test_lines[:-1], test_lines[-1], any_needs_cli or n_cli or watch_needs_cli):
            continue
        rendered_lines.append(ln)
        any_needs_cli = any_needs_cli or n_cli
        emitted_records.append(_record_for_telemetry(cand, role))
        seen_add.append(cand.cluster_id)
        if cand.source_key:
            cd_add.append(cand.source_key)
        if cand.parent_doorway_id:
            cd_add.append(cand.parent_doorway_id)
        if cand.organ_id:
            active_organs.add(cand.organ_id)

    # 2. Pack directional Soft-Eyes scent trails (NEVER adding unshown peers to `seen_unit_ids`!)
    watch_excl = {watch_cand.cluster_id} if (watch_cand is not None and watch_line is not None) else set()
    for sg in scent_items:
        rem = _rem_budget(True)
        if rem < 56:
            break
        ln, n_cli, eng_val, lead_c = _format_scent_line(
            sg, max_chars=min(210, rem), query_hint=query_hint, exclude_cids=watch_excl
        )
        if ln is None:
            continue
        test_lines = [*rendered_lines, ln]
        if watch_line:
            test_lines.append(watch_line)
        if not _can_fit(test_lines[:-1], test_lines[-1], any_needs_cli or n_cli or watch_needs_cli):
            continue
        rendered_lines.append(ln)
        any_needs_cli = any_needs_cli or n_cli
        emitted_records.append(_record_for_telemetry(lead_c, "organ_glow" if sg.organ_glow else "drift", engage_val=eng_val))
        # Anti-nagging cooldown ONLY on neighborhood_key — NEVER poisoning seen_unit_ids!
        oid_nb, keys_nb = sg.neighborhood_key
        nb_cd_add.append({"organ_id": oid_nb, "keys": list(keys_nb), "turn": int(turn)})
        if sg.organ_id:
            active_organs.add(sg.organ_id)

    # 3. Append protected `⚡ Watch:` line
    if watch_cand is not None and watch_line is not None:
        if _can_fit(rendered_lines, watch_line, any_needs_cli or watch_needs_cli):
            rendered_lines.append(watch_line)
            any_needs_cli = any_needs_cli or watch_needs_cli
            emitted_records.append(_record_for_telemetry(watch_cand, "contrary"))
            seen_add.append(watch_cand.cluster_id)

    if not rendered_lines:
        return SoftEyesResult(whisper_text="", composite_posture="SILENT", group_postures=group_postures)

    final_parts = [header, *rendered_lines]
    if any_needs_cli and footer_clean:
        final_parts.append(footer_clean)
    whisper = "\n".join(final_parts)

    # Final hard posture normalization (sync FORK choice count; never claim FORK w/ <2 or DRIFT/HYBRID w/ 0 scents!)
    final_posture = composite_posture
    if final_posture == "FORK":
        n_fork = len([r for r in emitted_records if r["role"] == "fork_choice"])
        if n_fork < 2:
            final_posture = "SHARP"
            final_parts[0] = _posture_header("SHARP")
        else:
            final_parts[0] = _posture_header("FORK", choice_count=n_fork)
        whisper = "\n".join(final_parts)
    elif final_posture in ("DRIFT", "HYBRID") and not any(r["role"] in ("drift", "organ_glow") for r in emitted_records):
        final_posture = "SHARP"
        final_parts[0] = _posture_header("SHARP")
        whisper = "\n".join(final_parts)

    return SoftEyesResult(
        whisper_text=whisper,
        composite_posture=final_posture,
        emitted_records=emitted_records,
        seen_unit_ids_add=list(dict.fromkeys(seen_add)),
        cooldown_keys_add=list(dict.fromkeys(cd_add)),
        neighborhood_cooldowns_add=nb_cd_add,
        active_organs_now=active_organs,
        group_postures=group_postures,
    )
