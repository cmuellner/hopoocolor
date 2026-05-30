# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

import unittest

from hopoocolor import AutoExposureError
from hopoocolor._auto_exposure import wait_for_stable_integration_time


class AutoExposureTest(unittest.TestCase):
    def test_waits_past_intermediate_duplicate(self) -> None:
        readings = iter([100_000, 660_000, 660_000, 2_200_000, 2_200_000, 2_200_000])

        settled = wait_for_stable_integration_time(
            lambda: next(readings),
            initial_integration_us=100_000,
        )

        self.assertEqual(settled, 2_200_000)

    def test_counts_initial_reading(self) -> None:
        calls = []
        readings = iter([1_300_000, 1_300_000])

        def read() -> int:
            calls.append(None)
            return next(readings)

        settled = wait_for_stable_integration_time(
            read,
            initial_integration_us=1_300_000,
        )

        self.assertEqual(settled, 1_300_000)
        self.assertEqual(len(calls), 2)

    def test_times_out_when_integration_time_keeps_changing(self) -> None:
        readings = iter([200_000, 300_000, 400_000])

        with self.assertRaises(AutoExposureError):
            wait_for_stable_integration_time(
                lambda: next(readings),
                initial_integration_us=100_000,
                max_reads=3,
            )


if __name__ == "__main__":
    unittest.main()
