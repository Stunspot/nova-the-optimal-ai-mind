# Install Nova the Optimal AI Free 6.0.1

Nova the Optimal AI Free 6.0.1 is one product and one plugin, delivered as a single unified multi-host ZIP (`Nova.the.Optimal.AI.Free.v6.0.1.zip`, 96.13 MiB) for **Codex**, **Claude Code / Cowork**, **Antigravity**, and **Cursor**. Download it from [GitHub Releases v6.0.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.1), install it on your chosen harness, start a fresh task, and ask Nova for one useful piece of work. Ordinary use needs no local model, embedding service, vector database, prompt hook, daemon, or persistent estate.

The edition contains twenty-eight native skills (one Nova front door plus twenty-seven sibling specialists) and nineteen nested MIND v2.0.0 Faculty Cores, now adding **Self** alongside **Knowledge Stewardship**. MIND is Nova's cognitive architecture, not another product to install. Optional persistent memory (`Self`, `Knowledge`, `Trance`, `Worldline`, and owner stores) and optional visual workspaces stay outside your plugin folder and do not precede your first conversation.

## One unified ZIP, all supported hosts

Extract `Nova.the.Optimal.AI.Free.v6.0.1.zip` to one stable folder. Every host reads from that same extracted root with zero duplicated payload:

- **Codex:** `.codex-plugin/plugin.json` + `.agents/plugins/marketplace.json` (`path: "./"`) + `skills/`
- **Claude Code / Cowork / Antigravity / Cursor:** `.claude-plugin/plugin.json` + `rules/AGENTS.md` + `skills/`
- **Manual single-skill upload (Claude Desktop / Chat):** individual skill folders under `skills/<skill-name>/` (preserve the rights packet and `nova-free-rights` notices if detaching skills)

Verify package integrity against the bundled `SHA256SUMS.txt` inside the archive. Any external `.sha256` file on the release page is optional.

## Give the package to an installing agent

Attach `Nova.the.Optimal.AI.Free.v6.0.1.zip` (or point to the extracted folder) on the harness where Nova should run and say:

```text
Install Nova the Optimal AI Free 6.0.1 as one complete edition.
Preserve my existing plugins, skills, tools, connectors, project instructions, and data.
Resolve another governing Nova installation before replacement; ask when that choice has not been made.
Do not configure persistent state unless I separately request it.
```

Installation authorizes package installation on that harness. It does not authorize data import, account changes, messages, purchases, publication, a local model, background services, or persistent Nova data.

## Manual Codex route

Extract `Nova.the.Optimal.AI.Free.v6.0.1.zip` to a stable folder. Register that exact extracted root (the folder containing both `.agents/plugins/marketplace.json` and `.codex-plugin/plugin.json`) as the local marketplace:

```text
codex plugin marketplace add "/path/to/extracted-nova-free-6.0.1" --json
codex plugin add nova-the-optimal-ai@collaborative-dynamics-nova-free --json
codex plugin list --json
```

Use your actual path and shell quoting. Confirm version `6.0.1` and enabled state, refresh or restart the host as required, then open a new task and verify one real invocation of Nova. If an older local marketplace is still registered, follow [Codex installation](docs/INSTALL-CODEX.md) and [Upgrade](docs/UPGRADE.md) to replace the binding while preserving rollback and user data. A copied folder on disk is not an observed installation.

## Claude-compatible, Antigravity, and Cursor routes

Use the complete extracted root folder (`.claude-plugin/plugin.json`, `rules/AGENTS.md`, `skills/`, and root rights notices) through your host's local plugin or rules-and-skills route. Follow [Claude-compatible installation](docs/INSTALL-CLAUDE.md) for discovery, invocation, and single-skill fallback. Preserve the root license and notices (or each skill's `nova-free-rights` envelope when detaching individual skills). A selected subset does not establish complete-edition behavior.

## Optional persistent state and First Wake

Talk to Nova immediately without setup. When you want durable memory (`Self` proprioception, `Knowledge` search over `Our Wiki` and `Prompt Archive`, the `Trance` hippocampus bench, `Worldline` continuity, project records, Commonplace notes, people context, or explicit reminders), run the resumable First-Wake orchestrator from the extracted package root:

```text
python -B -X utf8 skills/nova-operations/scripts/nova_estate.py wake --root "<your estate folder>"
```

Or open the interactive browser **First-Wake & Stretch** stage:

```text
python -B -X utf8 skills/nova-operations/scripts/wake_stage.py --root "<your estate folder>"
```

First Wake works for both brand-new estates and v1-v5 upgrades: it takes an automatic pre-upgrade metadata snapshot, adds `NOVA_SELF_HOME`, preserves your existing notes and episodes byte-for-byte, asks only genuinely unsettled boundary choices, and never stores Nova-owned state under `.codex`. Python 3.10 or newer must already be available for deterministic persistent services; the package does not silently install or replace Python.

## Open a useful workspace

Open **Project Bridge** to see what can move your projects forward and what depends on it. Follow an **OMNARA Reading Room** report from its conclusions into the passages behind them. Compare computer observations with their original logs in **Beryl**, or find and read retained material in **Knowledge Desk**. Use the optional **First-Wake & Stretch** stage to configure or upgrade your memory estate visually. Ask Nova in conversation to prepare or change work, then refresh the relevant companion. The Observatory, AnswerLayer, Giles, and Oracle Reading remain conversational skills.

Read [Open the native workspaces](docs/VISUAL-WORKSPACES.md) for the exact launcher, prerequisites, first task, and recovery. Conversation with Nova remains available without opening any app.

## Upgrading from Free v1-v6.0.0

Earlier Free editions and 6.0.1 share the `nova-the-optimal-ai` plugin ID. Extracting 6.0.1 beside an older version is safe staging, while installing it replaces that active plugin binding. Preserve the old package and back up any important records before replacement, then follow the [upgrade and rollback guide](docs/UPGRADE.md) (or paste the `Upgrade Nova & Attenda to v6.0.1` phial in [README.md](README.md)). If you run into trouble, see the [troubleshooting guide](docs/TROUBLESHOOTING.md).

## Your persistent past

Ask Nova to set up Worldline when you want a source-linked timeline of ordinary conversations and work. Choose ordinary capture or off once; an existing explicit standing choice already applies. Ask "What have we been doing this month?" to survey it. See [Worldline](docs/WORLDLINE.md) for capture, privacy, coverage, and rollback.

If you maintain an optional external OSINT, PDF, or media Python environment, follow [the security update and optional-environment repair guide](docs/SECURITY-UPDATE.md) before the next affected network query.
