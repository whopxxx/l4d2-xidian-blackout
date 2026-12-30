"""Texture and light projections shared by the BSP and the walk-through.

Source uses pixel units in texinfo. A rotated wall and its written sign have
to agree on which way is up. Continuous ground textures stay registered to
the survey origin when the same street is seen in another chapter.
"""
from math import sqrt,hypot,floor,ceil
from . import resident_art
from .streets import GROUND,WALLPANELS,LENGTHS,FITTED

X=(1.,0.,0.)
Y=(0.,1.,0.)
Z=(0.,0.,1.)
DOWN=(0.,0.,-1.)
SOUTH=(0.,-1.,0.)
PHYSICAL={'so_diag_north','so_diag_south','so_diag_bookend','so_recess','so_slot','so_bay'}
FLIPPED={'so_shops':515,'so_kitchen':285}
PANELS={'nic_screen':205,'so_utility':516,'so_fascia':982,'scare_tower':116,'so_redwall':392,
        'lv_wave':212,'scare_so_framed':1000,**WALLPANELS,**resident_art.PANELS,'cp_sheet':248,'scare_cp_spiral':204,'scare_cp_memo':116,'scare_cp_tape':116,'scare_cp_tarp':116}
REPEAT={'nt_sole':41,'so_foyer':434,'so_walk':216,'so_blueglass':249,'lv_clay':205,'lv_limestone':256,
        'brick':224,'so_blue_roof':318,'nic_bronze':162,'glazing':294,'silver':158,
        'iron':178,'wood':148,'so_rib':287,'ws_fabric':264,'ws_shade':242,'lv_pv':137,
        'lv_awning':182,'lv_shade':182,'so_bowl':461,'so_pier':242,'so_fold':188}

def dot(a,b):
    return a[0]*b[0]+a[1]*b[1]+a[2]*b[2]
def mul(a,t):return (a[0]*t,a[1]*t,a[2]*t)
def sub(a,b):return (a[0]-b[0],a[1]-b[1],a[2]-b[2])
def cross(a,b):
    return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def length(a):return sqrt(dot(a,a))
def unit(a):return mul(a,1/max(1e-12,length(a)))

def frame(q):
    # Newell sum with an origin near the face, including polygons with
    # collinear first edges and a few shallow non-planar roof returns.
    base=q[0];u=sub(q[1],base)
    x=y=z=0.
    for p in q[2:]:
        v=sub(p,base)
        a,b,c=cross(v,u)
        x+=a;y+=b;z+=c
        u=v
    mag=sqrt(x*x+y*y+z*z)
    if mag<.2:return None
    n=tuple(0. if abs(t)<1e-8 else round(t,9) for t in (x/mag,y/mag,z/mag))
    return n,dot(n,base),mag*.5

def basis(n):
    if abs(n[2])>.999999:return X,SOUTH if n[2]>0 else Y
    u=unit((-n[1],n[0],0.))
    return u,unit(cross(u,n))

def lane_basis(n):
    # Each separator runs along its model's X axis. All six sides can
    # use one of four stock projection frames, including tapered ends.
    # Slight bends in the cable no longer cost an extra record per face.
    if abs(n[2])>abs(n[1]):
        return X,SOUTH if n[2]>0 else Y
    return X,Z if n[1]>0 else DOWN


def project(q,key,n,dims,shift=(0,0)):
    u,v=basis(n)
    w,h=dims
    dx,dy=shift
    fit=False
    primary=False
    if key=='so_concentric':
        from .arena_envelope import axes
        return axes(q,dims,shift)
    if key=='so_bowl':
        # The broad upper edge defines one rolled cladding bay.
        lo=min(dot(p,u) for p in q)
        run=max(.5,max(dot(p,u) for p in q)-lo)
        return [(*(a*w/run for a in u),(-lo*w/run)%w),
                (0.,0.,-h/449,825*h/449)]
    if key=='nt_drain':
        u,v=X,SOUTH
        fit=True
    elif key in ('d7_zip','d7_warp','d7_tread','d7_canvas','d7_twist'):
        return [(*(t*size/stride for t in axis),0.) for axis,size,stride in ((u,w,17.),(v,h,28.))]
    elif key in ('d7_ruck','d7_pocket','d7_tote'):
        # One continuous panel on the face of each sewn article in 707.
        fit=True
    elif key in ('d7_shirt','d7_stripe'):
        return [(*(t*size/27 for t in axis),0.) for axis,size in ((X,w),((0,0,-1),h))]
    elif key=='cw_band':
        fit=True
    elif key.startswith('scare_worn_'):
        u=unit(sub(q[1],q[0]))
        v=unit(cross(u,n))
        fit=True
    elif key in ('nt_rain','scare_nt_sockets','scare_sh_refuge'):
        fit=True
    elif key.startswith('nt_cord'):
        return [(*(t*size/stride for t in a),0.) for a,size,stride
                in zip(lane_basis(n),dims,(22.,3.26))]
    elif key in GROUND and abs(n[2])>.95:
        u,v=X,SOUTH
    elif key.startswith('scare_so_arena'):
        # Four different front-projected strips with a wrapped 11 px seam.
        u=unit(sub(q[1],q[0]))
        v=unit(cross(n,u))
        return [(*a,round(-dot(a,q[0])%256,6)) for a in (u,v)]
    elif key in PHYSICAL:
        # Seven storeys per 1024 pixels. The bitmap starts at the bottom.
        height=146.3*7
        v=Z
        return [(*u,round((-min(dot(p,u) for p in q))%w,6)),(0.,0.,h/height,0.)]
    elif key.startswith('scare_trail_') or key in ('scare_cp_arrow','scare_cp_stain') or key in LENGTHS or key in FITTED or key.startswith(('bike_','scare_bike')):
        fit=True
        if abs(n[2])>.64 or key in LENGTHS:
            u=unit(sub(q[1],q[0]))
            v=unit(cross(u,n))
        if key=='scare_rd_flower':
            u=unit(sub(q[1],q[0]));v=unit(cross(n,u))
        primary=True
    elif key in ('signal__belt','signal__lap'):
        u=unit(sub(q[1],q[0]))
        v=unit(cross(u,n))
        fit=True
    elif key.startswith(('rd_watch','id_abstract','signal__')):
        fit=True
    elif key in ('ms_final','ms_express','egg_cover','ms_carton'):
        fit=True
    elif key in PANELS or key in FLIPPED:
        if key in FLIPPED:v=Z
        fit=True
    if fit:
        rows=[]
        for i,(a,L) in enumerate(((u,w),(v,h))):
            values=[dot(a,p) for p in q]
            lo=min(values)
            extent=max(.25,max(values)-lo)
            cnt=1
            if not i:
                stride=(LENGTHS.get(key) if primary else PANELS.get(key,FLIPPED.get(key)))
                if stride:cnt=max(1,round(extent/stride))
                # A short tail between posts is cut off the roll. Squeezing
                # a full 27 diamonds into a 5 HU gap made it appear solid.
                # Keep intermediate posts and both horizontal rails aligned.
                if key=='scare_rd_wire' and extent<140:extent=stride
            rate=L*cnt/extent
            rows.append((*(round(t*rate,8) for t in a),round((-lo*rate)%L,5)))
        return rows
    stride=GROUND.get(key,REPEAT.get(key,256))
    return [(*(round(t*L/stride,8) for t in a),round((dot(a,(dx,dy,0))*L/stride)%L,5))
            for a,L in ((u,w),(v,h))]

def light(q,n,key):
    # Keep a common basis between adjacent triangles. A road with a 3 km
    # exposure need not have one huge lightmap or a seam at every kerb.
    sides=[]
    for v in (lane_basis(n) if key.startswith('nt_cord') else basis(n)):
        values=[dot(v,p) for p in q]
        lo=min(values);hi=max(values)
        scale=(48 if key in GROUND else 32)
        if key in WALLPANELS:scale=64
        while hi-lo>30*scale:scale*=2
        sides.append((*(round(t/scale,10) for t in v),0.))
    return sides

def clean(poly):
    # Remove repeated points, without changing the order on written signage.
    return tuple(dict.fromkeys(tuple(round(t,4) for t in p) for p in poly))
def pieces(q):
    if len(q)<3:return
    f=frame(q)
    if f is None:return
    n,dist,area=f
    if len(q)>3 and (max(abs(dot(v,n)-dist) for v in q)>.11 or
        any(dot(cross(sub(q[i],q[i-1]),sub(q[i-1],q[i-2])),n)<-.01 for i in range(len(q)))):
        for i in range(1,len(q)-1):
            yield from pieces((q[0],q[i],q[i+1]))
    else:
        yield q,n,dist,area

def extents(verts,axes):
    mn=[];size=[]
    for a in axes:
        vals=[dot(a,p)+a[3] for p in verts]
        mn.append(floor(min(vals)))
        size.append(ceil(max(vals))-mn[-1])
    return mn,size

