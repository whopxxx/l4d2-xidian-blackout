"""Check the installed game's resource names against the compiled campaign.

Only index names are read from the stock archives. All payload data inspected
below is from the newly built mod and its own map/script/material files.
"""
from pathlib import Path
from io import BytesIO
from zipfile import ZipFile
import argparse
import re
import struct
import sys

from srctools.vpk import VPK

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'src'))
from xdu.action_check import lump


def norm(s):
    return s.replace('\\', '/').strip('/').lower()


def material(name):
    name = norm(name).removeprefix('materials/').removesuffix('.vmt')
    return 'materials/' + name + '.vmt'


def catalogue(game):
    tables = sorted(game.glob('*/pak01_dir.vpk'))
    if not tables:
        raise FileNotFoundError('Need the game installation directory.')
    return {norm(x) for archive in tables for x in VPK(str(archive)).filenames()}


def check(pack, game):
    stock = catalogue(game)
    local = VPK(str(pack))
    own = set(map(norm,local.filenames()))
    models, materials, skins, sounds = set(), set(), set(), set()
    placements = 0
    for name in sorted(own):
        if name.endswith('.vmt'):
            for k, v in re.findall(r'"([^"]+)"\s+"([^"]+)"',local[name].read().decode('utf8')):
                k, v = k.lower(), norm(v)
                if k == 'include':
                    materials.add(material(v))
                if k in {'$basetexture', '$basetexture2', '$refracttexture',
                         '$bumpmap', '$normalmap', '$envmapmask', '$envmap',
                         '$detail', '$iris', '$selfillummask', '$lightwarptexture'}:
                    if v in ('env_cubemap','0','1') or v.startswith('_rt_'):
                        continue
                    skins.add('materials/'+v.removeprefix('materials/').removesuffix('.vtf')+'.vtf')
        if name.endswith('.bsp'):
            blob = local[name].read()
            with ZipFile(BytesIO(lump(blob,40))) as files:
                packed = set(map(norm,files.namelist()))
            materials.update(material(n.decode('ascii')) for n in lump(blob,43).split(b'\0') if n)
            game_lump = lump(blob,35)
            n, tag, _, version, _, _ = struct.unpack_from('<i4sHHii',game_lump)
            assert tag == b'prps' and version == 9
            pos = 4 + n*16
            count, = struct.unpack_from('<i',game_lump,pos)
            pos += 4
            for i in range(count):
                s, = struct.unpack_from('<128s',game_lump,pos)
                model = norm(s.split(b'\0',1)[0].decode('ascii'))
                if model in packed:
                    assert {model[:-4]+ext for ext in ('.vvd','.dx90.vtx')} <= packed
                else:
                    models.add(model)
                pos += 128
            leaf_refs, = struct.unpack_from('<i',game_lump,pos)
            pos += 4 + 2*leaf_refs
            placements += struct.unpack_from('<i',game_lump,pos)[0]
            fields = lump(blob,0).decode('utf8')
        elif name.endswith('.nut'):
            fields = local[name].read().decode('utf8')
        else:
            continue
        fields = fields.lower().replace('\\','/')
        models.update(re.findall(r'"(models/[^"\n]+\.mdl)"',fields))
        sounds.update('sound/'+x.removeprefix('sound/') for x in
                      re.findall(r'"[*)#@!<>^}$(?]*([a-z0-9_ /.-]+\.(?:wav|mp3))"', fields))
        materials.update(material(x) for x in re.findall(r'"(?:texture|material|model)"\s*"([^"\n]+\.vmt)"',fields))
    for audio in sounds:
        if '..' not in audio.split('/') and any((p.parent/audio).is_file() for p in game.glob('*/sound')):
            stock.add(audio)
    unresolved = sorted((models | materials | skins | sounds) - stock - own)
    print('Static placements', placements)
    for key, values in [('models',models),('materials',materials),('textures',skins),('audio paths',sounds)]:
        print(key,len(values),'local',len(values & own),'stock',len(values & stock))
    for q in unresolved:
        print('unresolved',q)
    if unresolved:
        raise SystemExit(1)


if __name__ == '__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output',type=Path,default=ROOT/'build'/'release120')
    ap.add_argument('--game-root',type=Path,required=True)
    o=ap.parse_args()
    check(o.output / 'xd_signal.vpk',o.game_root)

