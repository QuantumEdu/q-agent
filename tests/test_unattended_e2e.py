"""Ensure the repair drill exposes actual HTTP defects rather than mocked failures."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]


class UnattendedDrillTests(unittest.TestCase):
    def test_seed_exposes_two_real_defects_and_a_passing_control(self):
        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / 'clinic'
            shutil.copytree(ROOT / 'examples/unattended-e2e', target)
            result = subprocess.run(
                [sys.executable, '-m', 'unittest', '-v', 'test_clinic'],
                cwd=target, capture_output=True, text=True, timeout=30,
            )
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('Ran 3 tests', result.stderr)
        self.assertIn('FAILED (failures=2)', result.stderr)
        self.assertRegex(result.stderr, r'test_create .* \.\.\. ok')
        self.assertIn('AssertionError: 201 != 400', result.stderr)
        self.assertIn('AssertionError: 201 != 409', result.stderr)

    def test_shadow_replay_compares_local_http_and_persisted_bookings_with_proxy_env(self):
        result = subprocess.run(
            [sys.executable, str(ROOT / 'examples/unattended-e2e/shadow_replay.py')],
            capture_output=True, text=True, timeout=30,
            env={**os.environ, 'http_proxy': 'http://127.0.0.1:1', 'no_proxy': ''},
        )
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(json.loads(result.stdout.splitlines()[-1]), {
            'base': {'http_matches': 3, 'state_matches': 1, 'rejected_writes': 2},
            'candidate': {'http_matches': 5, 'state_matches': 5, 'rejected_writes': 0},
        })


if __name__ == '__main__':
    unittest.main()
