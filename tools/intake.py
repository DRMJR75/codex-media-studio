"""Create a new private dated job outside this distribution."""
import argparse
from pathlib import Path
import re
import shutil
from reel import initialize, save
from studio import digest, probe

def intake(job, files, profile=None):
    from architect import approved
    selected=approved(profile) if profile is not None else None
    active=Path.home()/'Movies/reels'
    if job.parent!=active or active.resolve()!=active or not re.fullmatch(r'[0-9]{8}-[a-z0-9-]+',job.name):
        raise ValueError('Use ~/Movies/reels/YYYYMMDD-slug')
    if len(set(p.name.casefold() for p in files))!=len(files):
        raise ValueError('Duplicate filenames')
    job.mkdir(parents=True,exist_ok=False)
    for folder in ['raw','work','project','qc','transcripts','storyboard','final','delivery']:
        (job/folder).mkdir()
    items=[]
    for source in files:
        target=job/'raw'/source.name
        sha=digest(source)
        with source.open('rb') as src,target.open('xb') as out:
            shutil.copyfileobj(src,out)
        if digest(target)!=sha:
            raise ValueError('Source changed during copy')
        items.append(dict(source=source.name,sha256=sha,media=probe(target)))
    save(job/'sources.json',items)
    initialize(job,items,selected)

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('job',type=Path)
    p.add_argument('files',nargs='+',type=Path)
    p.add_argument('--profile',help='Confirmed private studio slug')
    args=p.parse_args()
    intake(args.job.expanduser().absolute(),args.files,args.profile)
