# 실행: python build_audio2.py  (numpy, scipy) — 사람 비명, 귀신 소리, 연출 효과음 합성
import numpy as np, wave, os
from scipy.signal import lfilter, butter, sosfilt, fftconvolve
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')); SR = 44100; R = np.random.default_rng(308)
t_ = lambda d: np.arange(int(SR * d)) / SR
def bp(x, lo, hi, o=2): return sosfilt(butter(o, [lo, min(hi, SR * .49)], 'band', fs=SR, output='sos'), x)
lp = lambda x, f: sosfilt(butter(2, f, 'low', fs=SR, output='sos'), x); hp = lambda x, f: sosfilt(butter(2, f, 'high', fs=SR, output='sos'), x)
nz = lambda d: R.standard_normal(int(SR * d)); ev = lambda d, k, a=.003: np.exp(-t_(d) * k) * np.minimum(1, t_(d) / a)
crv = lambda d, pts: np.interp(t_(d), [p[0] for p in pts], [p[1] for p in pts])
def mix(d, *p):
    o = np.zeros(int(SR * d))
    for at, x in p: i = int(at * SR); x = x[:max(0, len(o) - i)]; o[i:i + len(x)] += x
    return o
def room(x, d=1.2, w=.3, dark=3500): ir = lp(nz(d) * np.exp(-t_(d) * 5 / d), dark); ir /= np.sqrt((ir ** 2).sum()); return np.concatenate([x, np.zeros(int(SR * d * .7))]) * (1 - w) + fftconvolve(x, ir)[:len(x) + int(SR * d * .7)] * w
def save(n, x, v=.85, fade=.01):
    x = np.nan_to_num(x); x = x / max(1e-9, np.abs(x).max()) * v
    if fade: k = int(SR * fade); x[:min(k, 60)] *= np.linspace(0, 1, min(k, 60)); x[-k:] *= np.linspace(1, 0, k)
    with wave.open(f'{OUT}/{n}.wav', 'wb') as f: f.setnchannels(1); f.setsampwidth(2); f.setframerate(SR); f.writeframes((x * 32767).astype('<i2').tobytes())
def voice(d, f0, F, amp, breath=.06, rough=.0, whisper=False, jit=.012):
    """성대 펄스 + 포먼트 필터. F: 포먼트별 [(시각, Hz)...]"""
    n = int(SR * d); f = crv(d, f0) * (1 + jit * lp(nz(d), 25) * 12) * (1 + .018 * np.sin(2 * np.pi * 5.6 * t_(d))); ph = np.cumsum(f) / SR; p = ph % 1
    src = np.where(p < .62, np.sin(np.pi * p / .62) ** 2, 0); src = np.diff(src, prepend=0) * 40; src *= 1 + .12 * lp(nz(d), 40) * 8
    if rough: sub = np.sign(np.sin(np.pi * ph)); src = src * (1 + rough * .6 * sub) + rough * .8 * nz(d) * np.clip(np.sin(2 * np.pi * p), 0, 1)
    src = nz(d) if whisper else src + breath * nz(d)
    out = np.zeros(n); H = 256; bw = (90, 110, 160, 220, 280)
    for k, tr in enumerate(F):
        fr = crv(d, tr); zi = np.zeros(2); y = np.zeros(n)
        for i in range(0, n, H):
            r = np.exp(-np.pi * bw[k] * (1.5 if whisper else 1) / SR); th = 2 * np.pi * fr[i] / SR; a = [1, -2 * r * np.cos(th), r * r]; y[i:i + H], zi = lfilter([(1 - r) * np.sqrt(1 - 2 * r * np.cos(2 * th) + r * r)], a, src[i:i + H], zi=zi)
        out += y * (1, .8, .55, .35, .22)[k]
    return out * crv(d, amp)
def F5(*seg):  # [(t,F1,F2,F3)] → 포먼트 궤적
    return [[(s[0], s[1 + k]) for s in seg] for k in range(3)] + [[(0, 3700)], [(0, 4600)]]
drive = lambda x, g: np.tanh(x / np.abs(x).max() * g)
A = (900, 1350, 2750)
def cry(word):
    """내 + (귀/눈/다리/팔) + 으아악"""
    P = [voice(.42, [(0, 210), (.1, 300), (.42, 380)], F5((0, 260, 1500, 2500), (.07, 300, 1600, 2600), (.12, 620, 1950, 2700), (.42, 600, 1900, 2700)), [(0, .0), (.02, .35), (.1, .5), (.16, 1), (.36, .9), (.42, .1)], .08, .25)]
    k = bp(nz(.05), 1500, 5000) * ev(.05, 60) * 1.2; gap = np.zeros(int(SR * .05))
    if word == 'ear': P += [gap, k, voice(.75, [(0, 420), (.2, 560), (.75, 470)], F5((0, 330, 900, 2300), (.12, 320, 1500, 2500), (.22, 310, 2250, 3050), (.75, 330, 2200, 3000)), [(0, .5), (.08, 1), (.6, 1), (.75, .5)], .12, .5)]
    if word == 'eye': P += [voice(.7, [(0, 400), (.2, 540), (.7, 430)], F5((0, 260, 1400, 2500), (.06, 380, 900, 2400), (.5, 400, 950, 2400), (.58, 280, 1500, 2500), (.7, 270, 1500, 2500)), [(0, .4), (.08, 1), (.5, 1), (.58, .45), (.7, .1)], .1, .45)]
    if word == 'leg': P += [gap[:1500], k * .5, voice(.3, [(0, 400), (.3, 520)], F5((0, 500, 1700, 2600), (.05, *A), (.3, *A)), [(0, .6), (.05, 1), (.27, 1), (.3, .3)], .1, .4), voice(.6, [(0, 520), (.2, 580), (.6, 460)], F5((0, 400, 1500, 2500), (.06, 330, 2300, 3000), (.6, 330, 2300, 3000)), [(0, .5), (.06, 1), (.5, 1), (.6, .4)], .12, .5)]
    if word == 'arm': P += [gap, bp(nz(.09), 700, 4000) * ev(.09, 22) * .8, voice(.65, [(0, 420), (.2, 570), (.65, 470)], F5((0, 700, 1200, 2500), (.06, *A), (.45, *A), (.6, 420, 1100, 2700), (.65, 400, 1100, 2700)), [(0, .5), (.05, 1), (.5, 1), (.65, .3)], .1, .5)]
    return np.concatenate(P)
def yell(d=1.7, top=640): return voice(d, [(0, 300), (.12, top * .82), (.35, top), (d * .7, top * .9), (d, 260)], F5((0, 400, 1200, 2500), (.12, *A), (d * .75, 980, 1450, 2850), (d, 650, 1100, 2500)), [(0, .1), (.06, .8), (.2, 1), (d * .7, .95), (d * .9, .35), (d, 0)], .14, .75)
for w in ('ear', 'eye', 'leg', 'arm'): c = cry(w); save('cry_' + w, room(drive(mix(len(c) / SR + 1.75, (0, c), (len(c) / SR + .1, yell(1.6, 660) * .95)), 2.6), 1.0, .2), .92)
gasp = lambda d=.55: voice(d, [(0, 200)], F5((0, 500, 1400, 2600), (d, 750, 1500, 2700)), [(0, 0), (d * .6, 1), (d, 0)], whisper=True)
save('wake_yell', room(drive(mix(1.5, (0, yell(.75, 560)), (.85, gasp() * .5)), 2.2), .9, .2), .85)
save('fall_yell', drive(yell(2.6, 600), 2.4), .8)
save('gasp', gasp(.7), .5)
br = np.concatenate([np.concatenate([gasp(.55) * .8, np.zeros(int(SR * .12)), gasp(.7)[::-1] * .6, np.zeros(int(SR * .2))]) for _ in range(3)]); save('panting', br, .4)
# ---- 귀신 ----
def shriek(d, tops, g=4):
    o = 0
    for i, tp in enumerate(tops): o = o + voice(d, [(0, tp * .5), (.05, tp), (d * .3, tp * 1.18), (d * .6, tp * .9), (d, tp * .45)], F5((0, 1000, 1700, 3000), (d * .4, 1250, 2100, 3400), (d, 700, 1300, 2600)), [(0, .6), (.02, 1), (d * .6, 1), (d, 0)], .3, 1.1, jit=.05)
    return drive(o + bp(nz(d), 2200, 7000) * .10 * np.abs(o).max() * ev(d, 1.2), g)
def boom(d=1.6): x = t_(d); return np.sin(2 * np.pi * np.cumsum(95 * np.exp(-x * 5) + 31) / SR) * ev(d, 2.6)
hit = lambda: drive(hp(nz(.35), 900) * ev(.35, 16), 2)
save('jump1', room(drive(mix(1.9, (0, boom() * 1.1), (0, hit() * .7), (0, shriek(1.5, (820, 1130, 610)) * .95)), 1.7), 1.6, .22), .98)
save('jump2', room(drive(mix(1.6, (0, boom(1.4) * 1.2), (0, hit() * .9), (.0, shriek(.95, (1480, 990, 1610), 5) * .9)), 1.8), 1.4, .22), .98)
x = t_(1.8); vio = sum(((np.cumsum(f * (1 + .02 * np.sin(2 * np.pi * (6 + i) * x) + .04 * x)) / SR) % 1 - .5) for i, f in enumerate((1245, 1318, 1397, 1760, 1865, 622))); save('jump3', room(drive(mix(1.8, (0, boom() * 5), (0, hit() * 3), (0, hp(vio, 400) * ev(1.8, 2.2))), 2.2), 1.8, .3), .98)
save('kill', room(drive(mix(2.4, (0, boom(1.8)), (0, shriek(2.1, (700, 1040, 560, 1390), 4)), (.0, hit())), 2), 1.5, .2), .98)
save('ghost_scream_far', lp(room(shriek(2.2, (520, 690)), 3, .75, 1800), 1900), .6)
grow = voice(2.4, [(0, 48), (1, 62), (2.4, 41)], F5((0, 420, 900, 2200), (1.2, 620, 1000, 2300), (2.4, 380, 850, 2200)), [(0, 0), (.4, 1), (1.8, .8), (2.4, 0)], .5, 1.0, jit=.06); save('growl', drive(grow, 2), .7)
def ghost_breath(): p = [voice(1.5, [(0, 90)], F5((0, 480, 1100, 2400), (1.5, 700, 1250, 2500)), [(0, 0), (.9, 1), (1.4, .5), (1.5, 0)], whisper=True), np.zeros(int(SR * .15)), voice(1.9, [(0, 55), (1.9, 44)], F5((0, 650, 1100, 2400), (1.9, 420, 950, 2300)), [(0, 0), (.3, 1), (1.9, 0)], 1.6, 1.0, jit=.07) * .9, np.zeros(int(SR * .45))]; return np.concatenate(p)
save('ghost_breath', ghost_breath(), .6, .0)
W = lambda d, seg, amp: voice(d, [(0, 100)], F5(*seg), amp, whisper=True)
E, EU, IH, AH = (600, 950, 2500), (370, 1300, 2400), (300, 2300, 3000), (850, 1300, 2600)
save('w_dont', room(mix(1.7, (0, bp(nz(.05), 1200, 4000) * ev(.05, 60) * .4), (.03, W(.3, [(0, *E), (.3, *E)], [(0, 0), (.04, 1), (.25, .8), (.3, .2)])), (.38, W(.3, [(0, 300, 1500, 2500), (.07, *E), (.3, *E)], [(0, .2), (.08, 1), (.3, .2)])), (.72, bp(nz(.08), 2800, 7000) * ev(.08, 25) * .35), (.77, W(.22, [(0, *IH), (.22, *IH)], [(0, .3), (.04, 1), (.22, .1)])), (1.02, W(.6, [(0, 260, 1000, 2300), (.09, *AH), (.6, *AH)], [(0, .15), (.1, 1), (.35, .8), (.6, 0)]))), 1.6, .4), .75)
save('w_back', room(mix(1.7, (0, W(.32, [(0, 400, 900, 2400), (.32, 420, 850, 2400)], [(0, 0), (.03, 1), (.32, .3)])), (.36, W(.34, [(0, 350, 1400, 2500), (.06, *E), (.34, *E)], [(0, .2), (.07, 1), (.34, .2)])), (.76, bp(nz(.07), 2500, 6500) * ev(.07, 30) * .3), (.8, W(.7, [(0, 380, 900, 2400), (.7, 360, 850, 2300)], [(0, .3), (.05, 1), (.4, .7), (.7, 0)]))), 1.6, .4), .75)
gig = np.concatenate([np.concatenate([voice(.13, [(0, 420 - i * 17), (.13, 330 - i * 15)], F5((0, 380, 1900, 2700), (.13, 350, 2000, 2800)), [(0, 0), (.02, 1), (.13, 0)], .5, .3), np.zeros(int(SR * (.05 + i * .008)))]) for i in range(9)]); save('giggle', room(gig, 2, .5), .5)
def crackle(d, n, lo, hi): o = np.zeros(int(SR * d)); [o.__iadd__(mix(d, (R.random() ** 1.3 * d * .8, bp(nz(.05), lo, hi) * ev(.05, 90, .0005) * (.3 + R.random())))) for _ in range(n)]; return o
save('neck', room(crackle(.7, 16, 900, 5500) + lp(crackle(.7, 9, 150, 900), 900) * 2, .5, .12), .8)
def wet(d, n): o = np.zeros(int(SR * d)); [o.__iadd__(mix(d, (R.random() * d * .85, bp(nz(.09), 300 + R.random() * 900, 1800 + R.random() * 3000) * ev(.09, 38, .008) * R.random()))) for _ in range(n)]; return o
save('tear', drive(mix(1.5, (0, wet(1.1, 70)), (.1, bp(nz(.8), 700, 4500) * crv(.8, [(0, .1), (.5, .7), (.62, 1), (.8, 0)]) * (.4 + .6 * (np.sin(t_(.8) * 210) > .2))), (.62, boom(.7) * 1.6), (.62, crackle(.5, 14, 600, 5000) * 1.4)), 2.2), .95)
save('bone', drive(mix(1.6, (0, boom(1.4) * 1.5), (0, crackle(.35, 26, 500, 6000) * 1.8), (.02, wet(.6, 30))), 2.4), .97)
save('blood_drip', mix(2.4, *[(a, wet(.12, 4) + bp(nz(.12), 900, 2600) * ev(.12, 50) * .4) for a in (.0, .55, 1.0, 1.7)]), .3)
step = lambda: lp(nz(.25), 420) * ev(.25, 22) * 2 + bp(nz(.25), 900, 3800) * ev(.25, 32, .012) * .35
save('ghost_step', step(), .7); save('ghost_run', mix(1.9, *[(i * .155, step() * (.5 + i * .055)) for i in range(11)]), .85)
save('knock', room(mix(1.5, *[(a, lp(nz(.14), 520) * ev(.14, 34) * 2 + np.sin(2 * np.pi * 132 * t_(.14)) * ev(.14, 30)) for a in (0, .28, .56)]), 1.4, .3), .8)
save('slam', room(drive(mix(1.4, (0, boom(1.0)), (0, lp(nz(.5), 900) * ev(.5, 12) * 1.6), (.03, crackle(.5, 12, 300, 2600))), 2), 1.8, .3), .95)
m = sum(np.sin(2 * np.pi * f * t_(2.2)) * ev(2.2, k) for f, k in ((212, 3), (347, 4), (561, 5), (887, 7), (1430, 9))); save('metal', room(m + hp(nz(2.2), 2000) * ev(2.2, 30) * 2, 2.5, .5), .55)
save('riser', (bp(nz(4), 300, 5000) * .5 + sum(((np.cumsum(crv(4, [(0, f), (4, f * 2.1)])) / SR) % 1 - .5) for f in (110, 116.5, 164, 174))) * crv(4, [(0, 0), (3.9, 1), (4, 0)]) ** 2, .6)
save('rope_snap', mix(1.2, (0, hp(nz(.12), 900) * ev(.12, 40) * 2), (.02, np.sin(2 * np.pi * np.cumsum(crv(.5, [(0, 420), (.5, 80)])) / SR) * ev(.5, 9)), (.05, crackle(.5, 16, 700, 5000))), .9)
save('creak', mix(1.8, (0, bp(((np.cumsum(crv(1.7, [(0, 70), (.6, 128), (1.1, 92), (1.7, 150)]) * (1 + .1 * lp(nz(1.7), 30) * 9)) / SR) % 1 - .5) * crv(1.7, [(0, 0), (.3, 1), (1.4, .7), (1.7, 0)]), 300, 2800))), .45)
save('thunder', room(drive(lp(nz(4.5), 260) * crv(4.5, [(0, 0), (.03, 1), (.5, .5), (.9, .85), (2, .35), (4.5, 0)]) * 4 + mix(4.5, (0, crackle(.7, 40, 300, 4000))), 1.8), 2, .3), .95)
save('light_buzz', bp(np.sign(np.sin(2 * np.pi * 120 * t_(.5))) * (np.repeat(R.random(25) > .4, int(SR * .02))[:int(SR * .5)]), 200, 5000) + nz(.5) * .05, .3)
save('light_die', mix(1.0, (0, hp(nz(.05), 1500) * ev(.05, 90)), (.01, np.sin(2 * np.pi * np.cumsum(crv(.8, [(0, 120), (.8, 30)])) / SR) * ev(.8, 5))), .7)
def note(f, d=3): x = t_(d); return sum(np.sin(2 * np.pi * f * k * (1 + .0004 * k * k) * x) * np.exp(-x * (1.1 + k * .9)) / k ** 1.3 for k in range(1, 7)) * np.minimum(1, x * 300)
save('item', room(mix(2.6, (0, note(587, 2)), (.13, note(698, 2)), (.28, note(880, 2.2) * .9)), 2, .35), .5); save('memory', room(mix(2.8, (0, note(440, 2)), (.2, note(466, 2)), (.42, note(659, 2) * .8))[::1], 2.4, .5), .42)
save('eyes_open', mix(1.4, (0, lp(nz(1.2), 300) * crv(1.2, [(0, 0), (1.1, 1), (1.2, 0)]))), .4)
save('locker', room(mix(.9, (0, m[:int(SR * .5)] * .5 * ev(.5, 8)), (.04, lp(nz(.3), 1400) * ev(.3, 18))), .8, .25), .65)
# ---- 반복음 (이음매 없음) ----
def loopn(d, lo, hi): n = int(SR * d); f = np.fft.rfft(R.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / SR); f *= 1 / (1 + (lo / np.maximum(q, 1)) ** 4) / (1 + (q / hi) ** 4); y = np.fft.irfft(f, n); return y / np.abs(y).max()
def wrap(d, *p):
    n = int(SR * d); o = np.zeros(n)
    for at, x in p: np.add.at(o, (int(at * SR) + np.arange(len(x))) % n, x)
    return o
save('rain', loopn(6, 900, 9000) * .8 + loopn(6, 150, 600) * .5 + wrap(6, *[(R.random() * 6, bp(nz(.02), 2000, 9000) * ev(.02, 200) * R.random() * .25) for _ in range(900)]), .5, 0)
x = t_(4); save('tinnitus', np.sin(2 * np.pi * 6200 * x) * .6 + np.sin(2 * np.pi * 6203.5 * x) * .4 + np.sin(2 * np.pi * 9100 * x) * .15 + loopn(4, 5000, 9000) * .05, .3, 0)
N = dict(A3=220, C4=261.6, D4=293.7, E4=329.6, F4=349.2, Gs3=207.7, B3=246.9, A2=110, F2=87.3, D3=146.8, E2=82.4, E5=659.3, A4=440)
sq = ['A3', 'E4', 'C4', 'E4', 'A3', 'F4', 'D4', 'F4', 'Gs3', 'E4', 'B3', 'E4', 'A3', 'E4', 'C4', 'A4']; T = 1.05; L = T * len(sq)
wob = lambda f: f * (1 + R.normal(0, .0035)); mus = wrap(L, *[(i * T + R.random() * .03, note(wob(N[k]), 4) * (.8 if i % 4 else 1)) for i, k in enumerate(sq)], *[(i * T * 4, note(N[k], 5) * 1.3) for i, k in enumerate(('A2', 'D3', 'E2', 'A2'))]); ir = lp(nz(3) * np.exp(-t_(3) * 1.8), 2500); ir /= np.sqrt((ir ** 2).sum())
rv = fftconvolve(np.concatenate([mus, mus]), ir)[len(mus):2 * len(mus)]; save('title_music', lp(mus * .6 + rv * .6, 3800) + loopn(L, 40, 130) * .35, .6, 0)
save('tension', sum(np.sin(2 * np.pi * round(f * 8) / 8 * t_(8) + 3 * np.sin(2 * np.pi * .125 * t_(8) + i)) for i, f in enumerate((55, 58.2, 110.5, 116.7, 233, 247))) * (.7 + .3 * np.sin(2 * np.pi * .25 * t_(8))) + loopn(8, 200, 900) * 1.5, .5, 0)
print('AUDIO2_OK')
