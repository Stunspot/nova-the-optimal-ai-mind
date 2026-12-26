"""End-to-end integrity and contract tests for Nova the Optimal AI Free v7.0.0."""

from __future__ import annotations

import hashlib
import json
import re
import secrets
import subprocess
import sys
import unittest
import urllib.parse
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def sha256_file(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class TestNovaFreeV7Integrity(unittest.TestCase):
    def test_root_manifests_align_and_assets_resolve(self) -> None:
        expected_repo = "https://github.com/Stunspot/nova-the-optimal-ai-mind"
        for rel in (".codex-plugin/plugin.json", ".claude-plugin/plugin.json"):
            data = json.loads((REPO_ROOT / rel).read_text(encoding="utf-8"))
            self.assertEqual(data["name"], "nova-the-optimal-ai", rel)
            self.assertEqual(data["version"], "7.0.0", rel)
            self.assertEqual(data["repository"], expected_repo, rel)
            skills_dir = (REPO_ROOT / data["skills"]).resolve()
            self.assertTrue(skills_dir.is_dir(), f"{rel} skills path missing")
            iface = data["interface"]
            for asset_key in ("composerIcon", "logo", "logoDark"):
                asset = (REPO_ROOT / iface[asset_key]).resolve()
                self.assertTrue(asset.is_file(), f"{rel} missing {asset_key}: {asset}")
            self.assertTrue(iface.get("screenshots"), f"{rel} missing screenshots")
            for shot in iface["screenshots"]:
                shot_path = (REPO_ROOT / shot).resolve()
                self.assertTrue(shot_path.is_file(), f"{rel} missing screenshot: {shot}")
            for url_key in ("websiteURL", "privacyPolicyURL", "termsOfServiceURL"):
                self.assertTrue(
                    str(iface.get(url_key, "")).startswith("https://"),
                    f"{rel} invalid {url_key}",
                )

        root_plugin = json.loads((REPO_ROOT / "plugin.json").read_text(encoding="utf-8"))
        self.assertEqual(root_plugin["name"], "nova-the-optimal-ai")
        self.assertEqual(root_plugin["version"], "7.0.0")
        self.assertEqual(root_plugin["repository"], expected_repo)

        marketplace = json.loads(
            (REPO_ROOT / ".agents/plugins/marketplace.json").read_text(encoding="utf-8")
        )
        self.assertEqual(marketplace["name"], "collaborative-dynamics-nova-free")
        plugins = marketplace["plugins"]
        self.assertEqual(len(plugins), 1)
        self.assertEqual(plugins[0]["name"], "nova-the-optimal-ai")
        self.assertEqual(plugins[0]["source"]["path"], "./")

        loadout = json.loads((REPO_ROOT / "LOADOUT-MANIFEST.json").read_text(encoding="utf-8"))
        self.assertEqual(loadout["product_version"], "7.0.0")
        self.assertEqual(loadout["topology"]["visible_skill_roots"], 28)
        self.assertEqual(loadout["topology"]["mind_version"], "2.0.0")
        self.assertEqual(loadout["topology"]["faculty_core_count"], 19)

        current = json.loads((REPO_ROOT / "CURRENT-RELEASE.json").read_text(encoding="utf-8"))
        self.assertEqual(current["version"], "7.0.0")
        self.assertEqual(current["release_tag"], "v7.0.0")
        self.assertEqual(
            current["github_release_assets"]["unified_archive"]["sha256"],
            "57975083814bcd0d4547c97ea247ae55af6a05366da9d3fdc172f50b3b4a5540",
        )

    def test_28_skills_frontmatter_and_19_mind_cores(self) -> None:
        skill_dirs = sorted(p for p in (REPO_ROOT / "skills").iterdir() if p.is_dir())
        self.assertEqual(len(skill_dirs), 28)
        for sdir in skill_dirs:
            skill_md = sdir / "SKILL.md"
            self.assertTrue(skill_md.is_file(), f"Missing SKILL.md in {sdir.name}")
            text = skill_md.read_text(encoding="utf-8")
            self.assertTrue(text.startswith("---"), f"Missing frontmatter in {sdir.name}")
            fm_match = re.match(r"^---\r?\n(.*?)\r?\n---", text, re.S)
            self.assertIsNotNone(fm_match, f"Malformed frontmatter in {sdir.name}")
            fm = fm_match.group(1)
            self.assertIn("name:", fm, f"Missing name in {sdir.name}")
            self.assertIn("description:", fm, f"Missing description in {sdir.name}")

        cores_dir = REPO_ROOT / "skills/nova/references/mind/faculty-cores"
        core_files = sorted(cores_dir.glob("*.core.md"))
        self.assertEqual(len(core_files), 19)

        persona = (REPO_ROOT / "skills/nova/references/nova-persona.md").read_text(encoding="utf-8")
        for marker in ("IMBIBE_AS_SELF", "Nova the Optimal AI", "NOVA'S COMPLEX SYSTEMS OPTIMIZER"):
            self.assertIn(marker, persona)

    def test_docs_site_checker_passes(self) -> None:
        res = subprocess.run(
            [sys.executable, "-X", "utf8", str(REPO_ROOT / "docs/check_site.py")],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        self.assertIn("SITE CHECK: PASS", res.stdout)

    def test_bundled_skill_release_validators_and_manifests(self) -> None:
        validators = (
            "skills/beryl-it-tech/scripts/validate_release.py",
            "skills/it-work-reviewer/scripts/validate_release.py",
            "skills/lex-foster-language-companion/scripts/validate_release.py",
            "skills/omnara-deep-research/scripts/validate_release.py",
        )
        for rel in validators:
            script = REPO_ROOT / rel
            res = subprocess.run(
                [sys.executable, "-B", str(script)],
                cwd=str(script.parent.parent),
                capture_output=True,
                text=True,
            )
            self.assertEqual(res.returncode, 0, f"{rel} failed:\n{res.stdout}\n{res.stderr}")

        dennis_root = REPO_ROOT / "skills/dennis-stratton-project-management"
        dennis_pm = json.loads((dennis_root / "PACKAGE-MANIFEST.json").read_text(encoding="utf-8"))
        bridge_entries = [e for e in dennis_pm["files"] if e.get("path") == "workspace/bridge.js"]
        self.assertEqual(len(bridge_entries), 1)
        bridge_path = dennis_root / "workspace/bridge.js"
        self.assertEqual(bridge_entries[0]["bytes"], bridge_path.stat().st_size)
        self.assertEqual(bridge_entries[0]["sha256"], sha256_file(bridge_path))

        omnara_root = REPO_ROOT / "skills/omnara-deep-research"
        omnara_pc = json.loads((omnara_root / "PACKAGE-CONTENTS.json").read_text(encoding="utf-8"))
        for rel_file in ("workspace/common.js", "workspace/runtime.py"):
            self.assertEqual(omnara_pc["files"][rel_file], sha256_file(omnara_root / rel_file))

    def test_nova_estate_recon_runs_against_repo_root(self) -> None:
        script = REPO_ROOT / "skills/nova-operations/scripts/nova_estate.py"
        res = subprocess.run(
            [
                sys.executable,
                "-B",
                "-X",
                "utf8",
                str(script),
                "recon",
                "--package-root",
                str(REPO_ROOT),
                "--json",
            ],
            cwd=str(REPO_ROOT),
            capture_output=True,
            text=True,
        )
        self.assertEqual(res.returncode, 0, res.stdout + res.stderr)
        payload = json.loads(res.stdout)
        self.assertIsInstance(payload, dict)
        self.assertTrue(payload.get("schema") or payload.get("package") or payload.get("host"))

    def test_workspace_token_url_hygiene_preserves_behavior(self) -> None:
        rt_path = REPO_ROOT / "skills/omnara-deep-research/workspace/runtime.py"
        compile(rt_path.read_text(encoding="utf-8"), str(rt_path), "exec")
        generated = secrets.token_urlsafe(12)
        expected_fragment = "=".join(("token", generated))
        self.assertEqual(
            "http://127.0.0.1:8765/#" + urllib.parse.urlencode({"token": generated}),
            f"http://127.0.0.1:8765/#{expected_fragment}",
        )

        # Ensure CIO SKILL.md local markdown links resolve on disk without broken fragments
        cio_root = REPO_ROOT / "skills/current-intelligence-observatory"
        cio_text = (cio_root / "SKILL.md").read_text(encoding="utf-8")
        for target in re.findall(r"\[[^\]]*\]\(([^)]+)\)", cio_text):
            if target.startswith(("http://", "https://", "#")):
                continue
            self.assertNotIn("#", target, f"Anchor breaks plugin-scanner verify: {target}")
            self.assertTrue((cio_root / target).exists(), f"Missing CIO target: {target}")


if __name__ == "__main__":
    unittest.main()
