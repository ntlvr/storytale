import sys, numpy as np, cv2
from PIL import Image
src, out, H_T = sys.argv[1], sys.argv[2], int(sys.argv[3])
im = np.asarray(Image.open(src).convert('RGB')).astype(np.int16)
d = (255 - im).max(2)                       # distance from white
fg = (d > 38).astype(np.uint8)
# фон = белое, связанное с краем; внутренние светлые пятна остаются
bgc = (fg == 0).astype(np.uint8)
n, lab = cv2.connectedComponents(bgc, connectivity=4)
edge = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
cnt = np.bincount(lab.ravel()); big = set(np.where(cnt > 250)[0])
bg = (np.isin(lab, list(edge | big)) & (bgc == 1))
mask = ~bg
# мелкий мусор долой
n2, l2, st, _ = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
keep = np.zeros(n2, bool); keep[1:] = st[1:, 4] > 150
mask = keep[l2]
H0, W0 = mask.shape
def gap(p, n):
    a, b = int(n*0.3), int(n*0.7); seg = p[a:b]; z = np.where(seg == seg.min())[0]; return a + int(z[len(z)//2])
QH = gap(mask.sum(1), H0)
QWT = gap(mask[:QH].sum(0), W0); QWB = gap(mask[QH:].sum(0), W0)
print('cuts', QH, QWT, QWB)
QS = [(0, 0), (0, 1), (1, 0), (1, 1)]
n3, l3, st3, cen3 = cv2.connectedComponentsWithStats(mask.astype(np.uint8), connectivity=8)
owner = np.zeros(n3, int) - 1
for k in range(1, n3):
    if st3[k, 4] < 150: continue
    cx, cy = cen3[k]; r = int(cy >= QH); owner[k] = QS.index((r, int(cx >= (QWB if r else QWT))))
pm = [owner[l3] == i for i in range(4)]
segs = []
for i in range(4):
    xs = np.where(pm[i].any(0))[0]; segs.append((xs.min(), xs.max() + 1))
print('segs', segs)
# масштаб по росту позы покоя
ys = np.where(pm[0].any(1))[0]; sc = H_T / (ys.max() - ys.min())
alpha = cv2.GaussianBlur(mask.astype(np.float32), (0, 0), 0.7)
rgba = np.dstack([im.astype(np.uint8), (np.clip(alpha, 0, 1) * 255).astype(np.uint8)])
rgba[..., 3][~mask] = 0
FW, FH, AY = 400, 240, 236
frames = []
for i, (a, b) in enumerate(segs):
    m = pm[i][:, a:b]; yy, xx = np.where(m); y0, y1 = yy.min(), yy.max()
    if i < 3:
        foot = m[y1 - int((y1 - y0) * 0.08):y1 + 1]; fx = np.where(foot.any(0))[0]; cx = (fx.min() + fx.max()) / 2
    else: cx = (xx.min() + xx.max()) / 2
    crop = rgba[y0:y1 + 1, a:b].copy(); crop[..., 3][~m[y0:y1 + 1]] = 0
    w2, h2 = max(1, round(crop.shape[1] * sc)), max(1, round(crop.shape[0] * sc))
    sm = np.asarray(Image.fromarray(crop).resize((w2, h2), Image.LANCZOS))
    fr = np.zeros((FH, FW, 4), np.uint8); ox = int(round(FW / 2 - cx * sc)); oy = AY - h2 + 1
    xs0, ys0 = max(0, ox), max(0, oy); xs1, ys1 = min(FW, ox + w2), min(FH, oy + h2)
    if ox < 0 or ox + w2 > FW or oy < 0: print('clip', i, ox, ox + w2, oy)
    fr[ys0:ys1, xs0:xs1] = sm[ys0 - oy:ys1 - oy, xs0 - ox:xs1 - ox]
    a2 = fr[..., 3]; a2[a2 < 90] = 0; a2[a2 >= 90] = 255   # чёткий пиксельный край
    frames.append(fr)
sheet = np.hstack(frames)
Image.fromarray(sheet).save(out)
print('scale', sc, 'breath', int(AY - H_T * 0.5))
