"""Color regression tests. No camera media, external services or profile required."""
from pathlib import Path
import subprocess
import tempfile
import unittest
import numpy as np
import hdr


HLG = dict(color_space='bt2020nc', color_transfer='arib-std-b67',
           color_range='tv', color_primaries='bt2020')
DOVI = dict(side_data_type='DOVI configuration record', dv_profile=8,
            dv_bl_signal_compatibility_id=4, bl_present_flag=1)


class Color(unittest.TestCase):
    def test_iphone(self):
        video = dict(HLG, side_data_list=[DOVI, dict(rotation=-90)])
        self.assertEqual(hdr.classify(video), dict(mode='hlg', range='tv'))

    def test_sdr_bypass(self):
        for video in [{}, hdr.TAGS, dict(codec_name='hevc', pix_fmt='yuv420p10le')]:
            plan = hdr.classify(video)
            self.assertEqual(hdr.picture(plan), 'scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,format=yuv420p')
            with hdr.tables(None, [plan]) as path:
                self.assertIsNone(path)

    def test_pq(self):
        video = dict(HLG, color_transfer='smpte2084', color_range='pc',
                     side_data_list=[dict(DOVI, dv_bl_signal_compatibility_id=1)])
        self.assertEqual(hdr.classify(video), dict(mode='pq', range='pc'))

    def test_ambiguous(self):
        for change in (dict(color_primaries='bt709'), dict(color_range='unknown'),
                       dict(color_transfer='unknown'), dict(color_space='bt2020c')):
            with self.assertRaises(ValueError):
                hdr.classify(dict(HLG, **change))

    def test_incompatible_dolby_vision(self):
        for change in (dict(dv_profile=5), dict(bl_present_flag=0),
                       dict(dv_bl_signal_compatibility_id=1)):
            with self.assertRaises(ValueError):
                hdr.classify(dict(HLG, side_data_list=[dict(DOVI, **change)]))

    def test_output_gate(self):
        good = dict(hdr.TAGS, pix_fmt='yuv420p')
        hdr.verify(good)
        for change in (dict(color_transfer='unknown'), dict(pix_fmt='yuv420p10le'),
                       dict(side_data_list=[DOVI])):
            with self.assertRaises(ValueError):
                hdr.verify(dict(good, **change))

    def test_curve(self):
        for mode in ('hlg','pq'):
            data = np.array(list(hdr.cube(mode, 17)))
            self.assertTrue(np.isfinite(data).all())
            self.assertTrue((data >= 0).all() and (data <= 1).all())
            gray = data[::17*17+17+1]
            self.assertTrue((np.diff(gray, axis=0) >= 0).all())
            self.assertLess(np.ptp(gray,axis=1).max(), .001)
            self.assertTrue(np.all(gray[0] == 0))
            self.assertGreater(gray[-1,0], .95)
            self.assertEqual(data[16].argmax(), 0)

    def test_ffmpeg_pixel_values(self):
        # A neutral 10-bit limited-range midgray must change differently for HLG and PQ.
        plans = [dict(mode=m, range='tv') for m in ('hlg','pq')]
        with tempfile.TemporaryDirectory(prefix="color test '") as work:
            with hdr.tables(work, plans) as cwd:
                for plan in plans:
                    filters = hdr.picture(plan) + ',crop=2:2'
                    raw = subprocess.check_output(['ffmpeg','-v','error','-f','lavfi','-i',
                        'nullsrc=size=90x160,format=yuv420p10le,geq=lum=502:cb=512:cr=512',
                        '-vf',filters,'-frames:v','1','-f','rawvideo','-'], cwd=cwd)
                    target = 16 + 219 * (0.26 if plan['mode'] == 'hlg' else 0.345)**.438
                    self.assertAlmostEqual(raw[0], target, delta=2)
                    self.assertAlmostEqual(raw[4], 128, delta=2)
            self.assertFalse(list(Path(work).iterdir()))


if __name__ == '__main__':
    unittest.main()
