# 실행: blender -b --factory-startup -P build_audio.py  (numpy만 사용)
import numpy as np, wave, os
OUT = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'audio')); SR = 22050
R = np.random.default_rng(13)
t = lambda d: np.arange(int(SR * d)) / SR
def band(n, lo, hi):  # FFT 대역 잡음 (길이 전체가 이음매 없이 반복됨)
    f = np.fft.rfft(R.standard_normal(n)); q = np.fft.rfftfreq(n, 1 / SR); f *= np.exp(-((np.log(np.maximum(q, 1) / np.sqrt(lo * hi))) / np.log(hi / lo) * 1.6) ** 2); x = np.fft.irfft(f, n); return x / np.abs(x).max()
def sweep(d, a, b, saw=False):
    x = t(d); ph = np.cumsum(a * (b / a) ** (x / d)) / SR; return (2 * (ph % 1) - 1) if saw else np.sin(2 * np.pi * ph)
env = lambda d, k: np.exp(-t(d) * k) * np.minimum(1, t(d) * 400)
def save(n, x, vol=.8):
    x = x / max(1e-6, np.abs(x).max()) * vol
    with wave.open(f'{OUT}/{n}.wav', 'wb') as w: w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes((x * 32767).astype('<i2').tobytes())
def mix(d, *p):
    o = np.zeros(int(SR * d))
    for at, x in p: i = int(at * SR); x = x[:len(o) - i]; o[i:i + len(x)] += x
    return o
N = lambda d, lo, hi, k: band(int(SR * d), lo, hi) * env(d, k)
save('step', N(.16, 120, 700, 32) + sweep(.16, 110, 60) * env(.16, 40) * .6, .5)
save('step_out', N(.2, 500, 3500, 24) , .35)
save('step_wet', N(.32, 700, 4000, 13) + N(.32, 150, 500, 25), .45)
save('step_wood', sweep(.22, 170, 85) * env(.22, 26) + N(.22, 300, 1500, 40) * .6, .6)
save('heart', mix(.6, (0, sweep(.2, 70, 38) * env(.2, 16)), (.19, sweep(.25, 60, 32) * env(.25, 15) * .7)), .9)
save('door', mix(1.2, (0, N(.1, 400, 2500, 40)), (.08, sweep(1, 210, 120, True) * env(1, 3) * (.5 + .5 * np.sin(t(1) * 46)) * .25), (.1, N(1, 200, 900, 5) * .5)), .5)
save('locked', mix(.4, (0, N(.1, 800, 3000, 40)), (.13, N(.1, 700, 2600, 40)), (.24, N(.12, 700, 2600, 40) * .7)), .5)
save('pick', mix(.3, (0, N(.12, 1500, 5000, 30)), (.1, N(.15, 900, 3000, 30) * .6)), .4)
save('key', np.sign(sweep(.07, 900, 900)) * env(.07, 30), .18)
save('bad', np.sign(sweep(.35, 150, 140)) * env(.35, 6), .25)
save('good', mix(.4, (0, np.sign(sweep(.12, 660, 660)) * env(.12, 14)), (.13, np.sign(sweep(.25, 990, 990)) * env(.25, 10))), .2)
save('bang', N(1.4, 60, 500, 5) + sweep(1.4, 85, 28) * env(1.4, 4), .95)
save('scream', (N(1.6, 900, 3200, 2.2) * 1.2 + sweep(1.6, 980, 240, True) * env(1.6, 2) * .5 + sweep(1.6, 1045, 215, True) * env(1.6, 2) * .5 + sweep(1.6, 733, 160, True) * env(1.6, 2) * .4), .95)
w = band(int(SR * 1.8), 1600, 5200) * np.abs(np.sin(t(1.8) * 9)) ** .7 * np.sin(np.pi * t(1.8) / 1.8); save('whisper', w, .4)
save('scrape', band(int(SR * .7), 500, 2600) * (.4 + .6 * np.abs(np.sin(t(.7) * 38))) * np.sin(np.pi * t(.7) / .7), .4)
save('crack', mix(.7, (0, N(.2, 700, 6000, 22)), (.07, N(.3, 200, 1800, 16)), (.2, N(.2, 900, 5000, 26) * .6)), .8)
save('fall', band(int(SR * 3.4), 180, 1500) * np.minimum(1, t(3.4) / 1.5), .6)
save('gasp', band(int(SR * .8), 700, 3600) * np.sin(np.pi * t(.8) / .8) ** 2, .45)
save('power', mix(3, (0, N(.3, 300, 3000, 12)), (.15, sweep(2.8, 24, 98, True) * np.minimum(1, t(2.8)) * np.minimum(1, (2.8 - t(2.8)) * 2) * .5)), .6)
L = 6; x = t(L)
def tone(f): f = round(f * L) / L; return sum(np.sin(2 * np.pi * f * k * x + k) / k for k in range(1, 5))
save('drone', tone(41) + tone(43.5) * .8 + tone(61.7) * .5 + band(L * SR, 60, 240) * 1.2 * (1 + np.sin(2 * np.pi * x / L)), .55)
save('chase', (tone(55) + tone(58.3)) * (.35 + .65 * np.maximum(0, np.sin(2 * np.pi * x * 2.5)) ** 2) + band(L * SR, 900, 2600) * .5 * np.maximum(0, np.sin(2 * np.pi * x * 5)) ** 6, .6)
save('wind', band(L * SR, 180, 900) * (.55 + .45 * np.sin(2 * np.pi * x / L)), .5)
save('drip', mix(L, *[(R.random() * 5.5, sweep(.14, 900 + R.random() * 700, 1900) * env(.14, 30) * R.random()) for _ in range(9)]), .35)
save('hum', tone(100) + tone(50) + band(L * SR, 80, 300) * .6, .4)
