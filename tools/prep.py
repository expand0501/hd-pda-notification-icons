"""Step 1: cut and clean every picture into <work>/in, list them in man.json."""
from lib import *
import json,shutil
N,X,A,T=S['ui_actor_newsmanager_icons'],S['ui_icon_news_trx'],S['ui_actor_achivments'],S['ui_iconstotal']
ach={i[0].lower():i for i in ids('ui_actor_achivments.xml','ui_actor_achivments')}
PDMAP={'ecologist':'ecologist','sisshik':'syshik','drug_swobodi':'drug_svobodi','master_visokih_technologiy':'master_visokih_tehnologiy'}
shutil.rmtree('in',ignore_errors=True);os.makedirs('in')
man={};seen={}
g=lambda i:cv2.cvtColor(i,cv2.COLOR_BGR2GRAY)
def put(id_,im,fw,fh,frame,src,key):
    if key in seen: man[id_]=dict(man[seen[key]],alias=seen[key]); return
    seen[key]=id_; n=f'{len(seen):03d}'
    cv2.imwrite(f'in/{n}.png',cv2.copyMakeBorder(im,16,16,16,16,cv2.BORDER_REFLECT_101))
    man[id_]=dict(n=n,w=fw,h=fh,frame=frame,src=src,iw=im.shape[1],ih=im.shape[0])
for id_,x,y,w,h in ids('ui_actor_newsmanager_icons.xml','ui_actor_newsmanager_icons'):
    if (w,h)!=(83,47) or x+w>512: print('skip',id_,x,y,w,h); continue
    t=N[y:y+47,x:x+83]
    if t.std()<3: print('blank',id_);continue
    m=re.match(r'ui_inGame2_PD_(.+)',id_); a=None
    if m:
        k=m[1].lower(); a=ach.get('ui_ingame2_'+PDMAP.get(k,k))
        if not a: print('no large version',id_)
    if a:
        _,ax,ay,_,_=a; sq=A[ay+1:ay+120,ax+1:ax+120]; s2=notch(sq); c=clean83(t); best=(0,)
        for sc in np.arange(.64,.78,.01):
            r=cv2.resize(s2,None,fx=sc,fy=sc,interpolation=cv2.INTER_AREA)
            _,v,_,l=cv2.minMaxLoc(cv2.matchTemplate(r,c[7:40,7:76],cv2.TM_CCOEFF_NORMED))
            if v>best[0]: best=(v,sc,l)
        v,sc,(lx,ly)=best
        if v>.75:
            W,H=min(119,round(83/sc)),0; H=round(W*47/83)
            x0=int(np.clip(round((lx-7)/sc),0,119-W)); y0=int(np.clip(round((ly-7)/sc),0,119-H))
            put(id_,s2[y0:y0+H,x0:x0+W],332,188,True,'achievement',('a',ax,ay)); continue
        print('weak match',id_,best)
    put(id_,clean83(t)[3:-3,5:-5],332,188,True,'small',('n',x,y))
tr=ids('ui_icon_news.xml','ui_icon_news_trx'); ico={i[0]:i for i in tr}
for id_,x,y,w,h in tr:
    if (w,h)!=(83,47): continue
    f=ico.get(id_.replace('ui_icon_news_trx_','ui_inGame3_ico_'))
    if f and 'trx' in id_:
        _,fx,fy,_,_=f; p=X[fy:fy+56,fx:fx+127][1:-1,14:-14]   # 99x54
        put(id_,p,332,188,True,'faction',('f',fx,fy))
    elif X[y:y+47,x:x+83].std()>3: put(id_,clean83(X[y:y+47,x:x+83])[3:-3,5:-5],332,188,True,'small',('x',x,y))
    else: print('blank',id_)
for n in 'Absolver Collaborator Craft Disassembly Disguise Invictus Iron_curtain Murky_spirit Smash'.split():
    _,x,y,w,h=ach['ui_ingame2_'+n.lower()]; put('ui_inGame2_'+n,notch(A[y+1:y+120,x+1:x+120]),484,484,False,'achievement',('sq',x,y))
for id_,x,y,w,h in ids('ui_iconstotal.xml','ui_iconstotal'):
    if id_ in('ui_iconsNpc_stalker_neytral_balon_1','ui_iconsNpc_barman','ui_iconsNpc_ucheniy_2','ui_iconsNpc_trader','ui_iconsTotal_grouping'):
        put(id_,clean83(T[y:y+47,x:x+83],False)[1:-1,1:-1],332,188,False,'small',('t',x,y))
json.dump(man,open('man.json','w'),indent=1); print(len(man),'ids',len(seen),'pictures')
from collections import Counter; print(Counter(v['src'] for v in man.values()))
