# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import csv
import io
import tempfile
import unittest
from pathlib import Path

from hopoocolor._csv import to_csv
from hopoocolor._parser import parse_measurement_record
from tests.fixtures import build_measurement_record


class CsvExportTest(unittest.TestCase):
    def test_writes_compatible_single_measurement_csv(self) -> None:
        measurement = parse_measurement_record(
            build_measurement_record(),
            model="HPCS-310P",
            serial=334744219,
        )

        with tempfile.TemporaryDirectory() as tmpdir:
            path = Path(tmpdir) / "measurement.csv"
            to_csv(measurement, path)
            lines = path.read_bytes().decode("gbk").splitlines()
            rows = list(csv.reader(io.StringIO("\n".join(lines))))

        self.assertEqual(lines[0], "No,1")
        self.assertEqual(lines[1], "Test Parameter")
        self.assertEqual(lines[82], "Spectrum Data(mW/m2/nm)")

        values_by_label = {row[0]: row[1] for row in rows if len(row) == 2}
        self.assertEqual(values_by_label["Test time"], "13:50:42")
        self.assertEqual(values_by_label["E(lx)"], "50.57")
        self.assertEqual(values_by_label["CCT(K)"], "5601")
        self.assertEqual(values_by_label["Integral Time(ms)"], "2200.0")
        self.assertEqual(values_by_label["Peak Signal"], "56585")
        self.assertEqual(values_by_label["Test date"], "2026-05-30")
        self.assertEqual(values_by_label["Type"], "HPCS-310P")
        self.assertEqual(values_by_label["SN"], "334744219")
        self.assertEqual(rows[83][0], "350nm")
        self.assertEqual(rows[-1][0], "800nm")


if __name__ == "__main__":
    unittest.main()
