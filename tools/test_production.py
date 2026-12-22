"""Local integration check with a generated chart and fictional print shop."""
import argparse
import json
from pathlib import Path
import re
import subprocess
from PIL import Image
import artwork
import intake
import package
import reel

def exercise(job,font):
    if job.parent!=Path.home()/'Movies/reels' or job.exists() or job.resolve()!=job or not re.fullmatch(r'[0-9]{8}-[a-z0-9-]+',job.name):
        raise ValueError('Use a new dated job under ~/Movies/reels')
    job.parent.mkdir(parents=True,exist_ok=True)
    fixture=job.with_suffix('.mp4')
    reel.ff('-f','lavfi','-i','testsrc2=size=360x640:rate=30:duration=4',
            '-f','lavfi','-i','sine=frequency=330:sample_rate=48000:duration=4',
            '-af','volume=5dB','-ac',2,'-c:a','aac','-c:v','libx264',fixture)
    intake.intake(job,[fixture])
    def edit(name,**kwargs):
        p=job/'project'/(name+'.json')
        p.write_text(json.dumps({**reel.read(p),**kwargs},indent=2))
    edit('overrides',brand={'name':'Example Print Shop','primary':'#16254E','accent':'#FEA501'})
    edit('timeline',cuts=[dict(source='s001',frames=[0,45]),dict(source='s001',frames=[60,105])])
    edit('verification',expected=False)
    overlay=artwork.make(job,'proof','Check the colors|before printing',font)
    edit('scenes',overlays=[dict(path='work/proof.png',frames=[10,60])])
    art=artwork.make(job,'cover','Proof before print',font,'raw/'+fixture.name,22)
    caption=job/'work/post.txt'
    caption.write_text('Which colors would you check on a test print?\n',encoding='utf8')
    reel.check(reel.run(job,True),'Render failed')
    movie=job/'project/revisions/r0001/review.mp4'
    # The title card is visible across the join. Sample the rendered background
    # near its left edge, away from the lettering, at its exact boundaries.
    with Image.open(overlay) as layer:
        y=layer.getbbox()[1]+45
    pixels=subprocess.check_output(['ffmpeg','-v','error','-i',movie,'-vf',
        f'crop=10:10:96:{y},scale=1:1','-f','rawvideo','-pix_fmt','rgb24','-'])
    def navy(i):
        return all(abs(a-b)<12 for a,b in zip(pixels[i*3:i*3+3],(22,37,78)))
    reel.check(len(pixels)==270 and all(navy(i) for i in [10,44,45,59]) and
               not any(navy(i) for i in [9,60]),'Overlay timing or color mismatch')
    def pack(slug):
        return package.package(job,'r0001',slug,'work/cover.jpg','work/post.txt')
    out=pack('proof-check')
    manifest=reel.read(out/'manifest.json')
    for src,ext in [(movie,'mp4'),(art,'jpg'),(caption,'txt')]:
        name='proof-check.'+ext
        reel.check(reel.digest(src)==reel.digest(out/name)==manifest['assets'][name]['sha256'],'Changed file')
    try:
        pack('proof-check')
    except ValueError:
        pass
    else:
        raise AssertionError('Accepted duplicate destination')
    print('Verified two cuts, timed overlay, cover, local bundle and duplicate protection',out)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    p.add_argument('font',type=Path)
    args=p.parse_args()
    exercise(args.job.expanduser().absolute(),args.font)
