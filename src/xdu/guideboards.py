"""One worn sign at the east entry and four optional, player-held papers."""
from pathlib import Path
import json
from PIL import Image,ImageDraw
from source import HIDE,normal
from . import signchart,visit,errands


# A page in front of the predicted camera, including both of its far
# corners, fits inside a standing player's 16 HU horizontal clearance.
# Keep the same angular size, UVs and relative depths for every layer.
PAPER_SCALE=5/16


def paints():
    # An empty centre leaves room numbers and switches readable under the mark.
    im=Image.new('RGBA',(128,128))
    d=ImageDraw.Draw(im)
    for width,color in [(20,'#fff7df'),(11,signchart.PLAYER)]:
        a=(20-width)//2
        d.ellipse((6+a,6+a,122-a,122-a),outline=color,width=width)
    d.ellipse((49,49,79,79),'#fff7df')
    d.ellipse((54,54,74,74),signchart.PLAYER)
    yield 'scare_chart_spot',im
    # The centre rides on the ring. A contrasting, notched arrowhead
    # points up in model space and rotates with the player's eye yaw.
    im=Image.new('RGBA',(128,128))
    d=ImageDraw.Draw(im)
    d.polygon([(64,3),(119,111),(64,93),(9,111)],'#fff7df')
    d.polygon([(64,18),(106,99),(64,85),(22,99)],'#102c46')
    d.polygon([(64,33),(92,87),(64,78),(36,87)],'#29bcff')
    yield 'scare_chart_bearing',im
    # A worn, hollow double stroke. Keep the symbol (and the player's
    # much smaller pin) visible when both marks occupy the same place.
    im=Image.new('RGBA',(256,256))
    d=ImageDraw.Draw(im)
    for a,b,box in [(-85,226,(30,29,231,225)),(215,389,(25,31,228,224)),
                    (36,210,(42,40,220,215)),(224,377,(44,43,216,214))]:
        for inset,c,w in [(0,'#ebdebd',17),(4,'#782e21',9)]:
            l,t,r,v=box
            d.arc((l+inset,t+inset,r-inset,v-inset),a,b,c,w)
    yield 'scare_chart_goal',im
    # The tiny ochre field marks deliberately differ from the full-size
    # white world contours. Their transparent margins share the pin quad.
    im=Image.new('RGBA',(128,128))
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((25,16,102,111),10,(213,207,187,250),outline='#352d23',width=5)
    d.rounded_rectangle((33,23,95,104),6,'#79392c')
    d.rounded_rectangle((55,29,86,41),4,'#e0d7c3')
    for a,b in [(50,86),(86,50)]:d.line((a,54,b,91),'#e0d7c3',7)
    yield 'scare_chart_can',im


def resources(campus=None):
    chart=visit.WORK/'chart.webp'
    info=visit.WORK/'chart_info'
    paper=visit.WORK/'paper_base.webp'
    if not (chart.is_file() and info.is_file() and paper.is_file()) or chart.stat().st_mtime<Path(visit.campus_chart.__file__).stat().st_mtime:
        if campus is None:raise RuntimeError('Campus atlas image is missing.')
        chart.parent.mkdir(exist_ok=True,parents=True)
        frame=visit.campus_chart.render(campus,chart)
        info.write_text(visit.compact(frame),'utf8')
    return Image.open(paper).convert('RGB'),json.loads(info.read_text('utf8'))


def plinth(s):
    if s.chapter!=1:return
    old=s.group,s.tier
    s.group='wayfinding';s.tier=0
    # Beside the entry kit, behind and clear of both tables. Include this
    # before the NAV raster; steel legs should not be ghost objects.
    s.box(6481,2176,-2,6522,2296,5,'stone',structural=True)
    for y in (2194,2278):
        s.box(6493,y-4,5,6501,y+4,128,'iron',structural=True)
        s.box(6489,y-9,5,6505,y+9,13,'silver').visual_only=True
    s.box(6488,2183,22,6504,2289,128,'iron',structural=True)
    s.box(6486,2178,128,6517,2294,132,'silver',structural=True)
    s.group,s.tier=old


def install(s,base,frame):
    old=s.group,s.tier
    s.group='wayfinding';s.tier=0
    from . import orientation
    s.location=orientation.location(s)
    s.print_limits=orientation.extent(s)
    sheet=visit.overlay(s)
    image,project=signchart.paint(sheet,base,frame)
    ox,oy=s.campus_origin
    key='scare_chart_%02d'%s.chapter
    centre=project(ox,oy)
    s.chart=dict(key=key,scale=project.scale,origin=centre,rect=tuple(project.rect),goals=project.goals,labels=project.labels)
    s.boards=[]
    def mount(at,f,side):
        x,y,z=at
        a,b,_=normal(f)
        px,py=project(x+ox,y+oy)
        def plate(lo,hi,h,w,m,*,du=0,dv=0,rim=None):
            X=x-b*du;Y=y+a*du
            xx=(X+a*lo,X+a*hi) if a else (X-w,X+w)
            yy=(Y+b*lo,Y+b*hi) if b else (Y-w,Y+w)
            o=s.box(min(xx),min(yy),z+dv-h,max(xx),max(yy),z+dv+h,rim or HIDE,
                    mode='fit',sides={f:m})
            o.visual_only=True;o.full=True
            return o
        d=side//2
        plate(0,3,d+2,d+2,'wc_metal',rim='iron')
        plate(3,4,d,d,'scare_eastmap')
        # A separate faded municipal chart under the drip edge. No lamp
        # strip. This one receives the same light as the station itself.
        for u in (-41,41):
            for v in (-40,40):
                plate(4,5.1,1.25,1.25,'wc_return',du=u,dv=v,rim='wc_metal')
        s.boards.append(dict(at=tuple(map(float,at)),face=f,pixel=(px,py)))
    if s.chapter==1:
        dx,dy=s.site_offset
        mount((6504+dx,2236+dy,75),1,98)
    # Four reusable local papers. Kept hidden until the owner requests a
    # map. Small name-only BSP brushes, never colliders or USE targets.
    x,y=map(round,s.start)
    from . import courier
    labels,zones=s.location
    tabs={f'xdu/scare_chart_area{s.chapter}_{n}':orientation.tab(name) for n,name in enumerate(labels)}
    for slot in range(4):
        for idx,material in enumerate(tabs):
            o=errands.mobile(s,f'xd_here{slot}_{idx}',(x,y,76),(1,6,1),_handheld=True)
            o.mats[0]=material
        courier.chart_items(s,x,y,slot)
        for tag,dim,mat in [('board',19,key),('spot',1,'scare_chart_spot'),('bearing',1,'scare_chart_bearing'),('goal',2,'scare_chart_goal')]:
            o=errands.mobile(s,'xd_'+tag+str(slot),(x,y,76),(1,dim,dim),_handheld=True)
            o.mats[0]='xdu/'+mat
        if s.chapter==15:
            for i in range(s.scavenge['need']):
                o=errands.mobile(s,f'xd_fold{slot}_{i}',(x,y,76),(1,1,1),_handheld=True)
                o.mats[0]='xdu/scare_chart_can'
    s.group,s.tier=old
    # Build the local brush models at sub-unit precision. Scene.box
    # snaps authored world geometry to whole HU, so shrink after snapping.
    for o in s.boxes:
        if not o.owner or not o.owner.get('_handheld'):continue
        origin=tuple(map(float,o.owner['origin'].split()))
        o.b=tuple(origin[i%3]+(u-origin[i%3])*PAPER_SCALE for i,u in enumerate(o.b))
    images={'xdu/'+key:image,**tabs}
    if s.chapter==1:images['xdu/scare_eastmap']=signchart.paint(sheet,base,frame,outdoor=True)[0]
    return images

