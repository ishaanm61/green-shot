"""
Physics model: probability a shot goes in as a function of release angle and speed,
with Monte Carlo noise to represent uncertainty. No drag or spin (a first approximation)
Run: python green_window.py
"""

import numpy as np
import matplotlib.pyplot as plt

G = 9.81
RIM_H = 3.048       # m
RIM_R = 0.2286      # m, inner radius
BALL_R = 0.12       # m (approximate for size 7)
H0_DEFAULT = 2.2

def makes(v0, theta_deg, h0=HO_DEFAULT, dist=4.191):       # v0: Release speed, theta_deg: release angle above the horizontal, h0: how high the ball is above the floor when it leaves the hand (defaults as 2.2m for now), dist: distance from release point (ft line) to the centre of the rim,
    """Vectorised: True if the ball passes cleanly through the rim (simple geometric test)."""
    th = np.radians(theta_deg)
    vx, vy = v0 * np.cos(th), v0 * np.sin(th)
    # time when ball descends through rim height: h0 + vy t = 0.5 g t^2 = RIM_H
    disc = vy**2 - 2 * G * (RIM_H - h0)
    ok = disc > 0
    t = np.where(ok, (vy + np.sqrt(np.where(ok, disc, 0))) / G, np.nan)
    x = vx * t
    vy_at = vy - G * t
    entry_angle = np.degrees(np.arctan2(-vy_at, vx))
    min_angle = np.degrees(np.arcsin(2 * BALL_R / (2 * RIM_R)))
    centred = np.abs(x - dist) < (RIM_R - BALL_R)
    return ok & centred & (entry_angle > min_angle)

def make_probability(v0, theta_deg, sigma_v=0.1, sigma_th=1.0, n=500, **kw):
    """Probability under Gaussian noise in speed (m/s) and angle (deg)."""
    rng = np.random.default_rng(0)
    v = v0 + rng.normal(0, sigma_v, n)
    th = theta_deg + rng.normal(0, sigma_th, n)
    return makes(v, th, **kw).mean()

if __name__ == "__main__":
    thetas = np.linspace(35, 70, 70)
    speeds = np.linspace(6.0, 9.5, 70)
    P = np.array([[make_probability(v, th, n=200) for th in thetas] for v in speeds])
    plt.imshow(P, origin="lower", aspect="auto", cmap="RdYlGn", vmin=0, vmax=1,
               extent=[thetas[0], thetas[-1], speeds[0], speeds[-1]])
    plt.colorbar(label="make probability")
    plt.xlabel("release angle (deg)"); plt.ylabel("release speed (m/s)")
    plt.title("Green window (no drag/spin)")
    plt.show()