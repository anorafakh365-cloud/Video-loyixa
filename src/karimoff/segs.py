import subprocess, sys
SRC = sys.argv[1]; OUT = sys.argv[2]
# (src_start, src_end, out_end_time_in_voice)
S = [(0.0,0.62,2.0),(0.66,3.0,5.2),(3.0,6.95,10.4),(6.99,8.41,12.5),(8.45,9.91,15.3),(9.95,11.99,18.2),
     (12.3,14.8,20.7),(16.99,18.91,24.2),(18.95,21.6,27.6),(21.6,23.33,29.2),(23.37,25.41,31.8),(25.45,26.95,35.5),
     (26.99,29.91,38.6),(29.95,32.41,41.5),(32.45,34.36,44.2),(34.4,36.95,46.7),(36.99,39.91,49.5),(40.2,42.3,51.6),
     (42.45,44.95,54.2),(44.99,46.9,60.7)]
FPS=30; prev=0.0; files=[]
for i,(a,b,end) in enumerate(S):
    nfr = round(end*FPS)-round(prev*FPS); dur = nfr/FPS
    src = b-a
    last = (i == len(S)-1)
    target = 2.5 if last else dur
    speed = min(1.0, src/target) if src < target else 1.0
    pts = 1/speed
    interp = "minterpolate=fps=60:mi_mode=mci:mc_mode=aobmc:me_mode=bidir:vsbmc=1," if speed < 0.9 else ""
    vf = (f"trim={a}:{b},setpts=PTS-STARTPTS,{interp}setpts={pts:.4f}*PTS,fps={FPS},"
          f"hqdn3d=1.5:1.5:3:3,scale=1080:1920:flags=lanczos,unsharp=5:5:0.7:3:3:0,scale=2160:3840:flags=lanczos,unsharp=7:7:0.6:5:5:0,cas=0.35,"
          f"eq=contrast=1.04:saturation=1.07,tpad=stop_mode=clone:stop_duration=6,trim=end_frame={nfr},setpts=PTS-STARTPTS")
    fn=f"{OUT}/s{i:02d}.mp4"; files.append(fn)
    import os
    if os.path.exists(fn+".done"): prev=end; continue
    subprocess.run(["ffmpeg","-y","-v","error","-i",SRC,"-an","-vf",vf,"-c:v","libx264","-preset","slow","-crf","15","-pix_fmt","yuv420p",fn],check=True)
    open(fn+".done","w").close()
    print(i, f"speed={speed:.2f}", nfr, flush=True)
    prev=end
open(f"{OUT}/list.txt","w").write("".join(f"file '{f.split('/')[-1]}'\n" for f in files))
subprocess.run(["ffmpeg","-y","-v","error","-f","concat","-safe","0","-i",f"{OUT}/list.txt","-c","copy",f"{OUT}/base.mp4"],check=True)
