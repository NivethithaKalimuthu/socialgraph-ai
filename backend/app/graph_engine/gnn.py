"""Two-layer mean-aggregator GraphSAGE in NumPy (CPU fallback; see training/train_pyg.py for PyG)."""
import numpy as np
import networkx as nx


def mean_adjacency(graph: nx.Graph, nodes: list) -> np.ndarray:
    A = nx.to_numpy_array(graph, nodelist=nodes, weight=None)
    degree = A.sum(1, keepdims=True)
    return A / np.maximum(degree, 1)


class NumpySAGE:
    def __init__(self, n_features: int, hidden: int = 16, seed: int = 42):
        rng = np.random.default_rng(seed)
        self.W1 = rng.normal(0, (1 / n_features) ** 0.5, (2 * n_features, hidden))
        self.W2 = rng.normal(0, (1 / hidden) ** 0.5, (2 * hidden, 1))
        self.b = np.zeros(1)

    def forward(self, X, A):
        C1 = np.hstack([X, A @ X])
        Z1 = C1 @ self.W1
        H = np.maximum(Z1, 0)
        C2 = np.hstack([H, A @ H])
        p = 1 / (1 + np.exp(-np.clip((C2 @ self.W2 + self.b).ravel(), -30, 30)))
        return p, (C1, Z1, C2)

    def fit(self, X, A, y, epochs=300, lr=0.02, decay=5e-3):
        positive = y.mean()
        sample = np.where(y == 1, 0.5 / positive, 0.5 / (1 - positive))
        params = [self.W1, self.W2, self.b]
        m = [np.zeros_like(p) for p in params]
        v = [np.zeros_like(p) for p in params]
        hidden = self.W1.shape[1]
        for step in range(1, epochs + 1):
            p, (C1, Z1, C2) = self.forward(X, A)
            d_logit = (sample * (p - y) / len(y))[:, None]
            g2 = C2.T @ d_logit + decay * self.W2
            d_C2 = d_logit @ self.W2.T
            d_H = d_C2[:, :hidden] + A.T @ d_C2[:, hidden:]
            g1 = C1.T @ (d_H * (Z1 > 0)) + decay * self.W1
            for i, grad in enumerate([g1, g2, d_logit.sum(0)]):
                m[i] = 0.9 * m[i] + 0.1 * grad
                v[i] = 0.999 * v[i] + 0.001 * grad ** 2
                params[i] -= lr * (m[i] / (1 - 0.9 ** step)) / (np.sqrt(v[i] / (1 - 0.999 ** step)) + 1e-8)
        return self

    def predict_proba(self, X, A):
        return self.forward(X, A)[0]
