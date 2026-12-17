"""Join numbered 0000.jpg frames and [seconds, clip stem, dB] JSON cues."""
import argparse, json, math, subprocess
from pathlib import Path

def preview(frames, clips, output, fps):
    cues=json.loads((frames/'audio.json').read_text(encoding='utf8'))
    count=len(list(frames.glob('[0-9][0-9][0-9][0-9].jpg')))
    if not cues or not count or fps<=0 or any(not (frames/f'{i:04}.jpg').is_file() for i in range(count)):
        raise ValueError('Expected cues, positive fps and continuous frames from 0000')
    cmd=['ffmpeg','-nostdin','-v','error','-n','-framerate',str(fps),'-i',frames/'%04d.jpg']
    filters=[]
    for i,(seconds,name,gain) in enumerate(cues,1):
        if not 0<=seconds<count/fps or not math.isfinite(gain) or Path(name).name!=name:
            raise ValueError(f'Invalid cue {i}')
        cmd+=['-i',clips/(name+'.wav')]
        filters.append(f'[{i}:a]aresample=48000,volume={gain}dB,adelay={round(seconds*48000)}S:all=1[c{i}]')
    inputs=''.join(f'[c{i+1}]' for i in range(len(cues)))
    filters.append(inputs+f'amix=inputs={len(cues)}:normalize=0,alimiter=limit=0.95:level=0:latency=1,apad[a]')
    subprocess.run(cmd+['-filter_complex',';'.join(filters),'-map','0:v','-map','[a]','-t',str(count/fps),
        '-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-c:a','aac','-ac','2',
        '-b:a','224k','-movflags','+faststart',output],check=True)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for key in ('frames','clips','output'):p.add_argument(key,type=Path)
    p.add_argument('--fps',type=int,default=24)
    preview(**vars(p.parse_args()))
