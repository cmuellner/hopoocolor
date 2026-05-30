# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Synthetic measurement-record fixtures for tests."""

import struct


def build_measurement_record(
    *,
    model: str = "HPCS-310P",
    test_date: str = "2026-05-30",
    test_time: str = "13:50:42",
    e_lx: float = 50.57479476928711,
    cct_k: float = 5600.548828125,
    integral_time_ms: float = 2200.0,
    peak_signal: float = 56585.0,
    dark_signal: float = 123.0,
    start_wave_nm: float = 350.0,
    end_wave_nm: float = 800.0,
    nonzero_spectrum: bool = True,
) -> bytes:
    data = bytearray(3000)
    data[0:2] = b"\x8c\x13"
    data[2:4] = (2996).to_bytes(2, "big")
    data[4:14] = model.encode("ascii")[:10].ljust(10, b"\x00")

    fields = {
        0x028: 1.234,
        0x02C: 2.345,
        0x06C: cct_k,
        0x064: e_lx,
        0x090: 95.4,
        0x0E4: 450.0,
        0x110: integral_time_ms,
        0x114: peak_signal,
        0x118: dark_signal,
    }
    for offset, value in fields.items():
        struct.pack_into("<f", data, offset, value)

    data[0x120:0x12B] = test_date.encode("ascii") + b"\x00"
    data[0x12B:0x134] = test_time.encode("ascii") + b"\x00"

    struct.pack_into("<f", data, 0xBB0, start_wave_nm)
    struct.pack_into("<f", data, 0xBB4, end_wave_nm)

    start = int(start_wave_nm)
    end = int(end_wave_nm)
    count = max(0, min(451, end - start + 1))
    for i in range(count):
        value = (i + 1) / 1000.0 if nonzero_spectrum else 0.0
        struct.pack_into("<f", data, 0x134 + i * 4, value)

    return bytes(data)


def build_startup_baseline_record() -> bytes:
    return build_measurement_record(
        test_time="13:50:18",
        integral_time_ms=100.0,
        peak_signal=0.0,
        dark_signal=0.0,
        nonzero_spectrum=False,
    )
