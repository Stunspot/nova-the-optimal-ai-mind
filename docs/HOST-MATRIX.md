# Where to start on each host

Extract **Nova the Optimal AI Free v7.0.0.zip** once. Give the host the folder containing [START-HERE.md](../START-HERE.md). All 28 skills and the host manifests share that root.

| Host | Use the extracted root | Check on this machine |
|---|---|---|
| [Codex](INSTALL-CODEX.md) | Local marketplace at `.agents/plugins/marketplace.json` and `.codex-plugin/plugin.json` | Confirm registration, enabled state and discovery after restart. |
| [Claude-compatible host](INSTALL-CLAUDE.md) | Complete plugin with `.claude-plugin/plugin.json` | Confirm which instruction file the host reads and how it discovers skills. |
| Antigravity | `plugin.json` with `rules/AGENTS.md` | Check the active plugin path and that your own rules still work. |
| Individual skill loader | Selected folders from `skills/` with the relevant root documents and notices | Test each selected capability. A subset may lack dependencies on other skills. |

Open a fresh conversation, try a real request and confirm that your host reports the intended version. For an upgrade, also check that a familiar saved item still opens from its usual location.
