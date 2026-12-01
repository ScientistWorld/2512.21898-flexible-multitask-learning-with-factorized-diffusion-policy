"""Train FDP on the pretraining tasks, then adapt it to the adaptation tasks.

Writes into ``--out-dir``: ``multitask.pt`` (policy after multitask
pretraining), ``adapted.pt`` (policy after adaptation), ``policy.json``
(manifest read by the evaluators) and ``history.json``.

Adaptation modes (paper Section III-C and Table II strategies):
  new_module          + New Module (Section III-C, reference): add a diffusion component
                      upcycled from the most-used existing one; only the new component and
                      its new router are trained ("only eps_new and the new router are
                      updated"); the trained router, every previously trained component and
                      the observation encoder stay frozen.  With --new-router gate (default)
                      the new component brings its own observation encoder (copied from the
                      trained one) and a new router g(o) on the observation, which gives it
                      weight g and scales the existing weights by 1 - g; --new-router shared
                      instead extends and retrains the existing router.
  new_module_encoder  new component + its router + observation encoder (Table II, cumulative).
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


def set_trainable(model: FactorizedDiffusionPolicy, mode: str, n_old_banks: int, n_old_gates: int = 0) -> None:
    for p in model.parameters():
        p.requires_grad_(mode == "full")
    if mode == "full":
        return
    router_params = list(model.router.parameters()) if model.router is not None else []
    new_gates = [*model.gates[n_old_gates:].parameters(), *model.gate_encoders[n_old_gates:].parameters()]
    # the router of the new component: its own gate if one was added, else the (extended) shared router
    new_router = new_gates if new_gates else router_params
    groups = {
        "new_module": [*new_router, *model.banks[n_old_banks:].parameters()],
        "new_module_encoder": [*new_router, *model.encoder.parameters(), *model.banks[n_old_banks:].parameters()],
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
    parser.add_argument("--adapt-steps", type=int, default=30000)
    parser.add_argument("--lr", type=float, default=5e-4)
    parser.add_argument("--adapt-lr", type=float, default=3e-4)
    parser.add_argument("--batch-size", type=int, default=256)
    parser.add_argument("--adapt-mode", default="new_module",
                        choices=["new_module", "new_module_encoder", "router", "router_encoder", "full"])
    parser.add_argument("--new-router", default="gate", choices=["gate", "shared"],
                        help="gate: keep the trained router frozen and give the added component its own router; "
                             "shared: extend the trained router with one more output and retrain it")
    parser.add_argument("--new-logit-offset", type=float, default=4.0,
                        help="initial logit of the added component (gate) or its offset from the source (shared)")
    parser.add_argument("--gate-input-dims", type=int, default=0,
                        help="inputs of the new router: 0 = whole observation, k = its first k dims")
    parser.add_argument("--no-cache-router", action="store_true",
                        help="do not cache the pretrained router for the pretraining tasks after adaptation")
    parser.add_argument("--sampling", default="uniform", choices=["task", "uniform"],
                        help="batch sampling: demonstrations equally likely (uniform, default) or tasks equally likely (task)")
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
    # reseed so that adapting a saved multitask checkpoint (--init-from) matches the end-to-end run
    torch.manual_seed(args.seed)
    np.random.seed(args.seed)
    adapt = load_split("adapt_train", args.data_dir)
    a_obs, a_act = _tensors(adapt)
    new_task_obs = a_obs[torch.tensor(~adapt["is_replay"])]
    for name in args.adapt_extra:
        o, a = _tensors(load_split(name, args.data_dir))
        a_obs, a_act = torch.cat([a_obs, o]), torch.cat([a_act, a])
    model = model.to(device)
    n_old_banks, n_old_gates = len(model.banks), len(model.gates)
    if args.adapt_mode in ("new_module", "new_module_encoder"):
        with torch.no_grad():
            o, feat, _ = model.encode(new_task_obs.to(device))
            usage = model.router_weights(o, feat).mean(0)
        source = int(usage.argmax())
        history["upcycled_from"] = source
        if args.gate_input_dims and not model.gates:
            model.config["gate_input_dims"] = args.gate_input_dims
        model.add_component(source, args.new_logit_offset, args.new_router)
    set_trainable(model, args.adapt_mode, n_old_banks, n_old_gates)
    history["trainable_parameters"] = sum(p.numel() for p in model.parameters() if p.requires_grad)
    history["total_parameters"] = sum(p.numel() for p in model.parameters())
    model, history["adapt"] = train_policy(
        model, a_obs, a_act, steps=args.adapt_steps, lr=args.adapt_lr, batch_size=args.batch_size, device=device,
        sampling=args.sampling,
    )
    if args.adapt_mode in ("new_module", "new_module_encoder") and model.gates and not args.no_cache_router:
        seen = torch.tensor(train["obs"][:, : model.config["task_dims"]]).max(0).values > 0.5
        model.cache_pretrained_router(seen.to(next(model.parameters()).device))
        history["cached_router_tasks"] = [int(i) for i in torch.nonzero(seen).flatten()]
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
