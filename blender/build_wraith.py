# 307호 귀신. 실행: blender -b --factory-startup -P build_wraith.py
# 얼굴은 높이 함수로 조각하고, 입은 'open' 셰이프키로 찢어지듯 벌어진다. 단위는 cm(머리), m(몸)
import bpy, bmesh, math, os, sys
import numpy as np
from mathutils import Vector, noise
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.normpath(os.path.join(HERE, '..'))
R = np.random.default_rng(307)
sm = lambda t: (lambda t: t * t * (3 - 2 * t))(max(0., min(1., t)))

# ---------- 얼굴 형태 ----------
TAB = np.array([(-.4,.6,6.4,4.6),(0,1.9,7.6,2.4),(1.5,3.3,8.2,0),(4,4.7,8.2,-2.5),(6.5,5.5,8.4,-5),(9,6.2,8.6,-7),(12,6.7,8.9,-8.5),(15,7.1,9.2,-9.3),(18,7.2,9.1,-9.5),(21,6.6,7.8,-8.8),(23.5,5.0,5.2,-6.4),(25.2,2.7,2.0,-3.6),(25.9,.4,-.5,-1.3)])
_y = np.linspace(-.4, 25.9, 400); PROF = []
for k in (1, 2, 3):
    v = np.interp(_y, TAB[:, 0], TAB[:, k]); pad = np.pad(v, 14, mode='edge'); w = np.hanning(17); w /= w.sum(); s = np.convolve(pad, w, 'same')[14:-14]; s[:3], s[-3:] = v[:3], v[-3:]; PROF.append(s)
prof = lambda y: [float(np.interp(y, _y, p)) for p in PROF]
G = []  # (x, y, 폭x, 폭y, 높이)
def g(x, y, a, b, h, mirror=True):
    G.append((x, y, a, b, h))
    if mirror and x: G.append((-x, y, a, b, h))
g(3.1, 13.4, 1.75, 1.25, -2.5); g(3.0, 12.4, 1.5, .7, -.5)          # 텅 빈 눈구멍
g(2.4, 15.3, 1.6, .55, .75); g(4.6, 15.0, 1.3, .6, .55); g(0, 15.0, .8, .7, .35)  # 눈썹뼈
g(0, 13.0, .55, 1.3, 1.1); g(0, 11.0, .62, 1.3, 1.7); g(0, 9.6, .85, .75, 1.5); g(1.15, 9.3, .5, .5, .95); g(.55, 8.75, .3, .25, -.9)  # 코
g(4.7, 11.1, 1.35, .8, 1.05); g(3.9, 10.0, 1.0, .7, .7)            # 웃느라 솟은 광대
g(4.9, 5.6, 1.2, 1.5, -1.5); g(5.6, 13.2, .7, 1.4, -.5); g(5.6, 17.5, 1.1, 1.6, -.6)
for x, y in ((1.9, 9.1), (2.7, 8.9), (3.5, 8.8), (4.3, 8.9), (5.0, 9.3)): g(x, y, .32, .3, -.42)  # 팔자 주름
for x, y in ((1.6, 2.9), (2.6, 3.6), (3.4, 4.5)): g(x, y, .4, .35, -.3)
g(0, 1.5, 1.4, 1.0, 1.0, False); g(0, 3.2, 1.8, .5, -.55, False)
for y in (17.2, 18.4, 19.7): g(0, y, 3.4, .16, -.16, False)          # 이마 주름
for x in (.35,): g(x, 15.6, .14, .6, -.25)
XC = 5.3; mouth = lambda x: 5.3 + 3.9 * min(1.3, abs(x) / XC) ** 2.0
def feat(x, y): return sum(h * math.exp(-((x - a) / b) ** 2 - ((y - c) / d) ** 2) for a, c, b, d, h in G)
def surf(a, y):
    rx, zf, zb = prof(y); zc = zb + (zf - zb) * .42; c, s = math.cos(a), math.sin(a)
    x = rx * s * (1 + .06 * abs(s * c)); z = zc + ((zf - zc) if c > 0 else (zc - zb)) * (abs(c) ** .86) * (1 if c > 0 else -1)
    f = max(0., min(1., c * 1.8)); return [x + (.0), y, z + feat(x, y) * f + noise.noise(Vector((x, y, z)) * .55) * .22 + noise.noise(Vector((x, y, z)) * 1.7) * .07]
def opened(p, force=False):
    """입을 벌렸을 때 위치: 턱이 비정상적으로 길게 내려앉는다"""
    x, y, z = p; q = min(1., abs(x) / XC); ym = mouth(x)
    if force: w = 1.
    else:
        if y >= ym - .02 + (0 if q < 1 else 9): return [x, y + .45 * math.exp(-((y - ym) / 1.2) ** 2) * (1 - q ** 3), z]
        near = math.exp(-(max(0, ym - y) / 2.2)); w = sm((z + 1.5) / 5.5) * (1 - near * q ** 5)
    hy, hz, an = 9.2, .8, .50 * w; dy, dz = y - hy, z - hz
    return [x * (1 - .13 * w), hy + dy * math.cos(an) - dz * math.sin(an) - 2.9 * w, hz + dz * math.cos(an) + dy * math.sin(an) * .75]
S = .0118; ORG = (0, 1.575, .115)                                    # 머리 → 몸 좌표
toM = lambda p: (ORG[0] + p[0] * S, ORG[1] + p[1] * S, ORG[2] + p[2] * S)

# ---------- 텍스처 ----------
def save_png(a, name):
    h, w = a.shape[:2]; im = bpy.data.images.new(name, w, h, alpha=True); im.pixels = (np.clip(a[::-1], 0, 255) / 255).astype(np.float32).ravel(); im.filepath_raw = f'{ROOT}/textures/{name}.png'; im.file_format = 'PNG'; im.save(); bpy.data.images.remove(im)
def blur(a, r):
    k = np.hanning(2 * r + 3)[1:-1]; k /= k.sum()
    for ax in (0, 1): a = np.apply_along_axis(lambda v: np.convolve(np.pad(v, r, mode='edge'), k, 'valid'), ax, a)
    return a
def fbm(n, o=5, base=4):
    out = np.zeros((n, n)); amp = 1
    for i in range(o):
        m = base * 2 ** i; c = R.random((m + 1, m + 1)); q = np.linspace(0, m, n, endpoint=False); i0 = q.astype(int); f = q - i0; f = f * f * (3 - 2 * f)
        A = c[i0][:, i0] * (1 - f) + c[i0][:, i0 + 1] * f; B = c[i0 + 1][:, i0] * (1 - f) + c[i0 + 1][:, i0 + 1] * f; out += amp * (A * (1 - f[:, None]) + B * f[:, None]); amp *= .5
    return (out - out.min()) / (out.max() - out.min())
def textures():
    n = 512; xs = np.linspace(-9, 9, n); ys = np.linspace(29, -3, n); XX, YY = np.meshgrid(xs, ys)
    H = np.zeros((n, n))
    for a, c, b, d, h in G: H += h * np.exp(-((XX - a) / b) ** 2 - ((YY - c) / d) ** 2)
    ao = np.clip(1 + (H - blur(H, 26)) * .55, .12, 1.25); N1, N2, N3 = fbm(n), fbm(n, 6, 9), fbm(n, 4, 40)
    base = np.array([172, 160, 142.])[None, None]; t = base * (.72 + .42 * N1[..., None]); t = t * ao[..., None]
    t = t * (1 - .30 * np.clip(N2 - .52, 0, 1)[..., None] * np.array([1.0, 2.0, 2.2]))                       # 붉은 얼룩
    mix = lambda t, m, c: t * (1 - m[..., None]) + np.array(c, float) * m[..., None]
    E = np.minimum(((np.abs(XX) - 3.1) / 2.5) ** 2 + ((YY - 13.3) / 1.9) ** 2, 9); t = mix(t, np.exp(-E * 1.1) * .85, (34, 16, 22))
    E = ((np.abs(XX) - 3.1) / 1.75) ** 2 + ((YY - 13.35) / 1.12) ** 2; t = mix(t, np.clip((1.15 - E) * 2.4, 0, 1), (3, 1, 1))      # 검은 구멍
    MY = 5.3 + 3.9 * np.minimum(1.3, np.abs(XX) / XC) ** 2; dm = np.abs(YY - MY); inx = np.clip((XC + .9 - np.abs(XX)) * 1.2, 0, 1)
    t = mix(t, np.exp(-(dm / .95) ** 2) * inx * .9, (86, 14, 12)); t = mix(t, np.exp(-(dm / .42) ** 2) * inx * .85, (30, 3, 3))
    cr = np.exp(-(((np.abs(XX) - 5.7) / 1.0) ** 2 + ((YY - 9.7) / .9) ** 2)) * (N2 > .42); t = mix(t, cr * .9, (70, 8, 6))      # 찢어진 입꼬리
    def run(x, y, L, w, al):
        nonlocal t
        for i in range(int(L * 16)):
            yy = y - i / 16; x += (R.random() - .5) * .05; t = mix(t, np.exp(-((XX - x) / (w * (1 - .5 * i / (L * 16)))) ** 2) * (np.abs(YY - yy) < .04) * al, (58, 5, 4))
    for x, L, w in ((-3.6, 6, .16), (-2.6, 9, .12), (-4.2, 3.4, .1), (3.2, 7.5, .14), (2.3, 3, .1), (4.1, 5, .1)): run(x, 12.6, L, w, .8)
    for x in (-3.4, -1.2, .6, 2.6, 3.9): run(x, mouth(x) - .4, 1.5 + R.random() * 3.4, .14, .8)
    hair = np.clip((YY - (20.2 - .0 * XX) - 1.6 * (N2 - .5) + (np.abs(XX) / 7.2) ** 4 * 4.5) * 1.1, 0, 1); t = mix(t, hair * .93, (13, 10, 9))
    V = np.abs(N1 - .5); t = mix(t, np.exp(-(V / .008) ** 2) * .22 * (YY > 9), (60, 58, 88)); t *= (.9 + .2 * N3[..., None])
    save_png(np.dstack([t, np.full((n, n), 255.)]), 'w_face')
    hgt = blur(N3 * .7 + N2 * .5, 1); gy, gx = np.gradient(hgt); k = 9; L = np.sqrt((gx * k) ** 2 + (gy * k) ** 2 + 1); save_png(np.dstack([127 - gx * k / L * 127, 127 + gy * k / L * 127, 127 + 127 / L, np.full((n, n), 255.)]), 'w_nrm')
    m = 256; a, b, c = fbm(m), fbm(m, 6, 8), fbm(m, 3, 40)
    sk = np.array([150, 138, 120.]) * (.55 + .6 * a[..., None]); sk = sk * (1 - .45 * np.clip(b - .5, 0, 1)[..., None] * np.array([1, 1.8, 2.])); sk[b > .70] = sk[b > .70] * .4 + np.array([50, 6, 5]) * .6; sk[np.abs(a - .5) < .012] *= .7
    save_png(np.dstack([sk * (.9 + .2 * c[..., None]), np.full((m, m), 255.)]), 'w_skin')
    a, b, c = fbm(m), fbm(m, 6, 6), fbm(m, 3, 50); fold = .75 + .25 * np.sin(np.linspace(0, 40, m) + a * 9)[None if False else slice(None)].T
    cl = np.array([142, 108, 34.]) * (.35 + .8 * a[..., None]) * fold[..., None]; cl = cl * (1 - .55 * (b > .58))[..., None]; bib = np.clip(1.25 - np.linspace(0, 2.6, m), 0, 1)[:, None] + .35; bl = (b * bib > .40)[..., None]; cl = np.where(bl, cl * .25 + np.array([44, 5, 4]) * .75, cl)
    save_png(np.dstack([cl * (.88 + .24 * c[..., None]), np.full((m, m), 255.)]), 'w_cloth')
    st = np.zeros((256, 128, 4)); 
    for i in range(95):
        x = R.random() * 128; e = 256 if i < 60 else int(90 + R.random() * 160); v = 12 + R.random() * 26; ph, am = R.random() * 6, 1 + R.random() * 4
        for y in range(e): X = int(64 + (x - 64) * (1 - .55 * (y / 256) ** 1.5) + math.sin(y * .025 + ph) * am); st[y, max(0, min(127, X)):min(128, X + (2 if i % 3 else 1))] = (v * 1.15, v * .95, v * .85, 255)
    save_png(st, 'w_hair')
    a = fbm(64, 4, 6); save_png(np.dstack([np.array([214, 200, 158.]) * (.6 + .5 * a[..., None]), np.full((64, 64), 255.)]), 'w_teeth')
    save_png(np.dstack([np.array([66, 9, 9.]) * (.3 + .9 * a[..., None]), np.full((64, 64), 255.)]), 'w_maw')

# ---------- 메시 ----------
MATS = {}
def material(n):
    if n not in MATS:
        m = MATS[n] = bpy.data.materials.new(n); m.use_nodes = True; nt = m.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); wet = n in ('w_face', 'w_maw', 'w_teeth'); b.inputs['Roughness'].default_value = .32 if wet else .8
        i = nt.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{ROOT}/textures/{n}.png'); nt.links.new(i.outputs['Color'], b.inputs['Base Color'])
        if n == 'w_hair': nt.links.new(i.outputs['Alpha'], b.inputs['Alpha'])
    return MATS[n]
class Msh:
    def __init__(s): s.v, s.o, s.f, s.uv, s.m, s.n = [], [], [], [], [], []
    def vert(s, p, o=None): s.v.append(tuple(p)); s.o.append(tuple(o or p)); return len(s.v) - 1
    def face(s, mat, idx, uv):
        if mat not in s.n: s.n.append(mat)
        s.f.append(idx); s.uv += uv; s.m.append(s.n.index(mat))
    def grid(s, mat, rows, uvs, wrap=True):  # rows: 정점 번호 2차원
        for j in range(len(rows) - 1):
            n = len(rows[j])
            for i in range(n if wrap else n - 1):
                k = (i + 1) % n; s.face(mat, [rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]], [uvs(j, i), uvs(j, i + 1), uvs(j + 1, i + 1), uvs(j + 1, i)])
    def limb(s, mat, pts, n=12, lump=.0, vs=1.0):
        """pts: (x,y,z,rx,rz) 목록을 매끈하게 잇는 살덩이"""
        P = np.array(pts, float); q = np.linspace(0, len(P) - 1, (len(P) - 1) * 4 + 1); D = np.stack([np.interp(q, range(len(P)), P[:, k]) for k in range(5)], 1)
        for k in range(5): D[1:-1, k] = (D[:-2, k] + 2 * D[1:-1, k] + D[2:, k]) / 4
        rows = []
        for r in D:
            row = []
            for i in range(n):
                a = 2 * math.pi * i / n; w = 1 + lump * noise.noise(Vector((math.cos(a) * 2, r[1] * 22, math.sin(a) * 2 + r[0] * 9))); row.append(s.vert((r[0] + math.cos(a) * r[3] * w, r[1], r[2] + math.sin(a) * r[4] * w)))
            rows.append(row)
        L = len(rows) - 1; s.grid(mat, rows, lambda j, i: (i / n, 1 - j / L * vs))
        for row in (rows[0], rows[-1]): s.face(mat, row[:], [(.5, .5)] * n)
        return s
    def tube(s, mat, pts, rad, n=7):
        rows = []
        for k, p in enumerate(pts):
            p = Vector(p); d = (Vector(pts[min(k + 1, len(pts) - 1)]) - Vector(pts[max(0, k - 1)])).normalized(); q = d.to_track_quat('Z', 'Y').to_matrix(); r = rad[k] if isinstance(rad, (list, tuple)) else rad
            rows.append([s.vert(p + q @ Vector((math.cos(6.2832 * i / n) * r, math.sin(6.2832 * i / n) * r, 0))) for i in range(n)])
        s.grid(mat, rows, lambda j, i: (i / n * .4, j / len(pts) * .5))
        for row in (rows[0], rows[-1]): s.face(mat, row[:], [(.5, .5)] * n)
        return s
    def obj(s, name, pivot=(0, 0, 0), parent=None, key=False):
        pv = Vector(pivot); c = lambda p: Vector((p[0] - pv[0], -(p[2] - pv[2]), p[1] - pv[1])); me = bpy.data.meshes.new(name); me.from_pydata([c(p) for p in s.v], [], s.f)
        for n in s.n: me.materials.append(material(n))
        for p, m in zip(me.polygons, s.m): p.material_index = m; p.use_smooth = True
        u = me.uv_layers.new(name='UVMap')
        for i, q in enumerate(s.uv): u.data[i].uv = q
        o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o); o['pv'] = list(pv); o.location = c(Vector(pv) * 2 - Vector(pv)) + Vector((0, 0, 0)); o.location = Vector(((pv - (Vector(parent['pv']) if parent else Vector()))[0], -(pv - (Vector(parent['pv']) if parent else Vector()))[2], (pv - (Vector(parent['pv']) if parent else Vector()))[1])); o.parent = parent
        if key:
            o.shape_key_add(name='Basis'); k = o.shape_key_add(name='open')
            for i, p in enumerate(s.o): k.data[i].co = c(p)
        bm = bmesh.new(); bm.from_mesh(me); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(me); bm.free(); return o

def head(body):
    m = Msh(); NA, NL, NU = 96, 16, 50; uv = lambda p: (.5 + p[0] / 18, (p[1] + 3) / 32); P = {}
    ang = [2 * math.pi * i / NA for i in range(NA)]
    # 앞쪽에 정점을 몰아준다
    ang = [a - .42 * math.sin(a) for a in ang]
    lo, up = [], []
    for part, NR, out in ((0, NL, lo), (1, NU, up)):
        for j in range(NR + 1):
            row = []
            for a in ang:
                fr = math.cos(a) > 0; x0 = surf(a, 7)[0]; q = min(1., abs(x0) / XC) if fr else 1.; ym = mouth(x0) if fr else mouth(9); gap = .62 * math.sqrt(max(0, 1 - q * q)); t = j / NR
                if part == 0: y = -.4 + (ym - gap + .4) * t ** .8; e = NR - j
                else: y = ym + gap + (25.9 - ym - gap) * t ** 1.12; e = j
                p = surf(a, y)
                if q < 1: k = 1 - q ** 4; p[2] += {0: -1.1, 1: .38, 2: .42, 3: .15}.get(e, 0) * k   # 말려든 입술
                o = opened(p, False) if part == 0 else (opened(p) if q < 1 else p); row.append(m.vert(toM(p), toM(o))); P[row[-1]] = p
            out.append(row)
    for rows in (lo, up):
        for j in range(len(rows) - 1):
            for i in range(NA): k = (i + 1) % NA; q = [rows[j][i], rows[j][k], rows[j + 1][k], rows[j + 1][i]]; m.face('w_face', q, [uv(P[v]) for v in q])
    for i in range(NA):  # 입꼬리 뒤는 이어 붙인다
        k = (i + 1) % NA; x = abs(surf(ang[i], 7)[0]); x2 = abs(surf(ang[k], 7)[0])
        if (math.cos(ang[i]) <= 0 or x >= XC) and (math.cos(ang[k]) <= 0 or x2 >= XC):
            for a in (i, k): m.o[lo[-1][a]] = m.v[lo[-1][a]]
            for d in (1, 2, 3):
                for a in (i, k): v = lo[-1 - d][a]; f = d / 4; m.o[v] = tuple(np.array(m.v[v]) * (1 - f) + np.array(m.o[v]) * f)
    def ball(mat, c, r, fo=None, seg=12, sq=(1, 1, 1)):
        rows = []
        for j in range(9):
            t = math.pi * j / 8; row = []
            for i in range(seg): a = 6.2832 * i / seg; p = [c[0] + r * sq[0] * math.sin(t) * math.cos(a), c[1] + r * sq[1] * math.cos(t), c[2] + r * sq[2] * math.sin(t) * math.sin(a)]; row.append(m.vert(toM(p), toM(fo(p)) if fo else None))
            rows.append(row)
        m.grid(mat, rows, lambda j, i: (i / seg, j / 8))
    low = lambda p: opened(p, True)
    zs = lambda x, y: surf(math.asin(max(-.999, min(.999, x / (prof(7)[0] * 1.02)))), y)[2]
    def tooth(x, up_):
        q = min(1, abs(x) / XC); ym = mouth(x); z = zs(x, ym) - 1.25; L = (.95 - .35 * q) * (1 + .35 * (R.random() - .5)) * (1.25 if R.random() < .16 else 1); w = .235; y0 = ym + (.62 if up_ else -.62) * math.sqrt(max(0, 1 - q * q)) * 1.15 + (.12 if up_ else -.12); s = -1 if up_ else 1; tl = (R.random() - .5) * .16; sl = 7.8 * x / XC ** 2 * .5
        rows = []
        for t, k in ((0, 1), (.55, 1.0), (.88, .72), (1, .2)):
            row = []
            for i in range(6): a = 6.2832 * i / 6; p = [x + math.cos(a) * w * k + tl * t, y0 + s * L * t + math.cos(a) * w * sl * .6, z + math.sin(a) * w * .8 * k]; row.append(m.vert(toM(p), toM(low(p)) if not up_ else None))
            rows.append(row)
        m.grid('w_teeth', rows, lambda j, i: (i / 6, 1 - j / 3)); m.face('w_teeth', rows[-1][:], [(.5, 0)] * 6)
    for i in range(-10, 11):
        tooth(i * .47, True)
        if i % 9 != 4: tooth(i * .47 + .2, False)
    # 입안: 위아래 잇몸과 검은 목구멍, 혀
    for up_ in (True, False):
        rows = []
        for j, (dy, dz) in enumerate(((.05, -1.0), (.75, -1.15), (1.3, -1.9), (1.0, -5), (-2.2, -7.5))):
            row = []
            for i in range(25): x = -5.2 + i * 10.4 / 24; ym = mouth(x); s = 1 if up_ else -1; q = min(1, abs(x) / XC); g0 = .62 * math.sqrt(max(0, 1 - q * q)); p = [x * (1 if j < 3 else .72), (ym if j < 3 else 6.4 + abs(x) * .15) + s * (g0 + dy), (zs(x, ym) if j < 3 else 7.4) + dz]; row.append(m.vert(toM(p), toM(low(p)) if not up_ and j < 4 else None))
            rows.append(row)
        m.grid('w_maw', rows, lambda j, i: (i / 24, j / 4), False)
    ball('w_maw', (0, 4.6, 3.6), 1.7, low, 10, (1, .38, 1.9))
    for sx in (-1, 1): ball('w_void', (sx * 3.1, 13.4, 5.5), 1.55, None, 12, (1.05, .85, .8))
    if True:  # 한쪽 귀만 남아 있다
        rows = []
        for j in range(7):
            t = j / 6 * math.pi; rows.append([m.vert(toM((6.9 + .9 * math.sin(t) + .35 * math.cos(a), 12.2 + 2.6 * -math.cos(t) * -1, -.9 - 1.1 * math.sin(t) + 1.0 * math.sin(a) * math.sin(t)))) for a in [6.2832 * i / 8 for i in range(8)]])
        m.grid('w_skin', rows, lambda j, i: (i / 8, j / 6))
    ball('w_maw', (-6.7, 12.3, -.6), 1.25, None, 10, (.35, 1.3, 1))
    H = m.obj('Head', (0, 1.62, .10), body, True)
    # 젖은 머리카락 카드
    h = Msh()
    def card(a, y0, L, w, off, sway, front=False):
        rows = []; N = 9
        for j in range(N + 1):
            t = j / N; y = y0 - L * t; yy = max(9.5, y) if not front else max(6, y); p = surf(a + sway * t, min(25.2, yy)); d = off + (.0 if front else 1.4 * t + max(0, 9.5 - y) * .10); n = Vector((p[0], 0, p[2] + 1)).normalized(); tn = Vector((n.z, 0, -n.x)); c = Vector((p[0], y, p[2])) + n * d; ww = w * (1 - .35 * t)
            if not front and y < 9: c.z = c.z * .9 - (9 - y) * (.12 if c.z > 0 else -.05)
            rows.append([h.vert(toM(c - tn * ww)), h.vert(toM(c + n * .12)), h.vert(toM(c + tn * ww))])
        h.grid('w_hair', rows, lambda j, i: (i / 2, 1 - j / N), False)
    for lay in range(3):
        for i in range(17):
            a = .95 + (2 * math.pi - 1.9) * (i + .5 * (lay % 2)) / 16.5; card(a, 25.0 - lay * 1.6 - R.random(), 26 + R.random() * 16 - lay * 2, 1.9, .28 + lay * .22, (R.random() - .5) * .1)
    for a, L, w in ((-.75, 24, 1.0), (.8, 27, 1.1), (-.42, 17, .6), (.30, 10, .5), (.55, 20, .75), (-.12, 8, .42), (-.95, 26, 1.2), (1.0, 28, 1.2)): card(a, 23.6, L, w, .25, (R.random() - .35) * .12 * (1 if a > 0 else -1), True)
    h.obj('Hair', (0, 1.62, .10), H)
    return H

def build():
    b = Msh()
    b.limb('w_cloth', [(0, .60, .0, .17, .13), (0, .72, .0, .165, .125), (0, .90, -.005, .155, .115), (0, 1.02, .0, .135, .10), (0, 1.15, .015, .15, .115), (0, 1.30, .025, .178, .13), (0, 1.40, .02, .19, .115), (0, 1.465, .015, .155, .09), (0, 1.50, .02, .075, .065)], 24, .16)
    b.limb('w_skin', [(0, 1.44, .02, .07, .06), (0, 1.52, .045, .045, .047), (0, 1.60, .075, .044, .046), (.0, 1.68, .09, .05, .05)], 14, .25)
    for sx in (-1, 1): b.tube('w_skin', [(sx * .015, 1.45, .075), (sx * .026, 1.53, .088), (sx * .036, 1.62, .10)], .009); b.tube('w_skin', [(sx * .02, 1.465, .085), (sx * .09, 1.475, .07), (sx * .16, 1.47, .02)], .012)
    for i in range(18):  # 해진 옷단
        a = 6.2832 * i / 18; h = .04 + R.random() * .13; p = lambda y, k: (math.cos(a + k) * .172, y, math.sin(a + k) * .132); q = [b.vert(p(.62, -.17)), b.vert(p(.62, .17)), b.vert(p(.62 - h, .10)), b.vert(p(.62 - h * .8, -.12))]; b.face('w_cloth', q, [(0, .2), (.1, .2), (.1, .05), (0, .05)])
    B = b.obj('Body'); head(B)
    for sx, L in ((1, 'L'), (-1, 'R')):
        X = sx * .195; ey, hy = 1.10, .775
        a = Msh().limb('w_cloth', [(sx * .15, 1.475, .015, .05, .055), (sx * .185, 1.43, .015, .068, .07), (X, 1.33, .015, .066, .068), (X + sx * .006, 1.24, .015, .07, .072)], 14, .22, .5)
        a.limb('w_skin', [(X, 1.30, .015, .036, .038), (X, 1.2, .012, .031, .034), (X, 1.12, .01, .029, .033), (X, 1.08, .01, .027, .03)], 12, .3); A = a.obj('Arm' + L, (sx * .19, 1.43, .015), B)
        f = Msh().limb('w_skin', [(X, 1.135, .008, .026, .028), (X, 1.09, .006, .031, .034), (X, 1.0, .012, .030, .031), (X, .88, .02, .021, .023), (X, hy + .02, .025, .018, .023), (X, hy - .03, .027, .017, .034), (X, hy - .085, .03, .015, .036)], 12, .22)
        for k in range(4):  # 비정상적으로 긴 손가락
            z = .003 + k * .018; y = hy - .08; l = (.135, .155, .16, .14)[k]; c = -sx * .018; f.tube('w_skin', [(X, y + .02, z), (X, y - l * .3, z), (X + c * .5, y - l * .62, z + .006), (X + c * 1.5, y - l, z + .004)], [.0085, .0072, .0068, .003], 7); f.tube('w_maw', [(X + c * 1.35, y - l * .93, z + .005), (X + c * 1.9, y - l * 1.12, z + .002)], [.0042, .001], 5)
        f.tube('w_skin', [(X, hy - .01, .045), (X - sx * .006, hy - .055, .078), (X - sx * .014, hy - .115, .088)], [.012, .009, .003], 7); f.obj('Fore' + L, (X, ey, .01), A)
        H = sx * .078
        l = Msh().limb('w_skin', [(H, .94, 0, .075, .08), (H, .78, .005, .066, .072), (H, .62, .01, .05, .056), (H, .52, .012, .043, .05), (H, .46, .01, .038, .042)], 14, .22).obj('Leg' + L, (H, .90, 0), B)
        s = Msh().limb('w_skin', [(H, .53, .012, .038, .04), (H, .46, .012, .043, .048), (H, .34, -.012, .042, .052), (H, .2, -.005, .029, .034), (H, .09, 0, .026, .032), (H, .05, .005, .03, .04)], 14, .22)
        s.limb('w_skin', [(H, .075, .0, .03, .04), (H, .045, .03, .034, .075), (H, .018, .05, .038, .098), (H, .004, .05, .034, .092)], 14, .1)
        for k in range(5): s.tube('w_skin', [(H + sx * (.026 - k * .013), .02, .12), (H + sx * (.028 - k * .014), .012, .165 - k * .006)], [.0095, .006], 6)
        s.obj('Shin' + L, (H, .49, .012), l)

if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True); textures()
    im = np.zeros((8, 8, 4)); im[..., 3] = 255; save_png(im, 'w_void'); build()
    bpy.ops.export_scene.gltf(filepath=f'{ROOT}/models/ghost.glb', export_format='GLB', export_image_format='NONE', export_animations=False, export_morph=True, export_morph_normal=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{HERE}/ghost.blend', compress=True); print('WRAITH_OK')
