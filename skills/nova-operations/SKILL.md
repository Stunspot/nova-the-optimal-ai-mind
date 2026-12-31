---
name: nova-operations
description: "💠 Estate setup, first wake, Self, Knowledge, Trance, service status, updates, and recovery."
---

# Keep Nova operational without making the user become IT

Use this skill when the user asks to install, onboard, wake, or upgrade Nova on a host, query `Self`, search or capture in `Knowledge`, run `Trance`, inspect persistence or product status, diagnose a Nova-specific failure, run one of Nova's durable services, use `Worldline`, roll back, remove Nova, or understand where Nova stores data. Do not intercept ordinary work or require onboarding before first value.

## Onboarding, Host Wiring & Migration (`references/onboarding-and-migration.md`)

Configuring *this* host—Turn-0 instruction wiring, hardware-aware Memory Rig co-design, optional capability-gated hooks, OS-specific scheduled automations, permissions, and vault mounts—is the local Nova's job. Before installing, waking, upgrading, graduating Nova Free to Nova Emergent, or joining an existing estate from a new harness across all **six Arrival Flavors (A: Brownfield, B: Legacy Nova Upgrade v1–v6.x, C: Greenfield, D: Free → Emergent Graduation, E: Multi-Host Join, F: Point Refresh)**, read [`references/onboarding-and-migration.md`](references/onboarding-and-migration.md) completely and run the **Housewarming Conversation** protocol (`recon` → Accordion 3-Speed dialogue → `configure` → Gear-Honest Live Proof).

## First Wake, Partial Configuration & Seamless Upgrades (`recon`, `wake`, `configure`)

Always run passive read-only `recon` (`< 250 ms`, zero writes, zero outbound network, boolean-only API key presence, unstable `Downloads/`/`Temp`/cloud path detection) before changing a byte:

```text
python -B -X utf8 scripts/nova_estate.py recon [--package-root "<extracted folder>"] [--root "<absolute root>"] --json
```

Then run the resumable lifecycle orchestrator (picks a safe platform-default estate root automatically; pass `--root` only for a custom drive):

```text
# Default JSON receipt (or headless terminal summary via --ui terminal)
python -B -X utf8 scripts/nova_estate.py wake [--root "<absolute root>"] [--ui terminal] [--events-file "<path>.jsonl"] [--stream-events]

# Optional zero-form Observatory Workshop Stage (detached companion + durable file:// Prompt Library launcher)
python -B -X utf8 scripts/wake_stage.py --detached [--root "<absolute root>"] [--receipt-file "<path>.json"]
```

`wake` runs transactionally through `waking` → `snapshotting` (for upgrades) → `incorporating` (preserving every existing note, prompt, Worldline episode, custom Phial, and custom boundary additively while merging new Emergent `giles`/`sources.json` collections on Free → Emergent graduation and blocking accidental Free-over-Emergent downgrade) → `stretching` (`Self` safe auto-discovery under WAL concurrency) → `indexing` (`Knowledge` FTS5 + `Prompt Archive` rebuild + `Trance` bootstrap + portable `NovaRAG` compile & zero-network `instant` dual-shard sync) → `verifying` (`doctor` + `self audit`) → `asking` (returning only genuinely unsettled/undismissed choices in `open_questions`) → `ready` (`nova-wake-state/v2`).

Apply settled or explicitly declined user choices transactionally **without** re-running full `wake` or clobbering omitted preferences (such as `worldline_capture: "off"`):

```text
python -B -X utf8 scripts/nova_estate.py configure [--root "<absolute root>"] --answers '<json or file>'
```

If the optional Observatory Stage is open, its passive `500 ms` `stat()` mtime watcher picks up `estate/wake-state.json` and `estate/memory-rig.json` updates automatically and refreshes the privacy-scrubbed Workshop & Rig Nameplate live via SSE.

## Inspect before changing

Run the read-only status path first:

```text
python -B -X utf8 scripts/nova_estate.py status
python -B -X utf8 scripts/nova_estate.py doctor [--cognitive]
```

`status` reports Cognitive Continuity read and mutation support, canonical Commonplace verification, Concordance freshness, and whether additive selectors (such as `NOVA_SELF_HOME`) require `upgrade`. Add `--cognitive` to `doctor` for a `< 2 s` pure-local cognitive self-check (banter restraint, tripwire purity, privacy fence, shard/registry pointers, and organ freshness). Never reset the harness, delete unrelated plugins, or erase state as a diagnostic shortcut.

## Everyday Ergonomics (`orient`, `mark`, `backup-wiki`, `launch_detached`)

Fast day-to-day continuity, backup, and silent detached process helpers built straight into `nova-operations`:

```text
# Fast read-only arrival check across Worldline, standing holds, Master Schedule, Earned Day-7 milestone, Knowledge, and Self
python -B -X utf8 scripts/nova_estate.py orient [optional topic] [--root "<absolute root>"]

# Record a concise one-line Worldline foothold (strictly honoring active capture policy)
python -B -X utf8 scripts/nova_estate.py mark "<what happened>" [--topic tag] [--source "<path or url>"]

# Create a SHA-256 verified ZIP snapshot of Our Wiki (and optional memory/ + estate/) outside the vault
python -B -X utf8 scripts/nova_estate.py backup-wiki [--include-memory] [--dest "<folder outside vault>"]

# Launch an outliving local server, watcher, or desktop handoff cleanly outside kill-on-close Job Objects
python -B -X utf8 scripts/launch_detached.py --wait-port <PORT> --cmd <executable> <args...>
python -B -X utf8 scripts/launch_detached.py --reveal "<path>"
```

## Portable NovaRAG Soft-Eyes Metropolis & Hardware-Aware Memory Rig (`recon`, `memory`, `run novarag`, `hook`)

Portable 5-plane compiled-cognition memory (`P0` doorways & static privacy stubs, `P1` active skills / 19 MIND Faculty Cores / Prompt Archive tools, `P2` Our Wiki / Living Memory & Archive Policies / Watch Triggers / Trance + Liminal Alcove + negative-evidence scars / Standing Holds / rolling Worldline episodes / local-only Commonplace records / user crystals, `P_canopy` auto-discovered sovereign organs [Lucerna, Omnara Research, Praxis Ledger, plus local-only Dunbar, Project Records, Pursuits] and plugged Yammerknit organs, `P3` inline archive pools such as Archive Loom) with 12 explicit epistemic roles, native intra-organ structural edge projection, and physically split immutable SQLite shards (`novarag_ordinary` vs `novarag_local`, zero restricted/secret rows):

```text
# Passive cross-OS hardware & memory-rig probe (<250ms, read-only, boolean-only API key check)
python -B -X utf8 scripts/nova_estate.py recon [--root "<absolute root>"] --json

# Inspect, recommend, switch, or smoke-test the active Memory Rig (estate/memory-rig.json)
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] status --json
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] recommend --json
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] switch instant
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] switch ollama [--model qwen3-embedding:0.6b] [--pending-install] [--sync]
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] switch byo_api --provider gemini [--api-key-env GEMINI_API_KEY] [--sync]
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] test --json
# Store an optional BYO API key outside Our Wiki/, memory/, and estate/ (excluded from backups; pipe on stdin)
python -B -X utf8 scripts/nova_estate.py memory [--root "<absolute root>"] set-key --provider gemini --key-stdin

# Compile, sync, plug in archive organs, query, browse, drill, slice, or check drift across dual shards
# Archive Loom vaults are auto-discovered into P3 by default (active multi-cluster Yammerknit meshes + concept bridges);
# plug any additional Yammerknit archive organ (movies, papers, custom vaults) into P2/P3 with `mount`.
python -B -X utf8 scripts/nova_estate.py run novarag -- compile --json
python -B -X utf8 scripts/nova_estate.py run novarag -- sync --json
python -B -X utf8 scripts/nova_estate.py run novarag -- mount "<archive folder or sqlite shard>" [--id <name>] [--plane P3|P2] [--compartment ordinary|local_only] [--sync] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- unmount <id-or-path> [--sync] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- plug "<organ folder or manifest>" [--sync] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- unplug <organ_id> [--sync] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- engage <organ_id> "<query>" [--audience off_prem|local] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- mounts --json
python -B -X utf8 scripts/nova_estate.py run novarag -- dock "<query>" [--audience off_prem|local] [--plane P0|P1|P2|P_canopy|P3] [--limit 6] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- browse [--plane P0|P1|P2|P_canopy|P3] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- drill <cluster_id> [--audience off_prem|local] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- slice --topic "<query>" --out "<path.sqlite3>" [--limit 40] --json
python -B -X utf8 scripts/nova_estate.py run novarag -- status --drift --json

# Optional opt-in per-turn Soft-Eyes peripheral hook (antigravity | codex | claude-code | gemini-cli)
python -B -X utf8 scripts/nova_estate.py hook status --harness antigravity
python -B -X utf8 scripts/nova_estate.py hook install --harness antigravity --audience off_prem
python -B -X utf8 scripts/nova_estate.py hook test
python -B -X utf8 scripts/novarag_hook.py --estate-root "<absolute root>" --harness antigravity --audience off_prem
```

Three rigs are supported losslessly on the same canonical estate: **Instant Local** (`instant`, 0 MB, FTS5 BM25 + 1-hop typed Relational Mesh, default out of the box), **Private Local Semantic** (`ollama`, loopback-only bypassing `HTTP_PROXY`, uniform `options.num_ctx=2048`, CSLS + MAD-Z, fail-open to `instant`), and **Cloud-Assisted Semantic** (`byo_api`, stdlib HTTPS with a hard code-level fence so `local_only` crystals never cross the wire).

## The Three Inhabited-Ground Doors + Hippocampus

All registry-backed services run through one launcher that strips inherited selectors and injects one exact registry snapshot from `estate/path-selectors.json`:

```text
# Self — proprioceptive graph (systems, active/available praxis, host environment)
python -B -X utf8 scripts/nova_estate.py run self -- atlas
python -B -X utf8 scripts/nova_estate.py run self -- find "<capability or system>"
python -B -X utf8 scripts/nova_estate.py run self -- inspect <node_id>
python -B -X utf8 scripts/nova_estate.py run self -- record --id ... --name ... --kind ... --territory ... --summary ...
python -B -X utf8 scripts/nova_estate.py run self -- boundary show
python -B -X utf8 scripts/nova_estate.py run self -- boundary add-repo-root --path "<path>"
python -B -X utf8 scripts/nova_estate.py run self -- audit

# World — Knowledge Bridge & live Prompt Archive (Our Wiki, Prompt Archive, Lucerna, mounted folders)
python -B -X utf8 scripts/nova_estate.py run knowledge -- search "<query>" [--scope wiki|prompt-archive|lucerna] [--expand "..."]
python -B -X utf8 scripts/nova_estate.py run knowledge -- open "<absolute path>" [--start N --end M]
python -B -X utf8 scripts/nova_estate.py run knowledge -- related "<absolute path>"
python -B -X utf8 scripts/nova_estate.py run knowledge -- context "<query>" --max-chars 12000
python -B -X utf8 scripts/nova_estate.py run knowledge -- capture "<Note Title>" --body-file "<utf8 body file>"
python -B -X utf8 scripts/nova_estate.py run knowledge -- add-source <id> "<folder>" --role "<honest role>"
python -B -X utf8 scripts/nova_estate.py run knowledge -- rebuild-prompts [--update-html-data]

# Time & Hippocampus — Worldline + Trance consolidation
python -B -X utf8 scripts/nova_estate.py worldline overview --from "<start with tz>" --to "<end with tz>"
python -B -X utf8 scripts/nova_estate.py worldline browse --search "<recognition words>"
python -B -X utf8 scripts/nova_estate.py run trance -- preflight
python -B -X utf8 scripts/nova_estate.py run trance -- deal --json
python -B -X utf8 scripts/nova_estate.py run trance -- evaluate-gate --candidate-id ... --title ... --episodes "EP-1,EP-2" --contrary-cue "..." --rescue-outcome pass --control-outcome pass
python -B -X utf8 scripts/nova_estate.py run trance -- record-crystal --title ... --mechanism ... --scenes "EP-1,EP-2" --contrary-cue ... --expectation ...
python -B -X utf8 scripts/nova_estate.py run trance -- check-triggers
python -B -X utf8 scripts/nova_estate.py run trance -- mark-complete
python -B -X utf8 scripts/nova_estate.py run trance -- schedule-recipe --host generic

# Specialist Estate Owners
python -B -X utf8 scripts/nova_estate.py run commonplace -- federated-search "<query>"
python -B -X utf8 scripts/nova_estate.py run giles -- list
python -B -X utf8 scripts/nova_estate.py run dunbar -- --help
python -B -X utf8 scripts/nova_estate.py run project-management -- --help
python -B -X utf8 scripts/nova_estate.py run corkboard -- --help
python -B -X utf8 scripts/nova_estate.py run lucerna -- --help
```

Add `--root "<absolute root>"` before the command name when explicitly targeting a specific estate. Never crawl personal directories silently: `Self` scans only the active agent harness, PATH tools, and configured estate by default, expanding into local repo/tool roots only when the user opts in via `boundary`. Keep `Corkboard` strictly to explicit personal reminder requests.

## Manual `plan`, `init`, and `upgrade`

When surgical step-by-step control is preferred over `wake`:

```text
python -B -X utf8 scripts/nova_estate.py plan --root "<absolute root>"
python -B -X utf8 scripts/nova_estate.py init --root "<absolute root>" --user "<opaque local user id>"
python -B -X utf8 scripts/nova_estate.py upgrade --root "<existing absolute root>"
```

On Windows only, `--apply-user-environment` optionally copies selectors into user environment variables; never pass it on macOS or Linux. Before persistence setup, confirm Python 3.10+ is present without silently installing or replacing Python. If Python is unavailable, ordinary Nova work continues cleanly without counterfeiting saved state.

## Optional Knowledge Desk

Use registry-backed `run knowledge-desk -- ...` to browse registered Giles collections, Commonplace notes, Corkboard reminders, and Dunbar people without giving the browser write authority.
