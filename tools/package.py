"""Create a new local review package. No file transfer or approval."""
import argparse
import re
import shutil
import tempfile
from pathlib import Path
from PIL import Image
from studio import probe
from reel import check, inside, read, digest, save

def check_video_tags(movie):
    """Older reviews can predate metadata removal. Reject them without editing."""
    info = probe(movie)
    for section in [info['format'], *info['streams']]:
        for name in section.get('tags', {}):
            if re.search(r'location|latitude|longitude|artist|author|comment|copyright|'
                         r'description|title|creation_time|com\.apple\.quicktime', name, re.I):
                raise ValueError('Embedded video metadata. Render and review a fresh revision.')


def package(job,revision,slug,cover,caption):
    check(re.fullmatch(r'r[0-9]{4}',revision),'Use an explicit revision like r0001')
    check(re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*',slug),'Use a lowercase slug')
    dest=inside(job,'delivery/'+slug)
    check(not dest.exists(),'Choose a new delivery slug')
    base=inside(job,'project/revisions/'+revision)
    rec=read(inside(base,'render.json'))
    files=rec['files']
    check({'review.json','review.mp4','checks.json'}<=files.keys(),'Missing revision evidence')
    for n,h in files.items():
        check(digest(inside(base,n))==h,'Revision mismatch '+n)
    audit=read(base/'checks.json')
    report=read(base/'review.json')
    check(rec['technical_pass'] is True and report['technical_pass'] is True and
          not audit['timing_errors'] and report['sha256']==audit['sha256']==files['review.mp4'],
          'Technical checks incomplete or failed')
    check_video_tags(base/'review.mp4')
    art=inside(job,cover)
    copy=inside(job,caption)
    check(copy.suffix.lower()=='.txt' and copy.read_text(encoding='utf-8-sig').strip(),'Missing caption')
    with Image.open(art) as im:
        check(im.format=='JPEG' and im.size==(1080,1920),'Use a 1080x1920 JPEG cover')
        im.load()
        # Do not silently change the approved cover or its hash.
        check(not any(marker == 'COM' or marker.startswith('APP') and marker not in ('APP0','APP14')
                      for marker, _ in im.applist),
              'Cover contains embedded metadata or profiles. Export a clean sRGB JPEG and review it again.')
    manifest=dict(revision=revision,status='local-review',review_flags=audit['review_flags'],assets={})
    tmp=Path(tempfile.mkdtemp(prefix='.pending-',dir=dest.parent))
    for ext,src in [('mp4',base/'review.mp4'),('jpg',art),('txt',copy)]:
        out=tmp/(slug+'.'+ext)
        expected=files['review.mp4'] if ext=='mp4' else digest(src)
        with src.open('rb') as f,out.open('xb') as g:
            shutil.copyfileobj(f,g)
        check(digest(out)==expected==digest(src),'Input changed during packaging')
        manifest['assets'][out.name]=dict(bytes=out.stat().st_size,sha256=expected)
    save(tmp/'manifest.json',manifest)
    tmp.rename(dest)
    return dest

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    for arg in ['revision','slug','cover','caption']:
        p.add_argument(arg)
    a=p.parse_args()
    print(package(a.job.expanduser().resolve(),a.revision,a.slug,a.cover,a.caption))
