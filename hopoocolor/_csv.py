# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Write a Measurement to a compatible CSV file.

The compatible layout is a transposed table: rows = fields, columns = measurements.
For single-measurement files the structure is identical with one data column.
The file is GBK-encoded.
"""

import csv
import io
from pathlib import Path
from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from ._parser import Measurement

# (row_label, attribute_name_or_None, format_spec_or_None)
# None attribute means a header/section row with no data value.
# Format specs use Python's format mini-language.
_ROWS: list[tuple[str, str | None, str | None]] = [
    ("Test Parameter", None, None),
    ("Test time", "TestTime", None),
    ("PAR(mW/cm2)", "PAR_mW_cm2", ".3f"),
    ("PPFD(umol/m2/s)", "PPFD_umol_m2_s", ".3f"),
    ("PPFD_UV(umol/m2/s)", "PPFD_UV_umol_m2_s", ".3f"),
    ("PPFD_B(umol/m2/s)", "PPFD_B_umol_m2_s", ".3f"),
    ("PPFD_G(umol/m2/s)", "PPFD_G_umol_m2_s", ".3f"),
    ("PPFD_R(umol/m2/s)", "PPFD_R_umol_m2_s", ".3f"),
    ("PPFD_FR(umol/m2/s)", "PPFD_FR_umol_m2_s", ".3f"),
    ("PPFD_IR(umol/m2/s)", "PPFD_IR_umol_m2_s", ".3f"),
    ("Kppfv(umol/s/klm)", "Kppfv_umol_s_klm", ".3f"),
    ("Erb Ratio", "Erb_Ratio", ".3f"),
    ("YPFD(umol/m2/s)", "YPFD_umol_m2_s", ".3f"),
    ("Chlorophyll A(mW/cm2)", "Chlorophyll_A_mW_cm2", ".3f"),
    ("Chlorophyll B(mW/cm2)", "Chlorophyll_B_mW_cm2", ".3f"),
    ("DLI(mol/m2/d)", "DLI_mol_m2_d", ".3f"),
    ("CLI(mol/m2)", "CLI_mol_m2", ".3f"),
    ("E(lx)", "E_lx", ".2f"),
    ("Candle E(fc)", "Candle_E_fc", ".2f"),
    ("CCT(K)", "CCT_K", ".0f"),
    ("Duv", "Duv", ".5f"),
    ("x", "x", ".4f"),
    ("y", "y", ".4f"),
    ("u", "u", ".4f"),
    ("v", "v", ".4f"),
    ("u'", "u_prime", ".4f"),
    ("v'", "v_prime", ".4f"),
    ("SDCM", "SDCM", ".1f"),
    ("Ra", "Ra", ".1f"),
    ("R1", "R1", ".1f"),
    ("R2", "R2", ".1f"),
    ("R3", "R3", ".1f"),
    ("R4", "R4", ".1f"),
    ("R5", "R5", ".1f"),
    ("R6", "R6", ".1f"),
    ("R7", "R7", ".1f"),
    ("R8", "R8", ".1f"),
    ("R9", "R9", ".1f"),
    ("R10", "R10", ".1f"),
    ("R11", "R11", ".1f"),
    ("R12", "R12", ".1f"),
    ("R13", "R13", ".1f"),
    ("R14", "R14", ".1f"),
    ("R15", "R15", ".1f"),
    ("Ee(mW/cm2)", "Ee_mW_cm2", ".3f"),
    ("S/P", "S_P", ".3f"),
    ("Dominant(nm)", "Dominant_nm", ".2f"),
    ("Purity(%)", "Purity_percent", ".1f"),
    ("HalfWidth(nm)", "HalfWidth_nm", ".1f"),
    ("Peak(nm)", "Peak_nm", ".1f"),
    ("Center(nm)", "Center_nm", ".1f"),
    ("Centroid(nm)", "Centroid_nm", ".1f"),
    ("R ratio(%)", "R_ratio_percent", ".1f"),
    ("G ratio(%)", "G_ratio_percent", ".1f"),
    ("B ratio(%)", "B_ratio_percent", ".1f"),
    ("Freq(Hz)", "Freq_Hz", ".2f"),
    ("FlickPercent(%)", "FlickPercent_percent", ".1f"),
    ("FlickExponent", "FlickExponent", ".3f"),
    ("DutyCycle(%)", "DutyCycle_percent", ".1f"),
    ("FlickCycle(ms)", "FlickCycle_ms", ".2f"),
    ("Integral Time(ms)", "Integral_Time_ms", ".1f"),
    ("Peak Signal", "Peak_Signal", ".0f"),
    ("Dark Signal", "Dark_Signal", ".0f"),
    ("Compensate level", "Compensate_level", ".0f"),
    ("Test date", "TestDate", None),
    ("Instrument Status", None, None),
    ("Type", "model", None),
    ("SN", "serial", None),
    ("Start Wave(nm)", "Start_Wave_nm", ".0f"),
    ("End Wave(nm)", "End_Wave_nm", ".0f"),
    ("Product Mark", None, None),
    ("Product Model", None, ""),  # empty string value
    ("Manufacture", None, ""),
    ("Temperature(C)", None, ""),
    ("Humidity(%)", None, ""),
    ("Tester", None, ""),
    ("Electrical Parameter", None, None),
    ("Voltage(V)", None, "0.00"),
    ("Current(A)", None, "0.00"),
    ("Power(W)", None, "0.000"),
    ("Pf", None, "0.000"),
]


def _fmt(value: object, spec: str | None) -> str:
    if spec is None or spec == "":
        return str(value) if value is not None else ""
    if isinstance(value, float):
        return format(value, spec)
    if isinstance(value, int):
        return format(float(value), spec)
    return str(value)


def to_csv(m: "Measurement", path: str | Path) -> None:
    """Write measurement to a GBK-encoded compatible CSV file."""
    buf = io.StringIO()
    writer = csv.writer(buf, lineterminator="\r\n")

    # Header row: "No" + measurement index (always 1 for single-file export)
    writer.writerow(["No", "1"])

    for label, attr, spec in _ROWS:
        if attr is not None:
            value = getattr(m, attr)
            writer.writerow([label, _fmt(value, spec)])
        elif spec is not None:
            # section header with a fixed/empty value
            writer.writerow([label, spec])
        else:
            # pure section header, no value column
            writer.writerow([label])

    # Spectrum section header
    writer.writerow(["Spectrum Data(mW/m2/nm)"])
    for nm in sorted(m.spectrum):
        writer.writerow([f"{nm}nm", format(m.spectrum[nm], ".6f")])

    Path(path).write_bytes(buf.getvalue().encode("gbk", errors="replace"))
