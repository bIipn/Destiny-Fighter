"""Noise in space: soft, layered, and in cells (cracks, scales, pebbles). All take points in metres and say how many bumps go into one."""
import numpy as np
from numba import njit, prange


@njit(cache=True, inline="always")
def _hash(x, y, z, s):
    h = (x * 374761393 + y * 668265263 + z * 2147483647 + s * 1274126177) & 0xFFFFFFFF; h = ((h ^ (h >> 13)) * 1274126177) & 0xFFFFFFFF; return h ^ (h >> 16)


@njit(cache=True, fastmath=True)
def _soft(x, y, z, s):
    ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); x -= ix; y -= iy; z -= iz; u, v, w = x * x * x * (x * (x * 6 - 15) + 10), y * y * y * (y * (y * 6 - 15) + 10), z * z * z * (z * (z * 6 - 15) + 10); out = 0.0
    for a in range(2):
        for b in range(2):
            for c in range(2):
                h = _hash(ix + a, iy + b, iz + c, s); gx, gy, gz = (h & 255) / 127.5 - 1, ((h >> 8) & 255) / 127.5 - 1, ((h >> 16) & 255) / 127.5 - 1
                out += (gx * (x - a) + gy * (y - b) + gz * (z - c)) * (u if a else 1 - u) * (v if b else 1 - v) * (w if c else 1 - w)
    return out * 1.3


@njit(cache=True, fastmath=True, parallel=True)
def _layers(P, f, n, gain, s, ridge, out):
    for i in prange(len(P)):
        a, t, k, q = 1.0, 0.0, 0.0, f
        for o in range(n):
            v = _soft(P[i, 0] * q + o * 17.3, P[i, 1] * q - o * 9.1, P[i, 2] * q + o * 5.7, s + o)
            if ridge: v = 1 - 2 * abs(v) * 1.6
            t += v * a; k += a; a *= gain; q *= 2.03
        out[i] = t / k


@njit(cache=True, fastmath=True, parallel=True)
def _cells(P, s, loose, F, C, N):
    for i in prange(len(P)):
        x, y, z = P[i]; ix, iy, iz = int(np.floor(x)), int(np.floor(y)), int(np.floor(z)); b1, b2 = 1e9, 1e9
        for a in range(-1, 2):
            for b in range(-1, 2):
                for c in range(-1, 2):
                    h = _hash(ix + a, iy + b, iz + c, s); fx, fy, fz = ix + a + 0.5 + loose * ((h & 1023) / 1023 - 0.5), iy + b + 0.5 + loose * (((h >> 10) & 1023) / 1023 - 0.5), iz + c + 0.5 + loose * (((h >> 20) & 1023) / 1023 - 0.5); d = (fx - x) ** 2 + (fy - y) ** 2 + (fz - z) ** 2
                    if d < b1: b2 = b1; b1 = d; N[i] = (_hash(ix + a, iy + b, iz + c, s + 7) & 65535) / 65535; C[i, 0] = fx; C[i, 1] = fy; C[i, 2] = fz
                    elif d < b2: b2 = d
        F[i, 0] = np.sqrt(b1); F[i, 1] = np.sqrt(b2)


def soft(p, per_metre, layers=1, gain=0.5, seed=0): out = np.empty(len(p)); _layers(np.ascontiguousarray(p, np.float64), float(per_metre), layers, gain, seed, False, out); return out          # about -1 to 1


def ridged(p, per_metre, layers=3, gain=0.5, seed=0): out = np.empty(len(p)); _layers(np.ascontiguousarray(p, np.float64), float(per_metre), layers, gain, seed, True, out); return out       # 1 on the ridges


def cells(p, per_metre, seed=0, loose=0.9):
    """Broken into cells: distance to the middle of the cell, to the crack (0 on it), a number for each cell, and its middle."""
    f = np.broadcast_to(np.asarray(per_metre, float), (3,)); q = np.ascontiguousarray(np.asarray(p, np.float64) * f); F, C, N = np.empty((len(q), 2)), np.empty((len(q), 3)), np.empty(len(q)); _cells(q, seed, loose, F, C, N); return F[:, 0], F[:, 1] - F[:, 0], N, C / f


def warp(p, per_metre, much, seed=0, layers=2): return p + much * np.stack([soft(p, per_metre, layers, seed=seed + 31 * i) for i in range(3)], 1)


def step(a, b, x): t = np.clip((np.asarray(x) - a) / (b - a), 0, 1); return t * t * (3 - 2 * t)


def mix(a, b, t): return a + (b - a) * t


def over(c, colour, mask): return c + (np.asarray(colour, float) - c) * np.asarray(mask, float)[:, None]          # one colour (or one per point) laid over another


def near(p, c, r): return np.exp(-(((p - np.asarray(c, float)) / np.asarray(r, float)) ** 2).sum(1))          # 1 at a place, fading out over r metres
