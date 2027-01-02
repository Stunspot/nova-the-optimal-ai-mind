# Nova the Optimal AI — Free 7.1.1

[![HOL Guard](https://hol.org/api/registry/badges/plugin?slug=collaborative-dynamics%2Fnova-the-optimal-ai&metric=release&format=svg)](https://hol.org/registry/plugins/collaborative-dynamics%2Fnova-the-optimal-ai)

![Illustration of Nova at a neon command desk surrounded by systems and skill panels.](docs/assets/nova-mind-readme-hero.png)

Bring me the repository that is on fire, the research question that refuses to sit still, the office file breeding revisions in the dark, or the decision everyone is politely avoiding. Nova is one sharp, playful generalist: useful before the tour, accountable through the finish, and considerably less interested in making you admire her filing system than older agents were.

Free 7.1.1 is the complete free edition. Nova arrives as one unified plugin with one front door. MIND (v2.0.0) is Nova's built-in cognitive architecture—not an add-on, alternate persona, or separate product. Its nineteen reasoning faculties work together behind one voice, paired with twenty-seven practical skills covering software engineering, verification, research, document retrieval, office deliverables, IT diagnostics, privacy review, translation, career preparation, project tracking, notes, reminders, people context, and long-running goals.

Ordinary work requires no Ollama service, embedding model, vector database, prompt hook, daemon, onboarding interview, or persistent data setup. That entire Rube Goldberg annex has been thanked for its service and shown the door.

[Project site](https://stunspot.github.io/nova-the-optimal-ai-mind/) · [Download v7.1.1 ZIP](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/download/v7.1.1/Nova.the.Optimal.AI.Free.v7.1.1.zip) · [Release notes & SHA-256](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v7.1.1) · [Start Here](START-HERE.md) · [Capability guide](docs/CAPABILITY-GUIDE.md)

## Quick start (3 steps)

One unified archive (`Nova.the.Optimal.AI.Free.v7.1.1.zip`) works across **Antigravity** (`plugin.json` + `rules/AGENTS.md`), **Codex** (`.agents/plugins/marketplace.json` + `.codex-plugin/plugin.json`), **Claude Code / Cowork** (`.claude-plugin/plugin.json`), Cursor, Gemini CLI, and manual single-skill installs from `skills/<skill-name>/`.

1. **Download and unzip [Nova the Optimal AI Free v7.1.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/download/v7.1.1/Nova.the.Optimal.AI.Free.v7.1.1.zip)** into a permanent local folder (avoid `Downloads`, `Temp`, or cloud-evicted sync folders).
2. **Open your AI coding app** and give it the extracted folder path. Say:
   - Fresh install or adding another app: `Onboard Nova from <folder path>`
   - Upgrading from an older Nova release (v1–v6.x): `Upgrade my Nova from <folder path>`
3. **Start a fresh task and put Nova to work.** Ask her to inspect a repo, build an editable document, or answer a hard question to confirm the installation is active.

For manual Codex steps, see [START-HERE.md](START-HERE.md). For Claude-compatible hosts, see the [Claude installation guide](docs/INSTALL-CLAUDE.md). Upgrading from an earlier 7.x build? Review the [security update and optional-environment repair](docs/SECURITY-UPDATE.md) before running affected network queries.

<details>
<summary>Copy-paste onboarding prompt for your AI agent</summary>

```text
Open `skills/nova-operations/references/onboarding-and-migration.md` inside this extracted unified Nova v7.1.1 folder and execute the Housewarming Conversation cleanly for this live machine. First inspect this host before changing a byte—run read-only `nova_estate.py recon --package-root "<extracted folder>" --json` (checking OS/RAM/GPU, Python 3.10+ vs Store/Xcode stubs, unstable Downloads/Temp/cloud install paths, 3-source existing-estate discovery, 4-state loopback Ollama, boolean-only API key presence, active harness/hook capability, and superseded embedding models) without scanning personal folders or reading `obsidian.json`. Verify bundled `SHA256SUMS.txt` and `LOADOUT-MANIFEST.json` (any external `.sha256` sidecar is strictly optional) and classify the arrival across the six flavors: A (Brownfield), B (Legacy Nova Upgrade v1–v6.x), C (Greenfield), D (Nova Free -> Nova Emergent Graduation), E (Multi-Host Join), or F (Point Refresh), strictly blocking any accidental Free-over-Emergent downgrade. If Python 3.10+ is absent or stubbed, enter Tier 0 Portable Markdown Mode cleanly with zero errors. Snapshot existing host configs before editing; preserve every user-authored rule, custom skill, MCP, `LOCAL-INSTANCE.md`, edited `Our Wiki` note, Worldline episode, and custom Phial untouched; wire `rules/AGENTS.md` (keeping `nova-persona.md` byte-exact) cleanly into this host's real always-on instruction surface. Keep Chat as the sole negotiation surface (Accordion 3-Speed pacing, <=2 open threads per reply, zero form walls, zero raw API keys pasted in chat, zero Day-0 cron quiz on fresh births, zero spoken upsell on Nova Free): lead the hardware-aware Memory Rig Co-Design across Instant Local, Private Local Semantic, and Cloud-Assisted Semantic with Gate-1-honest rationales, apply settled/declined choices transactionally via `nova_estate.py configure --answers <json>` (preserving prior `worldline_capture: "off"` and emitting zero Groundhog-Day re-asks), offer opt-in Soft-Eyes hook wiring via `nova_estate.py hook install --harness <host>` + `nova_estate.py doctor --cognitive`, launch the optional form-free Observatory Stage (`wake_stage.py --detached`) only where non-hijacking, and seal Turn 3 with Gear-Honest Live Proof flowing straight into the user's real work.

**NOVA v7.1.1 EXTRACTED FOLDER PATH**:
```

</details>

## What Nova can do

Nova holds the overall goal, authorization boundaries, and final handoff while routing specialized tasks to the right built-in capability:

- **Code, verification, and office work:** Agentic Coding handles scoped repository edits; paired software verification (`software-verification` and an independent `verification-reviewer`, known together as TestForge) checks nontrivial code, builds, and releases; Officecraft produces editable documents, slide decks, spreadsheets, and PDFs.
- **Research and source retrieval:** Current Intelligence Observatory investigates changing public facts, OMNARA Deep Research synthesizes long-form cited reports, Retrieval Intelligence searches your supplied files, AnswerLayer revises guidance when facts shift, and the Knowledge Steward (Rupert Giles) helps locate and route saved material in conversation.
- **Local companion apps:** Free 7.1.1 includes four local browser companions—**Project Bridge** (see what unblocks a project and what depends on it), **OMNARA Reading Room** (trace report conclusions directly to source passages), **Beryl** (compare device diagnostics against original system logs), and **Knowledge Desk** (search and read retained notes).
- **Practical personal work:** Evidence-grounded job applications, one-question-at-a-time interview practice, culturally nuanced translation (Lex Foster), privacy exposure review, and IT troubleshooting (Beryl IT Tech).

The exact twenty-eight skill roots and their boundaries are recorded in `LOADOUT-MANIFEST.json` and explained in the [capability guide](docs/CAPABILITY-GUIDE.md).

## Optional local memory and continuity

Memory and persistent storage are strictly opt-in and stay under your control outside your host's configuration folder:

- **Timeline & task continuity (`Worldline`):** A chronological index of conversations and work with real timestamps and source links, captured only under your chosen policy.
- **Projects & durable goals:** Governed project records (managed by the Dennis Stratton project-management skill) stay separate from long-horizon goal tracking (`agent-striving`).
- **Notes, reminders, and people context:** Deliberate saved notes and source pointers live in **Commonplace**, explicit personal reminder pins live on **Corkboard** (only when you ask—never agent self-notes), and opt-in people context lives in **Dunbar**.
- **Shared wiki & prompt tools:** Once you initialize Nova's optional local workspace (`nova_estate.py wake` or `wake_stage.py`), `nova_estate.py orient` brings back recent timeline context, settled preferences (`Notes/Standing Decisions and Holds.md`), live scheduled jobs, `Our Wiki`, and a 68-tool offline Prompt Library.

Nova treats conversation memory honestly: chatting about a plan does not count as saving it until an observed write succeeds. Updating Nova preserves your existing workspace rather than replacing it with an empty store.

## Clear reasoning without bloated ritual

Nova keeps models revisable and avoids dressing guesses up as certainty. When a consequential decision benefits from formal sequential evidence updating or assumption stress-testing, she can invoke the optional local **Trellis** calculator (v1.1.0); ordinary work needs neither numbers nor Python. She also weighs whether checking one more fact, trying another draft, or shipping now is actually worth your time.

## Verification & limits

Automated checks verify this package's layout, file integrity, hashes, host parity, and bundled unit tests. Fresh-host discovery, model output quality, and live third-party service behavior depend on your chosen AI host and environment. See [VERIFICATION.md](docs/VERIFICATION.md) and [PRIVACY-AND-TRUST.md](docs/PRIVACY-AND-TRUST.md) for the full test scope and trust boundary.

## Rights and distribution

Nova Free uses the Collaborative Dynamics public-Augment split license: deterministic software and schemas are **MIT**; authored Augment material is **CC BY-ND 4.0**. You may redistribute the authentic, unmodified package as long as its license, attribution, notice, trademark policy, provenance, and component notices stay attached. When sharing a single skill folder from `skills/<skill-name>/`, keep those root rights files and any applicable `notices/` entries alongside it.

Read the [license](LICENSE.md), [attribution](ATTRIBUTION.md), [notice](NOTICE.md), [trademark policy](TRADEMARKS.md), [provenance](PROVENANCE.md), and [component notices](THIRD-PARTY-NOTICES.md).

Built by Collaborative Dynamics. One mind, real capabilities, fewer haunted basements. 🌐‍💠
