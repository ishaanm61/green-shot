"""Tests ShotDetector on fake data (no hardware needed). Run: python test_live_shot.py"""
import numpy as np
import live_shot as L

FS = 620
DT = 1 / FS
rng = np.random.default_rng(0)


class Fake:
    def __init__(self):
        self.t, self.rows = 0.0, []

    def seg(self, dur, az, gyro=(0, 0, 0)):
        for _ in range(int(dur * FS)):
            n = rng.normal(0, 0.1, 3)
            self.rows.append((self.t, n[0], n[1], az + n[2], *gyro))
            self.t += DT


def run(rows):
    calls = []
    det = L.ShotDetector(lambda pre, early, tr: calls.append((tr, len(pre), len(early), np.linalg.norm(early[:, 4:7], axis=1).mean() / (2 * np.pi))))
    for r in rows:
        det.feed(r)
    return calls


# Test 1: two clean shots, separated by more than RESET_DELAY_S
f = Fake()
for _ in range(2):
    f.seg(1.5, 9.8); f.seg(0.15, 25); f.seg(0.7, 0.3, (0, 19, 0)); f.seg(3.0, 9.8)
c = run(f.rows)
assert len(c) == 2, c
assert all(abs(x[3] - 3.02) < 0.1 for x in c), c
print("Test 1 ok: two shots, spin ~3 rev/s", [round(x[0], 2) for x in c])

# Test 2: a single low sample inside a push must not trigger
f = Fake()
f.seg(1.0, 9.8); f.seg(0.1, 25); f.rows.append((f.t, 0, 0, 0.5, 0, 0, 0)); f.t += DT; f.seg(0.1, 25); f.seg(1.0, 9.8)
assert len(run(f.rows)) == 0
print("Test 2 ok: one-sample dip ignored")

# Test 3: a second dip during the reset period is ignored
f = Fake()
f.seg(1.5, 9.8); f.seg(0.15, 25); f.seg(0.5, 0.3, (0, 19, 0)); f.seg(0.2, 9.8); f.seg(0.4, 0.3); f.seg(3.0, 9.8)
assert len(run(f.rows)) == 1
print("Test 3 ok: dip during reset period ignored")
