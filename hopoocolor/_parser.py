# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Parse a raw measurement record into a Measurement dataclass."""

import struct
from dataclasses import dataclass, field
from pathlib import Path

from ._exceptions import ProtocolError


@dataclass
class Measurement:
    # --- device identity (from 8c00, filled in by HopooDevice.measure) ---
    model: str = ""
    serial: int = 0

    # --- measurement record header ---
    payload_len: int = 0

    # --- photosynthetic / horticultural ---
    PAR_mW_cm2: float = 0.0
    PPFD_umol_m2_s: float = 0.0
    PPFD_UV_umol_m2_s: float = 0.0
    PPFD_B_umol_m2_s: float = 0.0
    PPFD_G_umol_m2_s: float = 0.0
    PPFD_R_umol_m2_s: float = 0.0
    PPFD_FR_umol_m2_s: float = 0.0
    PPFD_IR_umol_m2_s: float = 0.0
    Kppfv_umol_s_klm: float = 0.0
    Erb_Ratio: float = 0.0
    YPFD_umol_m2_s: float = 0.0
    Chlorophyll_A_mW_cm2: float = 0.0
    Chlorophyll_B_mW_cm2: float = 0.0
    DLI_mol_m2_d: float = 0.0
    CLI_mol_m2: float = 0.0

    # --- photometric ---
    E_lx: float = 0.0
    Candle_E_fc: float = 0.0

    # --- colorimetric ---
    CCT_K: float = 0.0
    Duv: float = 0.0
    x: float = 0.0
    y: float = 0.0
    u: float = 0.0
    v: float = 0.0
    u_prime: float = 0.0
    v_prime: float = 0.0
    SDCM: float = 0.0
    Ra: float = 0.0
    R1: float = 0.0
    R2: float = 0.0
    R3: float = 0.0
    R4: float = 0.0
    R5: float = 0.0
    R6: float = 0.0
    R7: float = 0.0
    R8: float = 0.0
    R9: float = 0.0
    R10: float = 0.0
    R11: float = 0.0
    R12: float = 0.0
    R13: float = 0.0
    R14: float = 0.0
    R15: float = 0.0

    # --- radiometric / spectral summary ---
    Ee_mW_cm2: float = 0.0
    S_P: float = 0.0
    Dominant_nm: float = 0.0
    Purity_percent: float = 0.0
    HalfWidth_nm: float = 0.0
    Peak_nm: float = 0.0
    Center_nm: float = 0.0
    Centroid_nm: float = 0.0
    R_ratio_percent: float = 0.0
    G_ratio_percent: float = 0.0
    B_ratio_percent: float = 0.0

    # --- flicker ---
    Freq_Hz: float = 0.0
    FlickPercent_percent: float = 0.0
    FlickExponent: float = 0.0
    DutyCycle_percent: float = 0.0
    FlickCycle_ms: float = 0.0

    # --- measurement metadata ---
    Integral_Time_ms: float = 0.0
    Peak_Signal: float = 0.0
    Dark_Signal: float = 0.0
    Compensate_level: float = 0.0
    TestDate: str = ""
    TestTime: str = ""

    # --- wavelength range ---
    Start_Wave_nm: float = 350.0
    End_Wave_nm: float = 800.0

    # --- spectrum: wavelength (int nm) to irradiance (mW/m2/nm) ---
    spectrum: dict[int, float] = field(default_factory=dict)

    def to_csv(self, path: str | Path) -> None:
        """Write this measurement to a compatible single-record CSV file."""
        from ._csv import to_csv

        to_csv(self, path)


# (name, byte-offset-in-3000-byte-packet)
_FLOAT_FIELDS: list[tuple[str, int]] = [
    ("PAR_mW_cm2", 0x028),
    ("PPFD_umol_m2_s", 0x02C),
    ("PPFD_UV_umol_m2_s", 0x030),
    ("PPFD_B_umol_m2_s", 0x034),
    ("PPFD_G_umol_m2_s", 0x038),
    ("PPFD_R_umol_m2_s", 0x03C),
    ("PPFD_FR_umol_m2_s", 0x040),
    ("PPFD_IR_umol_m2_s", 0x044),
    ("Kppfv_umol_s_klm", 0x048),
    ("Erb_Ratio", 0x04C),
    ("YPFD_umol_m2_s", 0x050),
    ("Chlorophyll_A_mW_cm2", 0x054),
    ("Chlorophyll_B_mW_cm2", 0x058),
    # 0x05c, 0x060: Ep / PPE; zero on HPCS-310P, skipped
    ("E_lx", 0x064),
    ("Candle_E_fc", 0x068),
    ("CCT_K", 0x06C),
    ("Duv", 0x070),
    ("x", 0x074),
    ("y", 0x078),
    ("u", 0x07C),
    ("v", 0x080),
    ("u_prime", 0x084),
    ("v_prime", 0x088),
    ("SDCM", 0x08C),
    ("Ra", 0x090),
    ("R1", 0x094),
    ("R2", 0x098),
    ("R3", 0x09C),
    ("R4", 0x0A0),
    ("R5", 0x0A4),
    ("R6", 0x0A8),
    ("R7", 0x0AC),
    ("R8", 0x0B0),
    ("R9", 0x0B4),
    ("R10", 0x0B8),
    ("R11", 0x0BC),
    ("R12", 0x0C0),
    ("R13", 0x0C4),
    ("R14", 0x0C8),
    ("R15", 0x0CC),
    ("Ee_mW_cm2", 0x0D0),
    ("S_P", 0x0D4),
    ("Dominant_nm", 0x0D8),
    ("Purity_percent", 0x0DC),
    ("HalfWidth_nm", 0x0E0),
    ("Peak_nm", 0x0E4),
    ("Center_nm", 0x0E8),
    ("Centroid_nm", 0x0EC),
    ("R_ratio_percent", 0x0F0),
    ("G_ratio_percent", 0x0F4),
    ("B_ratio_percent", 0x0F8),
    ("Freq_Hz", 0x0FC),
    ("FlickPercent_percent", 0x100),
    ("FlickExponent", 0x104),
    ("DutyCycle_percent", 0x108),
    ("FlickCycle_ms", 0x10C),
    ("Integral_Time_ms", 0x110),
    ("Peak_Signal", 0x114),
    ("Dark_Signal", 0x118),
    ("Compensate_level", 0x11C),
]

_SPECTRUM_OFFSET = 0x134
_SPECTRUM_COUNT = 451
_SPECTRUM_BYTES = _SPECTRUM_COUNT * 4
_START_WAVE_OFFSET = 0xBB0
_END_WAVE_OFFSET = 0xBB4

# DLI and CLI are not in the measurement record on HPCS-310P.  Compatible CSV
# output keeps them at the dataclass defaults for this model.


def _f32(data: bytes, offset: int) -> float:
    return float(struct.unpack_from("<f", data, offset)[0])


def _ascii_z(data: bytes) -> str:
    return data.split(b"\x00", 1)[0].decode("ascii", errors="replace")


def parse_measurement_record(data: bytes, model: str = "", serial: int = 0) -> "Measurement":
    if len(data) != 3000:
        raise ProtocolError(f"expected 3000 bytes, got {len(data)}")
    if data[:2] != b"\x8c\x13":
        raise ProtocolError(f"expected measurement record, got response {data[:2].hex()}")

    m = Measurement()
    m.model = model or _ascii_z(data[4:14])
    m.serial = serial
    m.payload_len = int.from_bytes(data[2:4], "big")

    for attr, offset in _FLOAT_FIELDS:
        setattr(m, attr, _f32(data, offset))

    m.TestDate = _ascii_z(data[0x120:0x12B])
    m.TestTime = _ascii_z(data[0x12B:0x134])

    m.Start_Wave_nm = _f32(data, _START_WAVE_OFFSET)
    m.End_Wave_nm = _f32(data, _END_WAVE_OFFSET)

    start = int(m.Start_Wave_nm)
    end = int(m.End_Wave_nm)
    count = end - start + 1
    if count < 1:
        raise ProtocolError(f"invalid spectrum range {start}..{end} nm")
    if count * 4 > _SPECTRUM_BYTES:
        raise ProtocolError(
            f"spectrum range {start}..{end} nm exceeds {_SPECTRUM_COUNT} allocated samples"
        )

    for i in range(count):
        nm = start + i
        m.spectrum[nm] = _f32(data, _SPECTRUM_OFFSET + i * 4)

    return m
