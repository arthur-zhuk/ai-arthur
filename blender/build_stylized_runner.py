"""Build Arthur's Stylized Vinyl Designer-Toy Marathon Runner 3D Bust in Blender 4.3.

Design direction (Mighty Jaxx x Valorant/Spider-Verse x Bungie Marathon):
- Handsome, athletic designer-toy proportions: clean rounded bald dome, sleek refined
  stylized nose, strong masculine jawline with rounded chin (never pointy!), warm
  confident grin, and crisp sculpted C-curve ears
- Every surface facial feature (brows, mustache, smile, soul patch, chin goatee) is
  BVH-projected directly onto the actual sculpted head surface for razor-clean fit
- Iconic Bungie Marathon wraparound tactical shield visor: glossy bone-white ceramic
  brow-bar, dark smoked reflective shield, glowing acid-chartreuse edge light-pipe, and
  expressive cursor-tracking HUD optics named "Arthur · Eyes"
- Left-ear Marathon tactical comms pod with socketed angled antenna & cyber-cyan LED
- Chunky sharp-beveled Marathon Runner Shell armor bust with asymmetric bone-white
  ceramic & matte-graphite pauldrons, dorsal comms fin, layered sternum rig, and solid base
"""

from pathlib import Path
import math
import bpy
import bmesh
from mathutils import Vector, Euler
from mathutils.bvhtree import BVHTree

ROOT = Path(__file__).resolve().parents[1]
BLEND_OUT = ROOT / "blender" / "arthur-stylized-marathon.blend"
GLB_OUT = ROOT / "public" / "models" / "arthur-head.glb"
REVIEW = ROOT / "docs" / "review"
REVIEW.mkdir(parents=True, exist_ok=True)


def srgb_ch(c: float) -> float:
    c = c / 255.0 if c > 1.0 else c
    c = max(0.0, min(1.0, c))
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def srgb(r: float, g: float, b: float):
    return (srgb_ch(r), srgb_ch(g), srgb_ch(b))


def smoothstep(e0: float, e1: float, x: float) -> float:
    t = max(0.0, min(1.0, (x - e0) / (e1 - e0 + 1e-8)))
    return t * t * (3.0 - 2.0 * t)


def gauss(d: float, sigma: float) -> float:
    return math.exp(-0.5 * (d / sigma) ** 2)


def gauss3(x, y, z, cx, cy, cz, sx, sy, sz):
    return math.exp(
        -0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2 + ((z - cz) / sz) ** 2)
    )


def clear_scene():
    bpy.ops.wm.read_factory_settings(use_empty=True)


def make_mat(
    name: str,
    color_srgb,
    roughness=0.45,
    metallic=0.0,
    coat=0.0,
    coat_roughness=0.08,
    emission_srgb=None,
    emission_strength=0.0,
    subsurface=0.0,
):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*srgb(*color_srgb), 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = coat_roughness
    if subsurface > 0.0 and "Subsurface Weight" in bsdf.inputs:
        bsdf.inputs["Subsurface Weight"].default_value = subsurface
        if "Subsurface Scale" in bsdf.inputs:
            bsdf.inputs["Subsurface Scale"].default_value = 0.008
    if emission_srgb is not None and emission_strength > 0.0:
        bsdf.inputs["Emission Color"].default_value = (*srgb(*emission_srgb), 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def set_smooth(obj):
    for p in obj.data.polygons:
        p.use_smooth = True


def apply_modifiers(obj):
    bpy.context.view_layer.objects.active = obj
    for mod in list(obj.modifiers):
        bpy.ops.object.modifier_apply(modifier=mod.name)


def finish_mesh(name, bm, mat, parent=None, bevel_w=0.0, bevel_segs=2, subsurf=0):
    bm.normal_update()
    mesh = bpy.data.meshes.new(name + "_Mesh")
    bm.to_mesh(mesh)
    bm.free()
    obj = bpy.data.objects.new(name, mesh)
    bpy.context.collection.objects.link(obj)
    obj.data.materials.append(mat)
    if bevel_w > 0:
        mod = obj.modifiers.new("Bevel", "BEVEL")
        mod.width = bevel_w
        mod.segments = bevel_segs
        mod.limit_method = "ANGLE"
        mod.angle_limit = math.radians(28)
    if subsurf > 0:
        mod = obj.modifiers.new("Subsurf", "SUBSURF")
        mod.levels = subsurf
        mod.render_levels = subsurf
    apply_modifiers(obj)
    set_smooth(obj)
    if parent is not None:
        obj.parent = parent
    return obj


def build_stylized_head(mat_skin, parent):
    """Build a handsome, athletic vinyl designer-toy head (strong masculine jawline,
    clean rounded bald cranium, sleek refined stylized nose, warm cheek planes)."""
    bm = bmesh.new()
    bmesh.ops.create_uvsphere(bm, u_segments=96, v_segments=64, radius=1.0)

    # Head center: (0, -0.022, 0.132)
    cx, cy, cz = 0.0, -0.022, 0.132

    for v in bm.verts:
        ux, uy, uz = v.co.x, v.co.y, v.co.z
        ax = abs(ux)
        sx = 1.0 if ux >= 0 else -1.0

        # Base heroic vinyl-toy ellipsoid (balanced athletic height, handsome breadth)
        rx = 0.095
        ry = 0.102
        rz = 0.108

        # Clean smooth crown (rounded bald dome, slightly fuller upper sides)
        dome_t = smoothstep(0.10, 0.85, uz)
        rx_here = rx * (1.0 + 0.028 * math.sin(dome_t * math.pi))

        # Sleek, handsome athletic jawline (sweet spot: sculpted & masculine, neither pointy nor chubby!)
        lower_t = smoothstep(-0.14, -0.94, uz)
        jaw_taper_x = 1.0 - 0.21 * (lower_t ** 1.85)
        jaw_taper_y = 1.0 - 0.11 * (lower_t ** 1.9)

        # Clean back-of-jaw undercut behind ears so side profile shows crisp masculine jaw angle!
        back_undercut = smoothstep(-0.18, -0.78, uz) * smoothstep(-0.08, 0.45, uy)
        jaw_taper_y *= 1.0 - 0.25 * back_undercut

        x = ux * rx_here * jaw_taper_x
        y = uy * ry * jaw_taper_y
        z = uz * rz

        # Crisp sculpted athletic jaw corners (subtle masculine definition)
        jaw_corner = gauss3(ax, uy, uz, 0.70, -0.25, -0.52, 0.20, 0.34, 0.20)
        x += sx * 0.0052 * jaw_corner
        z -= 0.0035 * jaw_corner

        # Handsome rounded athletic chin
        chin_pad = gauss3(ax, uy, uz, 0.0, -0.68, -0.82, 0.36, 0.34, 0.22)
        y -= 0.011 * chin_pad
        z -= 0.0055 * chin_pad

        # Subtle crisp flat chin underside
        chin_flat = gauss3(ax, uy, uz, 0.0, -0.45, -0.96, 0.32, 0.40, 0.14)
        z += 0.0045 * chin_flat

        # Subtle sculpted cheekbone fullness (warm friendly mid-face)
        cheek_w = gauss3(ax, uy, uz, 0.54, -0.70, -0.14, 0.24, 0.28, 0.22)
        x += sx * 0.0045 * cheek_w
        y -= 0.0030 * cheek_w

        # Slight sleek brow ridge above visor
        brow_plane = gauss3(ax, uy, uz, 0.30, -0.86, 0.28, 0.38, 0.24, 0.11)
        y -= 0.0032 * brow_plane

        # Sleek, refined stylized nose (Valorant / Pixar clean wedge — compact, never bulbous!)
        nose_bridge = (
            gauss(ux, 0.075)
            * smoothstep(-0.70, -0.92, uy)
            * smoothstep(-0.24, -0.08, uz)
            * (1.0 - smoothstep(0.02, 0.16, uz))
        )
        nose_tip = gauss3(ux, uy, uz, 0.0, -0.95, -0.20, 0.095, 0.14, 0.082)
        nose_wings = gauss3(ax, uy, uz, 0.11, -0.92, -0.23, 0.062, 0.12, 0.052)
        y -= 0.0075 * nose_bridge + 0.0135 * nose_tip + 0.0045 * nose_wings
        # Clean subtle nose underside uplift
        nose_under = gauss3(ux, uy, uz, 0.0, -0.92, -0.30, 0.10, 0.14, 0.045)
        y += 0.0030 * nose_under

        # Gentle mouth/cheek warmth (smiling cheek apple)
        smile_cheek = gauss3(ax, uy, uz, 0.36, -0.82, -0.36, 0.18, 0.20, 0.14)
        y -= 0.0035 * smile_cheek

        v.co = Vector((cx + x, cy + y, cz + z))

    return finish_mesh("Arthur · Vinyl Head", bm, mat_skin, parent=parent, subsurf=1)


def make_head_bvh(head_obj):
    bpy.context.view_layer.update()
    depsgraph = bpy.context.evaluated_depsgraph_get()
    return BVHTree.FromObject(head_obj, depsgraph)


def project_to_head(bvh, target_pt: Vector, head_center: Vector, outward_offset: float):
    """Ray-cast from head_center outward through target_pt onto the actual head surface,
    returning (surface_pos + normal * outward_offset, surface_normal)."""
    direction = (target_pt - head_center).normalized()
    # Cast inward from outside the head toward center so we always hit the outer skin cleanly!
    ray_start = head_center + direction * 0.30
    hit_loc, hit_norm, _idx, _dist = bvh.ray_cast(ray_start, -direction)
    if hit_loc is not None and hit_norm is not None:
        return hit_loc + hit_norm.normalized() * outward_offset, hit_norm.normalized()
    loc, norm, _idx, _dist = bvh.find_nearest(target_pt)
    if loc is not None and norm is not None:
        return loc + norm.normalized() * outward_offset, norm.normalized()
    return target_pt, direction


def build_stylized_neck(mat_skin, parent):
    """Strong athletic designer-toy neck sitting solidly inside the Runner collar."""
    bm = bmesh.new()
    rings = [
        (-0.030, 0.062, 0.060, -0.032),
        (0.002, 0.056, 0.055, -0.028),
        (0.034, 0.054, 0.054, -0.026),
        (0.064, 0.058, 0.058, -0.024),
    ]
    segs = 48
    rows = []
    for z_v, rx, ry, yc in rings:
        row = []
        for i in range(segs):
            a = 2.0 * math.pi * i / segs
            row.append(bm.verts.new((rx * math.cos(a), yc + ry * math.sin(a), z_v)))
        rows.append(row)
    for r in range(len(rows) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((rows[r][i], rows[r][ni], rows[r + 1][ni], rows[r + 1][i]))
    return finish_mesh("Arthur · Vinyl Neck", bm, mat_skin, parent=parent)


def build_stylized_ears(mat_skin, parent):
    """Clean tucked vinyl-toy C-curve ears."""
    objs = []
    for side, label in ((-1.0, "R"), (1.0, "L")):
        bm = bmesh.new()
        bmesh.ops.create_uvsphere(bm, u_segments=24, v_segments=18, radius=1.0)
        for v in bm.verts:
            ux, uy, uz = v.co.x, v.co.y, v.co.z
            bowl = gauss3(ux * side, uy, uz, 0.6, -0.15, 0.0, 0.62, 0.55, 0.55)
            x = ux * 0.010 - side * 0.005 * bowl
            y = uy * 0.018
            z = uz * 0.027
            lobe_t = smoothstep(0.0, -0.9, uz)
            y *= 1.0 - 0.22 * lobe_t
            p = Vector((x, y, z))
            p.rotate(Euler((math.radians(-6), math.radians(side * 8), math.radians(side * -16)), "XYZ"))
            v.co = p + Vector((side * 0.095, -0.016, 0.118))
        objs.append(finish_mesh(f"Arthur · Ear {label}", bm, mat_skin, parent=parent, subsurf=1))
    return objs


def build_bvh_ribbon(name, bvh, head_center, sample_fn, mat, parent, segs=22, ring_pts_n=10, subsurf=1):
    """Build a smooth closed organic tube/ribbon projected cleanly onto the head BVH surface."""
    bm = bmesh.new()
    rings = []
    for i in range(segs + 1):
        t = i / segs
        ang_rad, z_val, half_h, half_d, surf_off = sample_fn(t)
        probe = Vector((math.sin(ang_rad) * 0.12, -0.022 - math.cos(ang_rad) * 0.12, z_val))
        p_surf, n_out = project_to_head(bvh, probe, head_center, surf_off)
        n_up = Vector((0.0, 0.0, 1.0))
        # Orthogonalize n_up against n_out
        n_up = (n_up - n_out * n_up.dot(n_out)).normalized()
        ring = []
        for k in range(ring_pts_n):
            ka = 2.0 * math.pi * k / ring_pts_n
            off = n_out * (math.cos(ka) * half_d) + n_up * (math.sin(ka) * half_h)
            ring.append(bm.verts.new(p_surf + off))
        rings.append(ring)

    for i in range(segs):
        for k in range(ring_pts_n):
            nk = (k + 1) % ring_pts_n
            bm.faces.new((rings[i][k], rings[i][nk], rings[i + 1][nk], rings[i + 1][k]))
    bm.faces.new(tuple(reversed(rings[0])))
    bm.faces.new(tuple(rings[-1]))
    return finish_mesh(name, bm, mat, parent=parent, subsurf=subsurf)


def build_bvh_patch(name, bvh, head_center, nu, nv, uv_fn, mat, parent, subsurf=1):
    """Build a smooth double-sided contoured vinyl patch hugging the head BVH surface."""
    bm = bmesh.new()
    og, ig = [], []
    for iv in range(nv + 1):
        tv = iv / nv
        orow, irow = [], []
        for iu in range(nu + 1):
            tu = iu / nu
            ang_rad, z_val, thick_out, sink_in = uv_fn(tu, tv)
            probe = Vector((math.sin(ang_rad) * 0.12, -0.022 - math.cos(ang_rad) * 0.12, z_val))
            p_base, n_out = project_to_head(bvh, probe, head_center, 0.0)
            irow.append(bm.verts.new(p_base - n_out * sink_in))
            orow.append(bm.verts.new(p_base + n_out * thick_out))
        ig.append(irow)
        og.append(orow)

    for iv in range(nv):
        for iu in range(nu):
            bm.faces.new((og[iv][iu], og[iv][iu + 1], og[iv + 1][iu + 1], og[iv + 1][iu]))
            bm.faces.new((ig[iv][iu + 1], ig[iv][iu], ig[iv + 1][iu], ig[iv + 1][iu + 1]))
    for iu in range(nu):
        bm.faces.new((ig[0][iu], ig[0][iu + 1], og[0][iu + 1], og[0][iu]))
        bm.faces.new((og[nv][iu], og[nv][iu + 1], ig[nv][iu + 1], ig[nv][iu]))
    for iv in range(nv):
        bm.faces.new((og[iv][0], og[iv + 1][0], ig[iv + 1][0], ig[iv][0]))
        bm.faces.new((ig[iv][nu], ig[iv + 1][nu], og[iv + 1][nu], og[iv][nu]))
    return finish_mesh(name, bm, mat, parent=parent, subsurf=subsurf)


def build_vinyl_face_features(bvh, mat_hair, mat_smile_dark, mat_teeth, parent):
    """BVH-projected eyebrows, Arthur's neat mustache, warm charismatic grin,
    soul patch, and sleek contoured chin goatee — zero clipping, zero sinking!"""
    head_center = Vector((0.0, -0.022, 0.132))
    objs = []

    # 1. Expressive Friendly Stylized Eyebrows (peeking cleanly right above the white visor brow-bar!)
    for side, label in ((-1.0, "R"), (1.0, "L")):
        def brow_fn(t, s=side):
            ang = s * math.radians(11.0 + 27.0 * t)
            z_v = 0.1720 + 0.0044 * math.sin(t * math.pi * 0.85) - 0.0022 * (t ** 2)
            taper = 0.45 + 0.55 * math.sin(t * math.pi)
            return ang, z_v, 0.0038 * (1.0 - 0.30 * t) * taper, 0.0032 * taper, 0.0016

        objs.append(build_bvh_ribbon(f"Arthur · Brow {label}", bvh, head_center, brow_fn, mat_hair, parent, segs=14))

    # 2. Arthur's Signature Neat Arched Vinyl Mustache (100% cleanly proud of the upper lip!)
    def stache_fn(t):
        u = -1.0 + 2.0 * t  # -1..1
        au = abs(u)
        ang = u * math.radians(22.0)
        z_v = 0.0885 - 0.0072 * (au ** 1.7)
        taper = max(0.16, math.cos(au * math.pi * 0.48))
        philtrum_dip = 1.0 - 0.15 * math.exp(-((au / 0.16) ** 2))
        return ang, z_v, 0.0056 * taper * philtrum_dip, 0.0036 * taper, 0.0018

    objs.append(build_bvh_ribbon("Arthur · Mustache", bvh, head_center, stache_fn, mat_hair, parent, segs=24))

    # 3. Charismatic Warm Stylized Grin (clean dark smile arc + subtle bright friendly teeth glint!)
    def smile_bg_fn(tu, tv):
        u = -1.0 + 2.0 * tu
        au = abs(u)
        ang = u * math.radians(17.5)
        # Cheerful confident smile curve (turns gently upward at corners!)
        z_center = 0.0735 + 0.0055 * (au ** 1.8)
        half_h = 0.0048 * max(0.12, math.cos(au * math.pi * 0.49))
        z_val = z_center + (tv - 0.5) * 2.0 * half_h
        edge = math.cos(au * math.pi * 0.46) * math.sin(max(0.05, min(0.95, tv)) * math.pi)
        return ang, z_val, 0.0018 * (0.4 + 0.6 * edge), 0.0020

    objs.append(build_bvh_patch("Arthur · Smile Base", bvh, head_center, 18, 6, smile_bg_fn, mat_smile_dark, parent))

    def smile_teeth_fn(tu, tv):
        u = -1.0 + 2.0 * tu
        au = abs(u)
        ang = u * math.radians(14.5)
        z_center = 0.0748 + 0.0046 * (au ** 1.8)
        half_h = 0.0028 * max(0.12, math.cos(au * math.pi * 0.49))
        z_val = z_center + (tv - 0.5) * 2.0 * half_h
        edge = math.cos(au * math.pi * 0.46) * math.sin(max(0.05, min(0.95, tv)) * math.pi)
        return ang, z_val, 0.0026 * (0.45 + 0.55 * edge), 0.0012

    objs.append(build_bvh_patch("Arthur · Smile Teeth", bvh, head_center, 16, 5, smile_teeth_fn, mat_teeth, parent))

    # 4. Smooth Rounded Soul Patch cleanly beneath lower lip
    def soul_fn(tu, tv):
        u = -1.0 + 2.0 * tu
        v = -1.0 + 2.0 * tv
        # Taper into a neat little rounded diamond/shield
        w_taper = 0.55 + 0.45 * math.sin(tv * math.pi)
        ang = u * math.radians(5.4 * w_taper)
        z_val = 0.0600 + v * 0.0038
        edge = math.cos(abs(u) * math.pi * 0.48) * math.sin(max(0.05, min(0.95, tv)) * math.pi)
        return ang, z_val, 0.0020 * (0.25 + 0.75 * edge), 0.0020

    objs.append(build_bvh_patch("Arthur · Soul Patch", bvh, head_center, 12, 8, soul_fn, mat_hair, parent))

    # 5. Sleek Contoured Stylized Chin Goatee (wraps smoothly down & around the rounded athletic chin!)
    def goatee_fn(tu, tv):
        u = -1.0 + 2.0 * tu
        au = abs(u)
        # tv=0 lower chin curve -> tv=1 upper chin contour
        width_deg = 25.0 * (0.58 + 0.42 * math.sin(tv * math.pi))
        ang = u * math.radians(width_deg)
        # Smooth upward sweep along sides of chin so it frames the smile naturally
        z_val = 0.0255 + 0.0255 * tv + 0.0085 * (au ** 1.7) * (0.45 + 0.55 * tv)
        edge = math.cos(au * math.pi * 0.48) * math.sin(max(0.06, min(0.94, tv)) * math.pi)
        return ang, z_val, 0.0025 * (0.25 + 0.75 * edge), 0.0026

    objs.append(build_bvh_patch("Arthur · Chin Goatee", bvh, head_center, 22, 12, goatee_fn, mat_hair, parent))

    return objs


def build_marathon_visor_and_comms(mat_ceramic, mat_graphite, mat_visor_glass, mat_accent, mat_cyan, parent):
    """Iconic Bungie Marathon wraparound tactical shield visor + glowing cursor-tracking
    HUD optics ("Arthur · Eyes") + left-ear tactical comms pod with socketed antenna."""
    objs = []

    def visor_pt(ang_deg, z_val, r_offset=0.0):
        ang = math.radians(ang_deg)
        rx = 0.1045 + r_offset
        ry = 0.1060 + r_offset
        return Vector((rx * math.sin(ang), -0.022 - ry * math.cos(ang), z_val))

    def build_curved_shield(name, ang_min, ang_max, z_bot_fn, z_top_fn, r_in, r_out, mat_use, bevel_w=0.0018):
        bm = bmesh.new()
        na, nz = 32, 8
        in_g, out_g = [], []
        for iz in range(nz + 1):
            tz = iz / nz
            ir, orow = [], []
            for ia in range(na + 1):
                ta = ia / na
                ang = ang_min + (ang_max - ang_min) * ta
                zb = z_bot_fn(ang)
                zt = z_top_fn(ang)
                z_here = zb + (zt - zb) * tz
                tilt_r = 0.0032 * tz
                ir.append(bm.verts.new(visor_pt(ang, z_here, r_in + tilt_r)))
                orow.append(bm.verts.new(visor_pt(ang, z_here, r_out + tilt_r)))
            in_g.append(ir)
            out_g.append(orow)

        for iz in range(nz):
            for ia in range(na):
                bm.faces.new((out_g[iz][ia], out_g[iz][ia + 1], out_g[iz + 1][ia + 1], out_g[iz + 1][ia]))
                bm.faces.new((in_g[iz][ia + 1], in_g[iz][ia], in_g[iz + 1][ia], in_g[iz + 1][ia + 1]))
        for ia in range(na):
            bm.faces.new((in_g[0][ia], in_g[0][ia + 1], out_g[0][ia + 1], out_g[0][ia]))
            bm.faces.new((out_g[nz][ia], out_g[nz][ia + 1], in_g[nz][ia + 1], in_g[nz][ia]))
        for iz in range(nz):
            bm.faces.new((out_g[iz][0], out_g[iz + 1][0], in_g[iz + 1][0], in_g[iz][0]))
            bm.faces.new((in_g[iz][na], in_g[iz + 1][na], out_g[iz + 1][na], out_g[iz][na]))

        return finish_mesh(name, bm, mat_use, parent=parent, bevel_w=bevel_w)

    def lens_bot(a):
        aa = abs(a)
        nose_notch = 0.0110 * math.exp(-((aa / 13.0) ** 2))
        wing_lift = 0.0075 * smoothstep(38.0, 66.0, aa)
        return 0.1155 + nose_notch + wing_lift

    def lens_top(a):
        aa = abs(a)
        center_dip = -0.0022 * math.exp(-((aa / 14.0) ** 2))
        wing_sweep = -0.0045 * smoothstep(42.0, 68.0, aa)
        return 0.1565 + center_dip + wing_sweep

    # 1. Smoked Glossy Obsidian Wraparound Shield Lens
    objs.append(
        build_curved_shield(
            "Arthur · Visor Shield", -66.0, 66.0, lens_bot, lens_top, 0.000, 0.0055, mat_visor_glass, bevel_w=0.0014
        )
    )

    # 2. Glossy Bone-White Ceramic Brow-Bar
    objs.append(
        build_curved_shield(
            "Arthur · Visor Ceramic Brow",
            -68.0,
            68.0,
            lambda a: lens_top(a) - 0.0025,
            lambda a: lens_top(a) + 0.0085 - 0.0020 * smoothstep(40.0, 68.0, abs(a)),
            -0.001,
            0.0088,
            mat_ceramic,
            bevel_w=0.0016,
        )
    )

    # 3. Glowing Marathon Lower Edge Light-Pipe
    for side, label in ((-1.0, "R"), (1.0, "L")):
        a0, a1 = (16.0, 63.0) if side > 0 else (-63.0, -16.0)
        objs.append(
            build_curved_shield(
                f"Arthur · Visor Rim Accent {label}",
                a0,
                a1,
                lambda a: lens_bot(a) - 0.0022,
                lambda a: lens_bot(a) + 0.0016,
                0.0038,
                0.0074,
                mat_accent,
                bevel_w=0.0005,
            )
        )

    # 4. Sleek Matte-Graphite Side Temple Arms
    for side, label in ((-1.0, "R"), (1.0, "L")):
        a0, a1 = (63.0, 102.0) if side > 0 else (-102.0, -63.0)
        objs.append(
            build_curved_shield(
                f"Arthur · Visor Arm {label}",
                a0,
                a1,
                lambda a: 0.133 - 0.006 * smoothstep(70.0, 102.0, abs(a)),
                lambda a: 0.149 - 0.004 * smoothstep(70.0, 102.0, abs(a)),
                -0.004,
                0.0055,
                mat_graphite,
                bevel_w=0.0014,
            )
        )

    # 5. Expressive Cursor-Tracking Marathon HUD Optics ("Arthur · Eyes")
    bm = bmesh.new()
    for side in (-1.0, 1.0):
        na_e, nz_e = 14, 5
        a_lo = 13.0 if side > 0 else -34.0
        a_hi = 34.0 if side > 0 else -13.0
        in_e, out_e = [], []
        for iz in range(nz_e + 1):
            tz = iz / nz_e
            ir, orow = [], []
            for ia in range(na_e + 1):
                ta = ia / na_e
                ang = a_lo + (a_hi - a_lo) * ta
                u_norm = (ta - 0.5) * 2.0
                # Friendly charismatic curved cyber-eye arc!
                arch = 0.0030 * (1.0 - u_norm ** 2)
                half_h = 0.0042 * (0.48 + 0.52 * math.sqrt(max(0.0, 1.0 - 0.88 * (u_norm ** 2))))
                z_c = 0.1365 + arch
                z_here = z_c + (tz - 0.5) * 2.0 * half_h
                ir.append(bm.verts.new(visor_pt(ang, z_here, 0.0060)))
                orow.append(bm.verts.new(visor_pt(ang, z_here, 0.0092)))
            in_e.append(ir)
            out_e.append(orow)

        for iz in range(nz_e):
            for ia in range(na_e):
                bm.faces.new((out_e[iz][ia], out_e[iz][ia + 1], out_e[iz + 1][ia + 1], out_e[iz + 1][ia]))
                bm.faces.new((in_e[iz][ia + 1], in_e[iz][ia], in_e[iz + 1][ia], in_e[iz + 1][ia + 1]))
        for ia in range(na_e):
            bm.faces.new((in_e[0][ia], in_e[0][ia + 1], out_e[0][ia + 1], out_e[0][ia]))
            bm.faces.new((out_e[nz_e][ia], out_e[nz_e][ia + 1], in_e[nz_e][ia + 1], in_e[nz_e][ia]))
        for iz in range(nz_e):
            bm.faces.new((out_e[iz][0], out_e[iz + 1][0], in_e[iz + 1][0], in_e[iz][0]))
            bm.faces.new((in_e[iz][na_e], in_e[iz + 1][na_e], out_e[iz + 1][na_e], out_e[iz][na_e]))

    objs.append(finish_mesh("Arthur · Eyes", bm, mat_accent, parent=parent, bevel_w=0.0006))

    # 6. Left-Ear Marathon Tactical Comms Pod + Properly Socketed Angled Antenna!
    pod_center = Vector((0.105, -0.022, 0.134))
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((pod_center.x + v.co.x * 0.015, pod_center.y + v.co.y * 0.032, pod_center.z + v.co.z * 0.030))
    objs.append(finish_mesh("Arthur · Comms Pod", bm, mat_graphite, parent=parent, bevel_w=0.0032))

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((pod_center.x + 0.008 + v.co.x * 0.005, pod_center.y + v.co.y * 0.024, pod_center.z + v.co.z * 0.022))
    objs.append(finish_mesh("Arthur · Comms Cap", bm, mat_ceramic, parent=parent, bevel_w=0.0016))

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((pod_center.x + 0.0112 + v.co.x * 0.0022, pod_center.y - 0.006 + v.co.y * 0.007, pod_center.z + 0.005 + v.co.z * 0.004))
    objs.append(finish_mesh("Arthur · Comms LED", bm, mat_cyan, parent=parent))

    # Antenna anchored directly into the top-back socket of the comms pod (zero floating gap!)
    socket_base = Vector((pod_center.x + 0.002, pod_center.y + 0.006, pod_center.z + 0.012))
    ant_len = 0.074
    ant_dir = Vector((0.10, 0.34, 0.94)).normalized()
    ant_quat = Vector((0.0, 0.0, 1.0)).rotation_difference(ant_dir)
    bm = bmesh.new()
    bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=12, radius1=0.0032, radius2=0.0014, depth=ant_len)
    for v in bm.verts:
        # Shift cone base to z=0 first, rotate along ant_dir, then place at socket_base!
        p = Vector((v.co.x, v.co.y, v.co.z + ant_len * 0.5))
        p.rotate(ant_quat)
        v.co = socket_base + p
    objs.append(finish_mesh("Arthur · Comms Antenna", bm, mat_graphite, parent=parent))

    return objs


def build_marathon_armor_bust(mat_carbon, mat_graphite, mat_ceramic, mat_accent, mat_vermilion, mat_metal, parent):
    """Chunky, sharp-beveled Marathon Runner Shell armor bust with asymmetric pauldrons,
    dorsal comms fin, layered chest rig, and solid bust cap."""
    objs = []

    bm = bmesh.new()
    rings = [
        (-0.242, 0.228, 0.112, 0.106, -0.022),
        (-0.228, 0.242, 0.118, 0.112, -0.022),
        (-0.170, 0.262, 0.124, 0.116, -0.022),
        (-0.115, 0.266, 0.122, 0.114, -0.024),
        (-0.072, 0.240, 0.112, 0.106, -0.026),
        (-0.038, 0.184, 0.098, 0.094, -0.028),
        (-0.012, 0.112, 0.080, 0.080, -0.030),
        (0.008, 0.072, 0.066, 0.068, -0.032),
    ]
    segs = 64
    ring_verts = []
    for z_val, rx, ry_f, ry_b, yc in rings:
        row = []
        slope_fade = 1.0 if z_val < -0.02 else 0.0
        for i in range(segs):
            ang = 2.0 * math.pi * i / segs
            ca, sa = math.cos(ang), math.sin(ang)
            ry = ry_f if sa < 0 else ry_b
            x_v = rx * ca
            y_v = yc + ry * sa
            z_adj = z_val - 0.016 * slope_fade * ((abs(ca) ** 2.4) if z_val > -0.14 else 0.0)
            row.append(bm.verts.new((x_v, y_v, z_adj)))
        ring_verts.append(row)
    for r in range(len(ring_verts) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((ring_verts[r][i], ring_verts[r][ni], ring_verts[r + 1][ni], ring_verts[r + 1][i]))
    center_bot = bm.verts.new((0.0, -0.022, -0.242))
    for i in range(segs):
        ni = (i + 1) % segs
        bm.faces.new((center_bot, ring_verts[0][ni], ring_verts[0][i]))
    objs.append(finish_mesh("Arthur · Runner Undersuit", bm, mat_carbon, parent=parent))

    for idx, z_rib in enumerate((-0.004, 0.008)):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=False, cap_tris=False, segments=44, radius1=0.064, radius2=0.064, depth=0.007)
        for v in bm.verts:
            v.co.y -= 0.030
            v.co.z += z_rib
        objs.append(finish_mesh(f"Arthur · Neck Rib {idx}", bm, mat_carbon, parent=parent))

    # High Sculptural Marathon Techwear Collar
    bm = bmesh.new()
    collar_segs = 56
    start_ang = math.radians(-58)
    end_ang = math.radians(238)
    yc_col = -0.030
    collar_profiles = [
        (-0.034, 0.004, 0.070, 0.068, 0.095, 0.091),
        (-0.002, 0.022, 0.072, 0.070, 0.093, 0.089),
        (0.022, 0.044, 0.076, 0.075, 0.090, 0.088),
    ]
    in_r, out_r = [], []
    for zb, zlift, rxi, ryi, rxo, ryo in collar_profiles:
        ir, orow = [], []
        for i in range(collar_segs + 1):
            t = i / collar_segs
            ang = start_ang + (end_ang - start_ang) * t
            ca, sa = math.cos(ang), math.sin(ang)
            back_f = max(0.0, (sa + 0.35) / 1.35)
            z_h = zb + zlift * (back_f ** 1.3)
            ir.append(bm.verts.new((rxi * ca, yc_col + ryi * sa, z_h)))
            orow.append(bm.verts.new((rxo * ca, yc_col + ryo * sa, z_h)))
        in_r.append(ir)
        out_r.append(orow)

    for r in range(len(collar_profiles) - 1):
        for i in range(collar_segs):
            bm.faces.new((out_r[r][i], out_r[r][i + 1], out_r[r + 1][i + 1], out_r[r + 1][i]))
            bm.faces.new((in_r[r][i + 1], in_r[r][i], in_r[r + 1][i], in_r[r + 1][i + 1]))
    for i in range(collar_segs):
        bm.faces.new((out_r[-1][i], out_r[-1][i + 1], in_r[-1][i + 1], in_r[-1][i]))
    for end_idx, flip in ((0, False), (collar_segs, True)):
        for r in range(len(collar_profiles) - 1):
            q = (in_r[r][end_idx], out_r[r][end_idx], out_r[r + 1][end_idx], in_r[r + 1][end_idx])
            bm.faces.new(tuple(reversed(q)) if flip else q)
    objs.append(finish_mesh("Arthur · Runner Collar", bm, mat_graphite, parent=parent, bevel_w=0.0024))

    # Glowing Acid-Chartreuse Collar Rim Strip
    bm = bmesh.new()
    trim_segs = 44
    t_start = math.radians(-52)
    t_end = math.radians(232)
    trim_rows = []
    for dz_o, dr_o in ((-0.0025, 0.0014), (0.0025, 0.0014), (0.0025, -0.0028), (-0.0025, -0.0028)):
        row = []
        for i in range(trim_segs + 1):
            t = i / trim_segs
            ang = t_start + (t_end - t_start) * t
            ca, sa = math.cos(ang), math.sin(ang)
            back_f = max(0.0, (sa + 0.35) / 1.35)
            z_h = 0.0205 + 0.044 * (back_f ** 1.3) + dz_o
            row.append(bm.verts.new(((0.0905 + dr_o) * ca, yc_col + (0.0885 + dr_o) * sa, z_h)))
        trim_rows.append(row)
    for k in range(4):
        nk = (k + 1) % 4
        for i in range(trim_segs):
            bm.faces.new((trim_rows[k][i], trim_rows[k][i + 1], trim_rows[nk][i + 1], trim_rows[nk][i]))
    objs.append(finish_mesh("Arthur · Collar Signal Trim", bm, mat_accent, parent=parent))

    def torso_pt(z_val, ang):
        zs = [r[0] for r in rings]
        zc = max(zs[0], min(zs[-1], z_val))
        idx = 0
        for k in range(len(zs) - 1):
            if zs[k] <= zc <= zs[k + 1]:
                idx = k
                break
        t = (zc - zs[idx]) / (zs[idx + 1] - zs[idx] + 1e-8)
        rx = rings[idx][1] * (1 - t) + rings[idx + 1][1] * t
        ry_f = rings[idx][2] * (1 - t) + rings[idx + 1][2] * t
        ry_b = rings[idx][3] * (1 - t) + rings[idx + 1][3] * t
        yc = rings[idx][4] * (1 - t) + rings[idx + 1][4] * t
        ca, sa = math.cos(ang), math.sin(ang)
        ry = ry_f if sa < 0 else ry_b
        slope_fade = 1.0 if zc < -0.02 else 0.0
        z_adj = zc - 0.016 * slope_fade * ((abs(ca) ** 2.4) if zc > -0.14 else 0.0)
        return Vector((rx * ca, yc + ry * sa, z_adj))

    def make_plate(name, z_lo, z_hi, a_lo, a_hi, off, thick, mat_use, bevel_w=0.0026):
        bm = bmesh.new()
        nz, na = 10, 14
        og, ig = [], []
        for iz in range(nz + 1):
            z_h = z_lo + (z_hi - z_lo) * (iz / nz)
            orow, irow = [], []
            for ia in range(na + 1):
                ang = math.radians(a_lo + (a_hi - a_lo) * (ia / na))
                p = torso_pt(z_h, ang)
                n = Vector((p.x, p.y + 0.024, 0.24 if z_h > -0.07 else 0.05)).normalized()
                irow.append(bm.verts.new(p + n * off))
                orow.append(bm.verts.new(p + n * (off + thick)))
            ig.append(irow)
            og.append(orow)
        for iz in range(nz):
            for ia in range(na):
                bm.faces.new((og[iz][ia], og[iz][ia + 1], og[iz + 1][ia + 1], og[iz + 1][ia]))
                bm.faces.new((ig[iz][ia + 1], ig[iz][ia], ig[iz + 1][ia], ig[iz + 1][ia + 1]))
        for ia in range(na):
            bm.faces.new((ig[0][ia], ig[0][ia + 1], og[0][ia + 1], og[0][ia]))
            bm.faces.new((og[nz][ia], og[nz][ia + 1], ig[nz][ia + 1], ig[nz][ia]))
        for iz in range(nz):
            bm.faces.new((og[iz][0], og[iz + 1][0], ig[iz + 1][0], ig[iz][0]))
            bm.faces.new((ig[iz][na], ig[iz + 1][na], og[iz + 1][na], og[iz][na]))
        return finish_mesh(name, bm, mat_use, parent=parent, bevel_w=bevel_w)

    # Asymmetric Marathon Pauldrons
    objs.append(make_plate("Arthur · Ceramic Shoulder R", -0.152, -0.036, 130, 232, 0.003, 0.015, mat_ceramic, 0.0032))
    objs.append(make_plate("Arthur · Shoulder Vermilion Slash", -0.095, -0.078, 198, 222, 0.0182, 0.0045, mat_vermilion, 0.0012))

    objs.append(make_plate("Arthur · Graphite Shoulder L", -0.152, -0.036, -52, 50, 0.003, 0.015, mat_graphite, 0.0032))
    objs.append(make_plate("Arthur · Shoulder Accent Tag", -0.092, -0.075, -38, -10, 0.0182, 0.0045, mat_accent, 0.0012))

    # Layered Sternum Carapace
    objs.append(make_plate("Arthur · Clavicle Ceramic Plate", -0.064, -0.036, -114, -66, 0.004, 0.011, mat_ceramic, 0.0024))
    objs.append(make_plate("Arthur · Sternum Core", -0.208, -0.068, -120, -60, 0.005, 0.017, mat_graphite, 0.0034))
    objs.append(make_plate("Arthur · Sternum Inner Panel", -0.188, -0.118, -110, -70, 0.022, 0.005, mat_carbon, 0.0016))

    objs.append(make_plate("Arthur · Chest Accent Bar", -0.105, -0.091, -114, -92, 0.0222, 0.005, mat_accent, 0.0010))
    objs.append(make_plate("Arthur · Chest Vermilion Latch", -0.105, -0.091, -78, -68, 0.0222, 0.005, mat_vermilion, 0.0010))
    objs.append(make_plate("Arthur · Chest Ceramic Rail", -0.174, -0.160, -106, -74, 0.0265, 0.005, mat_ceramic, 0.0012))

    for x_bolt in (-0.068, 0.068):
        bm = bmesh.new()
        bmesh.ops.create_cone(bm, cap_ends=True, cap_tris=False, segments=6, radius1=0.0065, radius2=0.0065, depth=0.008)
        rot_b = Euler((math.radians(82), 0.0, 0.0), "XYZ")
        for v in bm.verts:
            p = v.co.copy()
            p.rotate(rot_b)
            v.co = p + Vector((x_bolt, -0.157, -0.194))
        objs.append(finish_mesh(f"Arthur · Bolt {x_bolt:+.2f}", bm, mat_metal, parent=parent, bevel_w=0.0008))

    # Dorsal Shoulder Telemetry Fin
    bm = bmesh.new()
    fin_pts = [
        (0.118, 0.048, -0.045),
        (0.132, 0.048, -0.045),
        (0.132, 0.088, -0.030),
        (0.118, 0.088, -0.030),
        (0.120, 0.068, 0.078),
        (0.130, 0.068, 0.078),
        (0.130, 0.096, 0.062),
        (0.120, 0.096, 0.062),
    ]
    fv = [bm.verts.new(p) for p in fin_pts]
    bm.faces.new((fv[0], fv[1], fv[5], fv[4]))
    bm.faces.new((fv[1], fv[2], fv[6], fv[5]))
    bm.faces.new((fv[2], fv[3], fv[7], fv[6]))
    bm.faces.new((fv[3], fv[0], fv[4], fv[7]))
    bm.faces.new((fv[4], fv[5], fv[6], fv[7]))
    bm.faces.new((fv[3], fv[2], fv[1], fv[0]))
    objs.append(finish_mesh("Arthur · Dorsal Fin", bm, mat_ceramic, parent=parent, bevel_w=0.0018))

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co = Vector((0.125 + v.co.x * 0.0115, 0.074 + v.co.y * 0.014, 0.073 + v.co.z * 0.006))
    objs.append(finish_mesh("Arthur · Dorsal Fin Tip", bm, mat_accent, parent=parent))

    return objs


def setup_render_studio():
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE_NEXT"
    scene.render.resolution_x = 900
    scene.render.resolution_y = 900
    scene.render.image_settings.file_format = "PNG"
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Punchy"

    world = bpy.data.worlds.new("MarathonWorld")
    scene.world = world
    world.use_nodes = True
    bg = world.node_tree.nodes.get("Background")
    if bg:
        bg.inputs["Color"].default_value = (*srgb(12, 15, 19), 1.0)
        bg.inputs["Strength"].default_value = 0.7

    def add_light(name, ltype, loc, energy, color_rgb, size=0.8, rot_target=(0, 0, 0.06)):
        ldata = bpy.data.lights.new(name, type=ltype)
        ldata.energy = energy
        ldata.color = srgb(*color_rgb)
        if ltype == "AREA":
            ldata.size = size
        lobj = bpy.data.objects.new(name, ldata)
        bpy.context.collection.objects.link(lobj)
        lobj.location = loc
        direction = Vector(rot_target) - Vector(loc)
        lobj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
        return lobj

    add_light("Key", "AREA", (-0.85, -1.05, 0.95), 95.0, (255, 245, 232), size=1.1)
    add_light("CoolFill", "AREA", (0.95, -0.75, 0.35), 32.0, (175, 218, 255), size=1.3)
    add_light("MarathonRim", "AREA", (0.78, 0.85, 0.55), 80.0, (210, 255, 0), size=0.65)
    add_light("LeftRim", "AREA", (-0.85, 0.72, 0.35), 24.0, (220, 235, 255), size=0.7)

    cam_data = bpy.data.cameras.new("Camera")
    cam_data.type = "ORTHO"
    cam_obj = bpy.data.objects.new("Camera", cam_data)
    bpy.context.collection.objects.link(cam_obj)
    scene.camera = cam_obj
    return scene, cam_obj


def main():
    clear_scene()

    mat_skin = make_mat(
        "Vinyl · Arthur Skin",
        (234, 186, 152),
        roughness=0.40,
        metallic=0.0,
        coat=0.14,
        coat_roughness=0.22,
        subsurface=0.12,
    )
    mat_hair = make_mat("Vinyl · Ash Brown Hair", (90, 64, 46), roughness=0.64, coat=0.06)
    mat_smile_dark = make_mat("Vinyl · Smile Shadow", (72, 36, 32), roughness=0.55)
    mat_teeth = make_mat("Vinyl · Smile Ivory", (248, 246, 240), roughness=0.18, coat=0.45)
    mat_visor_glass = make_mat(
        "Runner · Visor Smoked Shield",
        (16, 20, 26),
        roughness=0.05,
        metallic=0.32,
        coat=1.0,
        coat_roughness=0.02,
    )
    mat_carbon = make_mat("Runner · Carbon Undersuit", (26, 29, 34), roughness=0.62, metallic=0.14)
    mat_graphite = make_mat("Runner · Matte Graphite", (56, 62, 70), roughness=0.44, metallic=0.28, coat=0.15)
    mat_ceramic = make_mat("Runner · Bone Ceramic", (236, 237, 228), roughness=0.20, metallic=0.04, coat=0.72, coat_roughness=0.08)
    mat_metal = make_mat("Runner · Brushed Titanium", (185, 192, 198), roughness=0.28, metallic=0.88)
    mat_accent = make_mat(
        "Runner_Emissive_Accent",
        (210, 255, 0),
        roughness=0.20,
        metallic=0.05,
        emission_srgb=(210, 255, 0),
        emission_strength=1.9,
    )
    mat_vermilion = make_mat(
        "Runner · Signal Vermilion",
        (255, 59, 31),
        roughness=0.28,
        metallic=0.05,
        emission_srgb=(255, 59, 31),
        emission_strength=0.65,
    )
    mat_cyan = make_mat(
        "Runner · Cyber Cyan Optical",
        (0, 229, 255),
        roughness=0.15,
        metallic=0.15,
        emission_srgb=(0, 229, 255),
        emission_strength=2.2,
    )

    root = bpy.data.objects.new("Arthur_Runner_Root", None)
    bpy.context.collection.objects.link(root)

    head_obj = build_stylized_head(mat_skin, root)
    head_bvh = make_head_bvh(head_obj)

    all_parts = [root, head_obj]
    all_parts.append(build_stylized_neck(mat_skin, root))
    all_parts.extend(build_stylized_ears(mat_skin, root))
    all_parts.extend(build_vinyl_face_features(head_bvh, mat_hair, mat_smile_dark, mat_teeth, root))
    all_parts.extend(
        build_marathon_visor_and_comms(
            mat_ceramic, mat_graphite, mat_visor_glass, mat_accent, mat_cyan, root
        )
    )
    all_parts.extend(
        build_marathon_armor_bust(
            mat_carbon, mat_graphite, mat_ceramic, mat_accent, mat_vermilion, mat_metal, root
        )
    )

    scene, camera = setup_render_studio()
    views = {
        "stylized-front": (0.0, -1.25, 0.025),
        "stylized-three-quarter": (0.76, -1.02, 0.085),
        "stylized-side": (1.25, 0.0, 0.025),
        "stylized-close": (0.36, -1.10, 0.070),
    }
    for label, loc in views.items():
        camera.location = loc
        target = Vector((0.0, 0.0, 0.020 if label != "stylized-close" else 0.085))
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = 0.34 if label == "stylized-close" else 0.60
        scene.render.filepath = str(REVIEW / f"{label}.png")
        bpy.ops.render.render(write_still=True)

    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in all_parts:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = root

    bpy.ops.export_scene.gltf(
        filepath=str(GLB_OUT),
        export_format="GLB",
        use_selection=True,
        export_apply=True,
        export_yup=True,
        export_animations=False,
        export_skins=False,
        export_morph=False,
        export_cameras=False,
        export_lights=False,
    )
    print(f"STYLIZED_RUNNER_V2_DONE: {len(all_parts)} objects -> {GLB_OUT}")


if __name__ == "__main__":
    main()
