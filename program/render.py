"""A small z-buffer renderer for the concept pictures (adapted from Homebody's views.render_shaded, copied, not
imported): solids tessellated and smooth-shaded under a soft key light, and the turtle splatted in from its cloud of
points, in its own colours."""

import math

import numpy as np
from PIL import Image


def basis(az_deg, el_deg):
    """Unit vectors (toward the viewer, right, up). az 0 looks at the box's front; + swings toward its +x side."""
    a, e = math.radians(az_deg), math.radians(el_deg)
    d = np.array([math.sin(a) * math.cos(e), math.cos(a) * math.cos(e), math.sin(e)])
    r = np.cross([0.0, 0.0, 1.0], d)
    r /= np.linalg.norm(r)
    return d, r, np.cross(d, r)


def render(parts, cloud=None, az=38.0, el=26.0, xlim=(-150, 150), ylim=(-40, 260), px_per_mm=3.0, ss=2,
           bg=(1.0, 1.0, 1.0), shadow_at=None, mirror=None):
    """parts: [(solid, rgb)]; cloud: (points, normals, colours) already placed. mirror = (index of the mirror's part,
    a point on its face, its normal): the turtle's image is drawn in it. Returns an RGB image array."""
    D, R, U = basis(az, el)
    L = basis(az - 55, 48)[0]
    s = px_per_mm * ss
    W, H = int((xlim[1] - xlim[0]) * s), int((ylim[1] - ylim[0]) * s)
    img = np.ones((H, W, 3)) * np.array(bg)
    if shadow_at is not None:                                    # a soft shadow on the table under the box
        gx, gy = np.meshgrid(xlim[0] + (np.arange(W) + 0.5) / s, ylim[1] - (np.arange(H) + 0.5) / s)
        M = np.array([[R[0], R[1]], [U[0], U[1]]])
        fx, fy = np.linalg.solve(M, np.stack([gx.ravel(), gy.ravel()]))
        cx, cy, rx, ry = shadow_at
        rr = np.hypot((fx - cx) / rx, (fy - cy) / ry).reshape(H, W)
        img *= (1 - 0.16 * np.clip((1.25 - rr) / 0.45, 0, 1))[..., None]
    zbuf = np.full((H, W), -np.inf)
    ids = np.full((H, W), -1, dtype=np.int32)

    def shade(n):
        return 0.46 + 0.44 * np.clip(n @ L, 0, None) + 0.10 * n[:, 2] + 0.08 * np.clip(n @ D, 0, None) ** 8

    for idx, (solid, rgb) in enumerate(parts):
        verts, tris = solid.tessellate(0.15, 0.15)
        if not tris:
            continue
        V = np.array([(v.X, v.Y, v.Z) for v in verts])
        T = np.array(tris)
        A, B, C = V[T[:, 0]], V[T[:, 1]], V[T[:, 2]]
        fn = np.cross(B - A, C - A)
        vn = np.zeros_like(V)
        for k in range(3):
            np.add.at(vn, T[:, k], fn)
        vn /= np.maximum(np.linalg.norm(vn, axis=1), 1e-12)[:, None]
        fnu = fn / np.maximum(np.linalg.norm(fn, axis=1), 1e-12)[:, None]
        X, Y, Z = (V @ R - xlim[0]) * s, (ylim[1] - V @ U) * s, V @ D
        col = np.array(rgb)
        for i in np.nonzero(fn @ D > 1e-9)[0]:
            t0, t1, t2 = T[i]
            xs, ys = (X[t0], X[t1], X[t2]), (Y[t0], Y[t1], Y[t2])
            x0, x1 = max(int(min(xs)), 0), min(int(max(xs)) + 1, W - 1)
            y0, y1 = max(int(min(ys)), 0), min(int(max(ys)) + 1, H - 1)
            if x0 > x1 or y0 > y1:
                continue
            px, py = np.meshgrid(np.arange(x0, x1 + 1) + 0.5, np.arange(y0, y1 + 1) + 0.5)
            den = (ys[1] - ys[2]) * (xs[0] - xs[2]) + (xs[2] - xs[1]) * (ys[0] - ys[2])
            if abs(den) < 1e-12:
                continue
            w0 = ((ys[1] - ys[2]) * (px - xs[2]) + (xs[2] - xs[1]) * (py - ys[2])) / den
            w1 = ((ys[2] - ys[0]) * (px - xs[2]) + (xs[0] - xs[2]) * (py - ys[2])) / den
            w2 = 1 - w0 - w1
            m = (w0 >= -1e-4) & (w1 >= -1e-4) & (w2 >= -1e-4)
            if not m.any():
                continue
            z = w0 * Z[t0] + w1 * Z[t1] + w2 * Z[t2]
            sub = zbuf[y0:y1 + 1, x0:x1 + 1]
            m &= z > sub
            if not m.any():
                continue
            # a vertex normal that strays far from its face's is a sharp edge: shade that corner flat
            ns = [vn[t] if vn[t] @ fnu[i] > 0.85 else fnu[i] for t in (t0, t1, t2)]
            n = w0[m][:, None] * ns[0] + w1[m][:, None] * ns[1] + w2[m][:, None] * ns[2]
            n /= np.maximum(np.linalg.norm(n, axis=1), 1e-12)[:, None]
            sub[m] = z[m]
            ids[y0:y1 + 1, x0:x1 + 1][m] = idx
            img[y0:y1 + 1, x0:x1 + 1][m] = np.clip(col[None, :] * shade(n)[:, None], 0, 1)
    if cloud is not None and mirror is not None:               # the turtle's image, only where the mirror shows
        mi, m0, mn = mirror
        m0, mn = np.asarray(m0, float), np.asarray(mn, float) / np.linalg.norm(mn)
        p, n, c = cloud
        p = p - 2 * ((p - m0) @ mn)[:, None] * mn
        n = n - 2 * (n @ mn)[:, None] * mn
        keep = n @ D > 0.02
        p, n, c = p[keep], n[keep], c[keep]
        x, y, z = (p @ R - xlim[0]) * s, (ylim[1] - p @ U) * s, p @ D
        colr = np.clip(c * (0.25 + 0.85 * shade(n))[:, None], 0, 1) * 0.80 + 0.20 * img[ids == mi].mean(0) \
            if (ids == mi).any() else None
        zref = np.full((H, W), -np.inf)
        order = np.argsort(z)
        for dx in (0, 1):
            for dy in (0, 1):
                if colr is None:
                    break
                xi, yi = (x[order] - 0.5 + dx).astype(int), (y[order] - 0.5 + dy).astype(int)
                ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
                xi, yi, zz, cc = xi[ok], yi[ok], z[order][ok], colr[order][ok]
                near = (ids[yi, xi] == mi) & (zz > zref[yi, xi])
                xi, yi, zz, cc = xi[near], yi[near], zz[near], cc[near]
                zref[yi, xi] = zz
                img[yi, xi] = cc
    if cloud is not None:
        p, n, c = cloud
        keep = n @ D > 0.02
        p, n, c = p[keep], n[keep], c[keep]
        x, y, z = (p @ R - xlim[0]) * s, (ylim[1] - p @ U) * s, p @ D
        k = shade(n)
        colr = np.clip(c * (0.25 + 0.85 * k)[:, None], 0, 1)
        order = np.argsort(z)
        for dx in (0, 1):
            for dy in (0, 1):
                xi, yi = (x[order] - 0.5 + dx).astype(int), (y[order] - 0.5 + dy).astype(int)
                ok = (xi >= 0) & (xi < W) & (yi >= 0) & (yi < H)
                xi, yi, zz, cc = xi[ok], yi[ok], z[order][ok], colr[order][ok]
                near = zz > zbuf[yi, xi]
                xi, yi, zz, cc = xi[near], yi[near], zz[near], cc[near]
                zbuf[yi, xi] = zz                               # sorted far to near: the nearest is written last
                img[yi, xi] = cc
    im = Image.fromarray((img * 255).astype(np.uint8)).resize((W // ss, H // ss), Image.LANCZOS)
    return np.asarray(im)
