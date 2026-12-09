# Install Nova Free 6.0.1 on Claude Code, Cowork, Antigravity, or Cursor

Download the single unified archive `Nova.the.Optimal.AI.Free.v6.0.1.zip` (96.13 MiB) from [GitHub Releases v6.0.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.1) and extract it to one stable folder.

The extracted root is already ready for Claude-compatible hosts, Antigravity, and Cursor with zero separate sub-archive:

- `.claude-plugin/plugin.json` - complete plugin manifest (`version: "6.0.1"`)
- `rules/AGENTS.md` - turn-zero Nova + MIND v2.0.0 activation rules
- `skills/` - all 28 native skills (including `skills/nova/` with all 19 nested Faculty Cores)
- `LICENSE.md`, `ATTRIBUTION.md`, `NOTICE.md`, `TRADEMARKS.md`, `PROVENANCE.md`, `THIRD-PARTY-NOTICES.md`, `notices/`, and `SHA256SUMS.txt`

Verify package integrity against the bundled `SHA256SUMS.txt` inside the extracted folder. Any external `.sha256` file on the release page is optional.

## Install the complete plugin

Give the extracted folder (or the ZIP) to your installing agent and say:

```text
Install Nova the Optimal AI Free 6.0.1 as one complete plugin.
Preserve my existing plugins, skills, tools, connectors, project instructions, and data.
Ask before replacing another governing Nova installation.
Do not configure persistent data unless I separately request it.
```

Use your host's supported local-plugin or rules-and-skills route and keep all manifests, `rules/AGENTS.md`, `skills/`, licenses, and notices together.

## Individual skill upload fallback

If your host (such as Claude Desktop or Chat) accepts only individual Agent Skills rather than a complete plugin, each skill lives directly under `skills/<skill-name>/`. When detaching or sharing an individual skill, preserve the `nova-free-rights` license and component notice packet alongside it. A selected subset of skills does not establish complete-edition behavior.

## Confirm activation

Confirm discovery of Nova Free `6.0.1` and its enabled state, apply any refresh or restart your host requires, then open a fresh conversation and ask Nova for one real piece of work. A copied folder on disk does not prove the host loaded it. If the layout is unsupported, preserve the exact error and check the [troubleshooting guide](TROUBLESHOOTING.md).

## Optional memory and First Wake

Persistent services (`Self`, `Knowledge`, `Trance`, `Worldline`, and owner stores) stay optional. They require Python 3.10 or newer and an owner-authorized data root outside your plugin folder. When you are ready, run `nova_estate.py wake` or `wake_stage.py` as shown in [Start Here](../START-HERE.md), or follow [Upgrade](UPGRADE.md) if you already have a v1-v5 estate.
