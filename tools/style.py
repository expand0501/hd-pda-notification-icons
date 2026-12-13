"""Painted look for the item renders, with the colours of the original picture. 2D only, no Blender run."""
import cv2,numpy as np
def kuwahara(f,r):
    """Generalised Kuwahara filter (8 sectors): flat brush strokes, sharp edges. f: float32 BGR."""
    n=2*r+1; y,x=np.mgrid[-r:r+1,-r:r+1].astype(np.float32); an=np.arctan2(y,x); d=np.exp(-(x*x+y*y)/(2*(r*.55)**2))*(x*x+y*y<=r*r+.5)
    num=np.zeros_like(f); den=np.zeros(f.shape[:2],np.float32)
    for k in range(8):
        a=np.abs((an-k*np.pi/4+np.pi)%(2*np.pi)-np.pi); w=d*np.clip(1.2-a/(np.pi/8)*.6,0,1); w[r,r]=d[r,r]/8; w/=w.sum()
        m=cv2.filter2D(f,-1,w,borderType=cv2.BORDER_REFLECT); s=np.clip(cv2.filter2D(f*f,-1,w,borderType=cv2.BORDER_REFLECT)-m*m,0,None).sum(2)
        q=1/(1+(np.sqrt(s)/6)**6); num+=m*q[...,None]; den+=q
    return num/np.maximum(den,1e-12)[...,None]
def lab(i): return cv2.cvtColor((i/255).astype(np.float32),cv2.COLOR_BGR2LAB)
def paint(o,src,mask,tint=.45,pop=1.45,brush=4,ink=.55):
    """o: render (BGR), src: cleaned original picture, mask: item silhouette 0..1. The background goes softer and moves towards the
    colours of the original's border by tint; the item keeps its own hue and gets strokes, contrast and dark contours."""
    h,w=o.shape[:2]; m=cv2.GaussianBlur(mask.astype(np.float32),(0,0),.8)[...,None]; f=o.astype(np.float32)
    # background: fill the item area from around it, then broad strokes
    hole=1-cv2.dilate(mask.astype(np.float32),np.ones((5,5))); g=lambda i:cv2.GaussianBlur(i,(0,0),9)
    fill=np.where(hole[...,None]>.5,f,g(f*hole[...,None])/np.maximum(g(hole),1e-3)[...,None])
    B=lab(cv2.GaussianBlur(kuwahara(fill,3),(0,0),.5)); F=lab(kuwahara(f,brush)); s=lab(src); H,W=s.shape[:2]; e=np.ones((H,W),bool); e[H//5:-H//5,W//7:-W//7]=False
    for c in range(3):
        v=B[...,c]; t=np.median(s[e][:,c]); t=np.clip(t,36,68) if c==0 else t*1.1
        q=v[hole>.5]; k=np.clip(10/(q.std()+1e-3),.8,1.8) if c==0 else 1.1-.3*tint      # texture stays readable, calmer than the item
        B[...,c]=(v-np.median(q))*k+np.median(q)*(1-tint)+t*tint
    d=mask>.5; v=F[...,0]; M,D=v[d].mean(),v[d].std()+1e-3; F[...,0]=(v-M)*np.clip(21/D,1,pop)+M+np.clip(47-M,0,14)*.8; F[...,1:]*=1.3
    L=F[...,0]; L=L+.35*(L-cv2.GaussianBlur(L,(0,0),w/28)); L=L+.8*(L-cv2.GaussianBlur(L,(0,0),1.4))
    k=cv2.GaussianBlur(L,(0,0),1.1)-cv2.GaussianBlur(L,(0,0),2.6); F[...,0]=L*(1-ink*np.clip(-k/7,0,1))
    r=np.clip(cv2.GaussianBlur(mask.astype(np.float32),(0,0),2.2)*(1-m[...,0])*2.2,0,1); B[...,0]*=1-.6*r      # ink line around the item
    y,x=np.mgrid[-1:1:h*1j,-1:1:w*1j]; a=F*m+B*(1-m); a[...,0]=np.clip(a[...,0]*(1-.3*np.clip((x*x+y*y)/2,0,1)**1.3),0,100)
    return (np.clip(cv2.cvtColor(a.astype(np.float32),cv2.COLOR_LAB2BGR),0,1)*255).round().astype(np.uint8)
