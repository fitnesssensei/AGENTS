"""Тесты хуков bin/hooks/*.sh.

Проверяют реальный запуск через subprocess: без сети, без времени в ожиданиях,
каждый тест изолирован (on-done пишет в свой временный лог).
"""

from __future__ import annotations

import os
import subprocess
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
GUARD = ROOT / "bin" / "hooks" / "guard.sh"
ON_START = ROOT / "bin" / "hooks" / "on-start.sh"
ON_DONE = ROOT / "bin" / "hooks" / "on-done.sh"


def run(script: Path, *args: str, env: dict | None = None) -> subprocess.CompletedProcess:
    return subprocess.run(
        [str(script), *args], capture_output=True, text=True, env=env, check=False
    )


class GuardTest(unittest.TestCase):
    def test_blocks_destructive_rm(self):
        result = run(GUARD, "rm -rf /tmp/data")
        self.assertEqual(result.returncode, 2)
        self.assertIn("СТОП", result.stderr)

    def test_blocks_git_commit(self):
        result = run(GUARD, "git commit -m 'сообщение'")
        self.assertEqual(result.returncode, 2)

    def test_blocks_force_push(self):
        result = run(GUARD, "git push --force origin main")
        self.assertEqual(result.returncode, 2)

    def test_blocks_drop_database(self):
        result = run(GUARD, "psql -c 'drop database shop'")
        self.assertEqual(result.returncode, 2)

    def test_allows_safe_command(self):
        result = run(GUARD, "python3 -m unittest discover -s tests")
        self.assertEqual(result.returncode, 0)
        self.assertIn("проверка пройдена", result.stdout)

    def test_usage_without_arguments(self):
        self.assertEqual(run(GUARD).returncode, 64)

    def test_scan_finds_no_secrets_in_archive(self):
        result = run(GUARD, "--scan")
        self.assertEqual(result.returncode, 0, msg=result.stdout)


class StartHookTest(unittest.TestCase):
    def test_prints_time_machine_and_tasks(self):
        result = run(ON_START)
        self.assertEqual(result.returncode, 0)
        self.assertIn("старт агента", result.stdout)
        self.assertIn("новости:", result.stdout)
        self.assertIn("открытые задачи:", result.stdout)


class DoneHookTest(unittest.TestCase):
    def test_writes_notification_to_custom_log(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "nested" / "hooks.log"
            env = {**os.environ, "HOOKS_LOG": str(log)}
            result = run(ON_DONE, "шаг 4 готов", env=env)
            self.assertEqual(result.returncode, 0)
            self.assertTrue(log.is_file())
            self.assertIn("шаг 4 готов", log.read_text(encoding="utf-8"))

    def test_default_message_when_no_arguments(self):
        with tempfile.TemporaryDirectory() as tmp:
            log = Path(tmp) / "hooks.log"
            env = {**os.environ, "HOOKS_LOG": str(log)}
            run(ON_DONE, env=env)
            self.assertIn("задача завершена", log.read_text(encoding="utf-8"))


if __name__ == "__main__":
    unittest.main()
