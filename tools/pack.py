"""Step 3: pack <work>/out into the DXT1 sheet and write the texture description."""
from sheet import *
W,H=2048,4096
def fin3(v):
    w,h=(252,143) if v['w']==332 else (364,364)
    return cv2.resize(fin(v),(w,h),interpolation=cv2.INTER_AREA)
def build():
    at=np.zeros((W*2,W,3),np.uint8); pos={}; G=4
    x=y=0; CW,CH=260,152
    wide=[i for i in L if i[1]['w']==332]; sq=[i for i in L if i[1]['w']!=332]
    def place(k,v,x,y,cw,ch):
        im=fin3(v); h,w=im.shape[:2]
        b=cv2.copyMakeBorder(im,G,ch-h-G,G,cw-w-G,cv2.BORDER_REPLICATE); at[y:y+ch,x:x+cw]=b; pos[k]=(x+G,y+G,w,h)
    cols=W//CW
    for i,(k,v) in enumerate(wide): place(k,v,i%cols*CW,i//cols*CH,CW,CH)
    y0=(len(wide)+cols-1)//cols*CH; C=372; n=W//C
    for i,(k,v) in enumerate(sq): place(k,v,i%n*C,y0+i//n*C,C,C)
    used=y0+(len(sq)+n-1)//n*C; print('used height',used,'cols',cols)
    assert used<=W*2
    return at,pos

def bc1(rgb):
    """DXT1, 4-colour mode, principal axis + least squares refinement."""
    import struct
    h,w=rgb.shape[:2]; px=rgb.reshape(h//4,4,w//4,4,3).transpose(0,2,1,3,4).reshape(-1,16,3).astype(np.float32); out=[]
    q=np.array([31,63,31],np.float32)
    def enc(c): return np.clip(np.rint(c/255*q),0,q).astype(np.int32)
    def dec(c): return np.stack([c[:,0]<<3|c[:,0]>>2,c[:,1]<<2|c[:,1]>>4,c[:,2]<<3|c[:,2]>>2],1).astype(np.float32)
    def v16(c): return c[:,0]<<11|c[:,1]<<5|c[:,2]
    wa=np.array([1,0,2/3,1/3],np.float32)
    for s in range(0,len(px),65536):
        b=px[s:s+65536]; m=b.mean(1,keepdims=True); d=b-m
        ax=np.linalg.eigh(np.einsum('nki,nkj->nij',d,d))[1][:,:,2]; t=np.einsum('nki,ni->nk',d,ax)
        A=m[:,0]+ax*t.max(1)[:,None]; B=m[:,0]+ax*t.min(1)[:,None]
        be=np.full(len(b),np.inf,np.float32); bc0=np.zeros((len(b),3),np.int32); bc1_=bc0.copy(); bi=np.zeros((len(b),16),np.int64)
        for _ in range(8):
            c0,c1=enc(A),enc(B); sw=v16(c0)<v16(c1); c0[sw],c1[sw]=c1[sw].copy(),c0[sw].copy()
            p0,p1=dec(c0),dec(c1); pal=p0[:,None]*wa[None,:,None]+p1[:,None]*(1-wa)[None,:,None]
            e=((b[:,:,None]-pal[:,None])**2).sum(3); e[v16(c0)==v16(c1),:,1:]=np.inf
            i=e.argmin(2); er=e.min(2).sum(1); k=er<be
            be[k]=er[k];bc0[k]=c0[k];bc1_[k]=c1[k];bi[k]=i[k]
            a=wa[i]; g=1-a; aa,gg,ag=(a*a).sum(1),(g*g).sum(1),(a*g).sum(1); det=aa*gg-ag*ag; ok=det>1e-4; det=np.where(ok,det,1)[:,None]
            x=np.einsum('nk,nkc->nc',a,b); y=np.einsum('nk,nkc->nc',g,b)
            A=np.where(ok[:,None],(x*gg[:,None]-y*ag[:,None])/det,p0); B=np.where(ok[:,None],(y*aa[:,None]-x*ag[:,None])/det,p1)
        r=np.zeros(len(b),dtype=[('a','<u2'),('b','<u2'),('i','<u4')]); r['a']=v16(bc0);r['b']=v16(bc1_)
        r['i']=(bi.astype(np.uint32)<<(2*np.arange(16,dtype=np.uint32))).sum(1).astype(np.uint32); out.append(r.tobytes())
    data=b''.join(out)
    # one mip level on purpose: see CLAUDE.md
    hd=b'DDS '+struct.pack('<7I44x',124,0x81007,h,w,len(data),0,1)+struct.pack('<2I4s5I',32,4,b'DXT1',0,0,0,0,0)+struct.pack('<5I',0x1000,0,0,0,0)
    assert len(hd)==128; return hd+data
if __name__=='__main__':
    at,pos=build(); rgb=at[...,::-1]
    src=ROOT+'/mods/hd-pda-notification-icons/src/gamedata/'; f=src+'textures/ui/ui_hdpni_icons.dds'
    open(f,'wb').write(bc1(rgb)); im=Image.open(f); b=np.array(im.convert('RGB')).astype(float)
    print(im.size,os.path.getsize(f),'PSNR %.2f'%(10*np.log10(65025/((b-rgb)[:3700]**2).mean())))
    for k,v in man.items():
        if 'alias' in v: pos[k]=pos[v['alias']]
    t=['<w>','\t<file name="ui\\ui_hdpni_icons">']+['\t\t<texture id="%s" x="%d" y="%d" width="%d" height="%d" />'%(k,*r) for k,r in pos.items()]+['\t</file>','</w>','']
    open(src+'configs/ui/textures_descr/zzzz_hdpni_icons.xml','w',newline='\r\n').write('\n'.join(t)); print(len(pos),'ids')
