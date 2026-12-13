"""Pictures that replace upscales of tiny originals (Expand's red marks, 2026-12-13): cut-out renders (render_people.py) on backgrounds from
the game's own pictures and textures, larger versions of the same subject, level maps. Writes <work>/render/comp/<id>.png (664x376, Absolver 968x968)."""
import sys,subprocess,random
from lib import *
from style import kuwahara
import json
from PIL import ImageDraw,ImageFont
GD=ROOT+'/external/unpacked/anomaly/textures/'; R=WORK+'render/'; OUT=R+'comp/'; W,H=664,376
man=json.load(open('man.json'))
def ents():
    r={}
    for x in('ui_actor_portrets','ui_npc_monster','ui_pda_encyclopedia'):
        t=re.sub(r'<!--.*?-->','',open(D+x+'.xml',encoding='cp1251').read(),flags=re.S)
        for m in re.finditer(r'<file name="ui\\([^"]*)">(.*?)</file>',t,re.S):
            for q in re.finditer(r'<texture ([^>]*)/>',m[2]): a=dict(re.findall(r'(\w+)\s*=\s*"([^"]*)"',q[1])); r.setdefault(a['id'],(m[1].replace('\\','/').lower(),*[int(float(a[k])) for k in('x','y','width','height')]))
    return r
E=ents(); SH={}
def big(id_,clean=False):
    """A larger game picture, 4x by Real-ESRGAN (cached in <work>/render/big)."""
    o=R+f'big/{id_}.png'
    if not os.path.exists(o):
        os.makedirs(R+'big',exist_ok=True); f,x,y,w,h=E[id_]; SH.setdefault(f,dds(f)[...,:3]); p=SH[f][y:y+h,x:x+w]
        if clean: p=notch(p[1:-1,1:-1])
        cv2.imwrite(R+'big_in.png',cv2.copyMakeBorder(p,8,8,8,8,cv2.BORDER_REFLECT_101)); G=ROOT+'/external/realesrgan/'
        subprocess.run([G+'realesrgan-ncnn-vulkan.exe','-i',R+'big_in.png','-o',o,'-n','realesrgan-x4plus','-s','4','-m',G+'models'],check=True,capture_output=True); cv2.imwrite(o,cv2.imread(o)[32:-32,32:-32])
    return cv2.imread(o)
def crop(i,cx,cy,w,flip=False):
    """Crop of the target shape: centre and width as fractions of the picture."""
    h0,w0=i.shape[:2]; cw=w*w0; ch=cw*H/W; x=np.clip(cx*w0-cw/2,0,max(0,w0-cw)); y=np.clip(cy*h0-ch/2,0,max(0,h0-ch)); M=np.float32([[W/cw,0,-x*W/cw],[0,H/ch,-y*H/ch]])
    o=cv2.resize(i[int(y):int(y+ch),int(x):int(x+cw)],(W,H),interpolation=cv2.INTER_AREA if cw>W else cv2.INTER_CUBIC); return o[:,::-1] if flip else o
def tex(n,s=1.): i=np.array(Image.open(GD+n+'.dds').convert('RGB'))[...,::-1].copy(); return crop(i,.5,.5,s)
def lab(i): return cv2.cvtColor((np.clip(i,0,255)/255).astype(np.float32),cv2.COLOR_BGR2LAB)
def bgr(l): return np.clip(cv2.cvtColor(l.astype(np.float32),cv2.COLOR_LAB2BGR),0,1)*255
def tone(i,gain=1.,gamma=1.,sat=1.,con=1.,mid=50,tint=(0,0)):
    l=lab(255*(np.clip(i/255.*gain,0,1))**(1/gamma)); l[...,0]=(l[...,0]-mid)*con+mid; l[...,1:]=l[...,1:]*sat+np.array(tint); l[...,0]=np.clip(l[...,0],0,100); return bgr(l)
def orig(id_): return cv2.imread(f"in/{man[id_]['n']}.png")[16:-16,16:-16]
def like(bg,id_,k=.6,part=None):
    """Move the background's colours and brightness towards the original picture's border area (or part = y0,y1,x0,x1 in fractions)."""
    s=lab(orig(id_)); h,w=s.shape[:2]; e=np.ones((h,w),bool); e[h//4:,w//6:-w//6]=False
    if part: e[:]=False; e[int(part[0]*h):int(part[1]*h),int(part[2]*w):int(part[3]*w)]=True
    b=lab(bg)
    for c in range(3): m,t=b[...,c].mean(),s[e][:,c].mean(); b[...,c]+=(t-m)*k
    b[...,0]=np.clip(b[...,0],0,100); return bgr(b)
def blur(i,s): return cv2.GaussianBlur(i.astype(np.float32),(0,0),s,borderType=cv2.BORDER_REFLECT)
def cutout(n): a=cv2.imread(R+f'cut/{n}.png',-1).astype(np.float32); return a[...,:3],a[...,3:]/255
def over(bg,n,dx=0,scale=1.,dy=0,flip=False,expo=1.25,gam=1.12,sat=1.22,haze=0,x0=0,x1=W):
    """Cut-out over a background, with a little of the background's light on its edges."""
    f,a=cutout(n)
    if flip: f,a=f[:,::-1],a[:,::-1]
    M=np.float32([[scale,0,W/2*(1-scale)+dx],[0,scale,H*(1-scale)+dy]]); f=cv2.warpAffine(f*a,M,(W,H),flags=cv2.INTER_CUBIC if scale>1 else cv2.INTER_AREA); a=cv2.warpAffine(a,M,(W,H),flags=cv2.INTER_LINEAR)[...,None]; f=f/np.maximum(a,1e-3)
    f=tone(f,expo,gam,sat,1.08,45); bg=np.asarray(bg,np.float32); wrap=np.clip(blur(1-a[...,0],7)[...,None]-.12,0,1)*.28; f=f*(1-wrap)+blur(bg,14)*wrap; f=f*(1-haze)+blur(bg,40)*haze
    m=np.zeros((H,W,1),np.float32); m[:,x0:x1]=1; a=a*m; MASK[0]=a[...,0] if MASK[0] is None else np.maximum(MASK[0],a[...,0]); return bg*(1-a)+f*a
MASK=[None]   # silhouette of the cut-outs in the picture being made
def art(i,id_,brush=4,back=7,ink=.42,pal=.4,pop=1.35,smooth=26):
    """Painted look, as style.paint does for the items: brush strokes (finer on the subject), dark contours, colours moved towards the original."""
    f=np.asarray(i,np.float32)
    for _ in range(2 if smooth else 0): f=cv2.bilateralFilter(f,9,smooth,4)   # skin pores and grain would turn into black specks
    m=MASK[0]; h,w=f.shape[:2]
    if m is None: L=lab(kuwahara(f,brush))
    else: m=blur(m,1)[...,None]; L=lab(kuwahara(f,brush))*m+lab(kuwahara(f,back))*(1-m)
    L=L*.75+lab(i)*.25; o=lab(orig(id_))   # a quarter of the unpainted picture keeps the faces' features
    for c in(1,2):
        a=L[...,c]; t=o[...,c]; a=a*pop; L[...,c]=a+(t.mean()-a.mean())*pal
    v=L[...,0]; M,D=v.mean(),v.std()+1e-3; v=(v-M)*(1+(np.clip(o[...,0].std()/D,.9,1.35)-1)*.6)+M+(o[...,0].mean()-M)*pal
    v=v+.4*(v-blur(v,w/28)); v=v+.5*(v-blur(v,1.7)); k=blur(v,1.2)-blur(v,3); v=v*(1-ink*np.clip(-k/7,0,1))
    if m is not None: v=v*(1-.45*np.clip(blur(m[...,0],2.4)*(1-m[...,0])*2.2,0,1))   # ink line round the subject
    if m is not None: v=np.where(v>72,72+(v-72)*.55,v)   # no burnt-out skin
    L[...,0]=np.clip(v,0,100); return bgr(L).round().astype(np.uint8)
def finish(i,sharp=.15,vig=.28):
    i=np.asarray(i,np.float32); i=i+sharp*(i-blur(i,1.3))+.12*(i-blur(i,18)); y,x=np.mgrid[-1:1:i.shape[0]*1j,-1:1:i.shape[1]*1j]; return np.clip(i*(1-vig*np.clip((x*x+y*y)/2,0,1)**1.3)[...,None],0,255).round().astype(np.uint8)
def noise(seed,scales,h=H,w=W):
    r=np.random.default_rng(seed); n=np.zeros((h,w),np.float32)
    for s,a in scales: n+=a*cv2.resize(r.random((max(2,h//s),max(2,w//s))).astype(np.float32),(w,h),interpolation=cv2.INTER_CUBIC)
    return (n-n.min())/(n.max()-n.min())
loc=lambda n,cx=.5,cy=.5,w=.9,s=2.5,flip=False: blur(crop(big(f'encyclopedia_locations_{n}_image'),cx,cy,w,flip),s)
K='ui_inGame2_'; P={}
def pic(id_):
    def d(f): P[id_]=f; return f
    return d
def face(id_,bg,n=None,k=.6,part=None,**a): P[K+id_]=lambda: finish(over(like(bg(),K+id_,k,part),n or id_,**a))
def sky(n,cx,cy,w,flip=False): return lambda: loc(n,cx,cy,w,3,flip)
face('Artefakti_na_zakaz',lambda: blur(tex('wood/wood_table_01',.8),7)*.8,dx=-10,scale=1.12)
face('Zamanchiviy_biznes',sky('jupiter',.3,.2,.6),part=(0,.6,.95,1),scale=1.08,dx=20)
face('Ischeznovenie_stalkerov',sky('chernobyl_npp',.2,.15,.45),part=(0,.6,.8,1),k=.8,scale=1.1)
face('Naezd',sky('great_swamp',.6,.2,.6),flip=True,part=(0,.6,.8,1),k=.8,scale=1.1)
face('Tri_tovarisha',sky('zaton',.5,.15,.6),part=(0,.6,.8,1),scale=1.08)
face('Reputatsiya',lambda: blur(tex('crete/crete_beton_dirt_01',.9),2),scale=1.12,k=.8)
face('Propavshiy_chasovoy',sky('outskirts',.3,.2,.7),part=(0,.7,0,.2),k=.85,scale=1.15,dx=15)
face('Zalozhnik',sky('great_swamp',.4,.2,.8),part=(0,.3,0,1),k=.8,dy=6,scale=1.08)
face('Ohrana_uchenih',lambda: loc('yantar',.5,.6,.8,2.5),k=.2,scale=1.)
face('Skat_1',lambda: loc('truck_cemetery',.5,.3,.9,2),k=.35,expo=1.3)
face('Skat_2',lambda: loc('outskirts',.5,.3,.9,3),k=.6,expo=1.25)
face('Bespilotniy_razvedchik',lambda: loc('zaton',.2,.4,.8,2),k=.4,expo=1.08,sat=1.35)
@pic(K+'Skat_5')
def _():   # swamp mist: the further away, the thicker
    i=over(like(loc('yantar',.5,.4,.95,2),K+'Skat_5',.6),'Skat_5',expo=1.2,haze=.12); g=np.array((150,165,155),np.float32); y=np.mgrid[0:H,0:W][0]/H; m=(np.exp(-((y-.5)/.16)**2)*.5*(.5+.8*noise(4,((90,1),(40,.5)))))[...,None]; i=i*(1-m)+g*m; return finish(tone(i,1,1,1,1.05,50,(-5,3)))
@pic(K+'Issledovanie_anomaliy')
def _(): i=crop(big('encyclopedia_anomalies_springboard_image'),.5,.5,.95); return finish(over(tone(i,1.5,1.2,1.1),'Issledovanie_anomaliy',dx=-95,scale=.98))
face('Ohota_na_Krovososov',lambda: loc('red_forest',.4,.5,.7,4),k=.95,part=(0,1,0,.45),expo=1.15,sat=1.45)
def shade(id_,x,y,rx,ry,k,turn=0):
    """Soft shadow on a finished picture, before the painting."""
    f=P[K+id_]
    def g():
        m=np.zeros((H,W),np.float32); cv2.ellipse(m,(x,y),(rx,ry),turn,0,360,1,-1,cv2.LINE_AA); return np.clip(np.asarray(f(),np.float32)*(1-k*blur(m,6))[...,None],0,255).astype(np.uint8)
    P[K+id_]=g
shade('Ohota_na_Krovososov',357,172,29,24,.85)   # the mouth: the game model has only folds there
def pair(id_,bg,l,r,dl,dr,**k):
    i=over(bg,l,dx=dl,x1=W,**k); P_=over(i,r,dx=dr,**k); return finish(P_)
P[K+'Razgovor_s_glazu_na_glaz']=lambda: pair('',tone(blur(tex('ston/ston_stena_pod_09',.8),3),1.25),'Eye_left','Eye_right',-175,165,scale=1.1)
@pic(K+'Temniy_biznes')
def _(): n=noise(7,((60,1),(26,.6),(11,.35),(5,.2)))[...,None]; b=np.array((14,20,10))*(1-n)+np.array((26,84,22))*n**1.3*1.3; return pair('',b,'Dark_left','Dark_right',-190,185,scale=1.12)
@pic(K+'Issledovatelskaya_gruppa')
def _():   # three hooded stalkers in a row, eyes blacked out
    i=like(loc('agroprom',.5,.55,.7,3),K+'Issledovatelskaya_gruppa',.5); bars=[]
    for n,dx,dy,sc,bx,by,bw in GROUP:
        i=over(i,n,dx=dx,dy=dy,scale=sc,flip=n=='Group_left')   # flipped: its hose stays out of the middle face
        bars.append((bx,by,bw))
    i=finish(i)
    for x,y,w in bars: cv2.rectangle(i,(x-w,y-24),(x+w,y+24),(8,8,8),-1,cv2.LINE_AA)
    return i
GROUP=(('Group_mid',0,10,1.2,332,159,72),('Group_left',-228,0,1.05,104,165,62),('Group_right',228,0,1.05,560,165,62))
def soft(id_):
    """Scan-lined portrait sheet: half Real-ESRGAN, half plain enlargement plus grain, or the skin and hair look like plastic."""
    a=big(id_,True).astype(np.float32); f,x,y,w,h=E[id_]; p=notch(SH.setdefault(f,dds(f)[...,:3])[y:y+h,x:x+w][1:-1,1:-1]); g=np.random.default_rng(1).normal(0,1,a.shape[:2]).astype(np.float32)
    return a*.5+cv2.resize(p,a.shape[1::-1],interpolation=cv2.INTER_LANCZOS4)*.5+(blur(g,1.6)*6)[...,None]
def portrait(id_,src,cx,cy,w,clean=False,**t): P[id_]=lambda: finish(tone(crop(soft(src) if clean else big(src),cx,cy,w),**t))
portrait(K+'Dolgi','ui_inGame2_Vano',.5,.45,1,True,gain=1.25,gamma=1.2,sat=.9)
portrait(K+'Chuzhie_zaslugi','ui_inGame2_Flint',.5,.45,1,True,gain=1.05,gamma=1.05)
portrait('ui_iconsNpc_barman','encyclopedia_characters_barkeep_image',.5,.5,1,gain=1.35,gamma=1.45)
P['ui_iconsNpc_trader']=lambda: finish(over(blur(tone(crop(big('encyclopedia_characters_sidorovich_image'),.86,.2,.3),1.5,1.4),5),'trader',scale=1.16,expo=1.1,sat=1.05))
portrait(K+'Ohota_na_Himeru','encyclopedia_mutants_chimera_image',.5,.36,1,gain=1.7,gamma=1.5)
portrait(K+'Logovo_krovososov','ui_npc_monster_krovosos_strong',.45,.45,.92,gain=1.35,gamma=1.25,sat=1.1)
portrait(K+'kompas','encyclopedia_artefacts_af_compass_image',.5,.52,1,gain=1,gamma=1.3)
P['ui_iconsNpc_stalker_neytral_balon_1']=lambda: finish(over(like(loc('cordon',.5,.4,.8,3),'ui_iconsNpc_stalker_neytral_balon_1',.6),'balon_1',scale=1.12,expo=1.3,sat=.85))
@pic('ui_iconsTotal_grouping')
def _():
    b=like(blur(crop(big('encyclopedia_locations_agroprom_underground_image'),.5,.5,.9),2.5),'ui_iconsTotal_grouping',.5); i=over(b,'grouping',scale=1.12,expo=1.35); e=dds('ui_mm_faction_patches')[65:126,68:129]
    e=cv2.resize(e,(118,118),interpolation=cv2.INTER_CUBIC).astype(np.float32); a=np.clip(e[...,3:]/255,0,1)*.92; i[22:140,24:142]=i[22:140,24:142]*(1-a)+e[...,:3]*a; return finish(i)
def lmap(n): return np.array(Image.open(GD+f'map/map_{n}.dds').convert('RGB'))[...,::-1].copy()
P[K+'Karti_mestnosti']=lambda: finish(tone(crop(lmap('zaton'),.42,.43,.34),1.15,1.15,1.3,1.1,50,(-3,7)),.5)
@pic(K+'Mesta_evakuatsii')
def _():
    S=4; b=tone(crop(lmap('jupiter'),.5,.5,.3),.85,.95,.8)*.75; im=Image.new('L',(W*S,H*S)); d=ImageDraw.Draw(im); cx,cy=430*S,188*S
    def ring(r,t,a0=0,a1=360): d.arc([cx-r*S,cy-r*S,cx+r*S,cy+r*S],a0,a1,fill=255,width=t*S)
    ring(78,9)
    for a in(45,135,225,315): ring(105,12,a-33,a+33)
    for a in(0,90,180,270): d.pieslice([cx-52*S,cy-52*S,cx+52*S,cy+52*S],a-24,a+24,fill=255)
    d.ellipse([cx-17*S,cy-17*S,cx+17*S,cy+17*S],fill=0); d.ellipse([cx-9*S,cy-9*S,cx+9*S,cy+9*S],fill=255)
    m=np.array(im.resize((W,H),Image.LANCZOS)).astype(np.float32)[...,None]/255; b=b*(1-.55*np.clip(blur(m[...,0],7)[...,None]*1.6,0,1)); return finish(b*(1-m)+np.array((20,215,240),np.float32)*m,.4)
@pic(K+'Put_v_pripyat')
def _():
    b=tone(crop(lmap('jupiter'),.62,.24,.42),1.3,1.2,1.1,1,50,(-2,6)); pts=np.float32([(150,-10),(195,62),(262,104),(335,128),(408,158),(470,205),(512,268),(548,330),(590,392)]); t=np.linspace(0,len(pts)-1,600); c=np.stack([cv2.GaussianBlur(np.interp(t,range(len(pts)),pts[:,k]).astype(np.float32)[None],(0,0),28)[0] for k in(0,1)],1)
    S=4; im=Image.new('L',(W*S,H*S)); d=ImageDraw.Draw(im); L=np.r_[0,np.cumsum(np.hypot(*np.diff(c,axis=0).T))]
    for s in np.arange(6,L[-1],37): x,y=[np.interp(s,L,c[:,k])*S for k in(0,1)]; d.ellipse([x-11*S,y-11*S,x+11*S,y+11*S],fill=255)
    m=np.array(im.resize((W,H),Image.LANCZOS)).astype(np.float32)/255; sh=np.clip(cv2.dilate(m,np.ones((7,7)))-m,0,1)[...,None]; hl=np.roll(np.roll(blur(m,3),-3,0),-3,1)[...,None]
    b=b*(1-.75*sh); m=m[...,None]; return finish(b*(1-m)+(np.array((20,14,190),np.float32)+hl*np.array((40,40,45)))*m,.4)
@pic(K+'Put_na_plato')
def _():   # rendered hill, pines cut from a game picture, sky from another
    i=like(loc('great_swamp',.45,.1,.6,1.5),K+'Put_na_plato',.8,(0,.35,0,.35)); t=big('encyclopedia_anomalies_psi_image').astype(np.float32)
    for x0,y0,x1,y1,sc,px,py,fl in((1060,105,1525,560,.46,372,212,0),(1060,105,1525,560,.38,512,236,1)):
        p=t[y0:y1,x0:x1]; a=np.clip((105-cv2.GaussianBlur(p,(0,0),1).mean(2))/45,0,1)
        yy,xx=np.mgrid[0:1:p.shape[0]*1j,-1:1:p.shape[1]*1j]; a*=np.clip((.1+yy-np.abs(xx+.1))*9,0,1)*np.clip((.93-np.abs(xx))*9,0,1)
        if fl: p,a=p[:,::-1],a[:,::-1]
        w,h=int(p.shape[1]*sc),int(p.shape[0]*sc); p=cv2.resize(p,(w,h),interpolation=cv2.INTER_AREA); a=cv2.resize(a,(w,h),interpolation=cv2.INTER_AREA)[...,None]; y=py-h; Y=max(0,y); x=px-w//2
        q=i[Y:py,x:x+w]; a=a[Y-y:]; i[Y:py,x:x+w]=q*(1-a)+(p[Y-y:]*np.array((.6,1.25,1.15))+np.array((4,16,14)))*a
    return finish(over(i,'Put_na_plato',expo=1.2,sat=1.3),.45)
@pic(K+'Vibros')
def _():
    b=tone(crop(big('encyclopedia_anomalies_emission_image'),.5,.45,.95),1.35,1.25,1); l=lab(b); x=np.linspace(0,1,W)[None,:]; n=noise(3,((160,1),(70,.5))); t=np.clip(x*1.1+(n-.5)*.5,0,1); l[...,1]=20*(1-t)+16*t; l[...,2]=-34*(1-t)+32*t; b=bgr(l); r=random.Random(5); S=2; im=np.zeros((H*S,W*S),np.float32)
    def bolt(p,q,w,d):
        pts=[p,q]; off=np.hypot(q[0]-p[0],q[1]-p[1])*.16
        for _ in range(7):
            o=[pts[0]]
            for a,c in zip(pts,pts[1:]): L=np.hypot(c[0]-a[0],c[1]-a[1])+1e-6; k=r.uniform(-off,off); o+=[((a[0]+c[0])/2-(c[1]-a[1])/L*k,(a[1]+c[1])/2+(c[0]-a[0])/L*k),c]
            pts=o; off*=.52
        cv2.polylines(im,[np.int32(np.array(pts)*S*16)],False,1.,max(1,round(w*S)),cv2.LINE_AA,4)
        if d:
            for _ in range(5 if d==2 else 2): i=r.randrange(len(pts)//6,len(pts)*5//6); a=pts[i]; s=1 if r.random()<.5 else -1; bolt(a,(a[0]+s*r.uniform(40,130)*(d/2),a[1]+r.uniform(45,130)*(d/2)),w*.5,d-1)
    bolt((225,-10),(250,300),3.2,2); bolt((470,-10),(520,250),1.6,1); m=cv2.resize(im,(W,H),interpolation=cv2.INTER_AREA).clip(0,1)
    for s,a,c in((46,1.5,(230,120,160)),(12,.75,(255,170,200)),(3,.6,(255,215,235))): b=b+(blur(m,s)*a)[...,None]*np.array(c,np.float32)
    m=m[...,None]; b=finish(np.clip(b,0,255),.4).astype(np.float32); return (b*(1-m)+255*m).round().astype(np.uint8)
@pic(K+'Absolver')
def _():   # the emblem stays, the lettering on the ribbon is drawn again
    n=man[K+'Absolver']['n']; b=cv2.resize(cv2.imread(f'out/{n}.png')[64:-64,64:-64],(968,968),interpolation=cv2.INTER_CUBIC).astype(np.float32); k=968/700
    S=3; X0,X1,Y0,Y1=[int(v*k) for v in(212,505,382,478)]; w,h=X1-X0,Y1-Y0
    rb=crop_ribbon(w,h); m=np.zeros((h,w),np.uint8); cv2.fillPoly(m,[np.int32([(0,h*.08),(w*.5,h*.02),(w,h*.0),(w*.985,h*.8),(w*.5,h*.97),(w*.02,h*.97)])],255); m=cv2.GaussianBlur(m.astype(np.float32)/255,(0,0),1.6)[...,None]
    b[Y0:Y1,X0:X1]=b[Y0:Y1,X0:X1]*(1-m)+rb*m; return finish(b,.35,.12)
def crop_ribbon(w,h):
    S=4; r=np.array(Image.open(GD+'wood/wood_table_01.dds').convert('RGB'))[...,::-1].copy(); r=cv2.resize(r[:r.shape[0]//3],(w,h),interpolation=cv2.INTER_AREA).astype(np.float32); l=lab(r); L=l[...,0]; l[...,0]=29+(L-L.mean())*.8; l[...,1]=6; l[...,2]=9; y=np.mgrid[0:h,0:w][0]/h; l[...,0]*=1.12-.5*np.abs(y-.45)**1.2; r=bgr(l)
    im=Image.new('L',(w*S,h*S)); d=ImageDraw.Draw(im); f=ImageFont.truetype('C:/Windows/Fonts/ariblk.ttf',int(h*.6*S)); t='ГРЕХ'; sp=int(w*.03*S); ws=[d.textlength(c,font=f) for c in t]; x=(w*S-sum(ws)-sp*3)/2
    for c,cw in zip(t,ws): d.text((x,h*S*.5),c,font=f,fill=255,anchor='lm'); x+=cw+sp
    m=np.array(im.resize((w,h),Image.LANCZOS)).astype(np.float32)/255; wear=np.clip((noise(11,((5,1),(3,.6),(16,.7)),h,w)-.28)*6,0,1); sh=np.roll(np.roll(m,2,0),2,1)[...,None]; a=(m*(.72+.28*wear))[...,None]
    r=r*(1-.6*np.clip(blur(sh[...,0],1.5)[...,None],0,1)); return r*(1-a)+np.array((40,92,232),np.float32)*(.8+.3*noise(2,((20,1),(6,.5)),h,w)[...,None])*a
MAPS=dict(brush=2,ink=.3,smooth=0); ART={K+'Dolgi':dict(brush=3,ink=.25),K+'Chuzhie_zaslugi':dict(brush=3,ink=.25),K+'Karti_mestnosti':MAPS,K+'Put_v_pripyat':MAPS,K+'Mesta_evakuatsii':MAPS}
if __name__=='__main__':
    os.makedirs(OUT,exist_ok=True)
    for k in P:
        if len(sys.argv)<2 or any(a in k for a in sys.argv[1:]): MASK[0]=None; i=P[k](); cv2.imwrite(OUT+k+'.png',i if k==K+'Absolver' else art(i,k,**ART.get(k,{})))
    print(len(P),'pictures')
