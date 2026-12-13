"""Finished pictures (raw + frame); run directly for before/after contact sheets."""
from lib import *
import json
from style import paint
man=json.load(open('man.json'))
L=[(k,v) for k,v in man.items() if 'alias' not in v]
for k,v in man.items(): v['id']=k
# item pictures that were too blurry to upscale: rendered from the game's models (render_items.py), <work>/render/items
SAME={'ui_icon_news_trx_common':'Istoriya_dolga','ui_inGame2_Dengi_otdani':'Dengi','ui_inGame2_Dengi_polucheni':'Dengi','ui_inGame2_Predmet_otdan':'Predmet','ui_inGame2_Predmet_poluchen':'Predmet'}
TINT={'ui_inGame2_Gauss_pushka':1,'ui_inGame3_swiss_knife':1,'ui_inGame3_leatherman_tool':1,'ui_inGame2_Pered_zadaniyami_voennih':.7}   # background recolour strength
def rendered(k): f='render/items/'+SAME.get(k,re.sub('^ui_inGame[23]_','',k))+'.png'; return f if os.path.exists(f) else None
def arrow(o,x,up,c):
    """Given = red up, received = green down, as in the original pictures."""
    S=8; b=cv2.resize(o,None,fx=S,fy=S,interpolation=cv2.INTER_CUBIC); p=np.array([(0,-34),(20,-8),(10,-8),(10,34),(-10,34),(-10,-8),(-20,-8)]); p=p if up else -p
    q=((p+(x,94))*S).astype(np.int32); cv2.polylines(b,[q],True,(15,15,15),5*S); cv2.fillPoly(b,[q],c); return cv2.resize(b,o.shape[1::-1],interpolation=cv2.INTER_AREA)
def raw(v):
    f='render/comp/'+v['id']+'.png'   # compose.py: replaces the upscale
    if os.path.exists(f): return cv2.resize(cv2.imread(f),(v['w'],v['h']),interpolation=cv2.INTER_AREA)
    f=rendered(v['id'])
    if f:
        o=paint(cv2.imread(f),cv2.imread(f"in/{v['n']}.png")[16:-16,16:-16],cv2.imread(f.replace('/items/','/masks/'),-1)[...,3]/255.,TINT.get(v['id'],.45),1.15 if 'Vipolnil' in v['id'] else 1.45); o=cv2.resize(o,(v['w'],v['h']),interpolation=cv2.INTER_AREA); m=re.search('_(otdan|poluchen)',v['id'])
        if m and m[1]=='otdan': return arrow(arrow(o,38,True,(40,40,215)),294,True,(40,40,215))
        if m: return arrow(arrow(o,38,False,(50,190,40)),294,False,(50,190,40))
        return o
    o=cv2.imread(f"out/{v['n']}.png")[64:-64,64:-64]; return cv2.resize(o,(v['w'],v['h']),interpolation=cv2.INTER_AREA if o.shape[1]>v['w'] else cv2.INTER_CUBIC)
def fin(v):
    o=raw(v)
    if not v['frame']: return o
    h,w=o.shape[:2]; f=o.astype(np.float32)
    def bl(y0,y1,x0,x1,c,a): f[y0:y1,x0:x1]=f[y0:y1,x0:x1]*(1-a)+np.array(c,np.float32)*a
    I,L_,H_,t=11,52,34,3
    for c,a,d in(((0,0,0),.45,1),((205,210,210),.75,0)):   # soft dark edge under light corner brackets
          for ys in(I,h-I-t):
              for xs in((I,I+L_),(w-I-L_,w-I)): bl(ys-d,ys+t+d,xs[0]-d,xs[1]+d,c,a)
          for xs in(I,w-I-t):
              for r in((I+t,I+H_),(h-I-H_,h-I-t)): bl(r[0],r[1],xs-d,xs+t+d,c,a)
    f[:4]=f[-4:]=0; f[:,:4]=f[:,-4:]=0
    return f.round().clip(0,255).astype(np.uint8)
if __name__=='__main__':
  for p in range(0,len(L),40):
      c=np.zeros((10*140,4*420,3),np.uint8)
      for j,(k,v) in enumerate(L[p:p+40]):
          y,x=j//4*140,j%4*420
          i=cv2.imread(f"in/{v['n']}.png")[16:-16,16:-16]
          c[y:y+116,x:x+204]=cv2.resize(i,(204,116),interpolation=cv2.INTER_LINEAR); c[y:y+116,x+206:x+410]=cv2.resize(fin(v),(204,116),interpolation=cv2.INTER_AREA)
          cv2.putText(c,v['n']+' '+k.replace('ui_','')[:34],(x,y+132),0,.42,(255,255,255),1)
      cv2.imwrite(f'sheet{p//40}.png',c)
