"""Enhance Arthur's 3D portrait from blender/arthur-realistic.blend:
- Refine masculine proportions (balanced crown, structured brow/jaw/cheekbones)
- Warm confident subtle smile & relaxed charismatic eye shape
- Rich espresso-brown eyes with realistic wet cornea sheen
- Smooth bilinear 3D-to-UV projection for natural low-set masculine eyebrows,
  lash-line depth, trimmed mustache + soft-feathered chin/jaw stubble, and clean shaved scalp
- Sleek matte-obsidian Marathon techwear overshirt with gunmetal hardware
- Save blender/arthur-marathon.blend, export public/models/arthur-head.glb,
  and render review angles to docs/review/realistic-*.png
"""

from pathlib import Path
import math
import bpy
import numpy as np
from mathutils import Vector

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
    """Smooth bilinear upsampling from (H, W, ...) to (target_size, target_size, ...)."""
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


def sculpt_face(skin_obj):
    """Apply smooth anatomical Gaussian deformations to refine likeness and charm."""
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
    sx_sign = np.sign(x)

    dx = np.zeros(n, dtype=np.float64)
    dy = np.zeros(n, dtype=np.float64)
    dz = np.zeros(n, dtype=np.float64)

    # 1. Balanced masculine cranium: slightly lower overly tall apex, gently fuller temples
    crown_t = smoothstep(0.175, 0.244, z)
    dz -= 0.0080 * (crown_t ** 1.25)
    temple_w = gauss3(ax, y, z, 0.068, -0.055, 0.185, 0.035, 0.075, 0.042)
    dx += sx_sign * 0.0034 * temple_w

    # 2. Stronger masculine supraorbital brow ridge (sits right over eye socket)
    brow_w = gauss3(ax, y, z, 0.028, -0.148, 0.148, 0.025, 0.022, 0.010)
    dy -= 0.0028 * brow_w

    # 3. Defined cheekbones & masculine mid-face structure
    cheek_w = gauss3(ax, y, z, 0.052, -0.118, 0.114, 0.022, 0.028, 0.018)
    dx += sx_sign * 0.0028 * cheek_w
    dy -= 0.0018 * cheek_w

    # 4. Stronger, cleaner masculine jawline angle (gonion)
    jaw_w = gauss3(ax, y, z, 0.052, -0.092, 0.058, 0.024, 0.032, 0.024)
    dx += sx_sign * 0.0036 * jaw_w
    dy -= 0.0014 * jaw_w

    # Clean, balanced masculine chin
    chin_w = gauss3(ax, y, z, 0.0, -0.145, 0.034, 0.024, 0.022, 0.016)
    dx += sx_sign * 0.0016 * chin_w * smoothstep(0.005, 0.024, ax)
    dy -= 0.0014 * chin_w

    # 5. Slightly friendlier, natural nose tip/bridge
    nose_w = gauss3(ax, y, z, 0.011, -0.162, 0.100, 0.011, 0.018, 0.014)
    dx += sx_sign * 0.0012 * nose_w

    # 6. Confident, warm closed-mouth half-smile
    mouth_corner_w = gauss3(ax, y, z, 0.024, -0.148, 0.068, 0.013, 0.016, 0.009)
    dz += 0.0040 * mouth_corner_w
    dy += 0.0020 * mouth_corner_w
    dx += sx_sign * 0.0018 * mouth_corner_w

    smile_cheek_w = gauss3(ax, y, z, 0.038, -0.136, 0.092, 0.018, 0.022, 0.017)
    dz += 0.0018 * smile_cheek_w
    dy -= 0.0012 * smile_cheek_w

    # 7. Relaxed charismatic upper eyelids (subtle hunter-eye confidence)
    upper_lid_w = gauss3(ax, y, z, 0.029, -0.141, 0.140, 0.014, 0.012, 0.005)
    dz -= 0.0011 * upper_lid_w

    world_pts[:, 0] += dx
    world_pts[:, 1] += dy
    world_pts[:, 2] += dz

    for i, v in enumerate(mesh.vertices):
        v.co = mat_inv @ Vector(world_pts[i])

    mesh.update()
    print("Sculpted facial likeness and expression on", skin_obj.name)


def build_uv_world_grid(mesh_obj, size=2048, gs=512):
    """Rasterize 3D world positions onto a UV grid and smoothly bilinear-upsample."""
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
            uv0 = uv_layer[i0].uv
            uv1 = uv_layer[i1].uv
            uv2 = uv_layer[i2].uv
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

            sub_pos = (
                w0[inside, None] * p0
                + w1[inside, None] * p1
                + w2[inside, None] * p2
            )
            pos_grid[vv[inside].astype(int), uu[inside].astype(int)] = sub_pos
            valid[vv[inside].astype(int), uu[inside].astype(int)] = 1.0

    # Dilate valid border by 2 pixels to prevent UV seam bleed during bilinear upsampling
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

    pos_hi = bilinear_upsample(pos_grid, size)
    valid_hi = bilinear_upsample(valid, size) > 0.5
    return pos_hi, valid_hi


def enhance_skin_texture(skin_obj):
    """Paint natural low-set masculine eyebrows, lash lines, trimmed mustache/stubble, and clean scalp."""
    img = bpy.data.images["middleage_lightskinned_male_diffuse.png"]
    w, h = img.size
    pixels = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))

    pos, valid = build_uv_world_grid(skin_obj, size=w)
    x = pos[:, :, 0]
    y = pos[:, :, 1]
    z = pos[:, :, 2]
    ax = np.abs(x)

    rng = np.random.default_rng(77)

    # 1. Clean shaved scalp across crown, temples, and rear skull (no buzz-cut blotches)
    forehead_mask = valid & (ax < 0.036) & (y < -0.140) & (z > 0.160) & (z < 0.184)
    clean_skin = np.median(pixels[forehead_mask, :3], axis=0) if np.any(forehead_mask) else np.array([0.78, 0.60, 0.49], dtype=np.float32)

    scalp_top = smoothstep(0.172, 0.205, z)
    scalp_back_sides = smoothstep(0.055, 0.105, z) * smoothstep(-0.088, -0.042, y)
    scalp_temples = smoothstep(0.148, 0.180, z) * smoothstep(-0.125, -0.075, y)
    crown_clean = valid.astype(np.float32) * np.clip(np.maximum(scalp_top, np.maximum(scalp_back_sides, scalp_temples)) * 0.92, 0.0, 0.94)
    fine_noise = rng.normal(0.0, 0.011, size=(h, w, 1)).astype(np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - crown_clean[:, :, None])
        + np.clip(clean_skin[None, None, :] + fine_noise, 0.0, 1.0) * crown_clean[:, :, None]
    )

    # 2. Subtle healthier, warmer skin vitality across face
    face_zone = valid.astype(np.float32) * smoothstep(-0.08, -0.125, y) * smoothstep(0.01, 0.05, z)
    warm_tint = np.array([1.03, 0.992, 0.955], dtype=np.float32)
    pixels[:, :, :3] = pixels[:, :, :3] * (1.0 + (warm_tint[None, None, :] - 1.0) * face_zone[:, :, None])

    cheek_warmth = valid.astype(np.float32) * gauss3(ax, y, z, 0.042, -0.132, 0.106, 0.024, 0.028, 0.020) * 0.085
    blush = np.array([0.74, 0.44, 0.36], dtype=np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - cheek_warmth[:, :, None])
        + blush[None, None, :] * cheek_warmth[:, :, None]
    )

    # 3. Natural, handsome, low-set masculine dark-brown eyebrows right on the brow ridge
    # Matches Arthur's photo: fuller inner-to-mid brow, subtle confident horizontal-to-gentle arch
    t_brow = np.clip((ax - 0.009) / (0.050 - 0.009), 0.0, 1.0)
    brow_center_z = 0.1436 + 0.0038 * np.sin(t_brow * math.pi * 0.85) - 0.0012 * (t_brow ** 2)
    brow_half_h = (
        0.0046
        * (1.0 - 0.45 * (t_brow ** 1.5))
        * smoothstep(0.0065, 0.013, ax)
        * (1.0 - smoothstep(0.044, 0.052, ax))
    )
    brow_dist = np.abs(z - brow_center_z) / (brow_half_h + 1e-5)
    brow_front = smoothstep(-0.120, -0.136, y)
    # Soft continuous core + feathered outer edge (no stippled gaps!)
    brow_core = np.exp(-0.5 * (brow_dist / 0.72) ** 2.2) * brow_front * valid.astype(np.float32)
    brow_micro = rng.uniform(0.84, 1.12, size=(h, w)).astype(np.float32)
    brow_alpha = np.clip(brow_core * brow_micro * 0.82, 0.0, 0.84)
    brow_color = np.array([0.14, 0.10, 0.075], dtype=np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - brow_alpha[:, :, None])
        + brow_color[None, None, :] * brow_alpha[:, :, None]
    )

    # 4. Subtle natural lash-line framing around the eye openings
    eye_dx = (ax - 0.0294) / 0.0145
    eye_dz = (z - 0.1340) / 0.0054
    eye_r = np.sqrt(eye_dx ** 2 + eye_dz ** 2)
    lash_ring = np.exp(-((eye_r - 1.02) / 0.24) ** 2) * smoothstep(-0.125, -0.138, y) * valid.astype(np.float32)
    upper_bias = 0.5 + 0.5 * smoothstep(0.132, 0.137, z)
    lash_alpha = np.clip(lash_ring * upper_bias * 0.40, 0.0, 0.42)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - lash_alpha[:, :, None])
        + np.array([0.13, 0.095, 0.08], dtype=np.float32)[None, None, :] * lash_alpha[:, :, None]
    )

    # 5. Handsome trimmed mustache + short boxed chin/jaw stubble (matches Arthur's photo!)
    # Smooth multi-scale organic follicle grain (soft base shadow + crisp micro-follicles)
    stubble_fine = rng.uniform(0.70, 1.15, size=(h, w)).astype(np.float32)
    stubble_coarse = bilinear_upsample(rng.uniform(0.75, 1.10, size=(256, 256)).astype(np.float32), w)
    stubble_tex = np.clip(stubble_fine * stubble_coarse, 0.55, 1.2)

    # A) Clean trimmed mustache curving softly around mouth corners
    stache_arch_z = 0.0792 - 0.0072 * ((ax / 0.028) ** 2)
    stache_half_h = 0.0048 * (1.0 - 0.30 * (ax / 0.030))
    stache_mask = (
        np.exp(-0.5 * ((z - stache_arch_z) / (stache_half_h + 1e-5)) ** 2)
        * (1.0 - smoothstep(0.021, 0.029, ax))
        * smoothstep(-0.132, -0.148, y)
        * (1.0 - 0.22 * np.exp(-((ax / 0.0036) ** 2)))
    )

    # B) Natural soul patch below lower lip
    soul_mask = gauss3(ax, y, z, 0.0, -0.153, 0.0565, 0.0085, 0.014, 0.0052)

    # C) Stronger chin beard + softer feathered jawline stubble (natural cheek fade, no harsh line!)
    lip_exclude = 1.0 - np.exp(-0.5 * (((ax / 0.024) ** 2) + (((z - 0.068) / 0.009) ** 2)))
    chin_core = (
        gauss3(ax, y, z, 0.0, -0.145, 0.036, 0.029, 0.026, 0.019)
        * lip_exclude
    )
    jaw_top_z = 0.050 + 0.038 * smoothstep(-0.145, -0.078, y)
    jaw_soft = (
        (1.0 - smoothstep(jaw_top_z - 0.016, jaw_top_z + 0.014, z))
        * smoothstep(0.012, 0.028, z)
        * smoothstep(-0.072, -0.102, y)
        * (1.0 - smoothstep(0.050, 0.068, ax))
        * lip_exclude
    )

    beard_density = np.clip(
        np.maximum(stache_mask * 0.72, np.maximum(soul_mask * 0.56, np.maximum(chin_core * 0.58, jaw_soft * 0.36))),
        0.0,
        0.74,
    ) * valid.astype(np.float32)

    beard_alpha = np.clip(beard_density * stubble_tex, 0.0, 0.70)
    beard_color = np.array([0.16, 0.115, 0.09], dtype=np.float32)
    pixels[:, :, :3] = (
        pixels[:, :, :3] * (1.0 - beard_alpha[:, :, None])
        + beard_color[None, None, :] * beard_alpha[:, :, None]
    )

    new_skin_img = bpy.data.images.new("arthur_skin_enhanced.png", width=w, height=h, alpha=True)
    new_skin_img.pixels = np.clip(pixels, 0.0, 1.0).ravel()
    new_skin_img.pack()

    skin_mat = skin_obj.data.materials[0]
    for node in skin_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = new_skin_img
        elif node.type == "BSDF_PRINCIPLED":
            node.inputs["Roughness"].default_value = 0.49
            node.inputs["Specular IOR Level"].default_value = 0.38
    print("Enhanced 2048x2048 skin texture with smooth low-set brows, lash-line, stubble, and clean scalp")


def enhance_eyes(eyes_obj):
    """Switch to warm rich espresso-brown eyes with realistic glossy cornea."""
    brown = bpy.data.images["brown_eye.png"]
    w, h = brown.size
    pixels = np.array(brown.pixels[:], dtype=np.float32).reshape((h, w, 4))

    lum = 0.299 * pixels[:, :, 0] + 0.587 * pixels[:, :, 1] + 0.114 * pixels[:, :, 2]
    iris_mask = (lum < 0.62) & (pixels[:, :, 3] > 0.5)
    pixels[iris_mask, 0] *= 0.78
    pixels[iris_mask, 1] *= 0.70
    pixels[iris_mask, 2] *= 0.64

    new_eye_img = bpy.data.images.new("arthur_brown_eyes.png", width=w, height=h, alpha=True)
    new_eye_img.pixels = np.clip(pixels, 0.0, 1.0).ravel()
    new_eye_img.pack()

    eye_mat = eyes_obj.data.materials[0]
    eye_mat.name = "Arthur · Brown eyes"
    for node in eye_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE":
            node.image = new_eye_img
        elif node.type == "BSDF_PRINCIPLED":
            node.inputs["Roughness"].default_value = 0.08
            node.inputs["Specular IOR Level"].default_value = 0.55
            if "Coat Weight" in node.inputs:
                node.inputs["Coat Weight"].default_value = 0.85
                node.inputs["Coat Roughness"].default_value = 0.04
    print("Upgraded eyes to rich dark brown with realistic cornea gloss")


def upgrade_techwear_shirt(shirt_obj):
    """Transform blue office button-down into sleek matte-obsidian techwear overshirt."""
    img = bpy.data.images["male_casualsuit01_diffuse.png"]
    w, h = img.size
    pixels = np.array(img.pixels[:], dtype=np.float32).reshape((h, w, 4))

    lum = 0.299 * pixels[:, :, 0] + 0.587 * pixels[:, :, 1] + 0.114 * pixels[:, :, 2]
    button_mask = lum > 0.55
    # Deep matte obsidian-charcoal fabric preserving natural woven shading
    base_shade = np.clip(lum * 0.17 + 0.022, 0.020, 0.115)
    pixels[:, :, 0] = base_shade * 0.94
    pixels[:, :, 1] = base_shade * 0.98
    pixels[:, :, 2] = base_shade * 1.06

    # Matte gunmetal hardware buttons
    pixels[button_mask, 0] = 0.12
    pixels[button_mask, 1] = 0.13
    pixels[button_mask, 2] = 0.14

    new_shirt_img = bpy.data.images.new("arthur_techwear_shirt.png", width=w, height=h, alpha=True)
    new_shirt_img.pixels = np.clip(pixels, 0.0, 1.0).ravel()
    new_shirt_img.pack()

    shirt_mat = shirt_obj.data.materials[0]
    shirt_mat.name = "Arthur · Techwear jacket"
    for node in shirt_mat.node_tree.nodes:
        if node.type == "TEX_IMAGE" and node.image and "diffuse" in node.image.name.lower():
            node.image = new_shirt_img
        elif node.type == "BSDF_PRINCIPLED":
            node.inputs["Roughness"].default_value = 0.78
            node.inputs["Metallic"].default_value = 0.05
            node.inputs["Specular IOR Level"].default_value = 0.30
    print("Upgraded shirt to sleek matte-obsidian techwear overshirt")


def main():
    bpy.ops.wm.open_mainfile(filepath=str(BLEND_IN))

    skin = bpy.data.objects["Arthur · Skin"]
    eyes = bpy.data.objects["Arthur · Eyes"]
    shirt = bpy.data.objects["Arthur · Shirt"]

    sculpt_face(skin)
    enhance_skin_texture(skin)
    enhance_eyes(eyes)
    upgrade_techwear_shirt(shirt)

    scene = bpy.context.scene
    camera = scene.camera
    views = {
        "realistic-front": (0, -1.2, 0.025),
        "realistic-three-quarter": (0.72, -1.0, 0.08),
        "realistic-side": (1.2, 0, 0.025),
        "realistic-close": (0.34, -1.1, 0.045),
    }
    for label, location in views.items():
        camera.location = location
        target = Vector((0, 0, 0.025 if label != "realistic-close" else 0.07))
        camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
        camera.data.ortho_scale = 0.34 if label == "realistic-close" else 0.55
        scene.render.filepath = str(REVIEW / f"{label}.png")
        bpy.ops.render.render(write_still=True)

    bpy.ops.file.pack_all()
    bpy.ops.wm.save_as_mainfile(filepath=str(BLEND_OUT))

    bpy.ops.object.select_all(action="DESELECT")
    for obj in (skin, eyes, shirt):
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
    print("ENHANCED_PORTRAIT_DONE:", GLB_OUT)


if __name__ == "__main__":
    main()
