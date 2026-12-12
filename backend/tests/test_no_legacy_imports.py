import importlib.util
import re
import unittest
from pathlib import Path

APP_DIR = Path(__file__).resolve().parents[1] / 'app'

LEGACY_MODULES = ('metrics', 'planner', 'intent', 'dialogue')
LEGACY_IMPORT = re.compile(
    r'^\s*(?:from|import)\s+(?:metrics|planner|intent|dialogue)\b',
    re.M,
)


class LegacyRemovedTests(unittest.TestCase):
    def test_legacy_modules_do_not_exist(self):
        for name in LEGACY_MODULES:
            self.assertIsNone(
                importlib.util.find_spec(name),
                f'легаси-модуль {name} всё ещё импортируется',
            )

    def test_app_package_does_not_import_legacy(self):
        offenders = [
            str(path.relative_to(APP_DIR))
            for path in sorted(APP_DIR.rglob('*.py'))
            if LEGACY_IMPORT.search(path.read_text(encoding='utf-8'))
        ]
        self.assertEqual(offenders, [])


if __name__ == '__main__':
    unittest.main()
