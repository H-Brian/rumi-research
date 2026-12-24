"""Sequential experiment design. No recorded arm measurements are used to train."""
from itertools import combinations
from time import perf_counter
import json
import numpy as np
from sklearn.ensemble import ExtraTreesRegressor
from prepare import CACHE, RESULT, verify_code
from motor import simulate, GRID, TICKS

SIZES = np.array([.10, .15, .30, .45])
TEST = np.array([.085, .225, .365, .485])
PAIRS = list(combinations(range(4), 2))
NAMES = ["10+15", "10+30", "10+45", "15+30", "15+45", "30+45"]
P = np.tile(GRID, (2, 1))
FAST = np.repeat([False, True], len(GRID))
OPPOSITE = (np.arange(len(P)) + len(GRID)) % len(P)
SEED = 24122501


def population(n, seed):
    rng = np.random.default_rng(seed)
    def loguniform(lo, hi):
        return np.exp(rng.uniform(np.log(lo), np.log(hi), n))
    params = np.column_stack([rng.uniform(0, 30, n), loguniform(22, 300),
                              rng.uniform(.55, 1.4, n), loguniform(30, 1920),
                              loguniform(2, 11)])
    fast = rng.permutation(np.arange(n) % 2).astype(bool)
    def response(size):
        movement = simulate(size, fast, params)
        movement += rng.normal(0, .008, (n, 1)) * (1-np.exp(-TICKS/.1))
        movement += rng.normal(0, .0015, movement.shape)
        tick = np.pi/2048
        return np.rint(movement/tick)*tick
    return (np.stack([response(a) for a in SIZES], 1),
            np.stack([response(a) for a in TEST], 1), fast)


def menu():
    return np.stack([simulate(s, FAST, P) for s in SIZES])


def distances(x, bank):
    # Drop the observation norm, which is constant for a given action and trial.
    return (bank**2).sum(1)[None, :] - 2*(x @ bank.T)


def fit_all(x, bank):
    # Each pair's objective depends only on that pair. Chunk to bound memory.
    out = []
    for start in range(0, len(x), 128):
        batch = x[start:start+128]
        losses = [distances(batch[:, i], bank[i]) for i in range(4)]
        out.append(np.column_stack([np.argmin(losses[i]+losses[j], 1) for i, j in PAIRS]))
    return np.vstack(out)


def score_sim(fits, targets):
    truth_bank = np.stack([simulate(a, FAST, P) for a in TEST], 1)
    return 1000*np.sqrt(np.mean((truth_bank[fits] - targets[:, None])**2, axis=(2, 3)))


def information(bank):
    # Finite perturbations are in prior units. Column six contrasts the two modes.
    mats = []
    for i, a in enumerate(SIZES):
        cols = []
        for k in range(5):
            plus, minus = P.copy(), P.copy()
            if k == 0:
                plus[:, k] += 1
                minus[:, k] = np.maximum(0., P[:, k] - 1)
                span = (plus[:, k] - minus[:, k])[:, None]
                scale = 10 / span
            else:
                plus[:, k] *= np.exp(.05)
                minus[:, k] *= np.exp(-.05)
                scale = .5/.10
            cols.append((simulate(a, FAST, plus) - simulate(a, FAST, minus))*scale)
        cols.append(.5*(bank[i] - bank[i, OPPOSITE]))
        jac = np.stack(cols, -1) / .008
        mats.append(jac.transpose(0, 2, 1) @ jac)
    return np.stack(mats)


def other_actions(opening):
    return [i for i, pair in enumerate(PAIRS) if opening in pair]


def second(pair_index, first):
    return int(sum(PAIRS[pair_index]) - first)


class InformationRule:
    def __init__(self, bank):
        self.bank = bank
        mats = information(bank)
        scores = np.linalg.slogdet(np.eye(6)+mats)[1].mean(1)
        self.first = int(scores.argmax())
        options = np.asarray(other_actions(self.first))
        determinants = [np.linalg.slogdet(np.eye(6)+mats[i]+mats[j])[1] for i,j in PAIRS]
        self.lookup = options[np.argmax(np.array(determinants)[options], axis=0)]
        self.scores = scores.tolist()

    def choose(self, observed):
        # Accept just one response per case.
        assert observed.ndim == 2 and observed.shape[1] == 25
        idx = distances(observed, self.bank[self.first]).argmin(1)
        return self.lookup[idx]


class Learned:
    def __init__(self, first, x, losses):
        self.first = first
        self.options = np.array(other_actions(first))
        self.model = ExtraTreesRegressor(n_estimators=96, min_samples_leaf=12,
                                         random_state=24122601+first, n_jobs=1)
        self.model.fit(x[:, first], losses[:, self.options])

    def choose(self, observed):
        assert observed.ndim == 2 and observed.shape[1] == 25
        return self.options[self.model.predict(observed).argmin(1)]


def actions(rule, probes):
    return rule.choose(probes[:, rule.first, :].copy())


def cost(rule, sample):
    rule.choose(sample[:1])
    times = []
    for x in sample[:64]:
        begin = perf_counter()
        rule.choose(x[None, :])
        times.append((perf_counter()-begin)*1000)
    return float(np.median(times))


def train():
    start = perf_counter()
    bank = menu()
    x, y, _ = population(4096, SEED)
    losses = score_sim(fit_all(x, bank), y)
    dx, dy, _ = population(1024, SEED+1)
    dev = score_sim(fit_all(dx, bank), dy)
    prepared = perf_counter()
    models = [Learned(i, x, losses) for i in range(4)]
    scores = [float(dev[np.arange(len(dx)), actions(m, dx)].mean()) for m in models]
    best = models[int(np.argmin(scores))]
    trained = perf_counter()
    info = InformationRule(bank)
    designed = perf_counter()
    same = other_actions(best.first)
    fixed = int(dev.mean(0).argmin())
    constant = int(same[np.argmin(dev.mean(0)[same])])
    locked = dict(plan=verify_code(), pairs=NAMES,
                  learned_opening=int(best.first), physics_opening=info.first,
                  development_fixed_mrad=dev.mean(0).tolist(), development_adaptive_mrad=scores,
                  fixed_index=fixed, same_opening_index=constant,
                  mean_first_logdet=info.scores)
    timing = dict(simulate_and_fit_s=prepared-start, learn_s=trained-prepared,
                  information_s=designed-trained, median_tree_ms=cost(best, dx[:, best.first]),
                  median_information_ms=cost(info, dx[:, info.first]))
    return best, info, bank, locked, timing


def check_lock(locked):
    stored = json.loads((RESULT/"locked.json").read_text())
    for key in locked:
        if key.endswith("mrad") or key == "mean_first_logdet":
            np.testing.assert_allclose(locked[key], stored[key], rtol=1e-7, atol=1e-8)
        else:
            assert locked[key] == stored[key], key


if __name__ == "__main__":
    RESULT.mkdir(exist_ok=True)
    _, _, _, locked, timing = train()
    path = RESULT/"locked.json"
    if path.exists():
        check_lock(locked)
    else:
        path.write_text(json.dumps(locked, indent=2)+"\n")
    print(locked, timing)
