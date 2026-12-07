# Real-Time Shot Outcome Prediction from an Instrumented Basketball

**Status: ongoing personal project.** Background study complete; hardware on order; physics model and analysis code in progress.

An investigation into whether the probability that a basketball shot will score can be estimated *shortly after release*, using an in-ball inertial sensor and a physics-based model, and shown as a graded "green window" signal rather than a simple make/miss prediction. Rim-mounted sensors provide ground truth so predictions can be tested properly.

## Why

Existing smart balls report metrics such as arc and release time after the shot. This project explores a different question: how early, and how accurately, can the outcome be predicted from the release alone, and can that prediction be well-calibrated? It was inspired by the shot meter in NBA 2K, and by wondering whether something similar could work in real life.

## Research questions

1. How accurately can release speed, angle and spin be estimated from an in-ball IMU?
2. How well-calibrated is a physics-based make probability compared with a simple baseline?
3. Can the estimate be produced within a latency budget useful for live feedback?

## Project plan

The project is staged so that each stage gives a usable result, and later stages only go ahead if earlier ones work.

| Stage | Goal | Notes |
|---|---|---|
| 1 | Free-throw shots from a fixed spot, with drag and spin in the model | Release-position uncertainty measured from video; model parameters fitted to rim-sensor outcomes |
| 2 | Add UWB position sensing so shots can be taken from anywhere | Only if stage 1 meets its goal; ranging accuracy tested before committing |
| 3 | Move the electronics inside the ball | Only if external mounting limits results |

**Stage 1 go/no-go:** the model beats the shooter's average make rate on Brier score, and the reliability diagram is sensible.

**Hardware (stage 1):** Seeed XIAO ESP32-S3 (ball and rim units), Adafruit LSM6DSO32 6-axis IMU, rim-mounted break-beam sensor for ground truth. The module is mounted on the outside of the ball and balanced with a counterweight.

## What's in this repo

| Path | Contents |
|---|---|
| `main.tex` | Source of the background study and project plan |
| `references.bib` | Bibliography |
| `figures/` | Diagrams and plots |
| `main.pdf` | Compiled paper |
| `code/analyse_shot.py` | Loads an IMU or phone log, plots it, and finds the release and flight |
| `code/green_window.py` | Physics model: make probability as a function of release angle and speed |

The paper covers the projectile and rim-entry geometry, the effects of spin and drag, a survey of existing work, sensor requirements, the proposed approach, an evaluation plan, risks, and a timeline.

## Planned approach

IMU in ball -> release detection -> estimate of release speed, angle and spin -> trajectory and probability model -> output signal, with rim sensor outcomes used to evaluate calibration (Brier score, reliability diagrams).

## Progress

- [x] Background theory and literature/patent survey
- [x] Sensor requirements and evaluation plan
- [x] Parts selected
- [ ] Physics model: no-drag version working, drag and spin in progress
- [ ] Analysis pipeline tested on phone sensor data
- [ ] Firmware skeleton for IMU logging
- [ ] Rim sensor and data logging
- [ ] Padded-rig IMU prototype
- [ ] Offline make-probability model, calibrated on real shots
- [ ] Real-time implementation
- [ ] UWB position sensing (stage 2)
- [ ] In-ball integration (stage 3)

## Running the code

```
cd code
pip install -r requirements.txt
python green_window.py            # heatmap of make probability
python analyse_shot.py log.csv    # analyse a recorded shot
```

## Building the paper

- **Overleaf:** upload the repo as a zip and compile with pdfLaTeX (biber runs automatically).
- **Locally:** `latexmk -pdf main.tex`

## Author

Ishaan Makwana, MEng Computer Engineering, University of Southampton

irm1g26@soton.ac.uk

## Notes

Existing products and patents are described in the paper for context; this project is independent and not affiliated with any of them. Any data collected from other people will be used with their consent.
