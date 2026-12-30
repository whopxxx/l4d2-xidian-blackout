"""A short, transparent key legend independent of the game instructor."""
from PIL import Image, ImageDraw
from srctools.vtf import VTF, ImageFormats, VTFFlags

KEY='xdu/guide/read_map'
SUFFIX='  |  按住 Shift + R 看地图'


def install(s):
    s.ent('env_screenoverlay', *s.start, 70, targetname='xd_map_help',
          OverlayName1=KEY, OverlayTime1=-1)


def legend():
    from materials import label
    im=Image.new('RGBA',(1024,128))
    d=ImageDraw.Draw(im)
    white,amber,blue='#f6f3e7','#ffda89','#57caff'
    d.rounded_rectangle((7,9,1017,123),18,(1,5,8,170))
    d.rounded_rectangle((10,6,1014,117),16,(12,23,29,233),outline='#899895',width=2)
    d.rounded_rectangle((20,28,27,96),3,amber)
    label(d,(104,60),'按住',117,48,white)
    for x,w,k in [(188,174,'Shift'),(430,84,'R')]:
        d.rounded_rectangle((x,26,x+w,103),11,'#96673a')
        d.rounded_rectangle((x,21,x+w,96),11,amber)
        label(d,(x+w//2,55),k,w-18,50,'#172029')
    label(d,(396,58),'+',44,47,white)
    label(d,(650,59),'打开地图',222,50,white)
    d.line((785,28,785,94),'#61747c',width=3)
    d.polygon(((834,30),(860,84),(834,72),(808,84)),white)
    d.polygon(((834,41),(852,75),(834,66),(816,75)),blue)
    label(d,(923,60),'朝向',103,42,blue)
    return im


def assets(root):
    dest=root/'materials'/KEY
    dest.parent.mkdir(parents=True,exist_ok=True)
    flags=(VTFFlags.CLAMP_S|VTFFlags.CLAMP_T|VTFFlags.EIGHTBITALPHA|
           VTFFlags.NO_MIP|VTFFlags.NO_LOD)
    image=legend()
    v=VTF(*image.size,version=(7,2),fmt=ImageFormats.RGBA8888,flags=flags)
    v.get().copy_from(image.tobytes())
    tex=dest.with_suffix('.vtf')
    with tex.open('wb') as file:
        v.save(file)
    mat=dest.with_suffix('.vmt')
    mat.write_text(f'''"UnlitGeneric"
{{
 "$basetexture" "{KEY}"
 "$basetexturetransform" "center 0 0 scale 2.25 10 rotate 0 translate -0.625 -0.075"
 "$translucent" "1"
 "$ignorez" "1"
 "$nolod" "1"
 "$nomip" "1"
}}
''','ascii',newline='\n')
    yield tex
    yield mat
