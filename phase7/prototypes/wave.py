"""Evaluate the full distributed linear RC descriptor system under specified ramps."""

import numpy as np
from scipy.linalg import eigh


def coefficients(m):
    n = len(m["pins"])
    g = np.zeros((n, n))
    c = g.copy()
    for terms, arr in [(m["c"], c), (m["r"], g)]:
        for i, j, value in terms:
            v = value if arr is c else 1 / value
            if i >= 0:
                arr[i, i] += v
            if j >= 0:
                arr[j, j] += v
            if min(i, j) >= 0:
                arr[i, j] -= v
                arr[j, i] -= v
    b = np.zeros((n, len(m["drivers"])))
    for k, i in enumerate(m["drivers"]):
        g[i, i] += 1 / 150
        b[i, k] = 1 / 150
    # pF * ohm has units of ps. Positive G follows from a driver per connected net.
    tau, q = eigh(c, g)
    if min(tau) < -1e-10 * max(1, max(tau)):
        raise ValueError("nonpassive capacitance")
    return np.maximum(tau, 0), q[m["receive"], :, None] * (q.T @ b)


def ramp(t, tau):
    s = np.maximum(t[:, None], 0)
    tail = np.maximum(s - 20, 0)
    safe = np.maximum(tau, 1e-30)
    return (s - tail + safe * (np.expm1(-s / safe) - np.expm1(-tail / safe))) / 20


def simulate(t, tau, coef, starts, sign, cache=None):
    v = np.zeros_like(t) + np.sum(coef[:, sign < 0])
    for k, (start, sgn) in enumerate(zip(starts, sign)):
        if not sgn:
            continue
        key = (k, start)
        if cache is None:
            v += sgn * (ramp(t - start, tau) @ coef[:, k])
        else:
            if key not in cache:
                cache[key] = ramp(t - start, tau) @ coef[:, k]
            v += sgn * cache[key]
    return v
