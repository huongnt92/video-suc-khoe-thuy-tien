import json, sys, os, subprocess, wave, struct
sys.path.insert(0, '/home/claude/draw')
import board as B
os.chdir('/home/claude/tts')
spec = json.load(open('/home/claude/draw/spec.json')); timing = json.load(open('timing.json'))
SECS, LEAD, GAP_L, GAP_R = 10.0, 0.4, 0.3, 0.7
SR = 22050
out = 'out'; os.makedirs(out, exist_ok=True)
full = bytearray()
for b, (board, segs) in enumerate(zip(spec['boards'], timing), 1):
    starts, t = [], LEAD
    buf = bytearray(int(SECS * SR) * 2)
    for i, (f, d) in enumerate(segs):
        starts.append((t, d))
        w = wave.open(f); frames = w.readframes(w.getnframes())
        o = int(t * SR) * 2; buf[o:o + len(frames)] = frames
        t += d + (GAP_L if i % 2 == 0 else GAP_R)
    assert t - GAP_R <= SECS, t
    full += buf
    cells = B.layout(board['rows'])
    fr = f'{out}/_f{b}'; os.makedirs(fr, exist_ok=True)
    for k in range(int(SECS * B.FPS)):
        tt = k / B.FPS
        prog = [min(1, max(0, (tt - s) / max(0.5, d))) for s, d in starts]
        B.draw_static(cells, prog).save(f'{fr}/{k:04d}.png')
    subprocess.run(['ffmpeg', '-y', '-v', 'error', '-framerate', str(B.FPS), '-i', f'{fr}/%04d.png', '-c:v', 'libx264',
                    '-preset', 'veryfast', '-crf', '20', '-pix_fmt', 'yuv420p', f'{out}/s{b}.mp4'], check=True)
    subprocess.run(['rm', '-rf', fr])
w = wave.open(f'{out}/voice.wav', 'wb'); w.setnchannels(1); w.setsampwidth(2); w.setframerate(SR); w.writeframes(bytes(full)); w.close()
open(f'{out}/l.txt', 'w').write(''.join(f'file s{b}.mp4\n' for b in (1, 2, 3)))
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-f', 'concat', '-safe', '0', '-i', f'{out}/l.txt', '-c', 'copy', f'{out}/v.mp4'], check=True)
subprocess.run(['ffmpeg', '-y', '-v', 'error', '-i', f'{out}/v.mp4', '-i', f'{out}/voice.wav', '-af', 'loudnorm=I=-14:TP=-1.5',
                '-ar', '44100', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '192k', '-shortest', f'{out}/video_co_giong_doc.mp4'], check=True)
print('done')
