"""Shared helpers: vanilla sheets, texture ids, scanline and frame removal. Order of use: see CLAUDE.md "Rebuild"."""
import cv2,numpy as np,re,os
from PIL import Image
ROOT=os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)),'../../..')).replace('\\','/')
D=ROOT+'/reference/anomaly-1.5.3/configs/ui/textures_descr/'
DDS=ROOT+'/external/unpacked/textures_ui/textures/ui/'   # textures_ui.db0 unpacked
WORK=ROOT+'/reports/pda-hd/'; os.makedirs(WORK,exist_ok=True); os.chdir(WORK)
def dds(n): return cv2.cvtColor(np.array(Image.open(DDS+n+'.dds').convert('RGBA')),cv2.COLOR_RGBA2BGRA)
S={k:dds(k)[...,:3].copy() for k in('ui_actor_newsmanager_icons','ui_icon_news_trx','ui_actor_achivments','ui_iconstotal')}
def ids(xml,sheet):
    t=re.sub(r'<!--.*?-->','',open(D+xml,encoding='cp1251').read(),flags=re.S)
    b=re.search(r'<file name="ui\\'+sheet+'">(.*?)</file>',t,re.S|re.I).group(1)
    r=[]
    for m in re.finditer(r'<texture ([^>]*)/>',b):
        a=dict(re.findall(r'(\w+)\s*=\s*"([^"]*)"',m[1])); r.append((a['id'],*[int(float(a[k])) for k in('x','y','width','height')]))
    return r
ov=dds('ui_icon_news_trx')[972:1019,166:249,3]>128
def notch(t):
    f=t.astype(np.float32); p=cv2.copyMakeBorder(f,12,12,12,12,cv2.BORDER_REFLECT_101)
    s=np.where(np.arange(p.shape[0])%2,-1.,1.).astype(np.float32)[:,None,None]
    hp=p-cv2.GaussianBlur(p,(1,5),sigmaX=0.1,sigmaY=1.0)
    a=cv2.GaussianBlur(hp*s,(0,0),sigmaX=4,sigmaY=2.2)
    # normalise: response of the high-pass to a pure alternating signal
    k=cv2.getGaussianKernel(5,1.0).ravel(); g=1-(k*[1,-1,1,-1,1]).sum()
    return np.clip(p-a/g*s,0,255)[12:-12,12:-12].astype(np.uint8)
def clean83(t,frame=True):
    if frame:
        m=ov.copy(); m[0]=m[-1]=True; m[:,0]=m[:,-1]=True
        t=cv2.inpaint(t,m.astype(np.uint8)*255,2.5,cv2.INPAINT_TELEA)
    return notch(t)
