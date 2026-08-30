"""Compilation seam shared by the human, JSON, and editor adapters."""
from __future__ import annotations

from dataclasses import dataclass
import math
import os

import numpy as np

from . import animation as wanim
from . import edits as wedges
from . import gltf as wgltf
from . import lint as wlint
from . import mesh as wmesh
from . import parser as wparser
from . import render as wrender
from . import skeleton as wskel
from . import texture as wtexture
from . import views as wviews


class CompileRequestError(ValueError):
    """Report an invalid compile option before any artifact is written."""


@dataclass(frozen=True)
class CompilationRequest:
    source_path: str
    out_prefix: str
    views: str | tuple[str, ...]
    anim_name: str | None = None
    frames: int = 6
    bones_overlay: bool = False
    do_gltf: bool = True
    width: int = 480
    height: int = 600
    anim_views: str | tuple[str, ...] | None = None
    do_viewer: bool = True
    light: tuple[float, ...] | None = None
    edits_path: str | None = None


@dataclass(frozen=True)
class CompileDiagnostics:
    warnings: tuple[str, ...]
    infos: tuple[str, ...]


@dataclass(frozen=True)
class CompilationArtifacts:
    views_manifest: str | None = None
    views: tuple[str, ...] = ()
    sheet: str | None = None
    gltf: str | None = None
    viewer: str | None = None
    viewer_data: str | None = None
    texture: str | None = None
    bones: str | None = None
    animation: str | None = None

    def as_dict(self):
        return {
            "viewsManifest": self.views_manifest,
            "views": list(self.views),
            "sheet": self.sheet,
            "gltf": self.gltf,
            "viewer": self.viewer,
            "viewerData": self.viewer_data,
            "texture": self.texture,
            "bones": self.bones,
            "animation": self.animation,
        }


@dataclass(frozen=True)
class CompilationResult:
    model_name: str
    diagnostics: CompileDiagnostics
    artifacts: CompilationArtifacts


def bone_debug_mesh(bone_order):
    """Octahedron per bone, for skeleton overlay renders."""
    out = wmesh.MeshOut()
    mat = out.material("bone_dbg", (0.9, 0.35, 0.2))
    for b in bone_order:
        if b.len <= 0:
            continue
        h, t = b.head, b.tail
        d = b.dir
        side, other = wmesh._frame(d)
        r = max(b.len * 0.07, 0.004)
        mid = h + d * b.len * 0.2
        ring = [mid + side * r, mid + other * r, mid - side * r, mid - other * r]
        ids = [out.add_vert(p, [(b.name, 1.0)]) for p in [h] + ring + [t]]
        for k in range(4):
            k2 = (k + 1) % 4
            out.add_tri(ids[0], ids[1 + k2], ids[1 + k], mat)
            out.add_tri(ids[5], ids[1 + k], ids[1 + k2], mat)
    return out


def shared_framing(V, views, width, height, fov=28.0, pitch=10.0, margin=1.12):
    """Return one center and distance that contains every requested camera."""
    V = np.asarray(V, dtype=float)
    center = (V.min(axis=0) + V.max(axis=0)) / 2
    angles = [
        (view.yaw, view.pitch) if isinstance(view, wviews.ViewSpec)
        else (float(view), pitch)
        for view in views
    ]
    dist = max(wrender.fit_distance(
        V, center, wrender.orbit_basis(yaw, view_pitch), fov,
        width / height, margin)
        for yaw, view_pitch in angles)
    return center, dist


def _light_kwargs(light):
    if not light:
        return {}
    el, az, amb = light[0], light[1], light[2]
    key = light[3] if len(light) > 3 else 0.95
    fill = light[4] if len(light) > 4 else 0.20
    r_el, r_az = math.radians(el), math.radians(az)
    return {
        "sun": (math.cos(r_el) * math.sin(r_az), math.sin(r_el),
                math.cos(r_el) * math.cos(r_az)),
        "ambient": (amb, key, fill),
    }


def compile(request: CompilationRequest) -> CompilationResult:
    """Build, validate, and write a model through the single compilation seam."""
    if request.width < 1 or request.height < 1:
        raise CompileRequestError("--width and --height must be positive")
    views = wviews.parse_views(request.views)
    anim_views = wviews.parse_views(request.anim_views or views)
    model = wparser.parse_file(request.source_path)
    anim = None
    if request.anim_name:
        anim = next((item for item in model.anims
                     if item["name"] == request.anim_name), None)
        if anim is None:
            raise CompileRequestError("no such anim: %s" % request.anim_name)
        if request.frames < 1:
            raise CompileRequestError("--frames must be at least 1")
    bones, bone_order = wskel.solve(model)
    mesh = wmesh.build(model, bones)
    wanim.validate_bends(model, bones)
    warnings, infos = wlint.lint(model, bones, mesh)
    edit_layer = None
    if request.edits_path:
        # Source linting reports issues in the authored model before an overlay
        # changes its final presentation.
        edit_layer = wedges.load_layer(request.edits_path, request.source_path)
        wedges.apply_layer(mesh, bones, edit_layer)
        infos.append("edit layer: %d operation(s) applied" %
                     len(edit_layer["operations"]))

    os.makedirs(os.path.dirname(request.out_prefix) or ".", exist_ok=True)
    V, T, M = mesh.arrays()
    appearance = wtexture.prepare_appearance(model, mesh, edit_layer)
    texture_path = None
    if appearance.atlas is not None:
        texture_path = request.out_prefix + "_tex.png"
        wrender.write_png(texture_path, appearance.atlas)

    imgs, view_paths = [], []
    center = dist = None
    if len(V) and views:
        center, dist = shared_framing(V, views, request.width, request.height)
    for view in views:
        img = wrender.render_view(
            V, T, M, [item.rgb for item in appearance.materials],
            yaw_deg=view.yaw, pitch_deg=view.pitch,
            width=request.width, height=request.height, center=center, dist=dist,
            vert_colors=appearance.vertex_colors, uv=appearance.uv,
            tex=appearance.atlas, shade_group=mesh.shade_group,
            mat_pbr=[item.pbr for item in appearance.materials],
            **_light_kwargs(request.light))
        imgs.append(img)
        view_path = "%s_view_%s.png" % (request.out_prefix, view.id)
        wrender.write_png(view_path, img)
        view_paths.append(view_path)

    sheet_path = manifest_path = None
    if imgs:
        sheet_path = request.out_prefix + "_sheet.png"
        wrender.write_png(sheet_path, wrender.hstack_views(imgs))
        manifest_path = request.out_prefix + "_views.json"
        wviews.write_render_manifest(
            manifest_path, request.source_path, views, view_paths, sheet_path,
            request.width, request.height, center, dist,
            warnings=warnings, infos=infos,
            build_profile={
                "schemaVersion": 1,
                "views": [view.as_dict() for view in views],
                "width": int(request.width), "height": int(request.height),
                "animation": ({"name": request.anim_name,
                               "frames": int(request.frames),
                               "views": [view.as_dict() for view in anim_views]}
                              if request.anim_name else None),
                "bones": bool(request.bones_overlay), "gltf": bool(request.do_gltf),
                "viewer": bool(request.do_viewer),
                "light": ([float(value) for value in request.light]
                          if request.light else None),
            })

    bones_path = None
    if request.bones_overlay:
        dbg = bone_debug_mesh(bone_order)
        dV, dT, dM = dbg.arrays()
        allV = np.concatenate([V * 0.999, dV])
        allT = np.concatenate([T, dT + len(V)]) if len(dT) else T
        allM = np.concatenate([M, dM + len(mesh.materials)]) if len(dM) else M
        colors = [item.rgb for item in appearance.materials] + [rgb for _, rgb in dbg.materials]
        bone_views = views[:2]
        bcenter, bdist = shared_framing(allV, bone_views, request.width, request.height)
        bimgs = [wrender.render_view(allV, allT, allM, colors, yaw_deg=v.yaw,
                                     pitch_deg=v.pitch, width=request.width,
                                     height=request.height, center=bcenter, dist=bdist)
                 for v in bone_views]
        bones_path = request.out_prefix + "_bones.png"
        wrender.write_png(bones_path, wrender.hstack_views(bimgs))

    animation_path = None
    if request.anim_name:
        posed = []
        for i in range(request.frames):
            phase = i / request.frames if anim["loop"] else i / max(request.frames - 1, 1)
            rots = wanim.anim_rotations_at(model, bones, anim, phase)
            posed.append(wanim.skin_verts(mesh, bones, bone_order, rots))
        acenter, adist = shared_framing(np.concatenate(posed), anim_views,
                                        request.width, request.height)
        rows = [wrender.hstack_views([
            wrender.render_view(Vp, T, M, [item.rgb for item in appearance.materials],
                                yaw_deg=view.yaw, pitch_deg=view.pitch,
                                width=request.width, height=request.height,
                                center=acenter, dist=adist,
                                vert_colors=appearance.vertex_colors,
                                uv=appearance.uv, tex=appearance.atlas)
            for Vp in posed]) for view in anim_views]
        animation_path = request.out_prefix + "_anim_%s.png" % request.anim_name
        wrender.write_png(animation_path,
                          rows[0] if len(rows) == 1 else wrender.vstack_views(rows))

    gltf_path = None
    if request.do_gltf:
        gltf_path = request.out_prefix + ".gltf"
        wgltf.export(gltf_path, model, bones, bone_order, mesh,
                     wanim.gltf_tracks(model, bones, bone_order),
                     scale=model.height, appearance=appearance)

    viewer_path = viewer_data_path = None
    if request.do_viewer:
        from . import viewer_export as wviewer
        from scripts.build_viewer import build as build_viewer_page
        viewer_data_path = request.out_prefix + "_viewer.json"
        viewer_path = request.out_prefix + ".html"
        wviewer.export_built(model, bones, bone_order, mesh, viewer_data_path,
                             appearance=appearance, source_path=request.source_path)
        build_viewer_page(viewer_data_path, viewer_path)

    return CompilationResult(
        model.name, CompileDiagnostics(tuple(warnings), tuple(infos)),
        CompilationArtifacts(manifest_path, tuple(view_paths), sheet_path,
                             gltf_path, viewer_path, viewer_data_path,
                             texture_path, bones_path, animation_path))
