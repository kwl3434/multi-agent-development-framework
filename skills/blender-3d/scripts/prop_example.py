"""Example: build one prop in background Blender and write big.png, small.png, mug.blend and mug.glb.

blender --background --factory-startup --python-exit-code 1 --python prop_example.py -- OUTPUT_FOLDER
"""
import math
from pathlib import Path
import sys

import bpy
from mathutils import Vector

if "--" not in sys.argv or len(sys.argv) != sys.argv.index("--") + 2:
    raise SystemExit(__doc__)
out = Path(sys.argv[-1]).resolve()
out.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_homefile(use_empty=True, use_factory_startup=True)
s = bpy.context.scene


def material(name, color):
    m = bpy.data.materials.new(name)
    m.use_nodes = True
    m.node_tree.nodes["Principled BSDF"].inputs["Base Color"].default_value = (*color, 1)
    return m


# The shape: replace this part. 1 unit is 1 meter, and the origin sits at the bottom center.
red = material("Red", (.8, .05, .06))
bpy.ops.mesh.primitive_cylinder_add(vertices=24, radius=.7, depth=1.4, location=(0, 0, .7))
mug = bpy.context.object
mug.name = "Mug"
mug.data.materials.append(red)
bevel = mug.modifiers.new("Bevel", "BEVEL")
bevel.width, bevel.segments = .06, 2
bpy.ops.mesh.primitive_torus_add(major_radius=.38, minor_radius=.1, location=(.8, 0, .7), rotation=(math.pi / 2, 0, 0))
handle = bpy.context.object
handle.name = "Handle"
handle.data.materials.append(red)
center, view = Vector((.2, 0, .7)), 2.8
root = bpy.data.objects.new("MugRoot", None)  # an empty at the bottom center, so the prop stands on the floor
s.collection.objects.link(root)
bpy.context.view_layer.update()
for o in (mug, handle):
    o.parent = root

# An orthographic camera keeps every prop at the same scale.
cam = bpy.data.objects.new("Camera", bpy.data.cameras.new("Camera"))
s.collection.objects.link(cam)
cam.data.type, cam.data.ortho_scale, cam.location = "ORTHO", view, (4, -6, 5)
cam.rotation_euler = (center - cam.location).to_track_quat("-Z", "Y").to_euler()
s.camera = cam
sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
sun.data.energy, sun.rotation_euler = 4, (.6, .2, .3)
s.collection.objects.link(sun)

s.render.engine = "BLENDER_EEVEE"
s.render.film_transparent = True
s.view_settings.view_transform = "Standard"
s.render.image_settings.file_format, s.render.image_settings.color_mode = "PNG", "RGBA"
s.render.resolution_percentage = 100
for name, size, smooth in (("big", 512, 1.5), ("small", 48, 0)):
    s.render.resolution_x = s.render.resolution_y = size
    s.render.filter_size = smooth
    s.render.filepath = str(out / (name + ".png"))
    bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(out / "mug.blend"))
bpy.ops.export_scene.gltf(filepath=str(out / "mug.glb"), export_format="GLB", export_apply=True)
print("OK", out)
