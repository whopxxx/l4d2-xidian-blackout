"""The starboard rescue seat. All measurements are relative to the cushion.

The cabin is a full-size cutaway on the same map. Its side hatch looks
out onto the track, so the flare light and the view move with the dolly.
"""
from itertools import islice
from .handgoods import block

SEAT=(1050,-2420,462)


def faces():
    # Recessed sandwich panel, structural ribs and prominent side sill.
    yield from block(-87,18,-26,16,21,65,'iron',{2:'signal__liner'})
    yield from block(-87,-64,-27,115,22,-24,'rb_gasket',{5:'signal__deck'})
    yield from block(-87,-64,63,115,22,67,'iron')
    yield from block(16,17,-24,115,23,-4,'iron')
    yield from block(16,16,-4,115,22,-2,'silver',{2:'signal__caution'})
    yield from block(16,17,57,115,23,65,'iron')
    for x in (-44,-21,15,68):
        yield from block(x-1.8,13,-23,x+1.8,18,62,'rb_gasket')
        yield from block(x-1,12.5,-23,x+1,13,62,'silver',{2:'signal__rib'})
        for z in (-2,18,39,55):
            yield from block(x-.4,12.1,z-.4,x+.4,12.5,z+.4,'silver',only=(2,4,5))
    # Instrument rack & status repeaters on the port side.
    yield from block(-41,4,-14,-24,17,43,'rb_gasket',{2:'signal__panel'})
    for z in (-3,4,21,32,37):
        yield from block(-41,3,z,-24,4,z+.6,'rb_lip')
    for x in (-20,14):
        yield from block(x-1,8,43,x+2,16,48,'iron')
    yield from block(-25,8,46,17,15,49,'rb_gasket',{4:'signal__ice'})
    # Padded frame, cushion and edge piping.
    yield from block(-13,8,-6,13,12,39,'rb_gasket')
    yield from block(-12,6,-4,12,8,38,'iron',{2:'signal__seat'})
    for x in (-12,12):
        yield from block(x-1,4,-4,x+1,10,36,'rb_lip',{2:'signal__piping'})
    yield from block(-13,-14,-5,13,9,0,'rb_gasket',{2:'signal__piping'})
    yield from block(-12,-13,-1,12,9,0,'rb_gasket',{5:'signal__seat'})
    yield from block(-15,-13,-8,15,9,-5,'iron',{2:'signal__rib'})
    for x in (-11,11):
        yield from block(x-1,-2,-24,x+1,8,-8,'silver')
    # Webbing wraps over the shoulders and converges at the release.
    # Vertices follow the existing 707 plush loft. Both belts have a
    # stitched amber edge, visible even in silhouette.
    for side in (-1,1):
        path=[(1.1,-7.25,6.6),(3.8,-6.5,10.8),(6,-4.8,14.3),
              (7.1,-2.6,16.7),(8.4,5.8,20.5)]
        for (u,v,w),(a,b,c) in zip(path,path[1:]):
            l=side*u;r=side*a
            yield ((r-1,b,c),(r+1,b,c),(l+1,v,w),(l-1,v,w)),'signal__belt'
        yield ((side*6,-5.95,8.2),(side*11,-5,-1),(side*9,-4,-1),(side*4,-6.5,7.1))[::side],'signal__belt'
    for x,X,d,D in [(-11,-6,-2,-6.1),(-6,0,-6.1,-7.4),(0,6,-7.4,-6.1),(6,11,-6.1,-2)]:
        yield ((x,d,8.2),(X,D,8.2),(X,D,5.7),(x,d,5.7)),'signal__lap'
    yield from block(-2.3,-7.8,4.8,2.3,-6.75,9.2,'silver',{2:'signal__buckle'})
    # Illuminated call sign above the open hatch, and a grab rail.
    yield from block(17,10,25,49,16,34,'rb_gasket',{2:'signal__707'})
    # A short instrument bracket for the optional 707 rescue patch.
    yield from block(17,10,13,29,12,25,'rb_gasket',{2:'signal__rib'})
    for x in (18,48):
        yield from block(x-1,11,34,x+1,15,58,'silver')
    yield from block(15,3,2,16,5,18,'rb_lip',{2:'signal__piping'})
    for z in (1,18):
        yield from block(14,3,z,17,13,z+1,'iron')


def batch(name):
    i=int(name.rsplit('_',1)[1])*84
    return islice(faces(),i,i+84)


def install(s):
    from .errands import mobile,plush
    origin=tuple(a+b for a,b in zip(s.scavenge['truck'],SEAT))
    plush(s,origin,True)
    for i in range(0,sum(1 for _ in faces()),84):
        mobile(s,'xd_cabin_'+str(i//84),origin,(118,65,68),_detail='handgoods')
    x,y,z=origin
    # The flight patch only appears on a continuous rescue from room 707.
    plate=mobile(s,'xd_patch',(x+23,y+9,z+19),(5,1,5))
    plate.mats[2]='xdu/signal__patch'


def paints():
    from materials import canvas,label
    import random
    rng=random.Random(707)
    yield 'signal__moon',backlight()
    chalk='#f5f6e4'
    warm='#ffce6c'
    mint='#60efd3'
    im,d=canvas('#101f25',512,128)
    d.rounded_rectangle((2,2,509,125),10,outline='#91acac',width=4)
    d.rounded_rectangle((13,13,190,114),6,fill=warm)
    label(d,(101,58),'707',151,86,'#1e2521')
    label(d,(303,60),'已归队',184,56,chalk)
    for i in range(4):
        x=410+i*20
        d.rectangle((x,78-i*14,x+13,96),mint)
    yield 'signal__707',im
    im,d=canvas('#161e23',256,256)
    for r,c in [(120,chalk),(107,'#203a41'),(89,warm),(86,'#1c3840')]:
        d.ellipse((128-r,128-r,128+r,128+r),fill=c)
    label(d,(128,74),'XDU',117,36,chalk)
    label(d,(128,130),'707',166,72,warm)
    label(d,(128,183),'SAR',129,30,chalk)
    yield 'signal__patch',im
    im,d=canvas('#16252c',512,1024)
    for y in range(0,1024,64):
        d.rectangle((0,y,511,y+61),'#203337',outline='#485452',width=2)
        for x in range(24,500,52):
            d.rounded_rectangle((x,y+19,x+31,y+46),4,'#162426',outline='#506369',width=3)
            d.rectangle((x+5,y+26,x+26,y+37),rng.choice((mint,warm,'#3b5150','#102527','#ff6142')))
    d.rounded_rectangle((24,262,488,631),9,'#101617',outline='#4a5d61',width=8)
    label(d,(256,339),'SAR    07',377,75,warm)
    for i in range(6):
        x=62+i*68
        d.rectangle((x,400,x+51,467),mint if i<5 else '#34413d')
    for y in range(281,633,37):
        d.line((31,y,479,y),'#182c29',2)
    for j in range(53):
        y=round(8+rng.random()**2*39)
        d.line((53+8*j,565-y,53+8*j,565+y),mint,width=5)
    yield 'signal__panel',im
    im,d=canvas('#16212a',256,256)
    for z in range(0,256,32):
        d.line((0,z,255,z),'#344652',3)
        for x in range(0,256,12):
            d.line((x,z+5,x+7,z+5),'#586167')
    yield 'signal__seat',im
    im,d=canvas('#19303b',512,512)
    for y in range(26,512,55):
        for x in range(0,512,110):
            x+=y%2*55
            d.polygon(((x-55,y),(x,y-27),(x+55,y),(x,y+27)),outline='#070f17',width=3)
            d.line((x-49,y,x,y+24,x+49,y),'#334855',width=2)
    yield 'signal__liner',im
    im,d=canvas('#181f26',128,256)
    for x in (3,116):
        d.rectangle((x,0,x+8,255),'#ed8834')
        for y in range(0,256,12):
            d.line((x+4,y,x+4,y+5),warm,2)
    for y in range(1,256,4):
        d.line((16,y,111,y),'#394754',1)
    yield 'signal__belt',im
    yield 'signal__lap',im.rotate(90,expand=True)
    im,d=canvas('#344651',128,128)
    d.rounded_rectangle((2,2,126,126),10,'#151c21',outline='#c1ccd0',width=5)
    d.ellipse((16,16,112,112),'#c4381c',outline=warm,width=3)
    label(d,(64,61),'707',77,33,chalk)
    yield 'signal__buckle',im
    im,d=canvas('#232d34',512,64)
    for x in range(-64,512,96):
        d.polygon(((x+35,0),(x+83,0),(x+48,63),(x,63)),warm)
    yield 'signal__caution',im
    for name,base,edge in [('rib','#364653','#677884'),('piping','#ea6135','#ffbd69'),
                           ('ice','#befcff','#70ddfe'),('deck','#13232b','#253238')]:
        im,d=canvas(base,64,64)
        d.rectangle((0,0,63,63),outline=edge,width=3)
        yield 'signal__'+name,im


def backlight():
    """A hazy moon on the far side of the flight path, behind the rotor."""
    import numpy as np
    from PIL import Image
    size=1024
    rng=np.random.default_rng(707)
    def noise(h,w):
        pixels=rng.normal(0,1,(h,w)).astype('float32')
        return np.array(Image.fromarray(pixels).resize((size,size),Image.Resampling.BICUBIC))
    y,x=np.mgrid[-1:1:complex(size),-1:1:complex(size)]
    r=np.hypot(x*1.025,y)
    texture=sum(noise(k,k)/k**.36 for k in (7,14,40,110,300))
    veil=np.clip(.73+.17*noise(16,4)+.08*noise(40,15)+.035*noise(96,48),.34,.99)
    disc=np.clip((.425-r)*160,0,1)*np.clip(.9+.17*texture,.55,1)
    rim=np.exp(-np.abs(.427-r)*34)
    bloom=np.exp(-r*r*2.5)*np.clip((1-r)*3,0,1)
    col=(disc[...,None]*[164,171,155]+rim[...,None]*[40,46,42]+
         bloom[...,None]*[59,118,155])*veil[...,None]
    return Image.fromarray(np.clip(col,0,255).astype('uint8'))
