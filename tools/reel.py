"""Local JSON edit ledger and review renderer. See JSON_WORKFLOW.md."""
import argparse
import hashlib
import json
import re
import subprocess
import tempfile
from fractions import Fraction
from pathlib import Path
import settings
import checks
import hdr
from studio import probe, digest, duration, qc, call

HERE = Path(__file__).resolve().parent
FILES = ('reel','timeline','scenes','captions','audio')
CLOCK = dict(fps=[30,1], sample_rate=48000, end_exclusive=True)
ENCODE = dict(width=1080,height=1920,crf=17,preset='veryfast',aac_kbps=192)
def key(value):
    return hashlib.sha256(json.dumps(value,sort_keys=True,allow_nan=False).encode()).hexdigest()

def read(path):
    return json.loads(path.read_text())

def save(path, value):
    with path.open('x') as f:
        json.dump(value,f,indent=2,allow_nan=False)
        f.write('\n')

def check(ok,msg):
    if not ok:
        raise ValueError(msg)

def inside(job,name):
    p = job/name
    check(not Path(name).is_absolute() and p.resolve()==p and job in p.resolve().parents, 'Unsafe project path '+name)
    return p

def initialize(job,records,selected=None):
    sources = {}
    for i,row in enumerate(records,1):
        streams = row['media']['streams']
        video = next((s for s in streams if s.get('codec_type') == 'video'), None)
        if video:
            try:
                mode = hdr.classify(video)['mode']
            except ValueError as exc:
                print(f's{i:03} color review needed: {exc}')
            else:
                if mode != 'sdr':
                    print(f's{i:03} {mode.upper()} → SDR BT.709 at render')
        sources[f's{i:03}'] = dict(path='raw/'+Path(row['source']).name,sha256=row['sha256'],
            streams=[{k:s[k] for k in ('codec_type','start_pts','duration_ts','time_base','avg_frame_rate','nb_frames') if k in s} for s in streams])
    profile=settings.business() if selected is None else settings.resolve(selected['business'])
    initial = dict(reel=dict(job=job.name,sources=sources,encode=ENCODE),
        timeline=dict(**CLOCK,cuts=[]), scenes=dict(overlays=[]), captions=dict(overlays=[]),
        audio=dict(mix=None,music=None))
    project = inside(job,'project')
    check(not any((project/(n+'.json')).exists() for n in (*FILES,"business","overrides","verification","brief")) and not (project/'decisions.md').exists(),'Plan already exists')
    for name,doc in initial.items():
        save(project/(name+'.json'),dict(schema_version=1,**doc))
    save(project/'business.json',profile)
    if selected is not None:
        save(project/'brief.json',selected['brief'])
    save(project/'overrides.json',{})
    save(project/'verification.json',dict(expected=None,holds=[]))
    (project/'decisions.md').open('x').close()

def compile_cuts(cuts):
    out = []
    pos = 0
    for cut in cuts:
        check(set(cut)=={'source','frames'},'Expected source and frames')
        a,b = cut['frames']
        check(type(a)==type(b)==int and 0<=a<b,'Invalid half-open cut')
        end = pos+b-a
        out.append(dict(**cut,output=[pos,end],samples=[a*1600,b*1600],output_samples=[pos*1600,end*1600]))
        pos = end
    return out,pos

def stream(p,kind):
    return next(s for s in probe(p)['streams'] if s['codec_type']==kind)

def plan(job):
    project = inside(job,'project')
    docs = {n:read(inside(job,'project/'+n+'.json')) for n in FILES}
    def optional(name,default):
        path=inside(job,'project/'+name+'.json')
        return read(path) if path.exists() else default
    brief=optional('brief',None)
    frozen=optional('business',{})
    overrides=optional('overrides',{})
    verification=optional('verification',dict(expected=None,holds=[]))
    check(set(verification)=={'expected','holds'},'Invalid verification settings')
    audio=docs['audio']
    audio.setdefault('music',None)
    config=settings.resolve(frozen,overrides,{'audio':{k:audio[k] for k in ('gain_db','music_db') if k in audio}})
    for k,v in config['audio'].items():
        audio.setdefault(k,v)
    for n,fields in zip(FILES,('job sources encode','fps sample_rate end_exclusive cuts','overlays','overlays','mix gain_db music music_db')):
        doc = docs[n]
        check(doc['schema_version']==1 and set(doc)==set(fields.split()+['schema_version']),'Invalid '+n+' schema')
    reel,t,sc,cc,audio = docs.values()
    check(all(t[k]==v for k,v in CLOCK.items()) and reel['encode']==ENCODE,'Unsupported clock or output profile')
    cuts,total = compile_cuts(t['cuts'])
    check(total,'Intake complete. Add cuts to project/timeline.json before rendering.')
    holds=verification['holds']
    check(isinstance(holds,list) and all(type(x)==type(y)==int and 0<=x<y<=total for x,y in holds),'Invalid intentional hold')
    expected=verification['expected']
    check(expected is None or expected is False or (isinstance(expected,str) and checks.words(expected)),'Expected the retained dialogue, false or null')
    media = {}
    assets = {}
    def asset(name):
        path = inside(job,name)
        if name not in assets:
            assets[name] = digest(path)
        return path
    offsets = []
    for c in cuts:
        sid = c['source']
        src = reel['sources'][sid]
        p = asset(src['path'])
        check(assets[src['path']]==src['sha256'],'Changed source '+sid)
        if sid not in media:
            media[sid] = stream(p,'video')
        v = media[sid]
        if audio['mix'] is None:
            sound = next((s for s in probe(p)['streams'] if s['codec_type']=='audio'),None)
            check(sound is not None,'Silent source requires a full timeline mix')
            def start(s):
                return Fraction(s.get('start_pts',0))*Fraction(s['time_base'])
            offsets.append(round((start(sound)-start(v))*48000))
        check(c['frames'][1] <= duration(v)*30+Fraction(1,2),'Cut beyond source '+sid)
    layers = sc['overlays']+cc['overlays']
    for layer in layers:
        check(set(layer)=={'path','frames'},'Invalid overlay')
        x,y = layer['frames']
        check(type(x)==type(y)==int and 0<=x<y<=total,'Invalid output cue')
        from PIL import Image
        with Image.open(asset(layer['path'])) as im:
            check(im.format=='PNG' and im.size==(1080,1920),'Use a transparent 1080x1920 PNG')
    picture_assets = assets.copy()
    mix = audio['mix']
    check(type(audio['gain_db']) in (int,float) and -90<=audio['gain_db']<=12,'Invalid gain')
    if mix is not None:
        s = stream(asset(mix),'audio')
        check(s['sample_rate']=='48000' and s['channels']==2 and duration(s)*48000==total*1600,'Mix must match the exact stereo sample count')
    music=audio['music']
    if music is not None:
        bed=stream(asset(music),'audio')
        check(bed['sample_rate']=='48000' and bed['channels']==2 and duration(bed)*48000==total*1600,'Use an aligned stereo music stem')
    colors = {sid: hdr.classify(stream) for sid,stream in media.items()}
    converted = any(p['mode'] != 'sdr' for p in colors.values())
    copy = (not converted and len(cuts)==1 and not layers and cuts[0]['frames']==[0,int(v.get('nb_frames') or 0)]
        and v['codec_name']=='h264' and (v['width'],v['height'])==(1080,1920)
        and Fraction(v['avg_frame_rate'])==Fraction(v['r_frame_rate'])==30 and not v.get('side_data_list'))
    tools = dict(renderer=digest(Path(__file__)),studio=digest(HERE/'studio.py'),
                 ffmpeg=call('ffmpeg','-version').stdout.splitlines()[0])
    inputs = [reel['sources'][c['source']]['path'] for c in cuts]
    picture = key([tools,colors,digest(HERE/'hdr.py'),cuts,inputs,picture_assets,layers,ENCODE,copy])
    sound = key([tools,audio,total,assets.get(music),assets[mix] if mix else [cuts,inputs,offsets,[assets[i] for i in inputs]]])
    note = inside(job,'project/decisions.md').read_text()
    spec = dict(schema_version=1,tools=tools,settings=config,brief=brief,profile=frozen,overrides=overrides,
                expected=expected,holds=holds,verifier=digest(HERE/'checks.py'),assets=assets,compiled=cuts,source_audio_offsets=offsets,frames=total,
                colors=colors,converted=converted,picture=picture,sound=sound,copy_picture=copy,plan_hash=key([docs,note]))
    return docs,note,spec,inputs,layers

def ff(*args, cwd=None):
    subprocess.run(['ffmpeg','-nostdin','-v','error','-xerror','-n',*map(str,args)],check=True,cwd=cwd)

def build(job,docs,spec,inputs,layers,kind,out):
    cuts = spec['compiled']
    args = []
    filters = []
    audio = docs['audio']
    mix = audio['mix']
    total = spec['frames']
    if kind=='picture' and spec['copy_picture']:
        ff('-i',job/inputs[0],'-map','0:v:0','-map_metadata','-1','-map_chapters','-1','-c:v','copy','-movie_timescale','30000',out)
        return
    if kind=='sound' and mix:
        args = ['-i',job/mix]
        base = '0:a:0'
    else:
        for i,(c,name) in enumerate(zip(cuts,inputs)):
            args += ['-i',job/name]
            x,y = c['frames']
            if kind=='picture':
                f = (f'[{i}:v:0]setpts=PTS-STARTPTS,fps=30,trim=start_frame={x}:end_frame={y},'
                     'setpts=PTS-STARTPTS,' + hdr.picture(spec['colors'][c['source']]))
            else:
                a,b = c['samples']
                offset = spec['source_audio_offsets'][i]
                sync = f'adelay={offset}S:all=1,' if offset>0 else f'atrim=start_sample={-offset},'
                f = (f'[{i}:a:0]aresample=48000,aformat=channel_layouts=stereo,{sync}'
                     f'atrim=start_sample={a}:end_sample={b},asetpts=PTS-STARTPTS')
            filters.append(f+'[c%d]'%i)
        mode = 'v=1:a=0' if kind=='picture' else 'v=0:a=1'
        filters.append(''.join(f'[c{i}]' for i in range(len(cuts)))+f'concat=n={len(cuts)}:{mode}[base]')
        base = 'base'
    if kind=='picture':
        for j,item in enumerate(layers):
            args += ['-i',job/item['path']]
            x,y = item['frames']
            filters.append(f"[{base}][{len(cuts)+j}:v]overlay=enable='between(n,{x},{y-1})'[l{j}]")
            base = f'l{j}'
        codec = ['-c:v','libx264','-preset',ENCODE['preset'],'-crf',ENCODE['crf'],'-pix_fmt','yuv420p','-r',30,'-movie_timescale','30000']
    else:
        filters.append(f"[{base}]volume={audio['gain_db']}dB[voice]")
        if audio['music'] is not None:
            index=1 if mix else len(cuts)
            args+=['-i',job/audio['music']]
            filters.append(f"[{index}:a:0]asetpts=PTS-STARTPTS,volume={audio['music_db']}dB[bed]")
            filters.append('[voice][bed]amix=inputs=2:duration=first:normalize=0[out]')
        else:
            filters.append('[voice]anull[out]')
        base = 'out'
        codec = ['-c:a','pcm_f32le','-ar',48000,'-ac',2]
    if kind == 'picture' and spec['converted']:
        with hdr.tables(out.parent, spec['colors'].values()) as cwd:
            ff(*args, '-filter_complex_threads', 4, '-filter_complex', ';'.join(filters),
               '-map', f'[{base}]', *codec, *hdr.OUTPUT, out, cwd=cwd)
        return
    ff(*args,'-filter_complex',';'.join(filters),'-map',f'[{base}]',*codec,out)

def verify(folder,receipt):
    return all((folder/n).is_file() and digest(folder/n)==h for n,h in receipt['files'].items())

def run(job,render,recheck=False):
    docs,note,spec,inputs,layers = plan(job)
    if spec['converted']:
        print('HDR to SDR BT.709', spec['colors'])
    revs = inside(job,'project/revisions')
    cache = inside(job,'work/json-cache')
    latest = sorted(revs.glob('r[0-9][0-9][0-9][0-9]'))
    if latest:
        prev = latest[-1]
        receipt = read(prev/'render.json')
        check({'review.mp4','review.json','decisions.md',*(n+'.json' for n in FILES)} <= set(receipt['files'])
              and verify(prev,receipt),'Previous revision damaged. Restore verified files before continuing.')
        if receipt['spec']==spec and not recheck:
            print('Current review',prev/'review.mp4',receipt['status'])
            return receipt['technical_pass']
    tracks = {}
    for kind,ext in [('picture','.mp4'),('sound','.wav')]:
        dest = cache/(kind+'-'+spec[kind])
        file = kind+ext
        if dest.exists():
            rec = read(dest/'receipt.json')
            check(rec['key']==spec[kind] and file in rec['files'] and verify(dest,rec),'Damaged cache '+str(dest))
            print('Reuse',kind)
        else:
            print('Build',kind)
            if not render:
                continue
            cache.mkdir(exist_ok=True)
            tmp = Path(tempfile.mkdtemp(dir=cache,prefix='.pending-'))
            build(job,docs,spec,inputs,layers,kind,tmp/file)
            if kind=='picture':
                v = stream(tmp/file,'video')
                check(int(v['nb_frames'])==spec['frames'] and duration(v)*30==spec['frames'],'Picture length mismatch')
            else:
                check(duration(stream(tmp/file,'audio'))*48000==spec['frames']*1600,'Audio length mismatch')
            check(plan(job)[2]==spec,'Inputs changed during stage')
            save(tmp/'receipt.json',dict(key=spec[kind],files={file:digest(tmp/file)}))
            tmp.rename(dest)
        tracks[kind] = dest/file
    if not render:
        print('New review and QC required')
        return True
    revs.mkdir(exist_ok=True)
    name = 'r%04d'%(int(latest[-1].name[1:])+1 if latest else 1)
    tmp = Path(tempfile.mkdtemp(dir=revs,prefix='.pending-'))
    for n,data in docs.items():
        save(tmp/(n+'.json'),data)
    (tmp/'decisions.md').write_text(note)
    movie = tmp/'review.mp4'
    ff('-i',tracks['picture'],'-i',tracks['sound'],'-map','0:v:0','-map','1:a:0','-c:v','copy',
       '-map_metadata','-1','-map_metadata:s:v','-1','-map_metadata:s:a','-1',
       '-map_chapters','-1','-movie_timescale','30000',
       '-c:a','aac','-b:a',str(ENCODE['aac_kbps'])+'k','-movflags','+faststart',movie)
    if spec['brief'] is not None:
        save(tmp/'brief.json',spec['brief'])
    save(tmp/'resolved.json',spec['settings'])
    if spec['converted']:
        hdr.verify(stream(movie, 'video'))
    passed = qc(movie,tmp)
    results=checks.audit(movie,tmp,spec)
    save(tmp/'checks.json',results)
    save(tmp/'business.json',spec['profile'])
    save(tmp/'overrides.json',spec['overrides'])
    save(tmp/'verification.json',dict(expected=spec['expected'],holds=spec['holds']))
    if results['review_flags']:
        print('Review flags',results['review_flags'])
    passed=passed and not results['timing_errors']
    if results['timing_errors']:
        report_path=tmp/'review.json'
        report=read(report_path)
        report.update(technical_pass=False,timing_errors=results['timing_errors'])
        report_path.write_text(json.dumps(report,indent=2))
    check(plan(job)[2]==spec,'Inputs changed during render')
    status='qc-failed' if not passed else ('flagged-for-review' if results['review_flags'] else 'manual-review-required')
    receipt = dict(spec=spec,technical_pass=passed,status=status,
                   files={str(p.relative_to(tmp)):digest(p) for p in tmp.rglob("*") if p.is_file()})
    save(tmp/'render.json',receipt)
    tmp.rename(revs/name)
    print(revs/name/'review.mp4',receipt['status'])
    return passed

if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['init','status','render','recheck'])
    parser.add_argument('job',type=Path)
    args = parser.parse_args()
    job = args.job.expanduser().resolve()
    check(job.parent==Path.home()/'Movies/reels' and re.fullmatch(r'[0-9]{8}-[a-z0-9-]+',job.name),'Use a local dated reel job')
    if args.action=='init':
        initialize(job,read(job/'sources.json'))
    elif args.action=='status' and not read(inside(job,'project/timeline.json'))['cuts']:
        print('Draft. Add cuts to project/timeline.json')
    elif not run(job,args.action in ('render','recheck'),args.action=='recheck'):
        raise SystemExit(1)
