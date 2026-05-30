# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import unittest
from pathlib import Path

import hopoocolor

PROJECT_ROOT = Path(__file__).resolve().parents[1]


class VersionTest(unittest.TestCase):
    def test_package_exports_version(self) -> None:
        self.assertEqual(hopoocolor.__version__, "0.4.0")

    def test_package_metadata_uses_exported_version(self) -> None:
        pyproject = (PROJECT_ROOT / "pyproject.toml").read_text()

        self.assertIn('dynamic = ["version"]', pyproject)
        self.assertIn('version = { attr = "hopoocolor._version.__version__" }', pyproject)


if __name__ == "__main__":
    unittest.main()
