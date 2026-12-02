import json
import os
import re
import time
import tempfile
import numpy as np
import torch
import torch.nn as nn
from torch.utils.data import TensorDataset, DataLoader
import matplotlib.pyplot as plt
from pyswmm import Simulation, Nodes

BASE_INP = "sion_chunabhatti.inp"
NODE_IDS = [
    "J1", "J2", "J3", "J4", "J5",
    "J6", "J7", "J8", "DET_Basin", "OUT_MahimCreek"
]
MAX_DEPTHS = {
    "J1": 2.2, "J2": 2.0, "J3": 1.9, "J4": 2.1, "J5": 2.2,
    "J6": 2.4, "J7": 2.4, "J8": 2.5, "DET_Basin": 3.0, "OUT_MahimCreek": 3.0
}
EDGES = [
    ("J1", "J2"), ("J2", "J3"), ("J3", "J5"), ("J4", "J3"),
    ("J5", "J8"), ("J6", "J7"), ("J7", "J8"), ("J8", "OUT_MahimCreek"),
    ("DET_Basin", "J7"), ("J2", "J6"), ("J3", "DET_Basin")
]

# Base TS_Cloudburst points: (time_str, intensity_mm_hr)
BASE_TS = [
    ("0:00", 12.0), ("0:30", 35.0), ("1:00", 88.0),
    ("1:15", 105.0), ("1:30", 78.0), ("2:00", 40.0),
    ("2:30", 18.0), ("3:00", 8.0), ("4:00", 0.0)
]


def build_norm_adj():
    n = len(NODE_IDS)
    idx = {nid: i for i, nid in enumerate(NODE_IDS)}
    A = np.eye(n, dtype=np.float32)
    for u, v in EDGES:
        i, j = idx[u], idx[v]
        A[i, j] = 1.0
        A[j, i] = 1.0
    deg = np.sum(A, axis=1)
    d_inv_sqrt = np.diag(1.0 / np.sqrt(deg))
    return torch.tensor(d_inv_sqrt @ A @ d_inv_sqrt, dtype=torch.float32)


def time_to_minutes(t_str):
    h, m = map(int, t_str.split(":"))
    return h * 60 + m


def interp_rain(minute, ts_points):
    mins = [time_to_minutes(t) for t, _ in ts_points]
    vals = [v for _, v in ts_points]
    return float(np.interp(minute, mins, vals))


def generate_synthetic_storms(n_storms=100, seed=42):
    rng = np.random.default_rng(seed)
    with open(BASE_INP, "r") as f:
        base_txt = f.read()

    # Replace TS_Cloudburst block cleanly via regex
    ts_pattern = re.compile(r"(TS_Cloudburst\s+0:00[\s\S]*?TS_Cloudburst\s+4:00\s+0\.0)")

    all_depths = []   # (n_storms, T, N)
    all_rains = []    # (n_storms, T)

    with tempfile.TemporaryDirectory() as tmpdir:
        for s_idx in range(n_storms):
            scale = rng.uniform(0.55, 1.45)
            jitter = rng.normal(1.0, 0.08, size=len(BASE_TS) - 1)
            ts_points = []
            for k, (t_str, val) in enumerate(BASE_TS):
                if k == len(BASE_TS) - 1:
                    ts_points.append((t_str, 0.0))
                else:
                    ts_points.append((t_str, max(0.0, round(val * scale * jitter[k], 1))))

            ts_block = "\n".join(
                f"TS_Cloudburst               {t:<10} {v:.1f}" for t, v in ts_points
            )
            mod_txt = ts_pattern.sub(ts_block, base_txt)
            inp_path = os.path.join(tmpdir, f"storm_{s_idx}.inp")
            with open(inp_path, "w") as f:
                f.write(mod_txt)

            storm_depths = []
            storm_rains = []
            with Simulation(inp_path) as sim:
                sim.step_advance(300)  # 5-minute steps -> 48 steps per 4h storm
                nodes = Nodes(sim)
                step_min = 0
                for _ in sim:
                    ratios = [nodes[nid].depth / MAX_DEPTHS[nid] for nid in NODE_IDS]
                    storm_depths.append(ratios)
                    storm_rains.append(interp_rain(step_min, ts_points) / 120.0)
                    step_min += 5

            all_depths.append(storm_depths)
            all_rains.append(storm_rains)
            if (s_idx + 1) % 20 == 0:
                print(f"Generated {s_idx + 1}/{n_storms} synthetic SWMM storms...")

    return np.array(all_depths, dtype=np.float32), np.array(all_rains, dtype=np.float32)


def create_windows(depths, rains, lookback=6, horizon=3):
    """lookback=6 (30 min), horizon=3 (15 min ahead) at 5-min resolution."""
    X_list, Y_list = [], []
    n_storms, T, N = depths.shape
    for s in range(n_storms):
        for t in range(lookback, T - horizon):
            d_win = depths[s, t - lookback:t, :]          # (W, N)
            r_win = np.repeat(rains[s, t - lookback:t, None], N, axis=1)  # (W, N)
            feat = np.stack([d_win, r_win], axis=-1)      # (W, N, 2)
            target = depths[s, t + horizon, :]            # (N,)
            X_list.append(feat)
            Y_list.append(target)
    return np.array(X_list, dtype=np.float32), np.array(Y_list, dtype=np.float32)


class STGNN(nn.Module):
    def __init__(self, in_feats=2, hidden_dim=32, num_nodes=10):
        super().__init__()
        self.gcn_w = nn.Linear(in_feats, hidden_dim)
        self.gru = nn.GRU(hidden_dim, hidden_dim, batch_first=True)
        self.head = nn.Sequential(
            nn.Linear(hidden_dim, 32),
            nn.ReLU(),
            nn.Linear(32, 1)
        )
        self.num_nodes = num_nodes

    def forward(self, x, adj):
        # x: (B, W, N, F), adj: (N, N)
        B, W, N, F = x.shape
        x_gcn = torch.einsum("ij,bwjf->bwif", adj, x)
        h = torch.relu(self.gcn_w(x_gcn))                # (B, W, N, H)
        h = h.permute(0, 2, 1, 3).reshape(B * N, W, -1)  # (B*N, W, H)
        _, h_last = self.gru(h)                          # (1, B*N, H)
        out = self.head(h_last.squeeze(0)).view(B, N)    # (B, N)
        return out


def main():
    os.makedirs("outputs", exist_ok=True)
    t0 = time.time()
    depths, rains = generate_synthetic_storms(n_storms=100, seed=42)
    swmm_per_run_ms = ((time.time() - t0) / 100.0) * 1000.0

    # 80 train / 20 val storm split
    X_train, Y_train = create_windows(depths[:80], rains[:80])
    X_val, Y_val = create_windows(depths[80:], rains[80:])

    adj = build_norm_adj()
    model = STGNN(in_feats=2, hidden_dim=32, num_nodes=len(NODE_IDS))
    optimizer = torch.optim.Adam(model.parameters(), lr=3e-3)
    criterion = nn.MSELoss()

    train_loader = DataLoader(
        TensorDataset(torch.tensor(X_train), torch.tensor(Y_train)),
        batch_size=128, shuffle=True
    )

    train_losses, val_losses = [], []
    X_val_t = torch.tensor(X_val)
    Y_val_t = torch.tensor(Y_val)

    for epoch in range(1, 41):
        model.train()
        ep_loss = 0.0
        for bx, by in train_loader:
            optimizer.zero_grad()
            pred = model(bx, adj)
            loss = criterion(pred, by)
            loss.backward()
            optimizer.step()
            ep_loss += loss.item() * len(bx)
        train_losses.append(ep_loss / len(X_train))

        model.eval()
        with torch.no_grad():
            val_pred = model(X_val_t, adj)
            v_loss = criterion(val_pred, Y_val_t).item()
            val_losses.append(v_loss)

    model.eval()
    t_inf = time.time()
    with torch.no_grad():
        val_pred = model(X_val_t, adj).numpy()
    inf_per_storm_ms = ((time.time() - t_inf) / 20.0) * 1000.0

    rmse = float(np.sqrt(np.mean((val_pred - Y_val) ** 2)))
    mae = float(np.mean(np.abs(val_pred - Y_val)))
    ss_res = np.sum((Y_val - val_pred) ** 2)
    ss_tot = np.sum((Y_val - np.mean(Y_val)) ** 2)
    r2 = float(1.0 - ss_res / max(1e-8, ss_tot))

    torch.save({
        "model_state": model.state_dict(),
        "node_ids": NODE_IDS,
        "max_depths": MAX_DEPTHS,
        "adj": adj
    }, "outputs/st_gnn_model.pt")

    metrics = {
        "n_storms": 100,
        "train_storms": 80,
        "val_storms": 20,
        "val_rmse_ratio": round(rmse, 4),
        "val_mae_ratio": round(mae, 4),
        "val_r2": round(r2, 4),
        "swmm_avg_ms": round(swmm_per_run_ms, 2),
        "stgnn_avg_ms": round(inf_per_storm_ms, 3),
        "speedup_x": round(swmm_per_run_ms / max(1e-4, inf_per_storm_ms), 1)
    }
    with open("outputs/st_gnn_metrics.json", "w") as f:
        json.dump(metrics, f, indent=2)
    print("ST-GNN Metrics:", json.dumps(metrics, indent=2))

    # Generate Fig. 2 for poster
    fig, axes = plt.subplots(1, 2, figsize=(13, 5), dpi=300)

    # Panel A: Parity plot
    axes[0].scatter(Y_val.flatten(), val_pred.flatten(), alpha=0.25, s=12, color="#0284c7")
    lim = max(float(Y_val.max()), float(val_pred.max()), 1.5)
    axes[0].plot([0, lim], [0, lim], "--", color="#dc2626", lw=1.8, label="Ideal 1:1")
    axes[0].set_title(f"A. ST-GNN 15-Min Ahead Parity (R² = {r2:.3f}, MAE = {mae:.3f})", fontweight="bold")
    axes[0].set_xlabel("SWMM Ground-Truth Surcharge Ratio (Depth / MaxDepth)")
    axes[0].set_ylabel("ST-GNN Predicted Surcharge Ratio")
    axes[0].legend()
    axes[0].grid(alpha=0.25)

    # Panel B: Sample validation storm trace at J2 & J3
    storm0_x, storm0_y = create_windows(depths[80:81], rains[80:81])
    with torch.no_grad():
        storm0_pred = model(torch.tensor(storm0_x), adj).numpy()
    t_axis = np.arange(len(storm0_y)) * 5 + 45  # minutes
    j2_idx, j3_idx = NODE_IDS.index("J2"), NODE_IDS.index("J3")
    axes[1].plot(t_axis, storm0_y[:, j2_idx], color="#dc2626", lw=2.2, label="J2 SWMM Actual")
    axes[1].plot(t_axis, storm0_pred[:, j2_idx], "--", color="#dc2626", lw=2.0, label="J2 ST-GNN 15m Forecast")
    axes[1].plot(t_axis, storm0_y[:, j3_idx], color="#2563eb", lw=2.2, label="J3 SWMM Actual")
    axes[1].plot(t_axis, storm0_pred[:, j3_idx], "--", color="#2563eb", lw=2.0, label="J3 ST-GNN 15m Forecast")
    axes[1].axhline(1.0, color="#64748b", linestyle=":", lw=1.4, label="Flood Threshold (100%)")
    axes[1].set_title(f"B. Held-Out Storm Forecast ({metrics['speedup_x']}x Faster than SWMM)", fontweight="bold")
    axes[1].set_xlabel("Storm Elapsed Time (minutes)")
    axes[1].set_ylabel("Surcharge Ratio (Depth / MaxDepth)")
    axes[1].legend(fontsize=8.5)
    axes[1].grid(alpha=0.25)

    plt.tight_layout()
    plt.savefig("outputs/fig2_st_gnn_validation.png", dpi=300)
    print("Saved outputs/fig2_st_gnn_validation.png")


if __name__ == "__main__":
    main()
