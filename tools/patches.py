"""Faction patches with readable lettering -> <work>/render/comp/<id>.png (sheet.py takes them before the upscale).
Freedom, Duty and Renegades: the game's own large patch (act_faction_badges_tfw*.dds) laid over the small one, then the name.
Monolith and Army have no large version of the same patch: the old lettering is painted over and drawn again."""
import cv2,numpy as np,os,sys
from PIL import Image,ImageDraw,ImageFont
from lib import ROOT,WORK
ACT=ROOT+'/external/unpacked/anomaly/textures/act/act_faction_badges_tfw'; OUT=WORK+'render/comp/'; W,H=664,376; S=4; FN='C:/Windows/Fonts/'
def act(n): return np.array(Image.open(ACT+n+'.dds').convert('RGB'))[...,::-1].copy()
def base(n): return cv2.resize(cv2.imread(WORK+f'out/{n}.png')[64:-64,64:-64],(W,H),interpolation=cv2.INTER_AREA)
def lay(bg,tex,poly,src,dst):
    """Patch cut out of `tex` along `poly`, box src (x0,y0,x1,y1) laid on box dst of the picture."""
    sx,sy=(dst[2]-dst[0])/(src[2]-src[0]),(dst[3]-dst[1])/(src[3]-src[1]); M=np.float32([[sx,0,dst[0]-src[0]*sx],[0,sy,dst[1]-src[1]*sy]])
    m=np.zeros(tex.shape[:2],np.uint8); cv2.fillPoly(m,[np.int32(poly)],255,cv2.LINE_AA); m=cv2.GaussianBlur(m,(0,0),.8)
    a=cv2.warpAffine(m,M,(W,H),flags=cv2.INTER_CUBIC)[...,None]/255.; t=cv2.warpAffine(tex,M,(W,H),flags=cv2.INTER_CUBIC)
    sh=cv2.GaussianBlur(a[...,0],(0,0),9)[...,None]; return bg*(1-.6*sh)*(1-a)+t*a
def curve(p):
    """Quadratic curve through start, middle, end; returns 400 points at equal steps."""
    a,b,c=map(np.float64,p); k=2*b-(a+c)/2; t=np.linspace(0,1,2000)[:,None]; q=(1-t)**2*a+2*t*(1-t)*k+t*t*c
    d=np.r_[0,np.cumsum(np.hypot(*np.diff(q,axis=0).T))]; s=np.linspace(0,d[-1],400); return np.stack([np.interp(s,d,q[:,i]) for i in(0,1)],1),d[-1]
def text(im,word,font,h,path,col,edge=None,ew=0,fit=1.):
    """`word` with capitals h px high, centred on the curve and stretched to `fit` of its length. edge = outline colour, ew = its width."""
    f=ImageFont.truetype(FN+font,400); cap=f.getbbox('Н',anchor='ls'); k=h/(cap[3]-cap[1]); pts,ln=curve(path)
    ad=[f.getlength(c)*k for c in word]; sx=ln*fit/sum(ad); m=np.zeros((H*S,W*S),np.float32); x=(ln-ln*fit)/2
    for c,a in zip(word,ad):
        g=Image.new('L',(800,900)); ImageDraw.Draw(g).text((400,600),c,font=f,fill=255,anchor='ms'); g=np.array(g)
        i=(x+a*sx/2)/ln*399; x+=a*sx; p=[np.interp(i,range(400),pts[:,j]) for j in(0,1)]; q=pts[min(399,int(i)+12)]-pts[max(0,int(i)-12)]; r=np.arctan2(q[1],q[0]); co,si=np.cos(r),np.sin(r)
        A=np.float32([[co,-si],[si,co]])@np.diag([k*sx,k]); o=np.float32([400,600+(cap[1]+cap[3])/2]); t=np.float32(p)-A@o
        M=np.c_[A,t]*S; g=cv2.GaussianBlur(g,(0,0),.35/k/S*2); m=np.maximum(m,cv2.warpAffine(g,M,(W*S,H*S),flags=cv2.INTER_LINEAR)/255.)
    dn=lambda v:cv2.resize(v,(W,H),interpolation=cv2.INTER_AREA)[...,None]
    if edge is not None:
        e=cv2.dilate(m,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(int(2*ew*S)+1,)*2)); e=dn(e); im=im*(1-e)+np.float32(edge)*e
    a=dn(m); g=np.random.default_rng(3).normal(0,1,(H,W)).astype(np.float32); g=cv2.GaussianBlur(g,(0,0),1.5); g=1+.07*(g/g.std())[...,None]
    return im*(1-a)+np.float32(col)*g*a
def filled(tex,box,k=9):
    """Area inside the largest closed gold seam (Duty: the red shield; its dark rim stays from the small picture)."""
    x0,y0,x1,y1=box; t=cv2.GaussianBlur(tex[y0:y1,x0:x1],(0,0),1.).astype(int); m=np.uint8((t[...,2]-t[...,0]>22)&(t[...,1]-t[...,0]>8))*255; m=cv2.copyMakeBorder(m,20,20,20,20,cv2.BORDER_CONSTANT)
    m=cv2.morphologyEx(m,cv2.MORPH_CLOSE,cv2.getStructuringElement(cv2.MORPH_ELLIPSE,(k,k))); c=max(cv2.findContours(m,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_NONE)[0],key=cv2.contourArea); return c[:,0]+(x0-20,y0-20)
def clear(im,path,h,col,tex=3.):
    """Paint over old lettering: a band h px high along the curve, with a little cloth grain."""
    m=np.zeros((H*S,W*S),np.uint8); q=curve(path)[0]; t=np.gradient(q,axis=0); n=np.stack([-t[:,1],t[:,0]],1)/np.hypot(*t.T)[:,None]*h/2; cv2.fillPoly(m,[np.int32(np.r_[q-n,(q+n)[::-1]]*S)],255); d=cv2.distanceTransform(m,cv2.DIST_L2,3)
    a=cv2.resize(np.clip(d/(2*S),0,1),(W,H),interpolation=cv2.INTER_AREA)[...,None]; n=np.random.default_rng(1).normal(0,tex,(H,W,1)); return im*(1-a)+(np.float32(col)+n)*a
def freedom():
    t=act(''); p=[(692,23),(897,23),(906,31),(907,243),(899,250),(812,252),(796,266),(780,252),(692,250),(683,243),(684,30)]
    o=lay(base('111'),t,p,(680,21,910,267),(183,27,487,367))
    # ribbon 1.5x higher than on the patch, so the name has room
    rib=[(698,161),(719,168),(753,174),(755,177),(798,187),(836,178),(838,174),(872,167),(895,161),(886,174),(893,185),(847,197),(845,208),(798,217),(750,212),(748,199),(702,187),(711,175)]
    o=lay(o,t,rib,(698,161,895,217),(192,216,478,312)); c=[(277,273),(335,284),(392,272)]
    return text(clear(o,c,34,(58,32,24)),'ВОЛЯ','ariblk.ttf',28,c,(190,250,205),(25,14,10),1.5,.98)
def dolg():
    t=act(''); b=(688,760,946,1002); o=lay(base('112'),t,filled(t,b),(688,762,944,1000),(155,14,506,376)); c=[(258,50),(331,42),(404,50)]
    return text(clear(o,[(262,50),(331,43),(400,50)],40,(46,42,40),5.),'ДОЛГ','ariblk.ttf',33,c,(90,205,245),(12,12,12),2,1)
def renegade():
    t=act('_2'); b=(672,343,946,707); o=lay(base('120'),t,filled(t,b),(672,345,944,705),(191,8,469,376)); c=[(240,300),(331,282),(421,300)]
    return text(clear(o,[(237,301),(331,282),(424,301)],38,(24,20,62)),'РЕНЕГАТЫ','georgiab.ttf',31,c,(235,240,245),(10,8,25),1.5,.98)
def monolith():
    c=[(226,286),(333,304),(437,284)]; return text(clear(base('117'),c,46,(28,172,218),4.),'МОНОЛИТ','ariblk.ttf',33,c,(22,18,14),None,0,.97)
def army():
    K=(9,9,9); w=(232,232,232); o=base('118'); top=[(203,56),(326,38),(449,56)]; sub=[(240,99),(326,91),(412,99)]; l=[(206,150),(222,239),(276,317)]; r=[(652-x,y) for x,y in l[::-1]]
    L=[(206,146),(223,243),(284,325)]; R=[(652-x,y) for x,y in L]
    for c,h in(([(197,57),(326,38),(455,57)],40),(sub,25),(L,27),(R,27),([(260,281),(274,297),(290,317)],13)): o=clear(o,c,h,K,1.5)
    o=text(o,'МВС УКРАЇНИ','arialbd.ttf',30,top,w,None,0,.98); o=text(o,'ДЕРЖАВНА','arialbd.ttf',21,sub,w,None,0,.98)
    return text(text(o,'СЛУЖБА','arialbd.ttf',22,l,w),'ОХОРОНИ','arialbd.ttf',22,r,w)
P=dict(ui_icon_news_trx_freedom=freedom,ui_icon_news_trx_dolg=dolg,ui_icon_news_trx_renegade=renegade,ui_icon_news_trx_monolith=monolith,ui_icon_news_trx_army=army)
if __name__=='__main__':
    for k,f in P.items():
        if len(sys.argv)<2 or any(a in k for a in sys.argv[1:]): cv2.imwrite(OUT+k+'.png',f().round().clip(0,255).astype(np.uint8))
