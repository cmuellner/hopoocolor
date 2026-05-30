# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Auto-exposure settling logic."""

from collections.abc import Callable

from ._exceptions import AutoExposureError

_STABLE_READS = 3
_MAX_READS = 12


def wait_for_stable_integration_time(
    read_integration_time: Callable[[], int],
    *,
    initial_integration_us: int,
    stable_reads: int = _STABLE_READS,
    max_reads: int = _MAX_READS,
) -> int:
    """Wait until the device reports the same integration time repeatedly.

    The first integration-time read happens before measurement mode is entered.
    It still represents the device's current exposure state, so it is counted as
    the first sample. Requiring three equal samples avoids stopping on the
    transient duplicate values observed while the device adjusts exposure after
    a large light-level change. The returned value is the final integration time
    in microseconds.
    """
    if stable_reads < 2:
        raise ValueError("stable_reads must be at least 2")
    if max_reads < 1:
        raise ValueError("max_reads must be at least 1")

    last_integration_us = initial_integration_us
    stable_count = 1

    for _ in range(max_reads):
        integration_us = read_integration_time()
        if integration_us == last_integration_us:
            stable_count += 1
            if stable_count >= stable_reads:
                return integration_us
        else:
            last_integration_us = integration_us
            stable_count = 1

    raise AutoExposureError("auto-exposure did not settle")
