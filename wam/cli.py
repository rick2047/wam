"""Human-oriented adapter for the WAM compilation module.

Usage:
  uv run wam model.wam -o out/name [--views front,threequarter,side,...]
                     [--anim walk --frames 6] [--anim-views side,front]
                     [--bones] [--no-gltf] [--width 480 --height 600]
"""
import argparse
import os
import sys

from . import edits as wedges
from . import mesh as wmesh
from . import parser as wparser
from . import skeleton as wskel
from . import views as wviews
from .compilation import (CompilationRequest, CompileRequestError, compile,
                          shared_framing)

# Backwards-compatible convenience imports for scripts that only use framing.
VIEW_ANGLES = wviews.STANDARD_VIEW_ANGLES


def compile_model(path, out_prefix, views, anim_name=None, frames=6,
                  bones_overlay=False, do_gltf=True, quiet=False,
                  width=480, height=600, anim_views=None, do_viewer=True,
                  light=None, report=None, edits_path=None):
    """Compatibility facade for callers using the historical compiler call.

    New callers use :func:`wam.compilation.compile`. This facade retains the
    established return values and report mapping while output creation stays in
    the single compilation module.
    """
    result = compile(CompilationRequest(
        source_path=path, out_prefix=out_prefix, views=views,
        anim_name=anim_name, frames=frames, bones_overlay=bones_overlay,
        do_gltf=do_gltf, width=width, height=height, anim_views=anim_views,
        do_viewer=do_viewer, light=light, edits_path=edits_path))
    if report is not None:
        report.clear()
        report.update(warnings=list(result.diagnostics.warnings),
                      infos=list(result.diagnostics.infos),
                      artifacts=result.artifacts.as_dict())
    if not quiet:
        for warning in result.diagnostics.warnings:
            print("WARN: %s" % warning)
        for info in result.diagnostics.infos:
            print("info: %s" % info)
        if result.artifacts.viewer:
            print("open: %s" % result.artifacts.viewer)

    # The prior return interface includes built objects. They are not part of
    # the new result interface, so rebuild them only for this legacy facade.
    model = wparser.parse_file(path)
    bones, _ = wskel.solve(model)
    mesh = wmesh.build(model, bones)
    if edits_path:
        wedges.apply_layer(mesh, bones, wedges.load_layer(edits_path, path))
    return model, bones, mesh, list(result.diagnostics.warnings)


def main(argv=None):
    ap = argparse.ArgumentParser(prog="wam")
    ap.add_argument("input")
    ap.add_argument("-o", "--out", default=None)
    ap.add_argument("--views", default=",".join(wviews.DEFAULT_TURNAROUND),
                    help="turnaround order; a three-quarter rear is included "
                         "because a flat back view puts wings, capes and "
                         "spines edge-on exactly where you need to read them; "
                         "custom views use id:yaw[:pitch]")
    ap.add_argument("--anim", default=None)
    ap.add_argument("--anim-views", default=None,
                    help="views for the animation strip (default: --views); "
                         "one row of frames per view")
    ap.add_argument("--frames", type=int, default=6)
    ap.add_argument("--bones", action="store_true")
    ap.add_argument("--edits", default=None, metavar="LAYER.wamedit.json",
                    help="apply a non-destructive manual edit layer to outputs")
    ap.add_argument("--no-gltf", action="store_true")
    ap.add_argument("--no-viewer", action="store_true",
                    help="skip the standalone viewer page (it is the "
                         "deliverable, so this is rarely what you want)")
    ap.add_argument("--light", default=None, metavar="EL,AZ,AMBIENT[,KEY,FILL]",
                    help="light the sheet, e.g. --light 35,140,0.35. A model "
                         "authored for a night film is unreadable under the "
                         "default key, and a black mass hides every defect")
    ap.add_argument("--width", type=int, default=480,
                    help="panel width in pixels (default 480)")
    ap.add_argument("--height", type=int, default=600,
                    help="panel height in pixels; go landscape for models "
                         "longer than they are tall (default 600)")
    args = ap.parse_args(argv)
    out = args.out or os.path.join("out", os.path.splitext(os.path.basename(args.input))[0])
    try:
        result = compile(CompilationRequest(
            source_path=args.input, out_prefix=out, views=args.views,
            anim_name=args.anim, frames=args.frames, bones_overlay=args.bones,
            do_gltf=not args.no_gltf, do_viewer=not args.no_viewer,
            width=args.width, height=args.height,
            anim_views=args.anim_views,
            light=(tuple(float(v) for v in args.light.split(","))
                   if args.light else None), edits_path=args.edits))
    except (wparser.WamError, wviews.ViewSpecError, CompileRequestError) as error:
        print("ERROR: %s" % error, file=sys.stderr)
        return 1
    for warning in result.diagnostics.warnings:
        print("WARN: %s" % warning)
    for info in result.diagnostics.infos:
        print("info: %s" % info)
    if result.artifacts.viewer:
        print("open: %s" % result.artifacts.viewer)
    return 0


if __name__ == "__main__":
    sys.exit(main())
