# 실행: blender -b --factory-startup -P build_assets.py
# 텍스처(PNG)와 저폴리 모델(GLB)을 전부 생성한다. 좌표는 고도 기준(Y 위, +Z 앞)으로 쓴다.
import bpy, bmesh, math, os, struct, zlib
import numpy as np
from mathutils import Vector, Matrix, Euler
ROOT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
R = np.random.default_rng(308)
ri = lambda a, b: int(R.integers(a, b + 1))
hexc = lambda h: [int(h[i:i + 2], 16) for i in (1, 3, 5)]

# ---------------- 텍스처 ----------------
class T:
    def __init__(s, w, h, col=None):
        s.w, s.h = w, h; s.a = np.zeros((h, w, 4), float)
        if col: s.rect(col, 0, 0, w, h)
    def rect(s, c, x, y, w, h, al=1.0):
        c = np.array(hexc(c) if isinstance(c, str) else c, float)
        y0, y1, x0, x1 = max(0, y), max(0, y + h), max(0, x), max(0, x + w)
        p = s.a[y0:y1, x0:x1]; p[..., :3] = p[..., :3] * (1 - al) + c * al; p[..., 3] = np.maximum(p[..., 3], 255 * (al > .5)); return s
    def grit(s, n):
        s.a[..., :3] += (R.random((s.h, s.w, 1)) - .5) * n + (R.random((s.h, s.w, 3)) - .5) * n * .25; return s
    def stain(s, c, n, k, al=.3, ymax=None):
        for _ in range(n):
            x, y = ri(0, s.w), ri(0, ymax or s.h)
            for _ in range(k):
                s.rect(c, x, y, ri(1, 3), ri(1, 3), al); x += ri(-2, 2); y += ri(-1, 2)
        return s
    def drip(s, c, n, al=.25):
        for _ in range(n): s.rect(c, ri(0, s.w), ri(0, s.h // 4), ri(1, 2), ri(s.h // 5, s.h // 2), al)
        return s
    def save(s, name):
        d = np.clip(s.a, 0, 255).astype(np.uint8)
        raw = b''.join(b'\0' + d[y].tobytes() for y in range(s.h))
        ch = lambda t, b: struct.pack('>I', len(b)) + t + b + struct.pack('>I', zlib.crc32(t + b))
        open(f'{ROOT}/textures/{name}.png', 'wb').write(b'\x89PNG\r\n\x1a\n' + ch(b'IHDR', struct.pack('>IIBBBBB', s.w, s.h, 8, 6, 0, 0, 0)) + ch(b'IDAT', zlib.compress(raw)) + ch(b'IEND', b''))

def textures():
    t = T(256, 208, '#968d80'); t.rect('#4b6349', 0, 116, 256, 92).rect('#39493a', 0, 114, 256, 3).rect('#2b2a26', 0, 197, 256, 11)
    t.stain('#3c3024', 22, 50, .2, 110).stain('#1e1c14', 26, 50, .16).drip('#32281c', 20)
    for x, y, w, h in ((168, 20, 26, 14), (180, 34, 14, 10), (40, 70, 12, 8)): t.rect('#4d4034', x, y, w, h)
    t.grit(52).save('wall')
    t = T(256, 256)
    cs = ['#857355', '#6a5638', '#998a6b', '#5a4730', '#75623f', '#8f7f63']
    for y in range(8):
        for x in range(8):
            t.rect(cs[ri(0, 5)], x * 32, y * 32, 32, 32).rect('#140e08', x * 32, y * 32, 32, 1, .5).rect('#140e08', x * 32, y * 32, 1, 32, .5)
    t.stain('#19120a', 30, 70, .2).grit(30).save('floor')
    T(128, 128, '#5b5145').stain('#19120c', 22, 60, .22).grit(44).save('ceil')
    t = T(128, 128, '#5f605a')
    for i in range(4): t.rect('#3c3d39', 0, i * 32, 128, 1)
    t.stain('#141c14', 26, 60, .25).drip('#1c241c', 14).grit(36).save('concrete')
    t = T(128, 128, '#26302c')
    for _ in range(90): t.rect('#96aa96', ri(0, 120), ri(0, 127), ri(4, 14), 1, .2)
    t.grit(16).save('water')
    t = T(128, 128, '#93a09a')
    for i in range(8): t.rect('#4d5753', 0, i * 16, 128, 1).rect('#4d5753', i * 16, 0, 1, 128)
    t.stain('#3c2814', 22, 50, .25).drip('#4a2f1a', 9, .3).grit(28).save('tile')
    t = T(128, 128, '#2f2a27')
    for y in range(16):
        for x in range(-1, 8): t.rect(['#5e4a42', '#6a5148', '#534139'][ri(0, 2)], x * 16 + (y % 2) * 8 + 1, y * 8 + 1, 15, 7)
    t.stain('#15120f', 20, 60, .25).grit(34).save('brick')
    T(256, 256, '#3b3a2b').stain('#46482a', 130, 24, .5).stain('#18140e', 110, 26, .4).grit(36).save('ground')
    t = T(256, 256, '#4c4a47')
    for i in range(130):
        x, y = ri(0, 255), ri(0, 255)
        for _ in range(34): t.rect('#2b2a29' if i % 2 else '#64615c', x, y, 4, 1); x += ri(-1, 3); y += 1
    t.grit(36).save('rock')
    t = T(256, 256, '#0d100d')
    for _ in range(54): v = ri(20, 46); t.rect([v, v, v - 6], ri(0, 255), 0, ri(3, 9), 256)
    t.stain('#1a2618', 150, 40, .7).grit(18).save('forest')
    t = T(128, 128)
    for i in range(8): t.rect(['#5b4730', '#4e3c28', '#665038'][i % 3], 0, i * 16, 128, 16).rect('#1a1008', 0, i * 16, 128, 1)
    for _ in range(90): t.rect('#19100a', ri(0, 120), ri(0, 127), ri(6, 30), 1, .45)
    t.grit(28).save('wood')
    T(64, 64, '#8b9088').stain('#5a371e', 16, 20, .4).grit(32).save('metal')
    T(64, 64, '#a7ab9e').stain('#5a4a2e', 12, 18, .35).grit(28).save('enamel')
    T(32, 32, '#26262a').grit(14).save('dark')
    T(32, 32, '#40433f').stain('#5a3018', 8, 14, .4).grit(22).save('iron')
    t = T(64, 64, '#9a988a').stain('#5a4628', 12, 30, .25)
    for _ in range(12): t.rect('#323230', ri(0, 60), 0, 1, 64, .25)
    t.grit(20).save('sheet')
    T(64, 64, '#3f6b42').stain('#14140a', 16, 40, .25).drip('#1c2a14', 14, .3).grit(26).save('curtain')
    t = T(64, 128, '#46564c').rect('#1d2520', 0, 0, 2, 128).rect('#1d2520', 62, 0, 2, 128).rect('#1d2520', 0, 0, 64, 3)
    for i in range(4): t.rect('#151b17', 16, 16 + i * 8, 32, 4)
    for i in range(3): t.rect('#151b17', 16, 96 + i * 8, 32, 4)
    t.rect('#aaaaaa', 51, 60, 5, 12).stain('#502d19', 12, 24, .4).grit(22).save('locker')
    t = T(64, 64, '#808a88').rect('#2f3534', 0, 0, 64, 2).rect('#2f3534', 0, 62, 64, 2).rect('#2f3534', 0, 0, 2, 64).rect('#2f3534', 62, 0, 2, 64)
    t.rect('#d2d2c4', 10, 10, 20, 10).rect('#2a2f2e', 22, 34, 22, 5).stain('#502d19', 6, 20, .3).grit(24).save('drawer')
    t = T(64, 128, '#54443a')
    for y in (10, 70): t.rect('#2e2520', 8, y, 48, 48).rect('#5f4d41', 11, y + 3, 42, 42)
    t.rect('#b0a070', 53, 62, 5, 6).stain('#140a06', 16, 34, .28).grit(24).save('door')
    t = T(64, 128, '#59615f').rect('#2d3231', 0, 0, 64, 3).rect('#c8a030', 4, 88, 56, 10)
    for i in range(0, 56, 12): t.rect('#1a1a1a', 4 + i, 88, 6, 10)
    t.rect('#cccccc', 53, 60, 5, 10).stain('#502d19', 12, 26, .35).grit(26).save('steel')
    T(64, 64, '#bd8a1c').stain('#46280a', 26, 12, .55).stain('#2a0a06', 5, 24, .5).grit(36).save('yellow')
    t = T(64, 64, '#c9a82a')
    for _ in range(8): t.rect('#503c0a', 0, ri(0, 63), 64, 1, .35)
    t.grit(22).save('sleeve')
    T(64, 64, '#4b4743').stain('#14120f', 18, 24, .35).grit(24).save('pants')
    T(32, 32, '#b9b79c').stain('#46422c', 9, 10, .4).grit(28).save('bone')
    T(32, 32, '#b08a6c').grit(14).save('skin')
    T(32, 32, '#1a1512').grit(14).save('hair')
    t = T(64, 80, '#c6c4a8').stain('#50482f', 14, 16, .3)
    for x in (12, 37): t.rect('#0a0806', x, 27, 15, 16).rect('#0a0806', x - 2, 31, 19, 8).rect('#c01414', x + 6, 35, 3, 3)
    t.rect('#14100c', 30, 44, 4, 8).rect('#14100c', 28, 49, 8, 3).rect('#14100c', 18, 57, 28, 14)
    for i in range(7): t.rect('#c6c4a8', 19 + i * 4, 57, 3, 5).rect('#c6c4a8', 19 + i * 4, 66, 3, 5)
    t.rect('#5a4f38', 10, 6, 2, 14).rect('#5a4f38', 12, 14, 6, 1).grit(24).save('skull')
    t = T(64, 80, '#b08a6c').rect('#1a1512', 0, 0, 64, 22).rect('#1a1512', 0, 0, 9, 44).rect('#1a1512', 55, 0, 9, 44)
    for x in (17, 36): t.rect('#ece4d8', x, 34, 11, 6).rect('#1a1010', x + 4, 34, 4, 6).rect('#1a1512', x - 1, 29, 13, 2)
    t.rect('#8a6448', 30, 42, 4, 8).rect('#6d3c34', 24, 60, 16, 2).grit(12).save('face')
    t = T(64, 80, '#aab3b0').stain('#6e7874', 26, 30, .3)
    for r in ((0, 0, 64, 4), (0, 76, 64, 4), (0, 0, 4, 80), (60, 0, 4, 80), (30, 0, 4, 80), (0, 38, 64, 4)): t.rect('#2b2723', *r)
    t.save('window')
    T(16, 16, '#ffe9b8').grit(16).save('lamp')
    t = T(80, 96, '#b9ae90').rect('#222222', 8, 8, 64, 10).rect('#55503f', 8, 24, 30, 32)
    for i in range(8): t.rect('#5d5745', 42, 24 + i * 4, 30, 2).rect('#5d5745', 8, 62 + i * 4, 64, 2)
    t.grit(18).save('news')
    t = T(48, 64, '#3c4a42').rect('#7d1010', 8, 6, 32, 12)
    for y in range(4):
        for x in range(3): t.rect('#a9ada0', 8 + x * 12, 24 + y * 10, 8, 6)
    t.grit(12).save('keypad')
    t = T(64, 96, '#5c6a60').rect('#161a18', 6, 6, 52, 84).rect('#6c7a6e', 8, 8, 48, 80)
    for x in (14, 36): t.rect('#120f0d', x, 18, 14, 30)
    t.rect('#8a1a12', 26, 64, 12, 12).grit(20).save('panel')
    t = T(64, 64)
    for r, n in ((18, 900), (8, 300)):
        for _ in range(n):
            a, d = R.random() * 6.3, R.random() ** 2 * r * 1.6
            x, y = int(32 + math.cos(a) * d), int(32 + math.sin(a) * d)
            t.rect('#7d0a0a' if R.random() < .5 else '#560606', x, y, 2 if d < r else 1, 1)
    t.save('blood')
    t = T(128, 256); t.rect('#2a231d', 59, 60, 11, 196)
    for y in range(8, 210, 4):
        r = 5 + y * .25
        for _ in range(int(r * 1.5)):
            v = ri(16, 38); t.rect([v, v + 8, v], int(64 + (R.random() * 2 - 1) * r), y + ri(-4, 8), ri(3, 8), ri(2, 5))
    t.grit(8); t.save('tree')
    t = T(96, 64)
    for _ in range(110): t.rect('#34281f', ri(6, 74), ri(12, 52), ri(5, 18), 1, .8)
    t.save('scrape')
    t = T(32, 32)
    for y in range(32):
        for x in range(32):
            if (x - 15.5) ** 2 + (y - 15.5) ** 2 < 200: t.rect('#c9c6b4', x, y, 1, 1)
    t.save('moon')

    # --- v2 텍스처 ---
    T(8, 8, '#030202').save('void')
    T(32, 32, '#6e0d0b').stain('#2c0303', 14, 14, .6).stain('#b02a20', 8, 8, .5).grit(26).save('gore')
    T(8, 8, '#ff5a3c').rect('#ffe0b0', 2, 2, 4, 4).save('eyeglow')
    T(32, 32, '#b9b18e').stain('#4e4326', 14, 10, .5).grit(24).save('teeth')
    t = T(32, 32, '#b08a6c').stain('#7a0c0a', 18, 26, .75).stain('#3a0404', 6, 18, .7).grit(16).save('skin_blood')
    T(64, 64, '#8f8779').stain('#3c3024', 14, 30, .25).grit(40).save('plaster')
    t = T(64, 64, '#a87a18').stain('#46280a', 26, 14, .6).stain('#2a0a06', 14, 40, .6)
    for _ in range(26): t.rect('#4a0705', ri(14, 48), ri(0, 12), ri(1, 4), ri(12, 50), .75)
    t.grit(38).save('yellow_gore')
    t = T(96, 128, '#a9a487').stain('#4a4128', 40, 26, .3).stain('#2a2114', 14, 34, .25)
    yy, xx = np.mgrid[0:128, 0:96]
    for cx in (30, 66):  # 깊게 꺼진 눈구멍
        d = np.sqrt(((xx - cx) / 15.) ** 2 + ((yy - 80) / 17.) ** 2)[..., None]
        t.a[..., :3] = t.a[..., :3] * np.clip((d - .72) * 1.9, 0, 1)
    d = np.sqrt(((xx - 48) / 7.) ** 2 + ((yy - 104) / 11.) ** 2)[..., None]; t.a[..., :3] *= np.clip((d - .6) * 2.2, 0, 1)
    for cx in (12, 84):
        d = np.sqrt(((xx - cx) / 13.) ** 2 + ((yy - 108) / 16.) ** 2)[..., None]; t.a[..., :3] *= np.clip(d * .8 + .15, 0, 1)
    for x0, y0, dx in ((40, 4, 1), (70, 30, -1), (20, 40, 1)):
        x, y = x0, y0
        for _ in range(34): t.rect('#1c150c', x, y, 2, 1, .9); y += 1; x += ri(-1, 1) + (dx if _ % 4 == 0 else 0)
    for cx in (30, 66):
        for _ in range(9): t.rect('#3d0504', cx + ri(-9, 9), 92, ri(1, 2), ri(10, 34), .8)  # 눈물처럼 흐른 피
    t.grit(26).save('skull2')
    # 307호 얼굴: 창백한 사람 얼굴, 귀까지 찢어진 미소
    T(64, 64, '#a39c86').stain('#4d4a34', 26, 26, .28).stain('#5c1410', 7, 16, .5).drip('#3a3524', 8, .25).grit(22).save('dead')
    t = T(128, 192, '#b8b09a').stain('#6f6a55', 40, 30, .14).stain('#8c8a78', 30, 20, .2)
    yy, xx = np.mgrid[0:192, 0:128]; X = xx - 64.
    ell = lambda cx, cy, a, b: np.sqrt(((xx - cx) / a) ** 2 + ((yy - cy) / b) ** 2)[..., None]
    def mul(f): t.a[..., :3] *= np.clip(f, 0, 1)
    mul(1.12 - (np.abs(X)[..., None] / 64) ** 2.2 * .75)
    for cx in (40, 88): mul(.30 + ell(cx, 84, 23, 17) * .72)          # 꺼진 눈두덩
    for cx in (24, 104): mul(.45 + ell(cx, 128, 15, 24) * .6)          # 패인 볼
    mul(.55 + ell(64, 126, 13, 5) * .5)
    for cx, sg in ((40, 1), (88, -1)):                                 # 안쪽으로 처진 검은 눈
        e = ((np.abs(xx - cx) < 13) & (np.abs(yy - 85 - (xx - cx) * .22 * sg) < 5.6 * np.sqrt(np.clip(1 - ((xx - cx) / 13.) ** 2, 0, 1))))
        t.a[e, :3] = (6, 4, 4)
    for _ in range(1100):                                              # 오른눈 주위의 피
        a, r = R.random() * 6.3, R.random() ** .6; x, y = int(91 + math.cos(a) * r * 19), int(84 + math.sin(a) * r * 14)
        if abs(x - 88) > 11 or abs(y - 85) > 5: t.rect('#5e0a08' if R.random() < .6 else '#8a1610', x, y, 2, 1, .65)
    for x in (82, 86, 90, 95, 101): t.rect('#5a0806', x, 90, ri(1, 3), ri(24, 66), .85)
    for x in (37, 43): t.rect('#1d1210', x, 90, 1, ri(12, 30), .6)
    for x in range(15, 114):                                           # 미소: 가운데 143, 입꼬리 112
        q = abs(x - 64) / 49.; c = 145 - 33 * q ** 2.1; h = 1.5 + 6.5 * (1 - q ** 2.4)
        t.rect('#7c1c16', x, int(c - h - 2), 1, int(2 * h + 5), .8); t.rect('#0a0303', x, int(c - h), 1, int(2 * h + 1))
        if x % 5 and h > 2.5: t.rect('#a59b74', x, int(c - h), 1, max(1, int(h - 1))); t.rect('#8f8560', x, int(c + 1), 1, max(1, int(h - 1)))
    for sx in (-1, 1):
        for k in range(26): t.rect('#5e0a08', 64 + sx * (48 + ri(-3, 4)), 110 + ri(-5, 10), ri(1, 4), 1, .7)
        for k in range(22): t.rect('#3a2c22', int(64 + sx * (22 + k * .9)), 116 + k - int(k * k * .045), 1, 1, .5)
    for x0 in (22, 58, 104):                                           # 핏줄
        x, y = x0, ri(4, 20)
        for _ in range(40): t.rect('#54505c', x, y, 1, 1, .5); y += 1; x += ri(-1, 1)
    t.grit(20).save('grin')
    t = T(256, 208, '#8c8477'); t.rect('#44593f', 0, 116, 256, 92).rect('#39493a', 0, 114, 256, 3).rect('#2b2a26', 0, 197, 256, 11)
    t.stain('#2c2016', 34, 70, .28).drip('#241a10', 34, .3)
    for x, y, w, h in ((90, 40, 60, 46), (96, 30, 40, 14), (140, 60, 22, 40), (20, 130, 34, 30)): t.rect('#55483b', x, y, w, h)
    for y in range(34, 90, 8):
        for x in range(94, 158, 16): t.rect('#64443a', x + (y // 8 % 2) * 8, y, 14, 6, .8)
    t.grit(52).save('wall_b')
    t = T(64, 64)  # 피 손자국
    def palm(ox, oy, m):
        for _ in range(520):
            a, r = R.random() * 6.3, R.random() ** .5; t.rect('#6a0907', int(ox + math.cos(a) * r * 9), int(oy + math.sin(a) * r * 10), 1, 1)
        for k in range(5):
            an = -1.57 + (k - 2) * .33 * m; L = (13, 19, 21, 19, 14)[k]
            for q in range(L * 4): t.rect('#7a0b08', int(ox + math.cos(an) * (8 + q / 4) + R.random() * 3), int(oy + math.sin(an) * (8 + q / 4) + R.random() * 3), 2, 1)
        for _ in range(4): t.rect('#5a0605', ox + ri(-7, 7), oy + 6, 1, ri(8, 18))
    palm(32, 36, 1); t.save('handprint')
    t = T(128, 64)
    for x in range(128):
        for k in range(16):
            if R.random() < .7: t.rect('#5c0806' if R.random() < .6 else '#3f0504', x, int(24 + k + math.sin(x * .07) * 5 + R.random() * 3), 2, 1)
    t.save('bloodtrail')
    t = T(64, 64)
    for _ in range(9): t.rect(['#a39a7e', '#8f8870', '#b3ab92'][ri(0, 2)], ri(2, 48), ri(2, 48), ri(8, 14), ri(8, 16))
    t.grit(20).save('papers')

# ---------------- 모델링 도구 ----------------
MATS = {}
def material(n):
    if n in MATS: return MATS[n]
    m = bpy.data.materials.new(n); m.use_nodes = True
    nt = m.node_tree; b = next(x for x in nt.nodes if x.type == 'BSDF_PRINCIPLED'); b.inputs['Roughness'].default_value = 1
    i = nt.nodes.new('ShaderNodeTexImage'); i.image = bpy.data.images.load(f'{ROOT}/textures/{n}.png'); i.interpolation = 'Closest'
    nt.links.new(i.outputs['Color'], b.inputs['Base Color']); MATS[n] = m; return m
g2b = lambda p: Vector((p[0], -p[2], p[1]))

class M:
    """면을 모아 오브젝트 하나로 만든다"""
    def __init__(s): s.v, s.f, s.uv, s.m, s.names = [], [], [], [], []
    def face(s, mat, pts, uvs):
        if mat not in s.names: s.names.append(mat)
        k = len(s.v); s.v += [tuple(p) for p in pts]; s.f.append(list(range(k, k + len(pts)))); s.uv += list(uvs); s.m.append(s.names.index(mat)); return s
    def box(s, mat, c, d, rot=(0, 0, 0), taper=1.0, fit=True):
        e = Euler(rot).to_matrix(); c = Vector(c)
        P = lambda a, b, q: c + e @ Vector((a * d[0] / 2 * (taper if b > 0 else 1), b * d[1] / 2, q * d[2] / 2 * (taper if b > 0 else 1)))
        for F, w, h in ((((-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)), d[0], d[1]), (((1,-1,-1),(-1,-1,-1),(-1,1,-1),(1,1,-1)), d[0], d[1]),
                  (((1,-1,1),(1,-1,-1),(1,1,-1),(1,1,1)), d[2], d[1]), (((-1,-1,-1),(-1,-1,1),(-1,1,1),(-1,1,-1)), d[2], d[1]),
                  (((-1,1,1),(1,1,1),(1,1,-1),(-1,1,-1)), d[0], d[2]), (((-1,-1,-1),(1,-1,-1),(1,-1,1),(-1,-1,1)), d[0], d[2])):
            u, v = (1, 1) if fit else (w, h)
            s.face(mat, [P(*q) for q in F], [(0, 0), (u, 0), (u, v), (0, v)])
        return s
    def loft(s, mat, rings, n=8, cap=True, uv=None):
        """rings: (중심, 반지름x, 반지름z) 목록. 인체·병 같은 둥근 형태"""
        rs = [[Vector((c[0] + math.cos(2 * math.pi * i / n) * a, c[1], c[2] + math.sin(2 * math.pi * i / n) * b)) for i in range(n)] for c, a, b in rings]
        for j in range(len(rs) - 1):
            for i in range(n):
                k = (i + 1) % n; pts = [rs[j][k], rs[j][i], rs[j + 1][i], rs[j + 1][k]]
                s.face(mat, pts, [uv(p) for p in pts] if uv else [((i + 1) / n * 2, j / (len(rs) - 1)), (i / n * 2, j / (len(rs) - 1)), (i / n * 2, (j + 1) / (len(rs) - 1)), ((i + 1) / n * 2, (j + 1) / (len(rs) - 1))])
        if cap:
            for r in (rs[0], rs[-1][::-1]): s.face(mat, r, [uv(p) for p in r] if uv else [(.5 + math.cos(2 * math.pi * i / n) / 2, .5 + math.sin(2 * math.pi * i / n) / 2) for i in range(n)])
        return s
    def tube(s, mat, pts, r, n=6):
        pts = [Vector(p) for p in pts]
        for a, b in zip(pts, pts[1:]):
            d = (b - a); q = d.to_track_quat('Z', 'Y').to_matrix(); L = d.length
            ring = lambda o: [o + q @ Vector((math.cos(2 * math.pi * i / n) * r, math.sin(2 * math.pi * i / n) * r, 0)) for i in range(n)]
            A, B = ring(a - d.normalized() * r * .4), ring(b + d.normalized() * r * .4)
            for i in range(n):
                k = (i + 1) % n; s.face(mat, [A[i], A[k], B[k], B[i]], [(i / n, 0), ((i + 1) / n, 0), ((i + 1) / n, L * 2), (i / n, L * 2)])
            s.face(mat, A[::-1], [(0, 0)] * n); s.face(mat, B, [(0, 0)] * n)
        return s
    def obj(s, name, pivot=(0, 0, 0), parent=None):
        me = bpy.data.meshes.new(name); pv = Vector(pivot)
        me.from_pydata([g2b(Vector(p) - pv) for p in s.v], [], s.f)
        for n in s.names: me.materials.append(material(n))
        for p, m in zip(me.polygons, s.m): p.material_index = m
        u = me.uv_layers.new(name='UVMap')
        for i, c in enumerate(s.uv): u.data[i].uv = c
        me.validate(); o = bpy.data.objects.new(name, me); bpy.context.collection.objects.link(o)
        o['pv'] = list(pv); o.location = g2b(pv - (Vector(parent['pv']) if parent else Vector())); o.parent = parent
        return o

def human(kind):
    g = kind == 'ghost'; shirt = 'yellow'; skin = 'bone' if g else 'skin'; w = .86 if g else 1.0
    b = M()
    b.loft('pants', [((0, .86, 0), .13, .09), ((0, .98, 0), .165 * w, .11)], 8)
    b.loft(shirt, [((0, .93, 0), .165 * w, .115), ((0, 1.06, .01), .15 * w, .10), ((0, 1.24, .015), .185 * w, .125), ((0, 1.40, 0), .215 * w, .12), ((0, 1.49, -.01), .17 * w, .09), ((0, 1.54, -.01), .07, .065)], 10)
    b.loft(skin, [((0, 1.5, 0), .05, .05), ((0, 1.62, .015), .045, .045)], 6)
    if g:  # 찢어진 옷 사이로 드러난 갈비뼈
        for i in range(3): b.box(skin, (.075, 1.17 + i * .055, .118 + i * .004), (.13, .018, .03), (0, .25, .1))
    body = b.obj('Body')
    uv = lambda p: (.5 + p[0] / .27, (p[1] - 1.585) / .31) if p[2] > -.01 else ((.1 + .06 * p[0], .93) if g else (.5 + p[0], .95))
    if g: rings = [((0, 1.60, .055), .045, .04), ((0, 1.635, .045), .062, .062), ((0, 1.68, .03), .078, .085), ((0, 1.73, .01), .092, .108), ((0, 1.79, -.005), .108, .125), ((0, 1.84, -.015), .098, .115), ((0, 1.878, -.02), .058, .07)]
    else: rings = [((0, 1.60, .04), .05, .045), ((0, 1.64, .025), .072, .075), ((0, 1.70, .01), .088, .10), ((0, 1.77, 0), .095, .112), ((0, 1.84, -.01), .092, .108), ((0, 1.885, -.015), .06, .07)]
    M().loft('skull' if g else 'face', rings, 10, True, uv).obj('Head', (0, 1.6, 0), body)
    L = 1.12 if g else 1.0
    for sx, S in ((1, 'L'), (-1, 'R')):
        X = sx * .215 * w; ey = 1.44 - .30 * L; hy = ey - .28 * L
        a = M().loft(shirt, [((X, ey, 0), .042, .042), ((X, ey + .16, 0), .052, .055), ((X * .98, 1.45, -.005), .062, .062), ((X * .9, 1.49, -.005), .035, .045)], 7).obj('Arm' + S, (X, 1.44, 0), body)
        f = M().loft(shirt, [((X, ey - .13, 0), .043, .043), ((X, ey + .01, 0), .043, .043)], 7).loft(skin, [((X, hy, .005), .02, .022), ((X, ey - .1, 0), .03, .03)], 6)
        f.box(skin, (X, hy - .04, .005), (.035, .09, .07))
        for k in range(4): f.box(skin, (X + sx * .004, hy - (.13 if g else .11), -.025 + k * .02), (.013, .11 if g else .07, .013), (-.1 + k * .07, 0, 0))
        f.box(skin, (X, hy - .07, .05), (.014, .07, .014), (-.6, 0, 0)); f.obj('Fore' + S, (X, ey, 0), a)
        H = sx * .085
        l = M().loft('pants', [((H, .47, 0), .058, .062), ((H, .70, .005), .072, .08), ((H, .93, 0), .085, .095)], 7).obj('Leg' + S, (H, .92, 0), body)
        M().loft('pants', [((H, .07, -.01), .055, .058), ((H, .28, -.01), .058, .068), ((H, .49, 0), .056, .06)], 7).box('dark', (H, .035, .045), (.085, .07, .25), taper=.8).obj('Shin' + S, (H, .48, 0), l)

def bed():
    m = M(); e = 'enamel'
    for z, h in ((-1, 1.0), (1, .82)):
        m.tube(e, [(-.46, 0, z), (-.46, h - .14, z), (-.36, h, z), (.36, h, z), (.46, h - .14, z), (.46, 0, z)], .026)
        m.tube(e, [(-.46, .42, z), (.46, .42, z)], .02)
        for x in (-.23, 0, .23): m.tube(e, [(x, .42, z), (x, h, z)], .012, 5)
    for x in (-.45, .45): m.box('iron', (x, .42, 0), (.04, .06, 2))
    m.box('sheet', (0, .52, 0), (.88, .16, 1.92)); m.box('sheet', (0, .65, -.72), (.6, .12, .36), (.12, 0, 0), .85); m.box('curtain', (.02, .61, .35), (.93, .05, 1.1), (0, .06, 0))
    m.obj('Bed')
def screen():
    m = M()
    for q in range(3):
        x0 = -1.5 + q; z0 = .16 if q % 2 else -.16; z1 = -z0
        P = lambda u, y: (x0 + u, y, z0 + (z1 - z0) * u)
        m.tube('enamel', [P(.03, 0), P(.03, 1.75), P(.12, 1.88), P(.88, 1.88), P(.97, 1.75), P(.97, 0)], .02)
        m.tube('enamel', [P(.03, .22), P(.97, .22)], .012)
        N = 16
        for i in range(N):
            u0, u1 = .06 + .88 * i / N, .06 + .88 * (i + 1) / N
            off = lambda i: .045 * (1 if i % 2 else -1)
            a, b, c, d = P(u0, .26), P(u1, .26), P(u1, 1.8), P(u0, 1.8)
            F = lambda p, i: (p[0], p[1], p[2] + off(i))
            m.face('curtain', [F(a, i), F(b, i + 1), F(c, i + 1), F(d, i)], [(i / N, 0), ((i + 1) / N, 0), ((i + 1) / N, 1), (i / N, 1)])
    m.obj('Screen')
def bottle(m, x, y, z, h=.2, r=.04, mat='enamel'):
    m.loft(mat, [((x, y, z), r, r), ((x, y + h * .6, z), r, r), ((x, y + h * .75, z), r * .45, r * .45), ((x, y + h, z), r * .5, r * .5)], 7)
def cart():
    m = M(); m.box('enamel', (0, .85, 0), (1, .04, .55)); m.box('metal', (0, .52, 0), (.92, .5, .5))
    for i in range(3): m.box('drawer', (0, .35 + i * .165, .255), (.84, .155, .03))
    for x in (-.47, .47):
        for z in (-.24, .24): m.tube('metal', [(x, .08, z), (x, .9, z)], .018); m.loft('dark', [((x, 0, z), .02, .05), ((x, .05, z), .03, .06), ((x, .09, z), .02, .04)], 6)
        m.tube('metal', [(x, .95, -.24), (x, .95, .24)], .015)
    for x, z, h, r in ((-.2, .05, .24, .05), (-.05, -.1, .18, .035), (.12, .08, .25, .05), (.3, -.08, .15, .03)): bottle(m, x, .87, z, h, r)
    m.box('blood', (0, .875, .1), (.5, .002, .3)); m.box('metal', (-.36, .885, .1), (.2, .02, .12)); m.obj('Cart')
def locker():
    m = M().box('metal', (0, 1, 0), (.5, 2, .5)); m.obj('Locker')
    M().box('locker', (0, 1.0, .262), (.48, 1.94, .02)).obj('Door', (-.24, 1, .26))
def lamp():
    m = M().tube('dark', [(-.4, .5, 0), (-.4, .08, 0)], .012, 4).tube('dark', [(.4, .5, 0), (.4, .08, 0)], .012, 4)
    m.box('enamel', (0, .06, 0), (1.3, .08, .34), taper=.7); m.obj('Lamp'); M().box('lamp', (0, .01, 0), (1.2, .03, .2)).obj('Glow')
def hand(kind):
    m = M(); q = 'skin'
    m.tube('sleeve', [(.05, -.06, .10), (.10, -.12, .27), (.24, -.27, .62)], .072, 10).tube('sleeve', [(.045, -.054, .088), (.052, -.062, .108)], .08, 10)
    m.box(q, (.022, -.035, .045), (.07, .085, .12), (.5, .5, .2), .9)
    for k in range(4): m.box(q, (-.012, -.036, -.055 + k * .031), (.075, .028, .027), (0, 0, -.35)).box(q, (-.046, .002, -.055 + k * .031), (.026, .06, .027), (0, 0, -.12))
    m.box(q, (.034, .035, -.035), (.026, .03, .09), (0, .25, 0))
    if kind == 'flash':
        m.tube('dark', [(0, .01, .10), (0, .01, -.16)], .032, 10); m.tube('dark', [(0, .01, -.16), (0, .01, -.21)], .046, 10); m.tube('dark', [(0, .01, -.21), (0, .01, -.27)], .06, 10)
        m.tube('lamp', [(0, .01, -.26), (0, .01, -.278)], .05, 10); m.box('iron', (0, .047, -.05), (.014, .012, .04))
    else:
        m.tube('wood', [(0, .01, .09), (0, .01, -.08)], .02, 6); m.box('iron', (0, .01, -.09), (.03, .07, .015)); m.box('metal', (0, .015, -.22), (.008, .045, .25), taper=.75)
    m.obj('Hand')
def generator():
    m = M().box('iron', (0, .12, 0), (2, .24, 1)); m.box('steel', (-.35, .7, 0), (1.1, .95, .8)); m.tube('metal', [(.25, .72, 0), (.9, .72, 0)], .33, 12)
    for i in range(5): m.tube('iron', [(.34 + i * .12, .72, 0), (.37 + i * .12, .72, 0)], .37, 12)
    m.tube('iron', [(-.6, 1.1, -.2), (-.6, 1.8, -.2), (-.6, 3.2, -.2)], .07); m.box('panel', (-.35, .8, .41), (.4, .5, .04)); m.obj('Generator')
def fusebox():
    M().box('panel', (0, 0, .06), (.55, .82, .12)).tube('dark', [(0, -.4, .05), (0, -1.4, .05)], .03).obj('Box')
    M().tube('iron', [(.32, 0, .08), (.32, .28, .16)], .018).tube('blood', [(.32, .24, .15), (.32, .33, .18)], .032).obj('Lever', (.32, 0, .08))
def furniture():
    def desk():
        m = M().box('wood', (0, .74, 0), (1.5, .05, .7)); m.box('wood', (.5, .36, 0), (.45, .72, .62))
        for i in range(3): m.box('drawer', (.5, .14 + i * .23, .315), (.4, .2, .02))
        for z in (-.3, .3): m.box('wood', (-.7, .36, z), (.06, .72, .06))
        m.box('news', (-.25, .772, .05), (.24, .01, .32), (0, .3, 0)); m.box('sheet', (.05, .775, -.05), (.22, .012, .3), (0, -.2, 0)); bottle(m, .5, .765, -.1, .14, .05); m.obj('Desk')
    def chair():
        m = M().box('wood', (0, .45, 0), (.44, .04, .42)); m.box('wood', (0, .85, -.2), (.42, .28, .03), (-.1, 0, 0))
        for x in (-.19, .19): m.tube('iron', [(x, 0, .18), (x, .45, .18)], .015, 5); m.tube('iron', [(x, 0, -.2), (x, 1, -.22)], .015, 5)
        m.obj('Chair')
    def shelf():
        m = M()
        for x in (-.6, .6):
            for z in (-.2, .2): m.box('iron', (x, .95, z), (.04, 1.9, .04))
        for i in range(4): m.box('metal', (0, .15 + i * .55, 0), (1.24, .03, .44))
        for i in range(9): bottle(m, -.5 + (i % 5) * .22, .165 + (i % 3) * .55, ri(-10, 10) / 100, .16 + ri(0, 8) / 100, .04)
        m.box('wood', (.3, 1.4, 0), (.4, .25, .3)); m.box('sheet', (-.3, .8, 0), (.35, .16, .3)); m.obj('Shelf')
    def morgue():
        m = M().box('metal', (0, 1.2, -.5), (.96, 2.4, .9)); m.obj('Frame')
        for i in range(3):
            M().box('drawer', (0, .45 + i * .76, -.03), (.86, .68, .06)).box('metal', (0, .2 + i * .76, -.48), (.74, .03, .84)).obj(f'Drawer{i}', (0, .45 + i * .76, 0))
    def gurney():
        m = M().box('metal', (0, .8, 0), (.7, .04, 1.95)); m.loft('sheet', [((0, .82, 0), .33, .95), ((0, .95, -.05), .26, .86), ((0, 1.06, -.1), .13, .72)], 10)
        for z in (-.8, .8):
            m.tube('metal', [(-.3, .06, z), (.3, .8, -z)], .015, 5)
            for x in (-.3, .3): m.tube('dark', [(x - .02, .06, z), (x + .02, .06, z)], .06, 8)
        m.obj('Gurney')
    def wheelchair():
        m = M().box('dark', (0, .5, 0), (.44, .04, .42)); m.box('dark', (0, .8, -.22), (.42, .5, .03), (-.12, 0, 0))
        for x in (-.27, .27):
            ring = [(x, .3 + .3 * math.sin(a * math.pi / 6), -.08 + .3 * math.cos(a * math.pi / 6)) for a in range(13)]; m.tube('iron', ring, .014, 4)
            for a in range(6): m.tube('metal', [(x, .3, -.08), ring[a * 2]], .005, 3)
            m.tube('metal', [(x * .85, .1, .3), (x * .85, .52, .22), (x * .85, .72, .2), (x * .85, .72, -.2), (x * .85, 1.08, -.27), (x * .85, 1.08, -.4)], .014, 5); m.tube('dark', [(x * .85 - .01, .08, .3), (x * .85 + .01, .08, .3)], .08, 8)
        m.obj('Wheelchair')
    def lantern():
        m = M().box('iron', (0, .3, 0), (.18, .04, .18), taper=.4); m.box('iron', (0, 0, 0), (.18, .03, .18)); m.tube('iron', [(0, .32, 0), (0, .42, 0)], .01, 4)
        for x in (-.07, .07):
            for z in (-.07, .07): m.box('iron', (x, .15, z), (.015, .28, .015))
        m.obj('Lantern'); M().box('lamp', (0, .13, 0), (.08, .16, .08)).obj('Glow')
    def tree():
        m = M()
        for a in (0, math.pi / 3, 2 * math.pi / 3):
            c, s = math.cos(a) * 1.6, math.sin(a) * 1.6; m.face('tree', [(-c, 0, -s), (c, 0, s), (c, 6.4, s), (-c, 6.4, -s)], [(0, 0), (1, 0), (1, 1), (0, 1)])
        m.obj('Tree')
    def door(t): return lambda: M().box(t, (.7, 1.13, 0), (1.4, 2.26, .07)).obj('Leaf')
    def fuse(): M().tube('enamel', [(-.09, .04, 0), (.09, .04, 0)], .035, 8).tube('metal', [(-.13, .04, 0), (-.08, .04, 0)], .04, 8).tube('metal', [(.08, .04, 0), (.13, .04, 0)], .04, 8).obj('Fuse')
    def ladder():
        m = M()
        for x in (-.22, .22): m.tube('iron', [(x, 0, 0), (x, 3, 0)], .022, 5)
        for i in range(9): m.tube('iron', [(-.22, .25 + i * .32, 0), (.22, .25 + i * .32, 0)], .015, 5)
        m.obj('Ladder')
    return dict(desk=desk, chair=chair, shelf=shelf, morgue=morgue, gurney=gurney, wheelchair=wheelchair, lantern=lantern, tree=tree, door=door('door'), steel_door=door('steel'), fuse=fuse, ladder=ladder)

def wraith():
    """307호의 귀신. 굽은 등, 벌어지는 턱, 긴 손가락, 빛나는 눈"""
    b = M()
    b.loft('pants', [((0, .86, 0), .115, .08), ((0, .98, 0), .14, .095)], 8)
    b.loft('yellow_gore', [((0, .90, 0), .15, .10), ((0, 1.02, .005), .128, .085), ((0, 1.18, .03), .15, .105), ((0, 1.34, .05), .185, .118), ((0, 1.46, .055), .19, .10), ((0, 1.52, .07), .10, .075), ((0, 1.55, .085), .055, .055)], 12)
    for i in range(12):  # 찢어진 옷단
        a = 2 * math.pi * i / 12; x, z = math.cos(a) * .152, math.sin(a) * .102; h = ri(4, 16) / 100
        b.box('yellow_gore', (x, .91 - h / 2, z), (.05, h, .008), (0, -a + math.pi / 2, 0), 1.3)
    b.box('gore', (.05, 1.2, .118), (.05, .11, .02), (0, .2, .5))
    b.loft('dead', [((0, 1.49, .07), .05, .05), ((0, 1.58, .115), .040, .042), ((0, 1.68, .15), .043, .045)], 9)
    body = b.obj('Body')
    C = [(1.655, .072, .088, .205), (1.68, .083, .097, .200), (1.71, .094, .105, .195), (1.745, .096, .110, .190), (1.775, .100, .117, .185), (1.82, .104, .126, .178), (1.86, .098, .120, .173), (1.895, .076, .096, .168), (1.915, .038, .05, .165)]
    uv = lambda p: (.5 + p[0] / .225, (p[1] - 1.565) / .355) if p[2] > .165 else (.5 + (p[0] / .225) * .3, .93 + (p[1] - 1.75) * .15)
    h = M().loft('grin', [((0, y, z), a, c) for y, a, c, z in C], 16, True, uv)
    front = lambda x, w, z, d: z + d * math.sqrt(max(0, 1 - (x / w) ** 2))
    h.face('grin', [(-.015, 1.695, .298), (.015, 1.695, .298), (.007, 1.755, .302), (-.007, 1.755, .302)], [uv((x, y, 1)) for x, y in ((-.015, 1.695), (.015, 1.695), (.007, 1.755), (-.007, 1.755))])
    h.box('dead', (0, 1.712, .305), (.026, .022, .022), (.25, 0, 0), .7); h.box('dead', (0, 1.735, .302), (.014, .045, .012), (-.12, 0, 0), .7)
    for i in range(-6, 7):
        x = i * .0098; h.box('teeth', (x, 1.648, front(x, .072, .205, .080) - .002), (.0085, .020 + (i % 3 == 0) * .006, .008), (0, x * 7, 0), .7)
    h.box('void', (0, 1.6535, .205), (.13, .004, .15))
    for sx, r in ((-1, .0062), (1, .0040)):
        z = front(.042, .098, .188, .113) + .001; h.loft('eyeglow', [((sx * .042, 1.763 - r, z), r * .5, r * .5), ((sx * .042, 1.763, z), r, r), ((sx * .042, 1.763 + r, z), r * .5, r * .5)], 6)
    h.box('dead', (.103, 1.75, .165), (.014, .062, .036), (0, -.35, 0), 1.2)       # 한쪽 귀는 있고
    h.box('gore', (-.099, 1.75, .165), (.010, .05, .032), (0, .1, 0))              # 한쪽은 뜯겨 나갔다
    for i in range(11):  # 얼굴로 흘러내린 젖은 머리
        x = (-.085, -.07, -.06, -.05, -.03, -.01, .02, .045, .06, .075, .088)[i]; L = (.2, .27, .16, .1, .07, .06, .09, .14, .24, .3, .22)[i]; w = .0035 + R.random() * .004
        z1 = front(x, .108, .178, .132) + .004; z2 = front(min(.09, abs(x) * 1.02), .1, .19, .118) + .008
        a, b2, c = Vector((x * .55, 1.905, .205)), Vector((x, 1.83, z1)), Vector((x * 1.06, 1.83 - L, z2)); t = Vector((w, 0, 0))
        h.face('hair', [b2 - t, b2 + t, a + t, a - t], [(0, 0), (1, 0), (1, 1), (0, 1)]); h.face('hair', [c - t * .4, c + t * .4, b2 + t, b2 - t], [(0, 0), (1, 0), (1, 1), (0, 1)])
    for i in range(64):  # 듬성듬성 남은 긴 머리카락
        a = R.random() * 2 * math.pi
        if math.sin(a) > .55: continue
        y = 1.80 + R.random() * .11; k = 1 - max(0, (y - 1.84)) * 4
        p0 = Vector((math.cos(a) * .108 * k, y, .172 + math.sin(a) * .13 * k)); L = .22 + R.random() * .38; w = .008 + R.random() * .012; t = Vector((-math.sin(a), 0, math.cos(a))) * w
        p1 = p0 + Vector((math.cos(a) * .035, -L * .4, math.sin(a) * .03)); p2 = p1 + Vector((math.cos(a) * -.01 + (R.random() - .5) * .05, -L * .6, (R.random() - .5) * .04))
        h.face('hair', [p0 - t, p0 + t, p1 + t, p1 - t], [(0, 0), (1, 0), (1, 1), (0, 1)]); h.face('hair', [p1 - t, p1 + t, p2 + t * .2, p2 - t * .2], [(0, 0), (1, 0), (1, 1), (0, 1)])
    head = h.obj('Head', (0, 1.66, .15), body)
    j = M().loft('grin', [((0, 1.570, .228), .028, .040), ((0, 1.590, .217), .051, .063), ((0, 1.625, .208), .067, .081), ((0, 1.652, .205), .072, .0875)], 16, True, uv)
    for i in range(-6, 7): x = i * .0096; j.box('teeth', (x, 1.660, front(x, .072, .205, .080) - .010), (.0085, .018 + (i % 4 == 0) * .007, .008), (0, x * 7, 0), .65)
    j.box('gore', (0, 1.6535, .2), (.12, .005, .14)); j.box('gore', (0, 1.66, .215), (.045, .012, .10), (-.1, 0, 0))
    for sx in (-1, 1): j.box('gore', (sx * .069, 1.668, .205), (.004, .05, .05), (-.2, 0, 0))
    j.obj('Jaw', (0, 1.685, .165), head)
    for sx, S in ((1, 'L'), (-1, 'R')):
        X = sx * .19; ey, hy = 1.10, .76
        a = M().loft('yellow_gore', [((X, ey + .02, .055), .036, .038), ((X, ey + .2, .055), .044, .05), ((X * .98, 1.45, .052), .056, .058), ((X * .85, 1.49, .055), .03, .04)], 8).obj('Arm' + S, (X, 1.44, .055), body)
        f = M().loft('yellow_gore', [((X, ey - .10, .055), .04, .042), ((X, ey + .03, .055), .037, .038)], 8).loft('dead', [((X, hy, .06), .017, .02), ((X, ey - .2, .057), .02, .02), ((X, ey - .07, .055), .026, .026)], 7)
        f.box('dead', (X, hy - .045, .06), (.026, .10, .075), (0, 0, 0), 1.1)
        for k in range(4):  # 마디가 셋인 긴 손가락
            z = .028 + k * .022; y = hy - .09; q = (-.12 + k * .08)
            for n, (l, w) in enumerate(((.085, .013), (.07, .011), (.075, .008))): f.box('dead' if n < 2 else 'gore', (X - sx * n * .012, y - l / 2, z + q * (hy - .09 - y) * -.6), (w, l * 1.05, w), (q * .5, 0, -sx * .18 * n)); y -= l * .96
        f.box('dead', (X - sx * .01, hy - .08, .11), (.012, .09, .013), (-.5, 0, 0)).box('gore', (X - sx * .015, hy - .145, .135), (.009, .06, .009), (-.2, 0, 0)); f.obj('Fore' + S, (X, ey, .055), a)
        H = sx * .075
        l = M().loft('pants', [((H, .47, .01), .05, .054), ((H, .70, .012), .06, .068), ((H, .93, 0), .075, .085)], 8).obj('Leg' + S, (H, .92, 0), body)
        q = M().loft('pants', [((H, .20, -.005), .05, .054), ((H, .34, 0), .048, .056), ((H, .49, .01), .048, .052)], 8).loft('dead', [((H, .05, 0), .024, .028), ((H, .24, -.003), .026, .028)], 6)
        q.box('dead', (H, .025, .05), (.07, .035, .19), (.08, 0, 0), .9)
        for k in range(4): q.box('gore', (H - .026 + k * .017, .015, .155), (.012, .018, .05))
        q.obj('Shin' + S, (H, .48, .01), l)

def pieces():
    def ear():
        m = M().loft('skin_blood', [((0, -.045, 0), .012, .009), ((.004, -.02, 0), .021, .011), ((.006, .01, 0), .029, .012), ((.002, .04, 0), .024, .011), ((0, .055, 0), .01, .008)], 9)
        m.box('gore', (-.016, 0, 0), (.022, .075, .02)); m.tube('gore', [(-.018, -.03, 0), (-.03, -.075, .006), (-.026, -.12, 0)], .004, 4); m.box('skin', (.01, .008, .011), (.016, .05, .006), (0, 0, .2)); m.obj('Ear')
    def eyeball():
        rs = [((0, .032 * math.cos(a), 0), max(.002, .032 * math.sin(a)), max(.002, .032 * math.sin(a))) for a in [math.pi - i * math.pi / 7 for i in range(8)]]
        m = M().loft('sheet', rs, 10); m.box('dark', (0, 0, .031), (.022, .022, .006)); m.box('void', (0, 0, .034), (.01, .01, .004)); m.tube('gore', [(0, 0, -.03), (.01, -.03, -.06), (0, -.09, -.07), (.012, -.14, -.06)], .006, 5); m.obj('Eye')
    def foot():
        m = M().loft('skin_blood', [((0, .02, 0), .042, .05), ((0, .1, -.01), .036, .042), ((0, .22, -.01), .046, .05)], 8); m.box('skin_blood', (0, .02, .08), (.08, .05, .2), (.1, 0, 0), .8); m.loft('gore', [((0, .215, -.01), .044, .048), ((0, .235, -.01), .03, .034)], 8); m.tube('bone', [(0, .22, -.01), (0, .29, -.01)], .014, 6)
        for k in range(5): m.box('skin_blood', (-.032 + k * .016, .015, .19), (.014, .024, .035))
        m.obj('Foot')
    def openhand(t):
        def f():  # 왼손. 손바닥이 +Z(보는 쪽)
            m = M().box(t, (0, 0, 0), (.095, .11, .032), (0, 0, 0), 1.06)
            for k, L in enumerate((.075, .092, .10, .088)):
                x = .04 - k * .0265; r = (.5 - k / 3) * .22; y = .055
                for n in range(3): l = L * (.42, .32, .26)[n]; m.box(t, (x + math.sin(r) * (y - .05), y + l / 2, .004 * n * n), (.021 - n * .002, l * 1.04, .022 - n * .002), (.12 * n, 0, -r)); y += l * .97
            m.box(t, (.062, -.008, .012), (.028, .06, .028), (0, 0, -.8)); m.box(t, (.09, .026, .016), (.022, .05, .023), (0, 0, -.45))
            m.tube('sleeve', [(0, -.075, -.004), (-.01, -.24, -.03), (-.03, -.5, -.10)], .05, 9); m.tube('sleeve', [(0, -.066, -.003), (0, -.09, -.005)], .056, 9); m.obj('Hand')
        return f
    def arm():
        m = M().box('skin_blood', (0, -.33, 0), (.07, .1, .035))
        for k in range(4): m.box('skin_blood', (-.026 + k * .0175, -.42, .008), (.015, .09, .017), (.35, 0, 0))
        m.tube('sleeve', [(0, -.27, 0), (.02, 0, 0)], .05, 9); m.tube('gore', [(.02, .005, 0), (.022, .03, 0)], .045, 9); m.tube('bone', [(.02, .02, 0), (.026, .09, 0)], .014, 6); m.obj('Arm')
    def rope_coil():
        m = M()
        for q in range(4): m.tube('sheet', [(math.cos(a * math.pi / 7) * (.15 - q * .008), .03 + q * .032 + .006 * math.sin(a * 2), math.sin(a * math.pi / 7) * (.12 - q * .006)) for a in range(15)], .02, 6)
        m.tube('sheet', [(.14, .1, 0), (.2, .05, .06), (.24, .015, .02)], .018, 6); m.box('sheet', (.0, .09, .12), (.05, .13, .05)); m.obj('Rope')
    def sheath():
        M().box('wood', (0, .012, 0), (.05, .02, .26), taper=.8).box('iron', (0, .012, -.125), (.056, .026, .03)).box('iron', (0, .012, .125), (.04, .024, .02)).box('gore', (.005, .024, -.05), (.03, .002, .09)).obj('Sheath')
    def key():
        m = M(); m.tube('iron', [(math.cos(a * math.pi / 4) * .028, .01, math.sin(a * math.pi / 4) * .028 - .07) for a in range(9)], .007, 6); m.tube('iron', [(0, .01, -.04), (0, .01, .09)], .008, 6)
        for z, l in ((.06, .03), (.078, .022)): m.box('iron', (.016, .01, z), (l, .008, .01))
        m.box('sheet', (-.03, .008, -.1), (.05, .004, .03), (0, .5, 0)); m.obj('Key')
    def tag():
        M().box('enamel', (0, .006, 0), (.13, .008, .07)).box('dark', (0, .011, 0), (.1, .002, .03)).box('gore', (.045, .011, .02), (.03, .003, .025)).tube('sheet', [(-.06, .008, 0), (-.13, .01, .03), (-.17, .01, -.02)], .003, 4).obj('Tag')
    def pipes():
        m = M()
        for x, y, r in ((0, 0, .06), (.15, .03, .04), (.25, 0, .03)): m.tube('iron', [(x, y, -2), (x, y, 2)], r, 8)
        for z in (-1.4, .3, 1.5): m.box('metal', (.12, .06, z), (.42, .03, .05))
        m.tube('metal', [(0, 0, .72), (0, 0, .9)], .08, 8); m.obj('Pipes')
    def ivstand():
        m = M().tube('metal', [(0, .08, 0), (0, 1.8, 0)], .012, 6).tube('metal', [(-.12, 1.75, 0), (-.12, 1.8, 0), (.12, 1.8, 0), (.12, 1.75, 0)], .008, 5)
        for a in range(4): m.tube('metal', [(0, .1, 0), (math.cos(a * 1.57) * .24, .04, math.sin(a * 1.57) * .24)], .012, 5)
        m.box('sheet', (.12, 1.62, 0), (.1, .18, .03)); m.tube('gore', [(.12, 1.54, 0), (.1, 1.2, .05), (.16, .9, .12), (.05, .5, .1)], .004, 4); m.obj('IV')
    def radiator():
        m = M()
        for i in range(8): m.box('enamel', (-.42 + i * .12, .42, 0), (.09, .62, .12))
        m.tube('iron', [(-.5, .16, 0), (.5, .16, 0)], .02, 6); m.obj('Radiator')
    def bodybag():
        M().loft('dark', [((0, .0, 0), .28, .92), ((0, .14, 0), .27, .9), ((0, .27, -.05), .16, .76), ((0, .31, -.1), .05, .6)], 12).box('metal', (0, .315, -.1), (.012, .01, 1.1)).obj('Bag')
    return dict(ear=ear, eyeball=eyeball, foot=foot, arm=arm, hand_open=openhand('skin'), hand_open_blood=openhand('skin_blood'), rope_coil=rope_coil, sheath=sheath, key=key, tag=tag, pipes=pipes, ivstand=ivstand, radiator=radiator, bodybag=bodybag)

def export(name, fn):
    if name == 'ghost': return  # build_wraith.py가 만든다
    bpy.ops.wm.read_factory_settings(use_empty=True); MATS.clear(); fn()
    for o in bpy.data.objects:
        if name not in ('screen', 'tree', 'ghost'):
            bm = bmesh.new(); bm.from_mesh(o.data); bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(o.data); bm.free()
    bpy.ops.export_scene.gltf(filepath=f'{ROOT}/models/{name}.glb', export_format='GLB', export_image_format='NONE', export_animations=False)
    bpy.ops.wm.save_as_mainfile(filepath=f'{ROOT}/blender/{name}.blend', compress=True)

textures()
items = dict(ghost=wraith, man=lambda: human('man'), bed=bed, screen=screen, cart=cart, locker=locker, lamp=lamp, hand_flash=lambda: hand('flash'), hand_knife=lambda: hand('knife'), generator=generator, fusebox=fusebox, **furniture(), **pieces())
for n, f in items.items(): export(n, f)
print('ASSETS_OK', len(items))
