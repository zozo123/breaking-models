import sys
from PIL import Image, ImageDraw, ImageFilter
import numpy as np
src, dst = sys.argv[1], sys.argv[2]
im = Image.open(src).convert('RGB')
w,h = im.size
# flood fill near-white background from borders on a copy
work = im.copy()
mark = (255,0,255)
seeds = [(0,0),(w-1,0),(0,h-1),(w-1,h-1),(w//2,0),(w//2,h-1),(0,h//2),(w-1,h//2)]
for s in seeds:
    if work.getpixel(s) != mark:
        ImageDraw.floodfill(work, s, mark, thresh=40)
a = np.asarray(work)
bg = (a[...,0]==255)&(a[...,1]==0)&(a[...,2]==255)
alpha = np.where(bg, 0, 255).astype(np.uint8)
al = Image.fromarray(alpha).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.GaussianBlur(0.6))
out = im.convert('RGBA'); out.putalpha(al)
bbox = out.getbbox()
out = out.crop(bbox)
out.save(dst)
print(dst, out.size, 'bg frac', round(bg.mean(),3))
