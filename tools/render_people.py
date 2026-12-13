"""Cut-out renders (transparent background) of the game's characters, helicopter and other models; compose.py adds the backgrounds.
blender.exe --background --python render_people.py -- <picture> [<picture>...]; writes <work>/render/cut/<picture>.png."""
import sys,os; sys.path.insert(0,os.path.dirname(os.path.abspath(__file__)))
from blend_lib import *
import blend_lib
N='stalker_neutral/stalker_neutral_'; B='stalker_bandit/stalker_bandit_'; V='dynamics/vehicles/mi24/'
BEARD,YAR,BONES,SULTAN,CARDAN,GARIK,HERO=N+'3_face_1','stalker_freedom/stalker_freedom_2_face_2',N+'1_face_2',B+'3_face_3',N+'kardan',N+'2_face_4','stalker_hero/stalker_hero_1'
def lights(h,side=-1,key=1.,rim=1.,warm=(1,.93,.84)):
    world((.6,.68,.8),.75); light('AREA',h+Vector((side*1.1,-1.5,.9)),62*key,.7,warm,h); light('AREA',h+Vector((-side*1.3,.9,.7)),48*rim,.5,(.75,.87,1),h); light('AREA',h+Vector((-side*1.2,-1.4,.1)),10*key,1,(.8,.88,1),h)
def head(model,az=0,size=.36,dx=0,dz=.1,el=4,motion='cut_scene_idle_0',frame=.4,side=-1,lens=85,omf='stalker_scripts_animation',**k):
    """Portrait: az = camera angle round the head (negative: the face points right), size = picture height in metres, dx/dz = aim from the neck joint."""
    blend_lib.HEADS.clear(); figure(model,[(motion,frame,(0,0,0))],omf=omf,rot=180); h=HEADS[0].copy(); aim(h+Vector((0,-.03,0)),az,size,dx,dz,el,lens); lights(h+Vector((0,0,.1)),side,**k)
def aim(h,az,size,dx,dz,el,lens):
    a,e=math.radians(az),math.radians(el); w=size*664/376; d=w*lens/36; r=Vector((math.cos(a),math.sin(a),0)); t=h+r*dx+Vector((0,0,dz))
    camera(t+Vector((math.sin(a)*math.cos(e),-math.cos(a)*math.cos(e),math.sin(e)))*d,t,lens)
def group(people,cam,at,lens,key=1.,side=-1):
    """people: (model, motion, frame, loc, turn)."""
    for m,mo,fr,loc,turn in people: figure(m,[(mo,fr,loc)],rot=180+turn)
    camera(cam,at,lens); t=Vector(at); world((.6,.68,.8),.8); light('AREA',t+Vector((side*2,-2.4,1.8)),190*key,1.2,(1,.93,.84),t); light('AREA',t+Vector((-side*2,1.6,1.4)),120,1,(.75,.87,1),t)
def terrain(tex,tile=3.,amp=.12,size=70,seed=0,dark=1.,step=220):
    """Uneven ground with a game texture."""
    from mathutils import noise
    bpy.ops.mesh.primitive_grid_add(x_subdivisions=step,y_subdivisions=step,size=size); g=bpy.context.object
    for v in g.data.vertices: p=Vector((v.co.x*.35+seed,v.co.y*.35,0)); v.co.z=amp*(noise.noise(p)+.45*noise.noise(p*3.1)+.2*noise.noise(p*8))
    for p in g.data.polygons: p.use_smooth=True
    t=surface(tex,tile*24/size,dark=dark); m=t.data.materials[0]; bpy.data.objects.remove(t); g.data.materials.append(m); g.name='Ground'
def sun(at,key=1.,amb=.8,frm=(-4,-5,6)):
    t=Vector(at); world((.6,.68,.8),amb); d=light('SUN',t+Vector(frm),3.4*key,color=(1,.93,.82),target=t); d.data.angle=.08
def heli(rot,z,cam,at,lens,ground,parts=(),key=1.,amb=.8,amp=.35,seed=0,dark=1.):
    k=item(V+'veh_mi24_u_02',(0,0,z),rot,12); terrain(ground,4,amp,seed=seed,dark=dark)
    for n,l,r,s in parts: item(V+'part/veh_mi24_part%d'%n,l,r,s)
    camera(cam,at,lens); sun(at,key,amb)
def hill():
    terrain('grnd/grnd_drygrass1a',5,.35,70,seed=12); g=bpy.data.objects['Ground']
    for v in g.data.vertices: v.co.z+=5.2*math.exp(-((v.co.x+3.5)/9)**2-((v.co.y-8)/7)**2)+1.6*math.exp(-((v.co.x-7)/5)**2-((v.co.y-9)/6)**2)
    camera((0,-14,1.7),(0,8,4.3),38); sun((0,0,0),1.1,.7,(-6,-4,5))
def bloodsucker(az,size,dx,dz,frame=.3,el=0):
    blend_lib.HEADS.clear(); figure('krovosos/krovosos',[('stand_threaten_0',frame,(0,0,0))],omf='bloodsucker_animations',rot=180,base='monsters'); h=HEADS[0].copy(); aim(h,az,size,dx,dz,el,70); lights(h,-1,1.7,1.6)
def uav():
    """The drone has no model in Anomaly: a simple one, like the original picture (pale drop-shaped hull, tail boom, straight wing)."""
    def mat(tex,tint,rough):
        m=bpy.data.materials.new('u'); m.use_nodes=True; NN=m.node_tree.nodes; L=m.node_tree.links; b=next(n for n in NN if n.type=='BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value=rough
        if tex:
            t=NN.new('ShaderNodeTexImage'); t.image=bpy.data.images.load(GD+'textures/'+tex+'.dds'); t.projection='BOX'; t.projection_blend=.3; c=NN.new('ShaderNodeTexCoord'); x=NN.new('ShaderNodeMix'); x.data_type='RGBA'; x.inputs['Factor'].default_value=.45; x.inputs[6].default_value=(*tint,1)
            L.new(c.outputs['Object'],t.inputs[0]); L.new(t.outputs[0],x.inputs[7]); L.new(x.outputs[2],b.inputs['Base Color'])
        else: b.inputs['Base Color'].default_value=(*tint,1)
        return m
    hull=mat('ston/ston_stena_pod_09',(.62,.61,.56),.45); dark=mat(None,(.03,.035,.04),.25); grey=mat(None,(.2,.2,.19),.5); red=mat(None,(.45,.05,.03),.5); parts=[]
    def lathe(prof,m):
        n=40; v=[(x,r*math.cos(2*math.pi*k/n),r*.92*math.sin(2*math.pi*k/n)) for x,r in prof for k in range(n)]; f=[(i*n+k,i*n+(k+1)%n,(i+1)*n+(k+1)%n,(i+1)*n+k) for i in range(len(prof)-1) for k in range(n)]
        me=bpy.data.meshes.new('l'); me.from_pydata(v,[],f); me.update(); o=bpy.data.objects.new('l',me); bpy.context.collection.objects.link(o); o.data.materials.append(m); [setattr(p,'use_smooth',True) for p in me.polygons]; parts.append(o)
    def box(c,s,m,rot=(0,0,0),bev=.02):
        bpy.ops.mesh.primitive_cube_add(size=1,location=c,rotation=[math.radians(a) for a in rot]); o=bpy.context.object; o.scale=s; bpy.ops.object.transform_apply(location=False,rotation=False); b=o.modifiers.new('b','BEVEL'); b.width=bev; b.segments=3; o.data.materials.append(m); parts.append(o)
    hp=[(-1.5,.001),(-1.47,.07),(-1.38,.15),(-1.2,.24),(-.95,.31),(-.6,.35),(-.2,.34),(.2,.29),(.6,.21),(.95,.13),(1.3,.085),(2.3,.06),(2.34,.001)]
    import numpy as np; xs=[p[0] for p in hp]; X=np.r_[np.linspace(-1.5,-1.2,14),np.linspace(-1.15,2.34,50)]; lathe([(float(x),float(np.interp(x,xs,[p[1] for p in hp]))) for x in X],hull)
    for x in(-.72,.12): lathe([(x,float(np.interp(x,xs,[p[1] for p in hp]))+.004),(x+.018,float(np.interp(x+.018,xs,[p[1] for p in hp]))+.004)],grey)
    box((-.05,0,.3),(.55,4.6,.05),hull); box((-.05,-1.75,.302),(.555,.16,.052),red); box((.35,0,.3),(.5,.3,.2),hull,bev=.08)
    box((2.12,0,.28),(.34,.035,.62),hull,(0,14,0)); box((2.1,0,.07),(.3,1.15,.03),hull)
    bpy.ops.mesh.primitive_uv_sphere_add(segments=32,ring_count=16,radius=.17,location=(-1.05,-.06,-.25)); o=bpy.context.object; o.data.materials.append(dark); [setattr(p,'use_smooth',True) for p in o.data.polygons]; parts.append(o)
    box((-.35,-.3,.1),(.35,.1,.18),dark,(0,0,6),.03)
    R=Matrix.Translation((0,0,.3))@Euler([math.radians(a) for a in(9,5,33)]).to_matrix().to_4x4()
    for o in parts: bpy.context.view_layer.update(); o.matrix_world=R@o.matrix_world
    terrain('grnd/grnd_rostok_grass2',2.2,.1,30,seed=3); camera((-1.7,-5.4,1.75),(.05,-.1,.38),58); sun((0,0,0),1.05,.7)
S={
'Artefakti_na_zakaz':lambda:head(BEARD,-24,.35,-.03),
'Zamanchiviy_biznes':lambda:head(YAR,-38,.34,-.03),
'Ischeznovenie_stalkerov':lambda:head(BONES,-22,.34,-.02,el=-4),
'Naezd':lambda:head(SULTAN,30,.35,.02,side=1),   # mirrored in compose.py: this side has no plaster
'Tri_tovarisha':lambda:head(CARDAN,-46,.34,-.02),
'Eye_left':lambda:head(HERO,-78,.33,0,side=1),'Eye_right':lambda:head(GARIK,78,.33,0),
'Dark_left':lambda:head(BEARD,-72,.34,0,side=1),'Dark_right':lambda:head(SULTAN,66,.34,0),
'Reputatsiya':lambda:head(N+'2_mas2',-8,.42,0,.07,motion='idle_0_idle_0',key=.8),
'grouping':lambda:head('stalker_freedom/stalker_freedom_1',4,.5,0,.02,motion='idle_0_idle_0'),
'barman':lambda:head('barman/barman',-26,.5,0,.02),
'balon_1':lambda:head('stalker_neutral/stalker_neytral_balon_1',-8,.5,0,.02,motion='idle_0_idle_0'),
'Propavshiy_chasovoy':lambda:head('stalker_soldier/stalker_soldier_2_helm_tactic_nogas',52,.4,0,.09,el=-6),
'Group_left':lambda:head('stalker_freedom/stalker_freedom_2_mas2',8,.36,0,.08),'Group_mid':lambda:head('stalker_neutral/stalker_prizrak',0,.36,0,.08),'Group_right':lambda:head('stalker_neutral/stalker_nimble',-8,.36,0,.08),
'Zalozhnik':lambda:group([(N+'2_mas3','prisoner_0_sit_idle_0',.4,(0,0,0),-14)],(0,-3.2,.8),(.0,0,.82),100),
'Issledovanie_anomaliy':lambda:group([(N+'1_mas2','metering_anomalys_1_idle_0',.4,(0,0,0),28)],(0,-4.2,1.0),(.12,0,.75),98),
'Ohrana_uchenih':lambda:group([('stalker_ecologist/stalker_ecolog','idle_0_idle_0',.4,(-.3,0,0),-14),(N+'2','idle_0_idle_0',.4,(.36,.3,0),172)],(0,-4.6,1.62),(0,0,1.55),104),
'Skat_1':lambda:heli((-9,13,-128),-.75,(1.5,-13.5,2.7),(1.4,-1.6,1.15),50,'grnd/grnd_zemlya2_iov',[(2,(-2.6,-5.6,-.2),(20,0,40),1.7),(5,(4.6,-5.4,0),(0,0,70),1.5)]),
'Skat_2':lambda:heli((7,-5,-128),-.55,(1.9,-10,1.5),(2.6,-2.6,1.35),50,'grnd/grnd_rostok_grass2',amb=.9,seed=5),
'Skat_5':lambda:heli((16,-20,40),-.9,(-1,-15,2.3),(.3,0,1.7),50,'grnd/grnd_rostok_grass2',[(4,(-4,-5,-.2),(0,20,10),2)],amb=.9,seed=9),
'trader':lambda:head('stalker_trader/stalker_trader_1',-6,.46,0,.05,motion='talk_angry_0',frame=.2,omf='trader_animation'),
'Put_na_plato':hill,
'Ohota_na_Krovososov':lambda:bloodsucker(-16,.52,.02,-.025),'Bespilotniy_razvedchik':uav,
}
if __name__=='__main__':
    os.makedirs(WORK+'cut',exist_ok=True)
    for n in sys.argv[sys.argv.index('--')+1:]:
        s=reset(); s.cycles.samples=160; s.render.film_transparent=True; s.render.image_settings.color_mode='RGBA'; blend_lib.HEADS.clear(); S[n](); render(WORK+f'cut/{n}.png',664,376); print('DONE',n)
