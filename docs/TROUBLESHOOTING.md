# Troubleshooting

Preserve the exact symptom before changing anything: product version (`6.0.1`), package hash, host and operating system, installation route, command or request, complete sanitized error, and whether the failure concerns package presence, discovery, enabled state, restart state, invocation, optional estate or First-Wake setup, tool availability, or behavior.

## Plugin not found

Confirm your Codex local marketplace path points directly to the extracted `Nova.the.Optimal.AI.Free.v6.0.1.zip` root folder (the folder containing `.agents/plugins/marketplace.json`, `.codex-plugin/plugin.json`, and `skills/`). Inspect `codex plugin marketplace list --json` and `codex plugin list --json`. Do not delete other marketplaces as a shortcut. Open a new task after catalog changes.

## Nova responds but a specialist is absent or outdated

Inspect the installed plugin's `skills/` directory and compare it with `LOADOUT-MANIFEST.json`. If you previously installed standalone skill folders in a higher-priority workspace or global skill directory, those older copies can shadow v6.0.1's sharpened skills; retire superseded duplicates after taking a backup. A named folder on disk is not proof that the host discovered or invoked it.

## Persistent services or First Wake unavailable

Ordinary Nova work continues without persistent services. For stateful services (`Self`, `Knowledge`, `Trance`, `Worldline`, and owner stores), confirm Python 3.10 or newer is available, then invoke:

```text
$nova-operations Show status for my existing Free Nova estate. Read only; do not initialize, repair, or move anything.
```

Do not silently install Python, initialize a second estate, or move a selector to make a read request pass.

A missing estate is not corruption. To initialize one (or upgrade an existing v1-v5 estate additively with an automatic pre-upgrade metadata snapshot), run First Wake from the extracted package root:

```text
python -B -X utf8 skills/nova-operations/scripts/nova_estate.py wake --root "<absolute customer-controlled path>"
```

Or open the interactive browser **First-Wake & Stretch** stage with `wake_stage.py --root "<absolute path>"`. Preserve exact status or doctor output before requesting repair.

## Upgrade collision

If another Nova or MIND is installed, stop before replacement. Record its selector, version, and data locations, back it up, and follow the [upgrade guide](UPGRADE.md) (or use the `Upgrade Nova & Attenda to v6.0.1` phial in [README.md](../README.md)). Never infer that uninstalling a plugin deletes its estate, database, hook configuration, model, or user records.

## Package verification mismatch

Verify your extracted `Nova.the.Optimal.AI.Free.v6.0.1.zip` against the bundled `SHA256SUMS.txt` inside the archive. Any external `.sha256` file on the release page is optional and never blocks installation. If a downloaded archive fails checksum verification against the published SHA-256 (`c98b009b349bd158a48e448da48e004ec05ea48ef489c56972cb6c1800faa1ef`), redownload from [GitHub Releases v6.0.1](https://github.com/Stunspot/nova-the-optimal-ai-mind/releases/tag/v6.0.1) rather than editing a ZIP in place.

## Scope or root conflict

Keep the exact diagnostic. User and agent scope selectors are exact: `Nova` and `nova` can name different scopes. A `scope_denied` result does not establish an empty or lost store. Use the identity recorded by the owner.

For `nova_root_mismatch`, inspect the estate locator, registry, and caller launch context read-only. Use the registry-backed Nova Operations route; a direct caller must be launched with the selected registry's values. Correct only the authorized caller context without globally changing environment settings or initializing another estate. A timeline occurrence and represented project state are different: a project-resumption view may accurately report `project_scope_unrepresented` while returning retained events.

## An app opens empty or cannot save

Check the app title and displayed work folder. An empty view after an upgrade usually means a different folder was selected. Use its **Work folder** chooser when supplied, or the documented `--data-home` launch option, while keeping your original folder intact. Confirm the selected folder is writable before relying on a save, then reload and check that the work returns.

If another window changed the saved state, preserve your working copy with backup or export before reloading and reconciling. If a document has no extractable text, keep its original and add a reading note or use an appropriate OCR tool; a scan is not an empty source. The [workspace guide](VISUAL-WORKSPACES.md) covers each companion's supported flow.
