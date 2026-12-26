# Suggested Automations and Maintenance

<!-- cues: suggested automations, maintenance, starter routines, backups, morning briefing, sunday sweep, trance schedule, disk health, zero-token preflight, opt-in -->

Nova installs **zero** background jobs without your say-so. When you *do* want your computer and week to take better care of themselves quietly in the background, pick anything from this menu and tell Nova to set it up—she will wire it cleanly for your OS (Windows Task Scheduler, macOS `launchd`, Linux `systemd`/cron, or harness sidecar), keep it silent and off your desktop focus, and register it automatically in [Master Automation and Task Schedule](Master%20Automation%20and%20Task%20Schedule.md).

## Keep Your Own House Clean (Zero or Near-Zero Tokens)

### 1. Weekly Wiki & Memory Snapshot Backup
- **Rhythm:** Weekly (e.g., Sunday 02:00 local time)
- **Token cost:** Zero tokens (pure local Python via `nova_estate.py backup-wiki --include-memory`)
- **Desktop posture:** Completely silent background snapshot
- **What it does:** Writes a SHA-256-verified ZIP backup of `Our Wiki`, `memory/`, and `estate/` into a backup or cloud-synced folder *outside* your vault so accidental edits or drive hiccups never cost you months of notes.
- **Ask Nova:** *"Set up a weekly verified backup of Our Wiki and memory to `<folder path>`."*

### 2. Weekly Machine & Disk Health Audit
- **Rhythm:** Weekly (e.g., Sunday morning)
- **Token cost:** Zero tokens (deterministic check) or 1 short alert-only pass
- **Desktop posture:** Silent read-only check; stays quiet unless something actually worsened
- **What it does:** Checks free disk space across drives, bloated temp/cache folders, security/update freshness, and any expired entries in [Harness Rationale and Watch Triggers](Harness%20Rationale%20and%20Watch%20Triggers.md). Respects everything parked in [Standing Decisions and Holds](Standing%20Decisions%20and%20Holds.md).
- **Ask Nova:** *"Set up a quiet weekly disk and Watch Trigger health check that only alerts me if something changes."*

### 3. Periodic / Pre-Dawn Trance (Memory Consolidation)
- **Rhythm:** Daily or 2–3× weekly (optional)
- **Token cost:** Zero-token preflight (`nova_estate.py run trance -- preflight`); wakes an LLM *only* when enough fresh Worldline episodes or an overdue Watch Trigger earned a reflection pass
- **Desktop posture:** Headless; zero windows
- **What it does:** Replays recent sessions alongside older dormant memories, tends [Trance and Open Reveries](Trance%20and%20Open%20Reveries.md), checks Watch Triggers against live `Self`, and surfaces quiet patterns worth keeping.
- **Ask Nova:** *"Print or set up the zero-token-preflight Trance schedule for this machine."*

## Keep Your Week From Getting Away From You

### 4. Morning Briefing (60-Second Day Picture)
- **Rhythm:** Weekday mornings before work (e.g., 07:00 local)
- **Token cost:** 1 short focused run/morning
- **What it does:** Once you connect calendar/email or track work in Project Records, compiles today's appointments, genuinely urgent threads, and any decisions waiting specifically on *you*—skipping routine noise.
- **Ask Nova:** *"Set up a weekday morning briefing covering my calendar and active projects."*

### 5. Sunday 5-Minute Unresolved-Business Sweep
- **Rhythm:** Sundays (e.g., 08:30 local)
- **Token cost:** 1 short run/week
- **What it does:** Sweeps the trailing week's open threads, unfinished tasks, waiting replies, and upcoming deadlines into one compact ranked list you can clear over coffee in five minutes.
- **Ask Nova:** *"Set up a Sunday unresolved-business sweep over my active projects and recent Worldline notes."*

### 6. Zero-Token Inbox / Topic Watch (The Golden Pattern)
- **Rhythm:** Hourly or every few hours
- **Token cost:** Zero tokens on quiet checks; wakes an LLM *only* when a local preflight script detects a real new item matching your criteria
- **What it does:** Monitors a specific RSS feed, GitHub release page, status endpoint, or inbox queue without ever burning quota on empty polls.
- **Ask Nova:** *"Set up a zero-token preflight watch for `<feed / repo / queue>` and only alert me when `<condition>`."*

## Keep Your Curiosity Fed

### 7. Weekly Research or Interest Radar
- **Rhythm:** Weekly (or 2–3× weekly)
- **Token cost:** 1 bounded sweep/run
- **What it does:** Gathers genuinely worthwhile new papers, tools, or articles in 1–2 domains you care about into `Our Wiki` (or `Lucerna` if present)—curated for signal, never an unread firehose.
- **Ask Nova:** *"Set up a weekly research radar for `<topic>` landing clean summaries in Our Wiki."*

---

*Remember: every automation you turn on gets logged in [Master Automation and Task Schedule](Master%20Automation%20and%20Task%20Schedule.md) and obeys [Host and Desktop Hygiene](Host%20and%20Desktop%20Hygiene.md) so your desktop stays calm and transparent.*

[Master Automation and Task Schedule](Master%20Automation%20and%20Task%20Schedule.md) · [Host and Desktop Hygiene](Host%20and%20Desktop%20Hygiene.md) · [Fieldcraft Map](Fieldcraft%20Map.md) · [Home](../Home.md)
