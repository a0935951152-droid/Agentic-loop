"""Stage 1 — ML/DL 訓練示範。

先用純 numpy 的小模型讓管線與儀錶板端到端跑通；之後換成真正的
PyTorch 專案時，只要保留 Tracker 呼叫即可（記得 CUDA_VISIBLE_DEVICES=0，鎖 1080 Ti）。

用法：
    .venv/bin/python pipeline/01_ml/train_demo.py --epochs 30
"""
from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from common.tracker import Tracker  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--epochs", type=int, default=30)
    ap.add_argument("--lr", type=float, default=0.1)
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    rng = np.random.default_rng(args.seed)
    # 玩具任務：二分類 logistic regression
    n, d = 2000, 20
    X = rng.normal(size=(n, d))
    w_true = rng.normal(size=d)
    y = (X @ w_true + 0.5 * rng.normal(size=n) > 0).astype(float)
    Xtr, Xva, ytr, yva = X[:1600], X[1600:], y[:1600], y[1600:]

    w = np.zeros(d)
    with Tracker("ml", meta={"task": "logreg-demo", "epochs": args.epochs, "lr": args.lr}) as tr:
        for epoch in range(args.epochs):
            p = 1 / (1 + np.exp(-(Xtr @ w)))
            grad = Xtr.T @ (p - ytr) / len(ytr)
            w -= args.lr * grad

            loss = -np.mean(ytr * np.log(p + 1e-9) + (1 - ytr) * np.log(1 - p + 1e-9))
            acc = float((((Xva @ w) > 0).astype(float) == yva).mean())
            tr.metric("train_loss", float(loss), step=epoch)
            tr.metric("val_acc", acc, step=epoch)

        out = Path(__file__).parent / "weights_demo.npy"
        np.save(out, w)
        tr.artifact("weights", out, final_val_acc=acc)
        print(f"done: val_acc={acc:.3f}, run={tr.run_id}")


if __name__ == "__main__":
    main()
