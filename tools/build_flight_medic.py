"""Build the original Flight 707 crew member with Valve's L4D2 studiomdl.

The campaign ships the result, like the glazing kit. Rebuilding the mesh
requires only the Authoring Tools compiler, with all output in build/.
Lengths are Hammer units. Local +Y looks out of the open cabin door.
"""
from __future__ import annotations

import argparse
from dataclasses import dataclass
from math import cos, sin, pi
from pathlib import Path
import struct
import subprocess
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

import numpy as np
from numba import njit
from PIL import Image, ImageDraw, ImageFont
from scipy.spatial.transform import Rotation
from scipy.ndimage import gaussian_filter

ROOT = Path(__file__).resolve().parents[1]
WORK = ROOT / 'build/flight_medic'
BUNDLE = ROOT / 'src/xdu/flight_medic.zip'
STEM = 'xdu/rescue/crew707'
TEX = 'models/xdu/rescue/sar'
# First frame, rest pose, rig hierarchy. The kneeling leg and planted
# boot stay fixed in aircraft space as he leans over his left knee.
PIVOTS = {
    'floor': (None, (0, 0, 0)),
    'waist': ('floor', (0, 0, 20.6)),
    'spine': ('waist', (.1, 1.7, 29)),
    'head': ('spine', (.4, 4.1, 40.1)),
    'bicep': ('spine', (8.45, 3.0, 37)),
    'elbow': ('bicep', (18.45, 10.6, 35.65)),
    'carpus': ('elbow', (18.1, 16, 45.28)),
    'fingers': ('carpus', (18.25, 17.25, 48.95)),
    'support': ('spine', (-7.85, 4.2, 36.1)),
    'brace': ('support', (-12.8, 10.7, 26.8)),
    'grip': ('brace', (-10.45, 19.5, 20.0)),
}
POS = {n: np.array(p, float) for n, (_, p) in PIVOTS.items()}
IDS = {n: i for i, n in enumerate(PIVOTS)}


def norm(a):
    return a / np.maximum(1e-10, np.linalg.norm(a, axis=-1, keepdims=True))


def blend(parent, child, t):
    t = np.clip(t, 0., 1.)
    if t < .002:
        return parent
    if t > .998:
        return child
    return ((parent, 1-t), (child, t))


def across(a, b, pivot, delta=2):
    i, j = POS[a], POS[b]
    axis = norm(j-i)
    return lambda p: blend(a, b, .5+np.dot(p-pivot, axis)/(delta*2))


def polar(x, power):
    return np.sign(x) * np.abs(x)**power


@dataclass
class Patch:
    xyz: np.ndarray
    normal: np.ndarray
    fabric: str
    skin: list
    mark: str = ''
    index: int = 0
    uv: np.ndarray | None = None


class Tailor:
    def __init__(self):
        self.patches = []

    def surface(self, xyz, mat, bone, closed=True, mark=''):
        p = np.asarray(xyz, float)
        u = np.gradient(p, axis=1)
        if closed:
            u[:, 0] = u[:, -1] = p[:, 1] - p[:, -2]
        v = np.gradient(p, axis=0)
        normal = norm(np.cross(u, v))
        assert np.isfinite(p).all() and np.linalg.norm(normal, axis=2).min() > .95
        skin = [bone(q) if callable(bone) else bone for q in p.reshape(-1, 3)]
        self.patches.append(Patch(p, normal, mat, skin, mark))

    def loft(self, rows, mat, bone, n=18, power=1., folds=0., transform=None):
        """Horizontal cross-sections, from the hem up to the collar."""
        a = np.linspace(-pi, pi, n+1)
        ring = []
        for k, (x, y, z, w, d) in enumerate(rows):
            f = 1 + folds*(.56*np.sin(5*a+k*.85)+.44*np.cos(8*a-1.55*k))
            # Clockwise progression as seen from the interior. The front
            # seam of the uniform stays at the centre of the UV island.
            u = x-w*f*polar(np.sin(a), power)
            v = y+d*f*polar(np.cos(a), power)
            h = z+folds*4.6*np.cos(3*a+1.4*k)
            ring.append(np.stack((u, v, h), -1))
        p = np.array(ring)
        if transform is not None:
            p = transform(p)
        self.surface(p, mat, bone)

    def oval(self, pos, radii, mat, bone, n=12, steps=7, power=1., rot=None):
        x, y, z = pos
        w, d, h = radii
        rows = [(x, y, z+h*polar(sin(t), power), w*cos(t)**power, d*cos(t)**power)
                for t in np.linspace(-1.55, 1.55, steps)]
        self.loft(rows, mat, bone, n, power, transform=(
            (lambda p: (p-pos)@Rotation.from_euler('xyz', rot, degrees=True).as_matrix().T+pos)
            if rot is not None else None))

    def tube(self, points, sizes, mat, bone, n=12, power=1., folds=0., normal=(0, 1, 0)):
        """Parallel transported elliptic rings along a bent sleeve or cable."""
        c = np.array(points, float)
        a = np.linspace(-pi, pi, n+1)
        if np.isscalar(sizes):
            sizes = [sizes]*len(c)
        assert len(c) == len(sizes)
        t = norm(np.gradient(c, axis=0))
        u = np.cross(normal, t[0])
        if np.linalg.norm(u) < .01:
            u = np.cross((1, 0, 0), t[0])
        rows = []
        for k, (p, axis, r) in enumerate(zip(c, t, sizes)):
            u = norm(u-np.dot(u, axis)*axis)
            v = np.cross(axis, u)
            w, d = (r, r) if np.isscalar(r) else r
            f = 1+folds*(np.cos(4*a+.85*k)+.55*np.cos(7*a-1.43*k))
            h = folds*4*np.sin(3*a+1.7*k)
            rows.append(p - np.outer(w*f*polar(np.sin(a), power), u)
                        + np.outer(d*f*polar(np.cos(a), power), v)+np.outer(h, axis))
        self.surface(rows, mat, bone)

    def band(self, start, end, r, mat, bone, n=12, **kw):
        a, b = np.array(start), np.array(end)
        c = b-a
        self.tube([a, a+c*.12, b-c*.12, b], [r*.93, r, r, r*.94], mat, bone, n, **kw)

    def sticker(self, c, size, code, bone, angle=0):
        w, h = size
        right = np.array((-cos(angle), sin(angle), 0))
        up = np.array((0., 0., 1.))
        self.surface([[c+right*(w*u)+up*(h*v) for u in (-.5, .5)]
                      for v in (-.5, .5)], 'ink', bone, False, code)


def legs(m):
    """A three-point stance. Left foot forward, right knee on the deck."""
    root = 'floor'
    # Planted boot. Heel, welt, toe cap and stitched ankle guards.
    m.loft([(-9.4,14.7,.03,2.2,5.15), (-9.4,14.7,.55,2.31,5.45),
            (-9.4,14.7,1.1,2.32,5.38)], 'rubber', root, 16, .57)
    m.loft([(-9.4,14.7,1.,2.24,5.3), (-9.4,14.7,2.,2.21,5.25),
            (-9.4,14.35,2.5,2.1,4.86), (-9.4,13.15,3.15,1.95,3.54),
            (-9.4,12.6,4.7,1.93,2.57), (-9.35,12.8,6.9,2.13,2.51)],
           'boot', root, 18, .72)
    for i in range(4):
        z = 3.2+i*.68
        m.tube([(-10.6,15.35,z), (-9.4,15.8,z+.3), (-8.25,15.3,z)], .105, 'binding', root, 6)
    m.loft([(-9.4,12.7,5.3,2,2.4), (-9.5,12.9,5.95,2.28,2.66),
            (-9.45,13,6.36,2.12,2.5), (-9.5,13.2,7.22,2.61,3),
            (-9.38,13.55,8,2.32,2.69), (-9.29,13.62,8.6,2.67,2.8),
            (-9.25,14.15,10.8,2.64,3.1), (-9.2,15.2,13.4,2.76,3.06),
            (-9.1,15.65,15,2.46,2.62), (-9.22,16.3,17.25,2.94,3.0)],
           'pants', root, 16, folds=.041)
    m.tube([(-9.27,14.55,11.3),(-9.22,14.92,12.25)],
           [(2.71,3.11),(2.77,3.12)],'web',root,16)
    # The shin of the other leg is horizontal. Boot toe points down.
    m.oval((6.6,-9.35,4.6), (2.4,3,4.55), 'boot', root, 16, power=.65)
    m.oval((6.6,-11.7,4.61), (2.47,.7,4.61), 'rubber', root, 16, power=.56)
    m.tube([(6.6,-10,5.9),(6.8,-7,5.65),(6.67,-5.1,5.67),(6.7,-3.9,5.37),
            (6.95,-2.8,5.08),(7.15,-1.4,4.9),(7.6,1.3,4.54),
            (7.85,3.6,4.0),(8.08,5.4,3.85),(8.05,7,3.35)],
           [1.8,2.2,2.58,2.26,2.93,2.86,3.11,2.92,2.54,2.86],
           'pants', root, 14, folds=.046, normal=(0,0,1))
    for s, k in [(-1,(-9.28,16.35,17.13)), (1,(8,7.78,3.43))]:
        hip = np.array((s*4.28,.22,19.3))
        d = hip-k
        axis = norm(d)
        m.tube([k+d*t for t in (0,.08,.14,.23,.31,.39,.53,.71,.8,1.)],
               [2.82,3.18,2.93,3.46,3.31,3.69,3.91,4.1,4.25,4.19],
               'pants', root, 17, folds=.038, normal=(0,0,1) if s<0 else (0,1,0))
        m.oval(k, (3.23,3.25,3.17), 'pants', root, 16)
        x,y,z = k
        m.oval((x,y+2.12,z-.3), (2.82,1.43,2.92), 'web', root, 14, power=.7)
        m.oval((x,y+3.17,z-.35), (2.36,.55,2.52), 'pad', root, 14, power=.7)
        for h in (-1.05,0,1.05):
            m.oval((x,y+3.69,z+h-.35),(1.59,.09,.16),'rubber',root,8,4)
        t = k+d*.65
        m.band(t-axis*.61,t+axis*.61,4.23,'web',root,18)
        m.oval(t+(s*3.74,.0,0.), (1.01,2.55,2.9), 'pocket',root,12,power=.47)
    m.oval((0,.08,19.57),(7.91,5.33,5.14),'pants',root,20,9,.84)


def jacket(m):
    def back(p):
        if p[2]<25:
            return blend('floor','waist',(p[2]-19.5)/4.6)
        return blend('waist','spine',(p[2]-25)/8)

    # The flight suit narrows under the harness, then widens across the
    # shoulder blades. The collar slopes behind the jaw, not through it.
    m.loft([(0,.4,19.5,7.52,5.1), (0,.38,20.47,7.95,5.7),
            (0,.42,22.9,7.35,5.16), (0,.7,24.77,6.46,4.55),
            (.1,1.18,26.07,6.96,4.82), (.1,1.4,26.9,6.31,4.67),
            (.1,1.65,27.84,6.78,5.04), (.1,1.7,29.69,7.09,4.74),
            (.18,2.1,32.1,7.64,5.15), (.28,2.4,34.89,8.52,5.49),
            (.28,2.69,36.66,8.59,5.12), (.19,2.81,38,7.64,4.75),
            (.15,3,39.56,4.08,3.32), (.1,3.7,40.3,2.41,2.68)],
           'canvas', back, 26, folds=.023)
    m.oval((.2,-3.54,32.8), (6.7,2.73,8.1), 'pack', back, 18, 10, .62)
    m.loft([(0,.4,21,7.83,5.67), (0,.6,21.36,7.94,5.87),
            (0,.6,23.24,7.39,5.83), (0,.6,23.58,7.13,5.65)],
           'web', back, 24, .78)
    m.oval((0,6.5,22.36), (1.55,.51,.94), 'steel', back, 10,6,.42)
    m.oval((0,6.98,22.36), (1.12,.11,.56), 'web', back, 10,5,.42)
    m.loft([(0,3.45,37.54,4.65,4.11), (0,3.56,39,4.46,4.48),
            (.13,3.5,41.75,3.9,3.64), (.16,3.84,42.16,3.44,3.24)],
           'neck', 'spine', 22, folds=.025)
    m.tube([(0,6.21,23.61),(.1,6.39,27.4),(.1,6.92,30.6),(.16,7.85,34.91),(.15,7.43,38.6)],
           .23, 'binding', back, 7)
    for s in (-1,1):
        # Load-bearing webbing goes over each shoulder, around the inflated
        # horseshoe collar and down to the metal belt attachment.
        m.tube([(s*4.65,-4,29),(s*6.3,-1.57,36.68),(s*6.34,1.5,39.56),
                (s*5.85,4.83,38.95),(s*4.93,7.45,34.98),
                (s*4.37,7.19,29.98),(s*3.51,6.04,24.24),(s*3.53,5.64,21.62)],
               [(1.22,.41)]*8,'web',back,10,.6)
        collar=[(s*3.22,-1.89,38.42),(s*4.54,.01,40.14),
                (s*5.24,2.91,40.08),(s*5.05,5.7,39.07),(s*4.42,7.37,37.36),
                (s*3.71,8.01,35.34),(s*3.19,8.34,32.11),
                (s*2.92,8.1,29.77),(s*2.88,7.35,28.7),(s*2.82,7.28,28.42)]
        m.tube(collar,[(1.15,1.1),(1.61,1.5),(1.96,1.75),(2.16,1.53),(2.22,1.38),
                       (2.17,1.39),(1.84,1.45),(1.7,1.25),(1.27,.89),(.47,.31)],
               'blaze',back,16,.76,folds=.034,normal=(0,0,1))
        # Reflective panels are inset along the curve of the life vest.
        m.tube([(s*4.62,8.64,37.65),(s*4.3,9.12,36.86),(s*3.97,9.36,35.88)],
               [(1.28,.18),(1.31,.24),(1.27,.21)], 'silver', back, 12, .54)
        m.tube([(s*3.83,9.47,35.51),(s*3.76,9.56,35.08)], [(1.22,.18)]*2,
               'silver',back,10,.54)
        m.tube([(s*5.65,6.94,37.77),(s*5.94,8.19,35.1),(s*5.32,8.6,32.58),
                (s*4.83,8.23,29.1),(s*3.83,7.73,28.66)],
               .119,'binding',back,6)
        m.oval((s*5.75,4.6,23.),(1.83,1.54,2.37),'web',back,10,7,.46)
        m.oval((s*5.7,5.83,23.9),(1.62,.55,.65),'pocket',back,10,6,.55)
        m.oval((s*5.66,6.4,23.65),(.26,.145,.26),'steel',back,7,4)
        m.oval((s*2.07,7.27,26.74),(1.96,1.28,2.04),'pocket',back,12,7,.48)
        m.oval((s*2.07,8.37,27.27),(1.92,.51,.85),'pack',back,10,6,.51)
        m.oval((s*2.1,8.74,26.71),(.5,.32,1.33),'web',back,10,7,.44)
        m.oval((s*2.1,9.02,26.3),(.55,.17,.34),'steel',back,8,5,.41)
    # Chest latch, identification tape and a coiled lead from the radio.
    m.oval((0,9.58,31.51),(4.58,.48,.74),'web',back,18,6,.47)
    m.oval((.06,9.84,31.47),(1.07,.38,.85),'steel',back,12,5,.46)
    m.oval((.06,10.09,31.49),(.74,.29,.5),'rubber',back,10,5,.4)
    m.oval((2.76,9.62,33.46),(1.89,.39,.92),'web',back,10,6,.45)
    m.sticker((2.76,10.05,33.54),(3.19,1.32),'SAR',back)
    m.oval((-3.69,9.72,33.83),(1.42,1.03,2.06),'rubber',back,12,6,.52)
    for i in range(4):
        m.tube([(-4.66,10.75,33.05+i*.48),(-2.83,10.75,33.05+i*.48)],
               .105,'pad',back,6)
    t = np.linspace(0,1,48)
    m.tube(np.column_stack((-4.18-2.65*t+.116*np.sin(t*72),
                           10.36-4.82*t+.116*np.cos(t*72),
                           35+5.07*t)),.165,'rubber',back,6)


def flight_kit(m):
    # A radio pouch, zip pulls, rescue hook, belt lanyard and leg loops.
    # The upper loop follows the back, the boot anchor stays in the cabin.
    m.tube([(-5.71,6.13,25.15),(-6.2,6.3,28.66),(-6.59,5.84,32.52)],
           [.225,.184,.123],'rubber','waist',8)
    m.oval((-6.09,4.56,25.44),(1.19,1.32,1.64),'pad','waist',12,7,.45)
    m.oval((-6.12,5.96,25.61),(.83,.25,.74),'rubber','waist',10,6,.47)
    m.oval((-5.78,6.21,25.86),(.176,.11,.178),'burnt','waist',8,5)
    m.oval((6.59,4.23,21.64),(1.47,1.45,2.66),'pack','waist',14,7,.45)
    m.oval((6.79,5.68,21.43),(.82,.34,.9),'web','waist',10,6,.48)
    m.oval((6.79,5.96,21.16),(.57,.22,.4),'steel','waist',10,6,.38)
    m.tube([(6.64,5.37,20.06),(6.13,6.51,18.22),(5.3,6.7,17.11),
            (3.73,6.42,16.25),(2.19,5.88,16.1),(.9,5.54,17.43),(.67,5.66,21.46)],
           .3,'web','floor',9)
    m.tube([(6.57,5.54,20.24),(6.13,6.7,18.34),(5.41,6.89,17.24),
            (3.76,6.59,16.43),(2.11,6.02,16.23),(.91,5.79,17.23),(.66,5.91,21.41)],
           .112,'binding','floor',7)
    a=np.linspace(0,2*pi,19)
    m.tube(np.column_stack((4.51+1.13*np.cos(a),6.96+.37*np.sin(a),
                            19.77+1.89*np.sin(a)+.41*np.cos(a))),.193,'steel','floor',8)
    m.band((3.51,6.91,18.81),(3.51,7.14,20.26),.268,'burnt','floor',9)
    # A bright emergency pull hanging below the inflation valve.
    m.tube([(4.18,9.42,30.04),(4.37,9.34,28.79),(4.91,8.38,27.35)],.124,
           'web','waist',7)
    m.oval((4.97,8.46,27.21),(.38,.24,.65),'enamel','waist',9)
    # Clear seams pick out the outside thigh pocket in the dark.
    m.oval((10.2,5.69,12.39),(1.65,2.24,3.36),'pocket','floor',15,8,.49)
    m.oval((10.52,7.51,13.77),(1.59,.71,.74),'pack','floor',12,6,.53)
    m.oval((10.62,8.07,13.31),(.54,.32,.9),'web','floor',10,6,.63)
    m.oval((10.62,8.32,13.11),(.29,.13,.26),'steel','floor',9,5)
    m.tube([(3.02,8.37,17.3),(3.01,9.7,15.58),(4.19,10.12,14.43),
            (6.08,10.52,13.77),(8.54,10.43,13.63),(10.92,8.16,14.37)],
           [(.67,.19)]*6,'web','floor',9,.64,normal=(0,1,0))


def arms(m):
    for s, up, fore, palm in [(1, 'bicep','elbow','carpus'),(-1,'support','brace','grip')]:
        a, b, c = (POS[k] for k in (up,fore,palm))
        def sleeve(p):
            if np.linalg.norm(p-a)<4.1:
                return blend('spine',up,np.clip(.68+.11*(p[0]-a[0])*s,.22,1))
            if np.linalg.norm(p-c)<3.1:
                return across(fore,palm,c,1.4)(p)
            toward = norm(norm(b-a)+norm(c-b))
            return blend(up,fore,.5+np.dot(p-b,toward)/4.34)
        ts = [-.16,-.05,.04,.14,.24,.33,.45,.52,.6,.73,.82,.9,.97]
        path = [a+(b-a)*t for t in ts]
        width = [1.8,2.76,3.31,3.55,3.4,3.22,2.97,3.1,2.74,2.95,2.46,2.71,2.45]
        m.tube(path,width,'canvas',sleeve,16,folds=.037)
        m.oval(a+(0,0,.12),(3.32,3.26,3.42),'canvas',sleeve,16,8)
        m.oval(b,(2.69,2.77,2.52),'pants',sleeve,15,8)
        # A rescue-orange shoulder cap, a piping seam and twin flash bands.
        for t, w, mat, d in [(.22,3.65,'burnt',.215),(.385,3.52,'blaze',.232),
                             (.543,3.36,'silver',.062),(.607,3.18,'silver',.033)]:
            m.band(a+(b-a)*(t-d*.5),a+(b-a)*(t+d*.5),w,mat,up,16)
        ts=[.018,.15,.247,.34,.47,.58,.66,.79,.9,.98,1.]
        width=[2.38,2.67,2.49,2.65,2.45,2.19,2.33,2.08,1.88,1.72,1.45]
        m.tube([b+(c-b)*t for t in ts],width,'canvas',sleeve,16,folds=.057)
        m.band(b+(c-b)*.733,b+(c-b)*.806,2.35,'silver',fore,15)
        m.band(b+(c-b)*.85,b+(c-b)*.98,2,'web',fore,14)
        m.oval(c, (1.74,1.71,1.83), 'leather', sleeve, 14, 7)
        m.band(b+(c-b)*.94,c+norm(c-b)*.73,1.88,'leather',palm,14)
        m.tube([c,c+norm(c-b)*1.16], [1.58,1.44], 'leather', palm,14)
    # Right glove. Four distinct knuckles with a common curling joint.
    def finger(p):
        return blend('carpus','fingers',(p[2]-48.14)/1.4)
    m.loft([(18.1,16,45,1.43,1.33),(18.15,16.42,46.21,1.67,1.13),
            (18.21,16.88,47.98,1.89,.92),(18.28,17.21,48.91,1.76,.84),
            (18.31,17.3,49.45,1.46,.61)],'leather',finger,16,.76)
    m.oval((18.06,17.64,47.18),(1.39,.29,1.14),'grip',finger,12,7,.75)
    for i, length in enumerate((3.44,3.91,3.56,2.79)):
        x = 16.93+i*.894
        r = .496-.028*i
        m.tube([(x+(i-1.5)*t*.294,17.28+.77*t*t,48.69+t*length)
                for t in (0,.29,.51,.75,.9,.96,1)],
               [r,r*.98,r*.83,r*.86,r*.74,r*.62,.075],'leather',finger,9)
    m.tube([(16.98,16.87,46.23),(16.44,17.11,47.03),(15.56,17.25,47.86),
            (15.12,17.41,48.54),(14.91,17.63,48.77)],
           [.81,.77,.65,.49,.11],'leather','carpus',10)
    # The free palm takes his weight on the forward knee.
    m.oval((-9.71,21.19,18.31),(1.85,1.36,2.14),'leather','grip',14,7,.79,(20,-16,0))
    for i in range(4):
        x = -11.12+.88*i
        m.tube([(x,21.59,18.1),(x+.11,21.86,16.82),
                (x+.24,21.33,15.48+abs(i-1)*.25),(x+.33,20.78,14.75+abs(i-1)*.32)],
               [.51,.49,.44,.21],'leather','grip',8)
    m.tube([(-8.54,20,19.8),(-7.56,20.6,19.43),(-6.53,20.52,18.37)],
           [.81,.69,.41],'leather','grip',10)


def helmet(m):
    """Jaw, cheekbones, brow, raised earpads and a curved smoke visor."""
    bone='head'
    m.oval((.37,4.76,41.81),(2.25,2.69,3.78),'skin',bone,16)
    m.loft([(.32,7.87,41.68,.81,.66),(.34,7.4,41.9,1.6,1.45),
            (.36,6.88,42.33,2.17,2.19),(.39,6.03,43.14,2.83,2.98),
            (.4,5.98,43.7,2.97,3.24),(.41,5.91,44.67,3.23,3.33),
            (.42,6.1,45.54,3.39,3.38),(.42,5.9,46.51,3.35,3.48),
            (.43,5.87,48.86,3.41,3.65),(.42,5.54,50.17,3.08,3.1),
            (.37,5.53,51.18,1.76,2.4)],'skin',bone,30,.89)
    # Nose wing, philtrum and lips. Keep a sliver of shadow under the mic.
    m.loft([(.36,9.06,44.05,.36,.32),(.4,9.27,44.26,.76,.59),
            (.4,9.52,44.54,.68,.73),(.4,9.43,44.92,.47,.73),
            (.4,9.34,46.02,.32,.37)],'skin',bone,14)
    for s in (-1,1):
        m.oval((.4+s*.57,9.25,44.4),(.39,.44,.28),'skin',bone,10,6)
        m.oval((.4+s*.49,9.6,44.22),(.15,.15,.066),'brow',bone,8,4)
        m.oval((.4+s*1.55,8.45,45.44),(1.33,.55,.81),'skin',bone,14,8)
    m.oval((.4,9.09,43.29),(1.11,.18,.21),'lip',bone,16,5)
    m.oval((.4,9.24,43.31),(1.03,.084,.067),'brow',bone,14,5)
    # Helmet seal surrounds the leather ear defenders. The bone rotates
    # about the base of the skull, independently from the flotation vest.
    m.loft([(.38,4.53,44.97,3.63,3.7),(.38,5.25,47.32,4.18,4.51),
            (.38,5.34,49.42,4.28,4.44),(.38,5.32,51.82,3.45,3.85)],
           'rubber',bone,24)
    m.loft([(.4,3.83,45.46,4.02,2.33),(.4,4.68,47.62,4.52,4.58),
            (.4,5.14,49.18,4.69,5.12),(.4,5.15,50.13,4.58,5.15),
            (.4,5.08,51.01,4.23,4.84),(.4,4.97,51.82,3.77,4.27),
            (.4,4.9,52.57,2.81,3.39),(.4,4.9,53.08,1.57,1.91),
            (.4,4.9,53.23,.24,.23)],'enamel',bone,32)
    for s in (-1,1):
        x=.4+s*3.87
        m.oval((x,5.08,45.8),(1.4,2.48,2.79),'rubber',bone,16,9,.75)
        m.oval((x+.91*s,5.08,45.8),(.93,1.94,2.31),'pad',bone,16,9,.82)
        m.oval((x+1.42*s,5.28,45.92),(.54,1.47,1.73),'shell',bone,14,8)
        m.oval((x+.34*s,7,47.6),(.81,.92,1.13),'web',bone,12)
        # Web chin straps follow the jaw instead of a blocklike mask.
        m.tube([(x,6.5,45.31),(.41+s*3.39,6.94,44.12),(.38+s*2.59,7.56,42.62),
                (.36+s*1.66,7.8,41.7),(.36+s*.05,7.93,41.33)],.305,'web',bone,9)
    m.oval((.43,9.93,50.23),(1.66,.41,.81),'web',bone,14,6,.5)
    m.sticker((.43,10.4,50.28),(2.56,1.22),'707',bone)
    # Low-profile brow shroud and recessed fasteners on the shell.
    m.tube([(4.66,6.2,48.99),(3.86,8.51,49.28),(2.42,9.78,49.36),
            (.37,10.22,49.52),(-1.78,9.77,49.36),(-3.07,8.5,49.28),(-3.92,6.2,48.99)],
           .243,'web',bone,9)
    for s in (-1,1):
        for i in range(3):
            x=.4+s*(2.49+i*.36)
            m.oval((x,9.21-i*.355,50.39),(.146,.21,.18),'metal',bone,8,5)
    # The nose cut-out and rolled visor edge are visible in silhouette.
    for layer, mat in enumerate(('rubber','lens')):
        a = np.linspace(-1.26,1.26,31)
        rows=[]
        for t in (0,.06,.24,.57,.82,.95,1):
            h = 44.99+.39*a*a+1.04*np.exp(-(a/.236)**2)
            height = h+(49.11-.48*a*a-h)*t+(.15-.31*t)*layer
            radius = (4.42-.43*(2*t-1)**2-.03*layer)
            row=np.stack((.4-radius*np.sin(a),5.72+(5.13-.55*(2*t-1)**2+.112*layer)*np.cos(a),height),-1)
            rows.append(row)
        m.surface(rows,mat,bone,False)
    m.tube([(-4.96,5.76,45.38),(-5.13,7.08,44.45),(-4.65,8.92,43.75),
            (-3.23,10,43.21),(-1.37,10.41,43.11)],.158,'metal',bone,9)
    m.oval((-1.14,10.4,43.11),(.89,.55,.52),'rubber',bone,12,7,.77)


def motion(time):
    """Lean toward the ground team, look, signal twice, fold in on climb."""
    # Smoothly blend the shoulder rotation before the wrist catches up.
    def ramp(lo, hi):
        t = max(0,min(1,(time-lo)/(hi-lo)))
        return t*t*(3-2*t)
    reach = ramp(1.44,2.42)-ramp(4.14,5.1)
    look = ramp(1.22,2.77)-ramp(4.13,5.55)
    beat = (1-cos((time-2.34)*2*pi/.889))*.5*reach
    follow = (1-cos((time-2.46)*2*pi/.889))*.5*reach
    return {
        'waist': (-4.25*look, 1.16*look, -2.3*look),
        'spine': (-3.91*look-.81*sin(time*pi)-1.4*beat, -3.4*look,4.49*look+2*beat),
        'head': (-4-2.75*look-4.4*follow, -.5-2.5*beat, 21-34*look+12*beat),
        'bicep': (-8+10*reach+12*beat,55-44*reach-9*beat,8-5*reach+4*beat),
        'elbow': (-37+24*reach+24*beat, -104+97*reach-23*beat,-7-19*reach),
        'carpus': (6+21*follow,-3+15*reach-26*follow,-23+17*reach+13*beat),
        'fingers': (-12-39*follow, 0, 2*follow),
        'support': (8.2*look+1.71*beat, .45*look, -2.51*look),
        'brace': (4.58*look, -1.69*look, .45*look),
        'grip': (-.5*look, .31*look, 0)
    }


def rig(poses):
    lines = ['version 1','nodes']
    for k,(parent,p) in PIVOTS.items():
        lines.append(f'{IDS[k]} "sar_{k}" {IDS.get(parent,-1)}')
    lines.extend(('end','skeleton'))
    for i,pose in enumerate(poses):
        lines.append(f'time {i}')
        for k,(parent,_) in PIVOTS.items():
            q = POS[k]-POS.get(parent,0)
            angles = np.radians(pose.get(k,(0.,0.,0.)))
            lines.append(f'{IDS[k]} '+numbers((*q,*angles)))
    lines.append('end')
    return lines


def numbers(values):
    return ' '.join(f'{x:.6f}' for x in values)


def mesh():
    suit = Tailor()
    for part in (legs,jacket,arms,helmet,flight_kit):
        part(suit)
    vertices, faces, normals = [], [], []
    count=0
    for s in suit.patches:
        rows, columns = s.xyz.shape[:2]
        s.index=count
        vertices.append(s.xyz.reshape(-1,3))
        normals.append(s.normal.reshape(-1,3))
        for y in range(rows-1):
            for x in range(columns-1):
                i=count+y*columns+x
                faces.extend(((i,i+1,i+columns),(i+1,i+columns+1,i+columns)))
        count+=rows*columns
    return suit.patches,np.concatenate(vertices),np.stack(faces),np.concatenate(normals)


# Diffuse albedo in sRGB, specular lobe weight and gloss exponent. The
# canvas and life vest share a weave. Helmet and visor get distinct rims.
FABRIC = {
    'canvas': ('3b4a4e', .085, 12), 'pants': ('303d44', .056, 12),
    'pocket': ('475963', .063, 16), 'pack': ('34414c', .07, 14),
    'pad': ('3a4853', .155, 19), 'neck': ('232d32', .054, 8),
    'rubber': ('141c23', .068, 14), 'boot': ('252c30', .12, 23),
    'web': ('1c2427', .031, 9), 'binding': ('676558', .086, 16),
    'blaze': ('bc4b1b', .095, 15), 'burnt': ('b3481b', .081, 13),
    'steel': ('929c9f', .39, 41), 'silver': ('afbcb3', .17, 26),
    'metal': ('444647', .35, 35), 'shell': ('37474d', .25, 38),
    'enamel': ('cb873b', .24, 43), 'tape': ('d2bfa7', .17, 37),
    'lens': ('112337', .64, 108), 'skin': ('d49c79', .09, 14),
    'lip': ('975f52', .04, 9), 'brow': ('51322a', .04, 11),
    'leather': ('302e2a', .15, 18), 'grip': ('483e34', .105, 16),
    'ink': ('eee9dc', .03, 17)
}


@njit
def visible(points, faces, bias):
    # Render a directional depth map of the garment, then test vertices
    # against it. Do this off-line so moving cabin lights are optional.
    zbuf = np.full((768,768), -1e6)
    for f in faces:
        x, y, z = points[f[0]]
        a,b,c = points[f[1]]
        d,e,g = points[f[2]]
        det = (a-x)*(e-y)-(b-y)*(d-x)
        if abs(det)<.00001:
            continue
        for u in range(int(min(x,a,d)),int(max(x,a,d))+1):
            for v in range(int(min(y,b,e)),int(max(y,b,e))+1):
                i=((u+.5-x)*(e-y)-(v+.5-y)*(d-x))/det
                j=((v+.5-y)*(a-x)-(u+.5-x)*(b-y))/det
                if i>=0. and j>=0. and i+j<=1:
                    zbuf[u,v]=max(zbuf[u,v],z+i*(c-z)+j*(g-z))
    result = np.zeros(len(points))
    for i in range(len(points)):
        x,y,z=points[i]
        if z+bias[i]>=zbuf[int(x),int(y)]:
            result[i]=1.
    return result


def lighting(points, faces, normals):
    points = points-np.array([1,5,26])
    assert np.linalg.norm(points,axis=1).max()<38
    def sample(light):
        w = norm(np.array(light))
        u = norm(np.cross([0,0,1],w))
        h = np.cross(w,u)
        q = points@np.stack((u,h,w)).T*10+384
        ndl = np.maximum(0,normals@w)
        return visible(q,faces,1.33+1.85*(1-ndl))*ndl
    ao = np.zeros(len(points))
    count=92
    for i in range(count):
        az = i*pi*(3-np.sqrt(5.))
        z = 1.-2.*(i+.5)/count
        r = np.sqrt(1.-z*z)
        ao += sample([r*cos(az),r*sin(az),z])
    ao = np.clip(4*ao/count, .07, 1.)
    # Moon, door light, ground flare, and a soft bounce off the cabin.
    direct = np.zeros((len(points),3))
    for loc,colour in [((.55,.65,.65),(.53,.74,.96)),
                       ((-.9,.13,.51),(.92,.47,.21)),
                       ((-.3,.92,-.48),(.4,.24,.18)),
                       ((.66,-.56,.49),(.46,.73,1.15))]:
        for spread in (-.23,0,.23):
            direct += sample(np.asarray(loc)+[spread,0,-spread*.7])[:,None]*colour/3
    return ao[:,None],direct


def dye(p, normal, ao, light, mat):
    key, reflect, gloss = FABRIC[mat]
    dye = np.array(list(bytes.fromhex(key)),float)
    x,y,z=p.T
    a,b,c=normal.T
    # Pale sky in the top of the visor, warm runway and floodlights below.
    if mat=='lens':
        horizon=np.exp(-((c+.055-.17*a)**2)/.005)
        streak=np.exp(-((c+.04-.18*a)**2)/.0009)
        shine=np.exp(-((a-.54)**2+(c-.23)**2)/.038)
        coast=np.exp(-((a+.57)**2+(c+.04)**2)/.048)
        return np.clip([7,17,25] + np.clip(.35+c*1.75,0,1)[:,None]*[12,47,69]
                       + horizon[:,None]*[8,30,42]+streak[:,None]*[18,32,33]
                       +shine[:,None]*[82,126,137]+coast[:,None]*[112,56,19]
                       + (1-np.maximum(b,0))[:,None]**3*[62,91,121],0,255)
    q = np.array(dye)[None,:]*np.sqrt(.26*ao+1.15*light)
    if mat=='skin':
        beard = np.clip((44.62-z)*.41,0,1)*np.clip((y-6)*1.2,0,1)
        q *= 1.-beard[:,None]*[.31,.2,.17]
    rim = (1-np.maximum(b,0))**2*np.maximum(0.,a*.62+c*.43)
    for v, color in [((.43,.8,.37), (159,200,253)),((-.77,.56,.31),(252,156,76))]:
        spec = np.maximum(0,normal@norm(np.array(v)))**gloss
        q += reflect*spec[:,None]*ao*color
    q += rim[:,None]*[38,56,75]*ao
    return np.clip(q,0,255)


def atlas(patches, v, f, n):
    """Unique texture islands with padding to avoid mip bleeding."""
    ao, direct = lighting(v,f,n)
    dims=[]
    for patch in patches:
        p=patch.xyz
        length=lambda a: np.linalg.norm(a,axis=-1)
        w = length(np.diff(p,axis=1)).sum(1).max()
        h = length(np.diff(p,axis=0)).sum(0).max()
        dims.append((w,h))
    side=2048
    for density in range(19,4,-1):
        tiles=[]
        for i,(w,h) in enumerate(dims):
            width,height=(116,48) if patches[i].mark else (max(17,round(w*density)),max(13,round(h*density)))
            tiles.append((height,width,i))
        x=y=row=0
        packed={}
        for height,width,i in sorted(tiles,reverse=True):
            if x+width+12>side:
                y+=row
                x=row=0
            packed[i]=(x+6,y+6,width,height)
            x+=width+12
            row=max(row,height+12)
        if y+row<=side and max(t[1] for t in tiles)+12<=side:
            break
    else:
        raise ValueError('Crew atlas overflow')
    fabric=np.zeros((side,side,4),np.uint8)
    rng=np.random.default_rng(707)
    for i,s in enumerate(patches):
        x,y,w,h=packed[i]
        ny,nx=s.xyz.shape[:2]
        U,V=np.meshgrid(np.linspace(x+.5,x+w-.5,nx),np.linspace(y+h-.5,y+.5,ny))
        s.uv=np.stack((U/side,1.-V/side),-1).reshape(-1,2)
        begin=s.index
        end=begin+nx*ny
        a=v[begin:end]
        values=dye(a,n[begin:end],ao[begin:end],direct[begin:end],s.fabric)
        values=values.reshape(ny,nx,3)[::-1]
        u,t=np.meshgrid(np.linspace(0,nx-1,w),np.linspace(0,ny-1,h))
        l=np.minimum(u.astype(int),nx-2)
        b=np.minimum(t.astype(int),ny-2)
        a1,a2=(u-l)[...,None],(t-b)[...,None]
        rgb=((1-a1)*values[b,l]+a1*values[b,l+1])*(1-a2)+(
                (1-a1)*values[b+1,l]+a1*values[b+1,l+1])*a2
        yy,xx=np.indices((h,w))
        grain=rng.standard_normal((h,w))
        worn=gaussian_filter(grain,1.35)*4.9
        large=gaussian_filter(grain,6.25)*17.1
        if s.fabric=='enamel':
            # The stripes are painted into the shell, flush with its surface.
            dx=abs(xx/w-.5)
            stripe=((dx>.072)&(dx<.103))|((dx>.237)&(dx<.265))
            stripe &= (yy>h*.075)&(yy<h*.71)&(worn<1.94)
            rgb[stripe]=rgb[stripe]*[1.,1.41,1.89]+[0.,4.,47.]
            rgb*=1+(.08*large+.056*worn+.05*grain)[...,None]
            rgb[(worn>2.16)&(large>-.49)]*=.53
        if s.fabric=='lens':
            # Thin reflected cabin lamps between the broader fields of light.
            r=.39+.062*np.sin(3*xx/w)+.06*xx/w
            rgb+=np.exp(-((yy/h-r)/.013)**2)[...,None]*np.clip((xx/w-.46)*3,0,1)[...,None]*[59,107,127]
        elif s.fabric in ('canvas','pants','pocket','pack','web','blaze','burnt'):
            grain = .037*np.sin((yy+xx)*2.62)+.031*np.cos((yy-xx)*1.96)
            rgb*=1+grain[...,None]+rng.normal(0,.046,(h,w,1))
            # Vary the larger fold line with the garment circumference.
            # Keep stress creases below the cuffs rather than on face or logos.
            rgb*=1+(.063*large+.054*worn)[...,None]
            if s.fabric in ('canvas','pants','blaze','pocket'):
                bend=yy+.077*h*np.sin(2*pi*xx/w)+xx*.23+np.sin(xx*.038)*2
                lines=(1+np.cos(bend*.26+large*.28))*.5
                rgb*=1+(.087*np.sin(bend*.26)-.206*lines**12)[...,None]
                if h>48:
                    for col in (int(.25*w),int(.76*w)):
                        rgb[:,col:col+2]*=.58
                        rgb[::2,col+3:col+5]*=1.29
            # Stitched selvage on the fabric edges and the outer seams.
            thread = ((yy==3)|(yy==h-4)) & (xx%6<4)
            rgb[thread]*=1.18
            if w>90:
                rgb[:, w//4:w//4+2]*=.78
                rgb[:, 3*w//4:3*w//4+2]*=.78
        else:
            rgb+=rng.normal(0,1.75,(h,w,1))
        if s.fabric=='skin':
            beard=np.clip((.41-yy/h)*-2.85,0,1) if w<75 else np.clip((yy/h-.65)*3.1,0.,1.)
            rgb*=1+(.034*worn-.13*beard*np.abs(grain))[...,None]
        if s.fabric in ('pad','boot','leather','rubber','steel'):
            rgb*=1+(.07*worn+.084*large)[...,None]
            rgb[worn>2.01]+=[23,18,16]
        if s.mark:
            glyph=Image.new('RGB',(w,h),'#16202a')
            draw=ImageDraw.Draw(glyph)
            draw.rounded_rectangle((1,1,w-2,h-2),6,outline='#c49e64',width=2)
            draw.text((w/2,h/2),s.mark,font=ImageFont.load_default(size=38),
                      fill='#f1e6c9',anchor='mm',stroke_width=1)
            rgb=np.asarray(glyph)
        tile=np.empty((h,w,4),np.uint8)
        tile[:,:,:3]=np.clip(rgb,0,255).astype(np.uint8)
        tile[:,:,3]=216 if s.fabric in ('lens','ink','silver','tape') else 167
        fabric[y-6:y+h+6,x-6:x+w+6]=np.pad(tile,((6,6),(6,6),(0,0)),mode='edge')
    print('Atlas',density,'texels per HU')
    return Image.fromarray(fabric)


def export(folder, patches, v, f, normals):
    from srctools.vtf import VTF, VTFFlags, ImageFormats
    cloth=atlas(patches,v,f,normals)
    cloth.save(folder/'sar.png')
    vtf=VTF(*cloth.size,version=(7,2),fmt=ImageFormats.DXT5,
            flags=VTFFlags.EIGHTBITALPHA|VTFFlags.ANISOTROPIC|VTFFlags.TRILINEAR)
    vtf.get().copy_from(cloth.tobytes())
    with (folder/'sar.vtf').open('wb') as fp:
        vtf.save(fp)
    stream=[]
    for patch in patches:
        for j, skin in enumerate(patch.skin):
            idx=patch.index+j
            if isinstance(skin,str):
                skin=[(skin,1.)]
            pairs=' '.join(f'{IDS[key]} {w:.6f}' for key,w in skin)
            data=numbers((*v[idx],*normals[idx],*patch.uv[j]))
            stream.append(f'{IDS[skin[0][0]]} {data} {len(skin)} {pairs}')
    ref=rig([{}])+['triangles']
    for face in f:
        ref.append('sar')
        ref.extend(stream[i] for i in face)
    # A soft contact patch is part of the same rig. Its fixed pose on
    # the floor avoids projected shadow flicker inside a moving vehicle.
    foot=[(-20,-16,.34),(20,-16,.34),(20,24,.58),(-20,24,.58)]
    for tri in ((0,1,2),(0,2,3)):
        ref.append('footprint')
        for i in tri:
            x,y,z=foot[i]
            ref.append(f'0 {x} {y} {z} 0 0 1 {(x+20)/40} {(y+16)/40} 1 0 1')
    ref.append('end')
    steps=np.linspace(0,40,256)
    xx,yy=np.meshgrid(steps-20,24-steps)
    alpha=np.zeros((256,256))
    for x,y,w,h,amt in ((-9.4,14.2,2.26,5.37,.85),(8.08,6.38,2.61,3.5,.96),
                        (6.6,-9,2.5,2.1,.93),(6.7,-2,4.9,10,.58),(-5.9,9,6.99,8.75,.47)):
        alpha=1-(1-alpha)*(1-amt*np.exp(-.5*(((xx-x)/w)**2+((yy-y)/h)**2)))
    fade=np.clip(np.minimum(20-abs(xx),20-abs(yy-4))*.24,0,1)
    shade=np.zeros((256,256,4),np.uint8)
    shade[:,:,3]=np.rint(alpha*fade*235).astype(np.uint8)
    vt=VTF(256,256,version=(7,2),fmt=ImageFormats.DXT5,
           flags=VTFFlags.EIGHTBITALPHA|VTFFlags.CLAMP_S|VTFFlags.CLAMP_T)
    vt.get().copy_from(shade.tobytes())
    with (folder/'footprint.vtf').open('wb') as fp:
        vt.save(fp)
    def smd(name,rows):
        (folder/(name+'.smd')).write_text('\n'.join(rows)+'\n','ascii')
    smd('crew',ref)
    smd('brace',rig([motion(0.)]))
    smd('signal',rig(motion(i/30.) for i in range(181)))
    # Cancel studiomdl's default 90 degree yaw. Bind pose, animated
    # bounds and aircraft axes then match without a runtime correction.
    (folder/'crew.qc').write_text(f'''$modelname "{STEM}.mdl"
$cdmaterials "models/xdu/rescue/"
$origin 0 0 0 -90
$body crew "crew.smd"
$surfaceprop "cloth"
$mostlyopaque
$bbox -21 -16 -1 30 34 58
$cbox -21 -16 -1 30 34 58
$sequence brace "brace.smd" fps 1 loop
$sequence signal "signal.smd" fps 30 fadein 0.05 fadeout 0.15
''','ascii')


def compile_model(game, folder):
    compiler=game/'bin/studiomdl.exe'
    if not compiler.is_file():
        raise FileNotFoundError('Install Left 4 Dead 2 Authoring Tools, then specify the game root')
    (folder/'gameinfo.txt').write_text('''"GameInfo"
{
    game "Xidian"
    type multiplayer_only
    FileSystem
    {
        SteamAppId 550
        SearchPaths
        {
            Game    |gameinfo_path|.
            Game    "'''+(game/'left4dead2').as_posix()+'''"
        }
    }
}
''','utf8')
    build=subprocess.run([compiler,'-game',folder,'-nop4','-nopause',folder/'crew.qc'],
                         cwd=folder,capture_output=True,timeout=100,
                         creationflags=subprocess.CREATE_NO_WINDOW)
    log=(build.stdout+build.stderr).decode('utf8','replace')
    (folder/'studiomdl.log').write_text(log,'utf8')
    if build.returncode or 'Completed "crew.qc"' not in log:
        raise RuntimeError(log[-1600:])
    files={}
    for ext in ('.mdl','.vvd','.dx90.vtx'):
        name='models/'+STEM+ext
        files[name]=(folder/name).read_bytes()
    files['materials/'+TEX+'.vtf']=(folder/'sar.vtf').read_bytes()
    mdl,vvd,vtx,_=files.values()
    files['materials/models/xdu/rescue/footprint.vtf']=(folder/'footprint.vtf').read_bytes()
    assert mdl[:8]==b'IDST1\0\0\0' and mdl[8:12]==vvd[8:12]==vtx[16:20]
    assert struct.unpack_from('<i',mdl,156)[0]==len(PIVOTS)
    assert struct.unpack_from('<i',mdl,188)[0]==2
    print('Compiled',len(PIVOTS),'bones,',struct.unpack_from('<i',vvd,16)[0],'vertices')
    return files


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--game-root',type=Path,required=True)
    parser.add_argument('--output',type=Path,default=BUNDLE)
    args=parser.parse_args()
    WORK.mkdir(parents=True,exist_ok=True)
    patches,v,f,n=mesh()
    print(len(patches),'patches,',len(f),'triangles')
    export(WORK,patches,v,f,n)
    files=compile_model(args.game_root.resolve(),WORK)
    with ZipFile(args.output,'w') as archive:
        for name,data in files.items():
            archive.writestr(ZipInfo(name),data,compress_type=ZIP_DEFLATED,compresslevel=9)
    print(args.output.name,args.output.stat().st_size)


if __name__=='__main__':
    main()
