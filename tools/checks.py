"""Review flags on the actual encoded file. All time ranges are half open."""
from difflib import SequenceMatcher
from fractions import Fraction
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
from studio import call, digest, duration, probe

def words(text):
    return re.findall(r"[^\W_]+",text.casefold().replace("’","").replace("'",""))

def compare(expected,observed):
    a,b=words(expected),words(observed)
    if not a:
        raise ValueError("Empty reference transcript")
    changes=[]
    for tag,i,j,k,l in SequenceMatcher(None,a,b,autojunk=False).get_opcodes():
        if tag!='equal':
            changes.append(dict(change=tag,word_index=i,expected=a[i:j],heard=b[k:l],
                                context=' '.join(a[max(0,i-3):j+3])))
    return changes

def speech(movie,expected,folder):
    if expected is None:
        return dict(status='unchecked')
    if expected is False:
        return dict(status='declared-no-speech')
    exe=shutil.which('mlx_whisper') or str(Path.home()/'.local/bin/mlx_whisper')
    models=sorted((Path.home()/'.cache/huggingface/hub/models--mlx-community--whisper-large-v3-turbo/snapshots').glob('*'))
    model=os.environ.get('STUDIO_WHISPER_MODEL') or (str(models[0]) if len(models)==1 else '')
    if not Path(exe).is_file() or not model or not Path(model).is_dir():
        return dict(status='unavailable',reason='Local mlx_whisper or model missing')
    out=folder/'asr'
    out.mkdir()
    try:
        subprocess.run([exe,str(movie),'--model',model,'--word-timestamps','True','--output-dir',str(out),
                        '--output-format','json'],env=dict(os.environ,HF_HUB_OFFLINE='1'),
                       check=True,capture_output=True,timeout=600)
        raw=out/(movie.stem+'.json')
        doc=json.loads(raw.read_text())
        changes=compare(expected,doc['text'])
        raw.rename(folder/'observed.json')
        return dict(status='review' if changes else 'matched',changes=changes,model=Path(model).name)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as exc:
        return dict(status='unavailable',reason=type(exc).__name__)

def timing(v,a,frames,pts,limit):
    flags=[]
    target=Fraction(frames,30)
    threshold=Fraction(str(limit))/1000
    if len(pts)!=frames or duration(v)!=target:
        flags.append('picture length')
    if a.get('sample_rate')!='48000' or a.get('channels')!=2:
        flags.append('sound format')
    for stream,label in [(v,'picture'),(a,'sound')]:
        if 'start_pts' not in stream:
            flags.append(label+' missing start')
            continue
        start=int(stream['start_pts'])*Fraction(stream['time_base'])
        if abs(start)>=threshold or abs(start+duration(stream)-target)>=threshold:
            flags.append(label+' start or tail')
    if abs(duration(v)-duration(a))>=threshold:
        flags.append('stream duration mismatch')
    for i,t in enumerate(pts):
        if t=='N/A' or abs(int(t)*Fraction(v['time_base'])-Fraction(i,30))>=Fraction(1,60):
            flags.append('timestamp at frame '+str(i))
            break
    return flags

def freezes(log,frames,holds):
    found=[]
    start=None
    for event,value in re.findall(r'freeze_(start|end): ([-+0-9.eE]+)',log)+[('end',None)]:
        n=frames if value is None else round(Fraction(value)*30)
        if event=='start':
            start=n
        elif start is not None:
            allowed=any(x<=start and n<=y for x,y in holds)
            found.append(dict(frames=[start,n],intentional=allowed))
            start=None
    return found

def audit(movie,folder,spec):
    streams=probe(movie)['streams']
    v,a=[next(s for s in streams if s['codec_type']==kind) for kind in ('video','audio')]
    cfg=spec['settings']['qc']
    count=spec['frames']
    scan=call('ffprobe','-v','error','-select_streams','v:0','-show_entries',
              'frame=best_effort_timestamp','-of','json',movie)
    pts=[f.get('best_effort_timestamp','N/A') for f in json.loads(scan.stdout)['frames']]
    errors=timing(v,a,count,pts,cfg['sync_ms'])
    log=call('ffmpeg','-nostdin','-hide_banner','-nostats','-i',movie,'-an','-vf',
             'freezedetect=n=-55dB:d='+str(cfg['freeze_seconds']),'-f','null','-').stderr
    stills=freezes(log,count,spec['holds'])
    transcript=speech(movie,spec['expected'],folder)
    flags=[*errors]
    if any(not item['intentional'] for item in stills):
        flags.append('unexpected freeze')
    if transcript['status'] not in ('matched','declared-no-speech'):
        flags.append('speech '+transcript['status'])
    return dict(sha256=digest(movie),frames_checked=len(pts),timing_errors=errors,
                freezes=stills,speech=transcript,review_flags=flags)
