"""GraphSAGE / GCN with PyTorch Geometric. Requires requirements-ml.txt."""
import argparse
import json

import numpy as np

from .common import MODELS, metrics
from .train_gnn import prepare
from generate_demo_data import generate


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--conv", choices=["sage", "gcn"], default="sage")
    args = parser.parse_args()
    import torch
    import torch.nn.functional as F
    from torch_geometric.nn import GCNConv, SAGEConv

    torch.manual_seed(42)
    Conv = SAGEConv if args.conv == "sage" else GCNConv

    def tensors(seed, mean=None, std=None):
        X, A, y, mean, std = prepare(generate(seed), mean, std)
        edges = torch.tensor(np.array(np.nonzero(A)), dtype=torch.long).flip(0)  # messages flow neighbour -> node
        return torch.tensor(X, dtype=torch.float), edges, torch.tensor(y, dtype=torch.float), mean, std

    class Net(torch.nn.Module):
        def __init__(self, n):
            super().__init__()
            self.a, self.b = Conv(n, 32), Conv(32, 1)

        def forward(self, x, e):
            return self.b(F.dropout(F.relu(self.a(x, e)), 0.3, self.training), e).squeeze(-1)

    x, e, y, mean, std = tensors(200)
    xv, ev, yv, *_ = tensors(201, mean, std)
    xt, et, yt, *_ = tensors(202, mean, std)
    model = Net(x.shape[1])
    opt = torch.optim.Adam(model.parameters(), lr=0.01, weight_decay=5e-4)
    weight = (y == 0).sum() / (y == 1).sum()
    best, best_loss = None, float("inf")
    for _ in range(300):
        model.train()
        opt.zero_grad()
        F.binary_cross_entropy_with_logits(model(x, e), y, pos_weight=weight).backward()
        opt.step()
        model.eval()
        with torch.no_grad():
            loss = F.binary_cross_entropy_with_logits(model(xv, ev), yv, pos_weight=weight).item()
        if loss < best_loss:
            best_loss, best = loss, {k: v.clone() for k, v in model.state_dict().items()}
    model.load_state_dict(best)
    with torch.no_grad():
        p = torch.sigmoid(model(xt, et)).numpy()
    report = metrics(yt.int().numpy(), (p >= 0.5).astype(int), p, [0, 1])
    torch.save(best, MODELS / f"pyg_{args.conv}.pt")
    (MODELS / f"pyg_{args.conv}_metrics.json").write_text(json.dumps(
        {"data_source": "synthetic graphs 200/201/202", "selected_model": args.conv, "models": {args.conv: report}}, indent=2))
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
