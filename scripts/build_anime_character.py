import bpy, math, os
from mathutils import Vector
# Clean scene
bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
for d in bpy.data.materials: bpy.data.materials.remove(d)
def mat(name, color, rough=0.65, metallic=0):
    m=bpy.data.materials.new(name); m.diffuse_color=(*color,1); m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF'); p.inputs['Base Color'].default_value=(*color,1); p.inputs['Roughness'].default_value=rough; p.inputs['Metallic'].default_value=metallic
    return m
skin=mat('Skin • warm porcelain',(0.78,0.57,0.46),.72)
skin_hi=mat('Skin highlights',(0.9,0.69,0.57),.68)
hair=mat('Hair • deep espresso',(0.055,0.043,0.055),.42)
hair_hi=mat('Hair strand sheen',(0.14,0.105,0.12),.38)
eye_white=mat('Eye ivory',(0.88,0.86,0.8),.35)
iris=mat('Muted grey hazel iris',(0.24,0.27,0.28),.28)
pupil=mat('Pupil',(0.018,0.02,0.025),.2)
cloth=mat('Jacket • charcoal',(0.095,0.11,0.14),.82)
shirt=mat('Shirt • warm ivory',(0.78,0.76,0.69),.85)
tie=mat('Tie • muted slate',(0.18,0.22,0.27),.62)
seam=mat('Cloth seam',(0.24,0.26,0.29),.8)
def uv(name, loc, scale, material, seg=48, rings=32):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=seg, ring_count=rings, location=loc)
    o=bpy.context.object; o.name=name; o.scale=scale; bpy.ops.object.shade_smooth()
    if material:o.data.materials.append(material)
    return o
def bevel_cube(name, loc, scale, material, bevel=.08):
    bpy.ops.mesh.primitive_cube_add(size=1, location=loc); o=bpy.context.object; o.name=name; o.dimensions=scale
    bpy.ops.object.transform_apply(location=False, rotation=False, scale=True)
    o.data.materials.append(material); mod=o.modifiers.new('Soft tailored edges','BEVEL'); mod.width=bevel; mod.segments=3
    o.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL'); return o
def curve(name, pts, radius, material, resolution=12):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='3D'; c.resolution_u=16; c.bevel_depth=radius; c.bevel_resolution=resolution
    s=c.splines.new('BEZIER'); s.bezier_points.add(len(pts)-1)
    for b,co in zip(s.bezier_points,pts):
        b.co=co; b.handle_left_type='AUTO'; b.handle_right_type='AUTO'
    o=bpy.data.objects.new(name,c); bpy.context.collection.objects.link(o); o.data.materials.append(material); return o
def tapered_lock(name, points, widths, material):
    # ribbon-like tapered hair lock, front-facing toward -Y
    verts=[]; faces=[]
    for (x,y,z),w in zip(points,widths):
        verts.extend([(x-w/2,y,z),(x+w/2,y,z)])
    for i in range(len(points)-1):
        a=2*i; faces.append((a,a+1,a+3,a+2))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.materials.append(material)
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    sol=ob.modifiers.new('Hair volume','SOLIDIFY'); sol.thickness=.055
    bev=ob.modifiers.new('Rounded edges','BEVEL'); bev.width=.025; bev.segments=2
    ob.modifiers.new('Smooth normals','WEIGHTED_NORMAL'); return ob
# torso and neck
uv('Upper torso / jacket',(0,0,1.05),(1.05,.48,.88),cloth)
uv('Neck',(0,-.02,2.05),(.29,.29,.52),skin)
# shirt front bib
uv('Shirt front',(0,-.405,1.52),(.48,.105,.67),shirt)
# jacket lapels, two angular tailored pieces
def poly_piece(name, verts, material, thickness=.075):
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],[tuple(range(len(verts)))]); me.materials.append(material)
    ob=bpy.data.objects.new(name,me); bpy.context.collection.objects.link(ob)
    so=ob.modifiers.new('Fabric thickness','SOLIDIFY'); so.thickness=thickness
    be=ob.modifiers.new('Soft edges','BEVEL'); be.width=.025; be.segments=2
    return ob
poly_piece('Left jacket lapel',[(-.65,-.57,1.95),(-.18,-.58,1.77),(-.40,-.62,1.12),(-.78,-.54,1.54)],cloth)
poly_piece('Right jacket lapel',[(.65,-.57,1.95),(.18,-.58,1.77),(.42,-.62,1.10),(.80,-.54,1.5)],cloth)
# collar points
poly_piece('Left shirt collar',[(-.34,-.56,2.02),(0,-.62,1.86),(-.30,-.65,1.52),(-.52,-.57,1.82)],shirt,.045)
poly_piece('Right shirt collar',[(.34,-.56,2.02),(0,-.62,1.86),(.30,-.65,1.52),(.52,-.57,1.82)],shirt,.045)
# tie knot and tapered tie
uv('Tie knot',(0,-.68,1.83),(.10,.06,.11),tie,32,20)
poly_piece('Tie blade',[(-.12,-.68,1.72),(.12,-.68,1.72),(.21,-.68,.86),(0,-.70,.68),(-.21,-.68,.86)],tie,.055)
# head main form and jaw
uv('Head',(0,-.08,3.22),(.76,.66,1.02),skin,64,48)
# jaw subtle chin overlay
uv('Chin',(0,-.37,2.68),(.43,.36,.30),skin,48,32)
# ears
for x in [-.75,.75]:
    uv('Ear',(x,-.12,3.18),(.17,.18,.28),skin,32,24)
    uv('Ear inner',(x,-.277,3.18),(.075,.035,.15),skin_hi,24,16)
# hair cap large dome
uv('Hair crown',(0,.0,3.98),(.88,.67,.58),hair,64,40)
# back hair mass
uv('Back hair',(0,.27,3.38),(.82,.52,.86),hair,48,32)
# side locks
for side in [-1,1]:
    for i in range(3):
        x=side*(.68+i*.055)
        z=3.58-i*.27
        tapered_lock(('L' if side<0 else 'R')+f' side lock {i}',
          [(side*.54,-.51,z+.42),(x,-.58,z+.10),(side*(.84+i*.035),-.43,z-.30)],
          [.24,.19,.012],hair if i!=1 else hair_hi)
# layered bangs across forehead: sweeping uneven fringe
bangs=[
 [(-.68,-.57,4.08),(-.53,-.69,3.83),(-.50,-.70,3.36)],
 [(-.48,-.63,4.22),(-.31,-.73,3.91),(-.18,-.75,3.40)],
 [(-.18,-.68,4.31),(.02,-.76,3.97),(.10,-.76,3.49)],
 [(.12,-.66,4.27),(.34,-.74,3.94),(.42,-.70,3.48)],
 [(.40,-.58,4.16),(.59,-.67,3.82),(.65,-.60,3.48)]
]
for i,p in enumerate(bangs):
    tapered_lock(f'Front fringe {i+1}',p,[.32,.27,.012],hair if i%2==0 else hair_hi)
# upward crown cowlick
tapered_lock('Distinctive crown flick',[(-.10,-.12,4.45),(-.02,-.14,4.78),(.28,-.12,5.02)],[.20,.11,.006],hair)
# eyebrows, eyes: set on front plane (-Y)
for side in [-1,1]:
    x=side*.32
    # eye socket/lid
    uv('Eye shape',(x,-.682,3.39),(.235,.055,.082),eye_white,40,24)
    uv('Iris',(x+side*.015,-.738,3.385),(.070,.035,.070),iris,32,24)
    uv('Pupil',(x+side*.015,-.769,3.385),(.032,.018,.043),pupil,24,16)
    uv('Eye catchlight',(x-.02,-.786,3.405),(.018,.012,.02),eye_white,16,12)
    curve('Upper eyelid',[(x-.24,-.72,3.40),(x-.08,-.75,3.46),(x+.10,-.75,3.45),(x+.23,-.70,3.39)],.025,hair)
    curve('Lower eyelid',[(x-.18,-.70,3.34),(x,-.73,3.32),(x+.18,-.70,3.34)],.009,skin_hi)
    # brows
    curve('Expressive eyebrow',[(x-.22,-.68,3.66),(x,-.72,3.72),(x+.20,-.68,3.68)],.027,hair)
# nose bridge and tip subtle
curve('Nose bridge',[(.02,-.70,3.22),(.04,-.735,3.03),(.0,-.74,2.98)],.018,skin_hi)
uv('Nose tip',(0,-.73,2.97),(.055,.045,.035),skin,24,16)
# mouth neutral small curved line
curve('Quiet neutral mouth',[(-.12,-.70,2.80),(0,-.735,2.77),(.12,-.70,2.80)],.012,hair)
# neck shadows and clothing seam detail
curve('Jacket shoulder seam',[(-.82,-.38,1.75),(-.58,-.52,1.94),(-.32,-.53,2.0)],.012,seam)
curve('Jacket shoulder seam',[(.82,-.38,1.75),(.58,-.52,1.94),(.32,-.53,2.0)],.012,seam)
# studio floor and backdrop
back=mat('Backdrop • midnight blue',(0.035,.055,.085),.9)
bevel_cube('Display plinth',(0,.05,.08),(1.65,1.1,.16),back,.08)
# camera
def aim(obj, target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(4.2,-8.8,3.55)); cam=bpy.context.object; cam.name='CAM_Character_Hero'; aim(cam,(0,-.05,2.65)); cam.data.type='ORTHO'; cam.data.ortho_scale=5.55; bpy.context.scene.camera=cam
def area(name, loc, power, color, size, target):
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.name=name; l.data.energy=power; l.data.color=color; l.data.shape='DISK'; l.data.size=size; aim(l,target)
area('LGT_Key_Softbox',(-4,-5,7),650,(1.0,.78,.66),5,(0,0,2.8))
area('LGT_Fill',(4,-4,3.8),420,(.62,.76,1.0),4,(0,0,2.7))
area('LGT_Rim',(1.5,3.2,5.8),850,(.55,.7,1.0),3,(0,0,3.0))
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.eevee.taa_render_samples=48
scene.render.resolution_x=1228; scene.render.resolution_y=1536; scene.render.resolution_percentage=75
scene.render.image_settings.file_format='PNG'; scene.render.film_transparent=False
scene.world.color=(.025,.025,.025)
scene.view_settings.view_transform='Standard'
scene.render.filepath=os.path.abspath('character_preview.png')
# organize collections by object type
for o in list(scene.objects):
    if o.type=='CAMERA': coll='COL_Camera'
    elif o.type=='LIGHT': coll='COL_Lighting'
    elif 'hair' in o.name.lower() or 'fringe' in o.name.lower() or 'flick' in o.name.lower(): coll='COL_Hair'
    elif any(k in o.name.lower() for k in ['eye','eyelid','eyebrow','nose','mouth','ear','head','chin']): coll='COL_Face'
    elif any(k in o.name.lower() for k in ['jacket','shirt','tie','collar','torso','neck','seam']): coll='COL_Clothing'
    else: coll='COL_Stage'
    c=bpy.data.collections.get(coll) or bpy.data.collections.new(coll)
    if c.name not in [cc.name for cc in scene.collection.children]: scene.collection.children.link(c)
    if c.name not in [cc.name for cc in o.users_collection]: c.objects.link(o)
    for old in list(o.users_collection):
        if old!=c: old.objects.unlink(o)
# select root/head for easy inspection
bpy.ops.object.select_all(action='DESELECT')
bpy.ops.wm.save_as_mainfile(filepath=os.path.abspath('anime_character.blend'))
bpy.ops.render.render(write_still=True)\n# Save a clean reference-front camera and QA inventory.\nwith open('character_qa.txt','w') as f:\n    meshes=[o for o in scene.objects if o.type=='MESH']\n    f.write(f'objects={len(scene.objects)}\\nmesh_objects={len(meshes)}\\ntriangles={sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)}\\n')\n    f.write('Visual review required against original drawing; do not treat as exact likeness without overlay validation.\\n')
print('MODEL_CREATED=anime_character.blend')
print('PREVIEW_CREATED=character_preview.png')
