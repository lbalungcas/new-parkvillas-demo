# python recording-to-video.py <folder of a recording> <out.mp4> [crf] : the recorded pictures at their times, 30 a second
import json,sys,os,subprocess,numpy as np
D,O=sys.argv[1:3]; t=np.array(json.load(open(D+'/times.json'))); t-=t[0]; d=np.diff(t)
print('gaps over 60 ms:',' '.join(f'{t[i]:.1f}s:{d[i]*1000:.0f}' for i in np.where(d>.06)[0]))
fps=30; n=int(t[-1]*fps); idx=np.searchsorted(t,np.arange(n)/fps+1e-6,side='right')-1
p=subprocess.Popen(['ffmpeg','-v','error','-y','-f','image2pipe','-framerate',str(fps),'-c:v','mjpeg','-i','-','-vf','scale=out_color_matrix=bt709:out_range=tv,format=yuv420p','-c:v','libx264','-preset','slow','-crf',(sys.argv[3] if len(sys.argv)>3 else '19'),'-colorspace','bt709','-color_primaries','bt709','-color_trc','bt709','-movflags','+faststart',O],stdin=subprocess.PIPE)
for i in idx: p.stdin.write(open(f'{D}/{i:05d}.jpg','rb').read())
p.stdin.close(); p.wait(); print(n,'frames',round(os.path.getsize(O)/1e6,1),'MB')
