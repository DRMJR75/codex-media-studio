"""Align cleaned source dialogue or a permitted music excerpt to a 30 fps timeline."""
import argparse
from fractions import Fraction
from pathlib import Path
import re
from reel import check, read, inside, compile_cuts, CLOCK, ff, stream, duration, digest, save

def stem(job,slug,replace,music,start):
    check(re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*',slug),'Use a lowercase slug')
    dest=inside(job,'work/'+slug+'.wav')
    receipt=dest.with_suffix('.json')
    check(not dest.exists() and not receipt.exists(),'Use a new stem name')
    t=read(inside(job,'project/timeline.json'))
    check(all(t[k]==v for k,v in CLOCK.items()),'Unsupported time base')
    cuts,total=compile_cuts(t['cuts'])
    check(total>0,'Set timeline cuts first')
    samples=total*1600
    sources=read(inside(job,'project/reel.json'))['sources']
    names=set(c['source'] for c in cuts)
    check(set(replace)<=names,'Unknown source replacement')
    check(start>=0 and (music or not start),'Use a nonnegative start for music')
    args=[]
    filters=[]
    assets={}
    if music:
        track=inside(job,music)
        assets[music]=digest(track)
        args=['-i',track]
        begin=round(start*48000)
        fade=min(samples//2,12000)
        filters=[f'[0:a:0]aresample=48000,aformat=channel_layouts=stereo,atrim=start_sample={begin}:end_sample={begin+samples},asetpts=PTS-STARTPTS,afade=t=out:ss={samples-fade}:ns={fade}[out]']
    else:
        for i,c in enumerate(cuts):
            sid=c['source']
            src=sources[sid]
            video=inside(job,src['path'])
            check(digest(video)==src['sha256'],'Source mismatch')
            path=replace.get(sid,src['path'])
            audio=inside(job,path)
            assets[path]=digest(audio)
            v=stream(video,'video')
            s=stream(video,'audio')
            def first(st):
                return int(st.get('start_pts',0))*Fraction(st['time_base'])
            offset=round((first(s)-first(v))*48000)
            align=f'adelay={offset}S:all=1' if offset>0 else f'atrim=start_sample={-offset}'
            args+=['-i',audio]
            a,b=c['samples']
            filters.append(f'[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,{align},atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS[d{i}]')
        filters.append(''.join(f'[d{i}]' for i in range(len(cuts)))+f'concat=n={len(cuts)}:v=0:a=1[out]')
    ff(*args,'-filter_complex',';'.join(filters),'-map','[out]','-ar',48000,'-ac',2,'-c:a','pcm_f32le',dest)
    check(duration(stream(dest,'audio'))*48000==samples,'Incomplete stem. Check source length before use.')
    save(receipt,dict(assets=assets,cuts=cuts,music=music,source_replacements=replace,
                      start_seconds=str(start),samples=samples,sha256=digest(dest)))
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    p.add_argument('slug')
    group=p.add_mutually_exclusive_group()
    group.add_argument('--replace',nargs=2,action='append',metavar=('SOURCE','WAV'))
    group.add_argument('--music')
    p.add_argument('--start',type=Fraction,default=0)
    a=p.parse_args()
    print(stem(a.job.expanduser().resolve(),a.slug,dict(a.replace or []),a.music,a.start))
