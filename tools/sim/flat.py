import sys,numpy as np
from PIL import Image
im=Image.open(sys.argv[1])
if im.mode=='RGBA':
    a=np.asarray(im).astype(float); al=a[...,3:4]/255; al=np.where(al<0.6,0,1.0)
    rgb=a[...,:3]*al+255*(1-al); Image.fromarray(rgb.astype(np.uint8)).save(sys.argv[2])
else: im.convert('RGB').save(sys.argv[2])
