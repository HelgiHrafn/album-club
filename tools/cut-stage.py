# Look D stage: rebuild the layers from a new hands image with
#   python tools/cut-stage.py <image> stage
# For the dark mode's white gloves on a light grey gradient:
#   python tools/cut-stage.py <image> stage/dark --white --scope ".t-D.dark"
# Needs pillow, numpy and scipy. Writes record/back/thumbs/shade.webp and geometry.css.
"""Cut a 'gloved hands holding a blank sleeve' image into stage layers and write their geometry.
usage: cut-stage.py <source image> <output folder> [--white] [--scope SELECTOR]"""
import sys,os,numpy as np
from PIL import Image,ImageFilter
from scipy import ndimage as nd
args=sys.argv[1:]; WHITE="--white" in args; scope=""
if "--scope" in args: i=args.index("--scope"); scope=args[i+1]+" "; del args[i:i+2]
args=[a for a in args if a!="--white"]
src,out=args[0],args[1]; os.makedirs(out,exist_ok=True)
img=Image.open(src).convert("RGB"); im=np.asarray(img).astype(np.int16); H,W,_=im.shape; L=im.mean(2)
white=L>235
# sleeve: the big white rectangle
rows=np.where(white.sum(1)>W*(0.40 if WHITE else 0.45))[0]; cols=np.where(white.sum(0)>H*0.4)[0]
SY0,SY1,SX0,SX1=int(rows.min()),int(rows.max()),int(cols.min()),int(cols.max())
# label: biggest light blob above the sleeve; hole: small darker blob inside it
lab,n=nd.label(L[:SY0-1]>(235 if WHITE else 215)); k=int(np.argmax(nd.sum(np.ones_like(L[:SY0-1]),lab,range(1,n+1))))+1
ly,lx=np.where(lab==k); LX0,LX1,LY0=lx.min(),lx.max(),ly.min()
sub=L[LY0:SY0-1,LX0:LX1+1]<200; hl,m=nd.label(sub)
blobs=[(np.where(hl==i)) for i in range(1,m+1)]; blobs=[b for b in blobs if 60<len(b[0])<3000 and abs(b[1].mean()+LX0-(LX0+LX1)/2)<20]  # the hole sits on the label's centre line
RX=(LX1-LX0+1)/2; LCX=(LX0+LX1)/2
if blobs: hy,hx=max(blobs,key=lambda b:len(b[0])); HX,HY=hx.mean()+LX0,hy.mean()+LY0; RY=HY-LY0
else: HX,HY=LCX,LY0+RX; RY=RX   # white label has no visible hole: put it at the centre
print(f"image {W}x{H}  sleeve x {SX0}-{SX1} y {SY0}-{SY1}  label centre ({LCX:.0f},{HY:.0f}) r {RX:.0f}x{RY:.0f}")
# background: grey connected to the border
if WHITE:  # the gradient background is fitted with a polynomial, since white gloves' shadows are close to it
    yy,xx=np.mgrid[0:H,0:W]/H
    Ls=nd.gaussian_filter(L,1.5); g=np.hypot(*np.gradient(Ls))
    samp=np.zeros((H,W),bool); samp[:40]=True; samp[:int(H*.55),:40]=samp[:int(H*.55),-40:]=True; samp[:,:60]=True; samp[:,-40:]=True
    samp&=g<2
    def feats(y,x): return np.stack([np.ones_like(y),x,y,x*x,x*y,y*y,x**3,y**3,x*x*y,x*y*y],-1)
    c,*_=np.linalg.lstsq(feats(yy[samp],xx[samp]),L[samp],rcond=None)
    r=Ls-feats(yy,xx)@c
    cand=(np.abs(r)<6)&(g<3)
    lb,_=nd.label(cand); border=set(np.unique(np.r_[lb[0],lb[-1],lb[:,0],lb[:,-1]]))-{0}
    subj=nd.binary_opening(nd.binary_fill_holes(~np.isin(lb,list(border))),iterations=2)
    sl,sn=nd.label(subj); sz=nd.sum(subj,sl,range(1,sn+1)); subj=np.isin(sl,[i+1 for i,v in enumerate(sz) if v>=2000])
else:
    bgc=np.median(np.r_[L[:8].ravel(),L[-8:].ravel()])
    cand=(np.abs(L-bgc)<16)&(np.ptp(im,axis=2)<14)
    lb,_=nd.label(cand); border=set(np.unique(np.r_[lb[0],lb[-1],lb[:,0],lb[:,-1]]))-{0}
    subj=nd.binary_opening(~np.isin(lb,list(border)),iterations=1)
A=np.asarray(Image.fromarray((subj*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
yy=np.arange(H)[:,None]
def save(a,name):
    Image.fromarray(np.dstack([np.asarray(img),a.astype(np.uint8)]),"RGBA").resize((1000,1000),Image.LANCZOS).save(f"{out}/{name}.webp",quality=84,method=6)
save(np.where(yy<SY0,A,0),"record")
back=np.where(yy>=SY0,A,0)
edge=np.zeros_like(subj); edge[SY0:SY0+6,SX0+4:SX1-3]=True        # record's last rows on the sleeve edge
save(np.where(edge&(L<200),0,back),"back")
# thumbs: dark glove inside (a little past) the sleeve, lower half only
inside=np.zeros_like(subj); mid=(SY0+SY1)//2
inside[mid:SY1+7,SX0-10:SX1+11]=True
if WHITE:  # white gloves: anything in the subject that is not flat sleeve-white
    gg=np.hypot(*np.gradient(nd.gaussian_filter(L,1.5)))
    dark=nd.binary_fill_holes(nd.binary_closing(((L<238)|(gg>2.5))&subj&inside,iterations=5))
    dark=nd.gaussian_filter(nd.binary_opening(dark,iterations=4).astype(float),2)>.5   # drop the thin sleeve-edge lines, smooth the fingertips
else: dark=nd.binary_fill_holes(nd.binary_closing((L<150)&inside,iterations=2))
lb2,m2=nd.label(dark); keep=[i for i in range(1,m2+1) if (lb2==i).sum()>400]
th=nd.binary_dilation(np.isin(lb2,keep),iterations=1)&inside
save(np.asarray(Image.fromarray((th*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9))),"thumbs")
s=np.clip(L/np.percentile(L[SY0+20:SY1-20,SX0+20:SX1-20],95)*255,0,255); s[th]=255
shade=np.full((H,W),255.0); shade[SY0:SY1+1,SX0:SX1+1]=s[SY0:SY1+1,SX0:SX1+1]
Image.fromarray(shade.astype(np.uint8)).convert("RGB").resize((1000,1000),Image.LANCZOS).save(f"{out}/shade.webp",quality=84)
pc=lambda v,d: f"{v/d*100:.3f}%"
g=2  # the cover sits a hair over the sleeve so no white edge shows
css=(f"{scope}.stage .cover{{left:{pc(SX0-g,W)};top:{pc(SY0-g,H)};width:{pc(SX1-SX0+1+2*g,W)};height:{pc(SY1-SY0+1+2*g,H)}}}\n"
     f"{scope}.stage .label{{left:{pc(LCX-RX,W)};top:{pc(HY-RY,H)};width:{pc(2*RX,W)};height:{pc(2*RY,H)}}}\n"
     f"{scope}.stage .hole{{left:{pc(HX-7,W)};top:{pc(HY-6,H)};width:{pc(14,W)};height:{pc(12,H)}}}\n"
     # the shade is white outside the sleeve; clip it there, since multiply can't reach the page through the hands' animation
     f"{scope}.stage .shade{{clip-path:inset({pc(SY0-g,H)} {pc(W-SX1-1-g,W)} {pc(H-SY1-1-g,H)} {pc(SX0-g,W)})}}\n")
open(f"{out}/geometry.css","w").write(css); print(css.strip())
print("thumb blobs",len(keep)); [print(f,os.path.getsize(f"{out}/{f}")//1024,"KB") for f in sorted(os.listdir(out))]
