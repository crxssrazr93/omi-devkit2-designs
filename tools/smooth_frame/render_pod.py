"""Product render of the smooth pod in its frame (Blender, run headless):

    blender -b -P render_pod.py -- <frame.stl> <out.png> <view> [samples] [device]

view: hero | top | side | back. device: GPU (OptiX) or CPU. Meshes are in mm; the scene is in metres.
"""
import math, os, sys
import bpy
from mathutils import Vector

argv = sys.argv[sys.argv.index("--") + 1:]
FRAME, OUT, VIEW = argv[0], argv[1], argv[2]
SAMPLES = int(argv[3]) if len(argv) > 3 else 256
DEVICE = argv[4] if len(argv) > 4 else "GPU"
HERE = os.path.dirname(os.path.abspath(__file__))

bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene


def material(name, rgb, rough, coat=0.0, sss=0.0):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    p = m.node_tree.nodes["Principled BSDF"]
    p.inputs["Base Color"].default_value = (*rgb, 1)
    p.inputs["Roughness"].default_value = rough
    p.inputs["Coat Weight"].default_value = coat
    p.inputs["Coat Roughness"].default_value = 0.08
    if sss:
        p.inputs["Subsurface Weight"].default_value = sss
        p.inputs["Subsurface Radius"].default_value = (0.002, 0.002, 0.002)
    return m


def load(path, mat, smooth_angle=None):
    bpy.ops.wm.stl_import(filepath=path)
    o = bpy.context.selected_objects[0]
    o.scale = (0.001, 0.001, 0.001)
    o.data.materials.append(mat)
    bpy.context.view_layer.objects.active = o
    if smooth_angle is None:
        bpy.ops.object.shade_smooth()
    else:
        bpy.ops.object.shade_smooth_by_angle(angle=math.radians(smooth_angle))
    return o


puck_mat = material("Puck", (0.018, 0.019, 0.022), 0.22, coat=0.5)
frame_mat = material("Frame", (0.72, 0.71, 0.67), 0.42, sss=0.05)
base = load(os.path.join(HERE, "puck_Base.stl"), material("Puck back", (0.03, 0.031, 0.034), 0.45), 35)
lid = load(os.path.join(HERE, "puck_Lid.stl"), puck_mat, 35)
frame = load(FRAME, frame_mat)

# lay the pod flat, front up (its axis is z); turn it so the strap loops run front to back of the shot
pod = [base, lid, frame]
if VIEW.startswith("frame"):                     # the frame alone: hide the puck
    for o in (base, lid):
        o.hide_render = True
    VIEW = VIEW[len("frame_"):]
for o in pod:
    o.rotation_euler = (0, 0, math.radians(25 if "pendant" in FRAME else -45))

# white sweep: floor curving up into a back wall
bpy.ops.mesh.primitive_plane_add(size=1)
sweep = bpy.context.object
sweep.scale = (3, 3, 1)
bpy.ops.object.mode_set(mode="EDIT")
bpy.ops.mesh.subdivide(number_cuts=40)
bpy.ops.object.mode_set(mode="OBJECT")
for v in sweep.data.vertices:
    y = v.co.y * 3
    if y > 0.15:
        t = y - 0.15
        v.co.z = (t * t) / 0.6
sweep.location = (0, 0, -0.0001)
bpy.ops.object.shade_smooth()
sweep.data.materials.append(material("Sweep", (0.8, 0.8, 0.8), 0.6))


def area(name, loc, size, power, color=(1, 1, 1)):
    bpy.ops.object.light_add(type="AREA", location=loc)
    lt = bpy.context.object
    lt.name = name
    lt.data.size = size
    lt.data.energy = power
    lt.data.color = color
    d = Vector((0, 0, 0.006)) - lt.location
    lt.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()
    return lt


area("Key", (-0.28, -0.22, 0.42), 0.45, 5.0)
area("Fill", (0.35, -0.15, 0.2), 0.5, 1.6, (0.95, 0.97, 1.0))
area("Rim", (0.05, 0.4, 0.3), 0.3, 3.0)
area("Top", (0, 0, 0.6), 0.6, 1.2)
sc.world = bpy.data.worlds.new("World")
sc.world.use_nodes = True
sc.world.node_tree.nodes["Background"].inputs[0].default_value = (0.8, 0.8, 0.82, 1)
sc.world.node_tree.nodes["Background"].inputs[1].default_value = 0.12

VIEWS = {"hero": (0.17, 0.62, 0.0065, 70), "latch_w": (93.0, 14.0, 0.0065, 70), "latch_p": (163.0, 14.0, 0.0065, 70), "latch_wc": (97.0, 10.0, 0.0065, 150), "latch_pc": (163.0, 10.0, 0.0065, 150), "usb": (315.0, 18.0, 0.007, 70), "top": (0.0, 89.0, 0.006, 70), "side": (0.0, 4.0, 0.0065, 70),
         "back": (180.0, 40.0, 0.0065, 70)}
yaw, pitch, tz, lens = VIEWS[VIEW] if VIEW != "hero" else (25.0, 32.0, 0.0065, 70)
dist = 0.2
cam_data = bpy.data.cameras.new("Cam")
cam_data.lens = lens
cam_data.clip_start = 0.01
cam = bpy.data.objects.new("Cam", cam_data)
sc.collection.objects.link(cam)
sc.camera = cam
a, e = math.radians(yaw - 90), math.radians(pitch)
cam.location = (dist * math.cos(e) * math.cos(a), dist * math.cos(e) * math.sin(a), tz + dist * math.sin(e))
if VIEW == "back":                                  # the wrist side: turn the pod over
    for o in pod:
        o.rotation_euler = (math.radians(180), 0, math.radians(25 if "pendant" in FRAME else -45))
        o.location.z = 0.0145
d = Vector((0, 0, tz)) - cam.location
cam.rotation_euler = d.to_track_quat("-Z", "Y").to_euler()

sc.render.engine = "CYCLES"
sc.cycles.samples = SAMPLES
sc.cycles.use_denoising = True
sc.cycles.denoiser = "OPENIMAGEDENOISE"
if DEVICE == "GPU":
    prefs = bpy.context.preferences.addons["cycles"].preferences
    prefs.compute_device_type = "OPTIX"
    prefs.get_devices()
    for dv in prefs.devices:
        dv.use = dv.type == "OPTIX"
    sc.cycles.device = "GPU"
sc.render.resolution_x, sc.render.resolution_y = 1600, 1200
sc.render.resolution_percentage = int(argv[5]) if len(argv) > 5 else 100
sc.view_settings.view_transform = "AgX"
sc.view_settings.look = "AgX - Medium High Contrast"
sc.render.filepath = OUT
bpy.ops.render.render(write_still=True)
print("wrote", OUT)
