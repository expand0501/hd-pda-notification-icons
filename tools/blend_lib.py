"""Blender side helpers: import a game model with its textures. Used by render_items.py, run inside Blender."""
import bpy,os,math
from mathutils import Vector,Matrix,Euler
HERE=os.path.dirname(os.path.abspath(__file__)); ROOT=os.path.abspath(os.path.join(HERE,'../../..')).replace('\\','/')
GD=ROOT+'/external/unpacked/anomaly/'; WORK=ROOT+'/reports/pda-hd/render/'; TEX=WORK+'tex/'; os.makedirs(TEX,exist_ok=True)
def reset():
    bpy.ops.wm.read_homefile(use_empty=True)
    p=bpy.context.preferences.addons['io_scene_xray'].preferences; p.textures_folder=GD+'textures'
    s=bpy.context.scene; s.render.engine='CYCLES'; s.cycles.samples=192; s.cycles.use_denoising=False   # the CPU denoiser crashed on 2026-12-13
    c=bpy.context.preferences.addons['cycles'].preferences
    for t in('OPTIX','CUDA'):
        try:
            c.compute_device_type=t; c.get_devices(); [setattr(d,'use',d.type==t) for d in c.devices]; s.cycles.device='GPU'; break
        except Exception as e: print(t,e)
    s.view_settings.view_transform='Standard'
    return s
def load(path):
    """Import one .ogf, return an empty that parents its meshes, centred, longest side = 1."""
    before=set(bpy.data.objects); d,f=os.path.split(GD+'meshes/'+path+'.ogf')
    bpy.ops.xray_import.ogf(directory=d+os.sep,files=[{'name':f}],import_motions=False)
    new=[o for o in bpy.data.objects if o not in before]; ms=[o for o in new if o.type=='MESH']
    return new,ms
def fix_material(m,rough=.75):
    """X-Ray bump: gloss in R, normal X Y Z in A B G."""
    if m.get('hd'): return
    m['hd']=1; nt=m.node_tree; N=nt.nodes; L=nt.links
    b=next(n for n in N if n.type=='BSDF_PRINCIPLED'); t=next((n for n in N if n.type=='TEX_IMAGE'),None)
    b.inputs['Roughness'].default_value=rough; b.inputs['Specular IOR Level'].default_value=.3
    if not t or not t.image: print('NO TEXTURE',m.name); return
    for l in list(b.inputs['Alpha'].links): L.remove(l)
    b.inputs['Alpha'].default_value=1
    f=bpy.path.abspath(t.image.filepath); bf=f[:-4]+'_bump.dds'
    if not os.path.exists(f): print('MISSING',f)
    if os.path.exists(bf):
        i=N.new('ShaderNodeTexImage'); i.image=bpy.data.images.load(bf,check_existing=True); i.image.colorspace_settings.name='Non-Color'; i.image.alpha_mode='CHANNEL_PACKED'
        
        if t.inputs['Vector'].links: L.new(t.inputs['Vector'].links[0].from_socket,i.inputs['Vector'])
        s=N.new('ShaderNodeSeparateColor'); c=N.new('ShaderNodeCombineColor'); v=N.new('ShaderNodeNormalMap'); inv=N.new('ShaderNodeMath'); inv.operation='SUBTRACT'; inv.inputs[0].default_value=1
        L.new(i.outputs['Color'],s.inputs[0]); L.new(i.outputs['Alpha'],c.inputs[0]); L.new(s.outputs[2],inv.inputs[1]); L.new(inv.outputs[0],c.inputs[1]); L.new(s.outputs[1],c.inputs[2])
        L.new(c.outputs[0],v.inputs['Color']); v.inputs['Strength'].default_value=.8; L.new(v.outputs[0],b.inputs['Normal'])
        r=N.new('ShaderNodeMapRange'); r.inputs['To Min'].default_value=.85; r.inputs['To Max'].default_value=.3; L.new(s.outputs[0],r.inputs['Value']); L.new(r.outputs[0],b.inputs['Roughness'])
def item(path,loc=(0,0,0),rot=(0,0,0),size=None,hide=(),mirror=False):
    """Place a model: rot in degrees about its centre, bottom on loc.z; size = length of the longest side (None = game size);
    mirror = for models whose lettering is mapped back to front."""
    new,ms=load(path); bpy.context.view_layer.update()
    keep=[]
    for i,o in enumerate(ms):
        me=o.data; me.transform(o.matrix_world); o.parent=None; o.modifiers.clear(); o.matrix_world=Matrix()
        if i in hide: bpy.data.objects.remove(o); continue
        keep.append(o)
        for s in o.material_slots: fix_material(s.material)
    for o in new:
        if o not in ms: bpy.data.objects.remove(o)
    def bb():
        P=[v.co for o in keep for v in o.data.vertices]; return Vector(map(min,zip(*P))),Vector(map(max,zip(*P)))
    a,b=bb(); c=(a+b)/2; k=size/max(b-a) if size else 1
    R=Euler([math.radians(x) for x in rot],'XYZ').to_matrix().to_4x4()
    for o in keep: o.data.transform(R@Matrix.Scale(k,4)@Matrix.Diagonal((-1 if mirror else 1,1,1,1))@Matrix.Translation(-c))
    if mirror:
        for o in keep: o.data.flip_normals()
    a,b=bb(); T=Matrix.Translation(Vector(loc)-Vector((0,0,a.z)))
    for o in keep: o.data.transform(T)
    return keep
def light(kind,loc,energy,size=1,color=(1,1,1),target=(0,0,0)):
    d=bpy.data.lights.new('l',kind); d.energy=energy; d.color=color
    if kind=='AREA': d.size=size
    o=bpy.data.objects.new('l',d); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
def camera(loc,target,lens=50,ortho=None):
    d=bpy.data.cameras.new('c'); d.lens=lens; d.clip_start=.01
    if ortho: d.type='ORTHO'; d.ortho_scale=ortho
    o=bpy.data.objects.new('c',d); bpy.context.collection.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); bpy.context.scene.camera=o; return o
def world(c,s=1):
    w=bpy.data.worlds.new('w'); bpy.context.scene.world=w; w.use_nodes=True; n=w.node_tree.nodes.get('Background') or w.node_tree.nodes.new('ShaderNodeBackground')
    n.inputs[0].default_value=(*c,1); n.inputs[1].default_value=s
def render(f,w,h):
    s=bpy.context.scene; s.render.resolution_x=w; s.render.resolution_y=h; s.render.resolution_percentage=100; s.render.image_settings.file_format='PNG'; s.render.filepath=f; bpy.ops.render.render(write_still=True)
def surface(tex,tile=2.,wall=False,dark=1.,y=0):
    """Textured ground plane (or a wall at y) from a game texture."""
    bpy.ops.mesh.primitive_plane_add(size=24); o=bpy.context.object
    if wall: o.rotation_euler=(math.radians(90),0,0); o.location=(0,y,0)
    m=bpy.data.materials.new('s'); m.use_nodes=True; N=m.node_tree.nodes; L=m.node_tree.links; b=next(n for n in N if n.type=='BSDF_PRINCIPLED')
    t=N.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(GD+'textures/'+tex+'.dds',check_existing=True); c=N.new('ShaderNodeTexCoord'); k=N.new('ShaderNodeMapping')
    r=t.image.size[0]/max(1,t.image.size[1]); k.inputs['Scale'].default_value=(24/tile,24/tile*r,1); k.inputs['Location'].default_value=(.31,.17,0)
    h=N.new('ShaderNodeHueSaturation'); h.inputs['Value'].default_value=dark
    L.new(c.outputs['UV'],k.inputs[0]); L.new(k.outputs[0],t.inputs[0]); L.new(t.outputs[0],h.inputs['Color']); L.new(h.outputs[0],b.inputs['Base Color'])
    b.inputs['Roughness'].default_value=.8; b.inputs['Specular IOR Level'].default_value=.2; o.data.materials.append(m); fix_material(m); return o
HEADS=[]
def figure(model,poses,omf='stalker_scripts_animation',rot=0,base='actors'):
    """Character in game animation poses: poses = [(motion, frame 0..1, loc)]; returns the frozen meshes per pose."""
    new,ms=load(base+'/'+model); arm=next(o for o in new if o.type=='ARMATURE'); bpy.context.view_layer.objects.active=arm; arm.select_set(True)
    bpy.ops.xray_import.omf(directory=GD+'meshes/'+base+os.sep,files=[{'name':omf+'.omf'}],import_motions=True,import_bone_parts=True)
    for o in ms:
        for s in o.material_slots: fix_material(s.material)
    out=[]; arm.animation_data_create(); sc=bpy.context.scene
    for mo,fr,loc in poses:
        a=bpy.data.actions.get(mo)
        if not a: print('NO MOTION',mo); continue
        for b in arm.pose.bones: b.matrix_basis=Matrix()
        arm.animation_data.action=a; arm.animation_data.action_slot=a.slots[0]; f=a.frame_range; sc.frame_set(int(f[0]+(f[1]-f[0])*fr)); dg=bpy.context.evaluated_depsgraph_get(); r=[]
        for o in ms:
            e=o.evaluated_get(dg); me=bpy.data.meshes.new_from_object(e,depsgraph=dg); me.transform(Matrix.Translation(loc)@Matrix.Rotation(math.radians(rot),4,'Z')@e.matrix_world)
            n=bpy.data.objects.new('fig',me); sc.collection.objects.link(n); r.append(n)
        P=[v.co for n in r for v in n.data.vertices]; c=Vector((sum(p.x for p in P)/len(P)-loc[0],sum(p.y for p in P)/len(P)-loc[1],0))
        for n in r: n.data.transform(Matrix.Translation(-c))   # some motions move away from the origin
        h=arm.pose.bones.get('bip01_head'); HEADS.append(Matrix.Translation(Vector(loc)-c)@Matrix.Rotation(math.radians(rot),4,'Z')@(arm.matrix_world@h.matrix).translation if h else None)   # neck joint
        out.append(r)
    for o in new: bpy.data.objects.remove(o)
    return out
