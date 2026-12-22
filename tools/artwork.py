"""Generate a branded transparent title or a cover from a selected frame."""
import argparse
from pathlib import Path
from io import BytesIO
import subprocess
import re
from PIL import Image, ImageDraw, ImageFont, ImageColor, ImageOps
import hdr
from reel import inside, read, check, stream
from settings import resolve

def ink(color):
    rgb = [v/255 for v in ImageColor.getrgb(color)]
    levels = [v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in rgb]
    return 'black' if sum(x*y for x,y in zip(levels,[.2126,.7152,.0722]))>.179 else 'white'

def make(job,slug,title,font,source=None,frame=0,position='lower'):
    check(re.fullmatch('[a-z0-9]+(-[a-z0-9]+)*',slug),'Use a lowercase slug')
    check(frame>=0 and (source or not frame),'Specify a source for a frame')
    cfg=resolve(read(inside(job,'project/business.json')),read(inside(job,'project/overrides.json')))['brand']
    out=inside(job,'work/'+slug+('.jpg' if source else '.png'))
    if source:
        path=inside(job,source)
        plan = hdr.classify(stream(path, 'video'))
        filters = f'fps=30,select=eq(n\\,{frame})'
        if plan['mode'] != 'sdr':
            filters += ',' + hdr.picture(plan) + ',scale=in_color_matrix=bt709:in_range=tv,format=rgb24'
        with hdr.tables(inside(job,'work'), [plan]) as cwd:
            data=subprocess.check_output(['ffmpeg','-nostdin','-v','error','-i',path,'-vf',
                filters,'-frames:v','1','-f','image2pipe','-c:v','png','-'],cwd=cwd)
        check(data,'Frame outside source')
        canvas=ImageOps.fit(Image.open(BytesIO(data)).convert('RGB'),(1080,1920))
    else:
        canvas=Image.new('RGBA',(1080,1920))
    lines=[s.strip() for s in title.split('|')]
    check(1<=len(lines)<=3 and all(0<len(s)<=60 for s in lines),'Supply 1–3 short lines with | between lines')
    draw=ImageDraw.Draw(canvas)
    for size in range(112 if source else 76,39,-2):
        face=ImageFont.truetype(str(font),size)
        bounds=[draw.textbbox((0,0),s,font=face) for s in lines]
        if max(b[2]-b[0] for b in bounds)<=790:
            break
    else:
        raise ValueError('Shorten text or insert a line break')
    step=max(b[3]-b[1] for b in bounds)+22
    height=len(lines)*step+52
    left=82
    top=({'upper':330,'lower':1480-height})[position]
    draw.rounded_rectangle((left,top,950,top+height),radius=24,fill=cfg['primary'])
    draw.rectangle((left+36,top,left+180,top+10),fill=cfg['accent'])
    for i,(line,b) in enumerate(zip(lines,bounds)):
        draw.text((left+36-b[0],top+26+i*step+(step-b[3]+b[1])/2-b[1]),line,
                  font=face,fill=ink(cfg['primary']))
    with out.open('xb') as f:
        if source:
            canvas.save(f,'JPEG',quality=96,subsampling=0)
        else:
            canvas.save(f,'PNG')
    return out

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    p.add_argument('slug')
    p.add_argument('title')
    p.add_argument('--font',required=True,type=Path)
    p.add_argument('--source',help='Job-relative video for a cover')
    p.add_argument('--frame',type=int,default=0)
    p.add_argument('--position',choices=['upper','lower'],default='lower')
    a=p.parse_args()
    print(make(a.job.expanduser().resolve(),a.slug,a.title,a.font,a.source,a.frame,a.position))
