import json, sys, os, subprocess, math, numpy as np
sys.path.insert(0, '/home/claude/draw'); import board as B
from PIL import Image
OUT = '/home/claude/hand/out'; os.makedirs(OUT + '/ic', exist_ok=True)
spec = json.load(open('/home/claude/draw/spec.json')); timing = json.load(open('/home/claude/tts/timing.json'))
SECS, LEAD, GAP_L, GAP_R, FPS = 10.0, 0.4, 0.3, 0.7, B.FPS
# icon nhỏ để render nhanh
for bd in spec['boards']:
    for row in bd['rows']:
        for k in ('left_icon', 'right_icon'):
            p = row[k]; q = f"{OUT}/ic/{os.path.basename(p)}"
            if not os.path.exists(q):
                im = Image.open(p).convert('RGBA'); im = im.crop(im.getbbox()); im.thumbnail((460, 280)); im.save(q)
            row[k] = q
# bàn tay + vị trí đầu bút
hand = Image.open('/home/claude/hand/hand_arm.png').convert('RGBA')
SC = 660 / 1131; hand = hand.resize((int(hand.width * SC), int(hand.height * SC)), Image.LANCZOS); HW = hand.width
a = np.array(hand).astype(int)
red = (a[:,:,0] > 150) & (a[:,:,1] < 90) & (a[:,:,2] < 90) & (a[:,:,3] > 128)
ys, xs = np.nonzero(red); i = np.argmin(xs); TIP = (xs[i] + 2, ys[i])
print('tip', TIP, hand.size)
f = B.font(58); from PIL import ImageDraw; dd = ImageDraw.Draw(Image.new('RGB', (10, 10)))
def geom(cl):
    lines = cl['text'].split('\n'); ty = cl['y0'] + cl['rh'] * 0.56
    maxw = max(dd.textlength(l, font=f) for l in lines); cx = B.COLX[cl['c']]
    return cx - maxw / 2 - 10, maxw + 20, ty + len(lines) * 72 + 14
ease = lambda t: t * t * (3 - 2 * t)
full_frames = []
for b, (bd, segs) in enumerate(zip(spec['boards'], timing), 1):
    cells = B.layout(bd['rows']); g = [geom(c) for c in cells]
    starts, t = [], LEAD
    for k, (_, d) in enumerate(segs):
        starts.append((t, max(0.5, d))); t += d + (GAP_L if k % 2 == 0 else GAP_R)
    def tip_at(tt):
        if tt < starts[0][0]:              # tay đi vào từ góc dưới phải
            s = ease(min(1, max(0, (tt - 0.0) / starts[0][0])))
            x0, w, y = g[0]; return (1100 + (x0 - 1100) * s, 2000 + (y - 2000) * s)
        for k, (s0, d) in enumerate(starts):
            x0, w, y = g[k]
            if s0 <= tt <= s0 + d:
                p = (tt - s0) / d; return (x0 + w * p, y + 3 * math.sin(w * p / 60))
            nxt = starts[k + 1][0] if k + 1 < 6 else None
            if nxt and s0 + d < tt < nxt:  # nhấc bút sang ô kế
                q = ease((tt - s0 - d) / (nxt - s0 - d)); ex, ey = x0 + w, y
                nx0, _, ny = g[k + 1]
                return (ex + (nx0 - ex) * q, ey + (ny - ey) * q - 40 * math.sin(math.pi * q))
        s0, d = starts[-1]; x0, w, y = g[-1]; ex, ey = x0 + w, y   # rút tay ra cuối cảnh
        q = ease(min(1, max(0, (tt - s0 - d - 0.6) / 1.0))); return (ex + (1200 - ex) * q, ey + (2100 - ey) * q)
    fr = f'{OUT}/_f{b}'; os.makedirs(fr, exist_ok=True)
    for k in range(int(SECS * FPS)):
        tt = k / FPS
        prog = [min(1, max(0, (tt - s) / d)) for s, d in starts]
        im = B.draw_static(cells, prog).convert('RGBA')
        x, y = tip_at(tt); x += 1.5 * math.sin(tt * 7); y += 1.5 * math.cos(tt * 5)
        im.alpha_composite(hand, (int(x - TIP[0]), int(y - TIP[1]))) if -HW < x - TIP[0] < 1080 and y - TIP[1] < 1920 else None
        im.convert('RGB').save(f'{fr}/{k:04d}.jpg', quality=92)
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(FPS), '-i', f'{fr}/%04d.jpg', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', f'{OUT}/s{b}.mp4'], check=True)
    subprocess.run(['rm', '-rf', fr]); print('board', b, 'done', flush=True)
open(f'{OUT}/l.txt', 'w').write(''.join(f'file s{b}.mp4\n' for b in (1, 2, 3)))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{OUT}/l.txt', '-c', 'copy', f'{OUT}/v.mp4'], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{OUT}/v.mp4', '-i', '/home/claude/tts/out/voice.wav', '-af', 'loudnorm=I=-14:TP=-1.5',
                '-ar', '44100', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', f'{OUT}/video_tay_cam_but.mp4'], check=True)
print('done')
