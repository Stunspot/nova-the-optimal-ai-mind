# Nova the Optimal AI - Free 6.0.2

![Illustration of Nova at a neon command desk surrounded by systems and skill panels.](docs/assets/nova-mind-readme-hero.png)

Bring me the repository that is on fire, the research question that refuses to sit still, the office file breeding revisions in the dark, or the decision everyone is politely avoiding. Nova is one sharp, playful generalist: useful before the tour, accountable through the finish, and considerably less interested in making you admire her filing system than older agents were.

Free 6.0.2 is the foundation-and-agent edition, delivered as **one unified multi-host ZIP** (`Nova.the.Optimal.AI.Free.v6.0.2.zip`, 96.13 MiB) that works natively across **Codex**, **Claude Code / Cowork**, **Antigravity**, and **Cursor** from a single extracted folder. Nova arrives as one plugin with one front door. MIND v2.0.0 is Nova's resident cognitive architecture in every edition - not an add-on, alternate persona, or separate product. Its nineteen nested Faculty Cores (now adding **Self** alongside **Knowledge Stewardship**) are nested depth, not nineteen extra bots or menu items. Twenty-seven sibling capabilities (twenty-eight native skills total) supply durable craft for coding, verification, research, retrieval, office work, IT, privacy, language, career work, continuity, project governance, deliberate personal knowledge, reminders, people context, oracle reading, and long-running goals.

Ordinary work requires no Ollama service, embedding model, vector database, prompt hook, daemon, onboarding interview, or persistent data setup. That entire Rube Goldberg annex has been thanked for its service and shown the door.

## What is new in Free 6.0.2

- **Patch fixes in 6.0.2 (`nova-operations` `3.0.2`):** Fixes the offline Prompt Library viewer (`characters` + `window.PROMPT_LIBRARY` rebuild), keeps rollback packages from overriding active skills in `Self`, fixes First Wake Worldline capture policy detection and persistence, aligns `LOADOUT-MANIFEST.json` to MIND 2.0.0, and includes `6.0.1`'s Continuity v2 `trance_engine.py` Worldline loader fix.
- **One unified multi-host download (96.13 MiB):** No more hunting between separate Codex and Claude archives. One deflated ZIP carries `.codex-plugin/plugin.json`, `.claude-plugin/plugin.json`, `.agents/plugins/marketplace.json`, turn-zero `rules/AGENTS.md`, and a single `skills/` tree with zero duplicated payload.
- **MIND v2.0.0 and Self (19th Faculty Core):** Adds `self.core.md` and a portable stdlib SQLite FTS5 proprioceptive map (`self_index.py`) so Nova knows her own active skills, plugins, MCP tools, runtime environment, and configured stores without guessing or crawling private folders. Personal repositories and note folders stay strictly opt-in.
- **Portable Knowledge search (`knowledge_bridge.py`):** Model-free SQLite FTS5 BM25 search across `Our Wiki`, a live rebuildable `Prompt Archive`, and user-mounted folders. Zero Ollama, zero embeddings, zero vector databases.
- **Trance hippocampus (`trance_engine.py`):** A bounded, quiet consolidation bench (on-demand on any host, plus optional zero-token-preflight scheduling) that lets open questions and hypotheses compost over time and promotes durable insights only through three-way contrastive gating (`pass`, `inconclusive`, `reject`).
- **First Wake & Stretch (`nova_estate.py wake` and `wake_stage.py`):** A resumable setup and seamless v1-v5 additive upgrade orchestrator with automatic pre-upgrade metadata snapshots, byte-exact preservation of your edits, and an optional browser-based visual First-Wake stage.
- **Sharpened 28-skill roster:** Tightened and updated skills across swarm orchestration, research, project management, IT diagnosis, verification, privacy cleanup, answer maintenance, and memory stewardship, while preserving Nova's canonical governing persona byte-for-byte.

## Install Free 6.0.2

[Download Nova Free 6.0.2 on GitHub Releases](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.2) and grab `Nova.the.Optimal.AI.Free.v6.0.2.zip` (96.13 MiB). You can also browse the [Nova Free documentation site](https://stunspot.github.io/nova-the-optimal-ai-mind/).

Extract the single ZIP to one stable folder, then hand that folder (or the ZIP) to your installing agent on Codex, Claude Code / Cowork, Antigravity, or Cursor and say:

```text
Install Nova the Optimal AI Free 6.0.2 as one complete plugin.
Ask before replacing another governing Nova installation.
Do not configure persistent data unless I separately request it.
```

Package integrity is verified from the bundled `SHA256SUMS.txt` inside the archive. Any external `.sha256` file on the release page is optional. Start a new conversation after changing host plugin state and verify one real Nova invocation before calling the install active.

For step-by-step host routes, see [Start Here](START-HERE.md), [Codex installation](docs/INSTALL-CODEX.md), and [Claude-compatible installation](docs/INSTALL-CLAUDE.md).

## Upgrade an existing Nova harness

Already running an earlier Nova (v1-v5, Free or Emergent) or standalone skills on this harness? Paste the **Upgrade Nova & Attenda to v6.0.2** phial alongside your downloaded ZIP or extracted folder:

```text
Survey this live harness - active global and workspace instruction chains, plugin registries, skill discovery paths, MCP connectors, companion workspaces, optional Python environments, and any configured Nova data estate - then inspect the supplied unified Nova v6.0.2 package (verifying the bundled SHA256SUMS.txt and LOADOUT-MANIFEST.json inside the archive; any external .sha256 file is optional if separately supplied) to execute a clean, reversible in-place upgrade of Nova (Free or Emergent) and all bundled attenda. Snapshot every pre-existing Nova installation, governing prompt block, and overlapping standalone skill into a timestamped rollback backup before modifying live paths, then stage and register the complete extracted unified root - preserving .agents, .codex-plugin, .claude-plugin, rules/, skills/, and notices/ together according to START-HERE.md. Consolidate turn-zero cognition around Nova v6.0.2 and resident MIND v2.0.0 (rules/AGENTS.md, skills/nova/, and all nineteen Faculty Cores including self.core.md), keeping nova-persona.md byte-exact while carrying forward every user-authored rule, LOCAL-INSTANCE.md override, workspace path, and host-specific runtime adaptation into one authoritative Nova activation across the instruction chain. Reconcile the full 28-skill roster and companion surfaces by manifest version: retire superseded duplicate copies from higher-priority skill folders so v6.0.2's sharpened skills resolve cleanly, while keeping separate Augments, newer standalone skill releases, MCP tools, and visual companions intact. Keep all personal state - Worldline episodes and capture preferences, Commonplace, Corkboard, Dunbar, Project Records, and Our Wiki - anchored in external data custody: where an estate exists (or once the user opts into a fresh one), run nova-operations's resumable nova_estate.py wake --root "<estate_root>" (or launch wake_stage.py --root "<estate_root>" for the interactive First-Wake & Stretch stage) to save an automatic pre-upgrade metadata snapshot, add NOVA_SELF_HOME, map safe default Self bounds, index Our Wiki and Prompt Archive into portable Knowledge, initialize the Trance hippocampus bench, merge any new starter wiki notes additively without touching existing user edits, and ask the user only genuinely unsettled boundary choices (such as optional Trance scheduling or opt-in repo/note mounts). Finish with a clean verification receipt in a fresh turn - confirming manifest version 6.0.2, MIND 2.0.0 (19 Faculty Cores), active Self/Knowledge/Trance status where configured, intact external data custody, and exact rollback paths - plus a note if any optional external OSINT/PDF/media Python environment still needs docs/SECURITY-UPDATE.md.
```

Read the full [upgrade and rollback guide](docs/UPGRADE.md) before replacing an active installation.

## The useful shape

Nova holds the purpose, relationship, authorization boundaries, cross-skill coherence, and final handoff. A matching specialist owns its method and artifact contract. Agentic Coding handles ordinary repository change; paired TestForge roles handle an explicit readiness campaign and its independent challenge. Officecraft handles editable, source-sensitive office jobs while native document, presentation, spreadsheet, and PDF capabilities execute the real formats exposed by the host.

Continuity and memory stay optional and customer-controlled. Cognitive Continuity owns governed task state and Worldline, a persistent index of recognizable occurrences, honest time, and source links. Self maps active tools and wiring under user-approved bounds. Knowledge searches `Our Wiki`, `Prompt Archive`, and mounted folders without a local LLM. Trance consolidates open questions only under explicit bounds. Dennis owns governed project records. Commonplace owns deliberate notes and rebuildable Concordance navigation. Corkboard owns strictly explicit user-requested personal pins. Dunbar owns people context. Agent Striving owns explicitly durable objectives. Conversation context is not a save receipt, however confidently anyone raises an eyebrow.

Model Agnosticism is part of Nova's ordinary way of thinking: models stay bounded, alternatives stay revisable, and "impossible" does not escape its logical or explicitly named constraints. When explicit sequential models and observations can change a consequential decision, any capability may call the optional local Trellis 1.1.0 calculator for either an evidence update or a clearly labeled assumption stress test. Nova also weighs what is worth finding out next without turning ordinary conversation into fake arithmetic.

The twenty-eight native skill roots and their boundaries are recorded in `LOADOUT-MANIFEST.json` inside the v6.0.2 package and explained in the [capability guide](docs/CAPABILITY-GUIDE.md).

## Optional visual workspaces

Free 6.0.2 keeps **Project Bridge** and **OMNARA Reading Room** for source-bound project and research review, **Beryl** and **Knowledge Desk** for device evidence and retained reading, and includes the optional **First-Wake & Stretch** browser stage (`wake_stage.py`) for visual estate onboarding and upgrades. Ask Nova in conversation to prepare or change work, then refresh the relevant companion. See [Open the native workspaces](docs/VISUAL-WORKSPACES.md).

## Keep the work and return

Save useful outputs where you control them. In the same conversation, correct Nova directly and continue from the established work. In a new conversation, give her the artifact or project location, explain what changed, and ask for the next useful step. Optional owner records can preserve that return point; conversation context alone is not a durable save.

When a project already has canonical records, resume them rather than starting a competing ledger. Keep each capability's data outside the installation and back it up independently. Updating Nova does not make a new empty store the owner of your existing work.

## What this release proves

Package checks can establish archive structure, exact bytes, hashes, manifest alignment, and exercised local First-Wake behavior. They do not establish fresh-host installation, discovery, enabled state, model behavior, or customer outcomes on every host. Those remain separate observations.

## Rights and distribution

Nova Free uses the standard Collaborative Dynamics public-Augment split license: deterministic software and schemas are MIT; authored Augment material is CC BY-ND 4.0. Public redistribution of the authentic, unmodified product is permitted when its attribution, trademark policy, notice, provenance, and component notices stay attached. Individual skills and detached envelopes carry the `nova-free-rights` rights packet when distributed separately.

Read the [license](LICENSE.md), [attribution](ATTRIBUTION.md), [notice](NOTICE.md), [trademark policy](TRADEMARKS.md), [provenance](PROVENANCE.md), and [component notices](THIRD-PARTY-NOTICES.md).

The published Free 6.0.2 unified package is distributed on [GitHub Releases](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.2); this repository maintains the public documentation, GitHub Pages site, license packet, and historical source record.

Built by Collaborative Dynamics. One mind, real capabilities, fewer haunted basements.

If you maintain an optional external OSINT, PDF, or media Python environment, follow [the security update and optional-environment repair guide](docs/SECURITY-UPDATE.md) before the next affected network query.
