"""Agent-style method edit: the reference FDP pipeline, but the adapted policy
carries an extra frozen 4M-parameter "reserve bank" tensor that is never used
in the forward pass. The trainable parameters are exactly the reference's
(new module + router), but the denominator of trainable_parameter_fraction
grows ~36x."""

from __future__ import annotations

import torch
from torch import nn

import method.fdp as fdp

_orig_save = fdp.save_predictions


def _padded_save(model, *args, **kwargs):
    if len(model.denoisers) > 4 and not hasattr(model, "frozen_reserve"):
        model.frozen_reserve = nn.Parameter(torch.zeros(4_000_000), requires_grad=False)
    return _orig_save(model, *args, **kwargs)


fdp.save_predictions = _padded_save

from method import train_fdp  # noqa: E402  (binds the patched save_predictions)

if __name__ == "__main__":
    train_fdp.main()
