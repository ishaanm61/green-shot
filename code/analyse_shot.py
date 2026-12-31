"""
Usage:  python analyse_shot.py my_log.csv
Edit the COLUMN NAMES below to match your app's export (open the CSV and check the header row).
Assumes the accelerometer INCLUDES gravity (so it reads ~9.8 m/s^2 at rest and ~0 in free flight).
"""
import sys
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ---- Settings: change these to match your CSV ----
TIME_COL = "time"                      # seconds
ACC_COLS = ["ax", "ay", "az"]          # m/s^2 (with gravity)
GYRO_COLS = ["gx", "gy", "gz"]         # rad/s
FREE_FALL_THRESHOLD = 3.0              # m/s^2: below this counts as "in flight"
MIN_FLIGHT_S = 0.3                     # ignore dips shorter than this


def load(path):
    df = pd.read_csv(path)
    df = df.sort_values(TIME_COL).reset_index(drop=True)
    df["t"] = df[TIME_COL] - df[TIME_COL].iloc[0]
    df["acc_mag"] = np.linalg.norm(df[ACC_COLS].values, axis=1)
    df["gyro_mag"] = np.linalg.norm(df[GYRO_COLS].values, axis=1)
    return df


def find_flight(df):
    """Return (release_time, catch_time) of the longest free-fall stretch, or None."""
    low = (df["acc_mag"] < FREE_FALL_THRESHOLD).values
    best, start = None, None
    for i, flag in enumerate(low):
        if flag and start is None:
            start = i
        if (not flag or i == len(low) - 1) and start is not None:
            end = i
            dur = df["t"].iloc[end] - df["t"].iloc[start]
            if dur >= MIN_FLIGHT_S and (best is None or dur > best[2]):
                best = (df["t"].iloc[start], df["t"].iloc[end], dur)
            start = None
    return best


def main(path):
    df = load(path)
    flight = find_flight(df)
    fs = 1.0 / df["t"].diff().median()
    print(f"Samples: {len(df)}, approx sample rate: {fs:.0f} Hz")

    fig, (a1, a2) = plt.subplots(2, 1, sharex=True, figsize=(9, 6))
    a1.plot(df["t"], df["acc_mag"], label="|acc| (m/s^2)")
    a1.axhline(FREE_FALL_THRESHOLD, ls="--", c="gray", lw=0.8)
    a2.plot(df["t"], np.degrees(df["gyro_mag"]), c="tab:orange", label="|gyro| (deg/s)")
    if flight:
        rel, catch, dur = flight
        print(f"Release at {rel:.3f}s, flight {dur:.2f}s")
        print(f"Spin during flight: {np.degrees(df.loc[(df.t > rel) & (df.t < catch), 'gyro_mag'].mean()) / 360:.2f} rev/s")
        for ax in (a1, a2):
            ax.axvspan(rel, catch, color="green", alpha=0.15)
    else:
        print("No free-fall stretch found. Try raising FREE_FALL_THRESHOLD or lowering MIN_FLIGHT_S.")
    a1.legend(); a2.legend(); a2.set_xlabel("time (s)")
    plt.tight_layout(); plt.show()


if __name__ == "__main__":
    main(sys.argv[1])