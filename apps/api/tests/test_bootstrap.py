"""Exercise the launcher with a command recorder. No daemon or real images are used."""

from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


RECORDER = """#!/usr/bin/env bash
echo "$*" >> "$CALLS"
case "$*" in
  'context inspect'*) echo "${ENDPOINT:-unix:///var/run/docker.sock}" ;;
  'compose version'*) echo "${VERSION:-2.24.0}" ;;
  'info --format'*) echo linux ;;
  'run '*'/srv/uv.lock') echo fixture ;;
  'run '*'/srv/package-lock.json') echo fixture ;;
  *'ps -q web') echo web_id ;;
  *'acceptance.py teach') if [[ -n "$FAIL_TEACH" ]]; then exit 29; fi ;;
esac
"""


class Bootstrap(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        (self.root / "apps/web").mkdir(parents=True)
        (self.root / "scripts").mkdir()
        shutil.copyfile("scripts/local.sh", self.root / "scripts/local.sh")
        recorder = self.root / "docker"
        recorder.write_text(RECORDER)
        recorder.chmod(0o700)

    def invoke(self, action, code=0, **options):
        log = self.root / "calls"
        env = dict(PATH=f"{self.root}:/usr/bin:/bin", CALLS=str(log), **options)
        result = subprocess.run(
            ["bash", "scripts/local.sh", action],
            cwd=self.root,
            env=env,
            capture_output=True,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        return log.read_text()

    def test_build_verification_restart_and_cleanup(self):
        calls = self.invoke("start")
        self.assertIn("build init web", calls)
        self.assertLess(calls.index("acceptance.py teach"), calls.index("restart api worker web"))
        self.assertLess(calls.index("acceptance.py restart"), calls.index("down --volumes"))
        self.assertLess(calls.index("down --volumes"), calls.index("acceptance.py status"))
        self.assertNotIn("hospitality_local -f docker-compose.yml down --volumes", calls)

    def test_failure_does_not_launch_live_stack(self):
        calls = self.invoke("start", code=29, FAIL_TEACH="yes")
        self.assertIn("down --volumes", calls)
        self.assertNotIn("acceptance.py status", calls)

    def test_offline_never_builds(self):
        calls = self.invoke("offline")
        self.assertNotIn(" build ", calls)
        self.assertNotIn("docker pull", calls)
        self.assertEqual(calls.count("--no-build --pull never"), 2)

    def test_reject_remote_context(self):
        calls = self.invoke("start", code=1, ENDPOINT="ssh://host.invalid")
        self.assertNotIn("build init", calls)
        self.assertNotIn("info --format", calls)

    def test_browser_is_opt_in(self):
        calls = self.invoke("browser")
        self.assertIn("--network container:web_id", calls)
        self.assertNotIn("acceptance.py teach", calls)
        self.assertIn("down --volumes", calls)
