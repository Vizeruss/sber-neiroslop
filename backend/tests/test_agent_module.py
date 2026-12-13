"""Границы модуля агента.

Агент — единственный слой, который знает про LLM, промпты и маршрутизацию
вопроса. Доступ к данным (`app.semantic`) о нём знать не должен, а сам агент не
должен тянуть легаси-путь `app.core`/`app.sql`: иначе граница модуля снова
размоется.
"""

import ast
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / 'app'


def imported_modules(path):
    tree = ast.parse(path.read_text(encoding='utf-8'))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            yield node.module
        elif isinstance(node, ast.Import):
            for alias in node.names:
                yield alias.name


class AgentModuleBoundaryTests(unittest.TestCase):
    def test_semantic_does_not_import_agent(self):
        for path in sorted((APP_DIR / 'semantic').rglob('*.py')):
            for module in imported_modules(path):
                self.assertFalse(
                    module.startswith('app.agent'),
                    f'{path.name} импортирует агент: {module}',
                )

    def test_agent_does_not_import_legacy_path(self):
        for path in sorted((APP_DIR / 'agent').rglob('*.py')):
            for module in imported_modules(path):
                self.assertFalse(
                    module.startswith(('app.core', 'app.sql')),
                    f'{path.name} импортирует легаси-путь: {module}',
                )

    def test_runtime_is_public_entrypoint(self):
        from app.agent import runtime

        self.assertTrue(callable(runtime.ask))


if __name__ == '__main__':
    unittest.main()
