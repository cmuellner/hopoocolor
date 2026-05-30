# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Device session orchestration."""

import threading
import time

from ._auto_exposure import wait_for_stable_integration_time
from ._commands import (
    ack,
    cal_params,
    fetch_measurement_record,
    identify,
    integration_time,
    mode_status,
    read_device_status,
    read_followup_block,
)
from ._exceptions import DeviceNotFoundError, MeasurementError
from ._parser import Measurement, parse_measurement_record
from ._transport import find_port, open_port

# Keep the same open serial session active while the CLI waits for input.
_SESSION_KEEPALIVE_INTERVAL_S = 0.5


class HopooDevice:
    """Connection to a single device."""

    def __init__(self, port: str, *, keep_alive: bool = True) -> None:
        # Serial commands are request/response transactions. The background
        # keep-alive and foreground measurements must never interleave bytes.
        self._io_lock = threading.RLock()
        self._session_keepalive_stop = threading.Event()
        self._session_keepalive_thread: threading.Thread | None = None
        self._last_keepalive_error: OSError | None = None
        self._closed = False
        self._last_measurement: Measurement | None = None
        self._s = open_port(port)
        try:
            with self._io_lock:
                self._model, self._serial = identify(self._s)
                self._prime_session()
        except Exception:
            self._s.close()
            self._closed = True
            raise
        if keep_alive:
            self._start_session_keepalive()

    @property
    def model(self) -> str:
        return self._model

    @property
    def serial_number(self) -> int:
        return self._serial

    @property
    def last_keepalive_error(self) -> OSError | None:
        return self._last_keepalive_error

    def measure(self) -> Measurement:
        """Run one complete measurement cycle and return a Measurement.

        Handles auto-exposure by querying integration time until the device
        reports a stable value, then fetches the measurement record.
        """
        with self._io_lock:
            previous = self._last_measurement
            m = self._measure_locked()
            if m == previous:
                m = self._measure_locked()
                if m == previous:
                    raise MeasurementError("device returned the same measurement record again")
            self._last_measurement = m
        if _looks_like_startup_baseline(m):
            raise MeasurementError("received startup dark/baseline record instead of a measurement")
        return m

    def close(self) -> None:
        self._session_keepalive_stop.set()
        if (
            self._session_keepalive_thread
            and self._session_keepalive_thread is not threading.current_thread()
        ):
            self._session_keepalive_thread.join(timeout=2.0)
        with self._io_lock:
            if not self._closed:
                self._s.close()
                self._closed = True

    def __enter__(self) -> "HopooDevice":
        return self

    def __exit__(self, *_: object) -> None:
        self.close()

    def _prime_session(self) -> None:
        """Run the startup sequence needed before user measurements.

        The first measurement record after opening the app is a dark/baseline
        record, not a user measurement. We request and discard it here so the
        next exported record corresponds to an explicit measurement.
        """
        fetch_measurement_record(self._s)
        read_followup_block(self._s)
        integration_time(self._s)
        integration_time(self._s)
        cal_params(self._s)

    def _measure_locked(self) -> Measurement:
        # Perform exactly one device measurement transaction. Retry policy
        # belongs to measure(), which has the previous successful measurement.
        initial_integration_us, _flag, _extra = integration_time(self._s)
        mode_status(self._s, 1)

        def read_integration_us() -> int:
            int_us, _flag, _extra = integration_time(self._s)
            return int_us

        final_integration_us = wait_for_stable_integration_time(
            read_integration_us,
            initial_integration_us=initial_integration_us,
        )

        # The integration-time exchange selects the exposure; the measurement
        # record is refreshed after the final integration interval completes.
        time.sleep(final_integration_us / 1_000_000)

        # Device sessions use this readiness exchange immediately before
        # reading the measurement record. Keep it in the sequence until the
        # status payload is parsed well enough to prove when it can be skipped.
        read_device_status(self._s, ready_for_measurement=True)
        raw = fetch_measurement_record(self._s)
        read_followup_block(self._s)
        integration_time(self._s)
        ack(self._s)

        return parse_measurement_record(raw, model=self._model, serial=self._serial)

    def _start_session_keepalive(self) -> None:
        self._session_keepalive_thread = threading.Thread(
            target=self._session_keepalive_loop,
            name="hopoocolor-session-keepalive",
            daemon=True,
        )
        self._session_keepalive_thread.start()

    def _session_keepalive_loop(self) -> None:
        while not self._session_keepalive_stop.wait(_SESSION_KEEPALIVE_INTERVAL_S):
            if not self._io_lock.acquire(blocking=False):
                continue
            try:
                if self._closed:
                    return
                # Keep the already-claimed serial session active while idle so
                # the device does not enter its post-enumeration timeout state.
                self._s.dtr = True
                self._s.rts = True
                read_device_status(self._s, timeout=0.2)
                self._last_keepalive_error = None
            except OSError as e:
                # This thread only preserves the open session while the CLI is
                # idle. Measurement commands run on the foreground path and
                # must be the place where device errors are reported.
                self._last_keepalive_error = e
            finally:
                self._io_lock.release()


def _looks_like_startup_baseline(m: Measurement) -> bool:
    return (
        m.Integral_Time_ms <= 100.0
        and m.Peak_Signal == 0.0
        and m.Dark_Signal == 0.0
        and all(value == 0.0 for value in m.spectrum.values())
    )


def connect(
    port: str | None = None,
    timeout: float = 60.0,
    *,
    keep_alive: bool = True,
) -> HopooDevice:
    """Wait for the device and return a connected HopooDevice.

    If *port* is given, open it directly. Otherwise scan for the device by
    USB VID/PID, retrying every second until *timeout* seconds have elapsed.
    """
    if port is not None:
        return HopooDevice(port, keep_alive=keep_alive)

    deadline = time.monotonic() + timeout
    while True:
        found = find_port()
        if found:
            return HopooDevice(found, keep_alive=keep_alive)
        if time.monotonic() >= deadline:
            raise DeviceNotFoundError(f"device not found within {timeout:.0f} s")
        time.sleep(1.0)
