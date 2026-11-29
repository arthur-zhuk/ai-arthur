"""Build Arthur's Marathon-inspired Synthetic Runner 3D portrait from blender/arthur-realistic.blend:
- Accurate likeness sculpt: sleek oval/tapered athletic jawline, fuller upper cheeks,
  clean balanced shaved cranium, refined nose, friendly warm expression
- Natural warm ash-brown eyebrows (feathered, never heavy/angry), bright warm hazel-brown eyes,
  trimmed ash-brown mustache + chin goatee/stubble matching Arthur's reference photos
- Subtle cybernetic Runner panel seam lines along the side neck/jaw/temple + sleek sculpted
  temple neural-interface transceiver
- Replaces the collared office shirt with a sculpted Bungie Marathon-inspired Runner Shell:
  high-collar matte-carbon techwear undersuit, beveled bone-white ceramic/polymer chest &
  shoulder armor plates, acid-chartreuse (#D2FF00) & vermilion (#FF3B1F) graphic accents
- Exports public/models/arthur-head.glb, saves blender/arthur-marathon.blend,
  and renders 4 review angles to docs/review/realistic-*.png
"""

from pathlib import Path
import math
import bpy
import bmesh
import numpy as np
from mathutils import Vector, Euler

ROOT = Path(__file__).resolve().parents[1]
BLEND_IN = ROOT / "blender" / "arthur-realistic.blend"
BLEND_OUT = ROOT / "blender" / "arthur-marathon.blend"
GLB_OUT = ROOT / "public" / "models" / "arthur-head.glb"
REVIEW = ROOT / "docs" / "review"
REVIEW.mkdir(parents=True, exist_ok=True)


def smoothstep(edge0, edge1, x):
    t = np.clip((x - edge0) / (edge1 - edge0 + 1e-8), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def gauss3(x, y, z, cx, cy, cz, sx, sy, sz):
    return np.exp(
        -0.5 * (((x - cx) / sx) ** 2 + ((y - cy) / sy) ** 2 + ((z - cz) / sz) ** 2)
    )


def bilinear_upsample(grid, target_size):
    src_h, src_w = grid.shape[:2]
    ys = np.linspace(0, src_h - 1, target_size, dtype=np.float32)
    xs = np.linspace(0, src_w - 1, target_size, dtype=np.float32)
    y0 = np.floor(ys).astype(np.int32)
    x0 = np.floor(xs).astype(np.int32)
    y1 = np.minimum(y0 + 1, src_h - 1)
    x1 = np.minimum(x0 + 1, src_w - 1)
    wy = (ys - y0)[:, None]
    wx = (xs - x0)[None, :]
    if grid.ndim == 3:
        wy = wy[:, :, None]
        wx = wx[:, :, None]
    top = grid[y0][:, x0] * (1.0 - wx) + grid[y0][:, x1] * wx
    bot = grid[y1][:, x0] * (1.0 - wx) + grid[y1][:, x1] * wx
    return top * (1.0 - wy) + bot * wy


def sculpt_arthur_likeness(skin_obj):
    """Sculpt proportions toward Arthur's real face: fuller rounded cranium & cheeks,
    sleek tapered athletic jaw/chin, friendly smile, bright relaxed eyes."""
    mesh = skin_obj.data
    mat = skin_obj.matrix_world
    mat_inv = mat.inverted()

    n = len(mesh.vertices)
    world_pts = np.empty((n, 3), dtype=np.float64)
    for i, v in enumerate(mesh.vertices):
        p = mat @ v.co
        world_pts[i] = (p.x, p.y, p.z)

    x = world_pts[:, 0]
    y = world_pts[:, 1]
    z = world_pts[:, 2]
    ax = np.abs(x)
    sx = np.sign(x)

    dx = np.zeros(n, dtype=np.float64)
    dy = np.zeros(n, dtype=np.float64)
    dz = np.zeros(n, dtype=np.float64)

    # 1. Balanced smooth athletic cranium (slightly shorter top, rounder upper sides)
    crown_t = smoothstep(0.178, 0.244, z)
    dz -= 0.0085 * (crown_t ** 1.2)
    upper_head_w = gauss3(ax, y, z, 0.068, -0.050, 0.186, 0.036, 0.078, 0.044)
    dx += sx * 0.0042 * upper_head_w

    # 2. Gentle brow fullness (NOT heavy caveman overhang)
    brow_w = gauss3(ax, y, z, 0.028, -0.148, 0.150, 0.026, 0.020, 0.011)
    dy -= 0.0014 * brow_w

    # 3. Fuller, youthful cheekbones (Arthur's signature warm upper-mid face)
    cheek_w = gauss3(ax, y, z, 0.048, -0.122, 0.112, 0.024, 0.028, 0.020)
    dx += sx * 0.0038 * cheek_w
    dy -= 0.0022 * cheek_w

    # 4. Sleeker, tapered athletic lower jaw & refined chin (removes boxy heaviness!)
    lower_jaw_w = gauss3(ax, y, z, 0.050, -0.105, 0.050, 0.022, 0.034, 0.024)
    dx -= sx * 0.0032 * lower_jaw_w  # taper inward for sleeker oval-diamond face
    dz += 0.0018 * lower_jaw_w

    chin_taper_w = gauss3(ax, y, z, 0.022, -0.142, 0.032, 0.016, 0.022, 0.016)
    dx -= sx * 0.0024 * chin_taper_w
    # Slight clean chin forward projection
    chin_tip_w = gauss3(ax, y, z, 0.0, -0.146, 0.032, 0.015, 0.018, 0.013)
    dy -= 0.0018 * chin_tip_w

    # 5. Friendly natural nose (slightly softer tip, clean bridge)
    nose_tip_w = gauss3(ax, y, z, 0.0, -0.171, 0.097, 0.014, 0.016, 0.012)
    dz += 0.0012 * nose_tip_w
    nose_wings_w = gauss3(ax, y, z, 0.013, -0.158, 0.098, 0.009, 0.014, 0.011)
    dx += sx * 0.0014 * nose_wings_w

    # 6. Warm, charismatic, natural smile (wider corners lifted cleanly + smiling cheek apple)
    mouth_corner_w = gauss3(ax, y, z, 0.024, -0.148, 0.068, 0.014, 0.017, 0.010)
    dz += 0.0056 * mouth_corner_w
    dy += 0.0030 * mouth_corner_w
    dx += sx * 0.0030 * mouth_corner_w

    smile_cheek_w = gauss3(ax, y, z, 0.038, -0.135, 0.096, 0.020, 0.024, 0.018)
    dz += 0.0026 * smile_cheek_w
    dy -= 0.0018 * smile_cheek_w

    # Soften lower lip slightly so mouth looks relaxed & warm
    lower_lip_w = gauss3(ax, y, z, 0.0, -0.156, 0.064, 0.018, 0.012, 0.006)
    dz += 0.0008 * lower_lip_w

    # 7. Slightly subtle squint of lower lid (Duchenne smile warmth!)
    lower_lid_w = gauss3(ax, y, z, 0.029, -0.142, 0.127, 0.014, 0.012, 0.005)
    dz += 0.0010 * lower_lid_w

    world_pts[:, 0] += dx
    world_pts[:, 1] += dy
    world_pts[:, 2] += dz

    for i, v in enumerate(mesh.vertices):
        v.co = mat_inv @ Vector(world_pts[i])

    mesh.update()
    print("Sculpted Arthur likeness on", skin_obj.name)


def build_uv_world_grid(mesh_obj, size=2048, gs=512):
    mesh = mesh_obj.data
    mat = mesh_obj.matrix_world
    uv_layer = mesh.uv_layers.active.data

    pos_grid = np.zeros((gs, gs, 3), dtype=np.float32)
    valid = np.zeros((gs, gs), dtype=np.float32)
    world_v = np.array([tuple(mat @ v.co) for v in mesh.vertices], dtype=np.float32)

    for poly in mesh.polygons:
        l_indices = list(poly.loop_indices)
        for k in range(1, len(l_indices) - 1):
            i0, i1, i2 = l_indices[0], l_indices[k], l_indices[k + 1]
            uv0, uv1, uv2 = uv_layer[i0].uv, uv_layer[i1].uv, uv_layer[i2].uv
            p0 = world_v[mesh.loops[i0].vertex_index]
            p1 = world_v[mesh.loops[i1].vertex_index]
            p2 = world_v[mesh.loops[i2].vertex_index]

            u0, v0 = uv0.x * (gs - 1), uv0.y * (gs - 1)
            u1, v1 = uv1.x * (gs - 1), uv1.y * (gs - 1)
            u2, v2 = uv2.x * (gs - 1), uv2.y * (gs - 1)

            min_u = max(0, int(math.floor(min(u0, u1, u2))))
            max_u = min(gs - 1, int(math.ceil(max(u0, u1, u2))))
            min_v = max(0, int(math.floor(min(v0, v1, v2))))
            max_v = min(gs - 1, int(math.ceil(max(v0, v1, v2))))

            denom = (v1 - v2) * (u0 - u2) + (u2 - u1) * (v0 - v2)
            if abs(denom) < 1e-8:
                continue

            uu, vv = np.meshgrid(
                np.arange(min_u, max_u + 1, dtype=np.float32),
                np.arange(min_v, max_v + 1, dtype=np.float32),
            )
            w0 = ((v1 - v2) * (uu - u2) + (u2 - u1) * (vv - v2)) / denom
            w1 = ((v2 - v0) * (uu - u2) + (u0 - u2) * (vv - v2)) / denom
            w2 = 1.0 - w0 - w1
            inside = (w0 >= -0.02) & (w1 >= -0.02) & (w2 >= -0.02)
            if not np.any(inside):
                continue

            sub_pos = w0[inside, None] * p0 + w1[inside, None] * p1 + w2[inside, None] * p2
            pos_grid[vv[inside].astype(int), uu[inside].astype(int)] = sub_pos
            valid[vv[inside].astype(int), uu[inside].astype(int)] = 1.0

    for _ in range(2):
        missing = valid < 0.5
        if not np.any(missing):
            break
        acc = np.zeros_like(pos_grid)
        cnt = np.zeros_like(valid)
        for dy_s, dx_s in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            rolled_v = np.roll(np.roll(valid, dy_s, axis=0), dx_s, axis=1)
            rolled_p = np.roll(np.roll(pos_grid, dy_s, axis=0), dx_s, axis=1)
            acc += rolled_p * rolled_v[:, :, None]
            cnt += rolled_v
        fill = missing & (cnt > 0.5)
        pos_grid[fill] = acc[fill] / cnt[fill, None]
        valid[fill] = 1.0

    return bilinear_upsample(pos_grid, size), bilinear_upsample(valid, size) > 0.5


def enhance_skin_runner_texture(skin_obj):
    """Paint natural ash-brown brows, Arthur's trimmed mustache + chin goatee, clean scalp,
    and razor-clean Marathon Runner synthetic panel seam lines on the neck/temples."""
    img = bpy.data.images["middleage_lightskinned_male_diffuse.png"]
    w, h = img.size
    pixels = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))

    pos, valid = build_uv_world_grid(skin_obj, size=w)
    x = pos[:, :, 0]
    y = pos[:, :, 1]
    z = pos[:, :, 2]
    ax = np.abs(x)

    rng = np.random.default_rng(108)

    # 1. Clean shaved cranium (matches forehead skin tone seamlessly)
    forehead_mask = valid & (ax < 0.036) & (y < -0.140) & (z > 0.160) & (z < 0.184)
    clean_skin = np.median(pixels[forehead_mask, :3], axis=0) if np.any(forehead_mask) else np.array([0.78, 0.60, 0.49], dtype=np.float32)

    scalp_top = smoothstep(0.170, 0.202, z)
    scalp_back_sides = smoothstep(0.050, 0.100, z) * smoothstep(-0.088, -0.040, y)
    scalp_temples = smoothstep(0.146, 0.178, z) * smoothstep(-0.125, -0.072, y)
    crown_clean = valid.astype(np.float32) * np.clip(np.maximum(scalp_top, np.maximum(scalp_back_sides, scalp_temples)) * 0.93, 0.0, 0.95)
    fine_noise = rng.normal(0.0, 0.010, size=(h, w, 1)).astype(np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - crown_clean[:, :, None])
        + np.clip(clean_skin[None, None, :] + fine_noise, 0.0, 1.0) * crown_clean[:, :, None]
    )

    # 2. Healthy, slightly warm, clean graphic-realism skin tone
    face_zone = valid.astype(np.float32) * smoothstep(-0.08, -0.125, y) * smoothstep(0.01, 0.05, z)
    warm_tint = np.array([1.035, 0.995, 0.960], dtype=np.float32)
    pixels[:, :, :3] = pixels[:, :, :3] * (1.0 + (warm_tint[None, None, :] - 1.0) * face_zone[:, :, None])

    cheek_warmth = valid.astype(np.float32) * gauss3(ax, y, z, 0.044, -0.130, 0.108, 0.025, 0.028, 0.020) * 0.09
    blush = np.array([0.76, 0.46, 0.38], dtype=np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - cheek_warmth[:, :, None])
        + blush[None, None, :] * cheek_warmth[:, :, None]
    )

    # 3. Soft, natural warm ash-brown eyebrows (NOT heavy black angry bars!)
    # Matches Arthur's real photos: soft, medium-light brown, gentle friendly arch above eyes
    t_brow = np.clip((ax - 0.011) / (0.052 - 0.011), 0.0, 1.0)
    brow_center_z = 0.1462 + 0.0052 * np.sin(t_brow * math.pi * 0.86) - 0.0014 * (t_brow ** 2)
    brow_half_h = (
        0.0036
        * (1.0 - 0.42 * (t_brow ** 1.4))
        * smoothstep(0.0085, 0.0155, ax)
        * (1.0 - smoothstep(0.046, 0.054, ax))
    )
    brow_dist = np.abs(z - brow_center_z) / (brow_half_h + 1e-5)
    brow_front = smoothstep(-0.120, -0.136, y)
    brow_core = np.exp(-0.5 * (brow_dist / 0.78) ** 2.0) * brow_front * valid.astype(np.float32)
    brow_micro = rng.uniform(0.84, 1.12, size=(h, w)).astype(np.float32)
    brow_alpha = np.clip(brow_core * brow_micro * 0.66, 0.0, 0.68)
    brow_color = np.array([0.24, 0.175, 0.13], dtype=np.float32)  # natural warm ash-brown!
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - brow_alpha[:, :, None])
        + brow_color[None, None, :] * brow_alpha[:, :, None]
    )

    # 4. Subtle natural lash-line definition around eyes
    eye_dx = (ax - 0.0294) / 0.0145
    eye_dz = (z - 0.1340) / 0.0054
    eye_r = np.sqrt(eye_dx ** 2 + eye_dz ** 2)
    lash_ring = np.exp(-((eye_r - 1.02) / 0.24) ** 2) * smoothstep(-0.125, -0.138, y) * valid.astype(np.float32)
    upper_bias = 0.45 + 0.55 * smoothstep(0.132, 0.137, z)
    lash_alpha = np.clip(lash_ring * upper_bias * 0.34, 0.0, 0.36)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - lash_alpha[:, :, None])
        + np.array([0.18, 0.13, 0.10], dtype=np.float32)[None, None, :] * lash_alpha[:, :, None]
    )

    # 5. Arthur's signature clean trimmed mustache + chin goatee + whisper-light jaw stubble
    stubble_fine = rng.uniform(0.68, 1.18, size=(h, w)).astype(np.float32)
    stubble_coarse = bilinear_upsample(rng.uniform(0.78, 1.10, size=(256, 256)).astype(np.float32), w)
    stubble_tex = np.clip(stubble_fine * stubble_coarse, 0.55, 1.2)

    # Trimmed mustache
    stache_arch_z = 0.0795 - 0.0068 * ((ax / 0.027) ** 2)
    stache_half_h = 0.0045 * (1.0 - 0.28 * (ax / 0.028))
    stache_mask = (
        np.exp(-0.5 * ((z - stache_arch_z) / (stache_half_h + 1e-5)) ** 2)
        * (1.0 - smoothstep(0.021, 0.028, ax))
        * smoothstep(-0.134, -0.148, y)
        * (1.0 - 0.20 * np.exp(-((ax / 0.0036) ** 2)))
    )

    # Soul patch
    soul_mask = gauss3(ax, y, z, 0.0, -0.153, 0.0565, 0.0080, 0.014, 0.0050)

    # Clean chin goatee (matching both Arthur's photos!) + very light tapered jaw stubble
    lip_exclude = 1.0 - np.exp(-0.5 * (((ax / 0.025) ** 2) + (((z - 0.068) / 0.009) ** 2)))
    chin_goatee = (
        gauss3(ax, y, z, 0.0, -0.145, 0.035, 0.024, 0.024, 0.017)
        * lip_exclude
    )
    jaw_whisper = (
        (1.0 - smoothstep(0.038, 0.064, z))
        * smoothstep(0.014, 0.026, z)
        * smoothstep(-0.082, -0.118, y)
        * (1.0 - smoothstep(0.044, 0.060, ax))
        * lip_exclude
    )

    beard_density = np.clip(
        np.maximum(stache_mask * 0.62, np.maximum(soul_mask * 0.48, np.maximum(chin_goatee * 0.56, jaw_whisper * 0.22))),
        0.0,
        0.64,
    ) * valid.astype(np.float32)

    # Even out any left-right chin brightness asymmetry in the base diffuse before applying goatee
    chin_even = valid.astype(np.float32) * gauss3(ax, y, z, 0.0, -0.145, 0.036, 0.034, 0.028, 0.022) * 0.38
    chin_base = clean_skin * np.array([0.96, 0.94, 0.93], dtype=np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - chin_even[:, :, None])
        + chin_base[None, None, :] * chin_even[:, :, None]
    )

    beard_alpha = np.clip(beard_density * stubble_tex, 0.0, 0.62)
    beard_color = np.array([0.23, 0.165, 0.125], dtype=np.float32)  # warm sandy/ash brown
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - beard_alpha[:, :, None])
        + beard_color[None, None, :] * beard_alpha[:, :, None]
    )

    # 6. MARATHON SYNTHETIC RUNNER SHELL PANEL SEAMS (subtle, ultra-crisp, graphic realism!)
    # Clean hairline cybernetic seam lines ONLY on the side neck & behind temple (face stays 100% human & recognizable!)
    # A) Vertical cybernetic neck seam along sternocleidomastoid line
    neck_seam_x = 0.046 + 0.008 * smoothstep(-0.04, 0.04, z)
    neck_seam = (
        np.exp(-((ax - neck_seam_x) / 0.00085) ** 2)
        * smoothstep(-0.085, -0.050, z)
        * (1.0 - smoothstep(0.028, 0.044, z))
        * smoothstep(-0.040, -0.075, y)
    )
    # B) Horizontal collarbone/neck ring seam
    neck_ring = (
        np.exp(-((z - (-0.012)) / 0.00085) ** 2)
        * smoothstep(-0.115, -0.065, y)
        * (1.0 - smoothstep(0.050, 0.068, ax))
    )
    # C) Subtle temple-to-crown cybernetic shell split line behind brow/cheekbone
    temple_y = -0.082 - 0.024 * smoothstep(0.115, 0.190, z)
    temple_seam = (
        np.exp(-((y - temple_y) / 0.00085) ** 2)
        * smoothstep(0.118, 0.132, z)
        * (1.0 - smoothstep(0.188, 0.205, z))
        * smoothstep(0.056, 0.066, ax)
    )

    seam_alpha = np.clip(np.maximum(neck_seam, np.maximum(neck_ring, temple_seam)) * 0.55, 0.0, 0.58) * valid.astype(np.float32)
    seam_color = np.array([0.08, 0.09, 0.10], dtype=np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - seam_alpha[:, :, None])
        + seam_color[None, None, :] * seam_alpha[:, :, None]
    )

    new_skin_img = bpy.data.images.new("arthur_runner_skin.png", width=w, height=h, alpha=True)
    new_skin_img.pixels = np.clip(pixels, 0.0, 1.0).ravel()
    new_skin_img.pack()

    skin_mat = skin_obj.data.materials[0]
    skin_mat.name = "Arthur · Runner Skin"
    for node in skin_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = new_skin_img
        elif node.type == "BSDF_PRINCIPLED":
            # Subtle satin synthetic-porcelain graphic realism sheen
            node.inputs["Roughness"].default_value = 0.44
            node.inputs["Specular IOR Level"].default_value = 0.42
    print("Applied Arthur likeness + subtle Marathon Runner seams onto 2048x2048 skin map")


def enhance_eyes(eyes_obj):
    """Warm, lifelike medium-dark hazel-brown eyes with crisp catchlight."""
    brown = bpy.data.images["brown_eye.png"]
    w, h = brown.size
    pixels = np.array(brown.pixels[:], dtype=np.float32).reshape((h, w, 4))

    lum = 0.299 * pixels[:, :, 0] + 0.587 * pixels[:, :, 1] + 0.114 * pixels[:, :, 2]
    iris_mask = (lum < 0.62) & (pixels[:, :, 3] > 0.5)
    # Warm rich chestnut-hazel brown (brighter & warmer than black!)
    pixels[iris_mask, 0] = np.clip(pixels[iris_mask, 0] * 0.96, 0.0, 1.0)
    pixels[iris_mask, 1] = np.clip(pixels[iris_mask, 1] * 0.86, 0.0, 1.0)
    pixels[iris_mask, 2] = np.clip(pixels[iris_mask, 2] * 0.72, 0.0, 1.0)

    new_eye_img = bpy.data.images.new("arthur_hazel_eyes.png", width=w, height=h, alpha=True)
    new_eye_img.pixels = np.clip(pixels, 0.0, 1.0).ravel()
    new_eye_img.pack()

    eye_mat = eyes_obj.data.materials[0]
    eye_mat.name = "Arthur · Hazel eyes"
    for node in eye_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = new_eye_img
        elif node.type == "BSDF_PRINCIPLED":
            node.inputs["Roughness"].default_value = 0.07
            node.inputs["Specular IOR Level"].default_value = 0.58
            if "Coat Weight" in node.inputs:
                node.inputs["Coat Weight"].default_value = 0.90
                node.inputs["Coat Roughness"].default_value = 0.03
    print("Upgraded eyes to warm lifelike hazel-brown")


def make_pbr_mat(name, base_color, roughness=0.45, metallic=0.0, coat=0.0, emission=None, emission_strength=0.0):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    out = nodes.new("ShaderNodeOutputMaterial")
    bsdf = nodes.new("ShaderNodeBsdfPrincipled")
    bsdf.inputs["Base Color"].default_value = (*base_color, 1.0)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    if "Coat Weight" in bsdf.inputs:
        bsdf.inputs["Coat Weight"].default_value = coat
        bsdf.inputs["Coat Roughness"].default_value = 0.14
    if emission is not None and emission_strength > 0:
        bsdf.inputs["Emission Color"].default_value = (*emission, 1.0)
        bsdf.inputs["Emission Strength"].default_value = emission_strength
    mat.node_tree.links.new(bsdf.outputs["BSDF"], out.inputs["Surface"])
    return mat


def add_bevel_smooth(obj, width=0.0035, segments=2):
    mod = obj.modifiers.new("Bevel", "BEVEL")
    mod.width = width
    mod.segments = segments
    mod.limit_method = "ANGLE"
    mod.angle_limit = math.radians(30)
    bpy.context.view_layer.objects.active = obj
    bpy.ops.object.modifier_apply(modifier=mod.name)
    for p in obj.data.polygons:
        p.use_smooth = True


def create_runner_shell_armor(parent_obj):
    """Build sculpted Bungie Marathon-inspired Runner Shell:
    - High sculptural matte-carbon ribbed techwear collar & undersuit torso
    - Beveled glossy bone-white ceramic/polymer collarbone & shoulder armor plates
    - Acid-chartreuse (#D2FF00) emissive collar telemetry strip & shoulder accent bars
    - Signal-vermilion (#FF3B1F) micro-hazard tag
    - Sleek temple neural transceiver node behind left ear/temple
    """
    mat_carbon = make_pbr_mat("Runner · Carbon Undersuit", (0.045, 0.050, 0.056), roughness=0.68, metallic=0.12)
    mat_slate = make_pbr_mat("Runner · Matte Graphite", (0.095, 0.105, 0.115), roughness=0.52, metallic=0.28)
    mat_ceramic = make_pbr_mat("Runner · Bone Ceramic Plate", (0.86, 0.87, 0.83), roughness=0.22, metallic=0.04, coat=0.65)
    mat_lime = make_pbr_mat(
        "Runner · Acid Chartreuse",
        (0.82, 1.0, 0.0),
        roughness=0.25,
        metallic=0.1,
        emission=(0.82, 1.0, 0.0),
        emission_strength=1.6,
    )
    mat_vermilion = make_pbr_mat(
        "Runner · Signal Vermilion",
        (1.0, 0.22, 0.12),
        roughness=0.30,
        metallic=0.05,
        emission=(1.0, 0.22, 0.12),
        emission_strength=0.6,
    )
    mat_cyan = make_pbr_mat(
        "Runner · Cyber Cyan Optical",
        (0.0, 0.90, 1.0),
        roughness=0.15,
        metallic=0.2,
        emission=(0.0, 0.90, 1.0),
        emission_strength=2.2,
    )

    created = []
    # Note: parent_obj (Arthur · Skin) has a z-offset in matrix_world; build all parts in world coords
    # then parent with matrix_parent_inverse so world coordinates stay exact!
    inv_parent = parent_obj.matrix_world.inverted()

    def finalize_part(name, mesh_data, mat, bevel_w=0.003):
        obj = bpy.data.objects.new(name, mesh_data)
        bpy.context.collection.objects.link(obj)
        obj.data.materials.append(mat)
        if bevel_w > 0:
            add_bevel_smooth(obj, width=bevel_w, segments=2)
        else:
            for p in obj.data.polygons:
                p.use_smooth = True
        obj.parent = parent_obj
        obj.matrix_parent_inverse = inv_parent
        created.append(obj)
        return obj

    # 1. Sculpted Matte-Carbon Torso Undersuit (tight athletic chest & traps covering lower neck cleanly)
    bm = bmesh.new()
    rings = [
        # (z, rx, ry_front, ry_back, y_center)
        (-0.245, 0.255, 0.122, 0.116, -0.022),
        (-0.185, 0.275, 0.128, 0.120, -0.022),
        (-0.125, 0.280, 0.126, 0.116, -0.024),
        (-0.078, 0.252, 0.116, 0.108, -0.028),
        (-0.040, 0.192, 0.104, 0.098, -0.034),
        (-0.010, 0.118, 0.084, 0.086, -0.042),
        (0.008, 0.075, 0.069, 0.073, -0.046),
    ]
    segs = 64
    ring_verts = []
    for z_val, rx, ry_f, ry_b, yc in rings:
        row = []
        slope_fade = 1.0 if z_val < -0.02 else 0.0
        for i in range(segs):
            ang = (2.0 * math.pi * i) / segs
            ca = math.cos(ang)
            sa = math.sin(ang)
            ry = ry_f if sa < 0 else ry_b
            x_v = rx * ca
            y_v = yc + ry * sa
            z_adj = z_val - 0.018 * slope_fade * ((abs(ca) ** 2.4) if z_val > -0.14 else 0.0)
            row.append(bm.verts.new((x_v, y_v, z_adj)))
        ring_verts.append(row)
    for r in range(len(ring_verts) - 1):
        for i in range(segs):
            ni = (i + 1) % segs
            bm.faces.new((ring_verts[r][i], ring_verts[r][ni], ring_verts[r + 1][ni], ring_verts[r + 1][i]))
    bm.normal_update()
    mesh_torso = bpy.data.meshes.new("Runner_Undersuit_Mesh")
    bm.to_mesh(mesh_torso)
    bm.free()
    finalize_part("Arthur · Runner Undersuit", mesh_torso, mat_carbon, bevel_w=0.0)

    # 2. Iconic High Sculptural Marathon Techwear Collar (clean beveled wrap seated smoothly on undersuit!)
    bm = bmesh.new()
    collar_segs = 52
    start_ang = math.radians(-58)   # wide open front framing chin/neck cleanly
    end_ang = math.radians(238)
    collar_profiles = [
        # (z_base, z_back_lift, rx_in, ry_in, rx_out, ry_out)
        (-0.032, 0.004, 0.073, 0.070, 0.095, 0.090),
        (0.000, 0.020, 0.074, 0.071, 0.091, 0.087),
        (0.020, 0.036, 0.077, 0.075, 0.088, 0.085),
    ]
    yc_col = -0.046
    in_rings = []
    out_rings = []
    for zb, zlift, rxi, ryi, rxo, ryo in collar_profiles:
        ri_row, ro_row = [], []
        for i in range(collar_segs + 1):
            t = i / collar_segs
            ang = start_ang + (end_ang - start_ang) * t
            ca, sa = math.cos(ang), math.sin(ang)
            back_factor = max(0.0, (sa + 0.35) / 1.35)
            z_here = zb + zlift * (back_factor ** 1.35)
            ri_row.append(bm.verts.new((rxi * ca, yc_col + ryi * sa, z_here)))
            ro_row.append(bm.verts.new((rxo * ca, yc_col + ryo * sa, z_here)))
        in_rings.append(ri_row)
        out_rings.append(ro_row)

    for r in range(len(collar_profiles) - 1):
        for i in range(collar_segs):
            bm.faces.new((out_rings[r][i], out_rings[r][i + 1], out_rings[r + 1][i + 1], out_rings[r + 1][i]))
            bm.faces.new((in_rings[r][i + 1], in_rings[r][i], in_rings[r + 1][i], in_rings[r + 1][i + 1]))
    for i in range(collar_segs):
        bm.faces.new((out_rings[-1][i], out_rings[-1][i + 1], in_rings[-1][i + 1], in_rings[-1][i]))
    for end_idx, flip in ((0, False), (collar_segs, True)):
        for r in range(len(collar_profiles) - 1):
            quad = (in_rings[r][end_idx], out_rings[r][end_idx], out_rings[r + 1][end_idx], in_rings[r + 1][end_idx])
            bm.faces.new(tuple(reversed(quad)) if flip else quad)
    bm.normal_update()
    mesh_collar = bpy.data.meshes.new("Runner_Collar_Mesh")
    bm.to_mesh(mesh_collar)
    bm.free()
    finalize_part("Arthur · Runner Collar", mesh_collar, mat_slate, bevel_w=0.0020)

    # 3. Sleek Emissive Acid-Chartreuse Collar Telemetry Trim hugging the upper rim
    bm = bmesh.new()
    trim_segs = 36
    t_start = math.radians(-48)
    t_end = math.radians(228)
    trim_rings = []
    for dz_off, dr_off in ((-0.0022, 0.0012), (0.0022, 0.0012), (0.0022, -0.0024), (-0.0022, -0.0024)):
        row = []
        for i in range(trim_segs + 1):
            t = i / trim_segs
            ang = t_start + (t_end - t_start) * t
            ca, sa = math.cos(ang), math.sin(ang)
            back_factor = max(0.0, (sa + 0.35) / 1.35)
            z_here = 0.0185 + 0.036 * (back_factor ** 1.35) + dz_off
            rx = 0.0885 + dr_off
            ry = 0.0855 + dr_off
            row.append(bm.verts.new((rx * ca, yc_col + ry * sa, z_here)))
        trim_rings.append(row)
    for k in range(4):
        nk = (k + 1) % 4
        for i in range(trim_segs):
            bm.faces.new((trim_rings[k][i], trim_rings[k][i + 1], trim_rings[nk][i + 1], trim_rings[nk][i]))
    bm.normal_update()
    mesh_trim = bpy.data.meshes.new("Runner_Collar_Trim_Mesh")
    bm.to_mesh(mesh_trim)
    bm.free()
    finalize_part("Arthur · Collar Signal Trim", mesh_trim, mat_lime, bevel_w=0.0)

    # 4. Form-Fitting Contoured Marathon Shoulder Armor Plates (derived directly from torso surface!)
    def torso_surface_point(z_val, ang):
        # Interpolate torso ring params at any z_val so armor hugs the undersuit with zero gap!
        zs = [r[0] for r in rings]
        z_clamped = max(zs[0], min(zs[-1], z_val))
        idx = 0
        for k in range(len(zs) - 1):
            if zs[k] <= z_clamped <= zs[k + 1]:
                idx = k
                break
        t = (z_clamped - zs[idx]) / (zs[idx + 1] - zs[idx] + 1e-8)
        rx = rings[idx][1] * (1 - t) + rings[idx + 1][1] * t
        ry_f = rings[idx][2] * (1 - t) + rings[idx + 1][2] * t
        ry_b = rings[idx][3] * (1 - t) + rings[idx + 1][3] * t
        yc = rings[idx][4] * (1 - t) + rings[idx + 1][4] * t
        ca, sa = math.cos(ang), math.sin(ang)
        ry = ry_f if sa < 0 else ry_b
        x_v = rx * ca
        y_v = yc + ry * sa
        slope_fade = 1.0 if z_clamped < -0.02 else 0.0
        z_adj = z_clamped - 0.018 * slope_fade * ((abs(ca) ** 2.4) if z_clamped > -0.14 else 0.0)
        return Vector((x_v, y_v, z_adj))

    def make_conformal_shell_plate(name, z_min, z_max, ang_start_deg, ang_end_deg, offset, thickness, mat_use):
        bm = bmesh.new()
        nz, na = 10, 14
        out_grid = []
        in_grid = []
        for iz in range(nz + 1):
            tz = iz / nz
            z_here = z_min + (z_max - z_min) * tz
            o_row, i_row = [], []
            for ia in range(na + 1):
                ta = ia / na
                ang = math.radians(ang_start_deg + (ang_end_deg - ang_start_deg) * ta)
                p = torso_surface_point(z_here, ang)
                # Outward normal from torso centerline
                n = Vector((p.x, p.y + 0.028, 0.25 if z_here > -0.07 else 0.05)).normalized()
                p_in = p + n * offset
                p_out = p + n * (offset + thickness)
                i_row.append(bm.verts.new(p_in))
                o_row.append(bm.verts.new(p_out))
            in_grid.append(i_row)
            out_grid.append(o_row)

        for iz in range(nz):
            for ia in range(na):
                bm.faces.new((out_grid[iz][ia], out_grid[iz][ia + 1], out_grid[iz + 1][ia + 1], out_grid[iz + 1][ia]))
                bm.faces.new((in_grid[iz][ia + 1], in_grid[iz][ia], in_grid[iz + 1][ia], in_grid[iz + 1][ia + 1]))
        # Stitch 4 borders cleanly
        for ia in range(na):
            bm.faces.new((in_grid[0][ia], in_grid[0][ia + 1], out_grid[0][ia + 1], out_grid[0][ia]))
            bm.faces.new((out_grid[nz][ia], out_grid[nz][ia + 1], in_grid[nz][ia + 1], in_grid[nz][ia]))
        for iz in range(nz):
            bm.faces.new((out_grid[iz][0], out_grid[iz + 1][0], in_grid[iz + 1][0], in_grid[iz][0]))
            bm.faces.new((in_grid[iz][na], in_grid[iz + 1][na], out_grid[iz + 1][na], out_grid[iz][na]))

        bm.normal_update()
        mesh_p = bpy.data.meshes.new(name + "_Mesh")
        bm.to_mesh(mesh_p)
        bm.free()
        finalize_part(name, mesh_p, mat_use, bevel_w=0.0022)

    # Asymmetric Marathon color-blocked shoulder caps hugging the deltoid/traps cleanly:
    # Right shoulder (viewer's left, -X -> ang around 180 deg): Glossy Bone-White Ceramic!
    make_conformal_shell_plate("Arthur · Ceramic Shoulder R", -0.148, -0.036, 132, 232, 0.002, 0.011, mat_ceramic)
    # Left shoulder (viewer's right, +X -> ang around 0 deg): Matte Graphite Armor!
    make_conformal_shell_plate("Arthur · Graphite Shoulder L", -0.148, -0.036, -52, 48, 0.002, 0.011, mat_slate)

    # 5. Contoured Front Sternum Carapace (sits cleanly ON TOP of the front chest with crisp bevels!)
    make_conformal_shell_plate("Arthur · Sternum Core", -0.205, -0.068, -118, -62, 0.004, 0.014, mat_slate)
    # Bone-white upper clavicle collar plate bridging the front chest below the collar
    make_conformal_shell_plate("Arthur · Clavicle Accent", -0.064, -0.038, -112, -68, 0.003, 0.009, mat_ceramic)

    # 6. Flush-Mounted Graphic-Realism Telemetry Bars sitting cleanly on the Sternum Core!
    def make_chest_bar(name, z_lo, z_hi, a_lo, a_hi, mat_b):
        make_conformal_shell_plate(name, z_lo, z_hi, a_lo, a_hi, 0.0175, 0.0045, mat_b)

    make_chest_bar("Arthur · Chest Lime Bar", -0.105, -0.094, -112, -96, mat_lime)
    make_chest_bar("Arthur · Chest Vermilion Tag", -0.105, -0.094, -78, -70, mat_vermilion)
    make_chest_bar("Arthur · Chest White Stripe", -0.174, -0.162, -108, -72, mat_ceramic)
    # Subtle acid-chartreuse chevron accent on the left matte-graphite shoulder plate
    make_conformal_shell_plate("Arthur · Shoulder Lime Tag", -0.088, -0.072, -38, -12, 0.0135, 0.004, mat_lime)

    # 7. Sleek Marathon Temple Neural-Link Transceiver (behind left temple, subtle cyber-cyan optical dot!)
    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = 0.074 + v.co.x * 0.008
        v.co.y = -0.082 + v.co.y * 0.028
        v.co.z = 0.146 + v.co.z * 0.010
    bm.normal_update()
    mesh_node = bpy.data.meshes.new("Runner_Temple_Node_Mesh")
    bm.to_mesh(mesh_node)
    bm.free()
    finalize_part("Arthur · Neural Link Housing", mesh_node, mat_slate, bevel_w=0.0015)

    bm = bmesh.new()
    bmesh.ops.create_cube(bm, size=1.0)
    for v in bm.verts:
        v.co.x = 0.0785 + v.co.x * 0.0025
        v.co.y = -0.088 + v.co.y * 0.011
        v.co.z = 0.146 + v.co.z * 0.0035
    bm.normal_update()
    mesh_led = bpy.data.meshes.new("Runner_Temple_LED_Mesh")
    bm.to_mesh(mesh_led)
    bm.free()
    finalize_part("Arthur · Neural Link Optical", mesh_led, mat_cyan, bevel_w=0.0)

    print(f"Created {len(created)} sculpted Marathon Runner shell components")
    return created


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_IN))

    skin = bpy.data.objects["Arthur · Skin"]
    eyes = bpy.data.objects["Arthur · Eyes"]
    old_shirt = bpy.data.objects.get("Arthur · Shirt")

    # Remove the plain collared button-down shirt completely
    if old_shirt is not None:
        bpy.data.objects.remove(old_shirt, do_unlink=True)

    # Trim ONLY bare skin shoulders/traps outside the neck (never touch the chin at y < -0.095!)
    bm_trim = bmesh.new()
    bm_trim.from_mesh(skin.data)
    mat_w = skin.matrix_world
    verts_to_remove = []
    for v in bm_trim.verts:
        p = mat_w @ v.co
        if p.z < -0.020 or (p.z < 0.012 and p.y > -0.095 and abs(p.x) > 0.064):
            verts_to_remove.append(v)
    if verts_to_remove:
        bmesh.ops.delete(bm_trim, geom=verts_to_remove, context="VERTS")
    bm_trim.normal_update()
    bm_trim.to_mesh(skin.data)
    bm_trim.free()
    skin.data.update()

    sculpt_arthur_likeness(skin)
    enhance_skin_runner_texture(skin)
    enhance_eyes(eyes)
    shell_parts = create_runner_shell_armor(skin)

    # Render updated review angles
    scene = bpy.context.scene
    camera = scene.camera
    views = {
        "realistic-front": (0, -1.2, 0.025),
        "realistic-three-quarter": (0.72, -1.0, 0.08),
        "realistic-side": (1.2, 0, 0.025),
        "realistic-close": (0.34, -1.1, 0.055),
    }
    for label, location in views.items():
        camera.location = location
        target = Vector((0, 0, 0.025 if label != "realistic-close" else 0.075))
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = 0.34 if label == "realistic-close" else 0.58
        scene.render.filepath = str(REVIEW / f"{label}.png")
        bpy.ops.render.render(write_still=True)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

    export_objs = [skin, eyes, *shell_parts]
    bpy.ops.object.select_all(action="DESELECT")
    for obj in export_objs:
        obj.select_set(True)
    bpy.context.view_layer.objects.active = skin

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
        export_image_format="WEBP",
    )
    print("MARATHON_RUNNER_DONE:", GLB_OUT)


if __name__ == "__main__":
    main()
