"""Run using python3 -B tools/test_architect.py. All profile writes use a disposable home."""
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import architect as a
import reel

SHOP=dict(name='River Wheel',offer='Flat repair',audience='Bike commuters',obstacle='Getting home',
          goal='Service visits',voice='Direct and friendly',cta='Visit the service desk')

class Interview(unittest.TestCase):
    def setUp(self):
        home=tempfile.TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home=Path(home.name).resolve()
        env=patch.dict(os.environ,HOME=str(self.home))
        env.start()
        self.addCleanup(env.stop)

    def finish(self,slug='river',**changes):
        view=a.update(slug,dict(answers=dict(SHOP,**changes)))
        return a.confirm(slug,view['review_id'])

    def test_resume(self):
        view=a.update('river',dict(answers={'name':'River Wheel'}))
        self.assertEqual(len(view['missing']),6)
        with self.assertRaises(ValueError):a.confirm('river',view['review_id'])
        with self.assertRaises(ValueError):a.approved('river')
        self.assertEqual(a.preview('river'),view)
        a.update('river',dict(answers={k:v for k,v in SHOP.items() if k!='name'}))
        self.assertEqual(a.preview('river')['missing'],[])

    def test_review(self):
        version=self.finish()
        old=a.preview('river')['review_id']
        self.assertEqual(a.confirm('river',old),version)
        a.update('river',{'answers':{'name':'New Name'}})
        with self.assertRaises(ValueError):a.confirm('river',old)
        self.assertEqual(a.approved('river')['business']['brand']['name'],'River Wheel')
        self.assertNotEqual(a.confirm('river',a.preview('river')['review_id']),version)
        self.assertEqual(a.approved('river')['business']['brand']['name'],'New Name')

    def test_snapshot(self):
        a.update('river',dict(style={'audio':{'music_db':-24},'brand':{'primary':'#102048'}}))
        self.finish(reviewer='Owner',channels='private-route',delivery='handoff only')
        self.finish('bakery',name='Bakery')
        job=self.home/'job'
        (job/'project').mkdir(parents=True)
        reel.initialize(job,[],a.approved('river'))
        self.finish(name='River Wheel II')
        self.assertEqual(a.approved('bakery')['business']['brand']['name'],'Bakery')
        self.assertEqual(a.approved('bakery')['business']['audio']['music_db'],-18)
        business=reel.read(job/'project/business.json')
        self.assertEqual(business['brand']['name'],'River Wheel')
        self.assertEqual(business['audio']['music_db'],-24)
        brief=reel.read(job/'project/brief.json')
        self.assertEqual(brief['creative'],SHOP)
        self.assertNotIn('private-route',json.dumps(brief))

    def test_reject(self):
        for slug in ('','..','../escape','A/B','a b'):
            with self.assertRaises(ValueError):a.preview(slug)
        for bad in [{'answers':{'password':'x'}},{'answers':{'voice':'api_key=x'}},
                    {'answers':{'website':'https://example.test/?token=x'}},
                    {'style':{'brand':{'primary':'almost red'}}},{'style':{'qc':{'sync_ms':70}}}]:
            with self.assertRaises(ValueError):a.update('shop',bad)
        self.assertFalse(a.folder('shop').exists())

    def test_tamper(self):
        version=self.finish()
        (version/'business.json').write_text('{}')
        with self.assertRaises(ValueError):a.approved('river')

    def test_no_profile(self):
        job=self.home/'job'
        (job/'project').mkdir(parents=True)
        self.finish()
        reel.initialize(job,[])
        self.assertFalse((job/'project/brief.json').exists())
        self.assertEqual(reel.read(job/'project/business.json'),reel.settings.business())

if __name__=='__main__':
    unittest.main()
