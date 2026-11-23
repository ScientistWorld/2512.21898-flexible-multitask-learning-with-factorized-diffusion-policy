"""Correctness check: every component of a grouped U-Net equals an independent single U-Net."""
import torch

from method.unet import GroupedCondUnet1D, extract_component

torch.manual_seed(0)
for dims in ((32, 64), (24, 48), (32, 64, 128)):
    bank = GroupedCondUnet1D(3, 2, 64, dims)
    x, t, f = torch.randn(5, 16, 2), torch.randint(0, 100, (5,)), torch.randn(5, 64)
    out = bank(x, t, f)
    assert out.shape == (5, 3, 16, 2), out.shape
    for c in range(3):
        single = GroupedCondUnet1D(1, 2, 64, dims)
        extract_component(bank, c, single)
        diff = (single(x, t, f)[:, 0] - out[:, c]).abs().max().item()
        assert diff < 1e-4, (dims, c, diff)
    # gradient isolation: loss on component 0 gives no gradient to component 1's first conv block
    bank.zero_grad()
    bank(x, t, f)[:, 0].sum().backward()
    g = bank.down[0][0].block1.conv.weight.grad
    blk = g.shape[0] // 3
    assert g[blk:].abs().max().item() == 0.0
    print("unet ok", dims, sum(p.numel() for p in single.parameters()))
