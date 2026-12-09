# Host matrix

Nova Free 6.0.2 ships as **one unified multi-host ZIP** (`Nova.the.Optimal.AI.Free.v6.0.2.zip`, 96.13 MiB) from [GitHub Releases v6.0.2](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.2). Every supported host reads from the same extracted root without duplicate payloads.

| Host route | Manifests at the unified root | Established by package checks | Still requires live host observation |
|---|---|---|---|
| Codex | `.codex-plugin/plugin.json` + `.agents/plugins/marketplace.json` (`path: "./"`) + `skills/` | Manifest validity, 28 skill roots, 19 MIND v2.0.0 Faculty Cores, `SHA256SUMS.txt` digests, archive readability | Local marketplace registration, plugin enablement, restart behavior, `$nova` invocation, live model routing |
| Claude Code / Cowork | `.claude-plugin/plugin.json` + `rules/AGENTS.md` + `skills/` | Complete plugin structure, turn-zero `rules/AGENTS.md`, 28 skill roots, rights packet | Host plugin discovery, activation, tool permissions, live conversation behavior |
| Antigravity / Cursor | `.claude-plugin/plugin.json` + `rules/AGENTS.md` + `skills/` | Standard rules and Agent Skills layout, 28 skill roots, zero host path leaks | Workspace/global rule loading, skill discovery, tool execution |
| Manual single-skill upload (Claude Desktop / Chat) | Individual skill folders under `skills/<skill-name>/` | Complete per-skill folder contents and root rights packet (keep `nova-free-rights` notices when detaching) | Whether the host accepts individual skill uploads and how a subset composes without full Nova |
| Optional persistent memory (`Self`, `Knowledge`, `Trance`, `Worldline`, visual companions) | `skills/nova-operations/scripts/nova_estate.py` and `wake_stage.py` | Fresh-birth and additive v5-to-v6 First Wake exercised locally on Python 3.10+ | Local Python availability, filesystem permissions on your machine, optional browser display |

Package presence is not installation. Installation is not discovery. Discovery is not invocation. Invocation is not healthy behavior.
