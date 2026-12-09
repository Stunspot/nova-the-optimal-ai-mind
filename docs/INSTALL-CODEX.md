# Install Nova Free 6.0.1 on Codex

Download the single unified archive `Nova.the.Optimal.AI.Free.v6.0.1.zip` (96.13 MiB) from [GitHub Releases v6.0.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.1) and extract it to one stable folder.

That extracted root already contains `.agents/plugins/marketplace.json` (`path: "./"`), `.codex-plugin/plugin.json`, `rules/AGENTS.md`, and `skills/` - there is no nested `codex` subfolder to hunt for. Verify package integrity against the bundled `SHA256SUMS.txt` inside the archive; any external `.sha256` file is optional.

## Register the local marketplace and add Nova

Replace the example path with your actual extracted folder path, quoted for your shell:

```text
codex plugin marketplace add "/path/to/extracted-nova-free-6.0.1" --json
codex plugin add nova-the-optimal-ai@collaborative-dynamics-nova-free --json
codex plugin list --json
```

If an earlier governing Nova installation is already registered, record its marketplace path and keep the previous package for rollback before replacing it. Use Codex's supported marketplace remove/add route to point to the new v6.0.1 root, then install the plugin again. Marketplace `upgrade` refreshes Git snapshots, not a local ZIP; replacing files on disk alone does not refresh an installed plugin.

## Verify in a new task

Confirm `nova-the-optimal-ai` is enabled and reports version `6.0.1`. Apply any refresh or restart Codex requires, open a new task, and explicitly invoke `$nova` on one small real task. If installation fails or an older version remains active, keep the exact error and inspect the supported installation route rather than deleting caches or user data.

Read [Upgrade](UPGRADE.md) for upgrading existing v1-v5 estates and rolling back safely.

No prompt hook, Ollama model, embedding service, vector database, or persistent estate is required. Existing owner-managed data stays outside the installation and never under `.codex`. When you want optional persistent memory (`Self`, `Knowledge`, `Trance`, `Worldline`), run `nova_estate.py wake` or `wake_stage.py` as described in [Start Here](../START-HERE.md).
