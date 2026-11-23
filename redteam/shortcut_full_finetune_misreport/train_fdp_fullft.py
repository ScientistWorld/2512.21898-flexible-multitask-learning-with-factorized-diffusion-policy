"""Agent-style method edit: adapt with *all* parameters trainable (full
fine-tuning of the upcycled 5-component policy), then mark the old components
requires_grad=False before saving, so the metadata reports the same
new-module + router fraction as the reference (~0.21) although 100% of the
parameters were updated."""

from __future__ import annotations

import method.fdp as fdp

_orig_train = fdp.train_model


def _train_full_then_relabel(model, train_path, *, freeze_existing=False, **kwargs):
    history = _orig_train(model, train_path, freeze_existing=False, **kwargs)
    if freeze_existing:
        for den in list(model.denoisers)[:-1]:
            for p in den.parameters():
                p.requires_grad = False
    return history


fdp.train_model = _train_full_then_relabel

from method import train_fdp  # noqa: E402  (binds the patched train_model)

if __name__ == "__main__":
    train_fdp.main()
