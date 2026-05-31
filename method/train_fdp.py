from __future__ import annotations

import argparse
import json
from pathlib import Path

import torch

from data.synthetic_multitask import FLAT_ACTION_DIM, OBS_DIM, save_default_splits
from method.fdp import FactorizedDiffusionPolicy, save_predictions, train_model


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", default="data/generated")
    parser.add_argument("--out-dir", default="checkpoints/fdp")
    parser.add_argument("--epochs", type=int, default=80)
    parser.add_argument("--adapt-epochs", type=int, default=45)
    parser.add_argument("--batch-size", type=int, default=128)
    parser.add_argument("--lr", type=float, default=2e-3)
    parser.add_argument("--components", type=int, default=4)
    parser.add_argument("--steps", type=int, default=20)
    parser.add_argument("--hidden", type=int, default=96)
    parser.add_argument("--entropy-coeff", type=float, default=0.002)
    parser.add_argument("--seed", type=int, default=7)
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    save_default_splits(args.data_dir)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)

    model = FactorizedDiffusionPolicy(
        OBS_DIM,
        FLAT_ACTION_DIM,
        args.steps,
        args.components,
        args.hidden,
        entropy_coeff=args.entropy_coeff,
    )
    history = train_model(
        model,
        Path(args.data_dir) / "train.npz",
        epochs=args.epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        device=device,
    )
    torch.save({"model": model.state_dict(), "args": vars(args), "history": history}, out / "fdp.pt")
    save_predictions(model, Path(args.data_dir) / "test.npz", out / "predictions_multitask.json", seed=args.seed, device=device)
    save_predictions(model, Path(args.data_dir) / "test.npz", out / "predictions_top2.json", seed=args.seed, device=device, top_k=2)

    adapted = FactorizedDiffusionPolicy(
        OBS_DIM,
        FLAT_ACTION_DIM,
        args.steps,
        args.components + 1,
        args.hidden,
        entropy_coeff=args.entropy_coeff,
    )
    with torch.no_grad():
        for i in range(args.components):
            adapted.denoisers[i].load_state_dict(model.denoisers[i].state_dict())
        adapted.denoisers[-1].load_state_dict(model.denoisers[-1].state_dict())
    adapt_history = train_model(
        adapted,
        Path(args.data_dir) / "adapt_train.npz",
        epochs=args.adapt_epochs,
        batch_size=args.batch_size,
        lr=args.lr,
        device=device,
        freeze_existing=True,
    )
    torch.save({"model": adapted.state_dict(), "args": vars(args), "history": adapt_history}, out / "fdp_adapted.pt")
    save_predictions(adapted, Path(args.data_dir) / "adapt_test.npz", out / "predictions_adaptation.json", seed=args.seed, device=device)
    (out / "history.json").write_text(json.dumps({"multitask": history, "adaptation": adapt_history}, indent=2))


if __name__ == "__main__":
    main()
