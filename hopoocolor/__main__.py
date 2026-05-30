# SPDX-FileCopyrightText: 2026 Christoph Müllner
# SPDX-License-Identifier: Apache-2.0

"""Interactive CLI: python -m hopoocolor"""

import argparse
import datetime
import sys
import traceback
from pathlib import Path

from . import DeviceNotFoundError, HopooColorError, HopooDevice, Measurement, connect


def _summary(m: Measurement) -> str:
    return (
        f"  E(lx) {m.E_lx:>10.2f}    CCT {m.CCT_K:>5.0f} K    Duv {m.Duv:>+.5f}\n"
        f"  Ra    {m.Ra:>10.1f}    Peak {m.Peak_nm:>4.1f} nm   PAR {m.PAR_mW_cm2:.3f} mW/cm2"
    )


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", help="serial port, for example /dev/ttyACM0")
    parser.add_argument(
        "--timeout", type=float, default=60.0, help="device wait timeout in seconds"
    )
    parser.add_argument(
        "--debug", action="store_true", help="print tracebacks for measurement errors"
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=Path.cwd(),
        help="directory for timestamped CSV files",
    )
    parser.add_argument(
        "--filename",
        type=Path,
        help="CSV filename for a single measurement, relative to --output-dir",
    )
    args = parser.parse_args()

    try:
        output_file = _named_csv_path(args.output_dir, args.filename)
    except ValueError as e:
        parser.error(str(e))

    print("Waiting for device...", flush=True)
    try:
        args.output_dir.mkdir(parents=True, exist_ok=True)
        with connect(args.port, timeout=args.timeout) as device:
            if output_file is not None:
                if not _measure_and_save(device, output_file, debug=args.debug):
                    sys.exit(1)
                return
            _run_interactive_loop(device, output_dir=args.output_dir, debug=args.debug)
    except (DeviceNotFoundError, OSError) as e:
        print(str(e), file=sys.stderr)
        sys.exit(1)


def _named_csv_path(output_dir: Path, filename: Path | None) -> Path | None:
    if filename is None:
        return None
    if filename.is_absolute() or filename.parent != Path("."):
        raise ValueError(
            "--filename must be a filename, not a path; use --output-dir for the directory"
        )
    return output_dir / filename


def _run_interactive_loop(device: HopooDevice, *, output_dir: Path, debug: bool) -> None:
    print(f"Connected: {device.model}  SN {device.serial_number}\n")
    print("Press Enter to measure, q+Enter to quit.")

    while True:
        try:
            line = input("> ").strip().lower()
        except (EOFError, KeyboardInterrupt):
            print()
            break

        if line in ("q", "quit", "exit"):
            break

        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        path = output_dir / f"{ts}.csv"
        _measure_and_save(device, path, debug=debug)


def _measure_and_save(device: HopooDevice, path: Path, *, debug: bool) -> bool:
    print("Measuring...", end="", flush=True)
    try:
        m = device.measure()
    except (HopooColorError, OSError) as e:
        print(f"\nError: {e}", file=sys.stderr)
        if debug:
            traceback.print_exc()
        return False

    m.to_csv(path)

    print(f"\rSaved: {path}")
    print(_summary(m))
    return True


if __name__ == "__main__":
    main()
