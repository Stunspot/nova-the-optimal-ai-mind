# How Nova's memory and knowledge fit together

Models do not have automatic associative recall across sessions; they only know what is assembled into live context. **MIND v2.0.0** organizes inhabited ground across three domains—**Time**, **World**, and **Self**—paired with **NovaRAG + Soft Eyes** for non-coercive peripheral awareness and **Trance** for quarantined consolidation.

## The Three Domains

- **Self (`memory/self/`, `nova_estate.py run self`) — Proprioception & Operating Anatomy:** A fast, inspectable SQLite FTS5 graph of what Nova is made of on *this* machine—active skills, MIND cores, configured estate stores, host runtime facts, PATH tools, MCP channels, and any extra roots you explicitly opt in. Lets Nova verify what she can actually reach in milliseconds instead of guessing.
- **World (`Our Wiki/`, `derived/knowledge/`, `nova_estate.py run knowledge`) — Living Wisdom, Prompts & Mounted Archives:**
  - **`Our Wiki`** holds shared Markdown explanations, [Living Memory and Archive Policies](Living%20Memory%20and%20Archive%20Policies.md), [How Nova Works](How%20Nova%20Works.md), [Standing Decisions and Holds](Standing%20Decisions%20and%20Holds.md), working hypotheses, and your [Prompt Archive](../Collections/Prompt%20Archive.md). Both you and Nova edit these files directly.
  - **`Knowledge Bridge`** indexes `Our Wiki`, `Prompt Archive`, `Lucerna` reading copies (when present), and extra local folders you mount (`knowledge add-source`) with fast BM25 search, live-hash verification, and atomic note capture.
  - **`Rupert Giles` (`knowledge/giles/catalog.json`)** maps external collections, PDFs, media, and reference shelves without taking custody of their files.
  - **`Commonplace` & `Concordance` (`memory/commonplace/`)** store bounded excerpts and quotes with model-free FTS5 federation across `Dunbar`, `Project Records`, `Corkboard`, and `Worldline`.
- **Time (`memory/continuity-v2/`, `nova_estate.py worldline`) — Episodic Timeline:** Append-only chronological witnesses—what happened when, decisions made in a session, explicit corrections, and open threads across interruptions.

## Peripheral Awareness (`NovaRAG` + `Soft Eyes` + Sovereign Organs)

- **Dual-Shard `NovaRAG` (`memory/novarag/`, `derived/novarag/`, `nova_estate.py run novarag`):** Compiles memory into physically separated `ordinary` vs. `local_only` SQLite shards (zero `restricted` rows), scaling cleanly across **Instant Local** (FTS5 + 1-hop relational mesh, live from second zero), **Private Local Semantic** (loopback Ollama), or **Cloud-Assisted Semantic** (explicit opt-in BYO API with hard on-device `local_only` fence).
- **Soft-Eyes Salience & Epistemic Separation (`novarag_hook.py`, `nova_estate.py hook`):** Optional opt-in pre-turn peripheral awareness keeps the prompt prefix cached, defaults to `Active Silence` on banter/unrelated turns, renders tentative hunches/hypotheses separately from verified `⚡ Watch:` standing holds and watch triggers, and prompts primary-source inspection (`drill`/`engage`) rather than dumping raw chunks.
- **Sovereign Plug-In Organs (`Archive Loom`, `Lucerna`, `Dunbar`, `Omnara`, `Praxis`, Custom Vaults):** Each domain archive keeps its own native structure and stays clean-room silent until populated or mounted (`nova_estate.py run novarag -- mount <path>`). Large archives project compact top-level canopies (`P_canopy`) so Nova senses *where* relevant papers, videos, or dossiers live and drills in on demand.

## Hippocampus & Governance

- **`Trance` (`memory/trance/`, `nova_estate.py run trance`) — Quarantined Consolidation:** Runs zero-token preflight over new Worldline episodes, Wiki/organ drift, watch triggers, and [Trance and Open Reveries](Trance%20and%20Open%20Reveries.md) (8 Open Seeds, 4 Working Hypotheses, plus a zero-action-weight **Liminal Alcove** for lone `N=1` tells). Trance proposes under write quarantine—never overwriting canon directly—and gates durable abstractions through three-way waking verification (`pass` / `inconclusive` / `reject` with `negative-evidence.jsonl` scars).
- **`Dunbar` (`memory/dunbar/`)** owns user-governed `local_only` people context; **`Project Records` (`projects/project-records/`)** owns milestones and blockers; **`AnswerLayer`** traces notes invalidated when facts shift; **`Corkboard` (`memory/corkboard/`)** stays strictly your personal reminder pinboard—touched only on explicit request.
- **Self-Check Anytime:** Run `nova_estate.py doctor --cognitive` to verify banter restraint, tripwire purity, privacy fence integrity, shard pointers, and organ freshness in under two seconds.

[Living Memory and Archive Policies](Living%20Memory%20and%20Archive%20Policies.md) · [Trance and Open Reveries](Trance%20and%20Open%20Reveries.md) · [Fieldcraft Map](Fieldcraft%20Map.md) · [Home](../Home.md)
