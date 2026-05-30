# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import unittest
from pathlib import Path

from hopoocolor.__main__ import _named_csv_path


class CliTest(unittest.TestCase):
    def test_named_csv_path_uses_output_dir(self) -> None:
        self.assertEqual(
            _named_csv_path(Path("measurements"), Path("sample.csv")),
            Path("measurements/sample.csv"),
        )

    def test_named_csv_path_allows_default_timestamped_output(self) -> None:
        self.assertIsNone(_named_csv_path(Path("measurements"), None))

    def test_named_csv_path_rejects_nested_paths(self) -> None:
        with self.assertRaisesRegex(ValueError, "--filename must be a filename"):
            _named_csv_path(Path("measurements"), Path("nested/sample.csv"))

    def test_named_csv_path_rejects_absolute_paths(self) -> None:
        with self.assertRaisesRegex(ValueError, "--filename must be a filename"):
            _named_csv_path(Path("measurements"), Path("/tmp/sample.csv"))


if __name__ == "__main__":
    unittest.main()
