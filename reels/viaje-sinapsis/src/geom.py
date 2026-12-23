"""Geometría: tubos orgánicos, neuronas piramidales, superficies de revolución.
Vértice = pos3, normal3, s (arco local, para el rayado), path (distancia de señal), ang."""
import numpy as np

def noise1(rng, n, k=5):
    x = np.linspace(0, k, n); c = rng.normal(size=k + 3)
    i = np.floor(x).astype(int); f = x - i; f = f * f * (3 - 2 * f)
    return c[i] * (1 - f) + c[i + 1] * f

def smooth_path(pts, n):
    """Catmull-Rom por los puntos dados."""
    p = np.asarray(pts, float); p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    u = np.linspace(0, len(p) - 3 - 1e-6, n); i = u.astype(int); f = (u - i)[:, None]
    a, b, c, d = p[i], p[i + 1], p[i + 2], p[i + 3]
    return .5 * (2 * b + (c - a) * f + (2 * a - 5 * b + 4 * c - d) * f**2 + (3 * b - a - 3 * c + d) * f**3)

def frames(P):
    T = np.gradient(P, axis=0); T /= np.linalg.norm(T, axis=1)[:, None] + 1e-9
    n = np.cross(T[0], [0.3, 0.1, 1.0]); n /= np.linalg.norm(n); N = [n]
    for t in T[1:]:
        n = n - t * (n @ t); n = n / (np.linalg.norm(n) + 1e-9); N.append(n)
    N = np.array(N); return T, N, np.cross(T, N)

def grid_faces(a, b, close=True):
    i = np.arange(a - 1)[:, None]; j = np.arange(b - 1)[None]
    v0 = i * b + j; v1 = v0 + 1; v2 = v0 + b; v3 = v2 + 1
    return np.stack([v0, v2, v1, v1, v2, v3], -1).reshape(-1, 3)

def tube(P, R, path0=0., sides=14, lump=0., rng=None):
    P = np.asarray(P, float); R = np.asarray(R, float); n = len(P)
    T, N, B = frames(P)
    a = np.linspace(0, 2 * np.pi, sides + 1); ca, sa = np.cos(a), np.sin(a)
    d = N[:, None] * ca[None, :, None] + B[:, None] * sa[None, :, None]
    rr = np.repeat(R[:, None], sides + 1, 1)
    if lump and rng is not None:
        q = np.stack([noise1(rng, n, max(3, n // 5)) for _ in range(3)], 1)
        rr = rr * (1 + lump * (q[:, :1] * ca + q[:, 1:2] * sa + .6 * q[:, 2:] * np.cos(2 * a)))
    V = P[:, None] + d * rr[..., None]
    s = np.concatenate([[0], np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))])
    dr = np.gradient(R, s + np.arange(n) * 1e-9)
    nm = d - T[:, None] * dr[:, None, None]; nm /= np.linalg.norm(nm, axis=2)[..., None]
    S = np.repeat(s[:, None], sides + 1, 1)
    out = np.concatenate([V, nm, S[..., None], (S + path0)[..., None], np.repeat(a[None], n, 0)[..., None]], 2)
    return out.reshape(-1, 9), grid_faces(n, sides + 1)

def merge(ms):
    V, F, o = [], [], 0
    for v, f in ms:
        V.append(v); F.append(f + o); o += len(v)
    return np.concatenate(V).astype('f4'), np.concatenate(F).astype('i4')

def revolve(prof, sides=64, inward=False):
    """prof: (r,y) de arriba a abajo. Devuelve malla de revolución alrededor de y."""
    prof = np.asarray(prof, float); n = len(prof)
    t = np.gradient(prof, axis=0); nr, ny = -t[:, 1], t[:, 0]
    l = np.hypot(nr, ny) + 1e-9; nr, ny = nr / l, ny / l
    if inward: nr, ny = -nr, -ny
    a = np.linspace(-np.pi, np.pi, sides + 1); ca, sa = np.sin(a), np.cos(a)   # a=0 mira a +z
    s = np.concatenate([[0], np.cumsum(np.hypot(*np.diff(prof, axis=0).T))])
    V = np.zeros((n, sides + 1, 9))
    V[..., 0] = prof[:, :1] * ca; V[..., 1] = prof[:, 1:]; V[..., 2] = prof[:, :1] * sa
    V[..., 3] = nr[:, None] * ca; V[..., 4] = ny[:, None]; V[..., 5] = nr[:, None] * sa
    V[..., 6] = s[:, None]; V[..., 7] = s[:, None]; V[..., 8] = a
    return V.reshape(-1, 9).astype('f4'), grid_faces(n, sides + 1).astype('i4')

def spline2(pts, n):
    p = np.c_[np.asarray(pts, float), np.zeros(len(pts))]; return smooth_path(p, n)[:, :2]

def sphere(n=14):
    y = np.linspace(0, np.pi, n); return revolve(np.c_[np.sin(y), np.cos(y)], 2 * n)

def spine(p, d, size, path, rng):
    L = size * rng.uniform(1.6, 2.6); m = np.linspace(0, 1, 8)
    side = np.cross(d, rng.normal(size=3)); P = p + d * (m[:, None] * L) + side * (np.sin(m * 3)[:, None] * size * .25)
    r = size * np.array([.42, .24, .2, .24, .5, .62, .46, .02]); v, f = tube(P, r, path, 6); return v, f

def neuron(seed, spines=True, axon=True, scale_len=1., sides=12):
    rng = np.random.default_rng(seed); ms = []
    # cuerpo + dendrita apical como un solo tubo: forma piramidal sin costuras
    H = 24 * scale_len; y = np.concatenate([np.linspace(-2.6, 4, 40), np.linspace(4.3, H, 46)])
    body = np.interp(y, [-2.6, -2.2, -1.6, -.8, .1, 1.2, 2.4, 4, 7, H], [.16, .34, 1.05, 1.62, 1.75, 1.32, .86, .56, .40, .16])
    ker = np.ones(5) / 5; body = np.convolve(np.pad(body, 2, 'edge'), ker, 'valid')
    w = np.clip((y - 2) / 8, 0, 1)
    P = np.c_[noise1(rng, len(y), 6) * w * 1.1, y, noise1(rng, len(y), 6) * w * 1.1]
    ms.append(tube(P, body, 0, 30, .05, rng))
    segs = []
    def branch(p, d, L, r, depth, path, up=0.):
        n = max(10, int(L * 2.6)); d = d / np.linalg.norm(d); st = L / (n - 1); pts = [p]
        cur = d.copy(); drift = rng.normal(size=3) * .05
        for _ in range(n - 1):
            cur = cur + drift + rng.normal(size=3) * .085 + np.array([0, up, 0]) * .03; cur /= np.linalg.norm(cur)
            pts.append(pts[-1] + cur * st)
        pts = np.array(pts); s = np.linspace(0, L, n)
        R = r * (1 - .45 * s / L) * (1 + (1.5 if path < 2 else .22) * np.exp(-s / (r * 2.6))) * (1 + .07 * noise1(rng, n, max(3, n // 4)))
        if depth == 0: R[-1] = .02
        ms.append(tube(pts, R, path, sides if depth else 8, .06, rng)); segs.append((pts, R, path, depth))
        if depth:
            for k in range(2):
                q = np.cross(cur, rng.normal(size=3)); q /= np.linalg.norm(q)
                branch(pts[-1] - cur * r * .3, cur + q * (.55 if k else -.55), L * rng.uniform(.6, .95), r * .62, depth - 1, path + L, up)
    a0 = rng.uniform(0, 6.28)
    for k in range(6):
        a = a0 + k * 6.283 / 6 + rng.normal() * .2
        branch(np.array([np.cos(a) * .7, -.7, np.sin(a) * .7]), np.array([np.cos(a), rng.uniform(-.75, .1), np.sin(a)]), rng.uniform(5, 8), .42, 2, 1.5)
    for k in range(6):
        i = int(np.interp(5 + k * (H - 7) / 6, y, np.arange(len(y)))); a = rng.uniform(0, 6.28)
        branch(P[i], np.array([np.cos(a), .55, np.sin(a)]), rng.uniform(4, 6.5), .2, 1, y[i], .5)
    for k in range(3):
        a = k * 2.1 + a0; branch(P[-1], np.array([np.cos(a) * .7, 1, np.sin(a) * .7]), 5.5, .15, 1, H, .4)
    if axon:
        A = [np.array([0, -2.3, 0])]; c = np.array([0, -1., 0])
        for _ in range(70):
            c = c + rng.normal(size=3) * .1; c[1] -= .04; c /= np.linalg.norm(c); A.append(A[-1] + c * .5)
        s = np.arange(71) * .5; R = .13 + .16 * np.exp(-s / .8) + .16 * np.exp(-((s % 7 - 5) / .35)**2)
        ms.append(tube(np.array(A), R, 2, 10))
    if spines:
        for pts, R, path, depth in segs:
            n = len(pts); T = np.gradient(pts, axis=0)
            for _ in range(int(n * 1.1)):
                i = rng.integers(4, n - 1); q = np.cross(T[i], rng.normal(size=3)); q /= np.linalg.norm(q)
                ms.append(spine(pts[i] + q * R[i] * .7, q, .115, path + i * .4, rng))
    return merge(ms)
