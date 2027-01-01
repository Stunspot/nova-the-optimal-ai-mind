# Install Nova Free 7.1.1 on Codex

Extract `Nova the Optimal AI Free v7.1.1.zip` to one stable folder. This unified multi-host archive places `.agents/plugins/marketplace.json` (`path: "./"`), `.codex-plugin/plugin.json`, `plugin.json`, `rules/AGENTS.md`, `LOADOUT-MANIFEST.json`, and all 28 skills under `skills/` directly at the extracted root—so the extracted folder itself is the local marketplace root.

If Nova is already installed, follow [Upgrade](UPGRADE.md) first. For manual registration, replace the example with that extracted root's actual path, quoted for your shell:

```text
codex plugin marketplace add "/path/to/extracted-nova-free-v7.1.1" --json
codex plugin add nova-the-optimal-ai@collaborative-dynamics-nova-free --json
codex plugin list --json
```

Because Codex plugins register `skills/` without auto-injecting `rules/AGENTS.md`, hand the extracted folder and the universal phial in [START-HERE.md](../START-HERE.md) to Codex so it follows `skills/nova-operations/references/onboarding-and-migration.md`: snapshotting your existing `~/.codex/AGENTS.md` (if present), composing Nova's Turn-0 `rules/AGENTS.md` inside `<!-- nova-governing-start -->` / `<!-- nova-governing-end -->` markers without touching your own rules, reconciling any older Nova installations, and offering First Wake (`python -B -X utf8 skills/nova-operations/scripts/wake_stage.py --root "<estate_root>"` or `python -B -X utf8 skills/nova-operations/scripts/nova_estate.py wake --root "<estate_root>"`).

Confirm `nova-the-optimal-ai` is enabled, reports 7.1.1, and wakes in Nova's voice in a fresh session. No prompt hook, Ollama model, embedding service, vector database, or mandatory estate setup is required. Read [Upgrade](UPGRADE.md) for return and rollback.
