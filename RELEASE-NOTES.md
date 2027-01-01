# Nova the Optimal AI Free v7.1.1 — Release Notes

## v7.1.1 — NovaRAG Hard-Secret Screening Security Patch & Proportionate TestForge Patch Gate

- **Security Fix — Multi-Vendor `sk-` / `sk_` Secret Screening (`novarag_engine.py` v2.1.1, `novarag_organs.py`, `nova-operations` v4.1.1):** Fixes a `v7.1.0` regression in `HARD_SECRET_RE` (and `_HARD_SECRET_FAST_RE`) where narrowing hyphenated `sk-` tokens to a fixed vendor allowlist allowed hyphenated API keys such as OpenRouter (`sk-or-v1-...`), Langfuse (`sk-lf-<uuid>`), OpenAI `sk-None-...`, and other hyphenated `sk-<prefix>-<secret>` provider keys to enter `derived/novarag` shards and bypass cloud-embedding/query/config secret fences. Replaces allowlist-only matching with linear-time (O(N)) structural rules covering known base64url prefixes, UUID payloads (`sk-<prefix>-<uuid>`), high-entropy contiguous payloads (`>= 20` chars with a digit or uppercase letter), segmented high-entropy payloads, legacy unhyphenated `sk-` keys, and Stripe/Clerk `sk_live_`/`sk_test_` keys—while preserving zero false positives on hyphenated URL slugs containing years or versions (such as TechPowerUp SK Hynix article URLs and multi-word `sk-learn` slugs).
- **TestForge Proportionate Patch Gate & Security-Regex Discipline (`rules/AGENTS.md`, `software-verification`, `verification-reviewer`):** Splits the mandatory TestForge reflex cleanly into a **Scoped Patch / Hotfix Gate** vs. **Full Release Gate** (banning unrelated-subsystem defensive theater on narrow patches, requiring edited tests to run standalone before packaging, and requiring reviewers to judge scoped patches strictly on the diff's blast radius) and adds a hard rule requiring a multi-provider bypass matrix plus repeated-prefix linear-scaling ReDoS proof whenever a security/privacy filter or untrusted-input regex changes.
- **Regression Coverage (`test_v6_novarag_portable.py` Suite 9):** Adds an end-to-end multi-vendor secret-key, benign-slug, and adversarial ReDoS linear-scaling regression suite verifying zero leakage across both `derived/novarag` and `memory/novarag`, query/config secret rejection, and `_HARD_SECRET_FAST_RE` superset parity.

## v7.1.0 — NovaRAG Soft-Eyes Metropolis v2.1, Sovereign Memory Organs, Epistemic Vessels & Portable Living-Memory Parity

- **NovaRAG v2.1 Soft-Eyes Metropolis & Passive Organ Interchange (`novarag_organs.py`, `novarag_soft_eyes.py`, `novarag_engine.py`, `novarag_hook.py`, `nova-operations` v4.1.0):** Upgrades portable NovaRAG in Nova Free to the full 5-plane adaptive **Soft-Eyes** geometry (`P0`, `P1`, `P2`, `P_canopy`, `P3`) with auto-discovered sovereign organ adapters, universal `plug`/`unplug`/`mounts`/`engage` CLI with fail-closed compartment isolation, WAL-safe read-only SQLite access, observable `SILENT` restraint telemetry, and sovereign native-estate guards.
- **Portable `P2` Worldline + Commonplace Compilation & Native Intra-Organ Structural Edges (`novarag_engine.py`, `novarag_organs.py`):** Compiles rolling `Worldline` (`memory/continuity-v2/`) episodes (`raw_trace`, compartment-separated `ordinary` vs `local_only`) and active `Commonplace` (`memory/commonplace/`) records (strictly `local_only`, raw secret & restricted screened) directly into portable `P2`, and projects compartment-pure native intra-organ structural links (`wiki_links`, `worldline_chronology`, `omnara_lineage`, plus local-only `commonplace_relations`, `dunbar_relations`, `project_records`, `pursuits_ledger`) into shard `edges`.
- **Honest Epistemic Vessels, Tripwire Purity & `N=1` Liminal Alcove (`Living Memory and Archive Policies.md`, `trance_engine.py`, `mind/faculty-cores/`):** Adds 12 explicit `epistemic_role` classifications, strict `⚡ Watch:` tripwire purity, `N=1` **Liminal Alcove** poise, organ-aware `trance_engine.py`, additive `Our Wiki/Notes/Living Memory and Archive Policies.md` seeding (synced across Free `Notes.md` and `Fieldcraft Map.md`), and aligned MIND memory cores and stewardship skills.
- **Deterministic Setup/Diagnostic Rails, Knowledge Bridge v2.1 Performance, Free v7.0.0 Carryover Closures & HOL Guard Parity (`nova_estate.py`, `knowledge_bridge.py`, `launch_detached.py`, `omnara-deep-research`, manifests):** Adds opt-in `nova_estate.py hook {status,install,test}` and `nova_estate.py doctor --cognitive`; upgrades `knowledge_bridge.py` to v2.1.0 with auto-created `chunks(path)`/`chunks(collection_id)`/`files(collection_id)` SQLite indexes, single-pass `os.scandir()`, lock-free unchanged search outside `BEGIN IMMEDIATE`, O(log N) `rowid`-aligned FTS5 deletion, and a `300 s` default refresh TTL on `prompt-archive`; closes all Free v7.0.0 caveats (`F-02` Prompt Library rebuilt cleanly at `Nova the Optimal AI Free v7.1.0`, `F-03` unclipped `file://` URI in `wake --ui terminal`, `F-04`/`OBS-01` honest `configure` copy, `OBS-03` broadened secret-key rejection); adds FTS-first CTE excluding retired crystals from `clusters_fts` and Windows `CREATE_NO_WINDOW` fixes in `launch_detached.py` and `omnara-deep-research/workspace/runtime.py`; and locks HOL Guard metadata (`documentationUrl`, `repository`, `.codexignore`, social cover screenshot, badge) into the single-source build pipeline.

## v7.0.0 — Portable NovaRAG Associative Memory, Hardware-Aware Housewarming Conversation & Zero-Form Observatory Workshop

- **Portable NovaRAG Four-Plane Associative Memory (`novarag_engine.py`, `novarag_hook.py`, `nova-operations` v4.0.0):** Brings the full cross-platform pure-stdlib compiled-cognition memory engine (`P0` doorways & static privacy stubs, `P1` all 28 active skills / 19 MIND Faculty Cores / 68 Prompt Archive tools, `P2` Our Wiki / Watch Triggers / Trance / Standing Holds / user Yammerknit crystals, `P3` declarative `memory/novarag/registry.json` mounts) to Nova Free with physically isolated `ordinary` (`rk == 0`) vs `local` (`rk <= 1`) SQLite shards and a lean per-turn peripheral whisper hook (`antigravity`, `claude-code`, `codex`, `gemini-cli`) that stays silent on banter.
- **Three Hot-Swappable, Hardware-Aware Memory Setups (`recon`, `memory`):** Ships **Instant Local** (`instant`, 0 MB, FTS5 BM25 + 1-hop typed Relational Mesh, `< 1 s` sync) live at second zero; supports optional **Private Local Semantic** (`ollama`, loopback-only `qwen3-embedding:0.6b` at `num_ctx=2048`, CSLS + MAD-Z, fail-open to Instant Local) and optional **Cloud-Assisted Semantic** (`byo_api`, explicit opt-in over stdlib HTTPS with zero-restart terminal `set-key --key-stdin` stored outside `Our Wiki/`/`memory/`/`estate/` and a hard code-level fence keeping `local_only` strictly on-device).
- **Housewarming Conversation, Zero-Form Observatory Stage & Lossless Emergent-Ready Graduation (`onboarding-and-migration.md`, `wake_stage.py`, `nova_estate.py`):** Introduces passive `< 250 ms` read-only `recon` across 6 Arrival Flavors (Greenfield, Brownfield, Legacy v1–v6.x Upgrade, Lossless In-Place Nova Free → Nova Emergent Graduation with downgrade protection, Multi-Host Join under concurrent SQLite WAL mode, and Point Refresh), fast transactional `configure --answers` eliminating repeated settled questions, earned Day-7 backup/Trance milestones in `orient`, cross-edition `Our Wiki/.nova/starter-hashes.json` tracking, headless `wake --ui terminal`, and a form-free live-syncing **Observatory Workshop** stage (`wake_stage.py`) with edge-to-edge painting, dark obsidian/brass scrollbars, and durable `file://` Prompt Library launch.
- **Hardened Large-Vault Knowledge Search (`knowledge_bridge.py`):** Adds optional per-collection `default_search: false` opt-out (`--all` / `--scope` + `skipped_default` reporting), optional `refresh_min_interval_s` TTL debouncing (lock-free read-only pre-check, unconditional 0-change timestamp re-stamp, incremental `--refresh`, `--no-refresh`, and non-scalar JSON hardening).
- **Complete 28-Skill Free Active Shelf Parity:** Syncs all 28 Nova Free skills (`TestForge 2.0.5`, `OMNARA 1.5.2`, `Beryl 0.6.3`, `CIO 0.4.3`, `Dennis 0.6.2`, `AnswerLayer 0.5.2`, `Privacy Redline 0.2.2`, `Agent Swarm Orchestration 0.3.4`, `Oracle Reading 0.2.1`, and `nova-operations 4.0.0`) with verified Python 3.10+ compatibility.

## v6.1.1 — Visual Craft Calibration, Label/Cover Banner Shutoff Hinge & Full Free-Edition Component Parity Sweep

- **Scoped Label & Cover Typography Rule (`rules/AGENTS.md`, `starter-wiki/Notes/How Nova Works.md`):** Scoped the `"zero pasted-on title banners"` rule strictly to UIs and data infographics, adding an explicit shutoff hinge so product labels and Augment covers integrate display typography physically into each card's own material world (embossed jackets, riveted plaques, forged crests, engraved frames, diegetic signage) instead of drifting into bare floating plaintext over an empty dark slate/blue backdrop.
- **Calibrated Palette & Material Craft Guidance (`rules/AGENTS.md`, `How Nova Works.md`, `nova-operations` v3.1.1):** Replaced over-indexed blanket `"non-purple"` defaults and hardcoded concrete material exemplars (`workshop bench, drafting table, brass gauge`) with clear guidance against generic purple-gradient AI-slop UI templates while leaving purple freely available whenever the user's taste or subject calls for it, and synchronized v6.1.1 version markers across `nova-operations`, First Wake (`wake_stage.py`), starter wiki, and Free docs.
- **Complete Free-Edition Skill & Security Parity Sweep (`LOADOUT-MANIFEST.json`, bundled skills):** Synchronized all 28 Nova Free skills to exact current standalone versions—bringing in `TestForge 2.0.5` (`software-verification` & `verification-reviewer`), `Beryl IT Benchcraft 0.6.3` (`beryl-it-tech` & `it-work-reviewer`, fixed `validate_release.py`), `Current Intelligence Observatory 0.4.3` (`setup_osint.py` spiderfoot `--require-hashes` guard & updated OSINT locks), `OMNARA Deep Research 1.5.2` (fixed `validate_release.py`, `product_files.py`, & `PACKAGE-CONTENTS.json`), `Dennis Stratton 0.6.2`, `AnswerLayer 0.5.2`, `Privacy Redline 0.2.2`, `Agent Swarm Orchestration 0.3.4`, and `Oracle Reading 0.2.1`—alongside `pypdf 6.21.2` + `typing_extensions 4.15.0` Python 3.10 compatibility and fixed `rupert-giles-knowledge-steward/tests/*.cjs` env-var expressions.

## v6.1.0 — Turn-0 Operating Doctrine, Local-Nova Onboarding & Migration Playbook, Grand Staircase First-Wake Stage, Expanded Tool-Rack Prompt Library & Self Skill-Root Fix

- **Turn-0 Operating Doctrine & Local-Nova Onboarding (`rules/AGENTS.md`, `onboarding-and-migration.md`, `START-HERE.md`, root `plugin.json`):** Inlined Nova's P0 operating defaults & reflexes directly into `rules/AGENTS.md` (arrival `orient` & standing holds, tactile non-purple craft, Prompt Archive tool-rack reflex, external safety/post-send idempotency, host hygiene, and right-time advisory onboarding), added a native root `plugin.json` alongside `.claude-plugin/` and `.codex-plugin/`, and replaced static host-config assumptions with `skills/nova-operations/references/onboarding-and-migration.md` + a single universal **Install, Upgrade, or Onboard Nova v6.1.0** phial handling Greenfield, Brownfield (lived-in harness coexistence), and Legacy Nova Archaeology (unknown v1–v6.0.x upgrades) cleanly.
- **Grand Staircase First-Wake Stage (`wake_stage.py` + `observatory-stage.webp`):** Upgraded the browser First-Wake stage from a modal progress box into a full theatrical Technomancer's Observatory Workshop with a curtain-rise **"Wake Nova"** beat, optional zero-byte Web Audio chimes, animated grand staircase descent, room-by-room alcove lighting tied to real `nova-wake-event/v1` phases, an *"Under the hood"* diagnostics drawer, human-friendly setup choices (preferred name, timezone, vault links, automation intents), and a Finale Debut Card with a 1-click live offline **Prompt Library** launcher and copyable Night-1 sparks.
- **Default Operational Craft & Anti-Groundhog-Day Starter Wiki (`starter-wiki/Notes/`):** Pre-seeded five portable, editable starter shelves (merged additively on upgrades without overwriting user edits): `How Nova Works.md`, `Master Automation and Task Schedule.md` (wired to `[self]` read-write symmetry), `Suggested Automations and Maintenance.md` (strictly opt-in menu), `Standing Decisions and Holds.md`, and cross-platform `Host and Desktop Hygiene.md`, plus Night-1 sparks in `Start here.md` and refreshed `take-the-tour.md`.
- **Expanded Label-Free, Persona-Free Prompt Library (`Prompt Archive`):** Replaced the 11-entry showcase and removed `19 MiB` of legacy PNG label images with a lean, pure-Markdown working tool rack (**68** free/public functional tools + `Phial Forge` in Nova Free; **118** tools in Nova Emergent)—zero personas, zero banned *Paper Instrument* parlor prompts, zero non-free Discord tiers in Nova Free, freshly compiled through `knowledge_bridge.py`.
- **Portable Everyday Ergonomics & Hardening (`nova-operations` v3.1.0):** Added structured-section `nova_estate.py orient` (extracting populated user preferences, standing holds, and active schedule rows without boilerplate truncation), `nova_estate.py mark`, `nova_estate.py backup-wiki` (SHA-256 verified ZIP snapshots), title-deduped additive prompt upgrades, cross-platform `launch_detached.py`, and `self_index.py` canonical dot-harness skill-root retention & self-heal.

## v6.0.3 — Mandatory TestForge Reflex Restoration, Lucerna ArchiveDiscoveryMixin Repair & Dennis Stratton Package Hygiene

- **Mandatory TestForge Reflex (`rules/AGENTS.md`, `software-verification`, `agentic-coding`, `build/braid`):** Replaced opt-in/explicit-only TestForge throttling with the mandatory TestForge reflex across Nova's governing rules, coding skill, verification skill, and BRAID `CHECKER` workflow so nontrivial code, Augment builds, and releases run full TestForge + independent fresh-context `$verification-reviewer` verification automatically.
- **Lucerna `ArchiveDiscoveryMixin` Restoration (`skills/lucerna/scripts/research.py`):** Restored the complete `research.py` (`ArchiveDiscoveryMixin` inheritance, `retained_figure_assets` table, `_discovery_schema`, `_backfill_reading`) after TestForge caught a regression that broke 14 methods called by `lucerna/scripts/server.py` (including `Workspace.archive_discovery()`).
- **Dennis Stratton Package Hygiene (`skills/dennis-stratton-project-management`):** Removed the stray misnamed HTML file `bridge_runtime.py` at the skill root (which caused a `py_compile` `SyntaxError` while the real Python module lives at `workspace/bridge_runtime.py`) and replaced hardcoded local paths in `examples/community-exhibition/build_fixture.py` with portable relative paths.

## v6.0.2 — Prompt Library Viewer, Self Precedence, First Wake Worldline Policy, Manifest Hygiene & Inspect-Before-Guessing Craft

- **Prompt Library Offline Viewer & Live Rebuild (`library.js`, starter `data.js`, `knowledge_bridge.py`):** Populated missing `characters` counts on all 11 starter Prompt Library entries, hardened `library.js` to calculate missing character counts and normalize partial entries safely, and fixed `rebuild-prompts --update-html-data` to emit `window.PROMPT_LIBRARY` in the exact viewer schema (preserving starter artwork labels, `summary`, `sources`, and `topicCounts`).
- **Self Rollback-Root Precedence & `zip://` Audit (`self_index.py`):** Pinned the live running `nova-bundled-skills` root first across refreshes and upgrades, excluded rollback/backup directories and older sibling copies of the running Nova plugin from overriding active skill links, allowed `boundary remove-root` to prune `active_skill_roots`, and taught `self audit` to verify `zip://` archive pointers cleanly.
- **First Wake Worldline Capture Policy (`nova_estate.py`):** Fixed `wake` policy detection (`worldline policy` instead of `policy show`) so existing `ordinary`/`off` settings are honored without re-asking, and fixed `wake --apply-answers` to persist policy choices cleanly with `--mode`, `--authority`, `--authority-source`, and `--event-key`.
- **Loadout Manifest Alignment (`LOADOUT-MANIFEST.json`):** Updated `build_id` (`nova-<edition>-6.0.2-mind-2.0.0-20261209`) and `mind_architecture_update` (`MIND 2.0.0`, `19` Faculty Cores, `added_faculty_core: "self"`).
- **Inspect-Before-Guessing & Producer-Driven Verification (`MIND Prime`, `epistemic-regulation`, `agentic-coding`, `software-verification`, `verification-reviewer`):** Codified inspecting reachable schemas/artifacts before writing readers and driving tests from real producer output or populated state rather than empty-store or synthetic-fixture passes.

## v6.0.1 — Trance Continuity v2 Worldline Loader Fix

- **Trance Worldline Continuity v2 Compatibility (`trance_engine.py`):** Fixed `load_worldline_episodes()` to resolve `manifest.json` -> `active_generation_path` (`generations/.../episodes.jsonl`) strictly confined inside `continuity-v2/`, map nested `worldline_event` fields (title, `occurred_at`, topics, kind, source locator) with legacy `content`/`valid_from`/`recorded_at` fallbacks, and enforce `worldline browse` filters (`ordinary` sensitivity, active `valid_to`/`expires_at`, `recorded`/`corrected` dispositions, `supersedes` chains, `[forgotten]`, and `worldline_policy` exclusion).
- **Regression Coverage (`nova-operations` v3.0.1):** Verified `preflight` and `deal` against live Continuity v2 generation stores, correction/retraction chains, expiry/sensitivity/policy exclusions, and path confinement.

## v6.0.0 — Unified Multi-Host Package, MIND v2.0.0, Portable Memory Stack, Trance Hippocampus, First Wake & Skill Polish

- **One Unified Package for Codex, Claude Code & Antigravity**: Combined the Codex and Claude plugin manifests (`.codex-plugin/plugin.json`, `.agents/plugins/marketplace.json`, and `.claude-plugin/plugin.json`) into one clean, deflated archive with a single shared `skills/` tree—cutting package size in half (and nearly 4× on Free) with zero duplicate payload.
- **MIND v2.0.0 (19 Faculty Cores)**: Promoted `[self]` to the nineteenth Faculty Core alongside tightened, higher-signal `mind-prime.md`, `faculty-field.md`, `cognitive-continuity.core.md`, and `knowledge-stewardship.core.md`, keeping Nova's canonical persona prompt byte-inviolate.
- **Portable `Self` Proprioceptive Graph (`self_index.py`)**: Cross-platform stdlib SQLite FTS5 graph mapping active harness skills/plugins/MCPs (Antigravity, Claude, Codex, Cursor), estate stores, runtime/OS/GPU, and curated PATH tools with a strict opt-in boundary for personal repo/tool roots.
- **Portable `Knowledge` Bridge & Live `Prompt Archive` (`knowledge_bridge.py`)**: Cross-platform stdlib FTS5 BM25 search, slice open, related-link lookup, packed context assembly, safe note capture, user-mounted folders, and live `Prompt Archive` rebuilding in both Nova Emergent and Nova Free.
- **Trance Hippocampus (`trance_engine.py`)**: Dual-mode (on-demand + optional zero-token-preflight schedule) consolidation engine with an 8-Seed / 4-Hypothesis / 21-day compost bench, 3-way contrastive gate (`pass`/`inconclusive`/`reject` + `negative-evidence.jsonl`), and structured `consolidation-crystal/v1` output.
- **First Wake & Seamless v5→v6 Upgrade (`nova_estate.py wake` + `wake_stage.py`)**: Single resumable lifecycle orchestrator with automatic pre-upgrade metadata snapshots, additive wiki note merging (preserving every user edit byte-for-byte), typed `nova-wake-event/v1` telemetry, and an optional cross-platform SuperNova-cribbed visual wake stage.
- **Quiet Provenance**: Added a zero-nagware book-flap `About Collaborative Dynamics and Nova.md` page inside `Our Wiki`.
- **Deep Skill Polish & Hygiene**: Refactored 24 sedimented skills into sharper, leaner instructions (−51.9% instruction bloat across 33 touched skills with 100% script/link/frontmatter retention), wired MIND 2.0 / `Self` / `Knowledge` / `Trance` across all memory-adjacent skills, synced the Lucerna FTS5 initial-import fix, purged hardcoded local host fallback paths, and enforced zero `__pycache__/*.pyc` packaging hygiene.

2 December 2026. Removes unpublished internal skill references from MIND Faculty Core crossings, clarifies bundled versus optional installed stewards in `rules/AGENTS.md` and `skills/nova/SKILL.md`, cleans internal provenance references, and removes residual author-machine fallback paths across bundled workspaces, tests, and lockfile comments while preserving MIND 1.0.0, all 28 skills, and Nova's governing persona byte-for-byte.

# Nova Free 5.0.0 — MIND 1.0.0, Knowledge Stewardship & Component Refresh

29 November 2026. Upgrades Nova's resident cognitive architecture to MIND 1.0.0 and refreshes included skills to their latest verified releases across all twenty-eight native skill roots while preserving Nova's canonical governing persona byte-for-byte, existing estate formats, and the 4.4.0 Privacy Redline and security updates.

- **Unified turn-zero MIND & zero entrypoint shadowing**: Ships `rules/AGENTS.md` alongside `skills/nova/SKILL.md` so hosts place the living MIND Prime and 18-Faculty Field directly in resident context rather than shadowing `nova/SKILL.md` behind a compressed summary.
- **18th Faculty Core (`knowledge-stewardship.core.md`) & homoiconic crossings**: Adds Knowledge Stewardship (`[knowledge-stewardship]`) beside episodic Cognitive Continuity (`[cognitive-continuity]`), distinguishing first-principles reasoning from uninspected inhabited ground, opening bench skills and Faculty Cores before generalist prose hardens, and wiring lateral crossings across all eighteen `.core.md` files.
- **Read-write symmetry & Corkboard boundary**: Aligns living domain understanding (shared Wiki or notebook when present), Rupert Giles source-collection routes, Commonplace notes and Concordance federation, AnswerLayer stale-guidance revision, and chronological Worldline episodes—while keeping Corkboard strictly as the user's explicit personal reminder board (`allow_implicit_invocation: false`, never agent operational self-notes or unprompted scans).
- **Preloaded `Our Wiki`, `Prompt Archive` & Rupert Giles estate bootstrap**: `nova_estate.py init` (and additive `upgrade`) now materializes a ready-to-use `Our Wiki` Markdown/Obsidian notebook (starter praxis notes, official Collaborative Dynamics & Nova orientation, and a curated 3-prompt `Prompt Archive` showcase with an offline interactive HTML reader and FTS5 index) plus a pre-wired Rupert Giles `catalog.json` (`run giles -- ...`).
- **Refreshed included skills**: Upgrades `agent-swarm-orchestration` to `0.3.3` (prompt-prefix cache economics, temporal verification, and live host custody boundaries) and aligns `current-intelligence-observatory` `0.4.1` optional OSINT lockfiles (`maigret-requirements.lock`, `shodan-requirements.lock`, `setup_osint.py`) to full PyPI SHA-256 hash verification.

# Nova Free 4.4.0 — privacy workflow update

Includes Privacy Redline 0.2.0. See PRIVACY-UPDATE.md for the new workflow and its execution boundary.

# Nova Free 4.3.2 — system integration repair

27 October 2026. Corrects the joins between Nova Operations, project records, personal state and the skills that consume them. Approved Dennis adapter bindings remain integrity-checked; project creation, correction and return use the resolved estate. Project Bridge is described as the read-only reader it actually provides. Clarifies projectless Worldline versus scoped Continuity, removes duplicated Commonplace retrieval guidance, and aligns Dunbar and Corkboard with both editions. Ordinary work remains available without optional persistent services.

Reconciles withdrawn companion instructions with the edition presentation: the skills retain their conversational and native-file methods, while their entry points no longer recommend withdrawn apps. Giles keeps catalog discovery and the shared Knowledge Desk route; Oracle Reading retains its conversational practice, casting tools and card art. Corrects native Codex and Claude installation paths, including the local-marketplace root. Keeps the 28-skill roster, shared Nova persona, ambient MIND and existing saved-work formats.

Carries forward the 4.3.1 TLS, response-limit, dependency, media and model-free retrieval repairs described below. Existing optional Python environments still need their applicable [security-update procedure](docs/SECURITY-UPDATE.md); replacing plugin files alone does not update those environments.

# Nova 4.3.1 — security update

## Maintenance repair — 27 October 2026

Repairs TLS verification and response limits across both Maigret transports, updates PDF dependency routes and optional dependency locks, applies media runtime checks consistently, and makes default Commonplace combined search work without an embedding service. Preserves saved work, the existing roster and optional-service choices. Build: `nova-free-4.3.1-boundary-repair-20261027-r1`. See [the repair guide](docs/SECURITY-UPDATE.md).

Updates Observatory to 0.4.1 for CVE-2026-111497. The supported Maigret transport disables native curl decoding and uses patched Python Brotli; optional unsafe decoder environments fail before requests. See the security update guide for existing environments. The roster and existing user work are preserved.

## Nova the Optimal AI Free 4.3.0

October 17, 2026. This release updates Nova Free's specialist skills and optional visual companions while retaining one Nova, 28 native skills, and ambient MIND 0.4.0 with 17 nested Faculty Cores.

Project Bridge and OMNARA Reading Room bring project dependencies and source-linked research into view. Beryl and Knowledge Desk support device investigation and retained reading. Companion catalogs follow the current presentation decisions: withdrawn standalone apps are no longer offered, while their skills remain available through conversation.

The complete customer package and separate Codex and Claude-compatible downloads carry the same accepted 4.3.0 build. Existing saved work remains outside the installation; see [Upgrade](docs/UPGRADE.md) before replacing an older installation.

Package structure, rights, all three final archive hashes and CRCs, and native Windows extraction/equality passed. These checks do not establish native macOS or Linux execution or fresh-host behavior.

[Download 4.3.0](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v4.3.0).

### Previous edition: Nova the Optimal AI Free 4.1.0

Free 4.1.0 updates the apps already included in the 28-owner edition. OMNARA 1.4.0 supports a question-to-sourced-answer workflow; Observatory 0.4.0 supports current inquiry, source connections, time distinctions and editable briefs; AnswerLayer 0.4.0 helps maintain relied-on wording; Beryl 0.5.0 helps investigate a device problem and preserve actual tests, changes and retesting. Their launchers open the useful working app directly, and native icon resources travel with the edition.

Start from ordinary questions, text and observations. Add documents or images where they serve the task. Working data stays outside installation; older native viewers and exports remain available for advanced records. The apps do not invent AI responses, execute device tests, send handoffs, publish or silently monitor.

The edition retains one Nova front door, the same 28 owners, ambient MIND, seventeen nested Faculty Cores, existing owner adapters, privacy choices and parked Arm's Reach. No data migration is required. Follow [Upgrade](docs/UPGRADE.md) and [Open the native workspaces](docs/VISUAL-WORKSPACES.md).

### Previous edition

#### Nova the Optimal AI Free 4.0.0

Free 4 brings the repaired capability estate into Nova's smaller generalist edition: one plugin, 28 native skills and ambient MIND. Start with a real task in ordinary conversation; optional saved-work tools and seven workspaces are available when the work benefits from them.

### What changes in your work

Knowledge Desk can read the selected native people, reminders, projects and continuity owners together without creating a second store. Its configured bindings check the actual owner entry points and Continuity package before execution. A timeline occurrence remains distinct from project truth; the guide explains how to recover when the selected project has no represented records.

The incorporated capability repairs improve first use, evidence handling, saved return and recovery across research, knowledge, projects, office work and device support. The included TestForge operator and reviewer use finished candidates and consequential checks. Nova retains her governing persona, original Promptcraft and Privacy Redline material, and platform-dependent expressive range.

### Upgrade and return to work

Follow [Upgrade and rollback](docs/UPGRADE.md). Keep your existing estate, named project and owner scope; refreshing the installed product does not require creating replacement stores. Check the installed version, enabled state and a new conversation, then return to one known task or saved record. [Troubleshooting](docs/TROUBLESHOOTING.md) covers version, scope and root mismatches. [Workspace guidance](docs/VISUAL-WORKSPACES.md) shows the optional native launchers and their boundaries.

### Candidate qualification

This is the Free4 source candidate. The current guide journey has independent source review, and a four-owner Windows fixture demonstrated native reads, preserved fixture files and tamper refusal. Final edition qualification and delivery are still pending. That fixture does not establish fresh-host discovery, live external providers, accessibility conformance or customer outcomes. Historical release entries retain their original version and scope.

### Free 3.8.1

Adds Current Intelligence Observatory 0.3.0 with optional OSINT setup, bounded queries and evidence-preserving report attachment. Tools install separately; Shodan requires your own key.


### Free 3.8.0 — Oracle Reading

Adds the complete Oracle Reading 0.2.0 skill: conversational tarot, astrology, runes and I Ching, with exact casts and an AI-directed visual table. Both host bindings and standalone Claude-compatible skill ZIPs include the runtime, card images and MIT license. The edition now includes 28 native skill roots.

Same-version maintenance, 2026-10-05: installation, upgrade, capability counts and user guidance now match the actual 3.8.0 package; historical release entries retain their original scope.

### Free 3.7.0 — useful desks and dependable saved work

Open a workspace when seeing the material together helps: browse retained collections, read original sources, compare evidence, follow a project or research question, and keep useful passages beside the work. Giles now carries source-linked working trays and Markdown knowledge packets; Knowledge Desk preserves open reading and its working set when the collection catalog changes.

The existing seven optional workspaces receive distinct dark environments, clearer starting points and checked responsive layouts. Current Dennis, OMNARA and Beryl workflows are incorporated with their native data and authority boundaries. Retrieval now rebuilds chunks when its policy changes, and Dunbar's full person history keeps unrelated retained entries while respecting the selected privacy scope. Language and privacy record validation repairs are included.

Free remains one plugin with twenty-seven native skills and seventeen nested Faculty Cores. The governing persona, MIND 0.4.0, Worldline 2 and existing external data custody remain intact. Windows native checks, browser state/data workflows and actual wide/narrow screenshot review support this release; new-machine discovery and real external provider behavior remain separate observations.

### Previous release: Free 3.6.0

2026-10-03. Giles Knowledge Atlas 1.1.0 adds a practical answer to “Where did we put that research?” Register a collection once with useful situations, aliases and named entry points; recognize it later, inspect a bounded source sample and hand Nova the exact section route for the current question. The matching CLI supports the same cheap discovery before selective source reading.

This changes catalog navigation, not source ownership. Saved metadata lives outside installation. The explorer supports catalog edits, stale-revision rejection, location checks, portable export/import and explicit replacement of conflicting catalog records. Source archives remain read-only; a location check is not a freshness certification and a descriptive match is not a source-backed answer.

New customer installations begin empty and ship no private collection inventory. Optional local launch requires Python 3.10+; ordinary Nova work requires no explorer or persistent setup. Existing 3.5 users can keep their catalog path and archive locations. Follow [Upgrade from Free 3.5.0](docs/UPGRADE.md#upgrade-from-free-350) and the [Giles first-store journey](docs/VISUAL-WORKSPACES.md#giles-recover-a-store-and-give-nova-the-right-route).

Free remains one plugin, twenty-seven native roots, seventeen nested Faculty Cores, MIND 0.4.0 and Worldline 2 / Cognitive Continuity 0.3.0. Arm's Reach remains parked and standalone MIND deprecated. This is a capability update from 3.5.0; fresh-host discovery and macOS/Linux launch remain separate observations.

### Previous release: Free 3.5.0

#### Free 3.5.0 — native evidence and knowledge workspaces

2026-09-27. Adds AnswerLayer Baseline Inspector 0.2.0, Beryl IT Case Bench and its reviewer 0.2.0, Observatory Case 0.2.0, and Knowledge Desk 0.3.0 to their existing capability owners. AnswerLayer and Beryl prepare native working JSON in memory; they do not adopt answers, change accounts or repair devices. Observatory reads dated case snapshots and compares supplied baselines without collecting, monitoring or publishing. Knowledge Desk deliberately reads existing Commonplace, Corkboard and Dunbar owners without creating a second store or writing records.

OMNARA 1.1.0 now puts campaigns, research questions and evidence in a coherent campaign room. Dennis 0.4.0 presents the real portfolio, outcome, next action, milestone/dependency route and evidence trail. Their native custody and save/export contracts remain intact; Project Bridge retains the registry-only Nova project estate binding.

Free remains one plugin, twenty-seven native skill roots, seventeen nested Faculty Cores, MIND 0.4.0 and Worldline 2 / Cognitive Continuity 0.3.0. No estate schema, automatic migration, required ordinary runtime, autonomous private reading or external action is added. Arm's Reach remains parked and the standalone MIND distribution remains deprecated. Optional Python hosts require Python 3.10+ already available; Observatory can open directly in a browser. macOS launch, fresh-host discovery and narrow-viewport rendering require their own observations.

### Previous release: Free 3.4.0

### 3.4.0 — native project and research workspaces, 2026-09-26

Incorporates Dennis Project Bridge 0.4.0 and OMNARA campaign room 1.1.0 into their existing capability owners. These optional local interfaces create, import, edit and export native records, preserve examples as labeled scaffolds, and provide materially distinct skins. Project Bridge opens the same registry-discovered Nova project estate; it never silently creates an unbound fallback. The existing read-only Commonplace adapter binds that exact owner output. See [Visual workspaces](docs/VISUAL-WORKSPACES.md).

MIND remains 0.4.0, with the unchanged governing persona, Worldline 2, seventeen Cores and twenty-seven native roots. The update adds no selector, required daemon, local model or automatic external action. Windows component tests and source/package checks are bounded evidence; macOS launch and fresh-host discovery remain separate.

### Prior release: Free 3.3.0

### Nova Free 3.3.0 — worthwhile inquiry

Model Agnosticism now assesses the worth of further inquiry while preserving qualitative values, tacit recognition and useful ambiguity. The resident cue and deeper examples support choosing evidence, a draft or experiment, a changed frame, or proceeding at the resolution the purpose earns. A separate optional standard-library finite value-of-information calculator compares one inquiry followed by one action under declared probabilities, utilities and costs. Trellis 1.1.0, the governing persona, the seventeen-Core topology and state ownership remain unchanged. This is the Free 3.3.0 capability update; existing estate data and interfaces remain compatible.

### Previous release: Free 3.2.0

Worldline 2 rebuilds continuity around recognizable occurrences and source links. Survey months, topics, projects and projectless work; inspect revisions; capture coherent ordinary episodes under standing authority; control ordinary/off; and request a bounded scrollable HTML timeline. Cognitive Continuity 0.3.0 owns the existing episode store, policy, correction and forgetting. Embedded MIND 0.4.0 revises the existing Cognitive Continuity Faculty; the 17-Core topology and governing persona remain unchanged. Legacy project views remain explicitly available.

Current retention and privacy govern historical views. Existing episodes are partial legacy coverage, not a transcript import. Evolved stores require runtime 0.3.0 or newer; turn capture off while retaining a compatible runtime for behavior rollback. Source, package checks, installation and observed host behavior remain separate evidence.

### Preserved earlier release notes

### Nova the Optimal AI Free release notes

#### 3.1.5 â€” current skills, distinct release identity

2026-09-12 retrieval maintenance, v3.1.5 — Retrieval Intelligence adds provenance-preserving image caption and local transcription ingestion, with the same explicit media-evidence boundaries as the standalone skill.

2026-09-09 local maintenance, v3.1.5 — Giles now preserves temporal, contextual, and relational meaning through knowledge compilation, with bounded maintenance and outcome-aware procedural reuse. Continuity compilation and Worldline retain relevant context and validity metadata; Commonplace returns declared time and supersession alongside statements. Existing owner stores and persistence formats remain in place.

Publishes the accepted instruction cleanup and updated component versions as a distinct release. Agentic Coding keeps ordinary closeout proportionate; Nova Operations carries existing exact-scope authority through setup and maintenance; TestForge loads metered-verification detail at its task trigger. Dependency identities, delivery instructions, packages, and checksums agree with this release. Included component versions are Agentic Coding adapter 0.1.1, Cognitive Continuity 0.2.5, Agent Swarm Orchestration 0.3.1, and TestForge 2.0.0. TestForge CLI consumers must accept its current output without the formerly emitted `plan_sha256` field.

Nova retains her governing persona, MIND 0.3.1, seventeen Faculty cores, and twenty-seven skill roots. No new persistence schema, automatic migration, service, or ordinary runtime requirement is introduced.

#### 3.1.4 â€” version-only reissue

Reissues the current 3.1.3 contents under a new version so the distribution update can be applied again. Only release identity, version references, packaging metadata, and their checksums change. Agent behavior, persona, capabilities, component versions, and runtime code remain unchanged.

#### 3.1.3 â€” pragmatic skepticism without the probability cosplay

This is the first versioned release of the completed Model Agnosticism architecture. MIND 0.3.1 remains Nova's edition-invariant cognitive substrate: ordinary work uses qualitative, proportionate skepticism, preserves plausible alternatives, distinguishes observation from interpretation, and reframes when the available models stop fitting. It creates no ambient proposition ledger, mandatory rival list, or decorative numerical overhead.

The optional stateless Trellis 1.1.0 calculator remains capability-mediated and gated to consequential sequential problems with defensible formal inputs. Its v2 evidence-update and assumption-stress lanes keep evidence, scenarios, structural zeros, underflow, provenance, fit, model weights, and authority boundaries explicit. Agent Striving remains 0.4.0, and Mission Capsule v2 continues to support sparse open pursuits without fabricated acceptance criteria while preserving real bounded completion conditions.

The new product identity brings source, packages, customer guidance, shelf sidecars, and release assets onto one forward version. It changes no Nova estate schema, performs no automatic migration, and adds no local-model, network, persistence, hook, daemon, or ordinary Python requirement.

#### 3.1.2 â€” rival models without doctrinal capture

The 2026-09-04 same-version completion repair makes the architecture explicit: MIND is Nova's edition-invariant cognitive substrate, not a separate product or persona, and Model Agnosticism is ambient qualitative discipline across every edition. Ordinary work does not acquire a proposition ledger or counterfeit precision. Unqualified impossibility is reserved for logical contradiction; constraint-bound impossibility names its constraints.

Trellis advances to engine 1.1.0 and v2 contracts as an optional stateless instrument callable by any capability that meets the formal gate. Evidence updates are separated from assumption stress tests; structured step semantics reject duplicate, future, and wrong-cadence observations; receipts disclose normalization and bind the numerical kernel actually used; duplicate predictive models cannot manufacture comparison weight; fit summaries, pairwise likelihood ratios, and weight interpretations expose what the math does and does not establish. Declared observation dependence remains a hard refusal rather than receiving an invented discount.

The v2 time contract accepts timezone-bearing RFC-3339 with optional one-to-six-digit fractional seconds. Historical-prefix filtering requires strictly increasing `known_at`; equal batch timestamps are explicitly retrospective. Finite-log underflow is no longer confusable with structural zero: posterior rows retain log probabilities plus separate underflow and structural-zero indices, while model weights expose `log_weight`, `weight_status`, and `linear_weights_complete`. A finite underflow is missing linear representation, not zero support.

Evidence interpretation now follows the explicit `evidence_gate`: passed becomes `conditional_evidence_update`, failed becomes `diagnostic_only`, and a stress test becomes `scenario_only`. Exact structured provenance is required for observation mapping, parameters, priors, and calibration; evidence use additionally requires non-stipulated, pre-sequence provenance and predeclared candidate-selection and stopping rules. Calibration fit is `declared_threshold_arithmetic`; its `calibration_target_digest` binds candidate identities and ordered kernels, observation and stopping contracts, and observation-count bounds, while calibration truth remains false. Every `comparison_unit_id` must be unique and identical ordered kernels are rejected, but general observational equivalence is explicitly unvalidated. Receipts likewise keep provenance truth, candidate-selection truth, stopping-rule truth, observation independence, semantic truth, claim confidence, authority, and persistence false rather than smuggling them out of successful arithmetic.

MIND remains 0.3.1. Historical 1.0.0 and 1.0.1 receipts retain their original support boundaries: engine 1.0.0 dependency-bearing or input-unrecoverable probability fields remain unsupported, while 1.0.1 first enforced dependence refusal and an honest unevaluated tail. Structural v1 receipt acceptance does not promote old evidence into the v2 contract.

Agent Striving advances to the canonical 0.4.0 fourteen-file tree at commit 5bccd0867bf9905b7775741c7344a4570974c917. Goal objectives become compact performance seeds rather than disguised requirements records, while changing state remains with its proper project or continuity owner. Nova Free remains twenty-seven native skill roots with seventeen nested MIND Faculty Cores.

Nova's integrated MIND runtime now carries the sparse mission-capsule v2 contract: open pursuits need no invented acceptance rubric, bounded tasks retain their real completion conditions, terminal state stays coherent, and published v1 capsules remain readable through deterministic migration rather than being silently reinterpreted.

#### 3.1.1 â€” current pursuit and project custody

Agent Striving advances to the complete canonical 0.3.3 tree. It now preserves authorized durable direction without hardening ordinary conversation into campaigns, keeps named-project state with Project Management, resumes from the live edge, adapts without evidence ceremony, and rests naturally.

Dennis Stratton Project Management remains the accepted 0.3.0 Nova-bound package and is re-bound to its canonical source commit plus the explicit Nova estate overlay. The public site now leads with Nova Free's actual promise: create a capable AI agent quickly, easily, and without cost, then put a highly competent generalist to work immediately.

Agent Swarm Orchestration advances to the exact canonical 0.3.0 tree: twenty-six files bound to commit 31ab913afb4981daf7b2aa1d70687e90118183fc, runtime fingerprint ec4fd5afdee16512cb1561639521844d07a11300975633447766e419bc8886ca, and the refreshed six-file rights and privacy packet. It adds adaptive organization design above the preserved Direct, Enlist, Assemble, Chain, and Recover execution kernel.

Release construction now raw-validates every local and central ZIP filename as strict UTF-8, requires the ZIP UTF-8 flag for non-ASCII names, checks exact staged inventory, and reads every member before accepting an archive. Nova Free's current filenames remain ASCII; this is preventive hardening against the invalid-filename defect observed in the larger edition.

#### 3.1.0 — current foundation alignment

Free Nova now shares Nova Emergent 1.0.4's current foundational layer while retaining the Free edition's smaller practical capability ecology. MIND advances to 0.3.0 and adds Strategic Intelligence as its seventeenth nested Faculty Core.

Commonplace 0.2.0 and Dennis Stratton Project Management 0.3.0 become native Free foundations. Nova Operations rebases onto 1.0.4 so optional estates can govern Continuity, projects, people, reminders, deliberate notes, and rebuildable Concordance through one registry-backed launcher. Ordinary work still requires no estate, local model, embeddings, vector database, hook, or daemon.

The edition exposes twenty-seven native skill roots. Every committed canonical source pin remains current. Agent Striving receives the maintained 2.2.2 discovery metadata. Agent Swarm Orchestration remains at released 0.2.3; uncommitted vNext work in its source repository is deliberately not represented as a released version.

This source and any locally built archives remain a qualification candidate until the current bytes complete their own verification and any separately authorized publication occurs. The accepted 3.0.0 release and its receipts remain immutable historical evidence.
#### 3.0.0 â€” local release candidate

Free Nova has been rebuilt around the current Nova and MIND architecture.

The old two-plugin topology is replaced by one nova-the-optimal-ai plugin and one visible Nova front door. MIND 0.2.0 is resident inside Nova; sixteen Faculty Cores remain nested references instead of sibling handles. The mandatory prompt-submit hook, Ollama embedding model, vector database, MIND Core daemon, reminder bundle, and local association bootstrap are retired from the default product.

The edition exposes exactly twenty-five native skill roots. It adds current Agentic Coding, paired TestForge 1.1.7 operator and reviewer roots, Cognitive Continuity 0.2.4, Agent Swarm Orchestration 0.2.3, Nova Operations, the Officecraft operator and reviewer, OMNARA, the job-application and interview pair, and selected practical capabilities. Nova remains the user-facing collaborator; named specialist personas supply backstage craft unless requested.

Persistent state is optional. Free Nova requires only NOVA_DATA_ROOT, NOVA_CONTINUITY_HOME, DUNBAR_STORE, and CORKBOARD_HOME when an estate is configured. It tolerates larger-edition selectors without claiming their services and refuses .codex fallback.

Free 3.0.0 applies the standard public-Augment split license, reconciles the earlier same-owner component labels, and attaches rights custody to every complete and standalone distribution shape. The included licenses permit redistribution of the authentic, unmodified product under their terms. Local construction and verification do not claim fresh-host discovery, model behavior, publication, a tag, a push, a GitHub release, a GitHub Actions run on a GitHub-hosted runner, or a customer outcome.

#### Prior release line

The last published Free 2.x release was 2.1.3. Its two-plugin, forty-one-handle, prompt-hook and local-embedding architecture is preserved in Git history and is not the Free 3.0.0 runtime.
