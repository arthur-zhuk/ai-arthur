"""Build Arthur's clean-shaven, realistic portrait with MPFB and CC0 assets.
Run with Blender 4.3 and BLENDER_USER_RESOURCES pointed at blender/.user.
"""
from pathlib import Path
import math
import bpy
import bmesh
import addon_utils

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "blender" / "assets" / "system"
REVIEW = ROOT / "docs" / "review"
REVIEW.mkdir(parents=True, exist_ok=True)

addon_utils.enable("bl_ext.blender_org.mpfb")
from bl_ext.blender_org.mpfb.services.humanservice import HumanService
from bl_ext.blender_org.mpfb.services.targetservice import TargetService

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)

macro = {
    "gender": 1.0,
    "age": 0.43,
    "muscle": 0.52,
    "weight": 0.47,
    "proportions": 0.5,
    "height": 0.5,
    "cupsize": 0.5,
    "firmness": 0.5,
    "race": {"asian": 0.0, "caucasian": 1.0, "african": 0.0},
}
body = HumanService.create_human(mask_helpers=True, detailed_helpers=False, extra_vertex_groups=False, macro_detail_dict=macro)
body.name = "Arthur_Skin"

# Small, deterministic adjustments toward the supplied portrait: oval cranium,
# narrower chin, straight nose, and a relaxed neutral mouth.
targets = {
    "head/head-oval.target.gz": 0.28,
    "head/head-scale-horiz-decr.target.gz": 0.08,
    "chin/chin-width-decr.target.gz": 0.18,
    "chin/chin-height-incr.target.gz": 0.08,
    "nose/nose-width1-decr.target.gz": 0.08,
    "nose/nose-scale-depth-incr.target.gz": 0.10,
    "mouth/mouth-scale-horiz-decr.target.gz": 0.06,
}
for name, weight in targets.items():
    path = ROOT / "blender" / ".user" / "extensions" / "blender_org" / "mpfb" / "data" / "targets" / name
    if path.exists():
        TargetService.load_target(body, str(path), weight=weight)
    else:
        print("Optional target unavailable:", name)

skin_file = ASSETS / "skins" / "middleage_caucasian_male" / "middleage_caucasian_male.mhmat"
HumanService.set_character_skin(str(skin_file), body, skin_type="GAMEENGINE")

blue_eye = ASSETS / "eyes" / "materials" / "blue.mhmat"
eyes = HumanService.add_mhclo_asset(
    str(ASSETS / "eyes" / "high-poly" / "high-poly.mhclo"), body,
    asset_type="Eyes", subdiv_levels=0, material_type="GAMEENGINE",
    alternative_materials={"2c12f43b-1303-432c-b7ce-d78346baf2e6": str(blue_eye)},
    set_up_rigging=False,
)
eyes.name = "Arthur_Eyes"

shirt = HumanService.add_mhclo_asset(
    str(ASSETS / "clothes" / "male_casualsuit01" / "male_casualsuit01.mhclo"), body,
    asset_type="Clothes", subdiv_levels=1, material_type="GAMEENGINE", set_up_rigging=False,
)
shirt.name = "Arthur_Shirt"

# Bake all target shapes before applying helper masks and subdivision.
for obj in (body, eyes, shirt):
    bpy.ops.object.select_all(action="DESELECT")
    obj.select_set(True)
    bpy.context.view_layer.objects.active = obj
    if obj.data.shape_keys:
        bpy.ops.object.shape_key_remove(all=True, apply_mix=True)
    for modifier in list(obj.modifiers):
        try:
            bpy.ops.object.modifier_apply(modifier=modifier.name)
        except RuntimeError as exc:
            print("Modifier warning", obj.name, modifier.name, exc)

# Retain a restrained head-and-shoulders bust rather than a floating head.
bpy.context.view_layer.update()
top = max((body.matrix_world @ v.co).z for v in body.data.vertices)
cut_z = top - 0.49
for obj in (body, shirt):
    bm = bmesh.new()
    bm.from_mesh(obj.data)
    bmesh.ops.bisect_plane(
        bm, geom=list(bm.verts) + list(bm.edges) + list(bm.faces),
        dist=0.00001, plane_co=(0, 0, cut_z), plane_no=(0, 0, 1),
        clear_inner=True, clear_outer=False,
    )
    bm.to_mesh(obj.data)
    bm.free()
    obj.data.update()

# Center the exported bust around the face for a simple Three.js camera rig.
bpy.context.view_layer.update()
points = [obj.matrix_world @ v.co for obj in (body, shirt, eyes) for v in obj.data.vertices]
min_z = min(v.z for v in points)
max_z = max(v.z for v in points)
offset_z = -(min_z + max_z) / 2
# Eyes and shirt are children of the body; moving them as well would apply the
# centering offset twice and leave the eye sockets empty.
body.location.z += offset_z
for obj in (body, eyes, shirt):
    obj.name = obj.name.replace("Arthur_", "Arthur · ")

# Use explicit, glTF-safe PBR materials. MPFB's game-engine node groups are
# useful interactively, but direct image wiring gives deterministic web export.
def pbr_material(name, color_path, roughness, normal_path=None):
    mat = bpy.data.materials.new(name)
    mat.use_nodes = True
    nodes = mat.node_tree.nodes
    nodes.clear()
    output = nodes.new("ShaderNodeOutputMaterial")
    shader = nodes.new("ShaderNodeBsdfPrincipled")
    shader.inputs["Roughness"].default_value = roughness
    shader.inputs["Metallic"].default_value = 0.0
    shader.inputs["Specular IOR Level"].default_value = 0.34
    mat.node_tree.links.new(shader.outputs["BSDF"], output.inputs["Surface"])
    image = nodes.new("ShaderNodeTexImage")
    image.image = bpy.data.images.load(str(color_path), check_existing=True)
    mat.node_tree.links.new(image.outputs["Color"], shader.inputs["Base Color"])
    if "eyes" in name.lower():
        # The eye map contains a transparent cornea region; without this link
        # the cornea renders as an opaque black shell over the iris.
        mat.node_tree.links.new(image.outputs["Alpha"], shader.inputs["Alpha"])
        mat.surface_render_method = "DITHERED"
    if normal_path:
        normal_image = nodes.new("ShaderNodeTexImage")
        normal_image.image = bpy.data.images.load(str(normal_path), check_existing=True)
        normal_image.image.colorspace_settings.name = "Non-Color"
        normal = nodes.new("ShaderNodeNormalMap")
        normal.inputs["Strength"].default_value = 0.55
        mat.node_tree.links.new(normal_image.outputs["Color"], normal.inputs["Color"])
        mat.node_tree.links.new(normal.outputs["Normal"], shader.inputs["Normal"])
    return mat

body.data.materials.clear()
body.data.materials.append(pbr_material(
    "Arthur · Skin",
    ASSETS / "skins" / "middleage_caucasian_male" / "middleage_lightskinned_male_diffuse.png",
    0.58,
))
eyes.data.materials.clear()
eyes.data.materials.append(pbr_material(
    "Arthur · Blue eyes", ASSETS / "eyes" / "materials" / "blue_eye.png", 0.20,
))
shirt.data.materials.clear()
shirt.data.materials.append(pbr_material(
    "Arthur · Midnight shirt",
    ASSETS / "clothes" / "male_casualsuit01" / "male_casualsuit01_diffuse.png",
    0.82,
    ASSETS / "clothes" / "male_casualsuit01" / "male_casualsuit01_normal.png",
))

# Subdivision after the portrait shaping keeps the face smooth in close-ups.
for obj, level in ((body, 2), (eyes, 1), (shirt, 1)):
    bpy.context.view_layer.objects.active = obj
    modifier = obj.modifiers.new("Portrait finish", "SUBSURF")
    modifier.levels = level
    modifier.render_levels = level
    bpy.ops.object.modifier_apply(modifier=modifier.name)
    for polygon in obj.data.polygons:
        polygon.use_smooth = True

# A compact studio rig is saved in the .blend but not exported to glTF.
world = bpy.data.worlds.new("Arthur · Studio world")
world.use_nodes = True
world.node_tree.nodes["Background"].inputs[0].default_value = (0.13, 0.16, 0.18, 1)
world.node_tree.nodes["Background"].inputs[1].default_value = 0.18
bpy.context.scene.world = world

def area(name, location, energy, color, size):
    data = bpy.data.lights.new(name, "AREA")
    data.energy = energy
    data.color = color
    data.shape = "DISK"
    data.size = size
    obj = bpy.data.objects.new(name, data)
    bpy.context.collection.objects.link(obj)
    obj.location = location
    direction = -obj.location
    obj.rotation_euler = direction.to_track_quat("-Z", "Y").to_euler()
    return obj

area("Key · warm softbox", (-0.42, -0.55, 0.38), 6, (1.0, 0.82, 0.68), 0.42)
area("Fill · cool softbox", (0.38, -0.30, 0.08), 3, (0.70, 0.84, 1.0), 0.35)
area("Rim · crown", (0.12, 0.28, 0.34), 5, (0.82, 0.94, 1.0), 0.25)

scene = bpy.context.scene
scene.render.engine = "BLENDER_EEVEE_NEXT"
scene.render.resolution_x = 900
scene.render.resolution_y = 900
scene.render.resolution_percentage = 100
scene.render.image_settings.file_format = "PNG"
scene.render.film_transparent = False
scene.view_settings.view_transform = "AgX"
scene.view_settings.look = "AgX - Medium High Contrast"
scene.render.image_settings.color_mode = "RGBA"

camera_data = bpy.data.cameras.new("Portrait review camera")
camera = bpy.data.objects.new("Portrait review camera", camera_data)
bpy.context.collection.objects.link(camera)
scene.camera = camera
camera_data.type = "ORTHO"
camera_data.ortho_scale = 0.55

views = {
    "realistic-front": (0, -1.2, 0.025),
    "realistic-three-quarter": (0.72, -1.0, 0.08),
    "realistic-side": (1.2, 0, 0.025),
    "realistic-close": (0.34, -1.1, 0.045),
}
for label, location in views.items():
    camera.location = location
    target = __import__("mathutils").Vector((0, 0, 0.025 if label != "realistic-close" else 0.07))
    camera.rotation_euler = (target - camera.location).to_track_quat("-Z", "Y").to_euler()
    camera_data.ortho_scale = 0.34 if label == "realistic-close" else 0.55
    scene.render.filepath = str(REVIEW / f"{label}.png")
    bpy.ops.render.render(write_still=True)

# Save source with all packed image dependencies.
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / "blender" / "arthur-realistic.blend"))

bpy.ops.object.select_all(action="DESELECT")
for obj in (body, eyes, shirt):
    obj.select_set(True)
bpy.context.view_layer.objects.active = body
bpy.ops.export_scene.gltf(
    filepath=str(ROOT / "public" / "models" / "arthur-head.glb"),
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
print("REALISTIC_PORTRAIT_DONE", len(body.data.vertices), "skin vertices", "cut", cut_z)
