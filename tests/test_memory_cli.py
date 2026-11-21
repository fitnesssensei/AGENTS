"""Тесты утилиты bin/memory.

Правила: без сети, без времени «сейчас» вне проверяемых мест, каждый тест сам
готовит свой временный архив и не зависит от состояния настоящего.
"""

from __future__ import annotations

import contextlib
import importlib.util
import io
import tempfile
import unittest
from importlib.machinery import SourceFileLoader
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent


def load_cli():
    """bin/memory без расширения .py — грузим через SourceFileLoader."""
    loader = SourceFileLoader("memory_cli", str(ROOT / "bin" / "memory"))
    spec = importlib.util.spec_from_loader("memory_cli", loader)
    module = importlib.util.module_from_spec(spec)
    loader.exec_module(module)
    return module


memory = load_cli()


def run_cli(args: list[str]) -> tuple[int, str]:
    """Вызов CLI с перехватом stdout. Возвращает (код выхода, вывод)."""
    buffer = io.StringIO()
    with contextlib.redirect_stdout(buffer):
        code = memory.main(args)
    return code, buffer.getvalue()


CARD = """\
name: testproj
aliases: ["тест"]
path: {path}
stack:
  language: Python
db: "SQLite"
deploy: "локально"
main_branch: main
git_remote: null
context: projects/testproj/
agent_rules: ["правило номер один"]
gotchas: ["грабли номер один"]
"""


def make_archive(base: Path) -> Path:
    """Минимальный валидный архив: карточка, контекст, шаблоны, пустая память."""
    (base / "registry").mkdir(parents=True)
    (base / "docs" / "templates").mkdir(parents=True)
    (base / "memory").mkdir()
    (base / "projects" / "testproj").mkdir(parents=True)
    (base / "proj").mkdir()
    (base / "registry" / "testproj.yaml").write_text(
        CARD.format(path=base / "proj"), encoding="utf-8"
    )
    for template in (ROOT / "docs" / "templates").glob("*.md"):
        (base / "docs" / "templates" / template.name).write_text(
            template.read_text(encoding="utf-8"), encoding="utf-8"
        )
    return base


class MemoryCliTest(unittest.TestCase):
    def setUp(self):
        self._tmp = tempfile.TemporaryDirectory()
        self.root = make_archive(Path(self._tmp.name))

    def tearDown(self):
        self._tmp.cleanup()

    # ── реестр ──────────────────────────────────────────────────────────
    def test_find_card_by_alias_and_name(self):
        cards = memory.load_registry(ROOT)
        self.assertEqual(memory.find_card(cards, "финал")["name"], "final")
        self.assertEqual(memory.find_card(cards, "яблони")["name"], "yabloni2")
        self.assertIsNone(memory.find_card(cards, "такого-проекта-нет"))

    def test_ctx_shows_path_db_and_context(self):
        code, text = run_cli(["--root", str(self.root), "ctx", "тест"])
        self.assertEqual(code, 0)
        for expected in ("путь:", "БД: SQLite", "деплой: локально", "правило:"):
            self.assertIn(expected, text)
        self.assertIn("контекст: projects/testproj/", text)

    def test_ctx_unknown_project_fails(self):
        with self.assertRaises(SystemExit) as ctx:
            run_cli(["--root", str(self.root), "ctx", "нет-такого"])
        self.assertEqual(ctx.exception.code, 1)

    # ── поиск ───────────────────────────────────────────────────────────
    def test_find_filters_by_project_and_type(self):
        run_cli(
            ["--root", str(self.root), "new", "session", "--project", "тест",
             "--title", "Искали иголку", "--tags", "поиск"]
        )
        code, text = run_cli(["--root", str(self.root), "find", "иголку"])
        self.assertEqual(code, 0)
        self.assertIn("SESSION", text)
        code, text = run_cli(
            ["--root", str(self.root), "find", "иголку", "--type", "ISSUE"]
        )
        self.assertIn("ничего не найдено", text)

    def test_find_reports_when_nothing_matches(self):
        _, text = run_cli(["--root", str(self.root), "find", "абракадабра"])
        self.assertIn("ничего не найдено", text)

    # ── создание записей ────────────────────────────────────────────────
    def test_new_creates_record_from_template(self):
        code, text = run_cli(
            ["--root", str(self.root), "new", "issue", "--project", "тест",
             "--title", "Проверить шаблон", "--tags", "a,b"]
        )
        self.assertEqual(code, 0)
        created = list((self.root / "memory").rglob("*issue-*.md"))
        self.assertEqual(len(created), 1)
        content = created[0].read_text(encoding="utf-8")
        self.assertIn("type: ISSUE", content)
        self.assertIn("project: testproj", content)
        self.assertIn("tags: [a, b]", content)
        self.assertIn("# ISSUE: Проверить шаблон", content)
        self.assertNotIn("ГГГГ", content)

    def test_new_rejects_unknown_type(self):
        with self.assertRaises(SystemExit):
            run_cli(["--root", str(self.root), "new", "заметка", "--title", "x"])

    def test_new_rejects_project_missing_in_registry(self):
        with self.assertRaises(SystemExit):
            run_cli(
                ["--root", str(self.root), "new", "session", "--project", "ghost",
                 "--title", "x"]
            )

    # ── статусы задач ───────────────────────────────────────────────────
    def test_issue_status_flow_appends_history(self):
        run_cli(
            ["--root", str(self.root), "new", "issue", "--project", "тест",
             "--title", "Починить кнопку"]
        )
        issue_file = next((self.root / "memory").rglob("*issue-*.md"))
        stem = issue_file.stem

        code, text = run_cli(["--root", str(self.root), "issue", "start", stem])
        self.assertEqual(code, 0)
        self.assertIn("IN_PROGRESS", text)
        content = issue_file.read_text(encoding="utf-8")
        self.assertIn("status: IN_PROGRESS", content)
        self.assertIn("→ IN_PROGRESS", content)

        run_cli(["--root", str(self.root), "issue", "done", stem, "--comment", "тест зелёный"])
        content = issue_file.read_text(encoding="utf-8")
        self.assertIn("status: DONE", content)
        self.assertIn("тест зелёный", content)

        _, listed = run_cli(["--root", str(self.root), "issue", "list"])
        self.assertIn("открытых задач нет", listed)

    def test_issue_list_shows_open_task(self):
        run_cli(
            ["--root", str(self.root), "new", "issue", "--project", "тест",
             "--title", "Висящая задача"]
        )
        _, text = run_cli(["--root", str(self.root), "issue", "list"])
        self.assertIn("OPEN", text)
        self.assertIn("Висящая задача", text)

    # ── оглавление ──────────────────────────────────────────────────────
    def test_toc_skips_headings_inside_code_fence(self):
        doc = self.root / "big.md"
        doc.write_text(
            "# Первый\n\n```\n# это не заголовок\n```\n\n## Второй\n", encoding="utf-8"
        )
        _, text = run_cli(["--root", str(self.root), "toc", "big.md"])
        self.assertIn("# Первый", text)
        self.assertIn("## Второй", text)
        self.assertNotIn("это не заголовок", text)

    # ── новости ─────────────────────────────────────────────────────────
    def _write_news(self, name: str, expires: str) -> None:
        path = self.root / "memory" / "2026" / "11" / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(
            "---\n"
            "date: 2026-11-01\n"
            "type: NEWS\n"
            'project: "-"\n'
            "status: active\n"
            f"expires: {expires}\n"
            "---\n\n# NEWS: сервер лежит\n\nтекст\n",
            encoding="utf-8",
        )

    def test_news_skips_expired_records(self):
        self._write_news("2026-11-01-news-old.md", "2020-01-01")
        _, text = run_cli(["--root", str(self.root), "news"])
        self.assertIn("активных новостей нет", text)

    def test_news_shows_future_record(self):
        self._write_news("2026-11-01-news-live.md", "2099-12-31")
        _, text = run_cli(["--root", str(self.root), "news"])
        self.assertIn("сервер лежит", text)

    # ── очередь ─────────────────────────────────────────────────────────
    def test_next_prefers_high_priority(self):
        for priority, title in (("low", "Низкая"), ("high", "Высокая")):
            run_cli(
                ["--root", str(self.root), "new", "issue", "--project", "тест",
                 "--title", title]
            )
            issue_file = next(
                p
                for p in (self.root / "memory").rglob("*issue-*.md")
                if f"# ISSUE: {title}" in p.read_text(encoding="utf-8")
            )
            text = issue_file.read_text(encoding="utf-8").replace(
                "priority: normal", f"priority: {priority}"
            )
            issue_file.write_text(text, encoding="utf-8")
        _, text = run_cli(["--root", str(self.root), "next"])
        self.assertIn("Высокая", text)

    # ── проверка целостности ────────────────────────────────────────────
    def test_check_passes_on_valid_archive(self):
        code, text = run_cli(["--root", str(self.root), "check"])
        self.assertEqual(code, 0)
        self.assertIn("всё в порядке", text)

    def test_check_fails_on_missing_path(self):
        (self.root / "proj").rmdir()
        code, text = run_cli(["--root", str(self.root), "check"])
        self.assertEqual(code, 1)
        self.assertIn("path не существует", text)

    def test_check_detects_alias_collision(self):
        (self.root / "registry" / "second.yaml").write_text(
            CARD.format(path=self.root / "proj").replace("name: testproj", "name: second")
            .replace("projects/testproj/", "projects/testproj/"),
            encoding="utf-8",
        )
        code, text = run_cli(["--root", str(self.root), "check"])
        self.assertEqual(code, 1)
        self.assertIn("алиас", text)

    # ── обрезка вывода ──────────────────────────────────────────────────
    def test_output_is_truncated_with_explicit_note(self):
        buffer = io.StringIO()
        with contextlib.redirect_stdout(buffer):
            memory.out("я" * (memory.LIMIT + 500))
        text = buffer.getvalue()
        self.assertLessEqual(len(text), memory.LIMIT + 40)
        self.assertIn("обрезано, сузь запрос", text)


if __name__ == "__main__":
    unittest.main()
