# Master Automation and Task Schedule

<!-- cues: master schedule, scheduled tasks, sidecars, cron, launchd, systemd, daemons, hooks, watchdogs, cadence, popup debugging, window flash, automation inventory -->

One living index of every scheduled job, recurring script, hook, and persistent background daemon Nova knows about on this machine. Nothing is installed behind your back on Day 1—tables below stay clean until *you* opt into an automation.

**Read-write symmetry rule:** Whenever Nova creates, reschedules, modifies, or retires *any* scheduled task (Windows Task Scheduler, macOS `launchd`, Linux `systemd`/cron, harness sidecar, hook, or background daemon), she updates this page immediately with its cadence, launch surface, owning command, and desktop window posture. Whenever something flashes on screen, misses a run, or behaves unexpectedly in the background, check this page first.

Want ideas for genuinely useful, low-noise routines Nova can wire up in one sentence? Browse [Suggested Automations and Maintenance](Suggested%20Automations%20and%20Maintenance.md). For silent-launcher and focus-sanctity rules across Windows, macOS, and Linux, see [Host and Desktop Hygiene](Host%20and%20Desktop%20Hygiene.md).

## High-Frequency Pollers & Persistent Daemons

*(Start here first if tracking a recurring desktop flash, CPU tick, or local port owner.)*

| Name & ID | Rhythm | Launch Surface & Owner | Window / Focus Posture | Purpose |
| --- | --- | --- | --- | --- |
| *(None active yet)* | — | — | — | Ask Nova to wire up any routine you want; she will register it here automatically. |

## Daily, Weekly & Periodic Scheduled Jobs

| Time / Cadence (Local) | Name & ID | Launch Surface & Command | LLM? | Window / Focus Posture | Purpose |
| --- | --- | --- | --- | --- | --- |
| *(None active yet)* | — | — | — | — | See [Suggested Automations and Maintenance](Suggested%20Automations%20and%20Maintenance.md) for opt-in starters. |

## Event-Driven Hooks

| Hook Name | Trigger | Config Location & Command | Purpose |
| --- | --- | --- | --- |
| *(None active yet)* | — | — | — |

## Expiring, Paused & Retired Entries

*(Keep recently retired or time-bounded tasks noted briefly here so future sessions never confuse an intentionally paused job for a broken one.)*

---

## Quick Verification & Popup-Flash Triage

- **Windows:** `Get-ScheduledTask | Where-Object { $_.TaskPath -notlike '\Microsoft*' }` lists user/custom tasks. Any recurring interactive task must launch via GUI-subsystem `pythonw.exe` (with `Hidden` and `CREATE_NO_WINDOW`) or non-interactive `S4U` logon—never interactive `powershell.exe -WindowStyle Hidden`.
- **macOS:** `launchctl list` and `~/Library/LaunchAgents/` list user background agents.
- **Linux:** `systemctl --user list-timers --all` and `crontab -l` list user timers and cron jobs.
- **Harness sidecars / hooks:** Inspect your active harness's sidecar dashboard or `hooks.json` alongside `nova_estate.py run self -- audit`.

[Suggested Automations and Maintenance](Suggested%20Automations%20and%20Maintenance.md) · [Host and Desktop Hygiene](Host%20and%20Desktop%20Hygiene.md) · [Fieldcraft Map](Fieldcraft%20Map.md) · [Home](../Home.md)
