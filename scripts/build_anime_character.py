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
    # Smooth tapered tubular lock; individual strands stay rounded rather than flat polygon ribbons.
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=24; cu.bevel_resolution=5
    cu.bevel_depth=max(widths)*.48
    sp=cu.splines.new('BEZIER'); sp.bezier_points.add(len(points)-1)
    mx=max(widths)
    for bp,co,w in zip(sp.bezier_points,points,widths):
        bp.co=co; bp.radius=max(.015,w/mx); bp.handle_left_type='AUTO'; bp.handle_right_type='AUTO'
    ob=bpy.data.objects.new(name,cu); bpy.context.collection.objects.link(ob); ob.data.materials.append(material)
    return ob
# torso and neck
uv('Upper torso / jacket',(0,.02,1.12),(1.02,.39,.70),cloth)
# Rounded tailored shoulder/sleeve volumes instead of a single featureless torso mass.
for side in [-1,1]:
    sleeve=uv(('Left' if side<0 else 'Right')+' jacket shoulder',(side*.78,-.015,1.42),(.43,.40,.48),cloth,48,32)
    sleeve.rotation_euler[1]=side*.18
    # Subtle cuff seam near the lower outer sleeve.
    curve(('Left' if side<0 else 'Right')+' sleeve cuff',[(side*.91,-.32,1.16),(side*.98,-.35,1.22),(side*1.02,-.28,1.30)],.012,seam)
uv('Neck',(0,-.02,2.03),(.24,.23,.46),skin)
# shirt front bib
uv('Shirt front',(0,-.365,1.52),(.39,.08,.58),shirt)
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
poly_piece('Left shirt collar',[(-.23,-.46,1.98),(0,-.51,1.85),(-.21,-.53,1.57),(-.36,-.48,1.80)],shirt,.035)
poly_piece('Right shirt collar',[(.23,-.46,1.98),(0,-.51,1.85),(.21,-.53,1.57),(.36,-.48,1.80)],shirt,.035)
# tie knot and tapered tie
uv('Tie knot',(0,-.56,1.84),(.075,.045,.085),tie,32,20)
poly_piece('Tie blade',[(-.07,-.57,1.72),(.07,-.57,1.72),(.13,-.57,.88),(0,-.59,.72),(-.13,-.57,.88)],tie,.035)
# Sculpted tapered face: wide upper cheeks, narrow lower jaw, pointed chin.
rings=[(2.48,.07,.13),(2.58,.19,.22),(2.73,.32,.31),(2.92,.45,.39),(3.18,.56,.46),(3.48,.64,.49),(3.76,.64,.47),(3.98,.52,.40),(4.14,.27,.24),(4.19,.06,.08)]
verts=[]; faces=[]; N=64
for z,rx,ry in rings:
    for j in range(N):
        a=2*math.pi*j/N
        verts.append((rx*math.cos(a),-.02+ry*math.sin(a),z))
for i in range(len(rings)-1):
    for j in range(N):
        a=i*N+j; b=i*N+(j+1)%N
        faces.append((a,b,b+N,a+N))
faces.extend([tuple(range(N-1,-1,-1)),tuple((len(rings)-1)*N+j for j in range(N))])
me=bpy.data.meshes.new('Sculpted tapered head'); me.from_pydata(verts,[],faces); me.materials.append(skin); me.update()
head=bpy.data.objects.new('Head | sculpted tapered jaw',me); bpy.context.collection.objects.link(head)
sub=head.modifiers.new('Smooth sculpt surface','SUBSURF'); sub.levels=2
for p in me.polygons:p.use_smooth=True
# ears
for x in [-.75,.75]:
    uv('Ear',(x,-.10,3.22),(.12,.13,.21),skin,32,24)
    uv('Ear inner',(x,-.215,3.22),(.045,.02,.11),skin_hi,24,16)
# hair cap large dome
uv('Hair crown',(0,.02,4.00),(.78,.57,.48),hair,64,40)
# back hair mass
uv('Back hair',(0,.25,3.42),(.74,.43,.70),hair,48,32)
# side locks
for side in [-1,1]:
    for i in range(3):
        x=side*(.68+i*.055)
        z=3.58-i*.27
        tapered_lock(('L' if side<0 else 'R')+f' side lock {i}',
          [(side*.54,-.51,z+.42),(x,-.58,z+.10),(side*(.84+i*.035),-.43,z-.30)],
          [.15,.105,.006],hair if i!=1 else hair_hi)
# layered bangs across forehead: sweeping uneven fringe
bangs=[
 [(-.68,-.57,4.08),(-.53,-.69,3.83),(-.50,-.70,3.36)],
 [(-.48,-.63,4.22),(-.31,-.73,3.91),(-.18,-.75,3.40)],
 [(-.18,-.68,4.31),(.02,-.76,3.97),(.10,-.76,3.49)],
 [(.12,-.66,4.27),(.34,-.74,3.94),(.42,-.70,3.48)],
 [(.40,-.58,4.16),(.59,-.67,3.82),(.65,-.60,3.48)]
]
for i,p in enumerate(bangs):
    tapered_lock(f'Front fringe {i+1}',p,[.19,.135,.006],hair if i%2==0 else hair_hi)
# Fine sculpt-like strand accents across the fringe for layered anime hair.
for i, p in enumerate([
    [(-.58,-.705,3.91),(-.52,-.735,3.70),(-.50,-.72,3.48)],
    [(-.32,-.748,3.98),(-.24,-.77,3.73),(-.16,-.77,3.52)],
    [(-.04,-.775,4.00),(.04,-.785,3.76),(.10,-.77,3.57)],
    [(.25,-.75,3.96),(.34,-.77,3.72),(.42,-.735,3.54)],
    [(.51,-.69,3.88),(.59,-.71,3.67),(.63,-.66,3.52)]
]):
    tapered_lock(f'Fringe fine strand {i+1}',p,[.028,.018,.002],hair_hi)
# Small tailored jacket buttons add scale and a readable clothing finish.
button_mat=mat('Antique graphite button',(.22,.24,.27),.28,.35)
for z in [1.43,1.20]:
    uv('Jacket button',(0,-.49,z),(.045,.025,.045),button_mat,24,16)
# Secondary narrow locks create a more layered silhouette around the crown and temples.
for i, side in enumerate([-1,1]):
    tapered_lock(('Left' if side<0 else 'Right')+f' crown layer {i+1}',
      [(side*.28,-.34,4.32),(side*.48,-.49,4.12),(side*.70,-.45,3.82)],
      [.115,.075,.004],hair_hi if i==0 else hair)
# upward crown cowlick
tapered_lock('Distinctive crown flick',[(-.10,-.12,4.45),(-.02,-.14,4.78),(.28,-.12,5.02)],[.20,.11,.006],hair)
# eyebrows, eyes: set on front plane (-Y)
for side in [-1,1]:
    x=side*.32
    # eye socket/lid
    uv('Eye shape',(x,-.555,3.39),(.19,.035,.052),eye_white,40,24)
    uv('Iris',(x+side*.015,-.598,3.385),(.060,.026,.062),iris,32,24)
    uv('Pupil',(x+side*.015,-.622,3.385),(.029,.014,.038),pupil,24,16)
    uv('Eye catchlight',(x-.02,-.638,3.405),(.012,.008,.014),eye_white,16,12)
    curve('Upper eyelid',[(x-.21,-.59,3.40),(x-.08,-.615,3.445),(x+.08,-.615,3.44),(x+.20,-.59,3.39)],.025,hair)
    curve('Lower eyelid',[(x-.16,-.58,3.34),(x,-.60,3.32),(x+.16,-.58,3.34)],.009,skin_hi)
    # brows
    curve('Expressive eyebrow',[(x-.19,-.54,3.66),(x,-.57,3.70),(x+.18,-.54,3.67)],.027,hair)
# nose bridge and tip subtle
curve('Nose bridge',[(.015,-.535,3.22),(.035,-.57,3.03),(.0,-.57,2.98)],.018,skin_hi)
uv('Nose tip',(0,-.575,2.97),(.045,.035,.028),skin,24,16)
# mouth neutral small curved line
curve('Quiet neutral mouth',[(-.10,-.535,2.80),(0,-.555,2.77),(.10,-.535,2.80)],.012,hair)
# neck shadows and clothing seam detail
curve('Jacket shoulder seam',[(-.82,-.38,1.75),(-.58,-.52,1.94),(-.32,-.53,2.0)],.012,seam)
curve('Jacket shoulder seam',[(.82,-.38,1.75),(.58,-.52,1.94),(.32,-.53,2.0)],.012,seam)
# studio floor and backdrop
back=mat('Backdrop • midnight blue',(0.035,.055,.085),.9)
bevel_cube('Display plinth',(0,.05,.08),(1.65,1.1,.16),back,.08)
# camera
def aim(obj, target): obj.rotation_euler=(Vector(target)-obj.location).to_track_quat('-Z','Y').to_euler()
bpy.ops.object.camera_add(location=(0,-10,2.72)); cam=bpy.context.object; cam.name='CAM_Front_Reference'; aim(cam,(0,-.02,2.72)); cam.data.type='ORTHO'; cam.data.ortho_scale=5.12; bpy.context.scene.camera=cam
def area(name, loc, power, color, size, target):
    bpy.ops.object.light_add(type='AREA',location=loc); l=bpy.context.object; l.name=name; l.data.energy=power; l.data.color=color; l.data.shape='DISK'; l.data.size=size; aim(l,target)
area('LGT_Key_Softbox',(-4,-5,7),650,(1.0,.78,.66),5,(0,0,2.8))
area('LGT_Fill',(4,-4,3.8),420,(.62,.76,1.0),4,(0,0,2.7))
area('LGT_Rim',(1.5,3.2,5.8),850,(.55,.7,1.0),3,(0,0,3.0))
scene=bpy.context.scene
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=48
scene.cycles.use_denoising=True
scene.render.resolution_x=1228; scene.render.resolution_y=1536; scene.render.resolution_percentage=100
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
bpy.ops.render.render(write_still=True)
# QA inventory
with open('character_qa.txt','w') as f:
    meshes=[o for o in scene.objects if o.type=='MESH']
    f.write('objects=%d\\nmesh_objects=%d\\ntriangles=%d\\n' % (len(scene.objects),len(meshes),sum(len(p.vertices)-2 for o in meshes for p in o.data.polygons)))
    f.write('Front camera render produced; compare manually against source sketch before claiming exact match.\\n')
print('MODEL_CREATED=anime_character.blend')
print('PREVIEW_CREATED=character_preview.png')
