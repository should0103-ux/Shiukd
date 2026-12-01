import bpy, sys, math, argparse
from mathutils import Vector

def args_after_doubledash():
    argv = sys.argv
    return argv[argv.index("--") + 1:] if "--" in argv else []

p = argparse.ArgumentParser()
p.add_argument("--input", required=True)
p.add_argument("--output", required=True)
p.add_argument("--animation", default="walk")
a = p.parse_args(args_after_doubledash())

bpy.ops.object.select_all(action="SELECT")
bpy.ops.object.delete(use_global=False)
bpy.ops.wm.obj_import(filepath=a.input)
meshes = [o for o in bpy.context.scene.objects if o.type == "MESH"]
if not meshes:
    raise RuntimeError("OBJ import produced no mesh objects.")

# Join mesh parts into one clean object.
bpy.ops.object.select_all(action="DESELECT")
for obj in meshes: obj.select_set(True)
bpy.context.view_layer.objects.active = meshes[0]
if len(meshes) > 1: bpy.ops.object.join()
mesh = bpy.context.view_layer.objects.active
mesh.name = "Generated_ImageTo3D_Mesh"
bpy.ops.object.transform_apply(location=False, rotation=True, scale=True)

# Center and normalize the generated object.
corners = [mesh.matrix_world @ Vector(c) for c in mesh.bound_box]
mins = Vector((min(v.x for v in corners), min(v.y for v in corners), min(v.z for v in corners)))
maxs = Vector((max(v.x for v in corners), max(v.y for v in corners), max(v.z for v in corners)))
center = (mins + maxs) * 0.5
mesh.location -= center
largest = max(maxs.x-mins.x, maxs.y-mins.y, maxs.z-mins.z, 1e-5)
mesh.scale *= 2.0 / largest
bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)

# A single root control bone provides a portable, editable basic rig.
arm_data = bpy.data.armatures.new("GeneratedRootRig")
arm = bpy.data.objects.new("GeneratedRootRig", arm_data)
bpy.context.collection.objects.link(arm)
bpy.context.view_layer.objects.active = arm
arm.select_set(True)
bpy.ops.object.mode_set(mode="EDIT")
bone = arm_data.edit_bones.new("root")
bone.head = (0, 0, -1)
bone.tail = (0, 0, 0)
bpy.ops.object.mode_set(mode="OBJECT")
arm.show_in_front = True
mesh.parent = arm
mesh.matrix_parent_inverse = arm.matrix_world.inverted()

scene = bpy.context.scene
scene.frame_start = 1
scene.frame_end = 48
scene.render.fps = 24
if a.animation != "none":
    arm.animation_data_create()
    action = bpy.data.actions.new("Generated_" + a.animation.title() + "_Loop")
    arm.animation_data.action = action
    if a.animation == "walk":
        keys = [(1,0.0),(13,0.035),(25,0.0),(37,0.035),(49,0.0)]
        for f,z in keys:
            arm.location.z = z
            arm.rotation_euler[1] = math.radians(2 if f in (13,37) else -2 if f in (1,25,49) else 0)
            arm.keyframe_insert(data_path="location", frame=f, group="Root")
            arm.keyframe_insert(data_path="rotation_euler", frame=f, group="Root")
    elif a.animation == "idle":
        for f,z in [(1,0),(25,0.025),(49,0)]:
            arm.location.z=z
            arm.keyframe_insert(data_path="location", frame=f, group="Root")
    elif a.animation == "turntable":
        arm.rotation_euler[2]=0
        arm.keyframe_insert(data_path="rotation_euler", frame=1, group="Root")
        arm.rotation_euler[2]=math.tau
        arm.keyframe_insert(data_path="rotation_euler", frame=49, group="Root")
    for fc in action.fcurves:
        for key in fc.keyframe_points:
            key.interpolation = "BEZIER"
        fc.modifiers.new("CYCLES")

# Portable GLB with mesh, root armature, and animation.
bpy.ops.object.select_all(action="DESELECT")
mesh.select_set(True); arm.select_set(True)
bpy.context.view_layer.objects.active = arm
bpy.ops.export_scene.gltf(
    filepath=a.output, export_format="GLB",
    use_selection=True, export_animations=(a.animation != "none"),
    export_apply=True
)
print("EXPORTED_GLB", a.output)
