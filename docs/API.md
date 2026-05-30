# API Notes

## Public API

### `connect(port=None, timeout=60.0, *, keep_alive=True)`

Wait for a supported USB serial device and return a `HopooDevice`.

If `port` is given, it is opened directly. Otherwise the library scans USB
serial ports by VID/PID until the timeout expires.

```python
from hopoocolor import connect

with connect(timeout=60) as device:
    measurement = device.measure()
```

Set `keep_alive=False` to disable the background status traffic for embedded
applications that only want foreground I/O.

### `HopooDevice`

Represents one open device session. It owns the serial port and starts a
background session keep-alive after the initial startup sequence.

Properties:

- `model`: device model string
- `serial_number`: device serial number
- `last_keepalive_error`: last background keep-alive `OSError`, or `None`

Methods:

- `measure() -> Measurement`: perform one complete measurement cycle
- `close()`: stop the session keep-alive and close the serial port

`HopooDevice` is a context manager, so `with connect(...) as device:` is the
preferred form.

### `Measurement`

Dataclass containing raw device-reported measurement fields and the spectral
power distribution.

Common fields:

- `E_lx`
- `CCT_K`
- `Duv`
- `Ra`, `R1` ... `R15`
- `PAR_mW_cm2`
- `PPFD_umol_m2_s`
- `Integral_Time_ms`
- `Peak_Signal`
- `Dark_Signal`
- `Compensate_level`
- `TestDate`
- `TestTime`
- `spectrum`: `dict[int, float]`, keyed by wavelength in nm

`DLI_mol_m2_d` and `CLI_mol_m2` are model-dependent fields. They are present
for CSV schema compatibility, but are not populated by the HPCS-310P measurement
record and remain at their default value on that model.

`Measurement.to_csv(path)` writes a compatible single-measurement CSV file.

## Exceptions

All library-specific exceptions derive from `HopooColorError`.

- `DeviceNotFoundError`: no matching USB serial device appeared before timeout
- `ProtocolError`: a device response had the wrong length, echo, or layout
- `MeasurementError`: a measurement transaction returned unusable data
- `AutoExposureError`: device-managed exposure did not settle in time

## Measurement Flow

A one-shot measurement uses this high-level sequence:

1. Ensure the session is initialized and the startup baseline record is
   discarded.
2. Query the current integration-time state.
3. Enter measurement mode.
4. Continue querying integration time until the same value is reported
   repeatedly.
5. Perform the readiness exchange before reading the measurement record.
6. Read and parse the measurement record.
7. Read the follow-up block and acknowledge the transition.

All serial request/response transactions are protected by an internal lock so
the background session keep-alive cannot interleave bytes with a foreground
measurement.

## Raw Data Policy

The library does not reinterpret device values for the default CSV exporter.
Dates, times, metrics, and spectrum values are exported as reported by the
device. Derived or corrected exports should be added as separate explicit
exporters rather than changing the raw compatible export path.

## Internal Modules

Internal modules are intentionally named by responsibility:

- `_transport.py`: serial port discovery, opening, and transaction primitives
- `_commands.py`: low-level device command helpers
- `_parser.py`: measurement-record parser and `Measurement` dataclass
- `_csv.py`: compatible CSV writer
- `device.py`: serial session lifecycle and one-shot measurement orchestration

Callers should normally use only `connect`, `HopooDevice`, `Measurement`, and
`Measurement.to_csv`.
