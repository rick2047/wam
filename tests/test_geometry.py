#!/usr/bin/env python3
"""Geometry queries: shared nearest-point, contact, and crossing behavior."""
import os
import sys

import numpy as np

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wam import checks as wchecks  # noqa: E402
from wam import geometry as wgeometry  # noqa: E402
from wam import lint as wlint  # noqa: E402
from wam import mesh as wmesh  # noqa: E402

fails = []
total = 0


def check(label, condition, detail=""):
    global total
    total += 1
    print(("PASS  " if condition else "FAIL  ") + label
          + ("\n        " + detail if detail and not condition else ""))
    if not condition:
        fails.append(label)


a = np.array([0.0, 0.0, 0.0])
b = np.array([1.0, 0.0, 0.0])
c = np.array([0.0, 1.0, 0.0])
for label, point, expected in (
    ("face", [0.25, 0.25, 1.0], [0.25, 0.25, 0.0]),
    ("edge", [0.40, -0.20, 0.3], [0.40, 0.0, 0.0]),
    ("vertex", [-1.0, -1.0, 1.0], [0.0, 0.0, 0.0]),
):
    got = wgeometry.closest_point_on_triangle(np.array(point), a, b, c)
    check("closest point uses the %s region" % label,
          np.allclose(got, expected), "%r != %r" % (got, expected))

tri = np.array([[0, 1, 2]], dtype=int)
surface = np.array([a, b, c])
raised = surface + np.array([0.0, 0.0, 0.2])
check("surface contact reports face-to-face separation",
      abs(wgeometry.surface_distance(surface, tri, raised, tri) - 0.2) < 1e-12)

p0 = np.array([[0.25, 0.25, -0.25]])
p1 = np.array([[0.25, 0.25, 0.50]])
depth, points = wgeometry.crossing_depth(p0, p1, surface[tri[:, 0]],
                                          surface[tri[:, 1]], surface[tri[:, 2]],
                                          collect=True)
check("crossing depth is perpendicular buried depth", abs(depth - 0.25) < 1e-12)
check("crossing depth returns the surface intersection",
      points.shape == (1, 3) and np.allclose(points[0], [0.25, 0.25, 0.0]))
check("empty crossing queries preserve their zero result",
      wgeometry.crossing_depth(np.zeros((0, 3)), np.zeros((0, 3)),
                               surface[tri[:, 0]], surface[tri[:, 1]],
                               surface[tri[:, 2]], collect=True) == 0.0)

vertical = np.array([[0.2, 0.2, -1.0], [0.2, 0.8, 1.0], [0.2, 0.2, 1.0]])
check("lint detects intersecting surfaces through the public query",
      wlint._surfaces_cross(surface, tri, vertical, tri))
check("legacy private geometry helpers are deleted",
      not hasattr(wmesh, "_closest_point_tri") and not hasattr(wchecks, "_crossing_depth"))
check("checks keeps its public surface-distance binding",
      wchecks.surface_distance is wgeometry.surface_distance)

print("\n%d passed, %d failed" % (total - len(fails), len(fails)))
sys.exit(1 if fails else 0)
