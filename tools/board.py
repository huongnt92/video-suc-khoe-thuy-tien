#!/usr/bin/env python3
"""Board kiểu "triệu chứng : cách chữa" 3x2, 9:16, gạch chân đỏ chạy dần.
Dùng:  python3 board.py spec.json outdir
spec.json = {"boards":[{"rows":[{"left":"Nước tiểu\\nvàng sậm:","right":"Uống nước\\nrâu ngô.",
             "left_icon":"icons/a.png","right_icon":"icons/b.png"}, ...3 rows]}, ...],
             "seconds_per_board":10}
Xuất: board_N.png (ảnh tĩnh đã gạch chân đủ, để đưa vào AI video),
      board_N_clean.png (chưa gạch chân), fallback_N.mp4 (gạch chân tự chạy, không có tay)."""
import json, sys, os, subprocess, math
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
BG = (250, 250, 248); LINE = (215, 215, 212); RED = (214, 48, 58); TXT = (25, 25, 25)
FONT = "/usr/share/fonts/opentype/inter/Inter-Bold.otf"
TOP, BOT = 150, 1830           # vùng nội dung
COLX = [W * 0.27, W * 0.73]    # tâm 2 cột
FPS = 30

def font(sz): return ImageFont.truetype(FONT, sz)

def layout(rows):
    cells, rh = [], (BOT - TOP) / 3
    for r, row in enumerate(rows):
        y0 = TOP + r * rh
        for c, side in enumerate(("left", "right")):
            cells.append(dict(r=r, c=c, y0=y0, rh=rh, text=row[side], icon=row.get(side + "_icon")))
    return cells

def draw_static(cells, ul_progress):
    im = Image.new("RGB", (W, H), BG); d = ImageDraw.Draw(im)
    for r in range(1, 3):
        y = TOP + r * (BOT - TOP) / 3
        d.line([(70, y), (W / 2 - 40, y)], LINE, 3); d.line([(W / 2 + 40, y), (W - 70, y)], LINE, 3)
    d.line([(W / 2, TOP + 20), (W / 2, BOT - 20)], LINE, 3)
    f = font(58)
    for i, cl in enumerate(cells):
        cx, y0, rh = COLX[cl["c"]], cl["y0"], cl["rh"]
        if cl["icon"] and os.path.exists(cl["icon"]):
            ic = Image.open(cl["icon"]).convert("RGBA"); ic = ic.crop(ic.getbbox()); ic.thumbnail((460, int(rh * 0.5)))
            im.paste(ic, (int(cx - ic.width / 2), int(y0 + rh * 0.53 - ic.height)), ic)
        lines = cl["text"].split("\n"); lh = 72
        ty = y0 + rh * 0.56
        maxw = 0
        for k, ln in enumerate(lines):
            w = d.textlength(ln, font=f); maxw = max(maxw, w)
            d.text((cx - w / 2, ty + k * lh), ln, font=f, fill=TXT)
        p = ul_progress[i]
        if p > 0:   # gạch chân hơi cong như bút dạ
            uy = ty + len(lines) * lh + 14; x0 = cx - maxw / 2 - 10; x1 = x0 + (maxw + 20) * p
            pts = [(x, uy + 3 * math.sin((x - x0) / 60)) for x in range(int(x0), int(x1) + 1, 4)]
            if len(pts) > 1: d.line(pts, RED, 9, joint="curve")
    return im

def main(spec_path, out):
    spec = json.load(open(spec_path)); os.makedirs(out, exist_ok=True)
    secs = spec.get("seconds_per_board", 10)
    for b, board in enumerate(spec["boards"], 1):
        cells = layout(board["rows"])
        draw_static(cells, [0] * 6).save(f"{out}/board_{b}_clean.png")
        draw_static(cells, [1] * 6).save(f"{out}/board_{b}.png")
        # thứ tự gạch: trái1, phải1, trái2, phải2, trái3, phải3 — mỗi ô ~0.6s, cách đều
        n = secs * FPS; slot = (secs - 1.0) / 6; fr = f"{out}/_f{b}"; os.makedirs(fr, exist_ok=True)
        for k in range(n):
            t = k / FPS
            prog = [min(1, max(0, (t - 0.3 - i * slot) / 0.6)) for i in range(6)]
            draw_static(cells, prog).save(f"{fr}/{k:04d}.png")
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-framerate", str(FPS), "-i", f"{fr}/%04d.png",
                        "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p", f"{out}/fallback_{b}.mp4"], check=True)
        subprocess.run(["rm", "-rf", fr])

if __name__ == "__main__": main(*sys.argv[1:3])
