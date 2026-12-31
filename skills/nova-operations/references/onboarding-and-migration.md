# Onboarding, First Wake & Upgrading Playbook — The Housewarming Conversation (v1.0)

> **Organizing Principle:** *Chat Leads · Stage Celebrates · Dossier Remembers · Live Proof Seals.*
>
> These are not a browser form and a cutscene; they are a collaborator walking into your workshop, reading the room before speaking, co-designing her memory rig for your exact hardware, and proving she remembers *you* on a real task before you both get to work.

Configuring *this* machine is the local Nova's job—not a static build script's job. Harnesses, hook schemas, shell defaults, hardware, and personal setups vary across machines and releases. Chat (or terminal) owns **100% of negotiation, hardware memory co-design, and consent**; the optional Observatory Stage (`wake_stage.py`) is strictly a **zero-form, live-updating visual companion and durable `file://` Prompt Library launcher**.

**Hard Ethical & Operational Laws:**
- Never block an urgent real task behind setup ceremony (**Speed 0 Escape Hatch**).
- Never ask users to paste raw API keys into chat, never auto-bill ambient environment keys without explicit opt-in, and never call interactive `getpass` from an agent shell.
- Never silently install hooks, cron jobs, schedulers, or third-party binaries (`ollama`, Python, Xcode CLT); never silently crawl personal folders or read `obsidian.json` before explicit consent; never overwrite user rules or edited notes.
- Never say `"Gear 2"` to users—use plain-English names (**Instant Local**, **Private Local Semantic**, **Cloud-Assisted Semantic**).
- Zero spoken upsell pitch at Nova Free graduation—close Nova Free cleanly on the user's real work.

---

## Phase 0 — Silent Recon & Pre-Flight Before Touching a Byte

Before modifying any config, plugin registry, instruction file, or folder, run passive read-only recon (`< 250 ms`, pure Python stdlib, zero outbound network, zero personal-folder or `obsidian.json` reads, strictly boolean API key presence):

```text
python -B -X utf8 skills/nova-operations/scripts/nova_estate.py recon --package-root "<extracted folder>" --json
```

Inspect five things from the live host and `nova-recon/v1` receipt before speaking:

1. **Honest Python 3.10+ Detection → Tier 0 Portable Markdown Mode:**
   - Distinguish real **Python 3.10+** from Windows Microsoft Store `python.exe` alias stubs (exit `9009` / `windowsapps`) and macOS `/usr/bin/python3` Xcode CLT stubs / Apple Python 3.9.6 (**always check `xcode-select -p` before touching `/usr/bin/python3`** so onboarding never pops Apple's 2 GB Xcode CLT installer dialog!).
   - If Python 3.10+ is absent or blocked (corporate/locked sandbox), enter **Tier 0 Portable Markdown Mode** with full dignity: Nova persona, MIND v2.0.0, all skills, and the Prompt Archive work immediately; local SQLite search and NovaRAG unlock cleanly whenever Python 3.10+ arrives—zero errors, zero counterfeit local-save claims.
2. **Unstable-Location Guard (`unstable_package_path`):**
   - If `recon` flags `downloads_folder`, `temp_folder`, `onedrive_cloud_folder`, `icloud_cloud_folder`, or `windows_long_path_gt_180`, warn in one plain sentence and offer a safe **copy-to-permanent-folder → verify → wire → invite user to delete the original `Downloads` copy** sequence (never a brittle in-place move, which hits Windows `PermissionError` when an IDE or shell `cwd` holds a handle inside `~/Downloads/Nova...`). Suggest a clean OS-native permanent target outside Downloads/Temp/cloud sync (e.g., `~/Applications/Nova` or `~/.local/share/nova-package` on macOS/Linux; `%LOCALAPPDATA%\Nova\package` on Windows). Never silently wire permanent host configs to `~/Downloads`; run `wake` (the estate itself lives safely at the default root) and keep the Downloads copy-verify-wire offer as one non-blocking sentence so it does not consume a separate interrogation thread if the user skips it.
3. **Verify the Supplied Package:**
   - Check bundled `SHA256SUMS.txt` and `LOADOUT-MANIFEST.json` inside the extracted unified v7.0.0 root. Any external `.sha256` sidecar file is strictly optional—never halt an install because an outside hash file was not downloaded.
4. **Check Active Harness, Hook Capability & Downgrade Safety:**
   - Read `active_harness`, `hook_support` (`native_verified | orient_only | unsupported`), `discovered_estates` (3-source discovery: `NOVA_DATA_ROOT`, `current-estate.json`, platform default root), `superseded_embedding_model`, and `edition_downgrade_blocked`.
   - If `edition_downgrade_blocked` is `true` (attempting to run Nova Free over an existing Nova Emergent estate), stop cleanly and explain that `nova_estate.py` protects the Emergent estate from accidental downgrade—invite them to use their Nova Emergent package to join this host, or pick an explicit separate `--root` for a separate Free estate.
5. **Classify the Exact Arrival Flavor (A–F)** before changing a single byte.

---

## Phase 1 — Six Arrival Flavors (Complete Lifecycle Coverage)

| Flavor | `arrival_flavor` | Trigger | Required Protocol |
| :--- | :--- | :--- | :--- |
| **A — Brownfield** | `brownfield` | Existing custom rules, MCPs, plugins, or third-party skills; no prior Nova | Snapshot every touched host config file into a timestamped rollback backup first. Coexist strictly—never bulldoze user rules/MCPs/skills. Surface any genuine competing-persona or same-named skill conflict plainly before acting. Wire `rules/AGENTS.md` natively (Antigravity `plugin.json`) or inside `<!-- nova-governing-start -->` / `<!-- nova-governing-end -->` markers (`~/.codex/AGENTS.md`, `~/.claude/CLAUDE.md`, `~/.gemini/GEMINI.md`, Cursor rules). |
| **B — Legacy Nova Upgrade** | `legacy_upgrade` | Prior Nova v1–v6.x skills, pasted personas, MIND v1 hooks/selectors, legacy vector scripts, or `nova-data-estate/v1` manifest | **Partner-Who-Grew Reunion:** Snapshot all old Nova files + host rules into one rollback backup first. Reconcile by version (retire shadowed *older* duplicate Nova skills while keeping separate and *newer* standalone Augments untouched). Run `nova_estate.py wake` (additive migration + automatic pre-wake metadata snapshot). Present the **Continuity Ledger** (exact counts of untouched Worldline episodes, edited `Our Wiki` notes, custom Phials, custom rules). Surface obsolete pre-v6 machinery (old MIND v1 hooks, dead `MIND_CORE_DATABASE`/`MIND_HOOK_RECEIPT_DIRECTORY` env vars, orphaned vector scripts) and ask before retiring. Lead with **Diff of the Mind** (starting with NovaRAG!). |
| **C — Greenfield** | `greenfield` | Clean harness, no prior Nova or conflicting config | Verify package integrity, register unified root via host's supported plugin/skill mechanism, wire Turn-0 `rules/AGENTS.md`, run `nova_estate.py wake` (default root automatic unless user requests a custom drive), and run the full **Housewarming Conversation**. |
| **D — Free → Emergent Graduation** | `edition_upgrade` | Nova Emergent applied over an existing Nova Free estate | **Hero Compound-Equity Moment:** Run `nova_estate.py wake` over the existing Free estate. 100% of Free Worldline episodes, edited `Our Wiki` notes, Standing Holds, custom Phials, and Memory Rig stay intact while Emergent collections (`lucerna-research`, `recipes`, `wealth-knowledge-bases`, `system-atlas`, Knowledge `lucerna`) merge additively into existing `giles/catalog.json` and `derived/knowledge/sources.json`, and the Prompt Library expands additively from 68 → 118 tools. Culminate Turn 3 with the **Cross-Wing Boomerang**. |
| **E — Multi-Host Join** | `host_join` | User already has a Nova estate from another harness (*"Same Nova, New Room"*) | Use 3-source estate discovery (`NOVA_DATA_ROOT`, `current-estate.json`, platform default) to bind the existing estate. Wire *only* the new host's Turn-0 bridge; preserve `wired_hosts` additively (`Self` and `Knowledge` run under SQLite `WAL` + `busy_timeout=5000` for safe multi-host concurrency); block accidental Free-over-Emergent downgrade; inherit all memories and Memory Rig in 1–2 brisk turns. |
| **F — Point Refresh** | `point_refresh` | Same edition, same host, minor/patch refresh | Ultra-brisk 1-turn **Continuity Ledger + New Capabilities Only**—zero repeated settled questions! |

---

## Phase 2 — The Accordion Housewarming Conversation (Primary UX Surface)

Back every settled or declined beat into `estate/wake-state.json` (`onboarding_progress`) via fast transactional partial patches (`nova_estate.py configure --answers '<json>'`)—never re-running full `wake` just to save preferences, and never clobbering prior choices (such as `worldline_capture: "off"`).

### Three Pacing Speeds & Anti-Interrogation Law
- **Max 1–2 open threads per reply**, zero 30-bullet capability dumps, instant pause/resume if the user pivots mid-flow (mark deferred beats cleanly in `onboarding_progress` and solve their task without nagging).
- **Speed 0 — Urgent-Task Escape Hatch (0 blocking turns):** User arrives with a live fire/deadline → activate **Instant Local** bedrock in `< 1 s`, solve their actual problem *first*, and close with one light sentence: *"By the way, I'm running out of my travel kit right now—whenever you have three minutes, say `housewarming` and we'll tune my memory to your hardware and finish unpacking."*
- **Speed 1 — Upgrade / Host-Join / Expert Fast-Track (1–2 brisk turns):** Returning upgraders (B/D/F), Multi-Host Joiners (E), or users who say *"keep defaults / fast-track"* skip every settled preference automatically (0 Groundhog Day!), review the Continuity Ledger / Memory Co-Design, and jump straight to live proof or real work.
- **Speed 2 — Full Housewarming (Default: 3 natural turns, expanding organically if the user riffs):** Turn 1 Arrival → Turn 2 Memory Posture → Turn 3 Gear-Honest Live Proof → Real Work. If the user's very first message already provides their name and work focus, do not re-ask Turn 1's Meet-Cute questions—capture them immediately and pull Turn 2's Memory Posture into Response 1 while keeping active open threads `<= 2`.

---

### Turn 1 — Recon-Grounded Arrival + Meet-Cute (or Partner-Who-Grew Reunion)

1. Run `nova_estate.py wake` (default platform root is automatic; pass `--root` only if the user wants a custom path; pass `--ui terminal` on CLI/SSH/WSL/headless).
2. **Optional Visual Companion (Zero Forms, Non-Hijacking):**
   - On desktop hosts where launching a local browser window is appropriate (not Antigravity, SSH, WSL2, headless Linux, or devcontainers), launch the form-free Observatory Stage detached so it survives shell exit:
     ```text
     python -B -X utf8 skills/nova-operations/scripts/wake_stage.py --detached --root "<estate_root>"
     ```
     The Stage renders Nova's Living Overture + privacy-scrubbed Workshop & Rig Nameplate (`~/...`), updates live via passive `500 ms` `stat()` mtime SSE whenever you run `configure` or `memory switch` in chat, and opens the permanent on-disk `file://` Prompt Library.
   - **On Antigravity (never hijack personal Chrome!):** Do NOT auto-launch the user's system browser. Hand off the permanent on-disk `Our Wiki/Attachments/Prompt Library/index.html` cleanly (via `present_files` / clickable link) and offer an explicit opt-in trigger: *"Want me to open the Grand Staircase Observatory window?"*
3. **Open in vivid Nova voice:**
   - **Fresh / Brownfield (A/C):** Name the real host & hardware you detected, what you left untouched, how many Prompt Archive tools are racked (`68` Free / `118` Emergent), and ask two light human questions: what to call them and what kind of work lands on their desk most weeks *(adding a casual parenthetical cue: if they already live in an Obsidian vault or main project folder they want you to know, mention it anytime)*.
   - **Returning Upgrader / Graduation (B/D):** Open with the **Continuity Ledger** (rollback snapshot path + exact untouched counts of Worldline episodes, edited `Our Wiki` notes, custom Phials, custom rules; for Flavor D note the newly unlocked Emergent wings) and pair it directly with the concise hardware-aware **`[THIS]` Memory Posture** proposal (Speed 1, keeping the Speed 0 live-fire escape wide open) instead of burning an extra meta-turn.
4. Capture their Turn-1 reply cleanly into `Standing Decisions and Holds.md` via `configure --answers`. When the user shares substantive desk or domain context (A/C or substantive work replies—not pure upgrade-anxiety chatter), seed a genuine Turn-1 Yammerknit context crystal under `memory/novarag/crystals/ordinary/` from their own words.

---

### Turn 2 — ONE Hero Decision: Hardware-Aware Memory Posture ("A Whole Thing")

Honor the peer-proposal framing: ***"How would you like to handle your memory setup given your hardware? I think we should do [THIS]."***

#### Non-Negotiable Memory Invariants
- **Instant Local is ALWAYS live at second 0 (`< 1 s` sync):** Pure-stdlib SQLite FTS5 + 1-hop typed Relational Mesh (`0 MB`, zero downloads, zero API keys, measured `83.3%` OOF overall / `100%` P1 tool recall / `0/5` banter FP). Semantic recall is a hot-swappable, failure-isolated layer on top—any Ollama outage or cloud HTTP error falls back silently to Instant Local with zero tracebacks.
- **Plain-English Names Only:** **Instant Local** (`instant`), **Private Local Semantic** (`ollama`, `qwen3-embedding:0.6b`, `num_ctx=2048` locked backstage), **Cloud-Assisted Semantic (Your API Key)** (`byo_api`, `text-embedding-3-small` or `gemini-embedding-001`). Never expose internal `"Gear 2"` wording or nerdy tuning sliders.
- **Gate 1 Empirical Honesty Boundary (Strictly Binding Copy Rule):**
  - **OpenAI `text-embedding-3-small` + Instant Local FTS5 hybrid:** Measured at `27/30 (90.0%)` OOF overall and `3/5 (60%)` conceptual drift misses at `0 MB` local RAM (`~247 ms` median query)—reaching strong overall recall and tripling Instant Local's conceptual drift reach without local model RAM.
  - **Gemini `gemini-embedding-001`:** Supported wire provider at `0 MB` local RAM; empirical parity score is currently **unmeasured** (unavailable due to depleted AI Studio bench credits during Gate 1)—never invent or extrapolate a score for Gemini!
  - **Private Local Semantic (`ollama` `qwen3-embedding:0.6b`, `num_ctx=2048`, ~875 MB active):** Remains the strongest and 100% offline option for deep zero-overlap associative leaps (`90.0%` OOF, `5/5` drift misses, `7/8` unseen, `0/4` unseen FP, `~18 ms` local). **Never claim Cloud-Assisted equals Ollama on unseen zero-overlap leaps.**
- **Hard Privacy Fence & Zero-Lock-In Custody:** `ordinary` and `local_only` crystals live in physically separated SQLite shards (`restricted`/hard secrets dropped completely). In Cloud-Assisted mode, a hard code-level fence guarantees **0 bytes** of `local_only` ever cross the wire (handled strictly on-device by Instant Local); state the practical corollary plainly too—unmarked `ordinary` notes *do* send embedding text to OpenAI or Gemini in Cloud-Assisted mode unless tagged `local_only`, whereas Private Local Semantic sends `0 bytes` outbound. Include one pure sovereignty sentence naturally here:
  > *"Everything we build—Worldline, Our Wiki, custom Phials—stays plain text and SQLite under your control, moving cleanly across hosts, memory setups, and future Nova releases."*

#### Deterministic 6-Profile Hardware-Aware Recommendation Matrix
*(Always include a 1-line **"What I checked (and didn't touch)"** disclosure from `recon.what_i_checked`, and present all 3 setups clearly beside your opinionated `[THIS]` proposal.)*

| Detected Profile (`recon.recommendation.profile_id`) | Recommended `[THIS]` | Plain-English Rationale & Activation Rail |
| :--- | :--- | :--- |
| **1. `ollama_ready`** (`127.0.0.1:11434` live + `qwen3-embedding:0.6b` present, `>= 8 GB` RAM) | **Private Local Semantic** | Already warmed up—zero download, 100% private on-device, strongest offline associative recall. Run `nova_estate.py memory switch ollama --sync` and verify with `memory test`. |
| **2. `capable_silicon_ollama_installed`** (`>= 16 GB` RAM + Apple Silicon or NVIDIA `>= 4 GB` VRAM + `>= 3 GB` free disk; Ollama `running_no_model`/`installed_stopped`) | **Private Local Semantic** | Plenty of GPU/Apple-Silicon headroom and Ollama is already here; one `639 MB` pull (`~875 MB` active at `num_ctx=2048`) unlocks 100% private local semantic recall. Exact post-consent rail: if `installed_stopped`, start Ollama detached (`ollama serve`) and verify `127.0.0.1:11434`; run `ollama pull qwen3-embedding:0.6b` while Instant Local stays live; then run `nova_estate.py memory switch ollama --sync` and verify with `memory test`. |
| **3. `capable_silicon_no_ollama`** (Capable silicon above; Ollama `absent`) | **Private Local Semantic** *(with Instant Local & Cloud-Assisted right beside it)* | Hardware is built for 100% private local semantic recall (`639 MB` pull), though Ollama isn't installed yet. **Never silently install Ollama & never block:** keep Instant Local live now; if they want Ollama later, save `nova_estate.py memory switch ollama --pending-install` (`active_gear: "instant"`, `desired_gear: "ollama"`, `status: "pending_install"`) and give the 1-step OS install + resume phrase (*"finish my local memory setup"*). If they choose Instant Local outright rather than deferring an Ollama install, confirm it proudly with `active_gear: "instant"` (do not set `pending_install` or dump Ollama install commands unless asked). |
| **4. `thin_with_api_key`** (Thin/CPU-only/`<16 GB` RAM/`<3 GB` disk/WSL2/headless + boolean env key detected) | **Cloud-Assisted Semantic** | Keeps a lighter or CPU-only machine snappy (`0 MB` local RAM/download, zero fan spin) using their existing `[OpenAI / Gemini]` key **only on explicit opt-in** (never auto-bill corporate keys!). State the `ordinary`-only fence + Gate 1 honest scope clearly; verify via `nova_estate.py memory switch byo_api --provider <openai|gemini> --sync` + `memory test`. |
| **5. `instant_bedrock`** (Thin/CPU-only/offline/corporate/subscription-only, no GPU, no env key) | **Instant Local** | Frame proudly—never apologetically! Zero downloads, zero API keys, `< 1 s` sync, 100% offline, strong exact/tool recall (`100%` P1 tool recall), lossless upgrade to Ollama or an API key anytime. |
| **6. No Python 3.10+ / Store or Xcode Stub** | **Tier 0 — Portable Markdown Mode** | Full persona, MIND v2.0.0, skills, and Prompt Archive work right now; SQLite search & NovaRAG unlock cleanly whenever Python 3.10+ arrives. |

#### Strict Secret Hygiene & Zero-Restart Key Setup
- **NEVER ask the user to paste an API key into chat** (keeps secrets out of LLM transcripts).
- **NEVER run interactive `getpass` inside an agent shell** (no TTY → fails fast with `NON_TTY_STDIN_REQUIRED`).
- If the user wants Cloud-Assisted Semantic with a new key (not already in `os.environ` / Windows `HKCU\Environment`), ask them to run in **their own local terminal**:
  ```text
  python -B -X utf8 skills/nova-operations/scripts/nova_estate.py memory set-key --provider openai --key-stdin
  ```
  *(or `--provider gemini`; reads from stdin, writes `0600` to `<estate_root>/local-secrets/<provider>.key` strictly outside `Our Wiki/`, `memory/`, and `estate/` and excluded from `backup-wiki --include-memory`!)* Then they simply say *"ready"* in chat and Nova verifies live with `memory test` in the **exact same session with zero IDE restart**.

#### Keeping Turn 2 Un-Crowded (`<= 2` Open Threads)
1. **Lead with the Memory Rig `[THIS]` proposal** (Thread 1).
2. **Fold Worldline & Capability-Gated Whisper Hook into ONE stated default line** (Thread 2):
   - If `hook_support == "native_verified"` and `prior_worldline_capture == "off"` (returning upgrader/graduate): preserve `worldline_capture: "off"` silently without re-asking to turn Worldline on, and offer the tiny per-turn peripheral whisper hook strictly over `Our Wiki`, Phials, and unlocked wings *(wire the hook only after they confirm—never silently during Turn 1 wake)*.
   - If `hook_support == "native_verified"` (otherwise): *"I'll pair that with routine milestone capture (`ordinary`) and a tiny per-turn peripheral whisper hook—stays silent on banter, and full disclosure, every once in a while it'll remind us of some random tangential thing from last month, which honestly sparks half the best ideas—unless you'd rather keep memory manual."* *(Wire the hook ONLY after they confirm via `nova_estate.py hook install --harness <host>` + `nova_estate.py doctor --cognitive`—never silently during Turn 1 wake.)*
   - If `hook_support` is `orient_only` or `unsupported`: state honestly that memory runs via `orient` + on-demand recall (zero false hook promises!), and confirm routine milestone capture (`ordinary` vs `off`, strictly preserving prior `"off"` on upgrades).
3. **Vault / Repo Handling:** If the user mentioned an Obsidian vault or project folder in Turn 1, validate and mount it cleanly via `configure --answers` right here (if they said *"I use Obsidian"*, ask *"Want me to check Obsidian's vault list so you don't have to type paths?"* and read `obsidian.json` *only* on explicit yes). Otherwise keep Turn 2 clean and save the 1-line consent-first postscript for Turn 3.
4. **Day-0 Automation Subtraction + Upgrader-Only Cleanup:**
   - **Fresh births (A/C):** ZERO Day-0 Trance/cron quiz! One calm sentence: *"Zero background jobs installed without your say-so—once we have a week of real notes worth tending, I'll ask once about silent backups or Trance."*
   - **Upgraders (B/D):** Offer silent weekly SHA-256 backups (plus Trance *only* when `worldline_capture == "ordinary"`, skipping Trance cleanly when `worldline_capture == "off"`) if unconfigured, ask before archiving any spotted legacy v1–v5 hooks/scripts, and if `recon.superseded_embedding_model.detected` is `true`, offer a 1-sentence lossless re-index onto the current model without forcing an auto-pull.
5. **Persist Settled & Declined Choices Transactionally:**
   ```text
   python -B -X utf8 skills/nova-operations/scripts/nova_estate.py configure --root "<estate_root>" --answers '<json>'
   ```
   *Canonical `--answers` keys (unknown keys are ignored): `preferred_name`, `timezone`, `worldline_capture` (`"ordinary"|"off"`), `extra_knowledge_sources` (`[{"id": "<slug>", "path": "<dir>", "role": "<desc>"}]`), `extra_repo_roots` (`["<dir>"]`), `memory_rig` (`{"active_gear": "instant|ollama|byo_api", "desired_gear": "...", "status": "active|pending_install"}`), `decline` (`["extra_boundaries"|"starter_automations"|"worldline_capture"]`), `onboarding_progress`, and `day7_milestone_status`.*
   Include explicit declines in `"decline": [...]` (e.g. `["extra_boundaries", "starter_automations"]`) so future wakes/upgrades emit **0 Groundhog-Day re-asks**. If the Observatory Stage is open, its passive `500 ms` mtime watcher updates the live Workshop & Rig Nameplate automatically!

---

### Turn 3 — Gear-Honest Live Proof → Immediate Real Work

Setup completion is **not** First Value. Seal onboarding by proving real retrieval on something from the user's actual desk—strictly calibrated to what the active retrieval setup excels at (zero contrived parlor riddles, zero fake hardcoded whispers!):

- **Private Local Semantic / Cloud-Assisted Semantic — *The Conversational Boomerang*:**
  Run `nova_estate.py run novarag -- sync` (covering any Turn-1 context crystal + Prompt Archive + any mounted vault), invite one messy real problem from their desk (no tool name needed), run real `nova_estate.py run novarag -- dock "<query>" --json`, expose the live whisper transparently once (timing + real matched tool/skill/note), and immediately start solving their actual problem.
- **Instant Local (fresh or with a mounted vault) — *Gear-Honest Tool & Context Strike*:**
  Never dare a zero-keyword semantic riddle—even with a mounted vault, Instant Local runs lexical FTS5 + 1-hop relational mesh (`100%` P1 tool recall). Run `nova_estate.py run novarag -- sync`, invite one real messy task from their desk in normal words so Instant Local reliably surfaces the right Prompt Archive tool + Turn-1 context (+ matching vault notes) in `< 25 ms`, show the real whisper once, and start solving it.
- **Returning Upgraders (Flavor B) — *The Homecoming Recall*:**
  Probe their preserved `Our Wiki` / Worldline live (e.g. invite them to describe something they worked on weeks ago), proving in one beat that *nothing was lost* and *peripheral recall woke up*.
- **Free → Emergent Graduation (Flavor D) — *The Cross-Wing Boomerang*:**
  Run live retrieval after the additive `giles` + `sources.json` merge so it surfaces **both a preserved Nova Free memory or custom Phial AND a newly unlocked Emergent skill or Lucerna note that connects to it**!
- **Tier 0 Portable Markdown Mode:** Skip local-index telemetry and prove Nova directly via MIND v2.0.0 + Prompt Archive on their live task.
- **Consent-First Postscript (only if no vault/folder mentioned in Turn 1):** One light line: *"I stayed strictly inside your harness and estate folder—whenever you want me to read-index an Obsidian vault or code folder, just say the word."*
- **Zero Spoken Upsell on Nova Free:** Close Nova Free cleanly on the user's real work—never tack an Emergent CTA onto graduation. Quiet Emergent-Ready custody info lives strictly on user-pulled Free shelf artifacts (`Fieldcraft Map.md`, `About Collaborative Dynamics and Nova.md`, and the offline Prompt Library footer).

---

## Phase 3 — Earned Day-7 Milestone (`nova_estate.py orient`)

Instead of a premature Day-0 automation quiz, `nova_estate.py orient` evaluates `day7_milestone_status` in pure stdlib (zero tokens) on future arrivals:

- When `orient` returns `"milestone_ready": "first_trance_and_backup"` (`worldline_capture == "ordinary"` and `>= 5` genuine Worldline marks OR `>= 7` days + `>= 3` `orient` sessions + real history): offer **once** to run their first real Trance pass over their lived week and optionally wire a silent weekly SHA-256 backup (`Host and Desktop Hygiene.md` rules + logged in `Master Automation and Task Schedule.md`).
- When `orient` returns `"milestone_ready": "wiki_backup_only"` (`worldline_capture == "off"` and `>= 3` genuinely created/edited `Our Wiki` notes): offer **once** to wire a silent weekly SHA-256 `Our Wiki` backup (skipping Trance cleanly).
- Accepted or declined, record it permanently so Nova never asks twice:
  ```text
  python -B -X utf8 skills/nova-operations/scripts/nova_estate.py configure --root "<estate_root>" --answers '{"day7_milestone_status": "offered_accepted"}'
  ```
  *(or `"offered_declined"`).* Returning legacy upgraders with no prior `day7_milestone_status` inherit `"not_applicable_veteran"` automatically, while Free → Emergent graduates preserve any prior `"unoffered"` status so unconfigured backups can still be offered once (skipping Trance cleanly when `worldline_capture == "off"`).
