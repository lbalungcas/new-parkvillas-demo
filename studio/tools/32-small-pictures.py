# python 32-small-pictures.py : the two small pictures the page's styles use (src/styles): the colours of the day along
# the slider, and the soft edge of a plan or film that ends inside the window (4 % on every side). As pictures and not as
# CSS gradients, because a browser that meets such gradients for the first time stands still for up to a third of a second.
import os
import numpy as np
from PIL import Image

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'src', 'styles')
DAY = [(0, 'fdf0cd'), (.42, 'f6cf83'), (.66, 'e88a52'), (.82, 'a4567c'), (1, '41416f')]

x, c = (np.arange(256) + .5) / 256, np.array([[int(h[i:i + 2], 16) for i in (0, 2, 4)] for _, h in DAY], float)
line = np.stack([np.interp(x, [a for a, _ in DAY], c[:, k]) for k in range(3)], 1).round().astype('uint8')[None]
Image.fromarray(line).save(os.path.join(OUT, 'day-line.png'), optimize=True)

n = 400; i = np.arange(n); ramp = np.clip(np.minimum(i, n - 1 - i) / (.04 * n), 0, 1)
alpha = Image.fromarray((np.outer(ramp, ramp) * 255).round().astype('uint8'))
Image.merge('LA', (Image.new('L', (n, n), 0), alpha)).save(os.path.join(OUT, 'soft-edge.png'), optimize=True)
