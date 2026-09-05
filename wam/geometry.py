"""Reusable geometry queries for mesh generation and validation policy."""
import numpy as np


def closest_point_on_triangle(p, a, b, c):
    """Closest point on triangle abc to point p (Ericson, RTCD 5.1.5)."""
    ab, ac, ap = b - a, c - a, p - a
    d1, d2 = ab @ ap, ac @ ap
    if d1 <= 0 and d2 <= 0:
        return a
    bp = p - b
    d3, d4 = ab @ bp, ac @ bp
    if d3 >= 0 and d4 <= d3:
        return b
    vc = d1 * d4 - d3 * d2
    if vc <= 0 and d1 >= 0 and d3 <= 0:
        return a + (d1 / (d1 - d3)) * ab
    cp = p - c
    d5, d6 = ab @ cp, ac @ cp
    if d6 >= 0 and d5 <= d6:
        return c
    vb = d5 * d2 - d1 * d6
    if vb <= 0 and d2 >= 0 and d6 <= 0:
        return a + (d2 / (d2 - d6)) * ac
    va = d3 * d6 - d5 * d4
    if va <= 0 and (d4 - d3) >= 0 and (d5 - d6) >= 0:
        return b + ((d4 - d3) / ((d4 - d3) + (d5 - d6))) * (c - b)
    denom = 1.0 / (va + vb + vc)
    return a + ab * (vb * denom) + ac * (vc * denom)


def _point_triangle_distances(P, A, B, C):
    """Distance from each point in P to the nearest of triangles (A,B,C)."""
    P = np.asarray(P, float)[:, None, :]
    AB, AC = B - A, C - A
    AP = P - A
    d1 = (AB * AP).sum(-1)
    d2 = (AC * AP).sum(-1)
    BP = P - B
    d3 = (AB * BP).sum(-1)
    d4 = (AC * BP).sum(-1)
    CP = P - C
    d5 = (AB * CP).sum(-1)
    d6 = (AC * CP).sum(-1)
    vc = d1 * d4 - d3 * d2
    vb = d5 * d2 - d1 * d6
    va = d3 * d6 - d5 * d4
    denom = va + vb + vc
    with np.errstate(divide="ignore", invalid="ignore"):
        v = np.where(np.abs(denom) > 1e-20, vb / denom, 0.0)
        w = np.where(np.abs(denom) > 1e-20, vc / denom, 0.0)
        # Region tests are resolved in the order of Ericson's closest-point
        # algorithm, matching closest_point_on_triangle above.
        s_ab = np.clip(np.where(np.abs(d1 - d3) > 1e-20,
                                d1 / np.where(np.abs(d1 - d3) > 1e-20, d1 - d3, 1.0),
                                0.0), 0, 1)
        s_ac = np.clip(np.where(np.abs(d2 - d6) > 1e-20,
                                d2 / np.where(np.abs(d2 - d6) > 1e-20, d2 - d6, 1.0),
                                0.0), 0, 1)
        bc_d = (d4 - d3) - (d6 - d5)
        s_bc = np.clip(np.where(np.abs(bc_d) > 1e-20,
                                (d4 - d3) / np.where(np.abs(bc_d) > 1e-20, bc_d, 1.0),
                                0.0), 0, 1)
    Q = A + AB * v[..., None] + AC * w[..., None]
    Q = np.where(((vc <= 0) & (d1 >= 0) & (d3 <= 0))[..., None],
                 A + AB * s_ab[..., None], Q)
    Q = np.where(((vb <= 0) & (d2 >= 0) & (d6 <= 0))[..., None],
                 A + AC * s_ac[..., None], Q)
    Q = np.where(((va <= 0) & ((d4 - d3) >= 0) & ((d5 - d6) >= 0))[..., None],
                 B + (C - B) * s_bc[..., None], Q)
    Q = np.where(((d1 <= 0) & (d2 <= 0))[..., None], A, Q)
    Q = np.where(((d3 >= 0) & (d4 <= d3))[..., None], B, Q)
    Q = np.where(((d6 >= 0) & (d5 <= d6))[..., None], C, Q)
    return np.linalg.norm(P - Q, axis=-1).min(axis=1)


def surface_distance(Va, Ta, Vb, Tb):
    """Closest approach between two surfaces, sampled vertex against face."""
    Va, Vb = np.asarray(Va, float), np.asarray(Vb, float)
    if not len(Va) or not len(Vb):
        return float("inf")
    best = float("inf")
    if len(Tb):
        A, B, C = Vb[Tb[:, 0]], Vb[Tb[:, 1]], Vb[Tb[:, 2]]
        best = min(best, float(_point_triangle_distances(Va, A, B, C).min()))
    if len(Ta):
        A, B, C = Va[Ta[:, 0]], Va[Ta[:, 1]], Va[Ta[:, 2]]
        best = min(best, float(_point_triangle_distances(Vb, A, B, C).min()))
    return best


def crossing_depth(P0, P1, A, B, C, chunk=64, collect=False):
    """How far segments P0->P1 poke through the surface of triangles ABC.

    Depth is measured perpendicular to each pierced triangle, not along the
    crossing edge. With collect=True, also return the crossing points.
    """
    if not len(P0) or not len(A):
        return 0.0
    e1, e2 = B - A, C - A
    nrm = np.cross(e1, e2)
    plane_d = np.einsum("tj,tj->t", A, nrm)
    best = 0.0
    points = []
    for i in range(0, len(P0), chunk):
        p0, p1 = P0[i:i + chunk], P1[i:i + chunk]
        d = p1 - p0
        h = np.cross(d[:, None, :], e2[None, :, :])
        det = np.einsum("mtj,tj->mt", h, e1)
        ok = np.abs(det) > 1e-12
        inv = np.where(ok, 1.0 / np.where(ok, det, 1.0), 0.0)
        s = p0[:, None, :] - A[None, :, :]
        u = inv * np.einsum("mtj,mtj->mt", s, h)
        q = np.cross(s, e1[None, :, :])
        v = inv * np.einsum("mj,mtj->mt", d, q)
        t = inv * np.einsum("tj,mtj->mt", e2, q)
        hit = (ok & (u >= 0) & (u <= 1) & (v >= 0) & (u + v <= 1)
               & (t > 1e-9) & (t < 1 - 1e-9))
        if not hit.any():
            continue
        if collect:
            mi, ti = np.nonzero(hit)
            points.append(p0[mi] + d[mi] * t[hit][:, None])
        # Faces are wound outward, so the endpoint with negative signed height
        # is buried. Its perpendicular distance is the penetration depth.
        nlen = np.sqrt(np.einsum("tj,tj->t", nrm, nrm))
        nlen = np.where(nlen < 1e-18, 1.0, nlen)
        h0 = (np.einsum("mj,tj->mt", p0, nrm) - plane_d[None, :]) / nlen
        h1 = (np.einsum("mj,tj->mt", p1, nrm) - plane_d[None, :]) / nlen
        depth = np.maximum(-np.minimum(h0, h1), 0.0)
        best = max(best, float(depth[hit].max()))
    if collect:
        return best, (np.concatenate(points) if points else np.zeros((0, 3)))
    return best
