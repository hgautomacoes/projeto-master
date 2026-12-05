"""Logo: upscale (IA) -> master 4K -> PNG sem fundo -> versao web.
uso: logo_pipeline.py <entrada> <saida_base> --modo circulo|rembg|cor [--web 512]
"""
import sys, argparse, numpy as np, cv2
from PIL import Image, ImageFilter, ImageDraw
M='/home/user/models/'
ap=argparse.ArgumentParser();ap.add_argument('src');ap.add_argument('out');ap.add_argument('--modo',default='circulo');ap.add_argument('--web',type=int,default=512);ap.add_argument('--alvo',type=int,default=3840)
a=ap.parse_args()
img=cv2.imread(a.src)
h,w=img.shape[:2]
sr=cv2.dnn_superres.DnnSuperResImpl_create()
if max(h,w)<1000:
    sr.readModel(M+'EDSR_x4.pb'); sr.setModel('edsr',4)
else:
    sr.readModel(M+'FSRCNN_x4.pb'); sr.setModel('fsrcnn',4)
up=sr.upsample(img)
up=cv2.cvtColor(up,cv2.COLOR_BGR2RGB)
im=Image.fromarray(up)
s=a.alvo/max(im.size)
im=im.resize((round(im.width*s),round(im.height*s)),Image.LANCZOS)
im=im.filter(ImageFilter.UnsharpMask(radius=2,percent=60,threshold=2))
W,H=im.size
if a.modo=='circulo':
    arr=np.asarray(im.convert('L')).astype(np.int16)
    mask=arr>60
    bm=int(0.025*W);mask[:bm,:]=False;mask[-bm:,:]=False;mask[:,:bm]=False;mask[:,-bm:]=False
    ys,xs=np.nonzero(mask)
    x0,x1,y0,y1=xs.min(),xs.max(),ys.min(),ys.max()
    cx,cy=(x0+x1)/2,(y0+y1)/2; r=max(x1-x0,y1-y0)/2*1.012+2
    m=Image.new('L',(W,H),0);d=ImageDraw.Draw(m);d.ellipse((cx-r,cy-r,cx+r,cy+r),fill=255)
    m=m.filter(ImageFilter.GaussianBlur(1.5))
    rgba=im.convert('RGBA');rgba.putalpha(m)
elif a.modo=='disco':
    m=Image.new('L',(W,H),0);d=ImageDraw.Draw(m);r=min(W,H)/2-2;d.ellipse((W/2-r,H/2-r,W/2+r,H/2+r),fill=255)
    m=m.filter(ImageFilter.GaussianBlur(1.5));rgba=im.convert('RGBA');rgba.putalpha(m)
elif a.modo=='quadrado':
    m=Image.new('L',(W,H),0);d=ImageDraw.Draw(m);d.rounded_rectangle((0,0,W-1,H-1),radius=int(min(W,H)*0.16),fill=255)
    rgba=im.convert('RGBA');rgba.putalpha(m)
elif a.modo=='branco':
    arr=np.asarray(im.convert('RGB')).astype(np.float32)/255.
    wmin=arr.min(axis=2)
    alpha=np.clip((1-wmin)/0.12,0,1)  # quase branco -> transparente
    # remove fundo branco conectado apenas nas bordas: mantém branco interno via flood fill
    import cv2 as _cv
    bg=(wmin>0.94).astype(np.uint8)
    n,lab=_cv.connectedComponents(bg)
    edge=set(np.unique(np.concatenate([lab[0],lab[-1],lab[:,0],lab[:,-1]])))-{0}
    outside=np.isin(lab,list(edge))
    outside=_cv.dilate(outside.astype(np.uint8),np.ones((5,5),np.uint8))>0
    a2=np.where(outside,alpha,1.0)
    a2=_cv.GaussianBlur(a2,(0,0),1.2)
    rgb=np.clip((arr-(1-a2[...,None]))/np.maximum(a2[...,None],1e-3),0,1)
    rgba=Image.fromarray(np.dstack([rgb*255,a2*255]).astype(np.uint8),'RGBA')
elif a.modo=='preto':
    import cv2 as _cv
    arr=np.asarray(im.convert('RGB')).astype(np.float32)/255.
    vmax=arr.max(axis=2)
    alpha=np.clip(vmax/0.18,0,1)
    alpha=_cv.GaussianBlur(alpha,(0,0),1.0)
    rgb=np.clip(arr/np.maximum(alpha[...,None],1e-3),0,1)
    rgba=Image.fromarray(np.dstack([rgb*255,alpha*255]).astype(np.uint8),'RGBA')
elif a.modo=='rembg':
    from rembg import remove, new_session
    rgba=remove(im,session=new_session('isnet-general-use'),alpha_matting=False)
rgba=rgba.crop(rgba.getbbox())
k=a.alvo/max(rgba.size)
if abs(k-1)>0.01: rgba=rgba.resize((round(rgba.width*k),round(rgba.height*k)),Image.LANCZOS)
rgba.save(a.out+'-4k.png',optimize=True)
web=rgba.copy();web.thumbnail((a.web,a.web),Image.LANCZOS);web.save(a.out+'.png',optimize=True)
print(a.out, rgba.size, web.size)
