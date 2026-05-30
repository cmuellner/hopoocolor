# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import struct
import unittest

from hopoocolor import ProtocolError
from hopoocolor._parser import parse_measurement_record
from tests.fixtures import build_measurement_record, build_startup_baseline_record


class MeasurementRecordParserTest(unittest.TestCase):
    def test_parses_real_measurement_record(self) -> None:
        measurement = parse_measurement_record(
            build_measurement_record(),
            model="HPCS-310P",
            serial=334744219,
        )

        self.assertEqual(measurement.model, "HPCS-310P")
        self.assertEqual(measurement.serial, 334744219)
        self.assertEqual(measurement.payload_len, 2996)
        self.assertEqual(measurement.TestDate, "2026-05-30")
        self.assertEqual(measurement.TestTime, "13:50:42")
        self.assertAlmostEqual(measurement.E_lx, 50.57479476928711, places=5)
        self.assertAlmostEqual(measurement.CCT_K, 5600.548828125, places=5)
        self.assertAlmostEqual(measurement.Integral_Time_ms, 2200.0, places=5)
        self.assertAlmostEqual(measurement.Peak_Signal, 56585.0, places=5)
        self.assertAlmostEqual(measurement.Start_Wave_nm, 350.0, places=5)
        self.assertAlmostEqual(measurement.End_Wave_nm, 800.0, places=5)
        self.assertEqual(len(measurement.spectrum), 451)
        self.assertIn(350, measurement.spectrum)
        self.assertIn(800, measurement.spectrum)
        self.assertGreater(measurement.spectrum[450], 0.0)
        self.assertEqual(measurement.DLI_mol_m2_d, 0.0)
        self.assertEqual(measurement.CLI_mol_m2, 0.0)

    def test_parses_startup_baseline_record_without_inventing_values(self) -> None:
        measurement = parse_measurement_record(build_startup_baseline_record())

        self.assertEqual(measurement.payload_len, 2996)
        self.assertEqual(measurement.TestDate, "2026-05-30")
        self.assertEqual(measurement.TestTime, "13:50:18")
        self.assertEqual(measurement.Integral_Time_ms, 100.0)
        self.assertEqual(measurement.Peak_Signal, 0.0)
        self.assertEqual(measurement.Dark_Signal, 0.0)
        self.assertTrue(all(value == 0.0 for value in measurement.spectrum.values()))

    def test_rejects_short_record(self) -> None:
        with self.assertRaisesRegex(ProtocolError, "expected 3000 bytes"):
            parse_measurement_record(b"\x8c\x13")

    def test_rejects_wrong_response_type(self) -> None:
        data = bytearray(build_measurement_record())
        data[1] = 0x00

        with self.assertRaisesRegex(ProtocolError, "expected measurement record"):
            parse_measurement_record(bytes(data))

    def test_derives_spectrum_count_from_reported_range(self) -> None:
        data = bytearray(build_measurement_record())
        struct.pack_into("<f", data, 0xBB4, 799.0)

        measurement = parse_measurement_record(bytes(data))

        self.assertEqual(len(measurement.spectrum), 450)
        self.assertIn(799, measurement.spectrum)
        self.assertNotIn(800, measurement.spectrum)

    def test_rejects_spectrum_range_larger_than_allocated_block(self) -> None:
        data = bytearray(build_measurement_record())
        struct.pack_into("<f", data, 0xBB4, 801.0)

        with self.assertRaisesRegex(ProtocolError, "exceeds 451 allocated samples"):
            parse_measurement_record(bytes(data))


if __name__ == "__main__":
    unittest.main()
