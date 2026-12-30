"""Rebuild the Xidian co-op campaign from its survey. Python 3.10, Windows.

Run from the source checkout: python -X utf8 src/rebuild.py
No Steam client, previous chapter builds, console commands or game writes.
"""
from __future__ import annotations

import argparse
from copy import copy
import gc
import hashlib
import json
import os
from pathlib import Path
import pickle
import shutil
import struct
import sys
import time

import squirrel
from srctools.vpk import VPK

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build'
OUT = WORK / 'release120'
CARDS = ROOT / 'src' / 'xdu' / 'cards'


def save(path, value):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False), encoding='utf8')


def log(*args):
    print(*args, flush=True)


def ensure(test, message):
    if not test:
        raise ValueError(message)


def verify(target):
    """Check the file a player will install, including scripts and NAV pairing."""
    from xdu import chapters, missions, release, map_help, flight_medic
    path = target / 'xd_signal.vpk'
    d = json.loads((target / 'verification.json').read_text('utf8'))
    ensure(d['version'] == missions.VERSION, 'unexpected version')
    ensure(path.stat().st_size == d['vpk_size'] and release.sha(path) == d['sha256'], 'VPK checksum')
    vpk = VPK(str(path))
    files = {f.filename for f in vpk}
    ensure(len(files) == d['entries'] and vpk.verify_all(), 'VPK directory or CRC')
    ensure(len(d['maps']) == len(chapters.CHAPTERS) == d['stages'] == 7, 'chapter count')
    cuts = chapters.CHAPTERS
    ensure([k for ch in cuts for k in ch.sectors] == [s.index for s in chapters.SECTORS],
           'missing, reordered or repeated campus section')
    ensure(all(len(ch.sectors) >= 2 and ch.index in ch.sectors for ch in cuts[:-1])
           and tuple(cuts[-1].sectors) == (15,), 'short chapter or merged finale')
    ensure(d['gas_cans'] == 13 and not d['required_kills'], 'campaign contract')
    ensure(all('materials/vgui/xd_signal_outro.'+ext in files for ext in ('vmt','vtf')), 'missing credits title')
    ensure(b'vgui/xd_signal_outro' in vpk['missions/xd_signal.txt'].read(), 'missing credits reference')
    # The two animated water materials sample the geometry below the
    # surface and independent indoor probes. Check the packed files, too.
    from io import BytesIO
    from srctools.vtf import VTF, VTFFlags
    for name, data in flight_medic.parts():
        ensure(name in files and vpk[name].read() == data, 'rescue officer asset ' + name)
    legend = 'materials/' + map_help.KEY
    stencil = VTF.read(BytesIO(vpk[legend+'.vtf'].read()))
    flags = VTFFlags.EIGHTBITALPHA | VTFFlags.CLAMP_S | VTFFlags.CLAMP_T
    ensure((stencil.width, stencil.height) == (1024, 128) and stencil.flags & flags == flags,
           'key legend alpha or edge clamping')
    ensure(map_help.KEY.encode() in vpk[legend+'.vmt'].read(), 'key legend reference')
    indoor = []
    for suffix, edge in [('',128),('_train',64)]:
        mat = 'xdu/nt_ripple' + suffix
        probe = 'xdu/nt_hall' + suffix
        vmt = vpk['materials/' + mat + '.vmt'].read().decode('ascii')
        ensure(vmt.startswith('"Refract"') and ('"$envmap" "'+probe+'"') in vmt, 'indoor reflection')
        for number in ('','2'):
            ensure(('"$normalmap'+number+'" "'+mat+'"') in vmt and ('"$bumptransform'+number+'"') in vmt, 'wave layer '+mat)
        waves = VTF.read(BytesIO(vpk['materials/' + mat + '.vtf'].read()))
        ensure(waves.flags & VTFFlags.NORMAL and waves.width == waves.height == 256, 'wave normals')
        for ending in ('.vtf','.hdr.vtf'):
            lump = vpk['materials/'+probe+ending].read()
            cube = VTF.read(BytesIO(lump))
            ensure(cube.flags & VTFFlags.ENVMAP and cube.width == cube.height == edge, 'probe faces')
            ensure(cube.mipmap_count == edge.bit_length(), 'probe mip levels')
            indoor.append(hashlib.sha256(lump).digest())
    ensure(len(set(indoor)) == 4, 'duplicate indoor probes')
    scripts = set()
    for ch, row in zip(chapters.CHAPTERS, d['maps']):
        name = ch.name
        ensure(row['name'] == name, 'wrong campaign order')
        scripts.add('scripts/vscripts/relay_' + name + '.nut')
        bsp = vpk['maps/' + name + '.bsp'].read()
        nav = vpk['maps/' + name + '.nav'].read()
        ensure(map_help.KEY.encode() in bsp, name + ' missing key hint')
        for suffix in (f'{ch.index:02}', 'spot', 'bearing', 'goal'):
            chart = 'xdu/scare_chart_' + suffix
            ensure(chart.encode()+b'\x00' in bsp and all('materials/'+chart+ext in files
                   for ext in ('.vmt', '.vtf')), name+' missing paper layer '+suffix)
        if 2 in ch.sectors:
            for suffix in (b'',b'_train'):
                ensure(b'xdu/nt_ripple'+suffix+bytes(1) in bsp, 'pool surface in opening chapter')
        ensure(bsp[:4] == b'VBSP' and len(bsp) == row['bsp'], name + ' BSP')
        # The L4D2 v21 directory stores version, offset, length, fourCC.
        # Use a conservative project budget measured against our native builds.
        info_size=struct.unpack_from('<I',bsp,16+16*6)[0]
        ensure(info_size%72==0 and info_size//72<=12288, name+' material projections')
        first,size=struct.unpack_from('<II',bsp,12+16*14)
        inline=[q[0] for q in struct.iter_unpack('<44xi',bsp[first+48:first+size])]
        ensure(inline and max(inline)<=768, name+' inline model face budget')
        ensure(struct.unpack_from('<4I', nav) == (0xFEEDFACE, 16, 14, len(bsp)), name + ' NAV')
        for ext, data in [('bsp', bsp), ('nav', nav)]:
            ensure(hashlib.sha256(data).hexdigest() == row['sha256'][ext], name + ' ' + ext)
        ensure('materials/vgui/maps/xd_select%d.vtf' % ch.index in files, 'missing menu image')
    scripts.update('scripts/vscripts/'+name for name in missions.DIRECTOR_SCRIPTS)
    ensure({f for f in files if f.endswith('.nut')} == scripts, 'script set')
    ensure(sum(f.endswith('.bsp') for f in files) == sum(f.endswith('.nav') for f in files) == len(chapters.CHAPTERS), 'loose map')
    ensure(not any(f.endswith(('.cfg', '.exe', '.dll', '.bat', '.py', '.pkl')) for f in files), 'unexpected file')
    for key in sorted(scripts):
        code = vpk[key].read().decode('utf8')
        release.check_script(key, code)
        squirrel.compile(code)
    mission = vpk['missions/xd_signal.txt'].read().decode('utf8').replace('\r\n', '\n')
    ensure(mission == missions.mission().replace('\r\n', '\n'), 'mission text')
    log('Read-back OK', len(files), 'files,', len(scripts), 'scripts, SHA256', d['sha256'])
    return d


def campus():
    from xdu import audit, outdoors, planning
    world = outdoors.atlas()
    deck = copy(world)
    deck.boxes = [o for o in world.boxes if o.tier != -1]
    deck.up = deck.upper
    q = audit.surface_map(deck)
    data = audit.public(deck, q)
    save(WORK / 'campus-audit.json', data)
    ensure(not data['errors'] and not data['road_obstructions'], 'campus-audit.json')
    for key in ('lines', 'routes'):
        ensure(not any(test['missed'] for test in data[key].values()), 'missed ' + key)
    log('Uncut campus', len(q['rects']), 'areas,', data['tests'])
    return world, planning.routes(deck, q)


def stages(world, plans):
    import source
    from xdu import assets, chapters, guideboards, missions, release, scenario, sector, visit
    idx = sector.Index(world)
    names = assets.needed(world)
    images = {}
    visit.WORK.mkdir(parents=True, exist_ok=True)
    # Refresh the base even if only a road or a landmark changed.
    frame = visit.campus_chart.render(world, visit.WORK / 'chart.webp')
    (visit.WORK / 'chart_info').write_text(visit.compact(frame), 'utf8')
    base, frame = guideboards.resources(world)
    release.TRIALS.mkdir(parents=True, exist_ok=True)
    for ch in chapters.CHAPTERS:
        s = scenario.assemble(idx, plans[ch.index], stores=True, marks=True)
        images.update(guideboards.install(s, base, frame))
        sector.finish(s)
        source.prepare_models(s)
        names.update(assets.needed(s))
        squirrel.compile(missions.script(s))
        with (release.TRIALS / (ch.name + '.pkl')).open('wb') as f:
            pickle.dump(s, f, protocol=5)
        log(ch.name, len(s.props), 'props,', len(s.boards), 'charts,', round(sum(s.distances)), 'HU')
    # The free walk and the playable cuts share the same architectural palette.
    from xdu import elevations, arcade_depth
    elevations.install(world)
    arcade_depth.install(world)
    names.update(assets.needed(world))
    return names, images


def paint(world, names, images):
    import materials
    from xdu import assets
    tex = materials.make(world.styles, survey=True)
    tex.update(images)
    ensure(not names.difference(tex), 'Missing art ' + str(sorted(names.difference(tex))))
    meta = assets.paint(tex, names, assets.ADDON)
    # Keep prior caches out of both the texture arrays and the shipping file.
    live = {key: meta[key] for key in sorted(names)}
    assets.META.write_text(json.dumps(live, separators=(',', ':')), 'utf8')
    return assets.dimensions()


def levels():
    from xdu import chapters, release
    for ch in chapters.CHAPTERS:
        with (release.TRIALS / (ch.name + '.pkl')).open('rb') as f:
            yield pickle.load(f)


def compile_levels(dims):
    import quickbsp
    from xdu import release, scenario, missions
    missions.install(release.STAGE)
    stats = []
    for s in levels():
        f = release.TRIALS / (s.ch.name + '.bsp')
        counts = quickbsp.build(s, dims, f)
        # The final opaque cuts can adjust the outermost light on a panel.
        # Retain those same brackets in the preview and the release manifest.
        if getattr(s,'bay_report',{}).get('edge_adjustments'):
            with f.with_suffix('.pkl').open('wb') as fp:
                pickle.dump(s, fp, protocol=5)
        nav = scenario.nav(s, f.with_suffix('.nav'), f.stat().st_size)
        ensure(nav['all_goals_reachable'], s.ch.name + ' disconnected')
        ensure(counts['verts'] < 65536, s.ch.name + ' vertices')
        missions.write(s, release.STAGE)
        stats.append(dict(map=s.ch.name, **counts, nav=int(nav['areas'])))
        log(s.ch.name, counts['verts'], 'vertices,', nav['areas'], 'areas')
    save(WORK / 'compile94.json', stats)


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--output', type=Path, default=OUT)
    ap.add_argument('--verify', action='store_true', help='Read back an already produced VPK only')
    ap.add_argument('--no-viewer', action='store_true', help='Skip standalone HTML generation')
    args = ap.parse_args()
    target = args.output.resolve()
    os.chdir(ROOT)
    if args.verify:
        verify(target)
        return
    ensure(__debug__, 'Assertions must be enabled')
    ensure((WORK / 'engine-names.zip').is_file(), 'Missing the name-only string table')
    start = time.monotonic()
    import reflections
    from xdu import release, chapters, visit
    ensure(all((CARDS / f'{i:02}.jpg').is_file() for i in chapters.IDS), 'Missing chapter cards')
    target.mkdir(exist_ok=True, parents=True)
    world, plans = campus()
    names, images = stages(world, plans)
    del plans
    gc.collect()
    dims = paint(world, names, images)
    del images
    gc.collect()
    compile_levels(dims)
    reflections.write(release.STAGE, [c.name for c in chapters.CHAPTERS])
    if not args.no_viewer:
        visit.write(world, levels())
        visit.page(target / 'preview.html')
        visit.routebook(target / '战役地图.html')
        shutil.copyfile(target / '战役地图.html', target / '游玩版路线.html')
    release.release(CARDS, target)
    verify(target)
    log('Done', round(time.monotonic() - start, 1), 's', target)


if __name__ == '__main__':
    main()

