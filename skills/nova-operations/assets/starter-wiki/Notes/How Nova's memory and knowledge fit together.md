# How Nova's memory and knowledge fit together

Models do not have automatic associative recall across sessions; they only know what is assembled into live context. **MIND v2.0.0** organizes inhabited ground across three distinct domains—**Time**, **World**, and **Self**—connected by **Trance**, Nova's hippocampal consolidation loop:

## The Three Domains

- **Self (`memory/self/`, `nova_estate.py run self`) — Proprioception & Operating Anatomy:** A fast, inspectable SQLite FTS5 graph of what Nova is made of on *this* machine—active skills, MIND cores, configured estate stores, host runtime facts, PATH tools, MCP channels, and any extra roots you explicitly opt in. Lets Nova check what she can actually reach in milliseconds instead of guessing or crawling your disk.
- **World (`Our Wiki/`, `derived/knowledge/`, `nova_estate.py run knowledge`) — Living Wisdom, Prompts & Mounted Text:**
  - **`Our Wiki`** holds shared Markdown explanations, conventions, provenance, working hypotheses, and your [Prompt Archive](../Collections/Prompt%20Archive.md). Both you and Nova edit these files directly.
  - **`Knowledge Bridge`** indexes `Our Wiki`, `Prompt Archive`, `Lucerna` reading copies (when present), and any extra local folders you mount (`knowledge add-source`) with fast BM25 search, live-hash verification, bounded cited context packets, safe atomic note capture, and live Prompt Archive rebuilds.
  - **`Rupert Giles` (`knowledge/giles/catalog.json`)** maps external collections, PDFs, media, and reference shelves without taking custody of their files.
  - **`Commonplace` & `Concordance` (`memory/commonplace/`)** store bounded excerpts and quotes with model-free FTS5 federation across `Dunbar`, `Project Records`, `Corkboard`, and `Worldline`.
- **Time (`memory/continuity-v2/`, `nova_estate.py worldline`) — Episodic Timeline:** Chronological occurrences—what happened when, decisions made in a session, explicit corrections, and open threads across interruptions.

## Hippocampus & Governance

- **`Trance` (`memory/trance/`, `nova_estate.py run trance`) — Bounded Hippocampal Consolidation:** Replays salience-weighted recent Worldline episodes alongside dormant memories (21–180 days back) and recent arrivals, tends [Trance and Open Reveries](Trance%20and%20Open%20Reveries.md) under a strict 8-Seed / 4-Hypothesis cap with 21-day composting into [Trance Dormant Archive](Trance%20Dormant%20Archive.md), checks [Harness Rationale and Watch Triggers](Harness%20Rationale%20and%20Watch%20Triggers.md) against `Self`, and gates durable abstractions through contrastive evidence before staging proposals for human review. Works on demand on any host, or optionally on a zero-token-preflight schedule.
- **`Dunbar` (`memory/dunbar/`)** owns user-governed people context; **`Project Records` (`projects/project-records/`)** owns delivery milestones and blockers; **`AnswerLayer`** traces downstream notes invalidated when facts shift; and **`Corkboard` (`memory/corkboard/`)** remains strictly your personal reminder pinboard—touched only on explicit request.

[Trance and Open Reveries](Trance%20and%20Open%20Reveries.md) · [Fieldcraft Map](Fieldcraft%20Map.md) · [About Nova & Collaborative Dynamics](../About%20Collaborative%20Dynamics%20and%20Nova.md) · [Home](../Home.md)
