#!/usr/bin/env python3
"""Cross-platform detached process launcher for Nova Operations.

On Windows, agent shells often run inside a Job Object with
`JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE` that kills ordinary child processes the
instant a tool call exits. This helper launches via WMI `Win32_Process.Create`
(with a CreateProcess detached fallback if WMI is unavailable) so outliving
local servers, watchers, and desktop windows survive cleanly without stealing
focus (and uses POSIX `start_new_session` on macOS and Linux), verifying PID
liveness and optional TCP port readiness.

Usage examples:
    python -B -X utf8 launch_detached.py --wait-port 8080 --cmd pythonw.exe -B app.py
    python -B -X utf8 launch_detached.py --open "/path/to/file.html"
    python -B -X utf8 launch_detached.py --reveal "/path/to/file.md"
"""

from __future__ import annotations

import argparse
import base64
import ctypes
import json
import os
import platform
import socket
import subprocess
import sys
import time
from pathlib import Path

PROCESS_QUERY_LIMITED_INFORMATION = 0x1000
STILL_ACTIVE = 259
CREATE_BREAKAWAY_FROM_JOB = 0x01000000

_WIN_KERNEL32 = None


def _get_win_kernel32():
    global _WIN_KERNEL32
    if _WIN_KERNEL32 is None:
        from ctypes import wintypes

        k32 = ctypes.WinDLL("kernel32", use_last_error=True)
        k32.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        k32.OpenProcess.restype = wintypes.HANDLE
        k32.GetExitCodeProcess.argtypes = [wintypes.HANDLE, ctypes.POINTER(wintypes.DWORD)]
        k32.GetExitCodeProcess.restype = wintypes.BOOL
        k32.CloseHandle.argtypes = [wintypes.HANDLE]
        k32.CloseHandle.restype = wintypes.BOOL
        _WIN_KERNEL32 = k32
    return _WIN_KERNEL32


def _quote_win_arg(arg: str) -> str:
    if arg.startswith("/select,") and len(arg) > len("/select,"):
        path_part = arg[len("/select,") :]
        return "/select," + subprocess.list2cmdline([path_part])
    if not arg or any(ch in arg for ch in (" ", "\t", '"')):
        return subprocess.list2cmdline([arg])
    return arg


def _build_win_command_line(argv: list[str]) -> str:
    return " ".join(_quote_win_arg(a) for a in argv)


def _is_pid_alive(pid: int) -> bool:
    if pid <= 0:
        return False
    if os.name == "nt":
        from ctypes import wintypes

        k32 = _get_win_kernel32()
        handle = k32.OpenProcess(PROCESS_QUERY_LIMITED_INFORMATION, False, int(pid))
        if not handle:
            return False
        try:
            code = wintypes.DWORD(0)
            if not k32.GetExitCodeProcess(handle, ctypes.byref(code)):
                return False
            return code.value == STILL_ACTIVE
        finally:
            k32.CloseHandle(handle)
    try:
        os.kill(pid, 0)
        return True
    except PermissionError:
        return True
    except OSError:
        return False


def _wait_tcp_port(host: str, port: int, timeout_s: float, *, pid: int | None = None) -> bool:
    deadline = time.monotonic() + max(0.2, timeout_s)
    while time.monotonic() < deadline:
        if pid is not None and not _is_pid_alive(pid):
            return False
        try:
            with socket.create_connection((host, port), timeout=0.4):
                if pid is not None and not _is_pid_alive(pid):
                    return False
                return True
        except OSError:
            if pid is not None and not _is_pid_alive(pid):
                return False
            time.sleep(0.15)
    return False


def _spawn_windows_wmi(argv: list[str], cwd: str | None = None) -> tuple[int, int, str]:
    payload: dict[str, str] = {"CommandLine": _build_win_command_line(argv)}
    if cwd:
        payload["CurrentDirectory"] = str(Path(cwd).expanduser().resolve())
    b64 = base64.b64encode(json.dumps(payload, ensure_ascii=False).encode("utf-8")).decode("ascii")
    ps = (
        "$ErrorActionPreference = 'Stop';"
        "$json = [System.Text.Encoding]::UTF8.GetString([System.Convert]::FromBase64String('"
        + b64
        + "'));"
        "$obj = $json | ConvertFrom-Json;"
        "$argsMap = @{ CommandLine = [string]$obj.CommandLine };"
        "if ($obj.PSObject.Properties.Name -contains 'CurrentDirectory' -and $obj.CurrentDirectory) {"
        "  $argsMap['CurrentDirectory'] = [string]$obj.CurrentDirectory"
        "};"
        "$res = Invoke-CimMethod -ClassName Win32_Process -MethodName Create -Arguments $argsMap;"
        "if ($null -eq $res) { throw 'Win32_Process.Create returned null' };"
        "@{ ReturnValue = [int]$res.ReturnValue; ProcessId = [int]$res.ProcessId } | ConvertTo-Json -Compress"
    )
    creationflags = getattr(subprocess, "CREATE_NO_WINDOW", 0)
    try:
        proc = subprocess.run(
            ["powershell", "-NoProfile", "-NonInteractive", "-Command", ps],
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=15,
            creationflags=creationflags,
        )
    except (OSError, subprocess.SubprocessError) as exc:
        return -1, 0, str(exc)
    if proc.returncode != 0:
        return -1, 0, (proc.stderr or proc.stdout or f"powershell rc={proc.returncode}").strip()
    raw = (proc.stdout or "").strip()
    try:
        parsed = json.loads(raw)
        rv = int(parsed.get("ReturnValue", -1))
        pid = int(parsed.get("ProcessId", 0))
        err = (proc.stderr or "").strip() if rv != 0 or pid <= 0 else ""
        return rv, pid, err
    except ValueError:
        return -1, 0, f"unexpected Win32_Process.Create output: {raw[:200]} {(proc.stderr or '').strip()}".strip()


_WIN_GUI_EXECUTABLES = frozenset({"pythonw", "pythonw.exe", "pyw", "pyw.exe", "explorer", "explorer.exe"})


def _is_windows_gui_executable(argv: list[str]) -> bool:
    if not argv or not argv[0]:
        return False
    return Path(str(argv[0])).name.lower() in _WIN_GUI_EXECUTABLES


def _spawn_windows_createprocess_fallback(argv: list[str], cwd: str | None = None) -> tuple[int, int, str]:
    # Never combine DETACHED_PROCESS with CREATE_NO_WINDOW: Win32 ignores CREATE_NO_WINDOW
    # whenever DETACHED_PROCESS is set. Console executables use CREATE_NO_WINDOW |
    # CREATE_NEW_PROCESS_GROUP so no console window flashes; GUI-subsystem executables
    # (pythonw.exe, pyw.exe, explorer.exe) use CREATE_NEW_PROCESS_GROUP cleanly.
    base_flags = getattr(subprocess, "CREATE_NEW_PROCESS_GROUP", 0)
    if not _is_windows_gui_executable(argv):
        base_flags |= getattr(subprocess, "CREATE_NO_WINDOW", 0)
    resolved_cwd = str(Path(cwd).expanduser().resolve()) if cwd else None
    cmd_line = _build_win_command_line(argv)
    last_err = ""
    for flags in (base_flags | CREATE_BREAKAWAY_FROM_JOB, base_flags):
        try:
            proc = subprocess.Popen(
                cmd_line,
                cwd=resolved_cwd,
                stdin=subprocess.DEVNULL,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
                close_fds=True,
                creationflags=flags,
            )
            return 0, int(proc.pid), ""
        except OSError as exc:
            last_err = str(exc)
    return -1, 0, last_err or "CreateProcess fallback failed"


def _spawn_windows_detached(argv: list[str], cwd: str | None = None) -> tuple[int, int, str, str]:
    rc, pid, err = _spawn_windows_wmi(argv, cwd=cwd)
    if rc == 0 and pid > 0:
        return rc, pid, "", "wmi"
    fb_rc, fb_pid, fb_err = _spawn_windows_createprocess_fallback(argv, cwd=cwd)
    if fb_rc == 0 and fb_pid > 0:
        return fb_rc, fb_pid, "", "createprocess"
    combined = "; ".join(x for x in (f"WMI: {err}" if err else "", f"CreateProcess: {fb_err}" if fb_err else "") if x)
    return rc if rc != 0 else fb_rc, 0, combined or "Windows detached spawn failed", "failed"


def _spawn_posix_detached(argv: list[str], cwd: str | None = None) -> tuple[int, int, str, str]:
    try:
        proc = subprocess.Popen(
            argv,
            cwd=str(Path(cwd).expanduser().resolve()) if cwd else None,
            stdin=subprocess.DEVNULL,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            start_new_session=True,
            close_fds=True,
        )
        return 0, int(proc.pid), "", "posix"
    except OSError as exc:
        return -1, 0, str(exc), "failed"


def _open_or_reveal_argv(mode: str, target: Path) -> list[str]:
    system = platform.system()
    resolved = str(target.expanduser().resolve())
    if system == "Windows":
        if mode == "reveal":
            return ["explorer.exe", f"/select,{resolved}"]
        return ["explorer.exe", resolved]
    if system == "Darwin":
        if mode == "reveal":
            return ["open", "-R", resolved]
        return ["open", resolved]
    if mode == "reveal":
        parent = str(target.expanduser().resolve().parent)
        return ["xdg-open", parent]
    return ["xdg-open", resolved]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__)
    mode = ap.add_mutually_exclusive_group(required=True)
    mode.add_argument("--reveal", help="Reveal an existing file or folder in the OS file manager")
    mode.add_argument("--open", dest="open_path", help="Open an existing file, folder, or URL with the OS default handler")
    mode.add_argument("--cmd", nargs=argparse.REMAINDER, help="Detached command and arguments to spawn")
    ap.add_argument("--cwd", help="Working directory for the detached process")
    ap.add_argument("--wait-port", type=int, help="Optional loopback TCP port to wait for readiness")
    ap.add_argument("--host", default="127.0.0.1", help="Host for --wait-port (default: 127.0.0.1)")
    ap.add_argument("--timeout", type=float, default=10.0, help="Port readiness timeout in seconds")
    ap.add_argument("--settle-ms", type=int, default=250, help="Milliseconds to wait before checking PID liveness")
    args = ap.parse_args(argv)

    if args.reveal:
        target = Path(args.reveal).expanduser().resolve()
        if not target.exists():
            print(json.dumps({"ok": False, "error": f"Path does not exist: {target}"}))
            return 2
        cmd = _open_or_reveal_argv("reveal", target)
        is_gui_handoff = True
    elif args.open_path:
        if args.open_path.startswith(("http://", "https://")):
            system = platform.system()
            if system == "Windows":
                cmd = ["explorer.exe", args.open_path]
            elif system == "Darwin":
                cmd = ["open", args.open_path]
            else:
                cmd = ["xdg-open", args.open_path]
        else:
            target = Path(args.open_path).expanduser().resolve()
            if not target.exists():
                print(json.dumps({"ok": False, "error": f"Path does not exist: {target}"}))
                return 2
            cmd = _open_or_reveal_argv("open", target)
        is_gui_handoff = True
    else:
        cmd = list(args.cmd or [])
        if cmd and cmd[0] == "--":
            cmd = cmd[1:]
        if not cmd:
            print(json.dumps({"ok": False, "error": "--cmd requires an executable and optional arguments"}))
            return 2
        is_gui_handoff = False

    if os.name == "nt":
        rc, pid, err, spawn_method = _spawn_windows_detached(cmd, cwd=args.cwd)
    else:
        rc, pid, err, spawn_method = _spawn_posix_detached(cmd, cwd=args.cwd)

    if rc != 0 or pid <= 0:
        print(
            json.dumps(
                {
                    "ok": False,
                    "spawn_method": spawn_method,
                    "return_value": rc,
                    "pid": pid,
                    "error": err or "Detached spawn failed",
                }
            )
        )
        return 1

    if args.settle_ms > 0:
        time.sleep(args.settle_ms / 1000.0)

    alive = _is_pid_alive(pid)
    port_ready = None
    if args.wait_port is not None:
        port_ready = _wait_tcp_port(args.host, args.wait_port, args.timeout, pid=pid) if alive else False
        alive = _is_pid_alive(pid)

    ok = True if is_gui_handoff else (alive and (port_ready is True if args.wait_port is not None else True))
    result = {
        "schema": "nova-launch-detached/v1",
        "ok": ok,
        "platform": platform.system(),
        "spawn_method": spawn_method,
        "pid": pid,
        "alive": alive,
        "port": args.wait_port,
        "port_ready": port_ready,
        "argv": cmd,
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))
    return 0 if ok else 1


if __name__ == "__main__":
    # Keep redirected JSON readable on legacy Windows code pages (e.g., cp1252 with Unicode paths).
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())
