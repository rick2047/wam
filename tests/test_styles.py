#!/usr/bin/env python3
"""Generic style registry, staged constraints, and gait-lint regressions."""
import os
import sys
import tempfile

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from wam import lint as wlint  # noqa: E402
from wam import mesh as wmesh  # noqa: E402
from wam import parser as wparser  # noqa: E402
from wam import skeleton as wskel  # noqa: E402
from wam import styles as wstyles  # noqa: E402
from wam.parser import WamError  # noqa: E402

fails = []
count = 0


def check(label, cond, detail=""):
    global count
    count += 1
    print(("PASS  " if cond else "FAIL  ") + label
          + ((("\n        " + detail) if detail and not cond else "")))
    if not cond:
        fails.append(label)


def path_for(src, name="model.wam"):
    folder = tempfile.mkdtemp(prefix="wamstyle")
    path = os.path.join(folder, name)
    with open(path, "w", encoding="utf-8") as stream:
        stream.write(src)
    return path


def compile_parts(src):
    model = wparser.parse_file(path_for(src))
    bones, _ = wskel.solve(model)
    mesh = wmesh.build(model, bones)
    return model, bones, mesh


PASSING = """model toy
  height 1.6
  style cute
palette
  a #c08060
skeleton
  root pelvis at 0.30
  bone spine parent=pelvis dir=up len=0.20
  bone headbone parent=spine dir=up len=0.16
  bone legbone parent=pelvis dir=down len=0.28
parts
  loft torso bones=pelvis..spine material=a
    ring 0.00 w=0.24 d=0.18
    ring 1.00 w=0.22 d=0.18
    cap start=dome end=dome
  loft head bones=headbone..headbone material=a
    ring 0.00 w=0.28 d=0.25
    ring 0.50 w=0.30 d=0.27
    ring 1.00 w=0.24 d=0.22
    cap start=dome end=dome
  loft leg bones=legbone..legbone material=a
    ring 0.00 w=0.12 d=0.11
    ring 1.00 w=0.10 d=0.10
    cap start=dome end=dome
"""


# The historical presets now live in the same registry as every future style.
check("chunky is an 8-side StyleSpec", wstyles.default("chunky", "sides") == 8)
check("smooth is a 12-side StyleSpec", wstyles.default("smooth", "sides") == 12)
check("fine is a 16-side StyleSpec", wstyles.default("fine", "sides") == 16)
check("unknown styles preserve the historical generator fallback",
      wstyles.default("not_registered", "sides", 8) == 8)

# Prove the facility is generic: register a style at runtime, use the unchanged
# DSL (`style hires_test`), and make the mesh generator consume its default.
# No parser/solver/mesh branch is added for this name.
old = wstyles.STYLE_SPECS.get("hires_test")
wstyles.STYLE_SPECS["hires_test"] = wstyles.StyleSpec(
    "hires_test", defaults={"sides": 14})
try:
    custom_src = PASSING.replace("style cute", "style hires_test")
    chunky_src = PASSING.replace("style cute", "style chunky")
    _, _, custom_mesh = compile_parts(custom_src)
    _, _, chunky_mesh = compile_parts(chunky_src)
    custom_head = custom_mesh.part_ranges["head"][1] - custom_mesh.part_ranges["head"][0]
    chunky_head = chunky_mesh.part_ranges["head"][1] - chunky_mesh.part_ranges["head"][0]
    check("new StyleSpec changes generation without a DSL/compiler branch",
          custom_head > chunky_head,
          "custom head verts=%d, chunky=%d" % (custom_head, chunky_head))
finally:
    if old is None:
        del wstyles.STYLE_SPECS["hires_test"]
    else:
        wstyles.STYLE_SPECS["hires_test"] = old

# A second temporary style proves generic authored constraints, not merely
# generic defaults.  Enforcement happens at the universal mesh boundary,
# so parser and skeleton remain style-agnostic.
old = wstyles.STYLE_SPECS.get("strict_test")
wstyles.STYLE_SPECS["strict_test"] = wstyles.StyleSpec(
    "strict_test",
    defaults={"sides": 6},
    constraints=(wstyles.part_value("sides", maximum=6,
                                    kinds=("loft", "sweep"),
                                    default_key="sides"),))
try:
    bad = PASSING.replace("style cute", "style strict_test").replace(
        "loft head bones=headbone..headbone material=a",
        "loft head bones=headbone..headbone material=a sides=8")
    bad_model = wparser.parse_file(path_for(bad))
    bad_bones, _ = wskel.solve(bad_model)
    try:
        wmesh.build(bad_model, bad_bones)
        generic_failed = False
    except WamError as exc:
        generic_failed = "style 'strict_test'" in str(exc) and "sides=8" in str(exc)
    check("new StyleSpec gets generic pre-mesh constraints", generic_failed)
finally:
    if old is None:
        del wstyles.STYLE_SPECS["strict_test"]
    else:
        wstyles.STYLE_SPECS["strict_test"] = old

# The cute entry is now only one consumer of the generic facility.
model, bones, mesh = compile_parts(PASSING)
check("cute model passes all staged constraints", bool(mesh.verts))
check("built style measurements flow through mesh infos",
      any("head-heights" in x for x in mesh.infos), "\n".join(mesh.infos))
warn, info = wlint.lint(model, bones, mesh)
check("style measurements are visible in ordinary compile info",
      not warn and any("style 'cute'" in x for x in info), "\n".join(warn))

# Style aliases are data too; skull/body satisfy head/torso checks without a
# new DSL role or cute-specific code in checks.py.
aliased = PASSING.replace("loft torso ", "loft body ").replace("loft head ", "loft skull ")
try:
    _, _, alias_mesh = compile_parts(aliased)
    alias_ok = bool(alias_mesh.verts)
except WamError as exc:
    alias_ok = False
    alias_err = str(exc)
check("style aliases resolve built checks without DSL roles", alias_ok,
      "" if alias_ok else alias_err)

# Discrete authored geometry is rejected at mesh preflight.  Prove that the
# check runs before even MeshOut is allocated: replacing MeshOut with a bomb
# must not fire for a style-invalid model.
fine = PASSING.replace(
    "loft head bones=headbone..headbone material=a",
    "loft head bones=headbone..headbone material=a sides=12")
fine_model = wparser.parse_file(path_for(fine))
fine_bones, _ = wskel.solve(fine_model)
original_meshout = wmesh.MeshOut
class MeshShouldNotAllocate:
    def __init__(self, *_args, **_kwargs):
        raise AssertionError("MeshOut allocated before style preflight")
wmesh.MeshOut = MeshShouldNotAllocate
try:
    try:
        wmesh.build(fine_model, fine_bones)
        fine_failed = False
    except WamError as exc:
        fine_failed = "style 'cute'" in str(exc) and "sides=12" in str(exc)
    except AssertionError:
        fine_failed = False
finally:
    wmesh.MeshOut = original_meshout
check("illegal authored geometry is rejected before mesh allocation", fine_failed)

# Explicit named-bone lengths are also available to the preflight engine.
with_arm = PASSING.replace(
    "  bone legbone parent=pelvis dir=down len=0.28\n",
    "  bone upperarm parent=spine dir=down len=0.22\n"
    "  bone legbone parent=pelvis dir=down len=0.28\n")
arm_model = wparser.parse_file(path_for(with_arm))
arm_bones, _ = wskel.solve(arm_model)
try:
    wmesh.build(arm_model, arm_bones)
    arm_failed = False
except WamError as exc:
    arm_failed = "upperarm" in str(exc) and "0.22" in str(exc)
check("illegal explicit bone length is rejected before geometry", arm_failed)

# Relational lengths exist only after skeleton solving.  The same mesh
# preflight can inspect the solved bones and reject them before allocating any
# vertices, without putting style hooks into skeleton.py.
relational = PASSING.replace(
    "  bone legbone parent=pelvis dir=down len=0.28\n",
    "  bone upperarm parent=pelvis dir=down to=ground\n"
    "  bone legbone parent=pelvis dir=down len=0.28\n")
rel_model = wparser.parse_file(path_for(relational))
rel_bones, _ = wskel.solve(rel_model)
try:
    wmesh.build(rel_model, rel_bones)
    solved_failed = False
except WamError as exc:
    solved_failed = "upperarm" in str(exc) and "expected 0.07..0.15" in str(exc)
check("relational bone length is rejected before geometry", solved_failed)

# Emergent proportions necessarily allocate a temporary mesh, but mesh.build
# refuses to return it: exporters/renders never see an invalid style result.
tall = PASSING.replace(
    "bone spine parent=pelvis dir=up len=0.20",
    "bone bodycolumn parent=pelvis dir=up len=0.52").replace(
    "bone headbone parent=spine dir=up len=0.16",
    "bone headbone parent=bodycolumn dir=up len=0.16").replace(
    "bones=pelvis..spine", "bones=pelvis..bodycolumn")
tall_model = wparser.parse_file(path_for(tall))
tall_bones, _ = wskel.solve(tall_model)
try:
    wmesh.build(tall_model, tall_bones)
    built_failed = False
except WamError as exc:
    built_failed = "height / height(head)" in str(exc) and "style 'cute'" in str(exc)
check("emergent illegal silhouette is rejected before mesh escapes", built_failed)

# Gait-only diagnostics belong in lint.py itself, not styles.py.  A non-gait
# idle with planted feet should stay quiet while a mirrorphase walk is checked.
GAIT = """model gait_test
  style chunky
palette
  a #c08060
skeleton
  root pelvis at 0.30
  bone spine parent=pelvis dir=up len=0.20
  bone leg parent=pelvis dir=down len=0.28
parts
  loft body bones=pelvis..spine material=a
    ring 0 w=0.2 d=0.2
    ring 1 w=0.2 d=0.2
  loft foot bones=leg..leg material=a
    ring 0 w=0.1 d=0.1
    ring 1 w=0.1 d=0.1
animations
  anim idle loop dur=1.0
    ch spine pitch 0%=0 50%=1 100%=0
  anim walk loop dur=1.0
    ch leg pitch 0%=0 50%=1 100%=0
    mirrorphase 50%
"""
gm, gb, gmesh = compile_parts(GAIT)
gwarn, ginfo = wlint.lint(gm, gb, gmesh)
check("non-gait idle gets no planted-foot diagnostic",
      not any("anim 'idle' never lifts" in x for x in gwarn))
check("mirrorphase walk keeps planted-foot diagnostic",
      any("anim 'walk' never lifts" in x for x in gwarn))
check("non-gait idle gets no gait channel-direction info",
      not any("anim 'idle', +10" in x for x in ginfo))

print("\n%d passed, %d failed" % (count - len(fails), len(fails)))
sys.exit(1 if fails else 0)
