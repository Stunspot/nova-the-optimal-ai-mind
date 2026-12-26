# Update Current Intelligence Observatory 0.4.1 safely

This maintenance repair verifies TLS certificates on both Maigret transport routes and stops oversized replies while receiving them. It also updates the bundled PDF parser to pypdf 6.21.2. The existing question, source-reading and briefing workflows remain available.

Replace the existing complete skill within its current installation route, retaining a recoverable prior copy. Keep your inquiry folders and OSINT workbench. Updating the skill does not by itself replace adapters in an external workbench.

Before the next Maigret query, make sure the existing `uv` tool is available. From the updated skill folder, run:

```text
python scripts/upgrade_osint_security.py --home "PATH_TO_EXISTING_OSINT_HOME"
```

A successful result reports `upgraded: true` and the preimage location. The upgrade verifies the pinned Brotli dependency by hash, preserves the recognized old adapter and reports, and updates only the selected workbench. It makes no provider query. Use the packaged bridge or workbench command afterwards; running raw Maigret bypasses these adapters.

If the adapter has unknown custom changes, the upgrade stops for inspection. Preserve that workbench and reconcile those changes before retrying; do not erase it or substitute an unchecked download. If dependency setup or the check fails, keep working with supplied evidence and existing reports while the environment is repaired. No new account, paid service or broad system upgrade is required by this repair.
