#!/usr/bin/env python3
"""
Cuts the knocks out of a recording of a real diesel, one per firing, for tools/esim_engine.py (mech.grains): Engine Simulator burns a
spark-lit charge and has no diesel clatter of its own, so the big diesels get a real one, set on every simulated firing.

    python tools/gen_diesel_knock.py RECORDING

RECORDING: "sidewalk cleaner thing (or diesel truck rattly engine) close stereo1.flac" by kyles, https://freesound.org/s/451929/ (CC0): a
rattly four-cylinder diesel close up, holding 1200 rpm (40 firings a second). Not included. Writes tools/esim/grains/diesel_knock.flac:
CYCLES engine cycles of 4 grains, GRAIN samples each at 44.1 kHz, the knock's onset PRE samples into its grain. Needs numpy, scipy, soundfile.
"""
import os
import sys

import numpy as np
import soundfile as sf
from scipy import signal

SR, CYL, CYCLES, GRAIN, PRE = 44100, 4, 70, 1500, 200
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "esim", "grains", "diesel_knock.flac")


def main(path):
    x, sr = sf.read(path, always_2d=True)
    x = x[:, 0] if x.shape[1] == 1 else x[:, int(np.argmax(np.std(x, axis=0)))]
    x = signal.resample_poly(x, SR // 300, sr // 300) if sr != SR else x
    x = signal.sosfiltfilt(signal.butter(3, 220, "high", fs=SR, output="sos"), x)          # the thud is the simulation's
    e = np.abs(signal.hilbert(signal.sosfiltfilt(signal.butter(3, (900, 6000), "band", fs=SR, output="sos"), x)))
    e = signal.sosfiltfilt(signal.butter(2, 300, fs=SR, output="sos"), e)
    # the firing rate, and its phase all along: the knocks' own peaks jitter, the engine does not
    k = 21
    d, r = e[::k] - e.mean(), SR / k
    D, f = np.abs(np.fft.rfft(d * np.hanning(len(d)), 1 << 18)), np.fft.rfftfreq(1 << 18, 1 / r)
    s = (f > 33) & (f < 48)
    f0 = f[s][D[s].argmax()]
    ph = np.unwrap(np.angle(signal.hilbert(signal.sosfiltfilt(
        signal.butter(2, (f0 * 0.93, f0 * 1.07), "band", fs=r, output="sos"), d))))
    turn = np.arange(np.ceil(ph[100] / (2 * np.pi)), np.floor(ph[-100] / (2 * np.pi))) * 2 * np.pi
    at = np.interp(turn, ph, np.arange(len(ph))) * k
    P = SR / f0
    at = at[(at > 2 * P) & (at < len(x) - 3 * P)].astype(int)
    m = np.mean([e[a - int(P / 2):a + int(P / 2)] for a in at], axis=0)       # the mean knock: its peak is the onset
    at = at + int(m.argmax()) - int(P / 2)
    at = at[1: 1 + (len(at) - 2) // CYL * CYL]
    print(f"{f0:.2f} firings/s, {len(at)} firings, spacing sd {np.std(np.diff(at)) / P * 100:.1f} %, mean knock {m.max() / m.min():.1f} x its background")
    # whole cycles whose loudness is ordinary (no bumps, voices or passing cars)
    g = np.stack([x[k - PRE:k - PRE + GRAIN] for k in at]).reshape(-1, CYL, GRAIN)
    lv = 10 * np.log10(np.mean(g ** 2, axis=(1, 2)))
    ok = np.argsort(np.abs(lv - np.median(lv)))[:CYCLES]
    g = g[np.sort(ok)]
    print("cylinders' levels (dB):", " ".join(f"{v:+.1f}" for v in 10 * np.log10(np.mean(g ** 2, axis=(0, 2)) / np.mean(g ** 2))))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    sf.write(OUT, (g / np.max(np.abs(g)) * 0.95).reshape(-1), SR, subtype="PCM_16")
    return g, e, at


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(sys.argv[1])
