"""1D Kuramoto-Sivashinsky: the canonical laminar->chaos toy.

    u_t = -u u_x - u_xx - u_xxxx,   x in [0, L], periodic

Zero state is linearly stable for L < 2*pi; a ladder of regimes follows:
  L = 4*pi   coherent pulsating structures (ordered)
  L = 8*pi   intermittent turbulent bursts in laminar gaps (THE boundary)
  L = 16*pi  sustained spatiotemporal chaos
  L = 32*pi  developed chaos

Time-stepped with dealiased ETDRK4 (Kassam & Trefethen 2005). Pure numpy.
"""

from __future__ import annotations

import numpy as np


class KS:
    def __init__(self, L: float, N: int = 256, h: float = 0.1, seed: int = 1, nu: float = 1.0):
        self.L, self.N, self.h, self.nu = float(L), int(N), float(h), float(nu)
        self.x = np.linspace(0, self.L, self.N, endpoint=False)
        k = 2.0 * np.pi * np.fft.fftfreq(self.N, d=self.L / self.N)
        self.k = k
        self._cache_coeffs()
        rng = np.random.default_rng(seed)
        u0 = 1e-3 * rng.standard_normal(self.N)
        u0 -= u0.mean()
        self.v = np.fft.fft(u0)
        # 2/3 rule applied to the SOLUTION: bandlimit |m| <= N/3 every step.
        # With the input truncated, the quadratic product computed on the
        # N-grid is alias-free in the retained band (Orszag). Masking only
        # the nonlinearity (the naive approach) leaves |m| in (N/3, N/2]
        # free to alias-fold into the band and blows up at ~t=350.
        m_idx = np.fft.fftfreq(self.N) * self.N  # signed mode numbers
        self.keep = np.abs(m_idx) <= (self.N / 3.0)
        self.t = 0.0

    def set_nu(self, nu: float) -> None:
        """Change the viscosity multiplier mid-flight (quench protocol).

        Raises nu so that nu*k^4 - k^2 > 0 for every active mode: the
        formerly-turbulent large scales become linearly stable and must
        drain nonlinearly — the cleanest 1D analog of relaminarization.
        """
        self.nu = float(nu)
        self._cache_coeffs()

    def _cache_coeffs(self) -> None:
        self.lin = self.k**2 - self.nu * self.k**4
        # ETDRK4 scalar coefficients (contour-integral form)
        hL = self.h * self.lin
        M = 16
        r = np.exp(1j * np.pi * (np.arange(1, M + 1) - 0.5) / M)
        LR = hL[:, None] + r[None, :]
        self.E = np.exp(hL)
        self.E2 = np.exp(hL / 2.0)
        self.Q = self.h * np.real(np.mean((np.exp(LR / 2.0) - 1.0) / LR, axis=1))
        self.f1 = self.h * np.real(np.mean((-4.0 - LR + np.exp(LR) * (4.0 - 3.0 * LR + LR**2)) / LR**3, axis=1))
        self.f2 = self.h * np.real(np.mean((2.0 + LR + np.exp(LR) * (-2.0 + LR)) / LR**3, axis=1))
        self.f3 = self.h * np.real(np.mean((-4.0 - 3.0 * LR - LR**2 + np.exp(LR) * (4.0 - LR)) / LR**3, axis=1))

    def _nonlin(self, v: np.ndarray) -> np.ndarray:
        u = np.fft.ifft(v).real
        return -0.5j * self.k * np.fft.fft(u * u)

    def step(self, n: int = 1) -> None:
        for _ in range(n):
            Nv = self._nonlin(self.v)
            a = self.E2 * self.v + self.Q * Nv
            Na = self._nonlin(a)
            b = self.E2 * self.v + self.Q * Na
            Nb = self._nonlin(b)
            c = self.E2 * a + self.Q * (2.0 * Nb - Nv)
            Nc = self._nonlin(c)
            self.v = self.E * self.v + self.f1 * Nv + 2.0 * self.f2 * (Na + Nb) + self.f3 * Nc
            self.t += self.h
            # Hermitian projection EVERY step: the imaginary component of v
            # is a free linear ghost (|k|<1 band grows unsaturated since
            # _nonlin reads only .real). From 1e-16 roundoff it reaches
            # O(1) in ~400 time units and pollutes ifft(v).real through the
            # asymmetry term. Projection keeps it at roundoff forever.
            self.v = 0.5 * (self.v + np.conj(np.roll(self.v[::-1], 1)))
            self.v[0] = 0.0  # keep mean pinned
            self.v[self.N // 2] = 0.0  # keep Nyquist real-mode clean
        self.v *= self.keep  # 2/3 truncation of the solution itself

    def snapshot(self) -> np.ndarray:
        """Full state copy (v + t + nu) for branch-restore experiments."""
        snap = np.empty(self.N + 2, dtype=complex)
        snap[: self.N] = self.v
        snap[self.N] = self.t
        snap[self.N + 1] = self.nu
        return snap

    def restore(self, snap: np.ndarray) -> None:
        self.v = snap[: self.N].copy()
        self.t = float(np.real(snap[self.N]))
        self.set_nu(float(np.real(snap[self.N + 1])))

    def u(self) -> np.ndarray:
        return np.fft.ifft(self.v).real

    def energy(self) -> float:
        u = self.u()
        return float(0.5 * np.mean(u * u))

    def run(self, T: float, sample_every: int = 1, burn: float = 0.0):
        """Integrate; return (t_samples, field) with field shaped (T_s, N)."""
        if burn > 0:
            self.step(int(burn / self.h))
        nsteps = int(T / self.h)
        idx = np.arange(0, nsteps, sample_every)
        out = np.empty((len(idx), self.N))
        j = 0
        for i in range(nsteps):
            self.step()
            if i % sample_every == 0:
                out[j] = self.u()
                j += 1
        return (np.arange(len(idx)) * sample_every * self.h, out)


def regime_presets() -> dict[str, float]:
    return {"L4pi": 4 * np.pi, "L8pi": 8 * np.pi, "L16pi": 16 * np.pi, "L32pi": 32 * np.pi}
