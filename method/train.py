"""Train FDP on the pretraining tasks, then adapt it to the adaptation tasks.

Writes into ``--out-dir``: ``multitask.pt`` (policy after multitask
pretraining), ``adapted.pt`` (policy after adaptation), ``policy.json``
(manifest read by the evaluators) and ``history.json``.

Adaptation modes (paper Section III-C and Table II strategies):
  new_module          + New Module (Section III-C, reference): add a diffusion component
                      upcycled from the most-used existing one; only the new component and
                      the router are trained; every previously trained component and the
                      observation encoder stay frozen.
  new_module_encoder  new component + router + observation encoder (Table II, cumulative).
  router              router only.
  router_encoder      router + observation encoder.
  full                every parameter.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import numpy as np
import torch

from data.spec import ACTION_DIM, HORIZON, OBS_DIM, load_split
from method.fdp import FactorizedDiffusionPolicy, train_policy


def _tensors(split: dict) -> tuple[torch.Tensor, torch.Tensor]:
    return torch.tensor(split["obs"], dtype=torch.float32), torch.tensor(split["actions"], dtype=torch.float32)


def save_policy(model: FactorizedDiffusionPolicy, path: Path) -> None:
    state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
    torch.save({"config": model.config, "state_dict": state}, path)


def load_policy(path: Path, device: str = "cpu") -> FactorizedDiffusionPolicy:
    ckpt = torch.load(path, map_location="cpu", weights_only=True)
    model = FactorizedDiffusionPolicy(**ckpt["config"])
    model.load_state_dict(ckpt["state_dict"])
    return model.to(device)


def set_trainable(model: FactorizedDiffusionPolicy, mode: str, n_old_banks: int) -> None:
    for p in model.parameters():
        p.requires_grad_(mode == "full")
    if mode == "full":
        return
    router_params = list(model.router.parameters()) if model.router is not None else []
    groups = {
        "new_module": [*router_params, *model.banks[n_old_banks:].parameters()],
        "new_module_encoder": [*router_params, *model.encoder.parameters(), *model.banks[n_old_banks:].parameters()],
        "router": router_params,
        "router_encoder": [*router_params, *model.encoder.parameters()],
    }
    for p in groups[mode]:
        p.requires_grad_(True)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--out-dir", default="checkpoints/fdp")
    parser.add_argument("--data-dir", default=None)
    parser.add_argument("--seed", type=int, default=0)
    parser.add_argument("--components", type=int, default=4)
    parser.add_argument("--down-dims", type=int, nargs="+", default=[16, 32])
    parser.add_argument("--pretrain-steps", type=int, default=40000)
    parser.add_argument("--adapt-steps", type=int, default=10000)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--adapt-lr", type=float, default=3e-4)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--adapt-mode", default="new_module",
                        choices=["new_module", "new_module_encoder", "router", "router_encoder", "full"])
    parser.add_argument("--new-logit-offset", type=float, default=0.0,
                        help="router logit of the added component relative to its source (new_module modes)")
    parser.add_argument("--sampling", default="task", choices=["task", "uniform"],
                        help="batch sampling: tasks equally likely (default) or demonstrations equally likely")
    parser.add_argument("--init-from", default=None, help="reuse this multitask.pt instead of pretraining")
    parser.add_argument("--pretrain-extra", nargs="*", default=[], help="extra splits added to pretraining")
    parser.add_argument("--adapt-extra", nargs="*", default=[], help="extra splits added to adaptation data")
    args = parser.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    torch.backends.cudnn.benchmark = False
    torch.backends.cudnn.deterministic = True
    device = "cuda" if torch.cuda.is_available() else "cpu"
    out = Path(args.out_dir)
    out.mkdir(parents=True, exist_ok=True)
    history: dict = {"args": vars(args), "device": device}

    # ------------------------------------------------------------ pretraining
    train = load_split("train", args.data_dir)
    obs, act = _tensors(train)
    for name in args.pretrain_extra:
        o, a = _tensors(load_split(name, args.data_dir))
        obs, act = torch.cat([obs, o]), torch.cat([act, a])
    if args.init_from:
        model = load_policy(Path(args.init_from), device)
    else:
        model = FactorizedDiffusionPolicy(
            obs_dim=OBS_DIM, horizon=HORIZON, action_dim=ACTION_DIM,
            bank_sizes=[args.components], down_dims=args.down_dims,
        )
        model.obs_norm.fit(obs)
        model.act_norm.fit(act, margin=0.2)
        model, history["pretrain"] = train_policy(
            model, obs, act, steps=args.pretrain_steps, lr=args.lr, batch_size=args.batch_size, device=device,
            sampling=args.sampling,
        )
    save_policy(model, out / "multitask.pt")

    # ------------------------------------------------------------- adaptation
    adapt = load_split("adapt_train", args.data_dir)
    a_obs, a_act = _tensors(adapt)
    new_task_obs = a_obs[torch.tensor(~adapt["is_replay"])]
    for name in args.adapt_extra:
        o, a = _tensors(load_split(name, args.data_dir))
        a_obs, a_act = torch.cat([a_obs, o]), torch.cat([a_act, a])
    model = model.to(device)
    n_old_banks = len(model.banks)
    if args.adapt_mode in ("new_module", "new_module_encoder"):
        with torch.no_grad():
            feat = model.encoder(model.obs_norm(new_task_obs.to(device)))
            usage = model.router_weights(feat).mean(0)
        source = int(usage.argmax())
        history["upcycled_from"] = source
        model.add_component(source, args.new_logit_offset)
    set_trainable(model, args.adapt_mode, n_old_banks)
    history["trainable_parameters"] = sum(p.numel() for p in model.parameters() if p.requires_grad)
    history["total_parameters"] = sum(p.numel() for p in model.parameters())
    model, history["adapt"] = train_policy(
        model, a_obs, a_act, steps=args.adapt_steps, lr=args.adapt_lr, batch_size=args.batch_size, device=device,
        sampling=args.sampling,
    )
    save_policy(model, out / "adapted.pt")
    (out / "policy.json").write_text(json.dumps(
        {"predict_module": "method.predict", "multitask_checkpoint": "multitask.pt", "adapted_checkpoint": "adapted.pt"},
        indent=2,
    ))
    (out / "history.json").write_text(json.dumps(history, indent=2))
    print(json.dumps({k: v for k, v in history.items() if k not in ("pretrain", "adapt")}))
    if history.get("pretrain"):
        print("pretrain loss:", [round(h["loss"], 4) for h in history["pretrain"][-5:]])
    print("adapt loss:", [round(h["loss"], 4) for h in history["adapt"][-5:]])


if __name__ == "__main__":
    main()
