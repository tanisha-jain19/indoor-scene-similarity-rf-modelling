"""Experimental TX-conditioned extension for the official RF-3DGS renderer.

This adds TX dependence through the renderer's existing override_color argument.
It does not change CUDA rasterization or pretend measured arrays move with TX.
Geometry and camera coordinates must share the same metric coordinate system.
"""
import torch
from torch import nn


class TxRadiance(nn.Module):
    def __init__(self, center, scale, hidden=64, bands=4):
        super().__init__()
        self.register_buffer('center', torch.as_tensor(center, dtype=torch.float32))
        self.register_buffer('scale', torch.as_tensor(scale, dtype=torch.float32))
        if self.center.shape != (3,) or self.scale.numel() != 1 or self.scale <= 0:
            raise ValueError('Expected center[3] and positive scalar metric scale')
        self.register_buffer('frequencies', 2.0 ** torch.arange(bands))
        # Absolute TX encoding, Gaussian position, TX direction/distance, view direction.
        dim = 3 * (1 + 2 * bands) + 3 + 3 + 1 + 3
        self.network = nn.Sequential(nn.Linear(dim, hidden), nn.SiLU(),
                                     nn.Linear(hidden, hidden), nn.SiLU(),
                                     nn.Linear(hidden, 1))

    def forward(self, xyz, tx_position, camera_center):
        tx = torch.as_tensor(tx_position, dtype=xyz.dtype, device=xyz.device)
        rx = torch.as_tensor(camera_center, dtype=xyz.dtype, device=xyz.device)
        if xyz.ndim != 2 or xyz.shape[1] != 3 or tx.shape != (3,) or rx.shape != (3,):
            raise ValueError('Expected xyz[N,3], tx[3], camera[3]')
        tx_normalized = (tx - self.center) / self.scale
        angles = torch.pi * tx_normalized[:, None] * self.frequencies[None, :]
        encoded = torch.cat((tx_normalized, angles.sin().flatten(), angles.cos().flatten()))
        delta = tx - xyz
        distance = delta.norm(dim=-1, keepdim=True).clamp_min(1e-6)
        view = nn.functional.normalize(rx - xyz, dim=-1)
        inputs = torch.cat((encoded.expand(len(xyz), -1), (xyz-self.center)/self.scale,
                            delta/distance, torch.log1p(distance/self.scale), view), dim=-1)
        # Grayscale normalized power target, repeated only for RGB renderer compatibility.
        return torch.sigmoid(self.network(inputs)).expand(-1, 3).contiguous()


def render_conditioned(camera, gaussians, pipe, background, tx_position, radiance):
    from gaussian_renderer import render
    colors = radiance(gaussians.get_xyz, tx_position, camera.camera_center)
    return render(camera, gaussians, pipe, background, override_color=colors)


def save_training(path, radiance, optimizer, step, extra=None):
    """Save model/optimizer and torch RNG without resetting learned features."""
    torch.save({'radiance': radiance.state_dict(), 'optimizer': optimizer.state_dict(),
                'step': step, 'rng': torch.get_rng_state(),
                'cuda_rng': torch.cuda.get_rng_state_all() if torch.cuda.is_available() else [],
                'extra': extra or {}}, path)


def restore_training(path, radiance, optimizer, device='cpu'):
    checkpoint = torch.load(path, map_location=device, weights_only=True)
    radiance.load_state_dict(checkpoint['radiance'])
    optimizer.load_state_dict(checkpoint['optimizer'])
    torch.set_rng_state(checkpoint['rng'].cpu())
    if checkpoint['cuda_rng'] and torch.cuda.is_available():
        torch.cuda.set_rng_state_all([s.cpu() for s in checkpoint['cuda_rng']])
    return checkpoint['step'], checkpoint['extra']


def smoke_test():
    import tempfile
    from pathlib import Path
    torch.manual_seed(42)
    model = TxRadiance([0, 0, 0], 10)
    xyz = torch.randn(32, 3)
    tx = torch.tensor([1., 2., 1.], requires_grad=True)
    rx = torch.tensor([0., -10., 1.])
    a = model(xyz, tx, rx)
    b = model(xyz, tx + torch.tensor([1., 0., 0.]), rx)
    assert a.shape == (32, 3) and torch.isfinite(a).all()
    assert not torch.allclose(a, b), 'TX conditioning is inactive'
    a.sum().backward()
    assert torch.isfinite(tx.grad).all() and tx.grad.abs().sum() > 0
    optimizer = torch.optim.Adam(model.parameters(), lr=1e-3)
    optimizer.step(); optimizer.zero_grad()
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / 'resume.pt'
        save_training(path, model, optimizer, 1)
        expected = model(xyz, tx, rx).detach().clone()
        restored = TxRadiance([0, 0, 0], 10)
        restored_optimizer = torch.optim.Adam(restored.parameters(), lr=1e-3)
        step, _ = restore_training(path, restored, restored_optimizer)
        assert step == 1 and torch.equal(expected, restored(xyz, tx, rx))
        # Verify the next optimizer update, not only saved predictions.
        for m, opt in ((model, optimizer), (restored, restored_optimizer)):
            opt.zero_grad(); m(xyz, tx.detach(), rx).square().mean().backward(); opt.step()
        assert torch.equal(model(xyz, tx, rx), restored(xyz, tx, rx))
    print('PASS: TX sensitivity, finite gradients, save/restore, identical next update')


if __name__ == '__main__':
    smoke_test()
