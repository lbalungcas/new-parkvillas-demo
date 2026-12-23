"""Put the finished films where the app takes them from (public/media/film) and write their list, src/data/films.json.
   python -I 46-film-list.py        run again whenever films were added; a film that is not in the list is simply not played (and its file taken away)"""
import os, sys, json, math, subprocess
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); import filmpath as FP
ROOT = os.path.abspath(HERE + '/../..'); SRC = ROOT + '/studio/work/film/out/'; DST = ROOT + '/public/media/film/'; os.makedirs(DST, exist_ok=True); o, size = {}, 0
# The same film (nothing is encoded again), marked as sRGB like the pictures: Safari shows a film without that mark a little lighter than a
# picture of the same colours, which would be a jump wherever the one takes over from the other. Written into the stream first, then into the file's head
MARK = b'colrnclx\x00\x01\x00\x0d\x00\x01'
def put(q):
    if os.path.exists(DST + q) and os.path.getmtime(DST + q) >= os.path.getmtime(SRC + q) and MARK in open(DST + q, 'rb').read(1 << 16): return
    run, t = lambda a, b, *more: subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', a, '-c', 'copy', *more, '-movflags', '+faststart', b], check=True), DST + q + '.part.mp4'
    run(SRC + q, t, '-bsf:v', 'h264_metadata=colour_primaries=1:transfer_characteristics=13:matrix_coefficients=1'); run(t, DST + q); os.remove(t)
for f in sorted(os.listdir(SRC)):
    if not f.endswith('.mp4') or f.endswith('-s.mp4') or not os.path.exists(SRC + f[:-4] + '-s.mp4'): continue
    k = f[:-4]; move, when, asp = k.rsplit('-', 2); a, b = move.split('-')
    if a == 'enter' and when == 'day': continue        # the tower stands in the evening: nobody comes from it by day
    for q in (f, k + '-s.mp4'):
        put(q); size += os.path.getsize(DST + q)
    d = subprocess.run(['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'csv=p=0', SRC + f], capture_output=True, text=True).stdout.strip(); o[k] = dict(secs=round(float(d), 2))
    if a in ('enter', 'leave'):        # where the tower picture has to lie for the film to take over from it; the villa's is told from the middle of its storey
        s = dict(FP.Film(b, asp == 'tall').start)
        if b.startswith('villa'): n = next(v for v in json.load(open(ROOT + '/src/data/tower.json'))['floors'] if v['n'] == FP.split(b)[1]); s['y'] = round(s['y'] - (n['top'] + n['bot']) / 2, 2)
        c = FP.Film(b, asp == 'tall'); s['grow'], s['n'] = round(math.log(c.s1 / c.s0), 4), c.F['n']; o[k]['start'] = s        # and how it zooms from there
for q in os.listdir(DST):
    if q.removesuffix('.mp4').removesuffix('-s') not in o: os.remove(DST + q); print('taken away:', q)
json.dump(o, open(ROOT + '/src/data/films.json', 'w', newline='\n'), indent=1); print(len(o), 'films,', round(size / 1e6, 1), 'MB:', ' '.join(o))
