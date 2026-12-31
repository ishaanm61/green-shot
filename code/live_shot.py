"""
Live release detection (stage 1): read the IMU stream from the serial port, detect the
release of the ball, and run a prediction callback shortly afterwards.

Landing detection is deliberately left out for now. After a prediction the detector
re-arms itself after RESET_DELAY_S (a temporary reset).

Usage:
    python live_shot.py --port /dev/cu.usbmodem11301
Close the PlatformIO serial monitor first. Ctrl+C to stop.
"""
import argparse
import collections
import csv

import numpy as np
import serial

from record_serial import find_port, parse_line

# ---- Constants ----
FREE_FALL_THRESHOLD = 3.0   # m/s^2: |acc| below this counts as airborne
N_LOW = 4                   # consecutive low samples that confirm a release (~6 ms at 620 Hz)
PRE_S = 1.0                 # seconds of lead-up data kept from before release
PREDICT_DELAY_S = 0.08      # run the prediction this long after release
RESET_DELAY_S = 2.0         # TEMPORARY: re-arm this long after a prediction (longer than any flight)
COLUMNS = ["time", "ax", "ay", "az", "gx", "gy", "gz"]

ARMED, RELEASED = "ARMED", "RELEASED"


def magnitude(row):
    """Length of the acceleration vector of one sample (time, ax, ay, az, gx, gy, gz)."""
    return (row[1] ** 2 + row[2] ** 2 + row[3] ** 2) ** 0.5


class ShotDetector:
    """Feed it one sample at a time with feed(row). Calls on_predict() once per release."""

    def __init__(self, on_predict):
        self.on_predict = on_predict
        self.buf = collections.deque(maxlen=int(PRE_S * 2000))  # rolling window of recent samples
        self.reset()

    def reset(self):
        """TEMPORARY reset. Replace with landing detection later."""
        self.state = ARMED
        self.low_count = 0
        self.t_release = 0.0
        self.pre = np.empty((0, 7))
        self.early_flight = []
        self.predicted = False
        self.t_reset = 0.0

    def feed(self, row):
        t = row[0]
        self.buf.append(row)

        if self.state == ARMED:
            self.low_count = self.low_count + 1 if magnitude(row) < FREE_FALL_THRESHOLD else 0
            if self.low_count >= N_LOW:
                recent = list(self.buf)
                self.t_release = recent[-N_LOW][0]  # time of the first low sample
                self.pre = np.array([r for r in recent
                                     if self.t_release - PRE_S <= r[0] < self.t_release])
                self.early_flight = recent[-N_LOW:]
                self.predicted = False
                self.state = RELEASED

        elif self.state == RELEASED:
            self.early_flight.append(row)
            if not self.predicted and t - self.t_release >= PREDICT_DELAY_S:
                self.on_predict(self.pre, np.array(self.early_flight), self.t_release)
                self.predicted = True
                self.t_reset = t + RESET_DELAY_S
            elif self.predicted and t >= self.t_reset:
                self.reset()


def on_predict(pre, early_flight, t_release):
    """Runs shortly after release. For now it only prints simple numbers."""
    peak = np.linalg.norm(pre[:, 1:4], axis=1).max() if len(pre) else float("nan")
    spin = np.linalg.norm(early_flight[:, 4:7], axis=1).mean() / (2 * np.pi)  # rev/s
    print(f"[release] t={t_release:.3f}s  peak accel before release {peak:.1f} m/s^2  spin {spin:.2f} rev/s")
    # TODO: estimate release speed and angle from `pre`, then call make_probability()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port")
    ap.add_argument("--log", help="optional CSV to keep every raw sample")
    args = ap.parse_args()

    port = args.port or find_port()
    detector = ShotDetector(on_predict)
    log_f = log_w = None
    if args.log:
        log_f = open(args.log, "w", newline="")
        log_w = csv.writer(log_f)
        log_w.writerow(COLUMNS)

    print(f"Listening on {port}. Take a shot (Ctrl+C to stop).")
    with serial.Serial(port, 115200, timeout=1) as ser:
        ser.reset_input_buffer()
        try:
            while True:
                row = parse_line(ser.readline().decode("utf-8", errors="ignore"))
                if row is None:
                    continue
                detector.feed(row)
                if log_w:
                    log_w.writerow(row)
        except KeyboardInterrupt:
            print("\nStopped.")
        finally:
            if log_f:
                log_f.close()


if __name__ == "__main__":
    main()
