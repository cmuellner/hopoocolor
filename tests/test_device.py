# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import threading
import unittest
from unittest.mock import patch

from hopoocolor import HopooDevice, Measurement, MeasurementError
from hopoocolor.device import _looks_like_startup_baseline
from tests.fixtures import build_measurement_record


class FakeSerial:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


def _make_measure_test_device(previous: Measurement | None = None) -> HopooDevice:
    device = object.__new__(HopooDevice)
    device._io_lock = threading.RLock()
    device._last_measurement = previous
    return device


class HopooDeviceTest(unittest.TestCase):
    def test_init_closes_serial_port_when_startup_fails(self) -> None:
        fake_serial = FakeSerial()

        with (
            patch("hopoocolor.device.open_port", return_value=fake_serial),
            patch("hopoocolor.device.identify", side_effect=OSError("identify failed")),
        ):
            with self.assertRaisesRegex(OSError, "identify failed"):
                HopooDevice("/dev/ttyACM0")

        self.assertTrue(fake_serial.closed)

    def test_measure_retries_one_duplicate_record(self) -> None:
        previous = Measurement(Peak_Signal=1.0, spectrum={350: 1.0})
        measurement = Measurement(Peak_Signal=2.0, spectrum={350: 2.0})
        device = _make_measure_test_device(previous)
        calls = 0

        def measure_locked() -> Measurement:
            nonlocal calls
            calls += 1
            if calls == 1:
                return previous
            return measurement

        device._measure_locked = measure_locked

        self.assertIs(device.measure(), measurement)
        self.assertEqual(calls, 2)

    def test_measure_does_not_retry_duplicate_record_more_than_once(self) -> None:
        previous = Measurement(Peak_Signal=1.0, spectrum={350: 1.0})
        device = _make_measure_test_device(previous)
        calls = 0

        def measure_locked() -> Measurement:
            nonlocal calls
            calls += 1
            return Measurement(Peak_Signal=1.0, spectrum={350: 1.0})

        device._measure_locked = measure_locked

        with self.assertRaisesRegex(MeasurementError, "same measurement record"):
            device.measure()
        self.assertEqual(calls, 2)

    def test_measure_locked_does_not_reidentify_device(self) -> None:
        device = _make_measure_test_device()
        device._s = FakeSerial()
        device._model = "HPCS-310P"
        device._serial = 334744219

        with (
            patch("hopoocolor.device.identify", side_effect=AssertionError("unexpected identify")),
            patch("hopoocolor.device.integration_time", return_value=(2_200_000, 0, b"")),
            patch("hopoocolor.device.mode_status"),
            patch("hopoocolor.device.time.sleep"),
            patch("hopoocolor.device.read_device_status"),
            patch(
                "hopoocolor.device.fetch_measurement_record",
                return_value=build_measurement_record(),
            ),
            patch("hopoocolor.device.read_followup_block"),
            patch("hopoocolor.device.ack"),
        ):
            measurement = device._measure_locked()

        self.assertEqual(measurement.model, "HPCS-310P")
        self.assertEqual(measurement.serial, 334744219)

    def test_startup_baseline_detection(self) -> None:
        measurement = Measurement(Integral_Time_ms=100.0, Peak_Signal=0.0, Dark_Signal=0.0)
        measurement.spectrum = {350: 0.0, 351: 0.0}

        self.assertTrue(_looks_like_startup_baseline(measurement))


if __name__ == "__main__":
    unittest.main()
