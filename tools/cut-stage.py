# Look D stage: rebuild the layers from a new hands image with
#   python tools/cut-stage.py <image> stage
# For the dark mode's white gloves on a flat black background:
#   python tools/cut-stage.py <image> stage/dark --white --scope ".t-D.dark"
# For gloves of any colour holding a flat blue sleeve on a flat black background (the dark mode and Red latex):
#   python tools/cut-stage.py <image> stage/dark --blue-sleeve --scope ".t-D.dark"
#   python tools/cut-stage.py <image> stage/red --blue-sleeve --scope ".t-D.dark.red"
# Needs pillow, numpy and scipy. Writes record/back/thumbs/shade.webp and geometry.css.
"""Cut a 'gloved hands holding a blank sleeve' image into stage layers and write their geometry.
usage: cut-stage.py <source image> <output folder> [--white | --blue-sleeve] [--scope SELECTOR]"""
import sys,os,numpy as np
from PIL import Image,ImageFilter
from scipy import ndimage as nd
args=sys.argv[1:]; BLUE="--blue-sleeve" in args; WHITE="--white" in args or BLUE; scope=""
if "--scope" in args: i=args.index("--scope"); scope=args[i+1]+" "; del args[i:i+2]
args=[a for a in args if a not in("--white","--blue-sleeve")]
src,out=args[0],args[1]; os.makedirs(out,exist_ok=True)
img=Image.open(src).convert("RGB"); im=np.asarray(img).astype(np.int16); H,W,_=im.shape; L=im.mean(2)
white=L>235
R_,G_,B_=im[...,0],im[...,1],im[...,2]
if BLUE:  # sleeve: the biggest blue blob; its bounding box is the cover box (thumbs on its front are holes in the blob)
    bm=(B_>120)&(B_-R_>70)&(B_-G_>50); bl,bn=nd.label(bm); bk=int(np.argmax(nd.sum(bm,bl,range(1,bn+1))))+1
    ys,xs=np.where(bl==bk); SY0,SY1,SX0,SX1=int(ys.min()),int(ys.max()),int(xs.min()),int(xs.max())
    blue=nd.binary_fill_holes(bl==bk)
else:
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
if WHITE and not BLUE:  # grow the box to the sleeve's real edges while the line inside the box span is still mostly bright
    def br(sl): return (L[sl]>120).mean()>.6
    for _ in range(40):
        if SY0>0 and br((SY0-1,slice(SX0,SX1+1))): SY0-=1
        else: break
    for _ in range(40):
        if SY1<H-1 and br((SY1+1,slice(SX0,SX1+1))): SY1+=1
        else: break
    for _ in range(40):
        if SX0>0 and br((slice(SY0,SY1+1),SX0-1)): SX0-=1
        else: break
    for _ in range(40):
        if SX1<W-1 and br((slice(SY0,SY1+1),SX1+1)): SX1+=1
        else: break
print(f"image {W}x{H}  sleeve x {SX0}-{SX1} y {SY0}-{SY1}  label centre ({LCX:.0f},{HY:.0f}) r {RX:.0f}x{RY:.0f}")
if WHITE:  # white gloves on flat black: record is geometric, back is a luminance key (see below)
    BG=13.0 if BLUE else 15.0
else:
    bgc=np.median(np.r_[L[:8].ravel(),L[-8:].ravel()])
    cand=(np.abs(L-bgc)<16)&(np.ptp(im,axis=2)<14)
    lb,_=nd.label(cand); border=set(np.unique(np.r_[lb[0],lb[-1],lb[:,0],lb[:,-1]]))-{0}
    subj=nd.binary_opening(~np.isin(lb,list(border)),iterations=1)
if not WHITE: A=np.asarray(Image.fromarray((subj*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.8)))
yy=np.arange(H)[:,None]
def save(a,name):
    Image.fromarray(np.dstack([np.asarray(img),a.astype(np.uint8)]),"RGBA").resize((1000,1000),Image.LANCZOS).save(f"{out}/{name}.webp",quality=84,method=6)
if WHITE:
    # record: anti-aliased disc around the hole; radius = where the rim light ends along rays over the upper half
    Y,X=np.mgrid[0:H,0:W]; pts=[]
    for t in np.radians(np.linspace(190,350,321)):  # rim points: the outermost L>30 pixel on each ray from the hole, above the sleeve
        r=np.arange(20,min(H,W)); py=(HY+np.sin(t)*r).round().astype(int); px=(HX+np.cos(t)*r).round().astype(int)
        ok=(py>=0)&(py<SY0-8)&(px>=0)&(px<W); v=L[py[ok],px[ok]]; hit=np.where(v>30)[0]
        if len(hit) and len(v)-1-hit[-1]>3: pts.append((px[ok][hit[-1]],py[ok][hit[-1]]))
    pts=np.array(pts,float)
    for _ in range(3):  # least-squares circle, dropping outliers (glossy highlights) between passes
        c,*_=np.linalg.lstsq(np.c_[2*pts,np.ones(len(pts))],(pts**2).sum(1),rcond=None)
        CX,CY=c[:2]; RR=float(np.sqrt(c[2]+CX*CX+CY*CY)); res=np.hypot(*(pts-[CX,CY]).T)-RR
        pts=pts[np.abs(res)<max(3,2.5*res.std())]
    print(f"record circle centre ({CX:.1f},{CY:.1f}) radius {RR:.1f} ({len(pts)} rim points, residual std {res.std():.1f})")
    d=np.hypot(X-CX,Y-CY); disc=np.clip((RR+.3-d)/1.2+.5,0,1)
    save(np.where(yy<SY0,disc*255,0),"record")
    # back: luminance key, hard core + soft edge band, colours un-premultiplied against the background
    chroma=im.max(2)-im.min(2)
    if BLUE: core=nd.binary_fill_holes((L>28)|(chroma>22))   # differs from the flat background in luminance or chroma
    else: core=nd.binary_fill_holes(nd.binary_closing(L>45,iterations=3))
    core[:SY0]=False
    cl,cn=nd.label(core); csz=nd.sum(core,cl,range(1,cn+1)); core=np.isin(cl,[i+1 for i,v in enumerate(csz) if v>=2000])
    core=nd.gaussian_filter(core.astype(float),1.5)>.5
    din=nd.distance_transform_edt(core); dout=nd.distance_transform_edt(~core)
    a=np.clip(np.maximum((L-BG)/(60-BG),(chroma-6)/44),0,1) if BLUE else np.clip((L-BG)/(70-BG),0,1)
    band=(din<=1.5)|(dout<=1.5)
    alpha=np.where(core,np.where(din<=1.5,np.maximum(a,.5),1),np.where(dout<=1.5,np.minimum(a,.5),0)); alpha=np.where(band|core,alpha,0)
    alpha[:SY0]=0; backA=alpha
    Fc=np.clip((im-(1-alpha[...,None])*BG)/np.maximum(alpha[...,None],.05),0,255).astype(np.uint8)
    if BLUE:  # the sleeve is replaced by the cover: any blue sliver that escaped it would show, so paint the blue (and its blend with the background) dark
        zone=np.zeros((H,W),bool); zone[SY0-3:SY1+4,SX0-3:SX1+4]=True
        bd=zone&(B_-R_>25)&(B_-G_>15); bd=nd.binary_dilation(bd,iterations=1)&zone; Fc[bd]=(20,20,20)
    Image.fromarray(np.dstack([Fc,(backA*255).round().astype(np.uint8)]),"RGBA").resize((1000,1000),Image.LANCZOS).save(f"{out}/back.webp",quality=84,method=6)
    subj=core
else:
    save(np.where(yy<SY0,A,0),"record")
    back=np.where(yy>=SY0,A,0)
    edge=np.zeros_like(subj); edge[SY0:SY0+6,SX0+4:SX1-3]=True        # record's last rows on the sleeve edge
    save(np.where(edge&(L<200),0,back),"back")
# thumbs: dark glove inside (a little past) the sleeve, lower half only
inside=np.zeros_like(subj); mid=(SY0+SY1)//2
inside[mid:SY1+7,SX0-10:SX1+11]=True
g=6 if WHITE else 2  # the cover sits a hair over the sleeve so no sleeve colour shows at its edge (the white and blue sleeves need more: they are bright against the black)
if BLUE:  # gloves of any colour: the subject inside the sleeve box (a little past its edges) that is not sleeve blue
    inside=np.zeros_like(subj); M=g+3; inside[SY0-M:SY1+M+1,SX0-M:SX1+M+1]=True
    bm=nd.binary_propagation(bm,mask=(B_-R_>30)&(B_-G_>18))   # the sleeve's shadows beside the thumbs are dark blue, still not glove
    nearblue=nd.distance_transform_edt(~bm)
    notblue=core&inside&(nearblue>1.5)
    op=nd.binary_opening(notblue,iterations=4); l3,n3=nd.label(op); ks=[i for i in range(1,n3+1) if (l3==i).sum()>400]
    dark=nd.binary_dilation(np.isin(l3,ks),iterations=4)&notblue                      # opening drops the thin lines along the sleeve edge; grow back to the fingertips
    dark=nd.gaussian_filter(dark.astype(float),1.5)>.5
elif WHITE:  # white gloves: anything in the subject that is not flat sleeve-white
    gg=np.hypot(*np.gradient(nd.gaussian_filter(L,1.5)))
    zone=np.zeros_like(subj); zone[:,:SX0+160]=zone[:,SX1-160:]=True   # the thumbs only reach in from the sides
    dark=nd.binary_fill_holes(nd.binary_closing(((L<230)|(gg>2.5))&subj&inside&zone,iterations=5))
    dark=nd.gaussian_filter(nd.binary_opening(dark,iterations=9).astype(float),2)>.5   # drop the thin sleeve-edge lines, smooth the fingertips
    for ob,band in ((slice(SX0-8,SX0-3),slice(0,SX0+14)),(slice(SX1+4,SX1+9),slice(SX1-13,W))):  # next to the sleeve edge: where the glove outside it is shaded (the gap between the fingers) the edge strip is not part of the thumb
        gap=nd.median_filter(L[:,ob].mean(1),9)<200; gap[:mid]=False; gap[SY1-90:]=False; dark[gap,band]=False   # not further down: the cuff is shaded too
if BLUE: dark&=notblue
lb2,m2=nd.label(dark); keep=[i for i in range(1,m2+1) if (lb2==i).sum()>400]
th=nd.binary_dilation(np.isin(lb2,keep),iterations=1)&inside
tha=np.asarray(Image.fromarray((th*255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.9))).astype(float)
if WHITE: tha=np.minimum(tha,backA*255)    # the outer outline keeps the back layer's soft edge
if BLUE:  # colours within 4 px of the blue are a glove/sleeve blend: take the nearest clean glove colour instead (no blue fringe)
    clean=core&(nearblue>4)&~bm; iy,ix=nd.distance_transform_edt(~clean,return_distances=False,return_indices=True)
    Fc=np.where((nearblue<=4)[...,None],Fc[iy,ix],Fc)
    Image.fromarray(np.dstack([Fc,tha.round().astype(np.uint8)]),"RGBA").resize((1000,1000),Image.LANCZOS).save(f"{out}/thumbs.webp",quality=84,method=6)
else: save(tha,"thumbs")
if BLUE:  # blue sleeve lighting only: under and around the thumbs take the nearest sleeve shade (a lit glove edge would show as a bright rim there)
    s=np.clip(L/np.percentile(L[bm&(np.arange(H)[:,None]>SY0+20)&(np.arange(H)[:,None]<SY1-20)],95)*255,0,255)
    T=nd.binary_dilation(th,iterations=3); iy,ix=nd.distance_transform_edt(~(bm&~T),return_distances=False,return_indices=True); s=np.where(T,s[iy,ix],s)
else: s=np.clip(L/np.percentile(L[SY0+20:SY1-20,SX0+20:SX1-20],95)*255,0,255)
shade=np.full((H,W),255.0)
if BLUE:  # the sleeve's own edge pixels blend with the background: take the shade from 6 px inside and repeat it outwards to the cover's edge
    shade[SY0-g:SY1+g+1,SX0-g:SX1+g+1]=np.pad(s[SY0+6:SY1-5,SX0+6:SX1-5],g+6,mode="edge")
else: shade[SY0:SY1+1,SX0:SX1+1]=s[SY0:SY1+1,SX0:SX1+1]
if not BLUE: shade[th]=255
Image.fromarray(shade.astype(np.uint8)).convert("RGB").resize((1000,1000),Image.LANCZOS).save(f"{out}/shade.webp",quality=84)
pc=lambda v,d: f"{v/d*100:.3f}%"
gs=g-3 if WHITE else g  # the shade stops short of the cover's antialiased edge: there its white would show through the half-transparent backdrop
css=(f"{scope}.stage .cover{{left:{pc(SX0-g,W)};top:{pc(SY0-g,H)};width:{pc(SX1-SX0+1+2*g,W)};height:{pc(SY1-SY0+1+2*g,H)}}}\n"
     f"{scope}.stage .label{{left:{pc(LCX-RX,W)};top:{pc(HY-RY,H)};width:{pc(2*RX,W)};height:{pc(2*RY,H)}}}\n"
     f"{scope}.stage .hole{{left:{pc(HX-7,W)};top:{pc(HY-6,H)};width:{pc(14,W)};height:{pc(12,H)}}}\n"
     # the shade is white outside the sleeve; clip it there, since multiply can't reach the page through the hands' animation
     f"{scope}.stage .shade{{clip-path:inset({pc(SY0-gs,H)} {pc(W-SX1-1-gs,W)} {pc(H-SY1-1-gs,H)} {pc(SX0-gs,W)})}}\n")
open(f"{out}/geometry.css","w").write(css); print(css.strip())
print("thumb blobs",len(keep)); [print(f,os.path.getsize(f"{out}/{f}")//1024,"KB") for f in sorted(os.listdir(out))]
