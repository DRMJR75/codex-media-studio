"""Verify the release layout and review handoff without client files."""
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from package import package, check_video_tags
from reel import digest, save

ROOT=Path(__file__).resolve().parents[1]

class Release(unittest.TestCase):
    def test_directory(self):
        for group,count in [('.agents/skills',11),('integrations/skills',3)]:
            skills=list((ROOT/group).glob('*/SKILL.md'))
            self.assertEqual(len(skills),count)
            for p in skills:
                self.assertIn('name: '+p.parent.name+'\n',p.read_text())
                self.assertIn('$'+p.parent.name,(p.parent/'agents/openai.yaml').read_text())
                self.assertIn(str(p.relative_to(ROOT)),(ROOT/'docs/PRODUCTION.md').read_text())

    def test_links(self):
        docs = list(ROOT.glob('*.md'))
        for folder in ('.agents', '.github', 'docs', 'integrations'):
            docs.extend((ROOT/folder).rglob('*.md'))
        for p in docs:
            for dest in re.findall(r'\]\(([^)]+)\)',p.read_text()):
                if dest.startswith(('https://','http://')):
                    continue
                name, _, anchor = dest.partition('#')
                target=(p.parent/name).resolve() if name else p
                self.assertTrue(ROOT in target.parents and target.is_file(),(p,dest))
                if anchor:
                    headings = re.findall(r'^#+ (.+)$',target.read_text(),re.M)
                    ids = [re.sub(r'[^a-z0-9 -]', '', h.lower()).replace(' ', '-') for h in headings]
                    self.assertIn(anchor, ids, (p, dest))

    def test_legacy_metadata(self):
        for key in ('location-eng','artist','comment','com.apple.quicktime.location.ISO6709'):
            info = {'format':{}, 'streams':[{'tags':{key:'sample'}}]}
            with patch('package.probe', return_value=info):
                self.assertRaisesRegex(ValueError, 'metadata', check_video_tags, 'sample')

    def test_delivery_inclusion(self):
        rules = (ROOT/'.gitignore').read_text().splitlines()
        self.assertGreater(rules.index('!/.agents/skills/delivery/'),rules.index('**/delivery/'))

    @patch('package.probe', return_value={'format':{},'streams':[]})
    def test_review_checks(self, probe):
        with tempfile.TemporaryDirectory() as tmp:
            j=Path(tmp).resolve()
            base=j/'project/revisions/r0001'
            base.mkdir(parents=True)
            (j/'delivery').mkdir()
            movie=base/'review.mp4'
            movie.write_bytes(b'stub for hash tests')
            (j/'post.txt').write_text('Sample')
            Image.new('RGB',(1080,1920)).save(j/'cover.jpg')
            save(base/'review.json',dict(technical_pass=True,sha256=digest(movie)))
            save(base/'checks.json',dict(timing_errors=[],review_flags=['speech review'],sha256=digest(movie)))
            rec=dict(technical_pass=False,files={p.name:digest(p) for p in base.iterdir()})
            save(base/'render.json',rec)
            def bundle(name):
                return package(j,'r0001',name,'cover.jpg','post.txt')
            self.assertRaises(ValueError,bundle,'failed-check')
            rec['technical_pass']=True
            (base/'render.json').write_text(json.dumps(rec))
            self.assertRaises(ValueError,bundle,'../outside')
            cover=Image.new('RGB',(1080,1920))
            exif=cover.getexif()
            exif[315]='Sample artist'
            cover.save(j/'cover.jpg',exif=exif)
            self.assertRaisesRegex(ValueError,'metadata',bundle,'tagged')
            self.assertFalse((j/'delivery/tagged').exists())
            cover.save(j/'cover.jpg')
            out=bundle('demo')
            self.assertEqual(json.loads((out/'manifest.json').read_text())['review_flags'],['speech review'])
            movie.write_bytes(b'changed')
            self.assertRaises(ValueError,bundle,'changed-file')

if __name__=='__main__':
    unittest.main()
