"""Original tileable architectural materials, location lettering, UI and map art."""
from pathlib import Path
import os, math, random
import numpy as np
from PIL import Image,ImageFont,ImageDraw,ImageFilter
from source import mat
from signage import lettering, scoreboard

FONT=os.getenv("XDU_FONT","C:/Windows/Fonts/msyhbd.ttc")
def font(size):
    return ImageFont.truetype(FONT,max(9,int(size)))
def label(draw,pos,t,w,h,color,anchor='mm'):
    from xdu.sign_ink import choose
    f=choose(t,h,font(h))
    fit=min(h,h*w/max(1,draw.textlength(t,font=f)))
    f=choose(t,fit,font(fit))
    draw.text(pos,t,font=f,fill=color,anchor=anchor)
def noisy(im,s=5):
    a=np.array(im,dtype='float32')
    a+=np.random.default_rng(315).normal(0,s,(*a.shape[:2],1))
    return Image.fromarray(np.clip(a,0,255).astype('uint8'))
def canvas(color,w=256,h=256):
    im=Image.new('RGB',(w,h),color)
    return im,ImageDraw.Draw(im)

def age(im,strength=1):
    w,h=im.size
    f=np.asarray(im).astype('float32')
    rng=np.random.default_rng(w+h+93)
    mask=np.zeros((h,w),dtype='float32')
    for sx,sy,amount in [(9,7,21),(56,52,16),(95,9,10),(178,134,8),(377,215,4)]:
        grain=Image.fromarray(rng.random((sy,sx),dtype='float32')-0.5)
        mask+=np.asarray(grain.resize((w,h),Image.Resampling.BICUBIC))*amount
    basin=(np.arange(h)/h)**9
    mask-=basin[:,None]*rng.uniform(3,38,size=(1,w))
    f+=strength*mask[:,:,None]
    f+=rng.normal(0,4,(h,w,1))
    return Image.fromarray(np.clip(f,0,255).astype('uint8'))

def _rainscreen(im,base,rng):
    """Weather the brick, precast and tile walls beneath the window frames."""
    d=ImageDraw.Draw(im)
    rgb=im.getpixel((0,0))
    tone=lambda p:tuple(max(0,min(255,x+p)) for x in rgb)
    if base in ('#b77b69','#b3937c'):
        # Dormitory brick and the narrower glazed facing tiles of the labs.
        a,h=(32,13) if base=='#b77b69' else (29,9)
        for y in range(0,512,h):
            for x in range(-a//2 if y//h%2 else 0,512,a):
                k=rng.randrange(-16,9)
                d.rectangle((x,y,x+a-1,y+h-1),fill=tone(k),outline=tone(-26))
                d.line((x+1,y+1,x+a-2,y+1),fill=tone(k+12))
    else:
        for y in range(0,512,64):
            for x in range(0,512,128):
                d.rectangle((x,y,x+127,y+63),fill=tone(rng.randrange(-12,6)),outline=tone(-40))
                d.line((x+1,y+2,x+126,y+2),fill=tone(13))
                for corner in (x+7,x+120):
                    d.ellipse((corner-1,y+8,corner+1,y+10),fill=tone(-45))
    for y in (0,256):
        for k in range(14):
            x=rng.randrange(0,512)
            for i in range(rng.randint(4,19)):
                v=x+round(rng.gauss(0,4))
                d.line((v,y,v+rng.randrange(-1,2),y+rng.randrange(18,101)),tone(rng.randrange(-58,-13)))
        for j in range(22):
            d.line((0,y+j,511,y+j),tone(int(-62+2.1*j)))
        if base=='#b3937c':
            for x in (0,256):
                # Recessed aluminium jambs and narrow ceramic fins.
                d.rectangle((x+1,y+17,x+32,y+240),fill='#605a55')
                for i in (x+1,x+9,x+17):
                    d.rectangle((i,y+18,i+4,y+239),fill='#b9ae9e')
                    d.line((i,y+18,i,y+239),'#ebe4d1')

def _condenser(d,x,y):
    """Wall brackets, louvres, circular fan guard and exposed line set."""
    d.rectangle((x-3,y+6,x+66,y+48),'#484947')
    d.line((x+64,y+27,x+76,y+27,x+79,y+24,x+79,y-24),'#444847',4)
    d.line((x+63,y+26,x+75,y+26,x+78,y+23,x+78,y-22),'#b6b3a2',2)
    for k in (x+7,x+50):
        d.line((k,y+34,k,y+50,k+4,y+52),'#5e5346',4)
    d.rounded_rectangle((x,y,x+62,y+39),3,'#c7c5b7','#635f5a',2)
    d.line((x+3,y+3,x+59,y+3),'#e7e3d5',2)
    for i in range(15,0,-3):
        d.ellipse((x+20-i,y+20-i,x+20+i,y+20+i),'#404742','#7f8984')
    for j in range(0,360,45):
        a=math.radians(j)
        d.line((x+20,y+20,x+20+math.cos(a)*15,y+20+math.sin(a)*15),'#959b93')
    d.ellipse((x+17,y+17,x+23,y+23),'#afad99')
    d.line((x+40,y+3,x+40,y+37),'#858887')
    for j in range(15,34,3):d.line((x+44,y+j,x+57,y+j),'#858480')
    d.rectangle((x+44,y+7,x+56,y+10),'#466b83')

def _clothes(d,x,y,rng):
    # Cloth hangs behind the balcony railing. Vary folds and hems by bay.
    d.line((x-6,y,x+38,y+2,x+92,y),'#252e30',2)
    for i in (x,x+42):
        h=rng.randrange(40,61)
        c=rng.choice(((122,148,161),(170,170,155),(87,103,119),(102,75,72)))
        darker=tuple(k-29 for k in c)
        d.line((i+16,y+2,i+16,y+7,i+4,y+13,i+31,y+13,i+16,y+7),'#8a8c84',2)
        d.polygon([(i-5,y+24),(i+3,y+13),(i+11,y+11),(i+16,y+16),
                   (i+22,y+11),(i+30,y+13),(i+38,y+25),(i+31,y+30),
                   (i+28,y+26),(i+30,y+h),(i+5,y+h+1),(i+6,y+25),(i+2,y+30)],
                  c,darker)
        for j in (8,15,20):
            d.line((i+j,y+20+rng.randrange(9),i+j+3,y+h-2),darker,rng.choice([1,2]))

def _sill(d,x,y,plant,rng):
    """Backlit kitchen plants and small piles of books."""
    if plant:
        d.polygon([(x-11,y-17),(x+11,y-17),(x+8,y),(x-8,y)],'#493e34')
        d.line((x-12,y-18,x+12,y-18),'#644f42',3)
        for _ in range(9):
            u,v=x+rng.randrange(-18,19),y-rng.randrange(23,54)
            d.line((x,y-17,u,v),'#394738',2)
            sign=1 if x<u else -1
            d.polygon([(u,v),(u+sign*4,v-6),(u+sign*10,v-8),(u+sign*6,v-1)],
                      rng.choice(('#29352f','#414d42','#36433b')))
    else:
        for k in range(rng.randint(2,4)):
            a=x-15+rng.randrange(-3,4)
            d.rectangle((a,y-4-k*6,a+30,y-k*6),rng.choice(('#635047','#313d42','#45585f')))
            d.line((a+3,y-5-k*6,a+28,y-5-k*6),'#908675')

def facade(style):
    base,frame,trim,pitch,glass=style
    im,d=canvas(base,512,512)
    rng=random.Random(sum(glass))
    curtain=base=='#334a61'
    dorm=base=='#b77b69'
    lab=base=='#b3937c'
    family=base=='#aca49a'
    gallery=base=='#a58f7d'
    details=random.Random(sum(glass)+162)
    _rainscreen(im,base,details)
    # Only a warm pane may glow in the offline renderer. Rust, drip stains
    # and noisy concrete used to acquire orange flecks at the ground seam.
    emissive=Image.new('L',im.size,0)
    mark=ImageDraw.Draw(emissive)
    shattered=False
    for y in (0,256):
        for x in range(0,512,pitch):
            l,t,r,b=x+14,y+39,x+pitch-14,y+198
            if curtain:l,t,r,b=x+6,y+11,x+pitch-6,y+227
            if dorm:t+=16;b-=24
            if lab:l+=26;t+=10;b-=10
            if family:t+=9;b-=16
            if gallery:t+=4
            panel='#2e3437' if curtain else '#665e54'
            # Broad lintel shadow and a deeper left reveal.
            d.rectangle((l-7,t-11,r+7,b+21),fill='#504e48')
            d.rectangle((l-4,b+15,r+4,b+27),fill='#67625b')
            d.rectangle((l-7,t-8,r+8,b+7),fill=panel)
            d.rectangle((l-4,t-5,r+4,b+5),fill='#757674' if not curtain else frame)
            d.line((l-4,b+2,r+2,b+2,r+2,t-4),trim,4)
            d.rectangle((l,t,r,b),fill='#131d21')
            count=4 if pitch>150 else 2
            lit=rng.random()<.23
            for i in range(count):
                L=int(l+4+(r-l-3)*i/count); R=int(l+(r-l-3)*(i+1)/count)
                light=lit and rng.random()>.27
                c=rng.choice([(194,142,81),(173,166,113),(113,157,163)]) if light else glass
                if light:mark.rectangle((L,t+5,R,b-5),255)
                value_scale=details.uniform(.76,1.14)
                for k in range(t+5,b-5):
                    grad=(k-t)/(b-t)
                    value=(.49+.51*grad) if light else (.81-.53*grad)*value_scale
                    if not light and k<t+16:value*=.58
                    d.line((L,k,R,k),fill=tuple(int(n*value) for n in c))
                if not light:
                    # A broken skyline reflected at different depths.
                    for u in range(L,R-3,7):
                        v=b-details.randrange(14,37)
                        d.rectangle((u,v,min(u+6,R),b-5),'#213039')
                    if details.random()<.29:
                        d.polygon([(L,t+33),(R,t+14),(R,t+19),(L,t+38)],'#697d83')
                end=t+rng.randint(6,74)
                if rng.random()<.62:
                    for k in range(t+5,end,5):
                        d.line((L,k,R,k),fill='#8f8166' if light else '#374449',width=3)
                if light:
                    d.rectangle((L+5,t+33,R-3,t+37),fill='#eed299')
                    for j in range(2):
                        a=rng.randint(L+3,R-4)
                        d.rectangle((a,b-rng.randint(9,39),a+5,b-3),fill='#332f2b')
                elif rng.random()<.14 and not shattered:
                    shattered=True
                    crack=[(L,t+61),(L+8,t+70),(L+16,t+67),(R-12,t+79),(R-4,t+56),
                           (R,t+78),(R-3,b-35),(R,b-12),(R-20,b-20),(L+19,b-16),(L+9,b-26),(L,b-17)]
                    d.polygon(crack,fill='#0d161b')
                    d.line(crack,'#788180')
                    d.line((L+9,b-26,L+6,b-13,L+9,b-5),'#47565a')
                    d.line((R-12,t+79,R-17,t+83,R-15,t+102),'#768184')
                d.line((L,t+7,L,b-6),fill='#849096')
                d.line((L,b-6,R,b-6),fill='#65747a')
                if (family or dorm) and details.random()<.49:
                    # Drawn fabric curtains, interrupted by a single sash.
                    side=details.choice((-1,1))
                    cols=details.choice(((120,114,103),(96,117,120),(129,105,96)))
                    for j in range(details.randint(13,31)):
                        u=(L+1+j) if side>0 else (R-1-j)
                        val=round(16*math.sin(j*.89)-j*.7)
                        d.line((u,t+29,u,b-9+int(val/5)),tuple(k+val for k in cols))
                    d.line((L,t+30,R,t+30),'#525052',3)
                if family and (x,i,y) in ((0,1,256),(384,0,0),(256,1,0)):
                    _sill(d,(L+R)//2,b-6,not i or x==0,details)
                if lab and (x,i,y) in ((0,1,0),(256,0,0),(256,2,256)):
                    _sill(d,(L+R)//2,b-6,False,details)
            d.rectangle((l,t+47,r,t+51),fill=frame)
            d.line((l,t+52,r,t+52),fill='#131d21',width=2)
            if lab or curtain:
                d.line((l+1,t+46,r-1,t+46),'#a3ada8',2)
                if details.random()<.65:
                    # Tilted transom and shadow behind the propped pane.
                    a=l+int((r-l)/4)*details.choice((0,1,2))
                    W=(r-l)//4
                    d.rectangle((a+1,t+5,a+W-1,t+44),'#121c20')
                    d.polygon([(a+2,t+5),(a+W-2,t+5),(a+W+4,t+34),(a+7,t+34)],
                              '#506976','#b9b8ab')
                    d.line((a+6,t+35,a+W+4,t+35),'#6a787a',3)
            d.rectangle((l-6,b+1,r+6,b+7),fill='#a29f93')
            for k in range(19):
                v=rng.choice((l-4,r+3))+rng.randint(-5,6)
                d.line((v,b+8,v+rng.randint(-2,2),min(y+246,b+rng.randrange(10,73))),
                       fill=panel if k%4==1 else '#78756c')
            d.rectangle((l-5,b+7,r+7,b+13),fill=frame)
            if dorm:
                if (x,y) in ((0,0),(256,256)):_clothes(d,l+6,t+54,details)
                for i in range(l+3,r,12):d.line((i,b-25,i,b+5),fill='#343839',width=3)
                d.line((l-3,b-24,r+2,b-24),fill='#414549',width=4)
                d.line((l-3,b-26,r+2,b-26),fill='#a9aca3')
            if gallery and x==y:_clothes(d,l+89,t+37,details)
            if (dorm or family) and (x//128+y//256)%3==1:
                _condenser(d,l+10,b+6)
        d.rectangle((0,y,511,y+9),fill=frame)
        d.line((0,y+10,511,y+10),fill=trim,width=3)
        d.line((0,y+249,511,y+249),fill=frame,width=2)
        if dorm or family:
            for j,col in enumerate(('#343834','#515351','#6c716a','#9a9f99','#aeb3a8','#888d88','#5a5e57','#434741')):
                d.line((256+j,y,256+j,y+255),col)
            for J in (27,150):
                d.rectangle((254,y+J,265,y+J+5),'#3d413f')
                d.line((254,y+J+1,265,y+J+1),'#969f9b',2)
    # A safety margin for linear filtering and DXT1 chroma quantisation.
    color=np.array(age(im,1.07))
    wall=np.array(emissive)==0
    blue=color[:,:,2]
    blue[wall]=np.maximum(blue[wall],np.ceil(color[:,:,1][wall]*.89)).astype('uint8')
    return Image.fromarray(color)

def field(pool=False):
    im,d=canvas('#184d55' if pool else '#526c39',512,1024)
    if pool:
        for i in range(32,500,52):
            d.line((i,20,i,1004),fill='#519bae',width=12)
            d.line((i,20,i,1004),fill='#173344',width=3)
        return noisy(im)
    for i in range(0,1024,80):d.rectangle((0,i,511,i+38),fill='#577743')
    d.rounded_rectangle((5,5,506,1018),248,outline='#a64c38',width=80)
    for i in range(8,84,10):
        d.rounded_rectangle((i,i,511-i,1023-i),251-i,outline='#fadab1',width=2)
    d.rectangle((104,210,407,813),outline='#f5efdc',width=3)
    d.ellipse((202,459,309,565),outline='#f5efdc',width=3)
    for y,Y in ((210,300),(723,813)):d.rectangle((174,y,337,Y),outline='#f5efdc',width=3)
    d.line((104,512,407,512),fill='#f5efdc',width=3)
    return noisy(im)

def swimlanes():
    """Worn glazed tiles and inlaid turn markers on the drained east pool."""
    im,d=canvas('#5b898b',1024,512)
    rng=random.Random(938)
    for y in range(0,512,10):
        for x in range(0,1024,8):
            k=rng.randint(-9,10)
            d.rectangle((x,y,x+6,y+8),fill=(121+k,164+k,164+k))
    for i in range(10):
        y=round((i+.5)*512/10)
        d.line((53,y,971,y),'#213942',8)
        for x in (53,971):d.line((x,y-17,x,y+17),'#213942',8)
        for x in (0,987):
            d.rectangle((x,y-11,x+36,y+11),'#264a4c')
            label(d,(x+18,y-1),str(i),27,18,'#e1dec1')
    # Tide marks and mineral stains collect in corners and along cracked grout.
    for x,y in [(49,501),(942,36),(768,285)]:
        for _ in range(535):
            u,v=round(rng.gauss(x,58)),round(rng.gauss(y,19))
            d.line((u,v,u+rng.randrange(1,8),v),rng.choice(('#59726c','#4a6562','#879581')))
    return noisy(im,4)

def roadpaint(asphalt):
    """One 256 HU lane marking tile. Wear repeats at the north/south seam."""
    rng=np.random.default_rng(817)
    y,x=np.ogrid[:256,:256]
    def wear(n):
        a=rng.normal(0,1,(n,n)).astype('float32')
        # Wrap the source before interpolation for a continuous worn edge.
        b=Image.fromarray(np.tile(a,(3,3))).resize((768,768),Image.Resampling.BICUBIC)
        return np.asarray(b)[256:512,256:512]
    fine=wear(161)
    grain=wear(43)
    edge=53.75-np.abs(x-127.5)+grain*.82+fine*.33
    mask=np.clip(edge+.9,0,1)
    mask*=np.clip(1.2+fine*.27+grain*.36+wear(9)*.31,0,1)
    color=np.array([211,202,164],dtype='float32')+fine[...,None]*7
    a=np.asarray(asphalt,dtype='float32')
    out=a+mask[...,None]*(color-a)
    return Image.fromarray(np.clip(out,0,255).astype('uint8'))


def stormsky(top):
    # Distant treeline and moonlit storm clouds, generated in the map's colour space.
    w,h=(1024,1024) if top else (2048,512)
    rnd=np.random.default_rng(1941)
    v,u=np.ogrid[:h,:w]
    level=v/h
    f=np.zeros((h,w),dtype='float32')
    for j in range(7):
        grid=rnd.random((5*(2**j),int(5*(2**j)*w/h)),dtype='float32')
        # The four sides meet at a corner in world space. Pad by a full
        # interpolation kernel across that join at each cloud octave.
        if top:
            grain=Image.fromarray(grid-.5).resize((w,h),Image.Resampling.BICUBIC)
        else:
            g=np.pad(grid-.5,((0,0),(2,2)),mode='wrap')
            grain=Image.fromarray(g).resize((w,h),Image.Resampling.BICUBIC,
                                            box=(2,0,g.shape[1]-2,g.shape[0]))
        f+=np.asarray(grain)*(39*(.64**j))
    if not top:
        f=f*np.minimum(level*6,1)+level*28
        f+=np.exp(-((u-1420)**2+(v-152)**2)/4000)*31
    else:
        f*=np.clip(8*np.minimum(np.minimum(v,h-v)/h,np.minimum(u,w-u)/w),0,1)
    color=np.clip(np.array([19,31,45])+f[:,:,None]*np.array([.85,1,1.03]),0,255)
    img=Image.fromarray(color.astype('uint8'))
    if not top:
        d=ImageDraw.Draw(img)
        rand=random.Random(404)
        for j in range(2):
            ridge=[(x,int(445+j*26+19*math.sin(6*math.tau*x/w)+6*math.cos(19*math.tau*x/w)+rand.randrange(13))) for x in range(0,w-1,3)]
            ridge.extend([(w-1,ridge[0][1]),(w,ridge[0][1])])
            d.polygon(ridge+[(w,h),(0,h)],fill=['#293843','#18272f'][j])
        for j in range(45):
            x=rand.randrange(7,w-36);y=rand.randrange(402,490);a=rand.randrange(8,30)
            d.rectangle((x,y,x+a,h),fill='#1d2a33')
            for col in range(x+3,x+a-1,5):
                for row in range(y+3,h,6):
                    if rand.random()<.17:d.rectangle((col,row,col+2,row+2),fill=rand.choice(['#817356','#374854','#596b70']))
            if j%4==0:
                d.line((x+4,y-13,x+4,y),fill='#233140')
                d.ellipse((x+3,y-14,x+5,y-12),fill='#b04027')
    return img

def make(styles,*,survey=False):
    import furniture
    textures=furniture.make()
    textures.update(skyline=stormsky(False),cloudcover=stormsky(True))
    bases={'grass':'#42513e','asphalt':'#3c4347','stone':'#888984','brick':'#6b4b43',
      'plaster':'#d4d1c1','inside':'#e2decd','floor':'#c2bcaa','roof':'#606973','iron':'#334254',
      'silver':'#a6adb0','birch':'#be915d','wood':'#76503a','leaves':'#365f40','leaf2':'#74864b',
      'bark':'#64493a','flower':'#b17974','pond':'#327e85','gold':'#ba8041','deck':'#a06c43',
      'paint':'#f2e1a1','red':'#bc3730','signal':'#f49a44','tube':'#f8f0c5','blue':'#175e7c',
      'black':'#1d252e','sage':'#6a8979','tile':'#96b5be','paper':'#e0decf','seat':'#365673'}
    rng=random.Random(20)
    for name,col in bases.items():
        im,d=canvas(col)
        if name in ('brick','stone','floor','tile','gold','roof','deck','birch','wood'):
            w,h={'brick':(64,32),'tile':(32,32),'gold':(32,64),'deck':(128,16),
                 'wood':(256,64),'birch':(256,64),'roof':(16,256)}.get(name,(128,64))
            for j in range(0,256,h):
                for i in range(-w//2 if (j//h)%2 and name in ('brick','stone','deck') else 0,256,w):
                    d.rectangle((i,j,i+w-1,j+h-1),outline='#585e60' if name=='roof' else '#77746b')
                    d.line((i+1,j+1,i+w-1,j+1),fill='#e1bb72' if name=='gold' else '#c9b996')
            if name in ('wood','birch','deck'):
                for i in range(220):
                    x,y=rng.randrange(256),rng.randrange(256)
                    d.line((x,y,x+rng.randrange(3,60),y),fill='#ae7849')
        if name=='inside':
            d.rectangle((0,174,255,255),fill='#8ca89f')
            d.rectangle((0,171,255,178),fill='#486863')
            d.rectangle((0,238,255,255),fill='#505962')
            d.rectangle((0,0,255,6),fill='#a7aeac')
        if name in ('leaves','leaf2','grass','flower','bark','pond'):
            base=im.getpixel((0,0))
            for i in range(4000):
                x,y=rng.randrange(256),rng.randrange(256)
                c=tuple(max(0,min(255,round(k*rng.uniform(.67,1.38)))) for k in base)
                if name in ('grass','bark','pond'):
                    d.line((x,y,x+(18 if name=='pond' else 1),y+(1 if name=='pond' else 12)),fill=c,width=2)
                else:d.ellipse((x,y,x+rng.randint(2,9),y+rng.randint(4,12)),fill=c)
        if name=='asphalt':
            for i in range(4):
                x,y=rng.randrange(256),rng.randrange(256)
                for j in range(8):
                    a,b=x+rng.randint(-6,6),y+rng.randrange(8)
                    d.line((x,y,a,b),fill='#33373d')
                    x,y=a,b
        textures[name]=age(im,1.35 if name in ('brick','stone','asphalt','inside','floor','iron') else .6) if name not in ('tube','signal') else noisy(im,3)
    textures['roadpaint']=roadpaint(textures['asphalt'])
    for name,style in {
        'campus':('#b3937c','#564d46','#d0bda1',256,(91,132,154)),
        'residence':('#b77b69','#755851','#ebd8bb',128,(136,155,161)),
        'faculty':('#aca49a','#62656f','#e2d9bf',128,(86,135,159)),
        'glazing':('#334a61','#182e3c','#60788c',256,(103,165,189)),
        'windows':('#d9d6c9','#596976','#b8c4c6',256,(112,160,180))}.items():
        textures[name]=facade(style)
    im,d=canvas('#1a2832')
    d.ellipse((4,4,252,252),fill='#131e27',outline='#e9dfc5',width=9)
    for i in range(60):
        a=math.tau*i/60; c,s=math.cos(a),math.sin(a)
        r=88 if not i%5 else 101
        d.line((128+r*c,128+r*s,128+109*c,128+109*s),fill='white',width=5 if not i%5 else 2)
    d.line((80,94,128,128,200,72),fill='white',width=7)
    d.line((128,128,151,202),fill='#ef7244',width=2)
    textures['clock']=im
    im,d=canvas('#b97e49',1024,512)
    for y in range(0,512,16):
        d.rectangle((0,y,1023,y+15),fill=rng.choice(['#c68c57','#bb804d','#c08552']),outline='#a77143')
    for x in (95,929):
        d.ellipse((x-222,33,x+222,479),outline='#ffedbf',width=4)
        d.rectangle((x-70,176,x+70,336),fill='#914930',outline='#fbe1b2',width=4)
        d.ellipse((x-41,214,x+41,296),outline='#ffebbb',width=3)
    d.rectangle((23,22,1001,490),outline='#ffedbf',width=5)
    d.line((512,24,512,487),fill='#ffedbf',width=4)
    d.ellipse((426,170,598,342),fill='#29435a',outline='#fff2c7',width=5)
    label(d,(512,254),'XDU',139,57,'#fce6b7')
    textures['court']=noisy(im)
    im,d=canvas('#e8e5d7',256,128)
    d.rectangle((2,2,253,125),outline='#343942',width=9)
    d.rectangle((84,48,172,122),outline='#d74f2b',width=6)
    textures['hoop']=im
    textures['score']=scoreboard()
    im,d=canvas('#bdc0b8')
    for k in range(0,256,64):
        d.line((0,k,255,k),fill='#818783',width=2)
        d.line((k,0,k,255),fill='#818783',width=2)
        d.line((0,k+2,255,k+2),fill='#e1e1d8')
    for t in range(9,60,4):d.line((10,t,55,t),fill='#828987',width=2)
    textures['ceiling']=noisy(im)
    im,d=canvas('#4e5459')
    for k in range(0,256,32):
        d.line((0,k,255,k),fill='#44484d')
        d.line((k,0,k,255),fill='#363f43')
    textures['carpet']=noisy(im,12)
    im,d=canvas('#374d56',512,256)
    for k in range(3):
        l=8+168*k
        for t in range(7,246):
            d.line((l,t,l+158,t),fill=(184-t//4,211-t//5,223-t//5))
        for x in range(l,l+158,10):
            d.rectangle((x,182+rng.randrange(-29,33),x+10,246),fill='#738a79')
        for j in range(10,99+40*k,12):
            d.rectangle((l,j,l+158,j+8),fill='#8c9996')
            d.line((l,j,l+158,j),fill='#ebedda',width=2)
        for p in [22,130]:d.line((l+p,5,l+p,99+40*k),fill='#656764',width=2)
    textures['blind']=noisy(im,3)
    im,d=canvas('#605d54',512,128)
    for x in range(0,510,24):
        d.rounded_rectangle((x,5,x+20,122),5,fill='#dbd4bf',outline='#76746a',width=3)
        d.line((x+7,12,x+7,117),fill='#f5f1e0',width=3)
    textures['radiator']=noisy(im)
    for n in ('field','pool'):textures[n]=field(n=='pool')
    textures['swimlanes']=swimlanes()
    import districts
    textures.update(districts.exteriors())
    for key,(zh,en) in styles.items():textures[key]=lettering(key,zh,en)
    import arena
    textures.update(arena.textures())
    import omens
    textures.update(omens.textures())
    import finishes
    textures.update(finishes.make())
    import contours
    textures.update(contours.frames())
    import precinct
    import annex
    textures.update(annex.art())
    import xinyuan
    textures.update(xinyuan.door_art())
    import north_shop,lectures,innovation
    textures.update(innovation.art())
    import dining_faces,approach
    textures.update(dining_faces.art())
    textures.update(approach.art())
    import htbrick
    textures.update(htbrick.art())
    textures.update(north_shop.art())
    textures.update(lectures.art())
    import remnants
    remnants.apply(textures)
    import facade_age
    facade_age.apply(textures)
    if not survey:textures['sitemap']=precinct.ground()
    if survey:
        from xdu import living_art,teaching_art,south_art,west_art,road_art,bikes_art,under_art,shelter_art,resident_art,east_art,north_art,campaign_art
        from xdu import (room_art,room_floor,errands,easter_wings,plush,guideboards,dorm_photo,turf,library_walk,court_verge,
                    campus_pipes,service_carts,lane_gate,switchgear,encounters,
                         wallcraft,wall_reveals,mural,basins,trail,dispatch,estate,finishes,dial_depth,tower_view,campus_identity,south_landmarks,campus_passages,living_landmarks,elevations,campus_stage,south_estate,green_returns,door_joinery,entry_works)
        for mod in (room_art,room_floor,errands,easter_wings,plush,guideboards,dorm_photo,turf,library_walk,court_verge,
                    campus_pipes,service_carts,lane_gate,switchgear,encounters,
                    wallcraft,wall_reveals,mural,basins,trail,dispatch,estate,finishes,dial_depth,tower_view,campus_identity,south_landmarks,campus_passages,living_landmarks,elevations,campus_stage,south_estate,green_returns,door_joinery,entry_works,living_art,teaching_art,south_art,west_art,road_art,bikes_art,under_art,shelter_art,resident_art,east_art,north_art,campaign_art):
            for name,im in mod.paints():textures[name]=im
    import lift_finish
    textures.update(lift_finish.art())
    from xdu import landing
    textures.update(landing.art())
    import street_grade
    textures.update(street_grade.finish())
    return {mat(k):v.convert('RGBA' if k.startswith('scare_') else 'RGB') for k,v in textures.items()}

def write_vtf(image,path,ui=False):
    from srctools.vtf import VTF,ImageFormats,VTFFlags
    from xdu import wire_art
    path.parent.mkdir(exist_ok=True,parents=True)
    lettering=path.stem.startswith('scare_')
    flags=(VTFFlags.CLAMP_S|VTFFlags.CLAMP_T) if ui else VTFFlags.EMPTY
    if lettering:flags|=VTFFlags.EIGHTBITALPHA
    fmt=ImageFormats.DXT5 if lettering else ImageFormats.DXT1
    if path.stem in ('nt_ripple','nt_ripple_train'):
        # DXT1 green and red blocks create steps in slow specular highlights.
        flags|=VTFFlags.NORMAL
        fmt=ImageFormats.RGBA8888
    # Old, rectangular wing art can still be encountered in local caches.
    mesh=path.stem in wire_art.MESH and image.width==image.height
    if mesh:flags|=VTFFlags.ANISOTROPIC|VTFFlags.TRILINEAR
    v=VTF(*image.size,version=(7,2),fmt=fmt,flags=flags)
    if mesh:
        # All original mesh rolls are square; srctools allocates the 1x1
        # frame but omits it from the default mip count in VTF 7.2.
        v.mipmap_count=image.width.bit_length()
        for layer,im in enumerate(wire_art.mipmaps(image.convert('RGBA'),path.stem)):
            v.get(mipmap=layer).copy_from(im.tobytes())
    else:
        v.get().copy_from(image.convert('RGBA').tobytes())
    with path.open('wb') as f:v.save(f)

# No game-owned pixels in the archive. Load the installed base textures at run time.
STOCK={
 'lift_leaf0':'metal/offelevdrsa','lift_leaf1':'metal/offelevdrsa',
 'asphalt':'concrete/blacktop_ext_01',
 'floor':'concrete/concrete_floor_02b','ceiling':'tile/ceiling_tile01',
 'stone':'concrete/concrete_ext_08','grass':'nature/ground_grass02','brick':'brick/brick_ext_06',
 'plaster':'plaster/plaster_ext_03',
 'shutters':'metal/metal_corrugated01a',
 'wood':'wood/milflr003','birch':'wood/desk01','roof':'buildings/tar_paper_ext_01',
 'carpet':'carpet/grey02','tile':'tile/urban_tilefloor01b'}
# The base colour stays specific to each district. Detail maps are mounted
# by the game so wood grain and unpolished metal retain their native detail.
GRAIN={'inside':('plaster/plaster_int_03',.48,1.62),
       'iron':('metal/ironmetal01',.62,1.3),'silver':('metal/metal_plate01',.41,2.18),
       'wood':('wood/boardwalks01',.22,1.75),'faculty':('plaster/plaster_int_03',.25,1.8),
       'campus':('plaster/plaster_int_03',.29,1.8),'residence':('plaster/plaster_int_03',.31,1.8),
       'plaster':('concrete/concrete_ext_08',.22,1.1),'tile':('concrete/concrete_floor_02b',.22,1.8),
       'deck':('wood/boardwalks01',.32,1.24),'floor':('concrete/concrete_ext_08',.19,1.75),
       'deskwhite':('tile/urban_countertop01b',.17,2.0),'deskoak':('wood/desk01',.34,1.8)}
def grain(n):
    """Retain the mounted grain at a believable scale, without tinting glass,
    cutout strokes, or signage with concrete."""
    if n in GRAIN:return GRAIN[n]
    if n.startswith('em_'):return ('concrete/concrete_ext_08',.24,1.44)
    if n.startswith('wc_lime_bay'):return ('plaster/plaster_int_03',.14,1.64)
    if n.startswith('ei_'):return ('plaster/plaster_int_03',.14,1.64)
    if n.startswith(('er_','ea_')):return ('plaster/plaster_ext_03',.11,4.18)
    if n.startswith('in_') and n!='in_laminate':return ('tile/urban_countertop01b',.13,2.2)
    if n in ('rd_asphalt','rd_lane'):return ('concrete/blacktop_ext_01',.31,1.4)
    if n in ('rd_shadow','rd_verge','rd_moss','rd_bed','rd_loam'):return ('nature/ground_grass02',.36,1.8)
    if n in ('rd_cast','rd_flag','rd_grey','rd_slab','rd_post','rd_curb','rd_nose','rd_gutter','rd_rough',
        'rd_stage','rd_granite','rd_tile','rd_red','rd_walk','rd_path','rd_pink','rd_court',
        'so_pier','so_walk','ws_step','ws_nose','ws_riser','ws_base','ws_hard'):
        return ('concrete/concrete_ext_08',.26,1.36)
    if n.startswith(('lv_clay','lv_lime','ed_sand','ed_studio','so_diag','so_teacher','so_flat','so_corridor')):
        return ('plaster/plaster_ext_03',.24,3.85)
    if n.startswith(('ed_slat','ed_louvre','lv_shade','lv_pv','so_fins','so_bowl','ws_shed','so_rib','nic_bronze')):
        return ('metal/metal_plate01',.21,1.9)
    return None

def save(textures,directory,*,refresh=None):
    from xdu import wire_art
    for key,im in textures.items():
        p=directory/'materials'/key
        n=p.name.split('__',1)[0]
        surface='concrete'
        if n in ('grass','leaves','leaf2','flower','rd_verge','rd_shadow','rd_moss','rd_loam'):surface='grass'
        elif n.startswith('lift_') or n in ('iron','silver','shutters','gold','locker'):surface='metal'
        elif n=='in_laminate' or n.startswith('xydoor_') or n in ('birch','wood','deck','bark','books','podium','arena_court','arena_fold'):surface='wood'
        elif n.startswith('in_') or n in ('floor','tile','rd_tile','rd_pink','rd_slab','rd_walk'):surface='tile'
        if n in ('nt_bed','nt_wall','nt_stripe','nt_rim','d7_stone','d7_wetfloor','d7_wetwall'):surface='tile'
        if n in ('nt_grate','nt_drain','shift_trench','shift_sump','shift_tread'):surface='metal'
        if n=='nt_sole':surface='rubber'
        if n.startswith('shift_deck'):
            from xdu.room_floor import FINISHES
            kind=FINISHES[int(n[-2:])][2]
            surface='tile' if kind in ('wet','stone','terrazzo') else 'rubber' if kind in ('rubber','vinyl') else 'concrete'
        if n.startswith('wk_'):
            surface=('wood' if n in ('wk_surface0','wk_surface2') else 'rubber' if n=='wk_surface3' else 'metal')
        ui=key.startswith('vgui/')
        shader='UnlitGeneric' if ui or n in ('tube','rd_ice','lift_lamp','signal','radio','power','pc','menu','score','skyline','cloudcover') else 'LightmappedGeneric'
        base=STOCK.get(n,key)
        if refresh is None or refresh(n) or not p.with_suffix('.vtf').is_file():write_vtf(im,p.with_suffix('.vtf'),ui)
        extra='\n "$vertexcolor" "1"\n "$vertexalpha" "1"\n "$ignorez" "1"\n "$nolod" "1"' if ui else ''
        if n.startswith('lift_leaf'):
            # The mounted hospital sheet contains both leaves. Offset one half per door.
            offset='0.5' if n.endswith('1') else '0'
            extra=f'\n "$basetexturetransform" "center 0 0 scale 0.5 1 rotate 0 translate {offset} 0"'
        if grain(n):
            surf,weight,tiling=grain(n)
            extra=f'\n "$detail" "{surf}"\n "$detailscale" "{tiling}"\n "$detailblendfactor" "{weight}"\n "$detailblendmode" "0"'
        if n in ('skyline','cloudcover'):extra='\n "$nofog" "1"\n "$nolod" "1"'
        if n.startswith(('chart','scare_chart_')):
            shader='UnlitGeneric'
            extra='\n "$nolod" "1"'
        if n in ('nt_bed','nt_wall','nt_stripe','nt_rim','d7_stone','d7_wetfloor','d7_wetwall'):surface='tile'
        if n in ('nt_grate','nt_drain','shift_trench','shift_sump','shift_tread'):surface='metal'
        if n=='nt_sole':surface='rubber'
        if n.startswith('shift_deck'):
            from xdu.room_floor import FINISHES
            kind=FINISHES[int(n[-2:])][2]
            surface='tile' if kind in ('wet','stone','terrazzo') else 'rubber' if kind in ('rubber','vinyl') else 'concrete'
        if n.startswith('wk_'):extra='\n "$nolod" "1"'
        if n=='sitemap':extra='\n "$detail" "xdu/asphalt"\n "$detailblendfactor" "0.28"\n "$detailscale" "101"\n "$nolod" "1"'
        if n in ('nt_ripple','nt_ripple_train'):
            # The sump remains visible through both counter-moving wave fields.
            # Keep the probe tied to its own hall while the pump drops the water.
            hall='xdu/nt_hall'+('_train' if n.endswith('_train') else '')
            water='''"Refract"
{
 "$normalmap" "@NORMAL@"
 "$normalmap2" "@NORMAL@"
 "$refractamount" "0.032"
 "$refracttint" "[0.65 0.86 0.89]"
 "$envmap" "@HALL@"
 "$envmaptint" "[0.74 0.83 0.83]"
 "$surfaceprop" "water"
 "$nocull" "1"
 "Proxies"
 {
  "TextureScroll"
  {
   "texturescrollvar" "$bumptransform"
   "texturescrollrate" "0.021"
   "texturescrollangle" "18"
  }
  "TextureScroll"
  {
   "texturescrollvar" "$bumptransform2"
   "texturescrollrate" "0.017"
   "texturescrollangle" "127"
   "texturescale" "1.63"
  }
 }
}
'''
            p.with_suffix('.vmt').write_text(water.replace('@NORMAL@',key).replace('@HALL@',hall))
            continue
        if p.name=='signal__moon':
            extra='\n "$nofog" "1"\n "$additive" "1"\n "$nolod" "1"'
        if n.startswith('scare_'):
            cutoff=wire_art.CUTOFF if n in wire_art.MESH or n=='scare_access_gate' else .20
            # The gate and its wings have real, separate front/back faces.
            # Drawing the far face too creates a second moving interference
            # pattern. A roadside roll is one double-sided facet instead.
            nocull=0 if n in ('scare_access_wing','scare_access_gate') else 1
            extra=f'\n "$alphatest" "1"\n "$alphatestreference" "{cutoff:.2f}"\n "$nocull" "{nocull}"'
        p.with_suffix('.vmt').write_text(f'"{shader}"\n{{\n "$basetexture" "{base}"\n "$surfaceprop" "{surface}"{extra}\n}}\n')


