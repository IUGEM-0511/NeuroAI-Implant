"""Simple ridge baselines and channel-mask augmentation; offline predictions only."""
import numpy as np


class Ridge:
    def __init__(self, alpha=30.0, augmentation=0, seed=7):
        if alpha <= 0:
            raise ValueError("alpha must be positive")
        self.alpha, self.augmentation, self.seed = alpha, augmentation, seed

    def fit(self, sessions, reference=None):
        x = np.concatenate([s.x[s.valid] for s in sessions])
        y = np.concatenate([s.y[s.valid] for s in sessions])
        self.mean = x.mean(0) if reference is None else reference.mean.copy()
        self.std = x.std(0).clip(.1) if reference is None else reference.std.copy()
        z = (x - self.mean) / self.std
        rng = np.random.default_rng(self.seed)
        xs, ys = [z], [y]
        for _ in range(self.augmentation):
            # Each draw masks a persistent subset of channels for an entire copy.
            keep = rng.random(x.shape[1]) >= rng.uniform(.1, .4)
            xs.append(z * keep)
            ys.append(y)
        z, y = np.concatenate(xs), np.concatenate(ys)
        a = np.column_stack([z, np.ones(len(z))])
        reg = np.eye(a.shape[1]) * self.alpha
        reg[-1, -1] = 0
        self.coef = np.linalg.solve(a.T @ a + reg, a.T @ y)
        return self

    def predict(self, x, available=None):
        if available is None:
            available = np.ones(x.shape[1], bool)
        available = np.asarray(available, bool)
        if available.shape != (x.shape[1],):
            raise ValueError("Expected one channel availability flag per channel")
        # Known absent channels are replaced by training means, not genuine zero counts.
        z = np.where(available, (x - self.mean) / self.std, 0)
        return z @ self.coef[:-1] + self.coef[-1]


def predictions(models, x, available):
    p = np.stack([m.predict(x, available) for m in models])
    return p.mean(0), p.std(0)
