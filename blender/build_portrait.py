"""Deterministic Blender build for Arthur's stylized web portrait.
Run: blender -b --factory-startup --python-exit-code 1 --python blender/build_portrait.py
"""
from pathlib import Path
import math
import bpy
from mathutils import Vector

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "public" / "models"
REVIEW = ROOT / "docs" / "review"
OUT.mkdir(parents=True, exist_ok=True)
REVIEW.mkdir(parents=True, exist_ok=True)

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
for data in bpy.data.materials:
    bpy.data.materials.remove(data)


def material(name, color, roughness=0.6, metallic=0.0):
    mat = bpy.data.materials.new(name)
    mat.diffuse_color = (*color, 1)
    mat.use_nodes = True
    bsdf = mat.node_tree.nodes.get("Principled BSDF")
    bsdf.inputs["Base Color"].default_value = (*color, 1)
    bsdf.inputs["Roughness"].default_value = roughness
    bsdf.inputs["Metallic"].default_value = metallic
    return mat


skin = material("Arthur · Skin", (0.38, 0.16, 0.085), 0.62)
skin.node_tree.nodes.get("Principled BSDF").inputs["Subsurface Weight"].default_value = 0.055
beard = material("Arthur · Goatee and brows", (0.035, 0.022, 0.017), 0.88)
lips = material("Arthur · Lips", (0.29, 0.095, 0.063), 0.68)
mouth_mat = material("Arthur · Mouth line", (0.055, 0.018, 0.014), 0.85)
sclera = material("Arthur · Eye sclera", (0.79, 0.75, 0.66), 0.28)
iris = material("Arthur · Brown iris", (0.07, 0.035, 0.016), 0.3)
pupil = material("Arthur · Pupil", (0.008, 0.006, 0.005), 0.18)
glint = material("Arthur · Eye glint", (0.95, 0.95, 0.88), 0.08)
shirt = material("Arthur · Charcoal shirt", (0.022, 0.045, 0.041), 0.92)


def finish(obj, name, mat, smooth=True):
    obj.name = name
    if mat:
        obj.data.materials.append(mat)
    if smooth and obj.type == "MESH":
        for poly in obj.data.polygons:
            poly.use_smooth = True
    return obj


def uv(name, loc, scale, mat=None, segments=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments, ring_count=rings, location=loc)
    obj = bpy.context.object
    obj.scale = scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    return finish(obj, name, mat)


def curve(name, points, radius, mat, resolution=3):
    data = bpy.data.curves.new(name, "CURVE")
    data.dimensions = "3D"
    data.resolution_u = 16
    data.bevel_depth = radius
    data.bevel_resolution = resolution
    spline = data.splines.new("BEZIER")
    spline.bezier_points.add(len(points) - 1)
    for point, co in zip(spline.bezier_points, points):
        point.co = co
        point.handle_left_type = "AUTO"
        point.handle_right_type = "AUTO"
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    data.materials.append(mat)
    return obj


root = bpy.data.objects.new("Arthur_Head", None)
bpy.context.collection.objects.link(root)

# Continuous anatomical mass: crown, jaw, cheeks, nose, ears, and neck.
parts = []
head = uv("Cranium", (0, 0.009, 0.158), (0.087, 0.077, 0.108))
for v in head.data.vertices:
    z = v.co.z + head.location.z
    if z < 0.13:
        t = max(0.0, min(1.0, (z - 0.052) / 0.078))
        v.co.x *= 0.82 + 0.18 * t
    if z > 0.22:
        v.co.y *= 0.96
parts.append(head)
parts += [
    uv("Jaw", (0, 0.005, 0.080), (0.058, 0.055, 0.048)),
    uv("Chin", (0, -0.030, 0.053), (0.044, 0.037, 0.027)),
    uv("Neck", (0, 0.013, 0.005), (0.041, 0.041, 0.064)),
]
for side in (-1, 1):
    parts += [
        uv("Cheek", (side * 0.042, -0.037, 0.119), (0.028, 0.010, 0.027)),
        uv("Ear", (side * 0.085, 0.004, 0.139), (0.017, 0.013, 0.030)),
        uv("Ear concha", (side * 0.090, -0.006, 0.139), (0.010, 0.009, 0.019)),
    ]
parts += [
    uv("Nose bridge", (0, -0.071, 0.153), (0.013, 0.018, 0.041)),
    uv("Nose tip", (0, -0.091, 0.126), (0.019, 0.022, 0.016)),
]
for side in (-1, 1):
    parts.append(uv("Nose wing", (side * 0.017, -0.086, 0.119), (0.014, 0.016, 0.010)))

bpy.ops.object.select_all(action="DESELECT")
for obj in parts:
    obj.select_set(True)
bpy.context.view_layer.objects.active = head
bpy.ops.object.join()
head = bpy.context.object
head.name = "Arthur_Skin"
remesh = head.modifiers.new("Continuous sculpt union", "REMESH")
remesh.mode = "VOXEL"
remesh.voxel_size = 0.0022
remesh.use_smooth_shade = True
bpy.ops.object.modifier_apply(modifier=remesh.name)
smooth = head.modifiers.new("Sculpt smoothing", "SMOOTH")
smooth.factor = 1.25
smooth.iterations = 7
bpy.ops.object.modifier_apply(modifier=smooth.name)
sub = head.modifiers.new("Surface finish", "SUBSURF")
sub.levels = 1
sub.render_levels = 1
bpy.ops.object.modifier_apply(modifier=sub.name)
decimate = head.modifiers.new("Browser geometry budget", "DECIMATE")
decimate.ratio = 0.28
bpy.ops.object.modifier_apply(modifier=decimate.name)
head.data.materials.clear()
head.data.materials.append(skin)
for poly in head.data.polygons:
    poly.use_smooth = True
head.parent = root

# Inner ear shadows add depth without cutting the continuous skin.
for side, label in ((-1, "R"), (1, "L")):
    inner = uv(f"Ear_Inner_{label}", (side * 0.096, -0.009, 0.139), (0.005, 0.004, 0.014), lips, 32, 20)
    inner.parent = root

# Eye assemblies are separate so Three.js can blink them as a unit.
for side, label in ((-1, "R"), (1, "L")):
    center = Vector((side * 0.0335, -0.0685, 0.160))
    eye_root = bpy.data.objects.new(f"Eye_{label}", None)
    bpy.context.collection.objects.link(eye_root)
    eye_root.location = center
    eye_root.parent = root
    pieces = [
        uv(f"Eye_Sclera_{label}", center, (0.021, 0.0115, 0.0078), sclera),
        uv(f"Eye_Iris_{label}", center + Vector((0, -0.0105, 0)), (0.0072, 0.0024, 0.0072), iris, 40, 24),
        uv(f"Eye_Pupil_{label}", center + Vector((0, -0.0124, 0)), (0.0036, 0.0012, 0.0036), pupil, 32, 20),
        uv(f"Eye_Glint_{label}", center + Vector((-0.002, -0.0134, 0.0024)), (0.0014, 0.0008, 0.0014), glint, 24, 16),
    ]
    for obj in pieces:
        world = obj.matrix_world.copy()
        obj.parent = eye_root
        obj.matrix_world = world
    upper_lid = uv(f"Eyelid_Cover_{label}", center + Vector((0, -0.001, 0.006)), (0.022, 0.012, 0.0048), skin, 40, 24)
    upper_lid.parent = root
    rim = curve(f"Eyelid_{label}", [
        (side * 0.013, -0.076, 0.161),
        (side * 0.032, -0.080, 0.168),
        (side * 0.054, -0.068, 0.161),
    ], 0.0016, skin)
    rim.parent = root
    brow = curve(f"Brow_{label}", [
        (side * 0.011, -0.071, 0.184),
        (side * 0.032, -0.075, 0.189),
        (side * 0.055, -0.061, 0.183),
    ], 0.0022, beard)
    brow.parent = root

# Closed, friendly mouth and the reference's distinctive connected goatee.
mouth = curve("Mouth_Smile", [(-0.025, -0.074, 0.083), (0, -0.082, 0.080), (0.025, -0.074, 0.083)], 0.0013, mouth_mat)
mouth.parent = root
lower_lip = curve("Lower_Lip", [(-0.019, -0.075, 0.078), (0, -0.081, 0.075), (0.019, -0.075, 0.078)], 0.0021, lips)
lower_lip.parent = root
for side, label in ((-1, "R"), (1, "L")):
    moustache = uv(f"Moustache_{label}", (side * 0.013, -0.078, 0.093), (0.017, 0.004, 0.0042), beard, 40, 24)
    moustache.rotation_euler[1] = side * math.radians(8)
    moustache.parent = root
    connector = curve(f"Goatee_Connector_{label}", [
        (side * 0.025, -0.070, 0.090),
        (side * 0.029, -0.064, 0.067),
        (side * 0.022, -0.059, 0.047),
    ], 0.0028, beard)
    connector.parent = root
chin_beard = uv("Goatee_Chin", (0, -0.059, 0.043), (0.026, 0.0055, 0.017), beard)
chin_beard.parent = root
soul = uv("Goatee_SoulPatch", (0, -0.075, 0.066), (0.008, 0.003, 0.006), beard, 40, 24)
soul.parent = root
for side, label in ((-1, "R"), (1, "L")):
    nostril = uv(f"Nostril_{label}", (side * 0.011, -0.103, 0.116), (0.0032, 0.0016, 0.0018), mouth_mat, 28, 16)
    nostril.parent = root

# A restrained bust makes the head feel intentionally presented, not disconnected.
bust = uv("Arthur_Shirt", (0, 0.024, -0.053), (0.132, 0.071, 0.063), shirt, 64, 40)
bust.parent = root
collar = curve("Shirt_Collar", [
    (-0.047, -0.014, -0.013), (-0.034, -0.039, -0.026),
    (0, -0.047, -0.033), (0.034, -0.039, -0.026), (0.047, -0.014, -0.013),
], 0.004, shirt)
collar.parent = root

# Studio review scene; none of these helpers are exported.
world = bpy.data.worlds.new("Portrait review world")
bpy.context.scene.world = world
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.055, 0.065, 0.06, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.25


def area(name, loc, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = color
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = loc
    obj.rotation_euler = (Vector((0, 0, 0.12)) - obj.location).to_track_quat("-Z", "Y").to_euler()
    return obj


area("Review key", (-0.35, -0.42, 0.48), 12, (1.0, 0.82, 0.66), 0.32)
area("Review fill", (0.32, -0.25, 0.22), 5, (0.65, 0.78, 1.0), 0.28)
area("Review rim", (0.15, 0.25, 0.35), 12, (0.78, 1.0, 0.55), 0.22)
cam_data = bpy.data.cameras.new("Review camera")
cam = bpy.data.objects.new("Review camera", cam_data)
bpy.context.collection.objects.link(cam)
bpy.context.scene.camera = cam
cam.data.type = "ORTHO"
cam.data.ortho_scale = 0.40
scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 700
scene.render.resolution_y = 700
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = True
scene.view_settings.look = "AgX - Medium High Contrast"

views = {
    "front": (0, -0.65, 0.15),
    "three-quarter": (0.43, -0.52, 0.20),
    "side": (0.65, 0, 0.15),
    "back": (0, 0.65, 0.15),
}
for name, loc in views.items():
    cam.location = loc
    cam.rotation_euler = (Vector((0, 0, 0.105)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.render.filepath = str(REVIEW / f"portrait-{name}.png")
    bpy.ops.render.render(write_still=True)

# Keep the native source clean and export only the portrait hierarchy.
bpy.ops.object.select_all(action="DESELECT")
root.select_set(True)
for obj in root.children_recursive:
    obj.select_set(True)
bpy.context.view_layer.objects.active = root
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender" / "arthur-portrait.blend"))
bpy.ops.export_scene.gltf(
    filepath=str(OUT / "arthur-head.glb"),
    export_format="GLB",
    use_selection=True,
    export_apply=True,
    export_animations=False,
    export_cameras=False,
    export_lights=False,
    export_materials="EXPORT",
)
print(f"PORTRAIT_SKIN_VERTICES={len(head.data.vertices)}")
print(f"PORTRAIT_OBJECTS={len(root.children_recursive)}")
print(f"GLB={OUT / 'arthur-head.glb'}")
