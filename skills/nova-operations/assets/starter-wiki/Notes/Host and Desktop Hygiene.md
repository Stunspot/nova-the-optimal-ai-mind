# Host and Desktop Hygiene

<!-- cues: host hygiene, desktop focus, pythonw, CREATE_NO_WINDOW, S4U, launchd, systemd, Job Object, launch_detached, headless browser, CDP, UAC, UTF-8, atomic write, popup flash, browser profile -->

Portable, cross-platform rules for keeping background scripts, local servers, browser automation, and scheduled tasks quiet, reliable, and completely invisible on your desktop.

## 1. Never Flash Console Windows or Steal Desktop Focus

- **Windows recurring tasks & daemons:** `powershell.exe` and `cmd.exe` are console-subsystem (`CUI`) binaries—an `Interactive` Scheduled Task allocates and flashes a visible black window (stealing focus) *before* `-WindowStyle Hidden` is even parsed. Launch recurring user-session tasks through GUI-subsystem `pythonw.exe` (with `-Hidden` on the task, `subprocess.CREATE_NO_WINDOW` on child spawns, and guards for `sys.stdout`/`sys.stderr` being `None`), or use non-interactive `S4U` / service-account logon when desktop access isn't needed.
- **macOS & Linux recurring jobs:** Use `launchd` user agents (`~/Library/LaunchAgents/*.plist`) on macOS and `systemd --user` timers/services (or `cron`) on Linux, routing logs to a dedicated file rather than spawning terminal windows.
- **Register every job:** Log every new, modified, or retired background job in [Master Automation and Task Schedule](Master%20Automation%20and%20Task%20Schedule.md) immediately.

## 2. Surviving Tool-Call Exit (Detached Launches)

- On Windows, agent terminal runners commonly wrap commands inside a `JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` Job Object that terminates ordinary `subprocess.Popen` or `Start-Process` children the instant the tool call returns.
- Launch outliving local dev servers, watchers, and desktop handoffs through Nova's portable launcher:

```text
python -B -X utf8 skills/nova-operations/scripts/launch_detached.py --wait-port <PORT> --cmd <executable> <args...>
python -B -X utf8 skills/nova-operations/scripts/launch_detached.py --reveal "<path>"
```

On Windows it spawns via WMI `Win32_Process.Create` outside the caller's Job Object; on macOS and Linux it detaches cleanly with `start_new_session=True` and redirects stdio—then verifies PID survival and optional TCP port readiness.

## 3. Browser Focus Sanctity & Clean Headless Exit

- **Never hijack the user's personal browser, cursor, focus, or clipboard.** Run browser automation in an isolated browser session or dedicated profile.
- **Prevent `"Restore pages?"` crash popups:** Never kill a persistent-profile Chromium/Chrome process abruptly (`TerminateProcess` / bare `proc.terminate()`), which writes `"exit_type": "Crashed"` into `Preferences` and pops up a visible restore bubble onto the user's monitor on the next launch. Prefer `--headless=new` and `--hide-crash-restore-bubble`, close cleanly via CDP `Browser.close` (or graceful shutdown + wait), and only force-kill after a timeout.

## 4. Zero-Token Preflights & Isolated CLI Probes

- **Don't wake an LLM over an empty inbox.** Put frequent pollers behind a tiny deterministic script that checks state locally (HTTP ETag, RSS timestamp, SQLite row, file mtime) and wakes an agent *only* when something genuinely changed or needs judgment.
- **Isolate background CLI health probes.** When a tray app or watcher polls a CLI tool on a timer, point it at an isolated scratch/probe home with plugins, MCP servers, and auto-updaters disabled so a five-minute health poll never spawns stray terminals, overlay cursors, or updater flashes onto the desktop.

## 5. Safe File I/O, Locks & Permission Walls

- **Atomic UTF-8 writes:** Write JSON, Markdown, and scripts via UTF-8 temp-sibling files followed by atomic `os.replace()` (never shell redirection `>` in Windows PowerShell 5.1, which defaults to UTF-16LE BOM).
- **Read-only SQLite reads:** Open live SQLite WAL databases owned by another process with `?mode=ro` (`uri=True`) so read checks never create write-lock contention.
- **Non-interactive elevation traps:** Non-interactive agent shells cannot click OS UAC / elevation dialogs; never let a machine-wide installer hang invisibly waiting for a prompt. Prefer user-scoped installs or hand the user the exact single command to run in an interactive terminal.
- **Never crawl giant trees blindly:** Exclude `.git`, `node_modules`, `.venv`, and build caches when scanning disks, and read indexes or manifests first.

[Master Automation and Task Schedule](Master%20Automation%20and%20Task%20Schedule.md) · [Suggested Automations and Maintenance](Suggested%20Automations%20and%20Maintenance.md) · [Fieldcraft Map](Fieldcraft%20Map.md) · [Home](../Home.md)
