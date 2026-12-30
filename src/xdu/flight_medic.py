"""The 707 rescue officer. Regenerate the kit with tools/build_flight_medic.py."""
from pathlib import Path
from struct import unpack_from
from zipfile import ZipFile

KIT = Path(__file__).with_suffix('.zip')
MODEL = 'models/xdu/rescue/crew707'
MATERIAL = 'models/xdu/rescue/sar'
SHADOW = 'materials/models/xdu/rescue/footprint'
# Floor at the outside edge of the open door, in the aircraft frame.
BOOT = (-6, 29, 41)
VMT = '''"VertexLitGeneric"
{
    "$basetexture" "models/xdu/rescue/sar"
    "$selfillum" "1"
    "$selfillumtint" "[0.79 0.82 0.86]"
    "$model" "1"
}
'''


CONTACT = '''"UnlitGeneric"
{
    "$basetexture" "models/xdu/rescue/footprint"
    "$model" "1"
    "$translucent" "1"
}
'''


def parts():
    with ZipFile(KIT) as kit:
        mdl, vvd, vtx = (kit.read(MODEL + ext) for ext in ('.mdl', '.vvd', '.dx90.vtx'))
        assert mdl[:8] == b'IDST1\0\0\0' and mdl[8:12] == vvd[8:12] == vtx[16:20]
        assert mdl[12:76].split(b'\0')[0].decode() == MODEL[7:] + '.mdl'
        assert unpack_from('<i', mdl, 156)[0] == 11  # weighted skeleton
        count, animations, sequences, table = unpack_from('<4i', mdl, 180)
        assert (count, sequences) == (2, 2)
        # Studio v49 stores one 100-byte descriptor per animation. The
        # second sequence must play the six-second pickup, not its bind pose.
        assert unpack_from('<fii', mdl, animations + 100 + 8) == (30., 0, 181)
        for index in range(sequences):
            x, y, z, X, Y, Z = unpack_from('<6f', mdl, table + index*212 + 32)
            assert -21 <= x < X <= 30 and -16 <= y < Y <= 34
            assert abs(z) < .1 and 51 <= Z <= 58  # floor and hatch
        assert b'brace\0' in mdl and b'signal\0' in mdl
        count = unpack_from('<i', vvd, 16)[0]
        start = unpack_from('<i', vvd, 56)[0]
        assert count > 9000 and vvd[start+15:start+48*count:48].count(2) > 1000
        assert b'footprint\0' in mdl and b'sar\0' in mdl
        texture = kit.read('materials/' + MATERIAL + '.vtf')
        assert texture[:4] == b'VTF\0' and unpack_from('<2H', texture, 16) == (2048, 2048)
        yield MODEL + '.mdl', mdl
        yield MODEL + '.vvd', vvd
        yield MODEL + '.dx90.vtx', vtx
        yield 'materials/' + MATERIAL + '.vtf', texture
        yield 'materials/' + MATERIAL + '.vmt', VMT.encode('ascii')
        yield SHADOW + '.vtf', kit.read(SHADOW + '.vtf')
        yield SHADOW + '.vmt', CONTACT.encode('ascii')


def assets(root):
    for name, data in parts():
        path = root / name
        path.parent.mkdir(exist_ok=True, parents=True)
        path.write_bytes(data)
        yield path
