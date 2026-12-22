"""Private, resumable business interviews. No account or network access."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sys
import tempfile
import settings

REQUIRED = ('name','offer','audience','obstacle','goal','voice','cta')
OPTIONAL = ('website','market','difference','speaker','example','avoid','claims',
            'visuals','assets','music','accessibility','formats','channels',
            'reviewer','delivery','evidence','open_questions')
FIELDS = REQUIRED + OPTIONAL
SECRET = re.compile(r'(?i)(?:bearer\s+\S+|-----BEGIN .*PRIVATE KEY|\b(?:password|api[_ -]?key|token|secret)\s*[:=]|\bsk-[\w-]{16,}|\bgh[pousr]_\w{16,})')

def folder(slug):
    if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*',slug) or len(slug)>60:
        raise ValueError('Use a short lowercase business slug')
    base=Path.home()/'.codex-media-studio'/'profiles'/slug
    if base.resolve()!=base or Path(__file__).resolve().parents[1] in base.parents:
        raise ValueError('Profiles must live outside the checkout without symlinks')
    return base

def fingerprint(doc):
    data=json.dumps(doc,sort_keys=True,allow_nan=False,ensure_ascii=False)
    return hashlib.sha256(data.encode()).hexdigest()

def validate(doc):
    if set(doc)!={'answers','style'} or not isinstance(doc['answers'],dict):
        raise ValueError('Invalid profile')
    for k,v in doc['answers'].items():
        if k not in FIELDS or not isinstance(v,str) or len(v)>1800 or SECRET.search(v):
            raise ValueError('Unknown field, unsafe value or oversized answer')
        if k=='website' and v and not re.fullmatch(r'https?://[^\s@?#]+',v):
            raise ValueError('Use a public URL without credentials, queries or fragments')
    if not isinstance(doc['style'],dict):
        raise ValueError('Expected style settings')
    brand=doc['style'].get('brand',{})
    if not isinstance(brand,dict) or set(brand)-{'primary','accent'}:
        raise ValueError('Put name and voice in answers')
    a=doc['answers']
    return settings.resolve(doc['style'],{'brand':{k:a.get(k,'') for k in ('name','voice')}})

def files(root,kind):
    if not root.exists():
        return []
    return sorted(p for p in root.iterdir() if re.fullmatch(kind+r'-[0-9]{6}',p.name))

def read_record(path):
    if path.resolve()!=path or not path.is_file():
        raise ValueError('Invalid private record path')
    return json.loads(path.read_text(encoding='utf8'))

def record(root,kind,values):
    root.mkdir(parents=True,mode=0o700,exist_ok=True)
    history=files(root,kind)
    index=int(history[-1].name[-6:])+1 if history else 1
    target=root/f'{kind}-{index:06d}'
    tmp=Path(tempfile.mkdtemp(prefix='.pending-',dir=root))
    for k,v in values.items():
        with (tmp/(k+'.json')).open('x',encoding='utf8') as f:
            json.dump(v,f,ensure_ascii=False,indent=2,allow_nan=False)
            f.write('\n')
        if read_record(tmp/(k+'.json'))!=v:
            raise ValueError('Failed readback')
    tmp.rename(target)
    return target

def current(slug):
    history=files(folder(slug),'draft')
    if not history:
        return {'answers':{},'style':{}}
    data=read_record(history[-1]/'draft.json')
    validate(data)
    return data

def update(slug,patch):
    if not isinstance(patch,dict) or set(patch)-{'answers','style'}:
        raise ValueError('Supply answers and/or style')
    doc=current(slug)
    answers=patch.get('answers',{})
    style=patch.get('style',{})
    if not isinstance(answers,dict) or not isinstance(style,dict):
        raise ValueError('Expected objects')
    for k,v in answers.items():
        if k not in FIELDS:
            raise ValueError('Unrecognized interview field')
        if v is None:
            doc['answers'].pop(k,None)
        elif isinstance(v,str):
            doc['answers'][k]=v.strip()
        else:
            raise ValueError('Answers must be strings')
    for area,fields in style.items():
        if not isinstance(fields,dict):
            raise ValueError('Expected settings object')
        doc['style'].setdefault(area,{}).update(fields)
    validate(doc)
    record(folder(slug),'draft',{'draft':doc})
    return preview(slug)

def preview(slug):
    doc=current(slug)
    answers=doc['answers']
    payload={'schema_version':1,'slug':slug,'answers':answers,'business':validate(doc)}
    missing=[k for k in REQUIRED if not answers.get(k,'').strip()]
    return dict(payload,missing=missing,review_id=fingerprint(payload))

def confirm(slug,review_id):
    view=preview(slug)
    if view['missing'] or view['review_id']!=review_id:
        raise ValueError('Incomplete or changed draft. Review again.')
    root=folder(slug)
    versions=files(root,'version')
    if versions and read_record(versions[-1]/'profile.json')==view:
        return versions[-1]
    return record(root,'version',{'profile':view,'business':view['business']})

def approved(slug):
    versions=files(folder(slug),'version')
    if not versions:
        raise ValueError('No confirmed profile for this business')
    p=versions[-1]
    doc=read_record(p/'profile.json')
    data={k:doc[k] for k in ('schema_version','slug','answers','business')}
    if (doc['slug']!=slug or doc['schema_version']!=1 or doc['missing'] or
            fingerprint(data)!=doc['review_id'] or read_record(p/'business.json')!=doc['business']):
        raise ValueError('Profile verification failed')
    business=settings.resolve(doc['business'])
    brief={k:v for k,v in doc['answers'].items()
           if k not in {'reviewer','delivery','channels','evidence','open_questions','website'}}
    return dict(business=business,brief=dict(slug=slug,version=p.name,review_id=doc['review_id'],creative=brief))

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['draft','show','confirm','approved','list'])
    parser.add_argument('slug',nargs='?')
    parser.add_argument('--review-id')
    args=parser.parse_args()
    if args.action=='list':
        root=folder('example').parent
        result=[p.name for p in root.iterdir() if p.is_dir() and not p.is_symlink()] if root.exists() else []
    elif not args.slug:
        parser.error('Supply a business slug')
    elif args.action=='draft':
        result=update(args.slug,json.load(sys.stdin))
    elif args.action=='confirm':
        result=str(confirm(args.slug,args.review_id))
    elif args.action=='approved':
        result=approved(args.slug)
    else:
        result=preview(args.slug)
    print(json.dumps(result,ensure_ascii=False,indent=2))

if __name__=='__main__':
    try:
        main()
    except (OSError,ValueError,KeyError,TypeError) as exc:
        raise SystemExit(str(exc))
