"""A synthetic step-response model and two ways to select its firmware profile."""
from functools import lru_cache
from itertools import product

import numpy as np
from sklearn.ensemble import ExtraTreesClassifier

TICKS = np.arange(1, 26) * 0.01
RAMP = 254 * 100 * 2 * np.pi / 4096
GRID = np.asarray(list(product(
    [0, 5, 10, 15, 20, 30],        # delay in milliseconds
    [22, 35, 55, 85, 130, 200, 300],  # undamped angular frequency
    [0.55, 0.9, 1.4],               # damping ratio
    [30, 60, 120, 240, 480, 960, 1920],  # motor acceleration bound
    [2, 4, 7, 11],                  # speed bound
)), dtype=float)


def simulate(size, fast, pars):
    """Paired positive steps from rest. Semi-implicit integration at one millisecond."""
    delay, freq, damping, drive, vmax = pars.T
    limit = RAMP * np.where(fast, 100., 1.)
    size = np.broadcast_to(np.asarray(size), delay.shape)
    half = np.sqrt(size / limit)
    c, k = 2*damping*freq, freq**2
    x = np.zeros_like(delay)
    vel = np.zeros_like(delay)
    output = np.empty((len(delay), 25))
    for tick in range(1, 251):
        t = np.maximum(0., (tick - delay) * 0.001)
        # Ideal symmetric acceleration and deceleration of the internal position goal.
        ref = np.where(t < half, 0.5 * limit * t**2,
                       size - 0.5 * limit * np.maximum(0., 2*half - t)**2)
        accel = np.clip(k*(ref - x) - c*vel, -drive, drive)
        vel = np.clip(vel + 0.001*accel, -vmax, vmax)
        x += 0.001*vel
        if tick % 10 == 0:
            output[:, tick//10 - 1] = x
    return output


def features(size, movement):
    return np.column_stack([size, movement / size[:, None]])


def synthetic(n, seed):
    rng = np.random.default_rng(seed)

    def logsample(low, high):
        return np.exp(rng.uniform(np.log(low), np.log(high), n))

    params = np.column_stack([rng.uniform(0, 30, n), logsample(22, 300),
                              rng.uniform(0.55, 1.4, n), logsample(30, 1920),
                              logsample(2, 11)])
    size = np.tile(rng.uniform(0.08, 0.50, n), 2)
    fast = np.repeat([False, True], n)
    trace = simulate(size, fast, np.tile(params, (2, 1)))
    # Apply drift, read noise and encoder quantization without using any real trace.
    trace += rng.normal(0, 0.008, (2*n, 1)) * (1 - np.exp(-TICKS / 0.1))
    trace += rng.normal(0, 0.0015, trace.shape)
    quantum = 2 * np.pi / 4096
    return features(size, np.rint(trace / quantum) * quantum), fast


def train():
    x, y = synthetic(6000, 24122026)
    model = ExtraTreesClassifier(n_estimators=96, min_samples_leaf=3,
                                 random_state=24122028, n_jobs=1)
    return model.fit(x, y)


def identify(model, size, motion):
    """All inputs are unlabeled step sizes or relative motion."""
    prob = model.predict_proba(features(size, motion))[:, 1].mean()
    half = np.sqrt(size / RAMP)
    at_half = [np.interp(t, TICKS, row) for t, row in zip(half, motion, strict=True)]
    midpoint = np.mean(np.array(at_half) > 0.5*size) > 0.5
    return float(prob), bool(midpoint)


@lru_cache(maxsize=64)
def bank(size, fast):
    return simulate(size, fast, GRID)


def fit(size, motion):
    """Fit both profiles on the same parameter grid. Return fits and preferred class."""
    estimates, losses = [], []
    for fast in [False, True]:
        loss = sum(((bank(a, fast) - row)**2).sum(1)
                   for a, row in zip(size, motion, strict=True))
        best = int(loss.argmin())
        estimates.append(best)
        losses.append(loss[best])
    return estimates, bool(losses[1] < losses[0])


