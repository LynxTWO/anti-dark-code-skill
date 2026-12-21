"""Regression for real loader reuse, independent of package provenance."""
import importlib.util
import os
import sys
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest
from unittest.mock import patch

CORE = Path(__file__).resolve().parents[1]


def load(core):
    spec = importlib.util.spec_from_file_location("adc_probe_boundary", core / "scripts/adc.py")
    adc = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(adc)
    return adc


class ProbeReleaseBoundary(unittest.TestCase):
    def test_release_changes_package_but_not_probe_identity(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            core = root / "tool"
            shutil.copytree(CORE, core, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            repo = root / "project"
            repo.mkdir()
            def git(*args):
                subprocess.run(["git", "-C", str(repo), *args], check=True, capture_output=True)
            git("init", "-q")
            source = repo / "reading.py"
            source.write_text("print('reading list')\n", encoding="utf-8")
            git("add", ".")
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "-qm", "initial")
            adc = load(core)
            cal = adc.safe_calibration_dir(repo, "fixture")
            cal.mkdir(parents=True)
            saved = adc.probe_repo(repo)
            path = cal / "repo-profile.json"
            adc.write_json_atomic(path, saved)
            before = adc.core_digest(adc.managed_source_files(core))

            def check(expected, exclusions=None):
                fresh = load(core)
                with patch.object(fresh, "probe_repo", wraps=fresh.probe_repo) as probe:
                    fresh.load_or_probe(repo, exclude=exclusions)
                    self.assertEqual(probe.call_count, expected)
            check(0)
            release = core / "scripts/adc_release.py"
            message = release.read_text(encoding="utf-8")
            self.assertIn("RELEASE OK:", message)
            release.write_text(message.replace("RELEASE OK:", "TAG OK:"), encoding="utf-8")
            self.assertNotEqual(before, adc.core_digest(adc.managed_source_files(core)))
            check(0)
            check(1, ["reading.py"])
            for key in ("probe_runtime", "probe_method_sha256", "generated_by", "source_identity"):
                adc.write_json_atomic(path, {k: v for k, v in saved.items() if k != key})
                check(1)
            adc.write_json_atomic(path, {**saved, "scan": {}})
            with self.assertRaises(adc.UnknownProbeScope):
                # Use the same imported exception class and loader instance.
                adc.load_or_probe(repo)
            check(1, [])
            path.unlink()
            check(1)
            adc.write_json_atomic(path, saved)
            source.write_text("print('changed')\n", encoding="utf-8")
            check(1)
            git("restore", "reading.py")
            check(0)
            old = subprocess.check_output(["git", "-C", str(repo), "rev-parse", "HEAD"]).decode().strip()
            git("-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
                "commit", "--allow-empty", "-qm", "new revision")
            check(1)
            git("reset", "--hard", old)
            check(0)
            # Importing adc.py above ordinarily creates its own cache.
            # Exercise the CLI on a pristine copy so we can detect any write
            # by the release path, even when the outer suite did not use -B.
            cli_core = root / "cli-tool"
            shutil.copytree(CORE, cli_core, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            cli_scripts = cli_core / "scripts"
            self.assertFalse((cli_scripts / "__pycache__").exists())
            env = {k: v for k, v in os.environ.items()
                   if k not in {"PYTHONDONTWRITEBYTECODE", "PYTHONPYCACHEPREFIX"}}
            run = subprocess.run([sys.executable, str(cli_scripts / "adc.py"), "release-check",
                                  "--repo", str(repo), "--tag", "missing-tag"], env=env,
                                 text=True, capture_output=True)
            self.assertEqual(run.returncode, 1, run.stderr)
            self.assertIn("tag is not present", run.stdout)
            self.assertFalse((cli_scripts / "__pycache__").exists())
            script = core / "scripts/adc.py"
            script.write_text(script.read_text(encoding="utf-8").replace(
                'MIN_COPY_SIGNATURE_BYTES = 64', 'MIN_COPY_SIGNATURE_BYTES = 65'), encoding="utf-8")
            check(1)
