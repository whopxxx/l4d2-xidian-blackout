"""Small, original in-game objects. One closed Source use volume per item.
Only the local render faces are sculpted. No extra invisible walls or props.
"""
from source import HIDE
from math import cos,sin,pi
from .mural import Pen
from materials import label,canvas,age
from PIL import Image,ImageDraw
from random import Random

def paints():
    """A stamped (fictional) camera-ready paper and a partly torn waybill."""
    rng=Random(7074)
    im,d=canvas('#eae6d8',512,680)
    ink='#373533'
    label(d,(114,35),'西安电子科技大学',154,18,ink)
    d.line((36,55,478,55),ink,2)
    label(d,(427,34),'手稿 031',105,16,ink)
    label(d,(256,101),'失联节点的协同定位方法',437,35,ink)
    label(d,(254,150),'张  澄     陈  满     李  岳',386,18,'#454746')
    label(d,(255,178),'通信工程学院    西安    710126',414,14,'#514d49')
    label(d,(53,217),'摘要',39,15,ink)
    def line(x,y,n):
        for i in range(0,n-2,8):
            if rng.random()>.075:
                d.rectangle((x+i,y,x+i+rng.randint(4,6),y+rng.randint(2,4)),rng.choice(['#8c8476','#857f76','#928b80','#585551']))
    line(82,215,390)
    for i in range(1,5):line(40,215+10*i,430 if i<4 else 216)
    d.line((41,279,473,280),'#8d8a80',1)
    label(d,(71,304),'1  引言',76,18,ink)
    for j in range(2):
        x=39+224*j
        for y in range(325 if j==0 else 301,632,11):
            if j==1 and y<440:continue
            line(x,y,rng.randint(88,175) if (y+4*j)%7==3 else 205)
    marks=[(x,y) for x,y in ((283,355),(331,308),(427,335),(377,362),(302,391),(450,406))]
    for i,j in ((0,1),(0,3),(1,3),(1,2),(3,4),(0,4),(3,2),(3,5)):
        d.line([marks[i],marks[j]],'#747678',2)
    for i,(x,y) in enumerate(marks):
        d.ellipse((x-6,y-6,x+6,y+6),'#913c2d' if i==5 else ink)
    label(d,(366,422),'图 1  节点间的连接关系',205,12,ink)
    label(d,(255,651),'—  1  —',80,14,ink)
    stamp=Image.new('RGBA',(169,70))
    sd=ImageDraw.Draw(stamp)
    red='#913130'
    for pad in (3,9):sd.rectangle((pad,pad,168-pad,69-pad),outline=red,width=3 if pad==3 else 2)
    label(sd,(84,32),'已 录 用',133,35,red)
    stamp=stamp.rotate(12,expand=True,resample=Image.Resampling.BICUBIC)
    im.paste(stamp,(265,456),stamp)
    pen=Pen(84,134,74)
    pen.row(7,38,'终稿',55,'#4b5c64',1,4)
    p=pen.age();im.paste(p,(57,488),p)
    d.line((17,339,499,344),'#d1cbb6',2)
    d.polygon([(0,572),(67,679),(0,679)],'#bebaa7')
    yield 'ms_final',age(im,.56)
    im,d=canvas('#a48255',512,244)
    for i in range(1200):
        x,y=rng.randrange(512),rng.randrange(244)
        d.line((x,y,x+rng.randint(1,12),y),rng.choice(['#b58f60','#97744c','#ad885d']))
    for i in range(5):
        d.line((i,0,i,243),'#815b3e')
        d.line((509-i,0,509-i,243),'#8c6748')
    yield 'ms_carton',age(im,.88)
    im,d=canvas('#dcdcca',512,308)
    d.rectangle((3,3,508,302),outline='#b1a696',width=2)
    d.rectangle((20,17,144,53),'#45473f')
    label(d,(83,32),'滞 留 件',106,23,'#eee7cf')
    label(d,(237,34),'北区自提点',164,22,'#45473f')
    label(d,(447,36),'07－16',117,26,ink)
    d.line((17,63,493,63),ink,3)
    label(d,(173,106),'海棠 18 号楼',296,37,ink)
    label(d,(404,97),'707',127,55,ink)
    d.line((22,139,476,139),'#66635b',2)
    label(d,(122,167),'收件人　＊＊澄',205,21,ink)
    for i in range(54):
        x=rng.randrange(84,230);y=rng.randrange(151,178)
        d.line((x,y,x+rng.randrange(3,36),y+2),'#434138',rng.randrange(1,4))
    for i in range(25,330,6):d.line((i,199,i,255),'#383833',rng.randrange(1,6))
    label(d,(171,276),'6 1 0 1   7 0 7 0   3 1',304,19,'#403d35')
    pen=Pen(920,138,96);pen.row(3,55,'未取',65,'#963d2d',0,5)
    p=pen.age();im.paste(p,(349,165),p)
    d.polygon([(0,242),(49,307),(0,307)],'#bbad94')
    yield 'ms_express',age(im,.94)

def block(l,b,z,r,t,h,m,sides=None,only=None):
    faces=[((l,t,h),(l,b,h),(l,b,z),(l,t,z)),
           ((r,b,h),(r,t,h),(r,t,z),(r,b,z)),
           ((l,b,h),(r,b,h),(r,b,z),(l,b,z)),
           ((r,t,h),(l,t,h),(l,t,z),(r,t,z)),
           ((l,b,z),(r,b,z),(r,t,z),(l,t,z)),
           ((l,t,h),(r,t,h),(r,b,h),(l,b,h))]
    for i in range(6) if only is None else only:
        yield faces[i],(sides or {}).get(i,m)

def pages():
    # +Y faces the player. The manuscript is a stack of four loose,
    # slightly misregistered sheets on a card folder, with a steel clip.
    yield from block(-13.8,-1.95,-15.9,13.8,-1.1,15.3,'ms_carton')
    yield from block(11.6,-1.1,-15,13.75,.6,14.8,'ms_carton')
    for x,z,d in [(-.7,-.2,-1.1),(.15,.5,-.58),(-.43,-.14,-.06)]:
        yield from block(x-11.3,d,z-14.25,x+11.3,d+.51,z+13.84,'paper')
    yield from block(-11.3,.45,-14.67,11.43,.94,14.29,'paper',{3:'ms_final'})
    yield from block(-4.0,.95,12.4,4,1.57,15.57,'rb_gasket')
    for j in (-2,2):yield from block(j-.24,1.53,10.05,j+.24,1.9,13.36,'rb_lip')
    yield from block(-2.22,1.54,9.51,2.22,1.93,10.05,'silver')
    yield from block(-4.35,.39,14.71,4.35,1.7,15.61,'iron')
    yield ((11.43,1.03,-9.91),(7.45,1.54,-12.04),(8.24,1.03,-14.62)),'paper'

def boxmail():
    yield from block(-20.8,-15.34,-12,20.8,14.65,10.48,'ms_carton')
    # Two top flaps, brown tape over the seam and one end coming loose.
    for y in (-15.33,.1):
        yield from block(-20.71,y,10.48,20.72,y+14.6,11.43,'ms_carton')
    yield from block(-21,-2.8,11.43,21,2.68,11.84,'wood')
    for x in (-21,20.8):
        yield from block(x,-2.8,4.7,x+.2,2.68,11.7,'wood')
    yield from block(-10.0,14.65,-7.3,16.6,15.16,8.3,'paper',{3:'ms_express'})
    yield from block(-17.5,14.65,-10.22,-13.62,15.28,11.41,'wood')
    yield from block(-17.5,-15.33,11.45,-13.62,14.93,11.98,'wood')
    yield from block(16.97,14.65,-8.48,18.14,15.12,7.43,'ms_carton')
    yield ((16.56,15.24,-4.11),(13.51,15.46,-5.39),(13.05,15.2,-7.29)),'paper'

def book():
    # +X faces out of the self-service slot. Edges and spine remain
    # distinct when the player looks along the counter.
    yield from block(-6,-8,-1.22,5.5,8,1.12,'paper')
    for z in (-1.62,1.14):
        yield from block(-6,-8.5,z,5.98,8.5,z+.4,'egg_cover')
    yield from block(-6,-8.6,-1.5,6,-7.95,1.45,'egg_cover')
    for j in (-.6,.42):
        yield from block(5.51,-7.9,j,5.72,7.71,j+.21,'ms_carton',only=(1,))
    yield from block(4.7,4.1,-.16,6.35,5.76,.24,'rb_red',only=(1,2,3,4,5))

def west_parcel():
    for points,m in boxmail():yield tuple((-y,x,z) for x,y,z in points),m

def webbing(stations,width=1.9,thickness=.45):
    """A closed run of flexible webbing. The cross section follows
    the XZ tangent and keeps the shoulder width along local Y.
    """
    import math
    rings=[]
    for i,(x,y,z) in enumerate(stations):
        l=stations[max(0,i-1)]
        r=stations[min(i+1,len(stations)-1)]
        dx,dz=r[0]-l[0],r[2]-l[2]
        k=thickness/(2*math.hypot(dx,dz))
        rings.append([(x+a*dz*k,y+b*width/2,z-a*dx*k)
                      for a,b in ((1,-1),(1,1),(-1,1),(-1,-1))])
    for a,b in zip(rings,rings[1:]):
        for j in range(4):
            k=(j+1)%4
            # Allow webbing to curve around both shoulders without a
            # non-planar quad at a bend.
            q=(a[j],b[j],b[k],a[k])
            if j%2 and abs(a[j][1]-b[j][1])>.001:
                yield q[:3],'ms_olive'
                yield (q[0],q[2],q[3]),'ms_olive'
            else:yield q,'ms_olive'
    yield tuple(rings[0]),'ms_olive'
    yield tuple(reversed(rings[-1])),'ms_olive'


def harness(toy):
    for sign in (-1,1):
        if toy:
            # The doll faces away from the carrier. Pick up the dark band
            # at both seams below the arms and tuck under the waist.
            high=[(-2,4,13),(-5,5.4,18),(-7,6.2,23),(-10.2,6.4,26.5),(-13.8,6.4,27)]
            low=[(-1,5,3.8),(-5.6,5.7,2),(-9.3,6,3),(-13.8,6,5.4)]
        else:
            high=[(.75,5.8,8.1),(2.4,5.8,10.5),(6.2,6.5,13.9),(9.5,6.5,14.3)]
            low=[(.8,5.8,-6.7),(3.1,5.8,-8.3),(6.4,6.4,-8.8),(10,6.4,-7.6)]
        for path in (high,low):
            yield from webbing([(-x,-y*sign,z) if toy else (x,y*sign,z) for x,y,z in path])


def clipped():
    # The rack sleeve stays at the clock. The smaller, portable file slides
    # into the open lid at the handover. Face -X, exactly as on the road.
    for points,key in pages():
        yield tuple((-y,.706*x,.75*z) for x,y,z in points),key
    # Worn webbing sits behind the file with a brass-coloured retaining clip.
    for side in (-7,7):
        yield from block(-1.5,side-1,11.35,1.3,side+1,11.85,'ms_olive')
    yield from block(-1.7,-9.6,-10,1.8,-8.1,10,'ms_olive')
    yield from block(-1.83,-9.8,-8,-1.7,-7.8,-5.2,'silver')


def faces(name):
    if name.startswith('xd_cabin_'):
        from .aircrew import batch
        return batch(name)
    if name=='xd_lock':
        from . import padlock
        return padlock.faces()
    if name=='xd_aidbox':
        from . import pharmacy
        return pharmacy.faces()
    if name=='xd_carried_mail':
        return ((tuple((x*.61,y*.61,z*.61) for x,y,z in q),key) for q,key in boxmail())
    if name=='xd_packet':return ( (tuple((x*.81,y*.82,z*.84) for x,y,z in q),key) for q,key in clipped() )
    if name in ('xd_folio_straps','xd_mascot_straps'):return harness(name=='xd_mascot_straps')
    return {'xd_paper':pages,'xd_express':west_parcel,'egg_reader':book}[name]()

def detail(o):
    # Preserve the authored interaction volume. Local geometry travels
    # with the book, folder or parcel, including a teammate dropping it.
    o.mats=[HIDE]*6
    o.owner['_detail']='handgoods'

