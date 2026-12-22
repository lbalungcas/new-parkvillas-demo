# python compare-pictures.py <folder> <folder> : how far the pictures of the same name in two folders differ (0 to 255)
import sys,os,numpy as np; from PIL import Image
a,b=sys.argv[1:3]
for f in sorted(os.listdir(a)):
    if not f.endswith('.png') or not os.path.exists(b+'/'+f): continue
    A,B=[np.asarray(Image.open(d+'/'+f).convert('RGB')).astype(int) for d in (a,b)]; d=np.abs(A-B).max(2); print(f'{f:22s} mean {d.mean():.3f}  over 4: {(d>4).mean()*100:.3f} %  over 12: {(d>12).mean()*100:.4f} %  most {d.max()}')
