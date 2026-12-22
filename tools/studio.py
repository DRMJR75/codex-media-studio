"""Media helpers for local review renders."""
import argparse, subprocess as sp, json, re, hashlib, shutil, sys
from pathlib import Path
from fractions import Fraction
def duration(stream):
 if stream.get("duration_ts") is not None:return int(stream["duration_ts"])*Fraction(stream["time_base"])
 return Fraction(str(stream["duration"]))
root=Path(__file__).resolve().parents[1]
def call(*args):
 return sp.run(list(map(str,args)),capture_output=True,text=True,check=True)
def probe(p):
 return json.loads(call('ffprobe','-v','error','-show_streams','-show_format','-of','json',p).stdout)
def digest(p):
 h=hashlib.sha256()
 with p.open('rb') as f:
  for piece in iter(lambda:f.read(2**20),b''):h.update(piece)
 return h.hexdigest()
def qc(p,d):
 info=probe(p);v=next(s for s in info['streams'] if s['codec_type']=='video')
 a=next(s for s in info['streams'] if s['codec_type']=='audio')
 log=call('ffmpeg','-nostats','-hide_banner','-xerror','-i',p,'-af','silencedetect=n=-55dB:d=0.045,ebur128=peak=true:framelog=verbose','-f','null','-').stderr
 lu=float(re.findall(r'I:\s+([-\d.inf]+) LUFS',log)[-1]);pk=float(re.findall(r'Peak:\s+([-\d.inf]+) dBFS',log)[-1])
 silences=re.findall(r'silence_start: ([\d.]+)',log)
 delta=abs(duration(v)-duration(a))
 passed=(v['width'],v['height'],v['codec_name'],a['codec_name'])==(1080,1920,'h264','aac') and delta<Fraction(3,50) and -18<=lu<=-12 and pk<=-1
 report=dict(file=p.name,sha256=digest(p),frames=v.get('nb_frames'),size=[v['width'],v['height']],fps=v['r_frame_rate'],seconds=v['duration'],audio_delta=float(delta),LUFS=lu,true_peak=pk,review_silences=silences,technical_pass=passed)
 print(json.dumps(report))
 (d/(p.stem+'.json')).write_text(json.dumps(report,indent=2))
 call('ffmpeg','-v','error','-n','-i',p,'-vf','fps=1,scale=180:320,tile=5x5','-q:v',2,d/(p.stem+'-%02d.jpg'))
 return passed
