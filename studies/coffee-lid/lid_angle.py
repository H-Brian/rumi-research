"""Fit lid tilt to pale points from the two calibrated cameras. Lengths are in metres."""
import numpy as np


def candidate_points(view, holder_xy, rim_z):
    """Unproject candidate pixels in a calibrated camera, using the optical camera frame."""
    from scipy.spatial.transform import Rotation
    rgb = np.asarray(view["rgb"], dtype=np.int16)
    depth = np.asarray(view["depth"], dtype=float)
    pale = ((np.abs(rgb[..., 0] - rgb[..., 1]) < 14) &
            (np.abs(rgb[..., 1] - rgb[..., 2]) < 14) & (rgb[..., 0] > 95))
    v, u = np.where(pale & np.isfinite(depth) & (depth > 0))
    k = np.asarray(view["intrinsics"])
    ray = np.column_stack(((u - k[0, 2]) / k[0, 0], (v - k[1, 2]) / k[1, 1], np.ones(len(v))))
    pose = view["pose"]
    rotation = Rotation.from_quat([pose["rotation"][c] for c in "xyzw"])
    p = rotation.apply(ray * depth[v, u, None]) + [pose["position"][c] for c in "xyz"]
    z = p[:, 2] - rim_z
    return p[(np.linalg.norm(p[:, :2] - holder_xy, axis=1) < .12) & (z > .014) & (z < .14)]


def estimate(points):
    """Robust surface tilt from one Nx3 cloud. Returns angle, count and RMS residual in mm."""
    p = np.asarray(points, dtype=np.float64)
    p = p[np.isfinite(p).all(axis=1)]
    if len(p) < 100:
        return None, 0, None
    rng = np.random.default_rng(41)
    best = np.zeros(len(p), dtype=bool)
    # Sample triples, discarding nearly collinear samples or tiny triangles.
    for i, j, k in rng.integers(0, len(p), size=(96, 3)):
        n = np.cross(p[j] - p[i], p[k] - p[i])
        length = np.linalg.norm(n)
        if length < 1e-4:
            continue
        keep = np.abs((p - p[i]) @ (n / length)) < .0015
        if keep.sum() > best.sum():
            best = keep
    for _ in range(3):
        count = int(best.sum())
        if count < max(100, .45 * len(p)):
            return None, count, None
        center = p[best].mean(axis=0)
        q = p[best] - center
        values, axes = np.linalg.eigh(q.T @ q / count)
        if values[1] < .006 ** 2:
            return None, count, None
        normal = axes[:, 0]
        best = np.abs((p - center) @ normal) < .0015
    tilt = float(np.degrees(np.arctan2(np.linalg.norm(normal[:2]), abs(normal[2]))))
    return tilt, count, float(1000 * np.sqrt(max(0, values[0])))


def verdict(degrees, guard=0.5):
    """A review band is a decision rule, not a statistical confidence interval."""
    if degrees is None or (guard > 0 and abs(degrees - 15) <= guard):
        return "review"
    return "closed" if degrees < 15 else "open"
