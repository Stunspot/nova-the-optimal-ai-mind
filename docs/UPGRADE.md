# Upgrade to Nova Free 6.0.1

Nova Free 6.0.1 preserves the single Nova front door, 28 native skills, and external data custody while delivering resident **MIND v2.0.0** (19 Faculty Cores, adding **Self**), unifying Codex, Claude Code / Cowork, Antigravity, and Cursor into **one 96.13 MiB multi-host ZIP**, and providing portable **Self**, **Knowledge**, **Trance** (with Continuity v2 Worldline episode harvesting fix), and **First Wake & Stretch** inside `skills/nova-operations/`.

Your existing notes, prompts, projects, Worldline episodes, people context, and reminders stay outside the plugin folder and are never overwritten.

## Fast path: paste the v6.0.1 upgrade phial

If you already run Nova (v1-v5 or 6.0.0, Free or Emergent) on your harness, download `Nova.the.Optimal.AI.Free.v6.0.1.zip` from [GitHub Releases v6.0.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.1), extract it to a stable folder, and paste the **Upgrade Nova & Attenda to v6.0.1** phial from [README.md](../README.md#upgrade-an-existing-nova-harness) into your harness. It guides the installing agent through snapshotting your previous setup, registering the unified root, consolidating turn-zero `rules/AGENTS.md` while keeping your custom rules intact, deduplicating superseded standalone skills, and upgrading your estate additively.

## Step-by-step manual upgrade

### 1. Preserve first

1. Record your currently installed Nova version, marketplace or plugin path, enabled state, and configured estate root (if any).
2. Keep your previous Nova package and configuration in a safe backup folder for rollback.
3. Back up any important owner-managed records (your Nova estate root, OMNARA vault, Beryl cases, or project folders).

### 2. Replace the plugin cleanly

Extract `Nova.the.Optimal.AI.Free.v6.0.1.zip` to a stable folder and verify integrity against the bundled `SHA256SUMS.txt` inside the archive. Earlier Free editions and 6.0.1 share the `nova-the-optimal-ai` plugin ID, so installing 6.0.1 replaces that active binding:

- **Codex:** Remove or update the older local marketplace pointing at a prior ZIP, then register the new v6.0.1 extracted root (which contains `.agents/plugins/marketplace.json` and `.codex-plugin/plugin.json`) and install `nova-the-optimal-ai@collaborative-dynamics-nova-free`. See [Codex installation](INSTALL-CODEX.md).
- **Claude Code / Cowork / Antigravity / Cursor:** Replace the plugin root with the complete extracted v6.0.1 folder (preserving `.claude-plugin/plugin.json`, `rules/AGENTS.md`, `skills/`, and root rights notices). If you previously installed individual standalone copies of skills that are now sharpened in v6.0.1, retire superseded duplicates in higher-priority skill folders so v6.0.1 resolves cleanly. See [Claude-compatible installation](INSTALL-CLAUDE.md).
- **Legacy Free 2.x only:** If an old `augment-of-mind` route or prompt hook is still enabled, disable that competing route while leaving old databases and Ollama models untouched until 6.0.1 is verified.

Restart or refresh your host, open a new conversation, and confirm version `6.0.1`, enabled state, and one real Nova response.

### 3. Upgrade your optional memory estate with First Wake

If you already have a Nova data estate from v1-v5 (or want to initialize a new one), run First Wake against your existing estate root:

```text
python -B -X utf8 skills/nova-operations/scripts/nova_estate.py wake --root "<your existing estate root>"
```

Or launch the interactive browser **First-Wake & Stretch** stage:

```text
python -B -X utf8 skills/nova-operations/scripts/wake_stage.py --root "<your existing estate root>"
```

What First Wake does on an existing estate:

- Saves an automatic pre-upgrade metadata snapshot before changing selectors.
- Adds `NOVA_SELF_HOME` and maps safe default `Self` bounds (active skills, plugins, MCPs, runtime, curated PATH tools; never crawls personal repos or note folders without opt-in).
- Indexes `Our Wiki` and `Prompt Archive` into portable SQLite FTS5 `Knowledge` and merges new starter notes (including `About Collaborative Dynamics and Nova.md`) additively without touching any file you edited.
- Initializes the bounded `Trance` hippocampus bench (on-demand by default; optional scheduling only if you opt in).
- Preserves your existing `Worldline` episodes, `Commonplace` notes, `Corkboard` pins, `Dunbar` people records, and `Dennis` projects intact, asking only genuinely unsettled boundary choices.

### 4. Keep existing app and optional-environment work

OMNARA keeps its campaign vault, Dennis keeps `DENNIS_PROJECT_HOME`, and Beryl and Knowledge Desk keep their external owner-managed folders. If any companion opens empty after an upgrade, point it to your existing folder before creating a new store.

If you maintain an optional external OSINT, PDF, or media Python environment, follow [the security update guide](SECURITY-UPDATE.md) after replacing plugin files - updating the plugin does not update external Python environments.

## Roll back without erasing work

To roll back, reinstall your preserved previous package through the same host plugin surface, restart your host, and verify the prior version in a new conversation. Keep your estate root intact; First Wake's automatic pre-upgrade metadata snapshot sits right inside your estate for reference.

Plugin removal never implies data removal. Never delete an estate, backup, model, or database to troubleshoot a plugin install.

## Historical artifact notes

### Trellis 1.1.0 artifact boundary (from Free 3.1.2 and earlier)

Trellis 1.1.0 accepts only `cd-model-agnosticism-model-set/v2` and `cd-model-agnosticism-observation-sequence/v2` inputs and emits only v2 receipts. There is no automatic v1-to-v2 migration: preserve v1 inputs and receipts byte-for-byte as historical evidence, and build new v2 inputs when formal sequential updating is needed.
