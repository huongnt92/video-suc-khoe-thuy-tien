import sys, os, numpy as np
from PIL import Image, ImageFilter
from collections import deque
def cut(path, out, tol=28):
    im = Image.open(path).convert('RGBA'); a = np.array(im).astype(int); h, w = a.shape[:2]
    border = np.concatenate([a[0,:,:3], a[-1,:,:3], a[:,0,:3], a[:,-1,:3]])
    bg = np.median(border, axis=0)
    dist = np.abs(a[:,:,:3] - bg).max(axis=2)
    cand = dist < tol; mask = np.zeros((h, w), bool); q = deque()
    for x in range(w):
        for y in (0, h-1):
            if cand[y,x] and not mask[y,x]: mask[y,x] = True; q.append((y,x))
    for y in range(h):
        for x in (0, w-1):
            if cand[y,x] and not mask[y,x]: mask[y,x] = True; q.append((y,x))
    while q:
        y, x = q.popleft()
        for dy, dx in ((1,0),(-1,0),(0,1),(0,-1)):
            ny, nx = y+dy, x+dx
            if 0 <= ny < h and 0 <= nx < w and cand[ny,nx] and not mask[ny,nx]:
                mask[ny,nx] = True; q.append((ny,nx))
    alpha = Image.fromarray(((~mask) * 255).astype('uint8')).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(1.2))
    im.putalpha(alpha); bb = alpha.getbbox()
    (im.crop(bb) if bb else im).save(out)
os.makedirs(sys.argv[2], exist_ok=True)
for f in sorted(os.listdir(sys.argv[1])):
    cut(os.path.join(sys.argv[1], f), os.path.join(sys.argv[2], f))
print('ok')
