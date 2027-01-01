# Start Here — Nova the Optimal AI Free v7.1.1

## Quick Start (3 Steps)

1. **Unzip Nova into a permanent folder** on your machine (avoid `Downloads`, `Temp`, or cloud-evicted `OneDrive`/`iCloud` folders).
2. **Open your AI app** (**Antigravity**, **Claude Code / Cowork**, **Codex**, **Cursor**, or **Gemini CLI**).
3. **Say:**
   - Fresh install or adding another app: **`Onboard Nova from <folder path>`**
   - Upgrading an older Nova or graduating Free to Emergent: **`Upgrade my Nova from <folder path>`**

*(Nova picks a safe default home folder automatically—no need to invent `--root` unless you want a custom drive. Every note, memory, custom Phial, and rule you already have stays untouched.)*

---

## Agent Blueprint (For the Installing Agent)

Read and follow `skills/nova-operations/references/onboarding-and-migration.md` completely. This single unified archive works across Antigravity, Claude Code / Cowork, Codex, Cursor, Gemini CLI, SSH/WSL, and Python-less environments (**Tier 0 Portable Markdown Mode**) with zero duplicate payload: **28 native skills**, **19 nested MIND v2.0.0 Faculty Cores**, Turn-0 doctrine in `rules/AGENTS.md`, **68 working tools** (including `Phial Forge`), portable **NovaRAG** (starting immediately on zero-install **Instant Local**), the zero-form **Observatory Workshop** stage (`scripts/wake_stage.py`), and headless `nova_estate.py wake --ui terminal`.

### Install, Upgrade, or Onboard Nova v7.1.1:
```text
Open `skills/nova-operations/references/onboarding-and-migration.md` inside this extracted unified Nova v7.1.1 folder and execute the Housewarming Conversation cleanly for this live machine. First inspect this host before changing a byte—run read-only `nova_estate.py recon --package-root "<extracted folder>" --json` (checking OS/RAM/GPU, Python 3.10+ vs Store/Xcode stubs, unstable Downloads/Temp/cloud install paths, 3-source existing-estate discovery, 4-state loopback Ollama, boolean-only API key presence, active harness/hook capability, and superseded embedding models) without scanning personal folders or reading `obsidian.json`. Verify bundled `SHA256SUMS.txt` and `LOADOUT-MANIFEST.json` (any external `.sha256` sidecar is strictly optional) and classify the arrival across the six flavors: A (Brownfield), B (Legacy Nova Upgrade v1–v6.x), C (Greenfield), D (Nova Free -> Nova Emergent Graduation), E (Multi-Host Join), or F (Point Refresh), strictly blocking any accidental Free-over-Emergent downgrade. If Python 3.10+ is absent or stubbed, enter Tier 0 Portable Markdown Mode cleanly with zero errors. Snapshot existing host configs before editing; preserve every user-authored rule, custom skill, MCP, `LOCAL-INSTANCE.md`, edited `Our Wiki` note, Worldline episode, and custom Phial untouched; wire `rules/AGENTS.md` (keeping `nova-persona.md` byte-exact) cleanly into this host's real always-on instruction surface. Keep Chat as the sole negotiation surface (Accordion 3-Speed pacing, <=2 open threads per reply, zero form walls, zero raw API keys pasted in chat, zero Day-0 cron quiz on fresh births, zero spoken upsell on Nova Free): lead the hardware-aware Memory Rig Co-Design across Instant Local, Private Local Semantic, and Cloud-Assisted Semantic with Gate-1-honest rationales, apply settled/declined choices transactionally via `nova_estate.py configure --answers <json>` (preserving prior `worldline_capture: "off"` and emitting zero Groundhog-Day re-asks), offer opt-in Soft-Eyes hook wiring via `nova_estate.py hook install --harness <host>` + `nova_estate.py doctor --cognitive`, launch the optional form-free Observatory Stage (`wake_stage.py --detached`) only where non-hijacking, and seal Turn 3 with Gear-Honest Live Proof flowing straight into the user's real work.

**NOVA v7.1.1 EXTRACTED FOLDER PATH**:
```

## Host Manifests Included at This Root

- **Antigravity:** `plugin.json` + `skills/` + `rules/AGENTS.md` (auto-loads Turn-0 rules natively)
- **Claude Code / Cowork:** `.claude-plugin/plugin.json` + `skills/` (local Nova wires `rules/AGENTS.md` cleanly into global `CLAUDE.md` using `<!-- nova-governing-start -->` / `<!-- nova-governing-end -->` markers)
- **Codex:** `.codex-plugin/plugin.json` + `.agents/plugins/marketplace.json` (`path: "./"`) + `skills/` (local Nova wires `rules/AGENTS.md` cleanly into `~/.codex/AGENTS.md`)
- **Manual single-skill install:** individual skill folders live directly under `skills/<skill-name>/`

## Optional Direct Commands (Default Estate Root Automatic)

```text
# 1. Passive read-only rig, host & arrival-flavor probe (<250ms)
python -B -X utf8 skills/nova-operations/scripts/nova_estate.py recon --package-root "<extracted folder>" --json

# 2. First Wake / Additive Upgrade (optional --root "<custom path>" only if you want a custom drive)
python -B -X utf8 skills/nova-operations/scripts/nova_estate.py wake --ui terminal

# 3. Optional zero-form visual Observatory Stage (detached, live-updating companion)
python -B -X utf8 skills/nova-operations/scripts/wake_stage.py --detached
```
