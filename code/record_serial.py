"""
Record the IMU stream from the XIAO over USB and save it as a CSV that
analyse_shot.py can read directly.

Usage:
    python record_serial.py                 # auto-detect port, run until Ctrl+C
    python record_serial.py --seconds 10    # stop after 10 s
    python record_serial.py --port /dev/cu.usbmodem1101 --out my_shot.csv

Close the PlatformIO serial monitor first (only one program can use the port).
"""
import argparse
import csv
import time
from datetime import datetime

import numpy as np
import serial
from serial.tools import list_ports


def find_port():
    ports = list(list_ports.comports())
    for p in ports:
        if "usbmodem" in p.device or p.vid in (0x303A, 0x2886):
            return p.device
    print("Could not auto-detect the board. Available ports:")
    for p in ports:
        print("  ", p.device, "-", p.description)
    raise SystemExit("Re-run with --port <name>")


def parse_line(line):
    """Return (time_s, ax, ay, az, gx, gy, gz) or None for message/garbled lines."""
    line = line.strip()
    if not line or line.startswith("#"):
        return None
    parts = line.split(",")
    if len(parts) != 7:
        return None
    try:
        vals = [float(p) for p in parts]
    except ValueError:
        return None
    vals[0] /= 1e6  # microseconds -> seconds
    return tuple(vals)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--out")
    ap.add_argument("--seconds", type=float, default=None)
    args = ap.parse_args()

    port = args.port or find_port()
    out = args.out or datetime.now().strftime("shot_log_%Y%m%d_%H%M%S.csv")
    print(f"Recording from {port} -> {out}  (Ctrl+C to stop)")

    rows = []
    start = time.time()
    with serial.Serial(port, 115200, timeout=1) as ser:
        ser.reset_input_buffer()
        try:
            while args.seconds is None or time.time() - start < args.seconds:
                raw = ser.readline().decode("utf-8", errors="ignore")
                row = parse_line(raw)
                if row:
                    rows.append(row)
                elif raw.startswith("#"):
                    print(raw.strip())
        except KeyboardInterrupt:
            pass

    if len(rows) < 2:
        raise SystemExit("No data received. Check the board is streaming and the port is free.")

    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["time", "ax", "ay", "az", "gx", "gy", "gz"])
        w.writerows(rows)

    a = np.array(rows)
    dt = np.diff(a[:, 0])
    print(f"\nSaved {len(rows)} samples to {out}")
    print(f"Sample rate: {1 / np.median(dt):.0f} Hz (median), max gap {dt.max() * 1000:.1f} ms")
    print(f"Mean |acc|: {np.linalg.norm(a[:, 1:4], axis=1).mean():.2f} m/s^2 (about 9.8 if still)")
    print(f"Mean |gyro|: {np.degrees(np.linalg.norm(a[:, 4:7], axis=1).mean()):.2f} deg/s (near 0 if still)")


if __name__ == "__main__":
    main()