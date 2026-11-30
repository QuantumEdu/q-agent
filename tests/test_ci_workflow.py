"""Exercise the workflow's real environment initialization without a runner."""
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
import textwrap
import unittest


ROOT = Path(__file__).resolve().parents[1]


class WorkflowEnvironmentTests(unittest.TestCase):
    def test_cockpit_home_is_exported_by_a_runner_step(self):
        workflow = (ROOT / '.github/workflows/ci.yml').read_text()
        self.assertNotIn('Q_COCKPIT_HOME: ${{ runner.temp }}', workflow)
        step = re.search(
            r'(?m)^      - name: Configure cockpit home\n        run: (.+)$',
            workflow,
        )
        self.assertIsNotNone(step, 'Initialize runner-dependent values in a step')
        self.assertLess(step.start(), workflow.index('      - name: Verify Python syntax'))
        with tempfile.TemporaryDirectory(prefix='ci-workflow.') as scratch:
            environment_file = Path(scratch) / 'github-env'
            environment_file.touch()
            result = subprocess.run(
                ['bash', '-e', '-c', step.group(1)],
                env={**os.environ, 'RUNNER_TEMP': scratch,
                     'GITHUB_ENV': str(environment_file)},
                capture_output=True, text=True,
            )
            self.assertEqual((result.returncode, result.stdout, result.stderr), (0, '', ''))
            self.assertEqual(environment_file.read_text(),
                             f'Q_COCKPIT_HOME={scratch}/q-agent-cockpit\n')

    def test_pr_risk_step_uses_base_policy_and_reports_all_gate_outcomes(self):
        workflow = (ROOT / '.github/workflows/ci.yml').read_text()
        job = workflow.split('  pr-risk-report:\n', 1)[1]
        self.assertIn("if: github.event_name == 'pull_request'", job)
        self.assertIn('fetch-depth: 0', job)
        self.assertIn('persist-credentials: false', job)
        step_match = re.search(r'(?m)^        run: \|\n((?: {10}.*\n)+)', job)
        self.assertIsNotNone(step_match, 'Keep the risk report executable as a runner step')
        step = textwrap.dedent(step_match[1])

        cases = {
            'feature.txt': 'PROCEED',
            'auth_handler.py': 'HUMAN_APPROVAL_REQUIRED',
            'schema.sql': 'HUMAN_ACTION_REQUIRED',
        }
        with tempfile.TemporaryDirectory(prefix='ci-risk-report.') as scratch:
            scratch_dir = Path(scratch)
            repo = scratch_dir / 'repo'
            repo.mkdir()

            def git(*args):
                return subprocess.run(
                    ['git', *args], cwd=repo, check=True, capture_output=True, text=True,
                    env={**os.environ, 'GIT_AUTHOR_NAME': 'Test', 'GIT_AUTHOR_EMAIL': 'test@example.com',
                         'GIT_COMMITTER_NAME': 'Test', 'GIT_COMMITTER_EMAIL': 'test@example.com'},
                ).stdout.strip()

            git('init', '-b', 'main')
            detector = repo / 'tools/q-merge-gate/q_merge_gate.py'
            detector.parent.mkdir(parents=True)
            shutil.copyfile(ROOT / detector.relative_to(repo), detector)
            git('add', '.')
            git('commit', '-m', 'Base')
            base = git('rev-parse', 'HEAD')
            summary = scratch_dir / 'summary'
            base_detector = detector.read_text()

            def run_step(head):
                summary.write_text('')
                return subprocess.run(
                    ['bash', '-e', '-c', step], cwd=repo, capture_output=True, text=True,
                    env={**os.environ, 'BASE_SHA': base, 'HEAD_SHA': head,
                         'GITHUB_STEP_SUMMARY': str(summary)},
                )

            for filename, verdict in cases.items():
                with self.subTest(verdict=verdict):
                    git('checkout', '--detach', base)
                    (repo / filename).write_text('new feature\n')
                    detector.write_text('raise SystemExit("candidate detector ran")\n' + base_detector)
                    (repo / '.q-agent.json').write_text('invalid JSON from candidate\n')
                    git('add', '.')
                    git('commit', '-m', verdict)
                    head = git('rev-parse', 'HEAD')
                    result = run_step(head)
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f'"status": "{verdict}"', summary.read_text())
                    self.assertIn(f'"head": "{head}"', summary.read_text())

            failure = run_step('0' * 40)
            self.assertEqual(failure.returncode, 1, failure.stderr)
            self.assertEqual(summary.read_text(), '')


if __name__ == '__main__':
    unittest.main()
