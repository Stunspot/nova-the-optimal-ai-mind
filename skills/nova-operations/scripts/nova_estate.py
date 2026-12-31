#!/usr/bin/env python3
"""Nova Emergent estate bootstrap, registry-backed launcher, and diagnostics."""

from __future__ import annotations

import argparse
import copy
import ctypes
import hashlib
import importlib.util
import json
import os
import platform
import re
import secrets
import shlex
import shutil
import stat
import subprocess
import sys
import tempfile
import time
import zipfile
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Iterator, Sequence

PRODUCT_VERSION = "7.1.0"
REGISTRY_FORMAT = "nova-path-selectors/v1"
MANIFEST_FORMAT = "nova-estate-manifest/v1"
LEGACY_MANIFEST_FORMAT = "nova-data-estate/v1"
SERVICE_MANIFEST_FORMAT = "nova-emergent-estate-services/v1"
WAKE_EVENT_SCHEMA = "nova-wake-event/v1"
WAKE_STATE_SCHEMA = "nova-wake-state/v2"
ERROR_FORMAT = "nova-emergent-operation-error/v1"
REPARSE_ATTRIBUTE = 0x400
CORE_SELECTOR_KEYS = (
    "NOVA_DATA_ROOT",
    "NOVA_CONTINUITY_HOME",
    "DUNBAR_STORE",
    "CORKBOARD_HOME",
)
KNOWN_ADDITIVE_SELECTOR_KEYS = (
    "DENNIS_PROJECT_HOME",
    "NOVA_COMMONPLACE_HOME",
    "NOVA_CONCORDANCE_HOME",
    "NOVA_SELF_HOME",
    "NOVA_NOVARAG_HOME",
)
SELECTOR_KEYS = CORE_SELECTOR_KEYS + KNOWN_ADDITIVE_SELECTOR_KEYS
LEGACY_MIND_SELECTOR_KEYS = ("MIND_CORE_DATABASE", "MIND_HOOK_RECEIPT_DIRECTORY")
MANAGED_ENVIRONMENT_KEYS = SELECTOR_KEYS + LEGACY_MIND_SELECTOR_KEYS
SERVICE_ENTRYPOINTS = {
    "continuity": ("cognitive-continuity", "scripts", "continuity_store_v2.py"),
    "worldline": ("cognitive-continuity", "scripts", "worldline_timeline.py"),
    "worldline-legacy": ("cognitive-continuity", "scripts", "worldline.py"),
    "dunbar": ("dunbar", "scripts", "dunbar.py"),
    "corkboard": ("corkboard", "scripts", "corkboard.py"),
    "project-bridge": ("dennis-stratton-project-management", "scripts", "project_bridge.py"),
    "project-management": (
        "dennis-stratton-project-management",
        "scripts",
        "project_control.py",
    ),
    "commonplace": ("commonplace", "scripts", "commonplace.py"),
    "knowledge-desk": ("commonplace", "workspace", "host.py"),
    "giles": ("rupert-giles-knowledge-steward", "scripts", "giles.py"),
    "lucerna": ("lucerna", "scripts", "teacher.py"),
    "self": ("nova-operations", "scripts", "self_index.py"),
    "knowledge": ("nova-operations", "scripts", "knowledge_bridge.py"),
    "trance": ("nova-operations", "scripts", "trance_engine.py"),
    "novarag": ("nova-operations", "scripts", "novarag_engine.py"),
}
SERVICE_LOCATIONS = {
    "continuity": "memory/continuity-v2",
    "dunbar": "memory/dunbar/people.sqlite3",
    "corkboard": "memory/corkboard",
    "project_management": "projects/project-records",
    "commonplace": "memory/commonplace",
    "concordance": "derived/concordance",
    "self": "memory/self",
    "knowledge": "derived/knowledge",
    "trance": "memory/trance",
    "novarag": "memory/novarag",
    "our_wiki": "Our Wiki",
    "giles": "knowledge/giles/catalog.json",
    "lucerna": "knowledge/lucerna",
}
ADDITIVE_WIKI_NOTES = (
    "Attachments/Prompt Library/index.html",
    "Attachments/Prompt Library/library.js",
    "Attachments/Prompt Library/library.css",
    "Notes/Prompt Archive/Read me.md",
    "About Collaborative Dynamics and Nova.md",
    "Notes/Trance and Open Reveries.md",
    "Notes/Trance Dormant Archive.md",
    "Notes/Harness Rationale and Watch Triggers.md",
    "Notes/Fieldcraft Map.md",
    "Notes/How Nova Works.md",
    "Notes/Living Memory and Archive Policies.md",
    "Notes/Master Automation and Task Schedule.md",
    "Notes/Suggested Automations and Maintenance.md",
    "Notes/Standing Decisions and Holds.md",
    "Notes/Host and Desktop Hygiene.md",
)
EMERGENT_ADDITIVE_WIKI_NOTES = (
    "Collections/Research library.md",
    "Collections/Our cookbook.md",
    "Notes/Lucerna Starter Research Atlas.md",
)
VALID_DAY7_STATUSES = frozenset(
    {"unoffered", "offered_accepted", "offered_declined", "not_applicable_veteran"}
)
GEAR_DISPLAY_NAMES = {
    "instant": "Instant Local",
    "ollama": "Private Local Semantic",
    "byo_api": "Cloud-Assisted Semantic",
}


class NovaEstateError(RuntimeError):
    def __init__(self, message: str, *, code: str = "estate_error", detail: Any = None) -> None:
        super().__init__(message)
        self.code = code
        self.detail = detail


def utc_now() -> str:
    return datetime.now(timezone.utc).isoformat().replace("+00:00", "Z")


def emit(value: Any, *, stream: Any = sys.stdout) -> None:
    if stream is None:  # Windowed Python can run without a console.
        return
    json.dump(value, stream, ensure_ascii=False, indent=2, sort_keys=False)
    stream.write("\n")


def fail(code: str, message: str, *, detail: Any = None) -> int:
    payload: dict[str, Any] = {"format": ERROR_FORMAT, "code": code, "message": message}
    if detail is not None:
        payload["detail"] = detail
    emit(payload, stream=sys.stderr)
    return 2


def platform_default_root() -> Path:
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("LOCALAPPDATA")
        if base:
            return Path(base) / "Collaborative Dynamics" / "Nova"
        return Path.home() / "AppData" / "Local" / "Collaborative Dynamics" / "Nova"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Collaborative Dynamics" / "Nova"
    base = os.environ.get("XDG_DATA_HOME")
    anchor = Path(base).expanduser() if base else Path.home() / ".local" / "share"
    return anchor / "collaborative-dynamics" / "nova"


def current_estate_locator_path() -> Path:
    system = platform.system()
    if system == "Windows":
        base = os.environ.get("LOCALAPPDATA")
        anchor = Path(base) if base else Path.home() / "AppData" / "Local"
        return anchor / "Collaborative Dynamics" / "Nova Operations" / "current-estate.json"
    if system == "Darwin":
        return Path.home() / "Library" / "Application Support" / "Collaborative Dynamics" / "Nova Operations" / "current-estate.json"
    base = os.environ.get("XDG_CONFIG_HOME")
    anchor = Path(base).expanduser() if base else Path.home() / ".config"
    return anchor / "collaborative-dynamics" / "nova" / "current-estate.json"


def read_current_estate_locator() -> Path | None:
    path = current_estate_locator_path()
    if not os.path.lexists(path):
        return None
    value = read_json(path)
    if value.get("format") != "nova-current-estate-locator/v1":
        raise NovaEstateError(f"Unsupported current-estate locator format: {path}")
    raw = value.get("root")
    if not isinstance(raw, str) or not raw.strip() or not Path(raw).expanduser().is_absolute():
        raise NovaEstateError(f"Current-estate locator has no absolute root: {path}")
    lexical = _lexical_absolute(Path(raw).expanduser())
    _assert_no_link_or_reparse(lexical, "Current estate")
    selected = lexical.resolve(strict=False)
    default = _lexical_absolute(platform_default_root()).resolve(strict=False)
    if selected == default:
        raise NovaEstateError("The platform-default estate must not have a duplicate current-estate locator")
    return selected


def default_root() -> Path:
    """Discover the registry location without depending on a shell environment."""
    located = read_current_estate_locator()
    return located if located is not None else platform_default_root()


def root_selection_source(value: str | None) -> str:
    if value:
        return "explicit_cli"
    return "platform_current_estate_locator" if os.path.lexists(current_estate_locator_path()) else "platform_default"


def _lexical_absolute(path: Path) -> Path:
    return Path(os.path.abspath(os.fspath(path)))


def _assert_no_link_or_reparse(path: Path, label: str) -> None:
    current = _lexical_absolute(path)
    while True:
        if os.path.lexists(current):
            try:
                observed = os.lstat(current)
            except OSError as exc:
                raise NovaEstateError(f"Could not inspect {label} path edge {current}: {exc}") from exc
            if stat.S_ISLNK(observed.st_mode):
                raise NovaEstateError(f"{label} crosses a symbolic link: {current}")
            if getattr(observed, "st_file_attributes", 0) & REPARSE_ATTRIBUTE:
                raise NovaEstateError(f"{label} crosses a reparse edge: {current}")
        if current.parent == current:
            break
        current = current.parent


def _assert_plain_tree(root: Path, label: str) -> None:
    """Reject links, reparse points, and special files before staging an owner tree."""
    _assert_no_link_or_reparse(root, label)
    pending = [root]
    while pending:
        current = pending.pop()
        try:
            entries = list(os.scandir(current))
        except OSError as exc:
            raise NovaEstateError(f"Could not inspect {label} directory {current}: {exc}") from exc
        for entry in entries:
            path = Path(entry.path)
            try:
                observed = entry.stat(follow_symlinks=False)
            except OSError as exc:
                raise NovaEstateError(f"Could not inspect {label} path {path}: {exc}") from exc
            if stat.S_ISLNK(observed.st_mode):
                raise NovaEstateError(f"{label} contains a symbolic link: {path}")
            if getattr(observed, "st_file_attributes", 0) & REPARSE_ATTRIBUTE:
                raise NovaEstateError(f"{label} contains a reparse edge: {path}")
            if stat.S_ISDIR(observed.st_mode):
                pending.append(path)
            elif not stat.S_ISREG(observed.st_mode):
                raise NovaEstateError(f"{label} contains a non-regular file: {path}")

def normalize_root(value: str | None) -> Path:
    candidate = Path(value).expanduser() if value else default_root()
    if not candidate.is_absolute():
        raise NovaEstateError("Nova data root must be an absolute path")
    lexical = _lexical_absolute(candidate)
    if lexical == Path(lexical.anchor):
        raise NovaEstateError("Nova data root cannot be a filesystem root")
    if any(part.casefold() == ".codex" for part in lexical.parts):
        raise NovaEstateError("Nova-owned state cannot live under .codex")
    _assert_no_link_or_reparse(lexical, "Nova data root")
    return lexical.resolve(strict=False)


def layout(root: Path) -> dict[str, Path]:
    return {
        "NOVA_DATA_ROOT": root,
        "NOVA_CONTINUITY_HOME": root / "memory" / "continuity-v2",
        "DUNBAR_STORE": root / "memory" / "dunbar" / "people.sqlite3",
        "CORKBOARD_HOME": root / "memory" / "corkboard",
        "DENNIS_PROJECT_HOME": root / "projects" / "project-records",
        "NOVA_COMMONPLACE_HOME": root / "memory" / "commonplace",
        "NOVA_CONCORDANCE_HOME": root / "derived" / "concordance",
        "NOVA_SELF_HOME": root / "memory" / "self",
        "NOVA_NOVARAG_HOME": root / "memory" / "novarag",
        "knowledge_dir": root / "derived" / "knowledge",
        "novarag_derived_dir": root / "derived" / "novarag",
        "trance_dir": root / "memory" / "trance",
        "wake_state": root / "estate" / "wake-state.json",
        "registry": root / "estate" / "path-selectors.json",
        "manifest": root / "estate" / "manifest.json",
        "service_manifest": root / "estate" / "nova-emergent-services.json",
        "env_file": root / "estate" / "nova.env",
    }


def is_emergent_edition() -> bool:
    return (skill_root() / "lucerna" / "scripts" / "teacher.py").is_file()


def legacy_1_0_0_partial(root: Path) -> bool:
    """Recognize only the proven-empty footprint left by the old init order."""
    if not root.is_dir():
        return False
    allowed = {
        "memory",
        "memory/corkboard",
        "memory/dunbar",
        "memory/continuity-v2",
        "projects",
        "projects/project-records",
        "estate",
    }
    required = {"memory/corkboard", "memory/dunbar", "projects/project-records"}
    observed: set[str] = set()
    for current, directories, files in os.walk(root, topdown=True, followlinks=False):
        current_path = Path(current)
        for name in directories:
            path = current_path / name
            _assert_no_link_or_reparse(path, "Legacy partial estate")
            relative = path.relative_to(root).as_posix()
            if relative not in allowed:
                return False
            observed.add(relative)
        if files:
            return False
    return required.issubset(observed)

def skill_root() -> Path:
    return Path(__file__).resolve().parents[2]


def service_script(service: str) -> Path:
    try:
        relative = SERVICE_ENTRYPOINTS[service]
    except KeyError:
        raise NovaEstateError(f"Unknown Nova service: {service}") from None
    if relative[0] == "nova-operations" and relative[1] == "scripts":
        path = Path(__file__).resolve().parent / relative[2]
    else:
        path = skill_root().joinpath(*relative)
    _assert_no_link_or_reparse(path, "Bundled Nova service")
    if not path.is_file():
        raise NovaEstateError(f"Nova service entrypoint is missing: {path}")
    return path


def continuity_paths() -> dict[str, Path]:
    root = skill_root() / "cognitive-continuity"
    return {
        "root": root,
        "store": root / "scripts" / "continuity_store_v2.py",
        "worldline": root / "scripts" / "worldline_timeline.py",
        "worldline_legacy": root / "scripts" / "worldline.py",
        "validate": root / "scripts" / "validate_continuity_v2.py",
        "runtime": root / "scripts" / "workspace_runtime.py",
        "mutation_probe": Path(__file__).resolve().parent / "probe_continuity_mutation.py",
    }


def require_continuity_package() -> dict[str, Path]:
    paths = continuity_paths()
    for key, path in paths.items():
        _assert_no_link_or_reparse(path, "Canonical Continuity package")
    missing = [str(path) for key, path in paths.items() if key != "root" and not path.is_file()]
    if missing:
        raise NovaEstateError("Canonical Cognitive Continuity package is incomplete: " + ", ".join(missing))
    return paths


def read_json(path: Path) -> dict[str, Any]:
    _assert_no_link_or_reparse(path, "JSON configuration")
    try:
        first = path.read_bytes()
        second = path.read_bytes()
    except FileNotFoundError:
        raise NovaEstateError(f"Required file is missing: {path}") from None
    except OSError as exc:
        raise NovaEstateError(f"Could not read {path}: {exc}") from exc
    if first != second:
        raise NovaEstateError(f"File changed during stable read: {path}")
    try:
        value = json.loads(first.decode("utf-8"))
    except (UnicodeDecodeError, json.JSONDecodeError) as exc:
        raise NovaEstateError(f"Could not decode {path}: {exc}") from exc
    if not isinstance(value, dict):
        raise NovaEstateError(f"Expected a JSON object: {path}")
    return value


def _normalized_selector(key: str, raw: Any, root: Path) -> str:
    if not isinstance(raw, str) or not raw.strip():
        raise NovaEstateError(f"Selector registry lacks {key}")
    candidate = Path(raw).expanduser()
    if not candidate.is_absolute() or "\x00" in raw:
        raise NovaEstateError(f"Selector {key} must be an absolute path")
    lexical = _lexical_absolute(candidate)
    _assert_no_link_or_reparse(lexical, key)
    target = lexical.resolve(strict=False)
    expected = layout(root)[key].resolve(strict=False)
    if target != expected:
        raise NovaEstateError(f"Existing {key} conflicts with the Nova Emergent estate layout")
    if key != "NOVA_DATA_ROOT":
        try:
            target.relative_to(root)
        except ValueError:
            raise NovaEstateError(f"{key} escapes NOVA_DATA_ROOT") from None
        if any(part.casefold() == ".codex" for part in target.parts):
            raise NovaEstateError(f"{key} resolves under .codex")
    return str(target)


def registry_upgrade_analysis(
    registry: dict[str, Any], root: Path
) -> tuple[dict[str, Any], dict[str, str], list[str]]:
    if registry.get("format") != REGISTRY_FORMAT:
        raise NovaEstateError(f"Unsupported selector registry format: {registry.get('format')!r}")
    active = registry.get("active_values")
    if not isinstance(active, dict):
        raise NovaEstateError("Selector registry lacks active_values")
    values: dict[str, str] = {}
    for key in CORE_SELECTOR_KEYS:
        values[key] = _normalized_selector(key, active.get(key), root)
    missing: list[str] = []
    for key in KNOWN_ADDITIVE_SELECTOR_KEYS:
        raw = active.get(key)
        if raw is None:
            missing.append(key)
            continue
        # Only absent/null legacy additions are migrations; present malformed
        # values are corruption and must never be silently normalized.
        values[key] = _normalized_selector(key, raw, root)
    for key in LEGACY_MIND_SELECTOR_KEYS:
        legacy_value = active.get(key)
        if legacy_value is not None and (not isinstance(legacy_value, str) or not legacy_value.strip()):
            raise NovaEstateError(f"Existing {key} must be null or a nonempty legacy selector string")
    return active, values, missing


def registry_values(registry: dict[str, Any], root: Path) -> dict[str, str]:
    _, values, missing = registry_upgrade_analysis(registry, root)
    if missing:
        raise NovaEstateError("Selector registry lacks " + ", ".join(missing))
    return {key: values[key] for key in SELECTOR_KEYS}


def _fsync_parent(path: Path) -> None:
    if os.name == "nt":
        return
    descriptor = os.open(path, os.O_RDONLY)
    try:
        os.fsync(descriptor)
    finally:
        os.close(descriptor)


def _os_replace_with_retry(src: str | Path, dst: str | Path) -> None:
    for attempt in range(10):
        try:
            os.replace(src, dst)
            return
        except PermissionError:
            if os.name != "nt" or attempt == 9:
                raise
            time.sleep(0.015 * (attempt + 1))


def atomic_text(path: Path, payload: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary = tempfile.mkstemp(prefix=path.name + ".", suffix=".tmp", dir=path.parent)
    try:
        with os.fdopen(fd, "w", encoding="utf-8", newline="\n") as handle:
            handle.write(payload)
            handle.flush()
            os.fsync(handle.fileno())
        _os_replace_with_retry(temporary, path)
        _fsync_parent(path.parent)
    finally:
        if os.path.exists(temporary):
            os.unlink(temporary)


def atomic_json(path: Path, value: dict[str, Any]) -> None:
    atomic_text(path, json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def custom_root_requires_locator(root: Path) -> bool:
    return root != _lexical_absolute(platform_default_root()).resolve(strict=False)


def assert_locator_conflict_free(root: Path) -> Path | None:
    located = read_current_estate_locator()
    if located is not None and located != root:
        raise NovaEstateError(
            f"Current-estate locator already selects {located}; refusing to select conflicting root {root}"
        )
    return located


def write_current_estate_locator(root: Path) -> None:
    if not custom_root_requires_locator(root):
        return
    path = current_estate_locator_path()
    _assert_no_link_or_reparse(path, "Current-estate locator")
    atomic_json(
        path,
        {
            "format": "nova-current-estate-locator/v1",
            "root": str(root),
            "registry": "estate/path-selectors.json",
            "set_at_utc": utc_now(),
            "authority": "discovery_pointer_only_registry_must_corroborate",
        },
    )


def remove_current_estate_locator_if_owned(root: Path) -> None:
    path = current_estate_locator_path()
    try:
        located = read_current_estate_locator()
    except NovaEstateError:
        return
    if located != root:
        return
    try:
        path.unlink()
        _fsync_parent(path.parent)
    except OSError:
        return


def process_environment(values: dict[str, str]) -> dict[str, str]:
    """Replace inherited Nova selectors with one exact registry snapshot."""
    env = os.environ.copy()
    for key in MANAGED_ENVIRONMENT_KEYS:
        env.pop(key, None)
    env.update({key: values[key] for key in SELECTOR_KEYS})
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env

def user_environment_values(keys: tuple[str, ...]) -> dict[str, str | None]:
    if platform.system() != "Windows":
        return {key: None for key in keys}
    import winreg

    values: dict[str, str | None] = {}
    try:
        handle = winreg.OpenKey(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_READ)
    except FileNotFoundError:
        return {key: None for key in keys}
    with handle:
        for key in keys:
            try:
                value, _ = winreg.QueryValueEx(handle, key)
                values[key] = str(value)
            except FileNotFoundError:
                values[key] = None
    return values


def require_windows_environment_flag_supported(requested: bool) -> None:
    if requested and platform.system() != "Windows":
        raise NovaEstateError("--apply-user-environment is a Windows-only convenience and must not be used on this platform")


def apply_windows_user_environment(values: dict[str, str]) -> None:
    require_windows_environment_flag_supported(True)
    import winreg

    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER, "Environment", 0, winreg.KEY_SET_VALUE) as handle:
        for key, value in values.items():
            winreg.SetValueEx(handle, key, 0, winreg.REG_SZ, value)
    try:
        ctypes.windll.user32.SendMessageTimeoutW(
            0xFFFF,
            0x001A,
            0,
            "Environment",
            0x0002,
            5000,
            None,
        )
    except Exception:
        pass



def optional_environment_copy(values: dict[str, str], requested: bool) -> dict[str, Any]:
    result: dict[str, Any] = {
        "environment_requested": requested,
        "environment_applied": False,
        "environment_state": "not_requested",
        "environment_error": None,
        "restart_required": False,
    }
    if not requested:
        return result
    try:
        apply_windows_user_environment(values)
    except OSError as exc:
        result.update(environment_state="failed_may_be_partial",
                      environment_error=f"{type(exc).__name__}: {exc}",
                      environment_retry="Re-run init or upgrade for this same root with --apply-user-environment; preserve the configured estate.")
        return result
    result.update(environment_applied=True, environment_state="applied", restart_required=True)
    return result

def run_json(
    command: Sequence[str],
    *,
    env: dict[str, str] | None = None,
    input_value: Any = None,
) -> tuple[int, Any, str]:
    completed = subprocess.run(
        list(command),
        env=env,
        input=(json.dumps(input_value, ensure_ascii=False) + "\n" if input_value is not None else None),
        stdin=(None if input_value is not None else subprocess.DEVNULL),
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding="utf-8",
        errors="replace",
        check=False,
    )
    stdout = completed.stdout.strip()
    stderr = completed.stderr.strip()
    parsed: Any = None
    if stdout:
        try:
            parsed = json.loads(stdout)
        except json.JSONDecodeError:
            parsed = stdout
    return completed.returncode, parsed, stderr


def service_command(service: str, service_args: Sequence[str]) -> list[str]:
    return [sys.executable, "-B", "-X", "utf8", str(service_script(service)), *service_args]


def run_service_process(
    service: str,
    service_args: Sequence[str],
    values: dict[str, str],
    *,
    capture: bool = False,
) -> subprocess.CompletedProcess[str]:
    command = service_command(service, service_args)
    options: dict[str, Any] = {
        "env": process_environment(values),
        "check": False,
        "text": True,
        "encoding": "utf-8",
        "errors": "replace",
    }
    if capture:
        options.update(
            stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
        )
    return subprocess.run(command, **options)


def commonplace_support(values: dict[str, str], *, verify: bool) -> dict[str, Any]:
    operation = "verify" if verify else "status"
    try:
        command = service_command(
            "commonplace",
            ["--estate-root", values["NOVA_DATA_ROOT"], operation, "--json"],
        )
    except NovaEstateError as exc:
        return {
            "available": False,
            "exit_code": None,
            "operation": operation,
            "result": None,
            "error": str(exc),
            "canonical": None,
            "concordance": {"status": "unavailable", "reason": "entrypoint_missing"},
        }
    code, result, stderr = run_json(
        command,
        env=process_environment(values),
    )
    payload: dict[str, Any] = {
        "available": code == 0,
        "exit_code": code,
        "operation": operation,
        "result": result,
    }
    if stderr:
        payload["stderr"] = stderr
    if isinstance(result, dict):
        if verify:
            payload["canonical"] = result.get("canonical")
            payload["concordance"] = result.get("concordance")
        else:
            payload["canonical"] = {
                key: value for key, value in result.items() if key != "concordance"
            }
            payload["concordance"] = result.get("concordance")
    return payload


def launcher_payload() -> dict[str, Any]:
    entries: dict[str, Any] = {}
    ready = True
    for service, relative in SERVICE_ENTRYPOINTS.items():
        path = skill_root().joinpath(*relative)
        error = None
        try:
            service_script(service)
            present = True
        except NovaEstateError as exc:
            present = False
            error = str(exc)
        optional = service == "knowledge-desk" or (service == "lucerna" and not is_emergent_edition())
        entries[service] = {"path": str(path), "present": present, "optional": optional}
        if error:
            entries[service]["error"] = error
        ready = ready and (present or optional)
    return {
        "ready": ready,
        "shell_used": False,
        "selector_source": "estate/path-selectors.json",
        "services": entries,
    }


def probe_mutation_support(canonical: dict[str, Path], values: dict[str, str]) -> dict[str, Any]:
    code, result, stderr = run_json(
        [
            sys.executable,
            "-B",
            "-X",
            "utf8",
            str(canonical["mutation_probe"]),
            "--runtime",
            str(canonical["runtime"]),
            "--workspace",
            values["NOVA_CONTINUITY_HOME"],
        ],
        env=process_environment(values),
    )
    valid_shape = (
        isinstance(result, dict)
        and result.get("format") == "nova-continuity-mutation-support/v1"
        and isinstance(result.get("supported"), bool)
        and result.get("probe_completed") is True
        and result.get("source_mutated") is False
    )
    if valid_shape and result["supported"]:
        valid_shape = (
            (result.get("qualified") is True and result.get("status") == "qualified")
            or (result.get("qualified") is False
                and result.get("status") == "preflight_supported"
                and result.get("transaction_probe_required") is True)
        )
    if not valid_shape:
        result = {
            "format": "nova-continuity-mutation-support/v1",
            "supported": False,
            "probe_completed": False,
            "code": "probe_output_invalid",
            "detail": result,
            "source_mutated": False,
        }
    if code != 0:
        result = {
            "format": "nova-continuity-mutation-support/v1",
            "supported": False,
            "qualified": False,
            "probe_completed": False,
            "code": "probe_process_failed",
            "reported_result": result,
            "source_mutated": False,
        }
    result["exit_code"] = code
    if stderr:
        result["stderr"] = stderr
    return result


def continuity_support(values: dict[str, str], *, validate: bool) -> dict[str, Any]:
    canonical = continuity_paths()
    env = process_environment(values)

    def unavailable(*keys: str) -> dict[str, Any] | None:
        try:
            for key in keys:
                path = canonical[key]
                _assert_no_link_or_reparse(path, "Canonical Continuity package")
                if not path.is_file():
                    raise NovaEstateError(f"Canonical Continuity {key} entrypoint is missing: {path}")
        except NovaEstateError as exc:
            return {"supported": False, "exit_code": None,
                    "code": "package_unavailable", "error": str(exc)}
        return None

    read = unavailable("store")
    if read is None:
        code, opened, stderr = run_json(
            [sys.executable, "-B", "-X", "utf8", str(canonical["store"]), "open"], env=env,
        )
        read = {"supported": code == 0, "exit_code": code,
                "result": opened, "stderr": stderr or None}
    mutation = unavailable("runtime", "mutation_probe")
    if mutation is None:
        mutation = probe_mutation_support(canonical, values)
    else:
        mutation.update(qualified=False, probe_completed=False, source_mutated=False)
    result: dict[str, Any] = {"read": read, "mutation": mutation}
    if validate:
        validation = unavailable("validate")
        if validation is None:
            code, validated, stderr = run_json(
                [sys.executable, "-B", "-X", "utf8", str(canonical["validate"]),
                 values["NOVA_CONTINUITY_HOME"]], env=env,
            )
            validation = {"supported": code == 0, "exit_code": code,
                          "result": validated, "stderr": stderr or None}
        result["validation"] = validation
    return result


def continuity_operating_mode(support: dict[str, Any]) -> str:
    """Report readiness without granting or inferring transaction qualification."""
    if not support["read"].get("supported"):
        return "unavailable"
    mutation = support["mutation"]
    if (mutation.get("supported") is not True
            or mutation.get("exit_code") != 0
            or mutation.get("probe_completed") is not True):
        return "read_only"
    if mutation.get("qualified") is True:
        return "full"
    if mutation.get("status") == "preflight_supported" and mutation.get("transaction_probe_required") is True:
        return "transaction_guarded"
    return "read_only"


def load_configured_root(root_value: str | None) -> tuple[Path, dict[str, str], dict[str, Path]]:
    root = normalize_root(root_value)
    paths = layout(root)
    registry = read_json(paths["registry"])
    return root, registry_values(registry, root), paths


def status_payload(root: Path, *, root_source: str = "explicit") -> dict[str, Any]:
    paths = layout(root)
    payload: dict[str, Any] = {
        "format": "nova-emergent-estate-status/v2",
        "product_version": PRODUCT_VERSION,
        "root": str(root),
        "root_selection_source": root_source,
        "selector_authority": "registry",
        "registry": {"path": str(paths["registry"]), "present": paths["registry"].is_file()},
        "manifest": {"path": str(paths["manifest"]), "present": paths["manifest"].is_file()},
        "configured": False,
        "global_environment_required": False,
        "restart_required": False,
        "current_estate_locator": {
            "path": str(current_estate_locator_path()),
            "present": os.path.lexists(current_estate_locator_path()),
            "role": "discovery_pointer_only",
        },
    }
    if not paths["registry"].is_file():
        if legacy_1_0_0_partial(root):
            payload["state"] = "legacy_1_0_0_partial"
            payload["repair"] = "retry init against the same root; only the proven-empty legacy footprint will be replaced"
        else:
            payload["state"] = "not_configured"
        payload["default_is_outside_codex"] = ".codex" not in {part.casefold() for part in root.parts}
        return payload
    try:
        registry = read_json(paths["registry"])
        _, _, missing = registry_upgrade_analysis(registry, root)
        if missing:
            payload["state"] = "upgrade_required"
            payload["missing_selectors"] = missing
            payload["upgrade_paths"] = {key: str(paths[key]) for key in missing}
            return payload
        values = registry_values(registry, root)
        support = continuity_support(values, validate=False)
        commonplace = commonplace_support(values, verify=False)
        launcher = launcher_payload()
        environment_matches = {key: os.environ.get(key) == value for key, value in values.items()}
        continuity_present = Path(values["NOVA_CONTINUITY_HOME"]).is_dir()
        project_records_present = Path(values["DENNIS_PROJECT_HOME"]).is_dir()
        commonplace_present = Path(values["NOVA_COMMONPLACE_HOME"]).is_dir()
        concordance_present = Path(values["NOVA_CONCORDANCE_HOME"]).is_dir()
        canonical_commonplace = commonplace.get("canonical")
        commonplace_initialized = bool(
            commonplace.get("available")
            and isinstance(canonical_commonplace, dict)
            and canonical_commonplace.get("initialized")
        )
        concordance = commonplace.get("concordance")
        concordance_state = (
            concordance.get("status", "unavailable") if isinstance(concordance, dict) else "unavailable"
        )
        operating_mode = continuity_operating_mode(support)
        payload.update(
            selectors=values,
            environment_convenience={
                "supported": platform.system() == "Windows",
                "required": False,
                "matches_current_process": environment_matches,
            },
            configured=True,
            continuity_present=continuity_present,
            project_records_present=project_records_present,
            commonplace_present=commonplace_present,
            concordance_present=concordance_present,
            continuity_read_support=support["read"],
            continuity_mutation_support=support["mutation"],
            continuity_operating_mode=operating_mode,
            commonplace=commonplace,
            commonplace_initialized=commonplace_initialized,
            concordance_state=concordance_state,
            launcher=launcher,
            state=(
                "configured_service_missing"
                if not (
                    continuity_present
                    and project_records_present
                    and commonplace_present
                    and concordance_present
                    and launcher["ready"]
                    and commonplace_initialized
                )
                else (
                    "configured_service_attention"
                    if concordance_state not in {"current", "unavailable"}
                    else "configured"
                )
            ),
        )
    except NovaEstateError as exc:
        payload["state"] = "registry_invalid"
        payload["error"] = str(exc)
    return payload

def command_plan(args: argparse.Namespace) -> int:
    root = normalize_root(args.root)
    paths = layout(root)
    current = status_payload(root, root_source=root_selection_source(args.root))
    state = current.get("state")
    manifest_format: str | None = None
    if paths["manifest"].is_file():
        try:
            observed_manifest_format = read_json(paths["manifest"]).get("format")
            if isinstance(observed_manifest_format, str):
                manifest_format = observed_manifest_format
        except NovaEstateError:
            manifest_format = None

    if state == "upgrade_required":
        missing = [key for key in current.get("missing_selectors", []) if key in KNOWN_ADDITIVE_SELECTOR_KEYS]
        exact_commonplace_addition = missing == ["NOVA_COMMONPLACE_HOME", "NOVA_CONCORDANCE_HOME"]
        operation = "add_commonplace_and_concordance" if exact_commonplace_addition else "additive_upgrade"
        proposed_selectors = {key: str(paths[key]) for key in missing}
        effects = [
            "add only the missing approved selectors to the authoritative registry",
            "stage and publish an empty generation-zero Commonplace plus its bound empty lexical, model-free Concordance",
            "update the Nova environment helper and product-service metadata before the registry commit point",
            "preserve every existing canonical owner and its bytes unchanged",
        ]
        if "DENNIS_PROJECT_HOME" in missing:
            effects.insert(1, "create the missing centralized Project Management location")
        does_not = [
            "initialize, move, rewrite, or delete existing Cognitive Continuity",
            "modify existing Corkboard, Dunbar, Project Management, MIND, pursuit, persona, repository, or external-corpus state",
            "capture notes, crawl files, or copy specialist-owner state into Commonplace or Concordance",
            "replace or relabel a historical nova-data-estate/v1 manifest",
            "install or replace the Nova Emergent plugin, publish, or migrate a live estate without separate execution authority",
        ]
    elif state in {"configured", "configured_service_attention", "configured_service_missing"}:
        operation = "no_selector_change"
        proposed_selectors = {}
        effects = ["make no selector or estate mutation; inspect the reported service state"]
        does_not = ["initialize or overwrite any configured service"]
    elif state == "registry_invalid":
        operation = "blocked_for_inspection"
        proposed_selectors = {}
        effects = ["make no mutation until the invalid registry condition is resolved"]
        does_not = ["guess, replace, or normalize conflicting owner selectors"]
    else:
        operation = "initialize_estate"
        proposed_selectors = {key: str(paths[key]) for key in SELECTOR_KEYS}
        effects = [
            "initialize one absent Cognitive Continuity v2 workspace",
            "publish one complete selector registry and estate manifest",
            "create empty Corkboard, Dunbar, and centralized Project Management locations plus an empty generation-zero Commonplace and bound lexical, model-free Concordance",
            "optionally set current-user environment selectors on Windows",
        ]
        does_not = [
            "install or replace the Nova Emergent plugin",
            "import contacts, conversations, projects, reminders, or existing stores",
            "capture notes, crawl files, or copy specialist-owner state into Commonplace or Concordance",
            "enable Arm's Reach, a prompt hook, a local model, embeddings, or a vector database",
            "delete, migrate, merge, or publish data",
        ]

    emit(
        {
            "format": "nova-emergent-estate-plan/v2",
            "product_version": PRODUCT_VERSION,
            "root": str(root),
            "operation": operation,
            "current": current,
            "proposed_selectors": proposed_selectors,
            "manifest_strategy": (
                "preserve_historical_manifest_and_publish_additive_product_service_sidecar"
                if manifest_format == LEGACY_MANIFEST_FORMAT
                else "use_product_estate_manifest"
            ),
            "effects_if_authorized": effects,
            "runtime_contract": {
                "selector_authority": "registry",
                "global_environment_required": False,
                "launcher": "nova_estate.py run",
            },
            "does_not": does_not,
        }
    )
    return 0
def command_status(args: argparse.Namespace) -> int:
    root = normalize_root(args.root)
    emit(status_payload(root, root_source=root_selection_source(args.root)))
    return 0


def _create_parent_chain(parent: Path) -> list[Path]:
    missing: list[Path] = []
    cursor = parent
    while not cursor.exists():
        missing.append(cursor)
        if cursor.parent == cursor:
            raise NovaEstateError(f"Cannot create estate parent: {parent}")
        cursor = cursor.parent
    _assert_no_link_or_reparse(cursor, "Estate parent")
    created: list[Path] = []
    try:
        for path in reversed(missing):
            path.mkdir()
            created.append(path)
    except OSError as exc:
        for path in reversed(created):
            try:
                path.rmdir()
            except OSError:
                pass
        raise NovaEstateError(f"Could not create estate parent {parent}: {exc}") from exc
    return created


def _cleanup_empty_parents(created: Sequence[Path]) -> None:
    for path in reversed(created):
        try:
            path.rmdir()
        except OSError:
            pass


def _bootstrap_environment() -> dict[str, str]:
    env = os.environ.copy()
    for key in MANAGED_ENVIRONMENT_KEYS:
        env.pop(key, None)
    env["PYTHONDONTWRITEBYTECODE"] = "1"
    return env


def _selector_values(paths: dict[str, Path]) -> dict[str, str]:
    return {key: str(paths[key]) for key in SELECTOR_KEYS}


def _env_text(
    values: dict[str, str], *, active_values: dict[str, Any] | None = None
) -> str:
    exported = dict(values)
    if active_values is not None:
        for key in LEGACY_MIND_SELECTOR_KEYS:
            value = active_values.get(key)
            if isinstance(value, str) and value.strip():
                exported[key] = value
    def shell_literal(value: str) -> str:
        # This is POSIX shell source, not JSON: keep all path bytes literal.
        escaped = value.replace("\\", "\\\\").replace('"', '\\"')
        escaped = escaped.replace("$", "\\$").replace("`", "\\`")
        return '"' + escaped + '"'
    return "\n".join(f"export {key}={shell_literal(value)}" for key, value in exported.items()) + "\n"


def _build_starter_giles_catalog(final_root: Path, *, is_emergent: bool) -> dict[str, Any]:
    sroot = skill_root()
    stores: list[dict[str, Any]] = [
        {
            "id": "our-wiki",
            "name": "Our Wiki",
            "summary": "Shared Markdown notebook holding living domain explanations, working conventions, synthesis notes, Collaborative Dynamics orientation, and our Prompt Archive.",
            "use_when": [
                "Checking or recording durable domain wisdom, conventions, and synthesis",
                "Reading Home.md before inventing over inhabited work",
                "Finding or saving reusable prompts in the Prompt Archive",
            ],
            "aliases": ["wiki", "notebook", "shared brain", "our notebook"],
            "topics": ["wiki", "notes", "prompts", "conventions", "synthesis"],
            "location": str(final_root / "Our Wiki"),
            "kind": "folder",
            "role": "canonical",
            "lifecycle": "current",
            "inspection": "content_sampled",
            "provenance": "Pre-seeded starter Markdown vault initialized by Nova Operations.",
            "owner": "User and Nova",
            "entrypoint": "Home.md",
            "favorite": True,
            "sections": [
                {"id": "notes", "title": "Notes", "path": "Notes", "summary": "Working explanations, synthesis, and methods.", "topics": ["notes", "methods"]},
                {"id": "prompt-archive", "title": "Prompt Archive", "path": "Collections/Prompt Archive.md", "summary": "Curated stunspot prompt showcase, interactive reader, and saved prompts.", "topics": ["prompts", "phials", "promptcraft"]},
                {"id": "about", "title": "About Collaborative Dynamics & Nova", "path": "About Collaborative Dynamics and Nova.md", "summary": "Studio background, official links, Discord, and Patreon routes.", "topics": ["about", "branding", "community"]},
                {"id": "help", "title": "Working with Nova", "path": "Help/Working with Nova.md", "summary": "Shared notebook habits, search, and recovery.", "topics": ["help", "workflow"]},
            ],
        },
        {
            "id": "prompt-archive",
            "name": "Prompt Archive",
            "summary": "Reusable model prompts, phials, and performance seeds stored as Markdown notes in Our Wiki with a local HTML reader and FTS5 search index.",
            "use_when": [
                "Looking up a named prompt or phial to run or adapt",
                "Saving a newly forged or collected prompt for reuse",
                "Browsing stunspot starter instruments by subject",
            ],
            "aliases": ["prompt library", "phials", "phial forge", "prompts"],
            "topics": ["prompts", "promptcraft", "phials", "instruments"],
            "location": str(final_root / "Our Wiki"),
            "kind": "folder",
            "role": "canonical",
            "lifecycle": "current",
            "inspection": "content_sampled",
            "provenance": "Starter Prompt Archive in Our Wiki.",
            "owner": "User and Nova",
            "entrypoint": "Collections/Prompt Archive.md",
            "favorite": True,
            "sections": [
                {"id": "entries", "title": "Prompt Entries", "path": "Notes/Prompt Archive/Entries", "summary": "Exact prompt Markdown notes and working annotations.", "topics": ["prompts", "exact-text"]},
                {"id": "browse", "title": "Subject Shelves", "path": "Notes/Prompt Archive/Browse", "summary": "Subject and alphabetical prompt indexes.", "topics": ["browse", "subjects"]},
                {"id": "reader", "title": "Interactive HTML Library", "path": "Attachments/Prompt Library", "summary": "Offline local browser reader and search bundle.", "topics": ["reader", "search"]},
            ],
        },
        {
            "id": "commonplace",
            "name": "Commonplace Notes",
            "summary": "Bounded source excerpts, atomic notes, and provenance-preserving captures indexed by Concordance.",
            "use_when": ["Searching or retaining bounded captures and source excerpts"],
            "aliases": ["captures", "excerpts"],
            "topics": ["notes", "excerpts", "provenance"],
            "location": str(final_root / "memory" / "commonplace"),
            "kind": "folder",
            "role": "canonical",
            "lifecycle": "current",
            "inspection": "metadata_only",
            "provenance": "Initialized generation-zero Commonplace store.",
            "owner": "Commonplace",
            "entrypoint": "",
            "favorite": False,
            "sections": [],
        },
        {
            "id": "project-records",
            "name": "Project Records",
            "summary": "Structured project outcomes, milestones, dependencies, and delivery state managed by Dennis Stratton.",
            "use_when": ["Checking active project plans, blockers, or next actions"],
            "aliases": ["dennis", "projects", "project bridge"],
            "topics": ["projects", "milestones", "delivery"],
            "location": str(final_root / "projects" / "project-records"),
            "kind": "folder",
            "role": "canonical",
            "lifecycle": "current",
            "inspection": "metadata_only",
            "provenance": "Centralized project-management store.",
            "owner": "Dennis Stratton Project Management",
            "entrypoint": "",
            "favorite": False,
            "sections": [],
        },
    ]

    if is_emergent:
        stores.append(
            {
                "id": "lucerna-research",
                "name": "Lucerna Learning & Research Library",
                "summary": "Pre-seeded with the 43-lesson course A Primrose Path into Machine Learning plus 28 open-access AI/agent research papers, 12 concept links, and 3 Research Dossiers.",
                "use_when": [
                    "Studying machine learning or reading retained academic papers",
                    "Exploring pre-stitched research dossiers on representation geometry, agent harnesses, or latent reasoning",
                    "Connecting offline Practical Reference Library packs",
                ],
                "aliases": ["lucerna", "research library", "papers", "primrose path"],
                "topics": ["research", "papers", "machine-learning", "dossiers", "agents"],
                "location": str(final_root / "knowledge" / "lucerna"),
                "kind": "folder",
                "role": "canonical",
                "lifecycle": "current",
                "inspection": "content_sampled",
                "provenance": "Pre-seeded Nova Emergent Lucerna starter workspace.",
                "owner": "Lucerna",
                "entrypoint": "",
                "favorite": True,
                "sections": [],
            }
        )
        recipe_dir = sroot / "household-foodcraft" / "recipe-resource"
        if recipe_dir.is_dir():
            ep = "README.md" if (recipe_dir / "README.md").is_file() else ""
            stores.append(
                {
                    "id": "recipes",
                    "name": "Household Foodcraft Recipe Cupboard",
                    "summary": "1,876 prepared functional recipes and Stunspot's Guide to Gastronomic Engineering.",
                    "use_when": ["Finding recipes, culinary ratios, substitutions, or meal plans"],
                    "aliases": ["cookbook", "foodcraft", "recipes"],
                    "topics": ["cooking", "recipes", "foodcraft"],
                    "location": str(recipe_dir.resolve()),
                    "kind": "folder",
                    "role": "canonical",
                    "lifecycle": "current",
                    "inspection": "description_reviewed",
                    "provenance": "Bundled Nova Emergent Household Foodcraft recipe resource.",
                    "owner": "Household Foodcraft",
                    "entrypoint": ep,
                    "favorite": True,
                    "sections": [],
                }
            )
        atlas_kb = sroot / "atlas-sovereign-wealth-steward" / "references" / "canonical" / "knowledge-bases"
        if atlas_kb.is_dir():
            stores.append(
                {
                    "id": "wealth-knowledge-bases",
                    "name": "Atlas Sovereign Wealth Knowledge Bases",
                    "summary": "Five practitioner field guides covering personal financial system design, tactical hedging, disaster-mode safety, capital mobility, and behavioral cashflow.",
                    "use_when": ["Consulting deep wealth-stewardship and contingency frameworks"],
                    "aliases": ["atlas", "wealth guides"],
                    "topics": ["finance", "investing", "risk", "cashflow"],
                    "location": str(atlas_kb.resolve()),
                    "kind": "folder",
                    "role": "canonical",
                    "lifecycle": "current",
                    "inspection": "description_reviewed",
                    "provenance": "Bundled Nova Emergent Atlas practitioner knowledge bases.",
                    "owner": "Atlas Sovereign Wealth Steward",
                    "entrypoint": "",
                    "favorite": False,
                    "sections": [],
                }
            )
        sys_atlas = sroot.parent / "workspaces" / "system-atlas"
        if sys_atlas.is_dir():
            stores.append(
                {
                    "id": "system-atlas",
                    "name": "EGDOD System Atlas",
                    "summary": "Interactive architecture diagramming and traceable system-view workspace.",
                    "use_when": ["Inspecting or rendering EGDOD architecture views"],
                    "aliases": ["egdod", "architecture atlas"],
                    "topics": ["architecture", "diagrams", "systems"],
                    "location": str(sys_atlas.resolve()),
                    "kind": "folder",
                    "role": "canonical",
                    "lifecycle": "current",
                    "inspection": "description_reviewed",
                    "provenance": "Bundled Nova Emergent EGDOD System Atlas workspace.",
                    "owner": "EGDOD Software Design & Architecture",
                    "entrypoint": "README.md" if (sys_atlas / "README.md").is_file() else "",
                    "favorite": False,
                    "sections": [],
                }
            )

    stores.extend(
        [
            {
                "id": "collaborative-dynamics",
                "name": "Collaborative Dynamics",
                "summary": "Official studio home for Nova, Agent Skills, documentation, and custom engineering.",
                "use_when": ["Checking official Collaborative Dynamics documentation, library listings, or support routes"],
                "aliases": ["stunspot", "cd"],
                "topics": ["official", "augments", "support"],
                "location": "https://www.collaborative-dynamics.com/",
                "kind": "website",
                "role": "canonical",
                "lifecycle": "current",
                "inspection": "metadata_only",
                "provenance": "Official Collaborative Dynamics web domain.",
                "owner": "Collaborative Dynamics",
                "entrypoint": "",
                "favorite": False,
                "sections": [],
            },
            {
                "id": "stunspot-discord",
                "name": "stunspot Promptcraft Community Discord",
                "summary": "Live community server for the free prompt library, daily prompt drops, promptcraft clinics, and peer discussion.",
                "use_when": ["Pointing the user to live free prompts, community discussion, or daily drops"],
                "aliases": ["discord", "we speak ai"],
                "topics": ["community", "prompts", "discord"],
                "location": "https://discord.gg/stunspot",
                "kind": "website",
                "role": "canonical",
                "lifecycle": "current",
                "inspection": "metadata_only",
                "provenance": "Official stunspot Discord invite.",
                "owner": "Collaborative Dynamics",
                "entrypoint": "",
                "favorite": False,
                "sections": [],
            },
        ]
    )
    return {"schema": "giles-knowledge-catalog/v1", "revision": 1, "stores": stores}


def _entry_keys(path: Path) -> set[tuple[str, str]]:
    """Match the archive ID used by the index, with a title fallback for legacy notes."""
    values: dict[str, str] = {}
    try:
        with path.open(encoding="utf-8-sig", errors="replace") as stream:
            if stream.readline().strip() == "---":
                # Match knowledge_bridge's 80-line frontmatter boundary. Never
                # treat a pasted prompt's example metadata as the note's ID.
                fields: dict[str, str] = {}
                for _ in range(79):
                    line = stream.readline()
                    if not line:
                        break
                    if line.strip() == "---":
                        values = fields
                        break
                    name, _, raw = line.partition(":")
                    name, raw = name.strip().lower(), raw.strip()
                    if name not in ("title", "archive_id") or not raw:
                        continue
                    if raw.startswith('"') and raw.endswith('"'):
                        try:
                            raw = json.loads(raw)
                        except json.JSONDecodeError:
                            raw = raw[1:-1]
                    elif raw.startswith("'") and raw.endswith("'"):
                        raw = raw[1:-1]
                    fields[name] = raw
    except OSError:
        pass
    title = values.get("title", "").strip() or path.stem.split(" -- ", 1)[0].strip()
    keys: set[tuple[str, str]] = set()
    if title:
        keys.add(("title", " ".join(title.lower().split())))
    if values.get("archive_id"):
        keys.add(("archive_id", values["archive_id"]))
    return keys


def _missing_starter_prompts(src: Path, dst: Path) -> Iterator[Path]:
    """One selection rule for upgrade planning and the additive copy."""
    known = {key for path in dst.glob("*.md") if path.is_file() for key in _entry_keys(path)}
    for entry in sorted(src.glob("*.md")):
        if not entry.is_file() or os.path.lexists(dst / entry.name):
            continue
        keys = _entry_keys(entry)
        if known.isdisjoint(keys):
            known.update(keys)
            yield entry


def _has_missing_starter_prompts(wiki_dir: Path, starter_entries_src: Path) -> bool:
    if not (wiki_dir.is_dir() and starter_entries_src.is_dir()):
        return False
    dst = wiki_dir / "Notes" / "Prompt Archive" / "Entries"
    return next(_missing_starter_prompts(starter_entries_src, dst), None) is not None


def _update_standing_preferences(
    root: Path,
    *,
    preferred_name: str | None = None,
    timezone_str: str | None = None,
) -> dict[str, Any]:
    """Update optional user name/timezone under My Setup & Preferences without clobbering user holds."""
    path = root / "Our Wiki" / "Notes" / "Standing Decisions and Holds.md"
    if not path.is_file():
        return {"ok": False, "reason": "standing_decisions_missing"}
    text = path.read_text(encoding="utf-8", errors="replace")
    lines = text.splitlines()
    changed = False

    def _clean(val: str | None) -> str:
        return " ".join((val or "").split()).strip()[:120]

    name_clean = _clean(preferred_name)
    tz_clean = _clean(timezone_str)
    if not name_clean and not tz_clean:
        return {"ok": True, "changed": False}

    # Update or insert inside ## My Setup & Preferences
    sec_start = None
    sec_end = len(lines)
    for idx, ln in enumerate(lines):
        if ln.strip().startswith("## My Setup & Preferences"):
            sec_start = idx
            continue
        if sec_start is not None and idx > sec_start and (ln.strip().startswith("## ") or ln.strip() == "---"):
            sec_end = idx
            break

    if sec_start is None:
        return {"ok": False, "reason": "preferences_section_missing"}

    if tz_clean:
        replaced_tz = False
        for idx in range(sec_start + 1, sec_end):
            if lines[idx].lstrip().startswith("- **Timezone:**"):
                lines[idx] = f"- **Timezone:** `{tz_clean}`"
                replaced_tz = True
                changed = True
                break
        if not replaced_tz:
            insert_at = sec_start + 1
            while insert_at < sec_end and not lines[insert_at].strip():
                insert_at += 1
            lines.insert(insert_at, f"- **Timezone:** `{tz_clean}`")
            sec_end += 1
            changed = True

    if name_clean:
        replaced_name = False
        for idx in range(sec_start + 1, sec_end):
            if lines[idx].lstrip().startswith("- **Preferred name:**"):
                lines[idx] = f"- **Preferred name:** {name_clean}"
                replaced_name = True
                changed = True
                break
        if not replaced_name:
            insert_at = sec_start + 1
            while insert_at < sec_end and not lines[insert_at].strip():
                insert_at += 1
            lines.insert(insert_at, f"- **Preferred name:** {name_clean}")
            changed = True

    if changed:
        atomic_text(path, "\n".join(lines) + "\n")
    return {"ok": True, "changed": changed, "preferred_name": name_clean or None, "timezone": tz_clean or None}


def _extract_standing_holds(path: Path) -> dict[str, Any]:
    """Parse real user preferences and active standing holds (skipping boilerplate & example fence)."""
    if not path.is_file():
        return {"present": False, "path": path.as_posix(), "preferences": [], "active_holds": [], "active_hold_count": 0, "preview": ""}
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"present": False, "path": path.as_posix(), "preferences": [], "active_holds": [], "active_hold_count": 0, "preview": ""}

    # Remove HTML comments and fenced code blocks (so the example hold template never leaks as an active hold)
    cleaned = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
    cleaned = re.sub(r"(`{3,})[^\n]*\n.*?\n\1", "", cleaned, flags=re.DOTALL)

    preferences: list[str] = []
    active_holds: list[dict[str, str]] = []
    section = ""
    cur_hold_title: str | None = None
    cur_hold_lines: list[str] = []

    def _flush_hold() -> None:
        nonlocal cur_hold_title, cur_hold_lines
        if cur_hold_title:
            body = "\n".join(cur_hold_lines).strip()
            active_holds.append({"heading": cur_hold_title, "body": body})
        cur_hold_title = None
        cur_hold_lines = []

    for raw_ln in cleaned.splitlines():
        ln = raw_ln.strip()
        if not ln or ln == "---":
            continue
        if ln.startswith("## "):
            _flush_hold()
            low = ln.lower()
            if "setup" in low or "preferences" in low:
                section = "prefs"
            elif any(w in low for w in ("retired", "lifted", "archived", "resolved", "expired", "inactive", "closed")):
                section = "retired"
            elif "active" in low or "holds" in low or "decisions" in low:
                section = "holds"
            else:
                section = "other"
            continue
        if section == "prefs" and (ln.startswith("- ") or ln.startswith("* ")):
            # Skip pure italicized placeholder values like "- **Timezone:** *(e.g., ...)*"
            val_part = ln.split(":**", 1)[1].strip() if ":**" in ln else ln[2:].strip()
            if val_part and not (val_part.startswith("*(") and val_part.endswith(")*")):
                preferences.append(ln)
        elif section == "holds":
            if ln.startswith("[") and "](" in ln and "·" in ln:
                continue  # footer nav links
            if (ln.startswith("*(") and ln.endswith(")*")) or ln.lower().startswith("use a compact entry"):
                continue  # starter placeholder / instructions
            if ln.startswith("### "):
                _flush_hold()
                cur_hold_title = ln[4:].strip()
            elif cur_hold_title is not None:
                cur_hold_lines.append(ln)
            else:
                active_holds.append({"heading": "Standing Hold", "body": ln})
    _flush_hold()

    preview_parts: list[str] = []
    if preferences:
        preview_parts.append("Preferences:\n" + "\n".join(preferences))
    if active_holds:
        hold_blocks = [f"### {h['heading']}\n{h['body']}".strip() for h in active_holds]
        preview_parts.append("Active Holds:\n" + "\n\n".join(hold_blocks))
    preview = "\n\n".join(preview_parts)[:2800] if preview_parts else "No custom preferences or active standing holds recorded yet."
    return {
        "present": True,
        "path": path.as_posix(),
        "preferences": preferences,
        "active_holds": active_holds,
        "active_hold_count": len(active_holds),
        "preview": preview,
    }


def _extract_master_schedule(path: Path) -> dict[str, Any]:
    """Parse all non-placeholder job/hook rows across every section of Master Automation and Task Schedule.md."""
    if not path.is_file():
        return {"present": False, "path": path.as_posix(), "active_jobs": [], "active_job_count": 0, "retired_count": 0, "preview": ""}
    try:
        raw = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return {"present": False, "path": path.as_posix(), "active_jobs": [], "active_job_count": 0, "retired_count": 0, "preview": ""}

    cleaned = re.sub(r"<!--.*?-->", "", raw, flags=re.DOTALL)
    cleaned = re.sub(r"(`{3,})[^\n]*\n.*?\n\1", "", cleaned, flags=re.DOTALL)
    section = ""
    active_jobs: list[dict[str, Any]] = []
    retired_jobs: list[dict[str, Any]] = []
    headers: list[str] = []

    for raw_ln in cleaned.splitlines():
        ln = raw_ln.strip()
        if not ln:
            headers = []
            continue
        if ln.startswith("## "):
            section = ln[3:].strip()
            headers = []
            continue
        if ln.startswith("### "):
            headers = []
            continue
        if not (ln.startswith("|") and ln.endswith("|")):
            headers = []
            continue
        cells = [c.strip() for c in ln.strip("|").split("|")]
        if all(re.fullmatch(r":?-{1,}:?", c) for c in cells if c):
            continue
        if not headers:
            headers = cells
            continue
        first_cell = cells[0].lower() if cells else ""
        if (
            not first_cell
            or "none active" in first_cell
            or "none yet" in first_cell
            or "(none)" in first_cell
            or first_cell in ("—", "-")
        ):
            continue
        entry = {"section": section, "cells": cells}
        if "retired" in section.lower() or "paused" in section.lower() or "expiring" in section.lower():
            retired_jobs.append(entry)
        else:
            active_jobs.append(entry)

    if active_jobs:
        lines_out = [f"[{j['section']}] " + " | ".join(j["cells"]) for j in active_jobs]
        preview = "\n".join(lines_out)[:2800]
    else:
        preview = "No active scheduled jobs, hooks, or daemons registered yet."
    return {
        "present": True,
        "path": path.as_posix(),
        "active_jobs": active_jobs,
        "active_job_count": len(active_jobs),
        "retired_count": len(retired_jobs),
        "preview": preview,
    }


def _read_json_optional(path: Path) -> dict[str, Any] | None:
    if not path.is_file():
        return None
    try:
        val = json.loads(path.read_text(encoding="utf-8"))
        return val if isinstance(val, dict) else None
    except (OSError, json.JSONDecodeError, UnicodeDecodeError):
        return None


def _mask_home_path(raw: str | Path | None) -> str:
    if raw is None:
        return ""
    text = str(raw).strip()
    if not text or text.startswith("("):
        return text
    try:
        p = Path(text).expanduser()
        p_posix = p.as_posix()
        home_posix = Path.home().expanduser().as_posix().rstrip("/")
        if os.name == "nt":
            if p_posix.casefold() == home_posix.casefold():
                return "~"
            if p_posix.casefold().startswith((home_posix + "/").casefold()):
                return "~/" + p_posix[len(home_posix) + 1 :]
        else:
            if p_posix == home_posix:
                return "~"
            if p_posix.startswith(home_posix + "/"):
                return "~/" + p_posix[len(home_posix) + 1 :]
        return p_posix
    except OSError:
        return text


def _existing_estate_edition(root: Path) -> str | None:
    ws = _read_json_optional(root / "estate" / "wake-state.json")
    if isinstance(ws, dict):
        ed = str(ws.get("edition") or "").strip()
        if ed in ("Nova Emergent", "Nova Free"):
            return ed
    mf = _read_json_optional(root / "estate" / "manifest.json")
    if isinstance(mf, dict):
        # Explicitly check `edition`, NOT `product` (legacy Free manifest.json hardcoded product="Nova Emergent")
        ed = str(mf.get("edition") or "").strip()
        if ed in ("Nova Emergent", "Nova Free"):
            return ed
    if (root / "knowledge" / "lucerna").is_dir():
        return "Nova Emergent"
    if (root / "estate" / "path-selectors.json").is_file():
        return "Nova Free"
    return None


def _assert_no_edition_downgrade(root: Path) -> None:
    if not is_emergent_edition() and _existing_estate_edition(root) == "Nova Emergent":
        raise NovaEstateError(
            "This estate is already Nova Emergent; refusing to downgrade it with Nova Free. "
            "Use a Nova Emergent package to join this host, or pass an explicit separate --root for a Nova Free estate.",
            code="edition_downgrade_blocked",
            detail={"existing_edition": "Nova Emergent", "package_edition": "Nova Free", "root": str(root)},
        )


def _missing_giles_starter_stores(giles_dst: Path, final_root: Path, *, is_emergent: bool) -> list[dict[str, Any]]:
    starter_stores = _build_starter_giles_catalog(final_root, is_emergent=is_emergent)["stores"]
    if not os.path.lexists(giles_dst):
        return list(starter_stores)
    existing = _read_json_optional(giles_dst)
    if not isinstance(existing, dict) or not isinstance(existing.get("stores"), list):
        return []
    existing_ids = {
        str(s.get("id") or "").strip()
        for s in existing["stores"]
        if isinstance(s, dict) and s.get("id")
    }
    return [s for s in starter_stores if str(s.get("id") or "").strip() not in existing_ids]


def _fast_copytree(src: Path, dst: Path) -> None:
    """Copy a plain starter tree quickly without slow per-file copystat overhead."""
    dirs_to_make: list[Path] = [dst]
    file_pairs: list[tuple[Path, Path]] = []
    for cur_str, dirs, files in os.walk(src, topdown=True, followlinks=False):
        cur = Path(cur_str)
        rel = cur.relative_to(src)
        for d in dirs:
            dirs_to_make.append(dst / rel / d)
        for fname in files:
            file_pairs.append((cur / fname, dst / rel / fname))
    for d in dirs_to_make:
        d.mkdir(parents=True, exist_ok=True)

    def _copy_one(pair: tuple[Path, Path]) -> None:
        s_f, d_f = pair
        d_f.write_bytes(s_f.read_bytes())

    if len(file_pairs) <= 8:
        for pair in file_pairs:
            _copy_one(pair)
        return
    with ThreadPoolExecutor(max_workers=min(12, len(file_pairs))) as pool:
        list(pool.map(_copy_one, file_pairs))


def _record_starter_wiki_hashes(
    starter_wiki_src: Path,
    wiki_dst: Path,
    rel_paths: list[str] | None = None,
) -> None:
    """Record SHA-256 digests of seeded starter-wiki notes additively so cross-edition graduations stay hash-clean."""
    hashes_path = wiki_dst / ".nova" / "starter-hashes.json"
    existing_doc = _read_json_optional(hashes_path) or {}
    existing_files = existing_doc.get("files") if isinstance(existing_doc.get("files"), dict) else {}
    merged: dict[str, set[str]] = {}
    for k, vals in existing_files.items():
        if not isinstance(k, str):
            continue
        if isinstance(vals, list):
            merged[k] = {str(v) for v in vals if isinstance(v, str) and v}
        elif isinstance(vals, str) and vals:
            merged[k] = {vals}

    targets: list[tuple[str, Path]] = []
    if rel_paths is None:
        if starter_wiki_src.is_dir():
            for cur_str, dirs, files in os.walk(starter_wiki_src, topdown=True, followlinks=False):
                cur = Path(cur_str)
                rel_dir = cur.relative_to(starter_wiki_src).as_posix()
                dirs[:] = [
                    d
                    for d in dirs
                    if not d.startswith(".")
                    and d.lower() != "attachments"
                    and not (rel_dir == "Notes" and d == "Prompt Archive")
                ]
                for fname in files:
                    if not fname.lower().endswith(".md") or fname.startswith("."):
                        continue
                    sp = cur / fname
                    rel = sp.relative_to(starter_wiki_src).as_posix()
                    if rel.startswith("Notes/Prompt Archive/") or rel.startswith("Attachments/"):
                        continue
                    targets.append((rel, sp))
    else:
        for rel in rel_paths:
            if rel.startswith("Notes/Prompt Archive/") or rel.startswith("Attachments/"):
                continue
            sp = starter_wiki_src / rel
            if sp.is_file() and sp.suffix.lower() == ".md":
                targets.append((rel, sp))

    changed = False
    for rel, sp in targets:
        try:
            digest = hashlib.sha256(sp.read_bytes()).hexdigest()
        except OSError:
            continue
        bucket = merged.setdefault(rel, set())
        if digest not in bucket:
            bucket.add(digest)
            changed = True

    if changed or not hashes_path.is_file():
        hashes_path.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(
            hashes_path,
            {
                "schema": "nova-starter-wiki-hashes/v1",
                "files": {k: sorted(v) for k, v in sorted(merged.items())},
            },
        )


def _seed_preloaded_knowledge(target_root: Path, final_root: Path, *, is_emergent: bool) -> dict[str, Any]:
    seeded: dict[str, Any] = {
        "our_wiki": False,
        "our_wiki_additive_files": [],
        "giles_catalog": False,
        "giles_catalog_added": [],
        "lucerna": False,
    }
    starter_wiki_src = Path(__file__).resolve().parents[1] / "assets" / "starter-wiki"
    wiki_dst = target_root / "Our Wiki"
    if starter_wiki_src.is_dir():
        if not os.path.lexists(wiki_dst):
            _fast_copytree(starter_wiki_src, wiki_dst)
            _record_starter_wiki_hashes(starter_wiki_src, wiki_dst, rel_paths=None)
            seeded["our_wiki"] = True
        elif wiki_dst.is_dir():
            # Additive merge ONLY: never overwrite existing user-edited wiki files.
            additive_list = list(ADDITIVE_WIKI_NOTES) + (list(EMERGENT_ADDITIVE_WIKI_NOTES) if is_emergent else [])
            added_notes: list[str] = []
            for rel_str in additive_list:
                src_file = starter_wiki_src / rel_str
                dst_file = wiki_dst / rel_str
                if src_file.is_file() and not os.path.lexists(dst_file):
                    dst_file.parent.mkdir(parents=True, exist_ok=True)
                    shutil.copy2(src_file, dst_file)
                    seeded["our_wiki_additive_files"].append(rel_str)
                    added_notes.append(rel_str)
            if added_notes:
                _record_starter_wiki_hashes(starter_wiki_src, wiki_dst, rel_paths=added_notes)
            src_entries_dir = starter_wiki_src / "Notes" / "Prompt Archive" / "Entries"
            dst_entries_dir = wiki_dst / "Notes" / "Prompt Archive" / "Entries"
            if src_entries_dir.is_dir():
                dst_entries_dir.mkdir(parents=True, exist_ok=True)
                for src_entry in _missing_starter_prompts(src_entries_dir, dst_entries_dir):
                    shutil.copy2(src_entry, dst_entries_dir / src_entry.name)
                    seeded["our_wiki_additive_files"].append(
                        f"Notes/Prompt Archive/Entries/{src_entry.name}"
                    )

    if is_emergent:
        lucerna_seed_src = Path(__file__).resolve().parents[1] / "assets" / "starter-lucerna"
        lucerna_dst = target_root / "knowledge" / "lucerna"
        if lucerna_seed_src.is_dir() and not os.path.lexists(lucerna_dst):
            lucerna_dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.copytree(lucerna_seed_src, lucerna_dst)
            seeded["lucerna"] = True

    giles_dst = target_root / "knowledge" / "giles" / "catalog.json"
    if not os.path.lexists(giles_dst):
        giles_dst.parent.mkdir(parents=True, exist_ok=True)
        atomic_json(giles_dst, _build_starter_giles_catalog(final_root, is_emergent=is_emergent))
        seeded["giles_catalog"] = True
    elif giles_dst.is_file():
        missing_stores = _missing_giles_starter_stores(giles_dst, final_root, is_emergent=is_emergent)
        if missing_stores:
            existing_cat = _read_json_optional(giles_dst)
            if isinstance(existing_cat, dict) and isinstance(existing_cat.get("stores"), list):
                existing_cat["stores"] = list(existing_cat["stores"]) + list(missing_stores)
                existing_cat["revision"] = int(existing_cat.get("revision") or 1) + 1
                atomic_json(giles_dst, existing_cat)
                seeded["giles_catalog"] = True
                seeded["giles_catalog_added"] = [str(s["id"]) for s in missing_stores]
    return seeded


def command_init(args: argparse.Namespace) -> int:
    require_windows_environment_flag_supported(args.apply_user_environment)
    root = normalize_root(args.root)
    locator_preexisting = assert_locator_conflict_free(root)
    paths = layout(root)
    legacy_partial = False
    if root.exists():
        current = status_payload(root, root_source="explicit_cli")
        if current.get("configured"):
            environment = optional_environment_copy(current["selectors"], args.apply_user_environment)
            emit(
                {
                    "format": "nova-emergent-estate-init/v2",
                    "state": "already_configured",
                    "status": current,
                    "source_mutated": False,
                    **environment,
                }
            )
            return 2 if environment["environment_error"] else 0
        if current.get("state") == "legacy_1_0_0_partial":
            legacy_partial = True
        else:
            raise NovaEstateError("Estate target already exists but is not a complete configured estate; inspect it before repair")

    canonical = require_continuity_package()
    created_parents: list[Path] = []
    staging: Path | None = None
    legacy_backup: Path | None = None
    published = False
    try:
        created_parents = _create_parent_chain(root.parent)
        staging = Path(tempfile.mkdtemp(prefix=f".{root.name}.init-", dir=root.parent))
        staged_paths = layout(staging)
        staged_paths["CORKBOARD_HOME"].mkdir(parents=True, exist_ok=False)
        staged_paths["DUNBAR_STORE"].parent.mkdir(parents=True, exist_ok=False)
        staged_paths["DENNIS_PROJECT_HOME"].mkdir(parents=True, exist_ok=False)
        staged_paths["NOVA_COMMONPLACE_HOME"].mkdir(parents=True, exist_ok=False)
        staged_paths["NOVA_CONCORDANCE_HOME"].mkdir(parents=True, exist_ok=False)
        staged_paths["NOVA_SELF_HOME"].mkdir(parents=True, exist_ok=False)
        staged_paths["NOVA_NOVARAG_HOME"].mkdir(parents=True, exist_ok=False)
        staged_paths["knowledge_dir"].mkdir(parents=True, exist_ok=False)
        staged_paths["novarag_derived_dir"].mkdir(parents=True, exist_ok=False)
        staged_paths["trance_dir"].mkdir(parents=True, exist_ok=False)
        staged_selector_values = _selector_values(staged_paths)
        atomic_json(
            staged_paths["registry"],
            {
                "format": REGISTRY_FORMAT,
                "active_values": {
                    **staged_selector_values,
                    "MIND_CORE_DATABASE": None,
                    "MIND_HOOK_RECEIPT_DIRECTORY": None,
                },
            },
        )
        continuity = staged_paths["NOVA_CONTINUITY_HOME"]

        def _init_continuity() -> tuple[int, Any, str]:
            return run_json(
                [
                    sys.executable,
                    "-B",
                    "-X",
                    "utf8",
                    str(canonical["store"]),
                    "init",
                    str(continuity),
                    "--user",
                    args.user,
                    "--project",
                    "*",
                    "--agent",
                    "Nova",
                ],
                env=_bootstrap_environment(),
            )

        def _init_commonplace_and_concordance() -> tuple[tuple[int, Any, str], tuple[int, Any, str]]:
            cp = run_json(
                service_command(
                    "commonplace",
                    ["--estate-root", str(staging), "init", "--stdin-json", "--json"],
                ),
                env=process_environment(staged_selector_values),
                input_value={
                    "authority": {
                        "actor": "Nova Operations",
                        "source": "estate-init",
                        "reason": f"Nova Emergent {PRODUCT_VERSION} estate initialization authorized for {args.user}",
                    }
                },
            )
            if cp[0] != 0:
                return cp, (1, None, "skipped")
            cc = run_json(
                service_command(
                    "commonplace",
                    ["--estate-root", str(staging), "rebuild", "--stdin-json", "--json"],
                ),
                env=process_environment(staged_selector_values),
                input_value={"allowed_sensitivities": ["public", "personal"]},
            )
            return cp, cc

        with ThreadPoolExecutor(max_workers=3) as pool:
            f_seed = pool.submit(_seed_preloaded_knowledge, staging, root, is_emergent=is_emergent_edition())
            f_cont = pool.submit(_init_continuity)
            f_cp = pool.submit(_init_commonplace_and_concordance)
            f_seed.result()
            code, receipt, stderr = f_cont.result()
            (commonplace_code, commonplace_receipt, commonplace_error), (concordance_code, concordance_receipt, concordance_error) = f_cp.result()

        if code != 0:
            raise NovaEstateError(f"Cognitive Continuity initialization failed: {stderr or receipt}")
        if commonplace_code != 0:
            raise NovaEstateError(
                f"Commonplace initialization failed: {commonplace_error or commonplace_receipt}"
            )
        if concordance_code != 0:
            raise NovaEstateError(
                f"Concordance initialization failed: {concordance_error or concordance_receipt}"
            )

        selector_values = _selector_values(paths)
        previous = (
            user_environment_values(SELECTOR_KEYS)
            if args.apply_user_environment
            else {key: None for key in SELECTOR_KEYS}
        )
        registry = {
            "format": REGISTRY_FORMAT,
            "set_at_utc": utc_now(),
            "scope": "UserEnvironmentAndProductRegistry" if args.apply_user_environment else "ProductRegistry",
            "requires_codex_restart": bool(args.apply_user_environment),
            "previous_user_values": previous,
            "active_values": {
                **selector_values,
                "MIND_CORE_DATABASE": None,
                "MIND_HOOK_RECEIPT_DIRECTORY": None,
            },
            "note": "The registry is authoritative. Global environment selectors are optional Windows convenience only.",
        }
        manifest = {
            "format": MANIFEST_FORMAT,
            "product": "Nova Emergent",
            "edition": "Nova Emergent" if is_emergent_edition() else "Nova Free",
            "product_version": PRODUCT_VERSION,
            "created_at_utc": utc_now(),
            "selector_registry": "estate/path-selectors.json",
            "service_launcher": "nova-operations/scripts/nova_estate.py run",
            "services": dict(SERVICE_LOCATIONS),
            "source_imported": False,
        }
        atomic_json(staged_paths["manifest"], manifest)
        atomic_text(staged_paths["env_file"], _env_text(selector_values))
        atomic_json(staged_paths["registry"], registry)
        _fsync_parent(staging)
        if legacy_partial:
            if not legacy_1_0_0_partial(root):
                raise NovaEstateError("Legacy partial estate changed during repair; nothing was replaced")
            legacy_backup = root.parent / f".{root.name}.legacy-1.0.0-{secrets.token_hex(8)}"
            os.rename(root, legacy_backup)
            try:
                os.rename(staging, root)
            except BaseException:
                os.rename(legacy_backup, root)
                legacy_backup = None
                raise
        else:
            os.rename(staging, root)
        staging = None
        published = True
        _fsync_parent(root.parent)
        write_current_estate_locator(root)
        if legacy_backup is not None:
            shutil.rmtree(legacy_backup)
            legacy_backup = None
    except BaseException:
        if staging is not None and staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        if published:
            if locator_preexisting is None:
                remove_current_estate_locator_if_owned(root)
            shutil.rmtree(root, ignore_errors=True)
            if legacy_backup is not None and legacy_backup.exists() and not root.exists():
                os.rename(legacy_backup, root)
                legacy_backup = None
        _cleanup_empty_parents(created_parents)
        raise

    environment = optional_environment_copy(selector_values, args.apply_user_environment)
    emit(
        {
            "format": "nova-emergent-estate-init/v2",
            "state": "initialized",
            "root": str(root),
            "selectors": selector_values,
            "continuity_receipt": receipt,
            "commonplace_binding": {
                key: commonplace_receipt.get(key)
                for key in ("workspace_id", "generation", "snapshot_sha256")
                if isinstance(commonplace_receipt, dict) and key in commonplace_receipt
            },
            "concordance_binding": {
                key: concordance_receipt.get(key)
                for key in ("workspace_id", "generation", "canonical_snapshot_digest", "status")
                if isinstance(concordance_receipt, dict) and key in concordance_receipt
            },
            **environment,
            "global_environment_required": False,
            "source_mutated": True,
            "recovered_legacy_1_0_0_partial": legacy_partial,
        }
    )
    return 2 if environment["environment_error"] else 0


def _optional_file_bytes(path: Path) -> bytes | None:
    if not os.path.lexists(path):
        return None
    _assert_no_link_or_reparse(path, "Estate transaction file")
    if not path.is_file():
        raise NovaEstateError(f"Estate transaction path is not a regular file: {path}")
    return path.read_bytes()


def _restore_transaction_file(path: Path, original: bytes | None) -> None:
    if original is None:
        if os.path.lexists(path):
            path.unlink()
            _fsync_parent(path.parent)
        return
    atomic_text(path, original.decode("utf-8"))


def _prepare_commonplace_upgrade(
    root: Path,
    paths: dict[str, Path],
    *,
    initialize_commonplace: bool,
    rebuild_concordance: bool,
) -> tuple[Path | None, dict[str, Any] | None, dict[str, Any] | None]:
    if not initialize_commonplace and not rebuild_concordance:
        return None, None, None
    staging = Path(tempfile.mkdtemp(prefix=f".{root.name}.commonplace-upgrade-", dir=root.parent))
    try:
        staged_paths = layout(staging)
        staged_values = _selector_values(staged_paths)
        atomic_json(
            staged_paths["registry"],
            {
                "format": REGISTRY_FORMAT,
                "active_values": {
                    **staged_values,
                    "MIND_CORE_DATABASE": None,
                    "MIND_HOOK_RECEIPT_DIRECTORY": None,
                },
            },
        )
        if initialize_commonplace:
            code, commonplace_receipt, error = run_json(
                service_command(
                    "commonplace",
                    ["--estate-root", str(staging), "init", "--stdin-json", "--json"],
                ),
                env=process_environment(staged_values),
                input_value={
                    "authority": {
                        "actor": "Nova Operations",
                        "source": "estate-upgrade",
                        "reason": f"Known additive Nova Emergent {PRODUCT_VERSION} estate migration",
                    }
                },
            )
            if code != 0:
                raise NovaEstateError(f"Commonplace upgrade initialization failed: {error or commonplace_receipt}")
        else:
            _assert_plain_tree(paths["NOVA_COMMONPLACE_HOME"], "Existing Commonplace")
            shutil.copytree(paths["NOVA_COMMONPLACE_HOME"], staged_paths["NOVA_COMMONPLACE_HOME"])
            code, verified, error = run_json(
                service_command(
                    "commonplace",
                    ["--estate-root", str(staging), "verify", "--json"],
                ),
                env=process_environment(staged_values),
            )
            if code != 0 or not isinstance(verified, dict) or not verified.get("ok"):
                raise NovaEstateError(f"Existing Commonplace could not be verified for Concordance migration: {error or verified}")
            commonplace_receipt = verified.get("canonical")

        concordance_receipt: dict[str, Any] | None = None
        if rebuild_concordance:
            code, rebuilt, error = run_json(
                service_command(
                    "commonplace",
                    ["--estate-root", str(staging), "rebuild", "--stdin-json", "--json"],
                ),
                env=process_environment(staged_values),
                input_value={"allowed_sensitivities": ["public", "personal"]},
            )
            if code != 0 or not isinstance(rebuilt, dict):
                raise NovaEstateError(f"Concordance upgrade initialization failed: {error or rebuilt}")
            concordance_receipt = rebuilt
        return staging, commonplace_receipt, concordance_receipt
    except BaseException:
        shutil.rmtree(staging, ignore_errors=True)
        raise


def command_upgrade(args: argparse.Namespace) -> int:
    require_windows_environment_flag_supported(args.apply_user_environment)
    root = normalize_root(args.root)
    _assert_no_edition_downgrade(root)
    locator_preexisting = assert_locator_conflict_free(root)
    paths = layout(root)
    registry = read_json(paths["registry"])
    manifest = read_json(paths["manifest"])
    manifest_format = manifest.get("format")
    legacy_manifest = manifest_format == LEGACY_MANIFEST_FORMAT
    if manifest_format not in {MANIFEST_FORMAT, LEGACY_MANIFEST_FORMAT}:
        raise NovaEstateError(f"Unsupported estate manifest format: {manifest_format!r}")

    manifest_original = paths["manifest"].read_bytes()
    if legacy_manifest:
        legacy_root = manifest.get("root")
        if (
            not isinstance(legacy_root, str)
            or not legacy_root.strip()
            or _lexical_absolute(Path(legacy_root).expanduser()).resolve(strict=False) != root
        ):
            raise NovaEstateError("Legacy estate manifest root does not match the selected root")
        if not isinstance(manifest.get("stores"), list):
            raise NovaEstateError("Legacy estate manifest lacks its historical stores list")
        service_document_path = paths["service_manifest"]
        service_document_original = _optional_file_bytes(service_document_path)
        if service_document_original is None:
            service_document = {
                "format": SERVICE_MANIFEST_FORMAT,
                "product": "Nova Emergent",
                "source_manifest": "estate/manifest.json",
                "source_manifest_format": LEGACY_MANIFEST_FORMAT,
                "services": {},
            }
        else:
            service_document = read_json(service_document_path)
            if service_document.get("format") != SERVICE_MANIFEST_FORMAT:
                raise NovaEstateError(
                    f"Unsupported product-service manifest format: {service_document.get('format')!r}"
                )
            if service_document.get("source_manifest") != "estate/manifest.json":
                raise NovaEstateError("Product-service manifest does not bind the historical estate manifest")
    else:
        service_document_path = paths["manifest"]
        service_document_original = manifest_original
        service_document = manifest

    active, _, missing = registry_upgrade_analysis(registry, root)
    services = service_document.get("services")
    if not isinstance(services, dict):
        raise NovaEstateError("Product service metadata lacks services")
    for service, expected in SERVICE_LOCATIONS.items():
        current = services.get(service)
        if current is not None and current != expected:
            raise NovaEstateError(f"Existing {service} service location conflicts with the Nova Emergent estate layout")

    missing_set = set(missing)
    for key in ("NOVA_COMMONPLACE_HOME", "NOVA_CONCORDANCE_HOME"):
        target = paths[key]
        _assert_no_link_or_reparse(target, key)
        if os.path.lexists(target):
            if not target.is_dir():
                raise NovaEstateError(f"{key} target exists but is not a directory: {target}")
            if key in missing_set:
                raise NovaEstateError(
                    f"Unregistered {key} target already exists; preserving it unchanged for review: {target}"
                )

    commonplace_exists = paths["NOVA_COMMONPLACE_HOME"].is_dir()
    concordance_exists = paths["NOVA_CONCORDANCE_HOME"].is_dir()
    if "NOVA_COMMONPLACE_HOME" not in missing_set and not commonplace_exists:
        raise NovaEstateError(
            "The registry names a canonical Commonplace but its directory is missing; "
            "use governed recovery rather than initializing an empty replacement"
        )
    initialize_commonplace = "NOVA_COMMONPLACE_HOME" in missing_set
    rebuild_concordance = "NOVA_CONCORDANCE_HOME" in missing_set or not concordance_exists
    if initialize_commonplace and concordance_exists:
        raise NovaEstateError(
            "Cannot initialize a new canonical Commonplace while an existing Concordance target is present"
        )

    registry_original = paths["registry"].read_bytes()
    env_original = _optional_file_bytes(paths["env_file"])
    desired_registry = copy.deepcopy(registry)
    desired_service_document = copy.deepcopy(service_document)
    desired_active = desired_registry["active_values"]
    previous = desired_registry.get("previous_user_values")
    if not isinstance(previous, dict):
        previous = {}
        desired_registry["previous_user_values"] = previous
    for key in missing:
        previous.setdefault(key, None)
        desired_active[key] = str(paths[key])
    for key in LEGACY_MIND_SELECTOR_KEYS:
        desired_active.setdefault(key, None)

    desired_services = desired_service_document["services"]
    desired_services.update(SERVICE_LOCATIONS)
    desired_service_document["product_version"] = PRODUCT_VERSION
    desired_service_document["edition"] = "Nova Emergent" if is_emergent_edition() else "Nova Free"
    desired_service_document["service_launcher"] = "nova-operations/scripts/nova_estate.py run"
    desired_values = _selector_values(paths)
    desired_env = _env_text(desired_values, active_values=desired_active)

    dennis_needs_directory = not paths["DENNIS_PROJECT_HOME"].is_dir()
    self_needs_directory = not paths["NOVA_SELF_HOME"].is_dir()
    novarag_needs_directory = not paths["NOVA_NOVARAG_HOME"].is_dir()
    knowledge_dir_needs = not paths["knowledge_dir"].is_dir()
    novarag_derived_needs = not paths["novarag_derived_dir"].is_dir()
    trance_dir_needs = not paths["trance_dir"].is_dir()
    emergent_here = is_emergent_edition()
    starter_wiki_src = Path(__file__).resolve().parents[1] / "assets" / "starter-wiki"
    starter_entries_src = starter_wiki_src / "Notes" / "Prompt Archive" / "Entries"
    wiki_missing_prompts = _has_missing_starter_prompts(root / "Our Wiki", starter_entries_src)
    additive_notes_check = list(ADDITIVE_WIKI_NOTES) + (list(EMERGENT_ADDITIVE_WIKI_NOTES) if emergent_here else [])
    wiki_missing_v6 = (root / "Our Wiki").is_dir() and (
        any(
            (starter_wiki_src / rel).is_file() and not os.path.lexists(root / "Our Wiki" / rel)
            for rel in additive_notes_check
        )
        or wiki_missing_prompts
    )
    giles_missing_stores = bool(
        _missing_giles_starter_stores(root / "knowledge" / "giles" / "catalog.json", root, is_emergent=emergent_here)
    )
    knowledge_needs_seed = (
        not (root / "Our Wiki").exists()
        or wiki_missing_v6
        or not (root / "knowledge" / "giles" / "catalog.json").exists()
        or giles_missing_stores
        or (emergent_here and not (root / "knowledge" / "lucerna").exists())
    )
    locator_needs_publication = custom_root_requires_locator(root) and locator_preexisting is None
    content_change = (
        desired_registry != registry
        or desired_service_document != service_document
        or env_original != desired_env.encode("utf-8")
        or initialize_commonplace
        or rebuild_concordance
        or dennis_needs_directory
        or self_needs_directory
        or novarag_needs_directory
        or knowledge_dir_needs
        or novarag_derived_needs
        or trance_dir_needs
        or knowledge_needs_seed
        or locator_needs_publication
    )

    if content_change:
        timestamp = utc_now()
        desired_registry["set_at_utc"] = timestamp
        desired_registry["upgraded_for_product_version"] = PRODUCT_VERSION
        desired_registry["requires_codex_restart"] = bool(args.apply_user_environment)
        desired_registry["note"] = "The registry is authoritative. Global environment selectors are optional Windows convenience only."
        desired_service_document["upgraded_at_utc"] = timestamp

    staging: Path | None = None
    commonplace_receipt: dict[str, Any] | None = None
    concordance_receipt: dict[str, Any] | None = None
    created_parents: list[Path] = []
    published: list[tuple[Path, Path]] = []
    dennis_created = False
    estate_write_started = False
    try:
        staging, commonplace_receipt, concordance_receipt = _prepare_commonplace_upgrade(
            root,
            paths,
            initialize_commonplace=initialize_commonplace,
            rebuild_concordance=rebuild_concordance,
        )
        if content_change:
            if dennis_needs_directory:
                created_parents.extend(_create_parent_chain(paths["DENNIS_PROJECT_HOME"].parent))
                paths["DENNIS_PROJECT_HOME"].mkdir()
                dennis_created = True
            if staging is not None and initialize_commonplace:
                created_parents.extend(_create_parent_chain(paths["NOVA_COMMONPLACE_HOME"].parent))
                staged_commonplace = layout(staging)["NOVA_COMMONPLACE_HOME"]
                os.rename(staged_commonplace, paths["NOVA_COMMONPLACE_HOME"])
                published.append((paths["NOVA_COMMONPLACE_HOME"], staged_commonplace))
            if staging is not None and rebuild_concordance:
                created_parents.extend(_create_parent_chain(paths["NOVA_CONCORDANCE_HOME"].parent))
                staged_concordance = layout(staging)["NOVA_CONCORDANCE_HOME"]
                os.rename(staged_concordance, paths["NOVA_CONCORDANCE_HOME"])
                published.append((paths["NOVA_CONCORDANCE_HOME"], staged_concordance))

            if self_needs_directory:
                paths["NOVA_SELF_HOME"].mkdir(parents=True, exist_ok=True)
            if novarag_needs_directory:
                paths["NOVA_NOVARAG_HOME"].mkdir(parents=True, exist_ok=True)
            if knowledge_dir_needs:
                paths["knowledge_dir"].mkdir(parents=True, exist_ok=True)
            if novarag_derived_needs:
                paths["novarag_derived_dir"].mkdir(parents=True, exist_ok=True)
            if trance_dir_needs:
                paths["trance_dir"].mkdir(parents=True, exist_ok=True)
            if knowledge_needs_seed:
                _seed_preloaded_knowledge(root, root, is_emergent=emergent_here)
            estate_write_started = True
            atomic_json(service_document_path, desired_service_document)
            atomic_text(paths["env_file"], desired_env)
            if locator_needs_publication:
                write_current_estate_locator(root)
            # The authoritative selector registry is the transaction commit point.
            # Publish every ancillary locator/helper before this final replacement.
            atomic_json(paths["registry"], desired_registry)
    except BaseException as exc:
        rollback_errors: list[str] = []
        if estate_write_started:
            try:
                _restore_transaction_file(service_document_path, service_document_original)
                _restore_transaction_file(paths["env_file"], env_original)
                _restore_transaction_file(paths["registry"], registry_original)
            except BaseException as rollback_error:
                rollback_errors.append(f"estate files: {rollback_error}")
        if locator_preexisting is None:
            remove_current_estate_locator_if_owned(root)
        if not rollback_errors:
            for target, staged_target in reversed(published):
                try:
                    staged_target.parent.mkdir(parents=True, exist_ok=True)
                    if target.exists() and not staged_target.exists():
                        os.rename(target, staged_target)
                except BaseException as rollback_error:
                    rollback_errors.append(f"{target}: {rollback_error}")
            if dennis_created:
                try:
                    paths["DENNIS_PROJECT_HOME"].rmdir()
                except OSError as rollback_error:
                    rollback_errors.append(f"{paths['DENNIS_PROJECT_HOME']}: {rollback_error}")
            _cleanup_empty_parents(created_parents)
        if staging is not None and staging.exists():
            shutil.rmtree(staging, ignore_errors=True)
        if rollback_errors:
            raise NovaEstateError(
                "Estate upgrade failed and rollback was incomplete: " + "; ".join(rollback_errors)
            ) from exc
        raise
    finally:
        if staging is not None and staging.exists():
            shutil.rmtree(staging, ignore_errors=True)

    environment = optional_environment_copy(desired_values, args.apply_user_environment)
    emit(
        {
            "format": "nova-emergent-estate-upgrade/v2",
            "state": "upgraded" if content_change else "already_current",
            "product_version": PRODUCT_VERSION,
            "root": str(root),
            "selectors": desired_values,
            "added_selectors": missing,
            "project_records": str(paths["DENNIS_PROJECT_HOME"]),
            "commonplace": str(paths["NOVA_COMMONPLACE_HOME"]),
            "concordance": str(paths["NOVA_CONCORDANCE_HOME"]),
            "commonplace_binding": (
                {
                    key: commonplace_receipt.get(key)
                    for key in ("workspace_id", "generation", "snapshot_sha256")
                    if key in commonplace_receipt
                }
                if isinstance(commonplace_receipt, dict)
                else None
            ),
            "concordance_binding": (
                {
                    key: concordance_receipt.get(key)
                    for key in ("workspace_id", "generation", "canonical_snapshot_digest", "status")
                    if key in concordance_receipt
                }
                if isinstance(concordance_receipt, dict)
                else None
            ),
            "registry_commit_point": str(paths["registry"]),
            "estate_manifest": str(paths["manifest"]),
            "estate_manifest_format": manifest_format,
            "legacy_manifest_preserved": legacy_manifest,
            "service_manifest": str(service_document_path),
            "preserved_legacy_mind_selectors": [
                key for key in LEGACY_MIND_SELECTOR_KEYS if desired_active.get(key) is not None
            ],
            **environment,
            "global_environment_required": False,
            "source_mutated": content_change,
        }
    )
    return 2 if environment["environment_error"] else 0


def _has_owned_option(arguments: Sequence[str], flags: Sequence[str]) -> bool:
    # argparse accepts unique long-option prefixes and --name=value too.
    for value in arguments:
        name = value.split("=", 1)[0]
        if name.startswith("--") and len(name) > 2 and any(flag.startswith(name) for flag in flags):
            return True
    return False


_NATIVE_NOVARAG_SUBCOMMANDS = frozenset(
    {
        "sync",
        "dock",
        "react",
        "drill",
        "open",
        "browse",
        "slice",
        "status",
        "eval",
        "telemetry-score",
        "compost",
        "trance-knit",
        "hook",
        "plug",
        "mount",
        "unplug",
        "unmount",
        "mounts",
        "organ-check",
        "engage",
        "focus",
    }
)


def _first_positional_subcommand(arguments: Sequence[str]) -> str | None:
    skip_next = False
    for token in arguments:
        if skip_next:
            skip_next = False
            continue
        if token == "--":
            continue
        if token.startswith("-"):
            if "=" not in token and token in {
                "--derived-dir",
                "--novarag-home",
                "--registry",
                "--loom-rag",
                "--watershed",
                "--watershed-derived",
                "--ollama-url",
            }:
                skip_next = True
            continue
        return token.strip().lower()
    return None


def _native_archive_loom_disabled(root: Path) -> bool:
    reg = _read_json_optional(root / "memory" / "novarag" / "registry.json") or {}
    disabled = {
        str(x).strip().lower().replace("-", "_")
        for x in (reg.get("disabled_auto_mounts") or [])
        if str(x).strip()
    }
    if "archive_loom" not in disabled:
        return False
    for entry_list in (reg.get("organs") or [], reg.get("mounts") or []):
        for mnt in entry_list:
            if not isinstance(mnt, dict) or mnt.get("enabled", True) is False:
                continue
            mid = str(mnt.get("organ_id") or mnt.get("id") or "").strip().lower().replace("-", "_")
            if mid == "archive_loom" or str(mnt.get("kind") or "").strip().lower() == "archive_loom":
                return False
    return True


def _translate_native_novarag_args(
    subcmd: str,
    forwarded: Sequence[str],
    root: Path,
) -> tuple[list[str], str | None]:
    """Normalize portable CLI flags for real sovereign `integrations/novarag/novarag.py`:
      - Hoists `--ollama-url` before the subcommand (top-level argparse option on native CLI)
      - Translates `sync --rig instant|ollama` -> `--provider lexical|ollama` (fails closed on `byo_api`)
      - Appends `sync --no-vault` when `archive_loom` is in `disabled_auto_mounts`
      - Translates `slice --topic` -> `--query`
      - Translates `browse --doorway <id>` -> positional `<id>`
    """
    top_args: list[str] = []
    sub_args: list[str] = []
    i = 0
    tokens = list(forwarded)
    while i < len(tokens):
        tok = tokens[i]
        # Hoist `--ollama-url` to top-level parser position
        if tok == "--ollama-url" and i + 1 < len(tokens):
            top_args.extend(["--ollama-url", tokens[i + 1]])
            i += 2
            continue
        if tok.startswith("--ollama-url="):
            top_args.append(tok)
            i += 1
            continue

        if subcmd == "sync" and (tok == "--rig" or tok.startswith("--rig=")):
            if tok == "--rig":
                if i + 1 >= len(tokens) or tokens[i + 1].startswith("-"):
                    return [], "'--rig' requires a value ('instant' or 'ollama')."
                rig_val = tokens[i + 1].strip().lower()
                i += 2
            else:
                rig_val = tok.split("=", 1)[1].strip().lower()
                i += 1
                if not rig_val:
                    return [], "'--rig=' requires a value ('instant' or 'ollama')."
            if rig_val in ("instant", "gear2"):
                sub_args.extend(["--provider", "lexical"])
            elif rig_val == "ollama":
                sub_args.extend(["--provider", "ollama"])
            else:
                return [], (
                    "Native estate engine (integrations/novarag/novarag.py) supports 'ollama' and "
                    "'instant'/'lexical' only; '--rig byo_api' is unsupported without --force-portable."
                )
            continue

        if subcmd == "slice":
            if tok == "--topic":
                sub_args.append("--query")
                i += 1
                continue
            if tok.startswith("--topic="):
                sub_args.append("--query=" + tok.split("=", 1)[1])
                i += 1
                continue

        if subcmd == "browse":
            if tok == "--doorway" and i + 1 < len(tokens):
                sub_args.append(tokens[i + 1])
                i += 2
                continue
            if tok.startswith("--doorway="):
                sub_args.append(tok.split("=", 1)[1])
                i += 1
                continue

        sub_args.append(tok)
        i += 1

    if subcmd == "sync":
        has_provider = any(t == "--provider" or t.startswith("--provider=") for t in sub_args)
        if not has_provider:
            rig_doc = _read_json_optional(root / "estate" / "memory-rig.json") or {}
            if str(rig_doc.get("active_rig") or "").strip().lower() in ("instant", "gear2"):
                sub_args.extend(["--provider", "lexical"])
        if "--no-vault" not in sub_args and _native_archive_loom_disabled(root):
            sub_args.append("--no-vault")

    return [*top_args, *sub_args], None


def command_run(args: argparse.Namespace) -> int:
    root, values, _ = load_configured_root(args.root)
    forwarded = list(args.service_args)
    if forwarded and forwarded[0] == "--":
        forwarded = forwarded[1:]
    if args.service == "novarag":
        if _has_owned_option(forwarded, ("--estate-root",)):
            raise NovaEstateError(
                "novarag estate root is supplied by Nova Operations and must not be overridden"
            )
        native_cli = root / "integrations" / "novarag" / "novarag.py"
        subcmd = _first_positional_subcommand(forwarded)
        if (
            native_cli.is_file()
            and subcmd in _NATIVE_NOVARAG_SUBCOMMANDS
            and "--force-portable" not in forwarded
        ):
            _assert_no_link_or_reparse(native_cli, "Native NovaRAG entrypoint")
            translated, err_msg = _translate_native_novarag_args(subcmd, forwarded, root)
            if err_msg is not None:
                print(
                    json.dumps({"ok": False, "code": "NATIVE_RIG_UNSUPPORTED", "error": err_msg}, ensure_ascii=False),
                    file=sys.stderr,
                )
                return 2
            completed = subprocess.run(
                [sys.executable, "-B", "-X", "utf8", str(native_cli), *translated],
                env=process_environment(values),
                check=False,
                text=True,
                encoding="utf-8",
                errors="replace",
            )
            return int(completed.returncode)
        forwarded = ["--estate-root", str(root), *forwarded]
    elif args.service in {"commonplace", "self", "knowledge", "trance"}:
        if _has_owned_option(forwarded, ("--estate-root",)):
            raise NovaEstateError(
                f"{args.service} estate root is supplied by Nova Operations and must not be overridden"
            )
        forwarded = ["--estate-root", str(root), *forwarded]
    if args.service == "knowledge-desk":
        if _has_owned_option(forwarded, ("--estate-root", "--nova-operations")):
            raise NovaEstateError("Knowledge Desk owner binding is supplied by Nova Operations and must not be overridden")
        forwarded = ["--estate-root", str(root), "--nova-operations", str(Path(__file__).resolve()), *forwarded]
    if args.service == "lucerna" and not _has_owned_option(forwarded, ("--home",)):
        forwarded = ["--home", str(root / "knowledge" / "lucerna"), *forwarded]
    completed = run_service_process(args.service, forwarded, values)
    return int(completed.returncode)


def _build_doctor_payload(root: Path, values: dict[str, str]) -> tuple[dict[str, Any], bool]:
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_sup = pool.submit(continuity_support, values, validate=True)
        f_cp = pool.submit(commonplace_support, values, verify=True)
        support = f_sup.result()
        commonplace = f_cp.result()
    launcher = launcher_payload()
    locations = {
        "continuity": Path(values["NOVA_CONTINUITY_HOME"]).is_dir(),
        "dunbar_parent": Path(values["DUNBAR_STORE"]).parent.is_dir(),
        "corkboard": Path(values["CORKBOARD_HOME"]).is_dir(),
        "project_management": Path(values["DENNIS_PROJECT_HOME"]).is_dir(),
        "commonplace": Path(values["NOVA_COMMONPLACE_HOME"]).is_dir(),
        "concordance": Path(values["NOVA_CONCORDANCE_HOME"]).is_dir(),
        "self": Path(values["NOVA_SELF_HOME"]).is_dir(),
        "novarag": Path(values["NOVA_NOVARAG_HOME"]).is_dir(),
        "knowledge": (root / "derived" / "knowledge").is_dir(),
        "trance": (root / "memory" / "trance").is_dir(),
    }
    read_supported = bool(support["read"].get("supported"))
    operating_mode = continuity_operating_mode(support)
    validation_supported = bool(support["validation"].get("supported"))
    canonical_commonplace = commonplace.get("canonical")
    commonplace_valid = bool(
        commonplace.get("available")
        and isinstance(canonical_commonplace, dict)
        and canonical_commonplace.get("ok")
    )
    concordance = commonplace.get("concordance")
    concordance_state = concordance.get("status", "unavailable") if isinstance(concordance, dict) else "unavailable"
    healthy = (
        read_supported
        and operating_mode in {"full", "transaction_guarded"}
        and validation_supported
        and commonplace_valid
        and concordance_state in {"current", "unavailable"}
        and launcher["ready"]
        and all(locations.values())
    )
    payload = {
        "format": "nova-emergent-estate-doctor/v2",
        "product_version": PRODUCT_VERSION,
        "root": str(root),
        "healthy": healthy,
        "operating_mode": operating_mode,
        "selector_authority": "registry",
        "global_environment_required": False,
        "environment_convenience": {
            "supported": platform.system() == "Windows",
            "required": False,
            "matches_current_process": {
                key: os.environ.get(key) == value for key, value in values.items()
            },
        },
        "service_locations": locations,
        "launcher": launcher,
        "continuity_read_support": support["read"],
        "continuity_mutation_support": support["mutation"],
        "continuity_validation": support["validation"],
        "commonplace": commonplace,
        "commonplace_valid": commonplace_valid,
        "concordance_state": concordance_state,
        "source_mutated": False,
    }
    return payload, healthy


def _active_ordinary_novarag_db(root: Path) -> Path | None:
    """Resolve the newest active ordinary NovaRAG SQLite shard (native estate or portable layout)."""
    derived = root / "derived" / "novarag"
    state_p = derived / "novarag_state.json"
    if state_p.is_file():
        st = _read_json_optional(state_p) or {}
        db_s = str(((st.get("shards") or {}).get("ordinary") or {}).get("db_path") or "").strip()
        if db_s and Path(db_s).is_file():
            return Path(db_s)
    if derived.is_dir():
        cands = sorted(
            [p for p in derived.glob("novarag_ordinary*.sqlite3") if p.is_file() and p.stat().st_size > 0],
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        if cands:
            return cands[0]
    return None


def _resolve_hook_script_for_estate(root: Path) -> Path:
    native = root / "integrations" / "novarag" / "novarag_hook.py"
    if native.is_file():
        return native
    return Path(__file__).resolve().parent / "novarag_hook.py"


def _extract_hook_script_path(cmd_str: str) -> str | None:
    """Extract the `novarag_hook.py` path from a hook command string safely even when paths contain spaces."""
    if not cmd_str or "novarag_hook.py" not in cmd_str:
        return None
    try:
        tokens = shlex.split(cmd_str, posix=False)
    except ValueError:
        tokens = cmd_str.split()
    for raw_tok in tokens:
        tok = raw_tok.strip().strip('"').strip("'")
        if tok.lower().endswith("novarag_hook.py"):
            return tok
    return None


def _run_hook_smoke(root: Path, prompt: str, *, harness: str = "cli") -> dict[str, Any]:
    hook_script = _resolve_hook_script_for_estate(root)
    if not hook_script.is_file():
        return {"ok": False, "error": f"hook script missing: {hook_script}", "silent": False, "chars": 0}
    env = _bootstrap_environment()
    env["NOVA_DATA_ROOT"] = str(root)
    env["NOVA_NOVARAG_DISABLE_PREWARM"] = "1"
    is_native = hook_script == (root / "integrations" / "novarag" / "novarag_hook.py")
    eff_harness = (harness or "cli").strip().lower()
    if is_native:
        native_harness = eff_harness if eff_harness in ("antigravity", "codex", "claude-code", "gemini-cli") else "antigravity"
        cmd = [
            sys.executable,
            "-B",
            "-X",
            "utf8",
            str(hook_script),
            "--harness",
            native_harness,
            "--audience",
            "off_prem",
            "--derived-dir",
            str(root / "derived" / "novarag"),
            "--no-state",
        ]
        if native_harness == "antigravity":
            stdin_txt = json.dumps({"invocationNum": 0, "lastUserInput": prompt, "conversationId": "doctor-smoke"})
        else:
            stdin_txt = json.dumps({"prompt": prompt, "session_id": "doctor-smoke"})
    else:
        if eff_harness in ("antigravity", "codex", "claude-code", "gemini-cli"):
            cmd = [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                str(hook_script),
                "--estate-root",
                str(root),
                "--harness",
                eff_harness,
                "--audience",
                "off_prem",
                "--no-state",
            ]
            if eff_harness == "antigravity":
                stdin_txt = json.dumps({"invocationNum": 0, "lastUserInput": prompt, "conversationId": "doctor-smoke"})
            else:
                stdin_txt = json.dumps({"prompt": prompt, "session_id": "doctor-smoke"})
        else:
            cmd = [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                str(hook_script),
                "--estate-root",
                str(root),
                "--harness",
                "cli",
                "--audience",
                "off_prem",
                "--no-state",
                "--prompt",
                prompt,
            ]
            stdin_txt = None
    t0 = time.perf_counter()
    proc = subprocess.run(cmd, input=stdin_txt, capture_output=True, text=True, encoding="utf-8", errors="replace", env=env, timeout=15)
    ms = round((time.perf_counter() - t0) * 1000.0, 2)
    raw = (proc.stdout or "").strip()
    parsed: Any = None
    try:
        parsed = json.loads(raw) if raw else {}
    except ValueError:
        parsed = None
    whisper = ""
    if isinstance(parsed, dict):
        if "whisper" in parsed:
            whisper = str(parsed.get("whisper") or "")
        elif "injectSteps" in parsed and isinstance(parsed["injectSteps"], list) and parsed["injectSteps"]:
            sm = parsed["injectSteps"][0].get("systemMessage") or {}
            whisper = str(sm.get("systemMessage") or "")
        elif isinstance(parsed.get("hookSpecificOutput"), dict):
            whisper = str(parsed["hookSpecificOutput"].get("additionalContext") or "")
        elif "systemMessage" in parsed and isinstance(parsed["systemMessage"], str):
            whisper = str(parsed.get("systemMessage") or "")
    return {
        "ok": proc.returncode == 0 and isinstance(parsed, dict),
        "returncode": proc.returncode,
        "harness": eff_harness,
        "hook_script": str(hook_script),
        "elapsed_ms": ms,
        "silent": len(whisper.strip()) == 0,
        "chars": len(whisper),
        "whisper_preview": whisper[:240],
        "stderr": (proc.stderr or "").strip()[:240],
    }


def _run_cognitive_doctor_checks(root: Path) -> dict[str, Any]:
    """Run 5 fast pure-local cognitive architecture checks (restraint, tripwire purity, privacy fence, pointers, organs)."""
    checks: dict[str, Any] = {}
    issues: list[str] = []

    # 1. Restraint check (banter MUST stay SILENT!)
    restraint = _run_hook_smoke(root, "hey, good morning!")
    restraint_ok = bool(restraint.get("ok")) and bool(restraint.get("silent"))
    checks["restraint_banter"] = {"passed": restraint_ok, **restraint}
    if not restraint_ok:
        issues.append(f"Restraint check failed on banter turn (chars={restraint.get('chars')}, rc={restraint.get('returncode')})")

    # 2 & 3. Tripwire purity & privacy fence directly on active ordinary SQLite shard
    ord_db = _active_ordinary_novarag_db(root)
    tripwire_violations: list[dict[str, Any]] = []
    privacy_violations = 0
    role_counts: dict[str, int] = {}
    if ord_db is not None and ord_db.is_file():
        import sqlite3

        con = sqlite3.connect(f"{ord_db.resolve().as_uri()}?mode=ro", uri=True, timeout=2.0)
        try:
            cur = con.cursor()
            cur.execute("PRAGMA query_only = ON;")
            cur.execute("PRAGMA trusted_schema = OFF;")
            for er, cnt in cur.execute("SELECT epistemic_role, COUNT(*) FROM crystal_meta GROUP BY epistemic_role").fetchall():
                role_counts[str(er)] = int(cnt)
            # No non-P2/P0 media/canopy/tool item may wear tripwire roles (standing_hold/watch_trigger/contrary),
            # and no classification-key/retired/superseded boilerplate may wear standing_hold/watch_trigger.
            for cid, title, pl, er in cur.execute(
                "SELECT c.cluster_id, c.title, m.plane, m.epistemic_role "
                "FROM clusters c JOIN crystal_meta m ON c.cluster_id = m.cluster_id "
                "WHERE ("
                "  m.epistemic_role IN ('standing_hold', 'watch_trigger', 'contrary') "
                "  AND m.plane NOT IN ('P2', 'P0')"
                ") OR ("
                "  m.epistemic_role IN ('standing_hold', 'watch_trigger') "
                "  AND (LOWER(c.title) LIKE '%classification key%' "
                "       OR LOWER(c.title) LIKE '%superseded%' "
                "       OR LOWER(c.title) LIKE '%retired rules%' "
                "       OR LOWER(c.title) LIKE '%archived rules%')"
                ")"
            ).fetchall():
                tripwire_violations.append({"cluster_id": cid, "title": title, "plane": pl, "epistemic_role": er})
            privacy_violations = int(cur.execute("SELECT COUNT(*) FROM clusters WHERE compartment_rk > 0").fetchone()[0])
        finally:
            con.close()
    else:
        issues.append("No active ordinary NovaRAG SQLite shard found under derived/novarag")

    tp_ok = (ord_db is not None) and (len(tripwire_violations) == 0)
    pf_ok = (ord_db is not None) and (privacy_violations == 0)
    checks["tripwire_purity"] = {
        "passed": tp_ok,
        "ordinary_db": str(ord_db) if ord_db else None,
        "epistemic_role_counts": role_counts,
        "violations": tripwire_violations[:10],
    }
    checks["privacy_fence"] = {"passed": pf_ok, "non_ordinary_rows_in_ordinary_shard": privacy_violations}
    if not tp_ok:
        issues.append(f"Tripwire purity violated ({len(tripwire_violations)} non-P2/boilerplate items marked standing_hold/watch_trigger)")
    if not pf_ok:
        issues.append(f"Privacy fence violated ({privacy_violations} local_only/restricted rows in ordinary shard)")

    # 4. Pointer & registry hygiene check
    rig_doc = _read_json_optional(root / "estate" / "memory-rig.json") or {}
    rig_idx = str(rig_doc.get("derived_index_path") or "").strip()
    rig_idx_exists = bool(rig_idx and (Path(rig_idx).is_file() or (root / rig_idx).is_file()))
    reg_doc = _read_json_optional(root / "memory" / "novarag" / "registry.json") or {}
    phials_dir = str(reg_doc.get("curated_phials_dir") or "").strip()
    phials_missing = bool(phials_dir and not Path(phials_dir).is_dir())
    ptr_ok = (not rig_idx or rig_idx_exists) and (not phials_missing)
    checks["pointer_and_registry_hygiene"] = {
        "passed": ptr_ok,
        "memory_rig_index_path": rig_idx or None,
        "memory_rig_index_exists": rig_idx_exists if rig_idx else None,
        "registry_schema": reg_doc.get("schema"),
        "curated_phials_dir_missing": phials_missing,
    }
    if not ptr_ok:
        issues.append("Stale memory-rig.json derived_index_path or missing curated_phials_dir in registry.json")

    # 5. Organ handshake check
    org_res: dict[str, Any] = {"passed": True, "checked": 0, "drifted_organs": [], "detached_organs": []}
    try:
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import novarag_organs as nro  # noqa: WPS433

        fr = nro.check_organs_freshness(root, wall_budget_ms=100.0)
        org_res["checked"] = int(fr.get("checked") or 0)
        org_res["drifted_organs"] = list(fr.get("drifted_organs") or [])
        org_res["detached_organs"] = list(fr.get("detached_organs") or [])
        org_res["passed"] = True
    except Exception as exc:
        org_res["passed"] = False
        org_res["error"] = str(exc)
        issues.append(f"Organ handshake error: {exc}")
    checks["organ_handshake"] = org_res

    return {
        "schema": "nova-cognitive-doctor/v1",
        "passed": len(issues) == 0,
        "issues": issues,
        "checks": checks,
    }


def _host_hooks_config_path(harness: str) -> Path:
    home = Path.home()
    if harness == "antigravity":
        return home / ".gemini" / "config" / "hooks.json"
    if harness == "claude-code":
        return home / ".claude" / "settings.json"
    if harness == "gemini-cli":
        return home / ".gemini" / "settings.json"
    if harness == "codex":
        return home / ".codex" / "hooks.json"
    raise NovaEstateError(f"Unsupported hook harness: {harness}")


def command_hook(args: argparse.Namespace) -> int:
    """Inspect, explicitly install (opt-in with backup), or smoke-test the Soft-Eyes PreInvocation hook."""
    root = normalize_root(args.root)
    action = str(args.hook_action)
    harness = str(args.harness)
    hook_script = _resolve_hook_script_for_estate(root)

    if action == "test":
        banter = _run_hook_smoke(root, "hey, good morning!", harness=harness)
        work = _run_hook_smoke(root, "Review our memory architecture and promptcraft tools", harness=harness)
        work_fired = bool(work.get("ok")) and (not bool(work.get("silent"))) and int(work.get("chars") or 0) > 0
        ok = bool(banter.get("ok")) and bool(banter.get("silent")) and work_fired
        emit(
            {
                "format": "nova-estate-hook-test/v1",
                "root": str(root),
                "harness": harness,
                "hook_script": str(hook_script),
                "passed": ok,
                "banter_restraint": banter,
                "work_probe": work,
            }
        )
        return 0 if ok else 2

    cfg_path = _host_hooks_config_path(harness)
    if action == "status":
        configured = False
        target_cmd = ""
        target_path: str | None = None
        target_exists = False
        parse_error: str | None = None
        manual_wiring = harness in ("claude-code", "gemini-cli")
        if cfg_path.is_file():
            try:
                raw_cfg = cfg_path.read_text(encoding="utf-8-sig")
                doc = json.loads(raw_cfg) if raw_cfg.strip() else {}
                if not isinstance(doc, dict):
                    parse_error = "top-level JSON value is not an object"
                    doc = {}
            except (OSError, ValueError) as exc:
                parse_error = str(exc)
                doc = {}
            if harness in ("codex", "claude-code", "gemini-cli"):
                hooks_obj = doc.get("hooks") if isinstance(doc, dict) else None
                hook_events = ("UserPromptSubmit", "BeforeAgent") if harness == "gemini-cli" else ("UserPromptSubmit",)
                if isinstance(hooks_obj, dict):
                    for ev_name in hook_events:
                        ups = hooks_obj.get(ev_name)
                        if not isinstance(ups, list):
                            continue
                        for grp in ups:
                            if not isinstance(grp, dict):
                                continue
                            sub_hooks = grp.get("hooks") if isinstance(grp.get("hooks"), list) else [grp]
                            for hk in sub_hooks:
                                if not isinstance(hk, dict):
                                    continue
                                cmd_c = str(hk.get("command") or "")
                                if "novarag_hook.py" in cmd_c:
                                    target_cmd = cmd_c
                                    configured = True
                                    break
                            if configured:
                                break
                        if configured:
                            break
            else:
                entry = doc.get("novarag-ambient-periphery") if isinstance(doc, dict) else None
                if isinstance(entry, dict):
                    pre = entry.get("PreInvocation") or []
                    if isinstance(pre, list):
                        for hk in pre:
                            if isinstance(hk, dict) and "novarag_hook.py" in str(hk.get("command") or ""):
                                target_cmd = str(hk.get("command") or "")
                                configured = bool(entry.get("enabled", True))
                                break
            if target_cmd:
                target_path = _extract_hook_script_path(target_cmd)
                if target_path:
                    target_exists = Path(target_path).is_file()
        emit(
            {
                "format": "nova-estate-hook-status/v1",
                "root": str(root),
                "harness": harness,
                "manual_wiring": manual_wiring,
                "config_path": str(cfg_path),
                "config_exists": cfg_path.is_file(),
                "config_parse_error": parse_error,
                "configured": configured,
                "configured_command": target_cmd or None,
                "configured_script_path": target_path,
                "configured_script_exists": target_exists,
                "recommended_script": str(hook_script),
                "note": (
                    f"Automatic hook install supports antigravity and codex; wire `{hook_script}` manually in {cfg_path.name} for {harness}."
                    if manual_wiring
                    else None
                ),
            }
        )
        return 0

    if action == "install":
        if harness not in ("antigravity", "codex"):
            raise NovaEstateError(
                f"Automatic hook wiring supports antigravity and codex hooks.json; for {harness}, wire `{hook_script}` manually.",
                code="hook_harness_manual",
            )
        if not hook_script.is_file():
            raise NovaEstateError(f"Hook script not found: {hook_script}", code="hook_script_missing")
        backup_path: str | None = None
        doc: dict[str, Any] = {}
        if cfg_path.is_file():
            try:
                raw_cfg = cfg_path.read_text(encoding="utf-8-sig")
                existing = json.loads(raw_cfg) if raw_cfg.strip() else {}
            except (OSError, ValueError) as exc:
                raise NovaEstateError(
                    f"Refusing to overwrite malformed JSON in {cfg_path}: {exc}",
                    code="hook_config_malformed",
                ) from exc
            if not isinstance(existing, dict):
                raise NovaEstateError(
                    f"Refusing to overwrite non-object JSON in {cfg_path}",
                    code="hook_config_malformed",
                )
            stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
            bpath = cfg_path.with_name(f"{cfg_path.name}.bak-{stamp}")
            shutil.copy2(cfg_path, bpath)
            backup_path = str(bpath)
            doc = dict(existing)

        is_native = hook_script == (root / "integrations" / "novarag" / "novarag_hook.py")
        aud = str(args.audience or "off_prem")
        py_exe = "python" if os.name == "nt" else "python3"
        if is_native:
            cmd_str = (
                f'{py_exe} -B -X utf8 "{hook_script.as_posix()}" '
                f'--derived-dir "{(root / "derived" / "novarag").as_posix()}" '
                f"--harness {harness} --audience {aud}"
            )
        else:
            cmd_str = (
                f'{py_exe} -B -X utf8 "{hook_script.as_posix()}" '
                f'--estate-root "{root.as_posix()}" --harness {harness} --audience {aud}'
            )

        if harness == "codex":
            hooks_section = doc.get("hooks")
            if not isinstance(hooks_section, dict):
                hooks_section = {}
            else:
                hooks_section = dict(hooks_section)
            ups_raw = hooks_section.get("UserPromptSubmit")
            ups_list = list(ups_raw) if isinstance(ups_raw, list) else []
            updated = False
            new_ups: list[Any] = []
            for grp in ups_list:
                if isinstance(grp, dict) and isinstance(grp.get("hooks"), list):
                    sub_new = []
                    grp_copy = dict(grp)
                    for hk in grp["hooks"]:
                        if isinstance(hk, dict) and "novarag_hook.py" in str(hk.get("command") or ""):
                            sub_new.append({"type": "command", "command": cmd_str, "timeout": 5})
                            updated = True
                        else:
                            sub_new.append(hk)
                    grp_copy["hooks"] = sub_new
                    new_ups.append(grp_copy)
                else:
                    new_ups.append(grp)
            if not updated:
                new_ups.append({"hooks": [{"type": "command", "command": cmd_str, "timeout": 5}]})
            hooks_section["UserPromptSubmit"] = new_ups
            doc["hooks"] = hooks_section
        else:
            doc["novarag-ambient-periphery"] = {
                "enabled": True,
                "PreInvocation": [{"type": "command", "command": cmd_str, "timeout": 5}],
            }

        atomic_json(cfg_path, doc)
        smoke = _run_hook_smoke(root, "hey, good morning!")
        emit(
            {
                "format": "nova-estate-hook-install/v1",
                "root": str(root),
                "harness": harness,
                "config_path": str(cfg_path),
                "backup_path": backup_path,
                "command": cmd_str,
                "restraint_smoke": smoke,
                "passed": bool(smoke.get("ok")) and bool(smoke.get("silent")),
            }
        )
        return 0 if (smoke.get("ok") and smoke.get("silent")) else 2

    raise NovaEstateError(f"Unknown hook action: {action}")


def command_doctor(args: argparse.Namespace) -> int:
    root, values, _ = load_configured_root(args.root)
    payload, healthy = _build_doctor_payload(root, values)
    if getattr(args, "cognitive", False):
        cog = _run_cognitive_doctor_checks(root)
        payload["cognitive_doctor"] = cog
        healthy = bool(healthy and cog.get("passed"))
        payload["healthy"] = healthy
    emit(payload)
    return 0 if healthy else 2


def command_worldline(args: argparse.Namespace) -> int:
    """Pass the timeline interface to its canonical owner with exact selectors."""
    args.service = "worldline"
    return command_run(args)


def command_worldline_legacy(args: argparse.Namespace) -> int:
    _, values, _ = load_configured_root(args.root)
    command_args = [
        args.mode,
        "--task",
        args.task,
        "--user",
        args.user,
        "--project",
        args.project,
        "--agent",
        "Nova",
    ]
    completed = run_service_process("worldline-legacy", command_args, values, capture=True)
    if completed.returncode == 0:
        if sys.stdout is None:
            return 0
        sys.stdout.write(completed.stdout)
        if completed.stdout and not completed.stdout.endswith("\n"):
            sys.stdout.write("\n")
        return 0
    detail: Any = completed.stderr.strip() or completed.stdout.strip()
    try:
        detail = json.loads(detail)
    except (TypeError, json.JSONDecodeError):
        pass
    return fail("worldline_failed", "Canonical Worldline operation failed", detail=detail)


def _emit_wake_event(
    *,
    phase: str,
    beat: str,
    progress: float,
    caption: str,
    metrics: dict[str, Any] | None = None,
    events_file: Path | None = None,
    stream: bool = False,
    log: list[dict[str, Any]] | None = None,
) -> dict[str, Any]:
    event = {
        "schema": WAKE_EVENT_SCHEMA,
        "timestamp": utc_now(),
        "phase": phase,
        "beat": beat,
        "progress": round(progress, 3),
        "caption": caption,
        "metrics": metrics or {},
    }
    if log is not None:
        log.append(event)
    if events_file is not None:
        events_file.parent.mkdir(parents=True, exist_ok=True)
        with events_file.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(event, ensure_ascii=False) + "\n")
            handle.flush()
    if stream and sys.stderr is not None:
        sys.stderr.write(json.dumps(event, ensure_ascii=False) + "\n")
        sys.stderr.flush()
    return event


def _run_internal_json(
    service: str, arguments: Sequence[str], values: dict[str, str]
) -> tuple[int, dict[str, Any] | None, str]:
    completed = run_service_process(service, arguments, values, capture=True)
    parsed: dict[str, Any] | None = None
    if completed.stdout.strip():
        try:
            obj = json.loads(completed.stdout)
            if isinstance(obj, dict):
                parsed = obj
        except json.JSONDecodeError:
            parsed = None
    return int(completed.returncode), parsed, completed.stderr.strip()


def _snapshot_estate_metadata(root: Path, paths: dict[str, Path]) -> str | None:
    targets = [paths["registry"], paths["manifest"], paths["service_manifest"], paths["env_file"]]
    existing = [p for p in targets if p.is_file()]
    if not existing:
        return None
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    snap_dir = root / "estate" / "backups" / f"pre-wake-{stamp}"
    snap_dir.mkdir(parents=True, exist_ok=True)
    for src in existing:
        shutil.copy2(src, snap_dir / src.name)
    return str(snap_dir)


_NOVARAG_MOD_CACHE: Any = None


def _load_novarag_module() -> Any:
    global _NOVARAG_MOD_CACHE
    if _NOVARAG_MOD_CACHE is None:
        nr_path = Path(__file__).resolve().parent / "novarag_engine.py"
        spec = importlib.util.spec_from_file_location("nova_ops_novarag_engine", str(nr_path))
        if spec is None or spec.loader is None:
            raise NovaEstateError(f"Could not load novarag_engine.py from {nr_path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        _NOVARAG_MOD_CACHE = mod
    return _NOVARAG_MOD_CACHE


def _detect_active_harness() -> tuple[str, str]:
    """Conservative, honest harness & whisper-hook capability detection (no personal-folder scans)."""
    env = os.environ
    override = str(env.get("NOVA_HARNESS") or "").strip().lower()
    if override in ("antigravity", "claude-code", "codex", "gemini-cli"):
        return override, "native_verified"
    if override in ("cursor", "generic", "terminal", "ssh"):
        return override, "orient_only"
    if any(k.startswith(("ANTIGRAVITY_", "AGY_")) for k in env):
        return "antigravity", "native_verified"
    if env.get("CLAUDECODE") or any(k.startswith("CLAUDE_CODE") for k in env):
        return "claude-code", "native_verified"
    if any(k.startswith("CODEX_") for k in env):
        return "codex", "native_verified"
    if any(k.startswith("GEMINI_CLI") for k in env):
        return "gemini-cli", "native_verified"
    if any(k.startswith("CURSOR_") for k in env):
        return "cursor", "orient_only"
    if env.get("SSH_CONNECTION") or env.get("SSH_TTY") or env.get("SSH_CLIENT"):
        return "ssh", "orient_only"
    return "generic", "orient_only"


def _check_unstable_package_path(pkg_root: Path | None) -> dict[str, Any]:
    if pkg_root is None:
        return {"checked": False, "path": None, "unstable": False, "reasons": [], "copy_verify_wire_recommended": False}
    raw_str = str(pkg_root)
    reasons: list[str] = []
    parts_low = [p.lower() for p in pkg_root.parts]
    if "downloads" in parts_low:
        reasons.append("downloads_folder")
    if any(p in ("temp", "tmp") for p in parts_low):
        reasons.append("temp_folder")
    if any("onedrive" in p for p in parts_low):
        reasons.append("onedrive_cloud_folder")
    if any("mobile documents" in p or "icloud" in p for p in parts_low):
        reasons.append("icloud_cloud_folder")
    if platform.system() == "Windows" and len(raw_str) > 180:
        reasons.append("windows_long_path_gt_180")
    unstable = bool(reasons)
    return {
        "checked": True,
        "path": _mask_home_path(pkg_root),
        "unstable": unstable,
        "reasons": reasons,
        "copy_verify_wire_recommended": unstable,
    }


def _discover_existing_estates(explicit_root: Path | None) -> list[dict[str, Any]]:
    candidates: list[tuple[str, Path]] = []
    if explicit_root is not None:
        candidates.append(("explicit_cli", explicit_root))
    env_root = os.environ.get("NOVA_DATA_ROOT", "").strip()
    if env_root:
        try:
            candidates.append(("env_NOVA_DATA_ROOT", _lexical_absolute(Path(env_root).expanduser()).resolve(strict=False)))
        except OSError:
            pass
    try:
        loc = read_current_estate_locator()
        if loc is not None:
            candidates.append(("current_estate_locator", loc))
    except NovaEstateError:
        pass
    try:
        candidates.append(("platform_default", _lexical_absolute(platform_default_root()).resolve(strict=False)))
    except OSError:
        pass

    seen: set[str] = set()
    found: list[dict[str, Any]] = []
    for source, path in candidates:
        key = str(path).casefold()
        if key in seen:
            continue
        seen.add(key)
        configured = (path / "estate" / "path-selectors.json").is_file()
        edition = _existing_estate_edition(path) if configured else None
        manifest_fmt = None
        if configured:
            mf = _read_json_optional(path / "estate" / "manifest.json")
            if isinstance(mf, dict):
                manifest_fmt = mf.get("format")
        found.append(
            {
                "source": source,
                "path": _mask_home_path(path),
                "configured": configured,
                "edition": edition,
                "manifest_format": manifest_fmt,
            }
        )
    return found


def _is_link_or_reparse_node(path: Path) -> bool:
    try:
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            return True
        if getattr(st, "st_file_attributes", 0) & REPARSE_ATTRIBUTE:
            return True
        return False
    except OSError:
        return True


def _parse_iso_utc(raw: str | None) -> datetime | None:
    if not raw or not isinstance(raw, str):
        return None
    s = raw.strip()
    if s.endswith("Z"):
        s = s[:-1] + "+00:00"
    try:
        dt = datetime.fromisoformat(s)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except ValueError:
        try:
            return datetime.strptime(s[:10], "%Y-%m-%d").replace(tzinfo=timezone.utc)
        except ValueError:
            return None


def _count_worldline_episodes_readonly(root: Path) -> int:
    """Fast pure-Python read-only count of eligible Worldline episodes (<3ms, aligned with trance_engine._is_eligible_episode)."""
    cdir = root / "memory" / "continuity-v2"
    if not cdir.is_dir() or _is_link_or_reparse_node(cdir):
        return 0
    cdir_res = cdir.resolve(strict=False)
    candidates: list[Path] = []
    seen_paths: set[Path] = set()

    def _add_candidate(path: Path) -> None:
        if "negative" in path.name.lower() or "audit" in path.name.lower():
            return
        if _is_link_or_reparse_node(path) or not path.is_file():
            return
        resolved = path.resolve(strict=False)
        if not resolved.is_relative_to(cdir_res) or resolved in seen_paths:
            return
        seen_paths.add(resolved)
        candidates.append(path)

    manifest = _read_json_optional(cdir / "manifest.json")
    if isinstance(manifest, dict):
        raw_rel = manifest.get("active_generation_path")
        if isinstance(raw_rel, str) and raw_rel.strip():
            rel = Path(raw_rel.strip())
            if not rel.is_absolute() and rel.parts and not any(part in {"", ".", ".."} for part in rel.parts):
                cur = cdir
                safe = True
                for part in rel.parts:
                    cur = cur / part
                    if _is_link_or_reparse_node(cur):
                        safe = False
                        break
                if safe:
                    ep_path = cur / "episodes.jsonl"
                    _add_candidate(ep_path)
    for jpath in sorted(cdir.glob("*.jsonl")):
        _add_candidate(jpath)
    ep_subdir = cdir / "episodes"
    if ep_subdir.is_dir() and not _is_link_or_reparse_node(ep_subdir):
        for jpath in sorted(ep_subdir.glob("*.jsonl")):
            _add_candidate(jpath)

    if not candidates:
        return 0

    superseded_ids: set[str] = set()
    rows: list[tuple[str, dict[str, Any]]] = []
    for jpath in candidates:
        try:
            lines = jpath.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            ln = line.strip()
            if not ln.startswith("{"):
                continue
            try:
                obj = json.loads(ln)
            except ValueError:
                continue
            if not isinstance(obj, dict):
                continue
            we = obj.get("worldline_event") if isinstance(obj.get("worldline_event"), dict) else None
            for sup_raw in (obj.get("supersedes"), we.get("supersedes") if we else None):
                if isinstance(sup_raw, str) and sup_raw.strip():
                    superseded_ids.add(sup_raw.strip())
                elif isinstance(sup_raw, list):
                    for s in sup_raw:
                        if isinstance(s, str) and s.strip():
                            superseded_ids.add(s.strip())
            rows.append((ln, obj))

    now = datetime.now(timezone.utc)
    seen_ids: set[str] = set()
    count = 0
    for raw_line, rec in rows:
        if rec.get("worldline_policy") is not None:
            continue
        we = rec.get("worldline_event") if isinstance(rec.get("worldline_event"), dict) else None
        if "worldline_policy" in rec and we is None and rec.get("type") == "permission":
            continue
        kind = str((we or {}).get("kind") or rec.get("kind") or "").strip().casefold()
        if kind == "worldline_policy":
            continue
        if rec.get("no_retention") is True or rec.get("deleted") is True or rec.get("forgotten") is True:
            continue
        if we is not None and (we.get("no_retention") is True or we.get("deleted") is True or we.get("forgotten") is True):
            continue
        content_txt = str(rec.get("content") or "").strip()
        if content_txt == "[forgotten]":
            continue
        raw_title = str((we or {}).get("title") or rec.get("title") or "").strip()
        if raw_title == "[forgotten]" or raw_title.startswith("[forgotten]"):
            continue
        raw_tags = list(rec.get("tags")) if isinstance(rec.get("tags"), list) else []
        if we is not None and isinstance(we.get("tags"), list):
            raw_tags.extend(we.get("tags"))
        if any(str(t).strip().casefold() == "forgotten" for t in raw_tags):
            continue
        sensitivity = rec.get("sensitivity")
        if sensitivity is None and we is not None:
            sensitivity = we.get("sensitivity")
        if sensitivity is not None and str(sensitivity).strip().casefold() != "ordinary":
            continue
        expired = False
        for time_key in ("valid_to", "expires_at"):
            raw_limit = rec.get(time_key)
            if not raw_limit and we is not None:
                raw_limit = we.get(time_key)
            if raw_limit:
                limit_dt = _parse_iso_utc(str(raw_limit))
                if limit_dt is not None and limit_dt <= now:
                    expired = True
                    break
        if expired:
            continue
        eid = str(
            rec.get("event_id")
            or rec.get("episode_id")
            or rec.get("id")
            or (we.get("event_id") or we.get("id") if we is not None else "")
            or ""
        ).strip()
        cand_ids = {
            s
            for s in (
                eid,
                str(rec.get("id") or "").strip(),
                str((we or {}).get("id") or "").strip(),
            )
            if s
        }
        if cand_ids & superseded_ids:
            continue
        if we is not None:
            disp_raw = we.get("disposition")
            disp = str(disp_raw).strip().casefold() if disp_raw is not None else "recorded"
            if disp not in ("recorded", "corrected"):
                continue
        elif rec.get("disposition") is not None:
            disp = str(rec.get("disposition")).strip().casefold()
            if disp not in ("recorded", "corrected"):
                continue
        title = str((we or {}).get("title") or rec.get("title") or rec.get("label") or rec.get("summary") or "").strip()
        if not title and content_txt:
            title = " ".join(content_txt.split())
        if not title and not eid:
            continue
        key = eid or hashlib.sha256(raw_line.encode("utf-8")).hexdigest()[:12]
        if key in seen_ids:
            continue
        seen_ids.add(key)
        count += 1
    return count


def _count_edited_wiki_notes(root: Path) -> int:
    """Count genuinely user-created or user-modified non-Prompt-Archive notes in Our Wiki."""
    wiki_dir = root / "Our Wiki"
    if not wiki_dir.is_dir():
        return 0
    starter_hashes: dict[str, set[str]] = {}
    recorded_doc = _read_json_optional(wiki_dir / ".nova" / "starter-hashes.json") or {}
    recorded_files = recorded_doc.get("files") if isinstance(recorded_doc.get("files"), dict) else {}
    for rel, vals in recorded_files.items():
        if not isinstance(rel, str):
            continue
        if isinstance(vals, list):
            starter_hashes.setdefault(rel, set()).update(str(v) for v in vals if isinstance(v, str) and v)
        elif isinstance(vals, str) and vals:
            starter_hashes.setdefault(rel, set()).add(vals)
    starter_dir = Path(__file__).resolve().parents[1] / "assets" / "starter-wiki"
    if starter_dir.is_dir():
        for sp in starter_dir.rglob("*.md"):
            if not sp.is_file():
                continue
            rel = sp.relative_to(starter_dir).as_posix()
            if rel.startswith("Notes/Prompt Archive/") or rel.startswith("Attachments/"):
                continue
            try:
                starter_hashes.setdefault(rel, set()).add(hashlib.sha256(sp.read_bytes()).hexdigest())
            except OSError:
                pass
    edited = 0
    for cur_str, dirs, files in os.walk(wiki_dir, topdown=True, followlinks=False):
        cur = Path(cur_str)
        rel_dir = cur.relative_to(wiki_dir).as_posix()
        dirs[:] = [
            d
            for d in dirs
            if not d.startswith(".")
            and d.lower() != "attachments"
            and not (rel_dir == "Notes" and d == "Prompt Archive")
        ]
        for fname in files:
            if not fname.lower().endswith(".md") or fname.startswith("."):
                continue
            fp = cur / fname
            rel = fp.relative_to(wiki_dir).as_posix()
            if rel.startswith("Notes/Prompt Archive/") or rel.startswith("Attachments/"):
                continue
            if rel not in starter_hashes:
                edited += 1
                continue
            try:
                actual = hashlib.sha256(fp.read_bytes()).hexdigest()
                if actual not in starter_hashes[rel]:
                    edited += 1
            except OSError:
                continue
    return edited


def _detect_host_brownfield_and_legacy() -> tuple[bool, list[str]]:
    """Read-only check of standard harness config locations (never reads obsidian.json or personal folders)."""
    home = Path.home()
    legacy_signals: list[str] = []
    brownfield_signals = False
    for key in LEGACY_MIND_SELECTOR_KEYS:
        if os.environ.get(key):
            legacy_signals.append(f"env:{key}")
    rule_files = (
        home / ".codex" / "AGENTS.md",
        home / ".claude" / "CLAUDE.md",
        home / ".gemini" / "GEMINI.md",
    )
    for rf in rule_files:
        if rf.is_file():
            brownfield_signals = True
            try:
                txt = rf.read_text(encoding="utf-8", errors="replace")[:8192]
                if "nova" in txt.lower() and "<!-- nova-governing-start -->" not in txt:
                    legacy_signals.append(f"legacy_rule:{rf.name}")
            except OSError:
                pass
    for sk_dir in (
        home / ".codex" / "skills",
        home / ".claude" / "skills",
        home / ".cursor" / "skills",
    ):
        if sk_dir.is_dir():
            try:
                entries = [p.name for p in sk_dir.iterdir() if p.is_dir() and not p.name.startswith(".")]
                if entries:
                    brownfield_signals = True
                if "nova" in entries or "nova-mind" in entries:
                    legacy_signals.append(f"legacy_skill:{sk_dir.parent.name}")
            except OSError:
                pass
    return brownfield_signals, legacy_signals


def _classify_arrival_flavor(
    root: Path,
    *,
    active_harness: str,
    existing_ws: dict[str, Any] | None,
    existing_edition: str | None,
    package_edition: str,
    brownfield: bool,
    legacy_signals: list[str],
) -> str:
    configured = (root / "estate" / "path-selectors.json").is_file()
    if configured:
        mf = _read_json_optional(root / "estate" / "manifest.json") or {}
        if mf.get("format") == LEGACY_MANIFEST_FORMAT or existing_ws is None:
            if existing_edition == "Nova Free" and package_edition == "Nova Emergent":
                return "edition_upgrade"
            if mf.get("format") == LEGACY_MANIFEST_FORMAT:
                return "legacy_upgrade"
        if existing_edition == "Nova Free" and package_edition == "Nova Emergent":
            return "edition_upgrade"
        prev_ver = str((existing_ws or {}).get("product_version") or mf.get("product_version") or "")
        cur_major = PRODUCT_VERSION.split(".", 1)[0]
        if prev_ver and prev_ver.split(".", 1)[0] != cur_major:
            return "legacy_upgrade"
        wired = (existing_ws or {}).get("wired_hosts")
        if isinstance(wired, list) and wired:
            known_harnesses = {
                str(h.get("harness") if isinstance(h, dict) else h).strip().lower()
                for h in wired
            }
            if active_harness and active_harness != "generic" and active_harness not in known_harnesses:
                return "host_join"
        return "point_refresh"
    if legacy_signals:
        return "legacy_upgrade"
    if brownfield:
        return "brownfield"
    return "greenfield"


def _build_recon_payload(
    root: Path,
    *,
    explicit_root: Path | None = None,
    package_root: Path | None = None,
    ollama_url: str | None = None,
) -> dict[str, Any]:
    """In-process read-only nova-recon/v1 probe (<250ms target, zero writes, zero secret leaks)."""
    t0 = time.perf_counter()
    nr_mod = _load_novarag_module()
    base = nr_mod.run_recon(root, ollama_url_override=ollama_url)

    package_edition = "Nova Emergent" if is_emergent_edition() else "Nova Free"
    existing_edition = _existing_estate_edition(root)
    existing_ws = _read_json_optional(root / "estate" / "wake-state.json")
    active_harness, hook_support = _detect_active_harness()
    brownfield, legacy_signals = _detect_host_brownfield_and_legacy()
    flavor = _classify_arrival_flavor(
        root,
        active_harness=active_harness,
        existing_ws=existing_ws,
        existing_edition=existing_edition,
        package_edition=package_edition,
        brownfield=brownfield,
        legacy_signals=legacy_signals,
    )
    downgrade_blocked = bool(existing_edition == "Nova Emergent" and package_edition == "Nova Free")
    pkg_check = _check_unstable_package_path(package_root)
    discovered = _discover_existing_estates(explicit_root)

    # Read-only preservation preview (zero subprocesses, zero writes)
    wiki_dir = root / "Our Wiki"
    pa_entries_dir = wiki_dir / "Notes" / "Prompt Archive" / "Entries"
    pa_count = sum(1 for p in pa_entries_dir.glob("*.md") if p.is_file()) if pa_entries_dir.is_dir() else 0
    wl_count = _count_worldline_episodes_readonly(root) if (root / "memory" / "continuity-v2").is_dir() else 0
    edited_wiki_count = _count_edited_wiki_notes(root) if wiki_dir.is_dir() else 0
    wired_hosts = list(existing_ws.get("wired_hosts") or []) if isinstance(existing_ws, dict) else []

    out = dict(base)
    out["edition"] = package_edition
    out["product_version"] = PRODUCT_VERSION
    out["existing_edition"] = existing_edition
    out["arrival_flavor"] = flavor
    out["edition_downgrade_blocked"] = downgrade_blocked
    out["active_harness"] = active_harness
    out["hook_support"] = hook_support
    out["estate_root_masked"] = _mask_home_path(root)
    out["discovered_estates"] = discovered
    out["unstable_package_path"] = pkg_check
    out["legacy_signals"] = legacy_signals
    out["preservation_preview"] = {
        "existing_estate": (root / "estate" / "path-selectors.json").is_file(),
        "worldline_episodes": wl_count,
        "edited_wiki_notes": edited_wiki_count,
        "prompt_archive_entries": pa_count,
        "wired_hosts": wired_hosts,
    }
    out["elapsed_ms"] = round((time.perf_counter() - t0) * 1000.0, 2)
    return out


def _default_onboarding_progress(
    existing_ws: dict[str, Any] | None,
    flavor: str,
) -> dict[str, Any]:
    prev_prog = (
        dict(existing_ws.get("onboarding_progress"))
        if isinstance(existing_ws, dict) and isinstance(existing_ws.get("onboarding_progress"), dict)
        else {}
    )
    default_day7 = (
        "not_applicable_veteran"
        if flavor in ("legacy_upgrade", "edition_upgrade", "point_refresh")
        else "unoffered"
    )
    prev_day7 = None
    if isinstance(existing_ws, dict):
        cand = existing_ws.get("day7_milestone_status") or prev_prog.get("day7_milestone_status")
        if cand in VALID_DAY7_STATUSES:
            prev_day7 = str(cand)
    day7_status = prev_day7 or default_day7
    dismissed = sorted(
        {
            str(x).strip()
            for x in (prev_prog.get("dismissed_questions") or [])
            if isinstance(x, str) and x.strip()
        }
    )
    return {
        "arrival": str(prev_prog.get("arrival") or "settled"),
        "memory_rig": str(prev_prog.get("memory_rig") or "pending"),
        "worldline_policy": str(prev_prog.get("worldline_policy") or "pending"),
        "extra_boundaries": str(prev_prog.get("extra_boundaries") or "pending"),
        "live_proof": str(prev_prog.get("live_proof") or "pending"),
        "deferred_prompted_count": int(prev_prog.get("deferred_prompted_count") or 0),
        "day7_milestone_status": day7_status,
        "onboarding_completed_version": prev_prog.get("onboarding_completed_version"),
        "dismissed_questions": dismissed,
    }


def _merge_wired_hosts(
    existing_ws: dict[str, Any] | None,
    harness: str,
    hook_support: str,
    extra_hosts: Any = None,
) -> list[dict[str, Any]]:
    by_key: dict[str, dict[str, Any]] = {}
    raw_list: list[Any] = []
    if isinstance(existing_ws, dict) and isinstance(existing_ws.get("wired_hosts"), list):
        raw_list.extend(existing_ws["wired_hosts"])
    if isinstance(extra_hosts, list):
        raw_list.extend(extra_hosts)
    for item in raw_list:
        if isinstance(item, dict) and item.get("harness"):
            hk = str(item["harness"]).strip().lower()
            by_key[hk] = dict(item)
        elif isinstance(item, str) and item.strip():
            hk = item.strip().lower()
            by_key.setdefault(hk, {"harness": hk, "wired_at": utc_now()})
    hclean = str(harness or "generic").strip().lower()
    if hclean not in by_key:
        by_key[hclean] = {
            "harness": hclean,
            "hook_support": hook_support,
            "wired_at": utc_now(),
            "product_version": PRODUCT_VERSION,
        }
    else:
        by_key[hclean]["last_seen_at"] = utc_now()
        by_key[hclean]["product_version"] = PRODUCT_VERSION
        if hook_support:
            by_key[hclean]["hook_support"] = hook_support
    return list(by_key.values())


def _validate_mount_dir(raw_path: str, label: str) -> tuple[bool, str | None, Path | None]:
    text = str(raw_path or "").strip()
    if not text:
        return False, f"{label} path cannot be empty", None
    try:
        candidate = Path(text).expanduser()
        lexical = _lexical_absolute(candidate)
        _assert_no_link_or_reparse(lexical, label)
        resolved = lexical.resolve(strict=False)
    except (NovaEstateError, OSError) as exc:
        return False, str(exc), None
    if not resolved.exists():
        return False, f"{label} directory does not exist: {text}", None
    if not resolved.is_dir():
        return False, f"{label} path is not a directory: {text}", None
    try:
        with os.scandir(resolved) as it:
            next(it, None)
    except OSError as exc:
        return False, f"{label} directory is not readable: {exc}", None
    return True, None, resolved


def _collect_open_questions(
    root: Path,
    values: dict[str, str],
    existing_ws: dict[str, Any] | None = None,
) -> list[dict[str, Any]]:
    questions: list[dict[str, Any]] = []
    prog = (
        existing_ws.get("onboarding_progress")
        if isinstance(existing_ws, dict) and isinstance(existing_ws.get("onboarding_progress"), dict)
        else {}
    )
    dismissed = {
        str(x).strip()
        for x in (prog.get("dismissed_questions") or [])
        if isinstance(x, str) and x.strip()
    }

    # 1. Human greeting / timezone preference (seeded cleanly into Standing Decisions and Holds.md)
    holds_info = _extract_standing_holds(root / "Our Wiki" / "Notes" / "Standing Decisions and Holds.md")
    if holds_info.get("present") and not holds_info.get("preferences") and "user_profile" not in dismissed:
        questions.append(
            {
                "id": "user_profile",
                "kind": "profile",
                "prompt": "What should I call you, and what timezone are you in? (Optional—helps me greet you like a human and keep dates straight.)",
                "default": {},
            }
        )

    # 2. Check whether Worldline ordinary capture policy is explicitly configured yet
    wl_policy_set = prog.get("worldline_policy") in ("settled", "declined", "not_applicable") or "worldline_capture" in dismissed
    if not wl_policy_set:
        code, wl_receipt, _ = _run_internal_json("worldline", ["policy"], values)
        if code == 0 and isinstance(wl_receipt, dict):
            policy_obj = wl_receipt.get("policy") if isinstance(wl_receipt.get("policy"), dict) else {}
            mode = wl_receipt.get("mode") or policy_obj.get("mode")
            if mode in {"ordinary", "off"}:
                wl_policy_set = True
    if not wl_policy_set:
        questions.append(
            {
                "id": "worldline_capture",
                "prompt": "Should I quietly log recognizable milestones in Worldline so I remember our shared history, or leave routine memory off?",
                "choices": ["ordinary", "off"],
                "default": "ordinary",
            }
        )

    # 3. Check whether user has mounted any extra personal repo/doc boundaries beyond safe harness defaults
    extra_settled = (
        prog.get("extra_boundaries") in ("settled", "declined", "not_applicable")
        or "extra_boundaries" in dismissed
    )
    if not extra_settled:
        conception_path = Path(values["NOVA_SELF_HOME"]) / "conception.json"
        extra_roots_configured = False
        if conception_path.is_file():
            try:
                conception = json.loads(conception_path.read_text(encoding="utf-8"))
                srcs = conception.get("sources", {})
                extra_roots_configured = bool(
                    srcs.get("repo_roots") or srcs.get("tool_roots") or srcs.get("extra_skill_roots")
                )
            except (OSError, json.JSONDecodeError):
                pass
        if not extra_roots_configured:
            questions.append(
                {
                    "id": "extra_boundaries",
                    "prompt": "I stayed neatly inside your agent harness and Nova estate. Want me to map an existing code folder or Obsidian vault too?",
                    "kind": "optional_paths",
                    "default": "keep_tight",
                }
            )

    # 4. Opt-in automations / Trance schedule intent (only when not settled or dismissed)
    if "starter_automations" not in dismissed:
        trance_state_path = root / "memory" / "trance" / "state.json"
        trance_configured = False
        if trance_state_path.is_file():
            try:
                tstate = json.loads(trance_state_path.read_text(encoding="utf-8"))
                trance_configured = bool(tstate.get("schedule_confirmed"))
            except (OSError, json.JSONDecodeError):
                pass
        if not trance_configured:
            questions.append(
                {
                    "id": "starter_automations",
                    "prompt": "I never install background jobs without your say-so. Back in chat, want me to pitch a couple quiet opt-in routines (like a zero-token weekly backup or periodic memory tidy), or keep things strictly on-demand?",
                    "choices": ["on-demand", "chat_pitch", "scheduled"],
                    "default": "on-demand",
                }
            )
    return questions


def _apply_wake_answers(
    root: Path,
    values: dict[str, str],
    answers: dict[str, Any],
    *,
    progress: dict[str, Any] | None = None,
) -> tuple[dict[str, Any], list[str]]:
    """Transactional partial-patch applier: mutates ONLY keys explicitly supplied in `answers`."""
    applied: dict[str, Any] = {}
    errors: list[str] = []
    dismissed: set[str] = set()
    if isinstance(progress, dict):
        dismissed = {
            str(x).strip()
            for x in (progress.get("dismissed_questions") or [])
            if isinstance(x, str) and x.strip()
        }

    # Explicit declines / dismissals (zero Groundhog Day!)
    for key_name in ("decline", "dismissed_questions"):
        raw_dec = answers.get(key_name)
        if isinstance(raw_dec, list):
            for qid in raw_dec:
                if isinstance(qid, str) and qid.strip():
                    dismissed.add(qid.strip())
                    if isinstance(progress, dict) and qid.strip() == "extra_boundaries":
                        progress["extra_boundaries"] = "declined"
                    elif isinstance(progress, dict) and qid.strip() == "worldline_capture":
                        progress["worldline_policy"] = "declined"

    if answers.get("user_profile") in ("declined", "skip"):
        dismissed.add("user_profile")
        applied["user_profile"] = {"ok": True, "declined": True}
    else:
        prof = answers.get("user_profile") if isinstance(answers.get("user_profile"), dict) else {}
        pref_name = answers.get("preferred_name") or prof.get("preferred_name")
        pref_tz = answers.get("timezone") or prof.get("timezone")
        if pref_name or pref_tz:
            res = _update_standing_preferences(
                root,
                preferred_name=str(pref_name) if pref_name else None,
                timezone_str=str(pref_tz) if pref_tz else None,
            )
            applied["user_profile"] = res
            if res.get("ok"):
                dismissed.add("user_profile")
            else:
                errors.append(f"user_profile: {res.get('reason')}")

    # NEVER touch Worldline capture policy unless explicitly supplied in `answers`!
    if "worldline_capture" in answers:
        wl = answers.get("worldline_capture")
        if wl in {"ordinary", "off"}:
            authority = str(answers.get("worldline_authority") or "user-authorized-first-wake")
            authority_source = str(answers.get("worldline_authority_source") or "nova-estate-wake")
            event_key = str(
                answers.get("worldline_event_key")
                or f"first-wake-worldline-policy-{wl}-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}"
            )
            code, rec, err = _run_internal_json(
                "worldline",
                [
                    "policy",
                    "--mode",
                    wl,
                    "--authority",
                    authority,
                    "--authority-source",
                    authority_source,
                    "--event-key",
                    event_key,
                ],
                values,
            )
            applied["worldline_capture"] = {"requested": wl, "ok": code == 0, "receipt": rec, "error": err or None}
            if code == 0:
                if isinstance(progress, dict):
                    progress["worldline_policy"] = "settled"
                dismissed.add("worldline_capture")
            else:
                errors.append(f"worldline_capture: {err or 'policy update failed'}")
        else:
            applied["worldline_capture"] = {"requested": wl, "ok": False, "error": f"Invalid worldline_capture value: {wl!r}"}
            errors.append(f"worldline_capture: invalid value {wl!r}")

    if answers.get("extra_boundaries") in ("declined", "keep_tight", "skip"):
        dismissed.add("extra_boundaries")
        if isinstance(progress, dict):
            progress["extra_boundaries"] = "declined"
        applied["extra_boundaries"] = {"ok": True, "status": "declined"}

    repo_roots = answers.get("extra_repo_roots")
    if isinstance(repo_roots, list):
        added = []
        for p in repo_roots:
            if not isinstance(p, str):
                added.append({"path": p, "ok": False, "error": "Repo root path must be a string"})
                errors.append("extra_repo_roots: non-string path")
                continue
            ok_dir, err_dir, resolved_dir = _validate_mount_dir(p, "Repo root")
            if not ok_dir or resolved_dir is None:
                added.append({"path": p.strip(), "ok": False, "error": err_dir})
                errors.append(f"extra_repo_roots ({p.strip()}): {err_dir}")
                continue
            code, rec, err = _run_internal_json(
                "self", ["--estate-root", str(root), "boundary", "add-repo-root", "--path", str(resolved_dir)], values
            )
            entry = {"path": str(resolved_dir), "ok": code == 0, "error": None if code == 0 else (err or "self boundary add-repo-root failed")}
            added.append(entry)
            if code != 0:
                errors.append(f"extra_repo_roots ({resolved_dir}): {entry['error']}")
        applied["extra_repo_roots"] = added
        if added and all(x.get("ok") for x in added):
            dismissed.add("extra_boundaries")
            if isinstance(progress, dict):
                progress["extra_boundaries"] = "settled"

    extra_sources = answers.get("extra_knowledge_sources")
    if isinstance(extra_sources, list):
        added_src = []
        for item in extra_sources:
            if not (isinstance(item, dict) and item.get("id") and item.get("path")):
                added_src.append({"item": item, "ok": False, "error": "Knowledge source requires 'id' and 'path'"})
                errors.append("extra_knowledge_sources: missing id or path")
                continue
            ok_dir, err_dir, resolved_dir = _validate_mount_dir(str(item["path"]), f"Knowledge source '{item['id']}'")
            if not ok_dir or resolved_dir is None:
                added_src.append({"id": str(item["id"]), "path": str(item["path"]), "ok": False, "error": err_dir})
                errors.append(f"extra_knowledge_sources ({item['id']}): {err_dir}")
                continue
            role = str(item.get("role") or "User-mounted local notes collection.")
            code, rec, err = _run_internal_json(
                "knowledge",
                ["--estate-root", str(root), "add-source", str(item["id"]), str(resolved_dir), "--role", role],
                values,
            )
            entry = {"id": str(item["id"]), "path": str(resolved_dir), "ok": code == 0, "error": None if code == 0 else (err or "knowledge add-source failed")}
            added_src.append(entry)
            if code != 0:
                errors.append(f"extra_knowledge_sources ({item['id']}): {entry['error']}")
        applied["extra_knowledge_sources"] = added_src
        if added_src and all(x.get("ok") for x in added_src):
            dismissed.add("extra_boundaries")
            if isinstance(progress, dict):
                progress["extra_boundaries"] = "settled"

    auto_mode = answers.get("starter_automations") or answers.get("trance_cadence")
    if auto_mode in {"on-demand", "chat_pitch", "scheduled", "declined"}:
        eff_mode = "on-demand" if auto_mode == "declined" else auto_mode
        spath = root / "memory" / "trance" / "state.json"
        intents: list[str] = []
        if eff_mode == "chat_pitch":
            intents.append("offer_suggested_automations_in_chat")
        elif eff_mode == "scheduled":
            intents.append("wire_trance_schedule_in_chat")
        recipe_payload: Any = None
        if eff_mode == "scheduled":
            rc_code, rc_out, _ = _run_internal_json(
                "trance", ["--estate-root", str(root), "schedule-recipe", "--host", "generic"], values
            )
            if rc_code == 0:
                recipe_payload = rc_out
        if spath.is_file():
            state = read_json(spath)
            state["schedule_mode"] = "scheduled" if eff_mode == "scheduled" else "on-demand"
            state["schedule_confirmed"] = True
            state["pending_automation_intents"] = intents
            atomic_json(spath, state)
            applied["trance_cadence"] = {"mode": state["schedule_mode"], "ok": True}
            applied["starter_automations"] = {
                "mode": auto_mode,
                "ok": True,
                "pending_automation_intents": intents,
                "schedule_recipe": recipe_payload,
            }
            dismissed.add("starter_automations")

    # Optional Memory Rig partial patch (zero raw secrets!)
    rig_patch = answers.get("memory_rig")
    if isinstance(rig_patch, dict):
        try:
            nr_mod = _load_novarag_module()
            rig = nr_mod.load_memory_rig(root)
            _forbidden_exact = {"api_key", "secret", "token", "raw_key", "key_value", "apikey", "password", "passwd", "credential"}
            _forbidden_suffixes = ("_api_key", "_apikey", "_secret", "_token", "_password", "_passwd", "_key_value", "_raw_key")
            for k_raw, v_raw in rig_patch.items():
                k_low = str(k_raw).strip().lower()
                if k_low in _forbidden_exact or k_low.endswith(_forbidden_suffixes):
                    raise NovaEstateError("Raw secrets are strictly forbidden in configure --answers memory_rig")
                if isinstance(v_raw, str) and hasattr(nr_mod, "HARD_SECRET_RE") and nr_mod.HARD_SECRET_RE.search(v_raw):
                    raise NovaEstateError("Raw secret values are strictly forbidden in configure --answers memory_rig")
            if "active_gear" in rig_patch or "active_rig" in rig_patch:
                ag = str(rig_patch.get("active_gear") or rig_patch.get("active_rig")).strip().lower()
                if ag == "gear2":
                    ag = "instant"
                if ag not in nr_mod.VALID_RIGS:
                    raise NovaEstateError(f"Unsupported active_gear: {ag!r}")
                rig["active_rig"] = ag
                rig["active_gear"] = ag
            if "desired_gear" in rig_patch or "desired_rig" in rig_patch:
                dg = str(rig_patch.get("desired_gear") or rig_patch.get("desired_rig")).strip().lower()
                if dg == "gear2":
                    dg = "instant"
                if dg not in nr_mod.VALID_RIGS:
                    raise NovaEstateError(f"Unsupported desired_gear: {dg!r}")
                rig["desired_rig"] = dg
                rig["desired_gear"] = dg
            if "status" in rig_patch:
                st_val = str(rig_patch["status"]).strip().lower()
                if st_val in ("active", "pending_install", "pending_resync", "fallback_instant_local"):
                    rig["status"] = st_val
            if "provider" in rig_patch and rig_patch["provider"]:
                rig["provider"] = str(rig_patch["provider"]).strip().lower()
            if "model" in rig_patch and rig_patch["model"]:
                rig["model"] = str(rig_patch["model"]).strip()
            if "api_key_env_var" in rig_patch:
                env_n = rig_patch["api_key_env_var"]
                rig["api_key_env_var"] = nr_mod._validate_api_key_env_name(env_n) if env_n else None
            saved_rig = nr_mod.save_memory_rig(root, rig)
            applied["memory_rig"] = {"ok": True, "rig": saved_rig}
            if isinstance(progress, dict):
                progress["memory_rig"] = "settled"
        except Exception as exc:
            applied["memory_rig"] = {"ok": False, "error": str(exc)}
            errors.append(f"memory_rig: {exc}")

    # Optional Day-7 milestone status update
    if "day7_milestone_status" in answers:
        d7 = str(answers["day7_milestone_status"]).strip()
        if d7 in VALID_DAY7_STATUSES:
            if isinstance(progress, dict):
                progress["day7_milestone_status"] = d7
            applied["day7_milestone_status"] = {"ok": True, "status": d7}
        else:
            applied["day7_milestone_status"] = {"ok": False, "error": f"Invalid day7_milestone_status: {d7!r}"}
            errors.append(f"day7_milestone_status: invalid value {d7!r}")

    # Optional onboarding_progress beat updates
    if isinstance(answers.get("onboarding_progress"), dict) and isinstance(progress, dict):
        for k, v in answers["onboarding_progress"].items():
            if k == "dismissed_questions" and isinstance(v, list):
                for qid in v:
                    if isinstance(qid, str) and qid.strip():
                        dismissed.add(qid.strip())
            elif k == "day7_milestone_status":
                if str(v) in VALID_DAY7_STATUSES:
                    progress[k] = str(v)
            elif k in ("arrival", "memory_rig", "worldline_policy", "extra_boundaries", "live_proof", "deferred_prompted_count", "onboarding_completed_version"):
                progress[k] = v
        applied["onboarding_progress"] = {"ok": True}

    if isinstance(progress, dict):
        progress["dismissed_questions"] = sorted(dismissed)

    return applied, errors


def _render_wake_terminal(payload: dict[str, Any]) -> str:
    """Clean headless terminal presenter (Unicode/ANSI on TTY, plain ASCII when piped)."""
    ws = payload.get("wake_state") or {}
    dossier = ws.get("arrival_dossier") or {}
    hw = dossier.get("hardware") or {}
    rec = dossier.get("recommendation") or {}
    pres = dossier.get("preservation_preview") or {}
    is_tty = bool(sys.stdout is not None and hasattr(sys.stdout, "isatty") and sys.stdout.isatty())
    use_color = is_tty and not os.environ.get("NO_COLOR")
    use_unicode = is_tty

    b_h = "─" if use_unicode else "-"
    b_v = "│" if use_unicode else "|"
    tl, tr, bl, br = ("┌", "┐", "└", "┘") if use_unicode else ("+", "+", "+", "+")
    ml, mr = ("├", "┤") if use_unicode else ("+", "+")
    width = 74

    def c(code: str, txt: str) -> str:
        return f"\033[{code}m{txt}\033[0m" if use_color else txt

    def box_line(text: str) -> str:
        clipped = text[: width - 4]
        return f"{b_v} {clipped:<{width - 4}} {b_v}"

    edition = str(ws.get("edition") or "Nova")
    ver = str(ws.get("product_version") or PRODUCT_VERSION)
    flavor = str(dossier.get("arrival_flavor") or ws.get("mode") or "fresh_birth")
    flavor_labels = {
        "greenfield": "First Wake",
        "brownfield": "Brownfield Coexistence",
        "legacy_upgrade": "Legacy Reunion Upgrade",
        "edition_upgrade": "Free -> Emergent Graduation",
        "host_join": "Multi-Host Join",
        "point_refresh": "Point Refresh",
    }
    flavor_nice = flavor_labels.get(flavor, flavor)
    rig_key = str(ws.get("novarag_rig") or "instant")
    rig_name = GEAR_DISPLAY_NAMES.get(rig_key, "Instant Local")
    rec_name = GEAR_DISPLAY_NAMES.get(str(rec.get("rig") or "instant"), str(rec.get("display_name") or "Instant Local"))
    masked_wiki = _mask_home_path(ws.get("our_wiki_dir") or ws.get("root") or "")
    pl_html = ws.get("prompt_library_html")
    pl_uri = Path(pl_html).resolve().as_uri() if isinstance(pl_html, str) and Path(pl_html).is_file() else "(not found)"

    ram = hw.get("ram_gb")
    gpu_name = (hw.get("gpu") or {}).get("name") or "CPU-only"
    hw_str = f"{hw.get('os', platform.system())} ({hw.get('arch', platform.machine())}) | {ram} GB RAM | {gpu_name}" if ram else platform.system()
    health_txt = "HEALTHY (doctor + self audit PASS)" if ws.get("healthy") else "NEEDS ATTENTION (inspect doctor/self)"

    lines = [
        tl + (b_h * (width - 2)) + tr,
        box_line(f"{edition} v{ver} -- {flavor_nice}"),
        ml + (b_h * (width - 2)) + mr,
        box_line(f"Status       : {health_txt}"),
        box_line(f"Workshop     : {masked_wiki}"),
        box_line(f"Rig Read     : {hw_str}"),
        box_line(f"Active Memory: {rig_name} (Recommended: {rec_name})"),
        box_line(f"Tool Rack    : {ws.get('prompt_archive_count', 0)} working tools | Self: {ws.get('self_nodes', 0)} nodes"),
    ]
    if flavor in ("legacy_upgrade", "edition_upgrade", "point_refresh", "host_join"):
        seal = (
            f"Preserved: {pres.get('worldline_episodes', 0)} Worldline | "
            f"{pres.get('edited_wiki_notes', 0)} edited Wiki | Rollback saved"
        )
        lines.append(box_line(f"Continuity   : {seal}"))
    lines.extend(
        [
            bl + (b_h * (width - 2)) + br,
            f"Permanent Prompt Library: {pl_uri}",
        ]
    )
    rendered = "\n".join(lines) + "\n"
    return c("36", rendered) if use_color and ws.get("healthy") else rendered


def command_configure(args: argparse.Namespace) -> int:
    """Fast transactional partial-patch updater for settled/declined onboarding choices."""
    t0 = time.perf_counter()
    root, values, paths = load_configured_root(args.root)
    raw_ans = args.answers.strip()
    if raw_ans.startswith("{"):
        ans_obj = json.loads(raw_ans)
    else:
        ans_obj = read_json(Path(raw_ans).expanduser().resolve(strict=False))
    if not isinstance(ans_obj, dict):
        raise NovaEstateError("--answers must decode to a JSON object")

    existing_ws = _read_json_optional(paths["wake_state"]) or {
        "schema": WAKE_STATE_SCHEMA,
        "product_version": PRODUCT_VERSION,
        "edition": "Nova Emergent" if is_emergent_edition() else "Nova Free",
        "mode": "upgrade_or_refresh",
        "root": str(root),
        "our_wiki_dir": (root / "Our Wiki").as_posix(),
        "healthy": True,
    }
    flavor = str((existing_ws.get("arrival_dossier") or {}).get("arrival_flavor") or existing_ws.get("mode") or "point_refresh")
    progress = _default_onboarding_progress(existing_ws, flavor)

    applied, errors = _apply_wake_answers(root, values, ans_obj, progress=progress)

    harness, hook_support = _detect_active_harness()
    wired_hosts = _merge_wired_hosts(existing_ws, harness, hook_support, extra_hosts=ans_obj.get("wired_hosts"))

    # Refresh memory-rig summary from disk truth
    nr_mod = _load_novarag_module()
    rig_cfg = nr_mod.load_memory_rig(root)

    updated_ws = dict(existing_ws)
    updated_ws["schema"] = WAKE_STATE_SCHEMA
    updated_ws["product_version"] = PRODUCT_VERSION
    updated_ws["updated_at"] = utc_now()
    updated_ws["wired_hosts"] = wired_hosts
    updated_ws["onboarding_progress"] = progress
    updated_ws["day7_milestone_status"] = progress["day7_milestone_status"]
    updated_ws["novarag_rig"] = rig_cfg.get("active_rig", "instant")
    updated_ws["memory_rig_summary"] = {
        "active_gear": rig_cfg.get("active_gear", "instant"),
        "desired_gear": rig_cfg.get("desired_gear", "instant"),
        "display_name": GEAR_DISPLAY_NAMES.get(str(rig_cfg.get("active_gear") or "instant"), "Instant Local"),
        "status": rig_cfg.get("status", "active"),
        "provider": rig_cfg.get("provider", "instant"),
        "model": rig_cfg.get("model", "fts5-relational"),
    }
    if isinstance(ans_obj.get("handoff_summary"), str):
        updated_ws["handoff_summary"] = ans_obj["handoff_summary"].strip()[:600]
    updated_ws["applied_answers"] = {**(existing_ws.get("applied_answers") or {}), **applied}
    updated_ws["open_questions"] = _collect_open_questions(root, values, updated_ws)

    # Refresh pending_automation_intents from trance state if present
    tstate_path = root / "memory" / "trance" / "state.json"
    if tstate_path.is_file():
        tstate_obj = _read_json_optional(tstate_path)
        if isinstance(tstate_obj, dict) and isinstance(tstate_obj.get("pending_automation_intents"), list):
            updated_ws["pending_automation_intents"] = [str(x) for x in tstate_obj["pending_automation_intents"]]

    atomic_json(paths["wake_state"], updated_ws)
    elapsed_ms = round((time.perf_counter() - t0) * 1000.0, 2)
    ok = len(errors) == 0
    emit(
        {
            "format": "nova-estate-configure/v1",
            "ok": ok,
            "errors": errors,
            "applied_answers": applied,
            "wake_state": updated_ws,
            "elapsed_ms": elapsed_ms,
        }
    )
    return 0 if ok else 2


def command_wake(args: argparse.Namespace) -> int:
    """Resumable First-Wake / Upgrade orchestrator with live nova-wake-event/v1 telemetry."""
    require_windows_environment_flag_supported(args.apply_user_environment)
    root = normalize_root(args.root)
    # Trap 2: Refuse accidental Free-over-Emergent downgrade BEFORE snapshot or any write!
    _assert_no_edition_downgrade(root)
    paths = layout(root)
    events_file = Path(args.events_file).expanduser().resolve(strict=False) if args.events_file else None
    event_log: list[dict[str, Any]] = []
    edition = "Nova Emergent" if is_emergent_edition() else "Nova Free"

    existing_ws = _read_json_optional(paths["wake_state"])
    recon_dossier = _build_recon_payload(root, explicit_root=root if args.root else None)
    flavor = recon_dossier["arrival_flavor"]
    pre_status = status_payload(root, root_source=root_selection_source(args.root))
    mode = "fresh_birth" if not paths["registry"].is_file() else "upgrade_or_refresh"

    _emit_wake_event(
        phase="waking",
        beat="hello",
        progress=0.08,
        caption=(
            f"Mmm… big stretch. Coming down the stairs—let's turn the lights on for {edition} v{PRODUCT_VERSION}."
            if mode == "fresh_birth"
            else f"Back on the balcony—waking up {edition} v{PRODUCT_VERSION} and keeping every note you wrote intact."
        ),
        metrics={"edition": edition, "version": PRODUCT_VERSION, "mode": mode, "arrival_flavor": flavor, "root": _mask_home_path(root)},
        events_file=events_file,
        stream=args.stream_events,
        log=event_log,
    )

    snapshot_dir: str | None = None
    if mode == "upgrade_or_refresh":
        snapshot_dir = _snapshot_estate_metadata(root, paths)
        _emit_wake_event(
            phase="snapshotting",
            beat="focus",
            progress=0.18,
            caption="Saved a rollback snapshot of your existing estate metadata before touching a thing.",
            metrics={"snapshot_dir": _mask_home_path(snapshot_dir)},
            events_file=events_file,
            stream=args.stream_events,
            log=event_log,
        )

    # Incorporating / initializing or upgrading the estate transactionally via subprocess to reuse exact guarantees
    _emit_wake_event(
        phase="incorporating",
        beat="curious",
        progress=0.35,
        caption=(
            "Warming up the library alcove—setting out your wiki, craft defaults, and working tool rack."
            if mode == "fresh_birth"
            else "Merging new shelves beside your existing notes and memories without touching a single word you wrote."
        ),
        metrics={"prior_state": pre_status.get("state")},
        events_file=events_file,
        stream=args.stream_events,
        log=event_log,
    )

    self_script = Path(__file__).resolve()
    if mode == "fresh_birth":
        init_cmd = [sys.executable, "-B", "-X", "utf8", str(self_script), "init", "--root", str(root), "--user", args.user]
        if args.apply_user_environment:
            init_cmd.append("--apply-user-environment")
        code, estate_receipt, stderr = run_json(init_cmd, env=_bootstrap_environment())
        init_ok = code == 0 or (isinstance(estate_receipt, dict) and bool(estate_receipt.get("environment_error")))
        if not init_ok:
            _emit_wake_event(
                phase="incorporating",
                beat="oops",
                progress=0.35,
                caption="Estate initialization hit a snag.",
                metrics={"error": stderr or estate_receipt},
                events_file=events_file,
                stream=args.stream_events,
                log=event_log,
            )
            raise NovaEstateError(f"Wake initialization failed: {stderr or estate_receipt}")
    else:
        upg_cmd = [sys.executable, "-B", "-X", "utf8", str(self_script), "upgrade", "--root", str(root)]
        if args.apply_user_environment:
            upg_cmd.append("--apply-user-environment")
        code, estate_receipt, stderr = run_json(upg_cmd, env=_bootstrap_environment())
        upg_ok = code == 0 or (isinstance(estate_receipt, dict) and bool(estate_receipt.get("environment_error")))
        if not upg_ok:
            _emit_wake_event(
                phase="incorporating",
                beat="oops",
                progress=0.35,
                caption="Estate upgrade hit a snag; rollback snapshot preserved.",
                metrics={"error": stderr or estate_receipt, "snapshot_dir": _mask_home_path(snapshot_dir)},
                events_file=events_file,
                stream=args.stream_events,
                log=event_log,
            )
            raise NovaEstateError(f"Wake upgrade failed: {stderr or estate_receipt}")

    _, values, _ = load_configured_root(str(root))

    # Stretching + Indexing: run disjoint Self, Knowledge+Prompts, and Trance init concurrently
    _emit_wake_event(
        phase="stretching",
        beat="zoom",
        progress=0.55,
        caption="Checking out the drafting bench—getting my bearings on your tools, skills, and clean boundaries.",
        events_file=events_file,
        stream=args.stream_events,
        log=event_log,
    )

    def _run_knowledge_and_prompts() -> tuple[tuple[int, dict[str, Any] | None, str], tuple[int, dict[str, Any] | None, str]]:
        # Rebuild Prompt Archive FIRST (creates sources.json, updates library.sqlite3 + data.js, and indexes prompt-archive),
        # then refresh remaining collections (wiki + optional lucerna) without re-indexing prompt-archive twice!
        pa_r = _run_internal_json(
            "knowledge", ["--estate-root", str(root), "rebuild-prompts", "--update-html-data"], values
        )
        if pa_r[0] != 0 or not isinstance(pa_r[1], dict):
            return (1, None, "skipped"), pa_r
        kn_r = _run_internal_json("knowledge", ["--estate-root", str(root), "init"], values)
        return kn_r, pa_r

    with ThreadPoolExecutor(max_workers=3) as pool:
        f_self = pool.submit(_run_internal_json, "self", ["--estate-root", str(root), "init", "--json"], values)
        f_kn = pool.submit(_run_knowledge_and_prompts)
        f_tr = pool.submit(_run_internal_json, "trance", ["--estate-root", str(root), "init"], values)
        self_code, self_receipt, self_err = f_self.result()
        (kn_code, kn_receipt, kn_err), (pa_code, pa_receipt, pa_err) = f_kn.result()
        tr_code, tr_receipt, tr_err = f_tr.result()

    if self_code != 0 or not isinstance(self_receipt, dict):
        raise NovaEstateError(f"Self stretch failed: {self_err or self_receipt}")
    if kn_code != 0 or not isinstance(kn_receipt, dict):
        raise NovaEstateError(f"Knowledge indexing failed: {kn_err or kn_receipt}")
    if pa_code != 0 or not isinstance(pa_receipt, dict):
        raise NovaEstateError(f"Prompt Archive rebuild failed: {pa_err or pa_receipt}")
    if tr_code != 0 or not isinstance(tr_receipt, dict):
        raise NovaEstateError(f"Trance initialization failed: {tr_err or tr_receipt}")

    _emit_wake_event(
        phase="indexing",
        beat="focus",
        progress=0.74,
        caption="Got my bearings on your rig—racking the Prompt Archive and waking up search and memory.",
        metrics={"self_nodes": self_receipt.get("node_count"), "self_edges": self_receipt.get("edge_count")},
        events_file=events_file,
        stream=args.stream_events,
        log=event_log,
    )

    # Single-pass NovaRAG compile + instant sync in-process (avoids extra Python spawn)
    nr_mod = _load_novarag_module()
    try:
        nr_sync_receipt = nr_mod.sync_estate(
            root,
            rig_override="instant" if mode == "fresh_birth" else None,
            skip_compile=False,
        )
        nr_comp_receipt = nr_sync_receipt.get("compile") or {"ok": True}
    except Exception as exc:
        raise NovaEstateError(f"NovaRAG sync failed: {exc}") from exc

    # Apply human boundary answers if provided (partial-patch, zero clobber)
    progress = _default_onboarding_progress(existing_ws, flavor)
    applied_answers: dict[str, Any] = {}
    answer_errors: list[str] = []
    if args.apply_answers:
        raw_ans = args.apply_answers.strip()
        if raw_ans.startswith("{"):
            ans_obj = json.loads(raw_ans)
        else:
            ans_obj = read_json(Path(raw_ans).expanduser().resolve(strict=False))
        if isinstance(ans_obj, dict):
            applied_answers, answer_errors = _apply_wake_answers(root, values, ans_obj, progress=progress)

    # Verifying: in-process parallel doctor + self audit concurrently
    _emit_wake_event(
        phase="verifying",
        beat="review",
        progress=0.88,
        caption="Quick walk-around under the observatory arch—verifying every wire before I hand you the keys.",
        events_file=events_file,
        stream=args.stream_events,
        log=event_log,
    )
    with ThreadPoolExecutor(max_workers=2) as pool:
        f_doc = pool.submit(_build_doctor_payload, root, values)
        f_aud = pool.submit(_run_internal_json, "self", ["--estate-root", str(root), "audit"], values)
        doc_receipt, doc_ok = f_doc.result()
        doc_code = 0 if doc_ok else 2
        audit_code, audit_receipt, _ = f_aud.result()

    temp_ws_for_q = {"onboarding_progress": progress}
    open_questions = _collect_open_questions(root, values, temp_ws_for_q)
    if open_questions:
        _emit_wake_event(
            phase="asking",
            beat="waiting",
            progress=0.95,
            caption=f"Lights are on! Ready to finish tailoring in chat ({len(open_questions)} quick preference(s) left).",
            metrics={"open_question_ids": [q["id"] for q in open_questions]},
            events_file=events_file,
            stream=args.stream_events,
            log=event_log,
        )

    wake_completed_at = utc_now()
    healthy = bool(
        doc_code == 0
        and isinstance(doc_receipt, dict)
        and doc_receipt.get("healthy")
        and audit_code == 0
        and isinstance(audit_receipt, dict)
        and audit_receipt.get("healthy")
        and not answer_errors
    )
    pending_intents: list[str] = []
    tstate_path = root / "memory" / "trance" / "state.json"
    if tstate_path.is_file():
        tstate_obj = _read_json_optional(tstate_path)
        if isinstance(tstate_obj, dict) and isinstance(tstate_obj.get("pending_automation_intents"), list):
            pending_intents = [str(x) for x in tstate_obj["pending_automation_intents"]]
    prompt_lib_html = root / "Our Wiki" / "Attachments" / "Prompt Library" / "index.html"
    nr_mod = _load_novarag_module()
    rig_cfg = nr_mod.load_memory_rig(root)
    active_rig = str(rig_cfg.get("active_rig") or nr_sync_receipt.get("active_rig") or "instant")
    wired_hosts = _merge_wired_hosts(
        existing_ws,
        recon_dossier["active_harness"],
        recon_dossier["hook_support"],
    )
    compact_dossier = {
        "schema": recon_dossier["schema"],
        "arrival_flavor": flavor,
        "active_harness": recon_dossier["active_harness"],
        "hook_support": recon_dossier["hook_support"],
        "hardware": recon_dossier["hardware"],
        "ollama": {
            "state": recon_dossier["ollama"].get("state"),
            "has_target_model": recon_dossier["ollama"].get("has_target_model"),
        },
        "recommendation": recon_dossier["recommendation"],
        "unstable_package_path": recon_dossier["unstable_package_path"],
        "superseded_embedding_model": recon_dossier["superseded_embedding_model"],
        "preservation_preview": recon_dossier["preservation_preview"],
        "rollback_dir": _mask_home_path(snapshot_dir) if snapshot_dir else None,
        "what_i_checked": recon_dossier["what_i_checked"],
    }
    handoff_summary = (
        f"{edition} v{PRODUCT_VERSION} awake ({flavor}) with {GEAR_DISPLAY_NAMES.get(active_rig, 'Instant Local')} memory "
        f"and {pa_receipt.get('count', 0)} Prompt Archive tools."
    )
    wake_state = {
        "schema": WAKE_STATE_SCHEMA,
        "product_version": PRODUCT_VERSION,
        "edition": edition,
        "mode": mode,
        "root": str(root),
        "our_wiki_dir": (root / "Our Wiki").as_posix(),
        "prompt_library_html": prompt_lib_html.as_posix() if prompt_lib_html.is_file() else None,
        "wake_completed_at": wake_completed_at,
        "healthy": healthy,
        "snapshot_dir": snapshot_dir,
        "self_nodes": self_receipt.get("node_count"),
        "self_edges": self_receipt.get("edge_count"),
        "prompt_archive_count": pa_receipt.get("count") if isinstance(pa_receipt, dict) else None,
        "novarag_clusters": (
            (nr_sync_receipt.get("shards") or {}).get("ordinary", {}).get("cluster_count")
            if isinstance(nr_sync_receipt, dict)
            else None
        ),
        "novarag_rig": active_rig,
        "memory_rig_summary": {
            "active_gear": rig_cfg.get("active_gear", active_rig),
            "desired_gear": rig_cfg.get("desired_gear", active_rig),
            "display_name": GEAR_DISPLAY_NAMES.get(active_rig, "Instant Local"),
            "status": rig_cfg.get("status", "active"),
            "provider": rig_cfg.get("provider", active_rig),
            "model": rig_cfg.get("model", "fts5-relational"),
        },
        "arrival_dossier": compact_dossier,
        "wired_hosts": wired_hosts,
        "onboarding_progress": progress,
        "day7_milestone_status": progress["day7_milestone_status"],
        "handoff_summary": handoff_summary,
        "open_questions": open_questions,
        "applied_answers": applied_answers,
        "answer_errors": answer_errors,
        "pending_automation_intents": pending_intents,
    }
    atomic_json(paths["wake_state"], wake_state)

    _emit_wake_event(
        phase="ready",
        beat="celebrate" if healthy else "oops",
        progress=1.0,
        caption=(
            f"Lights are on, shelves are stocked, and I didn't break a stick of your furniture. {edition} v{PRODUCT_VERSION} is yours."
            if healthy
            else "Awake with a health warning—pop open 'Under the hood' to inspect the exact diagnostic receipt."
        ),
        metrics={"healthy": healthy, "open_question_count": len(open_questions)},
        events_file=events_file,
        stream=args.stream_events,
        log=event_log,
    )

    payload = {
        "format": "nova-estate-wake/v1",
        "wake_state": wake_state,
        "estate_receipt": estate_receipt,
        "self_refresh": self_receipt,
        "knowledge_init": kn_receipt,
        "prompt_archive_rebuild": pa_receipt,
        "trance_init": tr_receipt,
        "novarag_compile": nr_comp_receipt,
        "novarag_sync": nr_sync_receipt,
        "doctor_healthy": bool(isinstance(doc_receipt, dict) and doc_receipt.get("healthy")),
        "self_audit_healthy": bool(isinstance(audit_receipt, dict) and audit_receipt.get("healthy")),
        "self_audit_broken": audit_receipt.get("broken_pointers", []) if isinstance(audit_receipt, dict) else None,
        "events_count": len(event_log),
        "events_file": str(events_file) if events_file else None,
    }
    use_terminal = getattr(args, "ui", "json") == "terminal" and not getattr(args, "as_json", False)
    if use_terminal:
        if sys.stdout is not None:
            sys.stdout.write(_render_wake_terminal(payload))
            sys.stdout.flush()
    else:
        emit(payload)
    return 0 if healthy else 2


def _read_note_preview(path: Path, max_lines: int = 20) -> dict[str, Any]:
    if not path.is_file():
        return {"present": False, "path": path.as_posix()}
    try:
        lines = [ln.strip() for ln in path.read_text(encoding="utf-8", errors="replace").splitlines()]
    except OSError:
        return {"present": False, "path": path.as_posix()}
    non_empty = [ln for ln in lines if ln and not ln.startswith("<!--")]
    return {
        "present": True,
        "path": path.as_posix(),
        "preview": "\n".join(non_empty[:max_lines])[:900],
    }


def command_orient(args: argparse.Namespace) -> int:
    """Fast read-only arrival check across Worldline, Our Wiki, Knowledge, and Self."""
    root, values, _ = load_configured_root(args.root)
    limit = max(1, min(int(args.limit), 25))
    topic = " ".join(args.topic or []).strip()
    errors: list[dict[str, Any]] = []

    wl_code, wl_res, wl_err = _run_internal_json("worldline", ["browse", "--page-size", str(limit)], values)
    recent_episodes: list[dict[str, Any]] = []
    if wl_code == 0 and isinstance(wl_res, dict):
        for ep in wl_res.get("entries", [])[:limit]:
            if isinstance(ep, dict):
                recent_episodes.append(
                    {
                        "id": ep.get("id"),
                        "occurred_at": ep.get("occurred_at"),
                        "title": ep.get("title"),
                        "topics": ep.get("topics", []),
                    }
                )
    else:
        errors.append(
            {
                "subsystem": "worldline",
                "exit_code": wl_code,
                "error": (wl_err or str(wl_res or "Worldline browse failed")).strip()[:300],
            }
        )

    self_code, self_res, self_err = _run_internal_json("self", ["--estate-root", str(root), "audit"], values)
    if isinstance(self_res, dict) and self_code in (0, 2):
        self_summary: dict[str, Any] = {
            "healthy": bool(self_res.get("healthy")),
            "node_count": self_res.get("node_count"),
            "paths_checked": self_res.get("paths_checked"),
            "broken_count": len(self_res.get("broken_pointers") or []),
            "unmapped_count": len(self_res.get("unmapped_skill_roots") or []),
            "unindexed_count": len(self_res.get("unindexed_skill_roots") or []),
            "exit_code": self_code,
        }
    else:
        err_msg = (self_err or str(self_res or "Self audit failed")).strip()[:300]
        self_summary = {
            "healthy": False,
            "node_count": None,
            "paths_checked": 0,
            "broken_count": None,
            "unmapped_count": None,
            "unindexed_count": None,
            "exit_code": self_code,
            "error": err_msg,
        }
        errors.append({"subsystem": "self", "exit_code": self_code, "error": err_msg})

    topic_hits: list[dict[str, Any]] = []
    if topic:
        k_code, k_res, k_err = _run_internal_json(
            "knowledge", ["--estate-root", str(root), "search", topic, "--limit", str(limit), "--json"], values
        )
        if k_code == 0 and isinstance(k_res, dict):
            for h in k_res.get("hits", [])[:limit]:
                if isinstance(h, dict):
                    topic_hits.append(
                        {
                            "collection": h.get("collection"),
                            "title": h.get("title"),
                            "heading": h.get("heading"),
                            "path": h.get("path"),
                            "snippet": (h.get("snippet") or "")[:200],
                        }
                    )
        else:
            errors.append(
                {
                    "subsystem": "knowledge",
                    "exit_code": k_code,
                    "error": (k_err or str(k_res or "Knowledge search failed")).strip()[:300],
                }
            )

    wiki_notes = root / "Our Wiki" / "Notes"

    # Best-effort orient session counter in derived/orient-telemetry.json (outside Our Wiki/memory/estate; fail-open)
    orient_sessions = 1
    tel_path = root / "derived" / "orient-telemetry.json"
    try:
        prev_tel = _read_json_optional(tel_path) or {}
        orient_sessions = int(prev_tel.get("orient_sessions") or 0) + 1
        atomic_json(
            tel_path,
            {
                "schema": "nova-orient-telemetry/v1",
                "orient_sessions": orient_sessions,
                "last_orient_at": utc_now(),
            },
        )
    except OSError:
        pass

    # Earned Day-7 Milestone Evaluator (pure stdlib, zero tokens, starter-wiki hash-clean)
    ws_obj = _read_json_optional(root / "estate" / "wake-state.json") or {}
    prog_obj = ws_obj.get("onboarding_progress") if isinstance(ws_obj.get("onboarding_progress"), dict) else {}
    day7_status = str(ws_obj.get("day7_milestone_status") or prog_obj.get("day7_milestone_status") or "unoffered")
    if day7_status not in VALID_DAY7_STATUSES:
        day7_status = "unoffered"

    wl_mode = "unknown"
    pol_code, pol_rec, _ = _run_internal_json("worldline", ["policy"], values)
    if pol_code == 0 and isinstance(pol_rec, dict):
        pol_inner = pol_rec.get("policy") if isinstance(pol_rec.get("policy"), dict) else {}
        cand_mode = pol_rec.get("mode") or pol_inner.get("mode")
        if cand_mode in ("ordinary", "off"):
            wl_mode = str(cand_mode)

    genuine_worldline_count = _count_worldline_episodes_readonly(root)
    edited_wiki_count = _count_edited_wiki_notes(root)
    days_since_wake = 0.0
    wake_ts = str(ws_obj.get("wake_completed_at") or "").strip()
    if wake_ts:
        try:
            dt_wake = datetime.fromisoformat(wake_ts.replace("Z", "+00:00"))
            days_since_wake = max(0.0, (datetime.now(timezone.utc) - dt_wake).total_seconds() / 86400.0)
        except ValueError:
            days_since_wake = 0.0

    milestone_ready: str | None = None
    if day7_status == "unoffered":
        if wl_mode == "ordinary":
            if genuine_worldline_count >= 5 or (
                days_since_wake >= 7.0
                and orient_sessions >= 3
                and (genuine_worldline_count >= 1 or edited_wiki_count >= 1)
            ):
                milestone_ready = "first_trance_and_backup"
        elif wl_mode == "off" and edited_wiki_count >= 3:
            milestone_ready = "wiki_backup_only"

    # Bounded <=30 ms fail-open organ freshness check (`Q-10`, `ARCH2-07`), strictly respecting `_detect_native_novarag`
    organ_freshness: dict[str, Any] = {
        "checked": 0,
        "drifted_organs": [],
        "detached_organs": [],
        "auto_refreshed": False,
        "notice": None,
        "elapsed_ms": 0.0,
    }
    try:
        scripts_dir = str(Path(__file__).resolve().parent)
        if scripts_dir not in sys.path:
            sys.path.insert(0, scripts_dir)
        import novarag_organs as nro  # noqa: WPS433

        fr = nro.check_organs_freshness(root, wall_budget_ms=30.0)
        drifted_o = list(fr.get("drifted_organs") or [])
        detached_o = list(fr.get("detached_organs") or [])
        organ_freshness["checked"] = int(fr.get("checked") or 0)
        organ_freshness["drifted_organs"] = drifted_o
        organ_freshness["detached_organs"] = detached_o
        organ_freshness["budget_exhausted"] = bool(fr.get("budget_exhausted", False))
        organ_freshness["elapsed_ms"] = float(fr.get("elapsed_ms") or 0.0)

        has_native_cli = (root / "integrations" / "novarag" / "novarag.py").is_file()
        rig_doc = _read_json_optional(root / "estate" / "memory-rig.json") or {}
        active_rig = str(rig_doc.get("active_rig") or "instant").strip().lower()
        if drifted_o:
            if (not has_native_cli) and active_rig in ("instant", "gear2"):
                # Portable `<1 s` instant rig ONLY: auto-refresh incrementally! NEVER run portable sync on a sovereign native estate!
                import novarag_engine as nre  # noqa: WPS433

                nre.sync_estate(root)
                organ_freshness["auto_refreshed"] = True
                organ_freshness["notice"] = f"[auto-refreshed drifted organs: {', '.join(drifted_o)}]"
            else:
                organ_freshness["notice"] = f"[drifted: {', '.join(drifted_o)} — run novarag sync]"
    except Exception:
        pass

    payload = {
        "format": "nova-estate-orient/v1",
        "root": str(root),
        "topic": topic or None,
        "recent_worldline": recent_episodes,
        "self": self_summary,
        "standing_holds": _extract_standing_holds(wiki_notes / "Standing Decisions and Holds.md"),
        "master_schedule": _extract_master_schedule(wiki_notes / "Master Automation and Task Schedule.md"),
        "novarag_organs": organ_freshness,
        "milestone_ready": milestone_ready,
        "day7_milestone": {
            "status": day7_status,
            "milestone_ready": milestone_ready,
            "worldline_capture": wl_mode,
            "genuine_worldline_count": genuine_worldline_count,
            "edited_wiki_count": edited_wiki_count,
            "orient_sessions": orient_sessions,
            "days_since_wake": round(days_since_wake, 2),
        },
        "topic_hits": topic_hits,
        "errors": errors,
    }
    emit(payload)
    return 0 if not errors else 2


def command_mark(args: argparse.Namespace) -> int:
    """Record a concise one-line Worldline foothold while strictly honoring capture policy."""
    root, values, _ = load_configured_root(args.root)
    raw_title = " ".join(args.title.split()).strip()
    if not raw_title:
        raise NovaEstateError("Worldline mark title cannot be empty")
    title = raw_title[:177] + "..." if len(raw_title) > 180 else raw_title

    locator = (args.source or "").strip() or (root / "Our Wiki" / "Home.md").as_posix()
    slug = re.sub(r"[^a-z0-9]+", "-", title.lower()).strip("-")[:44] or "note"
    today_tag = datetime.now(timezone.utc).strftime("%Y-%m-%d")
    short_hash = hashlib.sha256((title + "\0" + locator).encode("utf-8")).hexdigest()[:8]
    event_key = (args.event_key or "").strip() or f"{today_tag}-{slug}-{short_hash}"

    cmd_args = [
        "capture",
        "--title",
        title,
        "--source",
        locator,
        "--current",
        "--kind",
        args.kind,
        "--capture-mode",
        args.capture_mode,
        "--event-key",
        event_key,
    ]
    if args.authority:
        cmd_args.extend(["--authority", args.authority])
    for t in args.topic or []:
        t_clean = t.strip()
        if t_clean:
            cmd_args.extend(["--topic", t_clean[:80]])

    code, receipt, err = _run_internal_json("worldline", cmd_args, values)
    if code != 0:
        detail = receipt if isinstance(receipt, dict) else (err or "Worldline capture declined or failed")
        return fail("worldline_mark_failed", "Worldline mark was not committed", detail=detail)
    emit(
        {
            "format": "nova-estate-mark/v1",
            "root": str(root),
            "event_key": event_key,
            "receipt": receipt,
        }
    )
    return 0


def command_backup_wiki(args: argparse.Namespace) -> int:
    """Create a SHA-256 verified ZIP snapshot of Our Wiki (and optionally memory/) outside the vault."""
    root = normalize_root(args.root)
    wiki_root = root / "Our Wiki"
    if not wiki_root.is_dir():
        raise NovaEstateError(f"Our Wiki folder not found under estate root: {wiki_root}")
    _assert_no_link_or_reparse(wiki_root, "Our Wiki")

    dest_lexical = _lexical_absolute(
        Path(args.dest).expanduser()
        if args.dest
        else (root / "recovery" / "our-wiki" / "snapshots")
    )
    _assert_no_link_or_reparse(dest_lexical, "Backup destination")
    dest_dir = dest_lexical.resolve(strict=False)
    wiki_resolved = wiki_root.resolve(strict=False)
    dest_resolved = dest_dir
    if dest_resolved == wiki_resolved or wiki_resolved in dest_resolved.parents:
        raise NovaEstateError("Backup destination must be outside Our Wiki")

    sources: list[tuple[str, Path]] = [("Our Wiki", wiki_root)]
    if args.include_memory:
        for rel in ("memory", "estate"):
            cand = root / rel
            if cand.is_dir():
                _assert_no_link_or_reparse(cand, f"Estate {rel}")
                cand_resolved = cand.resolve(strict=False)
                if dest_resolved == cand_resolved or cand_resolved in dest_resolved.parents:
                    raise NovaEstateError(f"Backup destination must be outside {cand}")
                sources.append((rel, cand))

    dest_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    prefix = "Nova-Estate-Backup-" if args.include_memory else "Our-Wiki-"
    zip_path = dest_dir / f"{prefix}{stamp}-{secrets.token_hex(4)}.zip"
    partial_path = zip_path.with_name(zip_path.name + ".partial")
    skip_dirs = {".git", ".trash", "cache", ".cache", "caches", "__pycache__", "local-secrets"}
    expected_hashes: dict[str, str] = {}

    try:
        with zipfile.ZipFile(partial_path, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=6) as zout:
            for arc_prefix, src_root in sources:
                pending = [src_root]
                while pending:
                    cur = pending.pop()
                    for entry in sorted(os.scandir(cur), key=lambda e: e.name):
                        ep = Path(entry.path)
                        st = entry.stat(follow_symlinks=False)
                        if stat.S_ISLNK(st.st_mode) or (getattr(st, "st_file_attributes", 0) & REPARSE_ATTRIBUTE):
                            continue
                        if stat.S_ISDIR(st.st_mode):
                            if entry.name not in skip_dirs:
                                pending.append(ep)
                            continue
                        if not stat.S_ISREG(st.st_mode):
                            continue
                        rel = ep.relative_to(src_root).as_posix()
                        arcname = f"{arc_prefix}/{rel}" if len(sources) > 1 else rel
                        raw = ep.read_bytes()
                        expected_hashes[arcname] = hashlib.sha256(raw).hexdigest()
                        zout.writestr(arcname, raw)

        with zipfile.ZipFile(partial_path, "r") as zin:
            infos = zin.infolist()
            if len(infos) != len(expected_hashes):
                raise NovaEstateError("Snapshot entry-count verification failed")
            for info in infos:
                actual = hashlib.sha256(zin.read(info.filename)).hexdigest()
                if expected_hashes.get(info.filename) != actual:
                    raise NovaEstateError(f"Snapshot SHA-256 verification failed for {info.filename}")

        os.replace(partial_path, zip_path)
    except BaseException:
        if partial_path.exists():
            try:
                partial_path.unlink()
            except OSError:
                pass
        raise

    archive_bytes = zip_path.read_bytes()
    emit(
        {
            "format": "nova-estate-backup/v1",
            "root": str(root),
            "archive_path": str(zip_path),
            "archive_sha256": hashlib.sha256(archive_bytes).hexdigest(),
            "bytes": len(archive_bytes),
            "file_count": len(expected_hashes),
            "include_memory": bool(args.include_memory),
            "verified": True,
        }
    )
    return 0


def command_recon(args: argparse.Namespace) -> int:
    """In-process read-only passive hardware, host & arrival-flavor recon (nova-recon/v1, <250ms target)."""
    root = normalize_root(args.root)
    pkg_root = Path(args.package_root).expanduser().resolve(strict=False) if getattr(args, "package_root", None) else None
    payload = _build_recon_payload(
        root,
        explicit_root=root if args.root else None,
        package_root=pkg_root,
        ollama_url=args.ollama_url,
    )
    emit(payload)
    return 0


def command_memory(args: argparse.Namespace) -> int:
    """Delegate portable Memory Rig management (status|recommend|switch|test|set-key) to novarag_engine.py."""
    root = normalize_root(args.root)
    forwarded = list(args.service_args)
    if forwarded and forwarded[0] == "--":
        forwarded = forwarded[1:]
    if _has_owned_option(forwarded, ("--estate-root",)):
        raise NovaEstateError("memory estate root is supplied by Nova Operations via --root and must not be overridden")
    env = _bootstrap_environment()
    env["NOVA_DATA_ROOT"] = str(root)
    completed = subprocess.run(
        service_command("novarag", ["--estate-root", str(root), "memory", *forwarded]),
        env=env,
        check=False,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return int(completed.returncode)


def parser() -> argparse.ArgumentParser:
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)
    for name, function in (("plan", command_plan), ("status", command_status)):
        item = commands.add_parser(name)
        item.add_argument("--root")
        item.set_defaults(function=function)

    init = commands.add_parser("init")
    init.add_argument("--root", required=True)
    init.add_argument("--user", default="local-user")
    init.add_argument("--apply-user-environment", action="store_true")
    init.set_defaults(function=command_init)

    upgrade = commands.add_parser("upgrade")
    upgrade.add_argument("--root")
    upgrade.add_argument("--apply-user-environment", action="store_true")
    upgrade.set_defaults(function=command_upgrade)

    doctor = commands.add_parser("doctor")
    doctor.add_argument("--root")
    doctor.add_argument("--cognitive", action="store_true", help="Also run 5 fast local cognitive courtroom health checks")
    doctor.set_defaults(function=command_doctor)

    hook = commands.add_parser("hook", help="Inspect, opt-in install (with backup), or smoke-test the Soft-Eyes PreInvocation hook")
    hook.add_argument("hook_action", choices=("status", "install", "test"))
    hook.add_argument("--root")
    hook.add_argument("--harness", choices=("antigravity", "codex", "claude-code", "gemini-cli"), default="antigravity")
    hook.add_argument("--audience", choices=("off_prem", "local"), default="off_prem")
    hook.set_defaults(function=command_hook)

    wake = commands.add_parser(
        "wake",
        help="Resumable First-Wake / Upgrade orchestrator with live nova-wake-event/v1 telemetry",
    )
    wake.add_argument("--root")
    wake.add_argument("--user", default="local-user")
    wake.add_argument("--events-file", help="Append typed nova-wake-event/v1 NDJSON events for live animation/UI")
    wake.add_argument("--stream-events", action="store_true", help="Stream nova-wake-event/v1 NDJSON lines to stderr")
    wake.add_argument("--apply-answers", help="JSON string or file path with user boundary choices")
    wake.add_argument("--apply-user-environment", action="store_true")
    wake.add_argument("--ui", choices=("json", "terminal"), default="json", help="Output presentation mode (default: json)")
    wake.add_argument("--json", action="store_true", dest="as_json", help="Emit JSON output even when --ui terminal is set")
    wake.set_defaults(function=command_wake)

    configure = commands.add_parser(
        "configure",
        help="Fast transactional partial-patch updater for onboarding preferences, memory rig, and boundary mounts",
    )
    configure.add_argument("--root")
    configure.add_argument("--answers", required=True, help="JSON string or file path with explicit partial-patch fields")
    configure.set_defaults(function=command_configure)

    orient = commands.add_parser("orient", help="Fast read-only arrival check across Worldline, Our Wiki, Knowledge, and Self")
    orient.add_argument("topic", nargs="*", help="Optional topic words to search across Knowledge")
    orient.add_argument("--root")
    orient.add_argument("--limit", type=int, default=6)
    orient.set_defaults(function=command_orient)

    mark = commands.add_parser("mark", help="Record a concise one-line Worldline foothold while honoring capture policy")
    mark.add_argument("title", help="Concise recognizable occurrence title (<=180 chars)")
    mark.add_argument("--root")
    mark.add_argument("--topic", action="append", default=[], help="Topic tag (repeatable)")
    mark.add_argument("--source", help="Source locator or file path (defaults to Our Wiki/Home.md)")
    mark.add_argument("--kind", default="conversation", help="Occurrence kind (default: conversation)")
    mark.add_argument("--capture-mode", choices=("routine", "explicit"), default="routine")
    mark.add_argument("--authority", help="Human authority string when --capture-mode explicit")
    mark.add_argument("--event-key", help="Optional stable idempotency key")
    mark.set_defaults(function=command_mark)

    backup = commands.add_parser("backup-wiki", help="Create a SHA-256 verified ZIP snapshot of Our Wiki (and optional memory/)")
    backup.add_argument("--root")
    backup.add_argument("--dest", help="Output directory outside the vault (default: <root>/recovery/our-wiki/snapshots)")
    backup.add_argument("--include-memory", action="store_true", help="Also include memory/ and estate/ alongside Our Wiki")
    backup.set_defaults(function=command_backup_wiki)

    recon = commands.add_parser("recon", help="Passive cross-OS hardware, host & arrival-flavor probe (nova-recon/v1)")
    recon.add_argument("--root")
    recon.add_argument("--package-root", help="Optional extracted package folder path to check for unstable locations")
    recon.add_argument("--ollama-url", help="Optional loopback Ollama endpoint override")
    recon.add_argument("--json", action="store_true")
    recon.set_defaults(function=command_recon)

    memory = commands.add_parser("memory", help="Manage portable NovaRAG Memory Rig (status|recommend|switch|test|set-key)")
    memory.add_argument("--root")
    memory.add_argument("service_args", nargs=argparse.REMAINDER)
    memory.set_defaults(function=command_memory)

    run = commands.add_parser("run", help="Run a bundled service with the exact registry selector snapshot")
    run.add_argument("--root")
    run.add_argument("service", choices=tuple(SERVICE_ENTRYPOINTS))
    run.add_argument("service_args", nargs=argparse.REMAINDER)
    run.set_defaults(function=command_run)

    worldline = commands.add_parser("worldline", help="Browse, capture or render the registry-backed autobiographical timeline")
    worldline.add_argument("--root")
    worldline.add_argument("service_args", nargs=argparse.REMAINDER)
    worldline.set_defaults(function=command_worldline)

    legacy = commands.add_parser("worldline-legacy", help="Explicit compatibility view for legacy project continuity")
    legacy.add_argument("--root")
    legacy.add_argument("--mode", choices=("resume", "status", "checkpoint", "inspect"), required=True)
    legacy.add_argument("--project", required=True)
    legacy.add_argument("--task", required=True)
    legacy.add_argument("--user", default="local-user")
    legacy.set_defaults(function=command_worldline_legacy)
    return root


def main() -> int:
    try:
        args = parser().parse_args()
        return int(args.function(args))
    except NovaEstateError as exc:
        return fail(exc.code, str(exc), detail=exc.detail)
    except OSError as exc:
        return fail("estate_io_error", str(exc))
    except KeyboardInterrupt:
        return fail("cancelled", "Operation cancelled before completion")


if __name__ == "__main__":
    # Keep redirected JSON and wake events readable on legacy Windows code pages.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8")
    raise SystemExit(main())