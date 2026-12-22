import unittest
import json
import os
from pathlib import Path
from unittest.mock import patch
import tempfile
from fractions import Fraction
import checks
import settings
import reel

class Launch(unittest.TestCase):
    def test_layers(self):
        business={'audio':{'music_db':-23},'brand':{'name':'Example'}}
        edit={'audio':{'music_db':-27}}
        got=settings.resolve(business,edit)
        self.assertEqual(got['audio']['music_db'],-27)
        self.assertEqual(got['brand']['name'],'Example')
        self.assertEqual(settings.resolve(business)['audio']['music_db'],-23)
        self.assertEqual(settings.DEFAULTS['audio']['music_db'],-18)
        for bad in [{'qc':{'sync_ms':100}},{'audio':{'gain_db':True}},{'brand':{'typo':1}}]:
            with self.assertRaises(ValueError): settings.resolve(bad)

    def test_words(self):
        self.assertFalse(checks.compare('We’re here!',"we're here"))
        self.assertEqual(checks.compare('do a time audit','do a audit')[0]['expected'],['time'])
        self.assertEqual(checks.compare('go go now','go now')[0]['change'],'delete')
        self.assertEqual(checks.compare('go now','go later')[0]['change'],'replace')

    def test_holds(self):
        log='freeze_start: 0.5\nfreeze_end: 2\nfreeze_start: 3'
        self.assertEqual(checks.freezes(log,150,[[15,60]]),
            [dict(frames=[15,60],intentional=True),dict(frames=[90,150],intentional=False)])

    def test_pts(self):
        v=dict(time_base='1/30',duration_ts=30,start_pts=0)
        a=dict(time_base='1/48000',duration_ts=48000,start_pts=0,sample_rate='48000',channels=2)
        self.assertFalse(checks.timing(v,a,30,range(30),60))
        self.assertTrue(checks.timing(v,a,30,[0]*30,60))
        for change in [dict(duration_ts=45120),dict(start_pts=2880),dict(duration_ts=50880)]:
            self.assertTrue(checks.timing(v,dict(a,**change),30,range(30),60))

    def test_missing_transcriber(self):
        with patch('checks.shutil.which',return_value='/missing/whisper'):
            self.assertEqual(checks.speech(None,'one',None)['status'],'unavailable')
        self.assertEqual(checks.speech(None,None,None)['status'],'unchecked')

def smoke(job):
    job.mkdir(exist_ok=False)
    for name in ('raw','work','project'):
        (job/name).mkdir()
    movie=job/'raw/example.mp4'
    reel.ff('-f','lavfi','-i','testsrc2=size=216x384:rate=30:duration=1',
            '-vf','tpad=stop_mode=clone:stop_duration=1.5','-an','-c:v','libx264',movie)
    for name,freq,gain in [('dialogue',440,5),('alternate',500,5),('music',220,0),('bed',330,0)]:
        reel.ff('-f','lavfi','-i',f'sine=frequency={freq}:sample_rate=48000:duration=2.5',
                '-af',f'volume={gain}dB','-ac',2,job/'work'/(name+'.wav'))
    reel.initialize(job,[dict(source=movie.name,sha256=reel.digest(movie),media=reel.probe(movie))])
    def edit(n,**kw):
        p=job/'project'/(n+'.json')
        p.write_text(json.dumps(dict(reel.read(p),**kw)))
    edit('timeline',cuts=[dict(source='s001',frames=[0,75])])
    edit('verification',expected=False)
    edit('audio',mix='work/dialogue.wav',music='work/music.wav')
    images=[]; sounds=[]
    for i,change in enumerate([{},dict(music='work/bed.wav'),dict(mix='work/alternate.wav')],1):
        edit('audio',**change)
        if not reel.run(job,True): raise AssertionError('QC failure')
        root=job/'project/revisions'/('r%04d'%i)
        if 'unexpected freeze' not in reel.read(root/'checks.json')['review_flags']:
            raise AssertionError('Missing intentional fixture defect')
        for collection,kind in [(images,'v'),(sounds,'a')]:
            collection.append(reel.call('ffmpeg','-v','error','-i',root/'review.mp4','-map','0:'+kind,
                                     '-c','copy','-f','hash','-').stdout)
    if len(set(images))!=1 or len(set(sounds))!=3: raise AssertionError('Selective rendering failed')
    edit('verification',holds=[[0,75]])
    if not reel.run(job,True): raise AssertionError('QC failed')
    if reel.read(job/'project/revisions/r0004/checks.json')['review_flags']: raise AssertionError('Hold flagged')
    if not reel.run(job,False): raise AssertionError('Resume failed')
    print('PASS picture unchanged, sound changed twice, freeze flagged, declared hold accepted, resume verified')
if __name__=='__main__':
    import sys
    if len(sys.argv)==3 and sys.argv[1]=='--smoke':
        smoke(Path(sys.argv[2]).expanduser().resolve())
    else:
        unittest.main()
