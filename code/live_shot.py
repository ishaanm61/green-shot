
"""
Live pipeline: read the IMU stream straight from the serial port, detect each shot
as it happens, and run your processing the moment the release is detected.
No CSV needed in the middle (each shot is still saved to a CSV afterwards, for later study).
 
Usage:
    python live_shot.py                       # auto-detect board
    python live_shot.py --port /dev/cu.usbmodem11301
    python live_shot.py --log raw_session.csv # also keep every raw sample
Close the PlatformIO serial monitor first. Ctrl+C to stop.
"""
import argparse
import collections
import csv
import os
import time
from datetime import datetime
 
import numpy as np
import serial
 
from record_serial import find_port, parse_line


"""FREE_FALL_THRESHOLD: acceleration magnitude (m/s²) below which the ball counts as airborne
N_LOW: how many consecutive low samples confirm a release
PRE_S: seconds of data to keep from before release
PREDICT_DELAY_S: how long after release to run the prediction
RESET_DELAY_S: temporary dead time after a prediction (set longer than any flight you'll test, e.g. 2 s)
COLUMNS: the list of column names, so saving and loading always match"""

FREE_FALL_THRESHOLD = 3  # g
N_LOW = 4
PRE_S = 0.5
PREDICT_DELAY_S = 0.08
RESET_DELAY_S = 2.0
COLUMNS = ["time", "ax", "ay", "az", "gx", "gy", "gz"]

"""
magnitude(row): takes one sample, returns the length of its acceleration vector.
"""

def magnitude(row):
    return np.sqrt(row[1]**2 + row[2]**2 + row[3]**2)

"""The ShotDetector class

This is the core. It holds state, and the rest of the program only talks to it through one method.

Attributes (in __init__):

buf: rolling buffer of recent samples (a deque with a maximum length large enough for PRE_S plus a margin)
state: either ARMED or RELEASED
low_count: how many low samples in a row so far
t_release: timestamp of the first low sample
pre: frozen copy of the lead-up data, taken at the moment of release
early_flight: list collecting samples after release
predicted: flag so the prediction runs once per shot
t_reset: the time after which the detector re-arms
on_predict: the callback passed in by whoever creates the detector

Public method: feed(row), called once per sample. It appends the sample to buf, then branches on state:

ARMED: update low_count (reset it to 0 on any non-low sample). When it reaches N_LOW, set t_release from the first of those low samples, freeze pre from buf (the samples between t_release - PRE_S and t_release), start early_flight with the last few samples, clear predicted, and switch to RELEASED.
RELEASED: append to early_flight. If predicted is false and PREDICT_DELAY_S has passed since t_release, call on_predict(pre, early_flight, t_release), set predicted, and record t_reset as now plus RESET_DELAY_S. If predicted is true and the time has passed t_reset, call reset().

Private method: reset(), the temporary placeholder. It sets state back to ARMED, low_count to 0, clears pre, early_flight and predicted, and nothing else. Keeping it as its own method means replacing it with landing detection later changes one function.
"""

class ShotDetector:
    def __init__(self):
        self.buf = collections.deque(maxlen=int(PRE_S * 100))  # 100 Hz
        self.state = "IDLE"
        self.low_count = 0
        self.t_release = None
        self.pre = []
        self.early_flight = []
        self.predicted = False
        self.t_reset = None
        self.on_pred