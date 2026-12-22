"""Isolated diagnostics tests. No downloads, device access or client media."""
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
import diagnostics as d

class Diagnostics(unittest.TestCase):
    def test_denied_hardware(self):
        with patch.object(d.platform,'system',return_value='Darwin'),patch.object(d.setup,'query',side_effect=PermissionError):
            info=d.machine()
            self.assertIsNone(info['ram_bytes'])
            self.assertIsNone(info['cpu'])

    def test_missing_programs(self):
        with patch.object(d.shutil,'which',return_value=None),patch.object(d.setup,'query') as call:
            self.assertIn('missing',d.encoders('Linux')['libx264'])
            call.assert_not_called()

    def test_listing_does_not_imply_success(self):
        with patch.object(d.shutil,'which',side_effect=lambda s:s),patch.object(d.setup,'query',
                side_effect=[b' V....D libx264\n V....D h264_videotoolbox\n',b'fake',b'{"streams":[]}',PermissionError()]):
            result=d.encoders('Darwin')
            self.assertEqual(result['libx264'],'invalid output')
            self.assertEqual(result['h264_videotoolbox'],'probe failed')

    def test_unavailable_accelerator_is_optional(self):
        with patch.object(d,'machine',return_value={'system':'Linux'}),patch.object(d,'storage',return_value={'status':'available'}),patch.object(d,'encoders',return_value={'libx264':'passed','h264_nvenc':'probe failed'}),patch.object(d.setup,'media',return_value=[]),patch.object(d.setup,'libraries',return_value='test'):
            self.assertTrue(d.report()['passed'])

    def test_space_check_no_write(self):
        with tempfile.TemporaryDirectory() as home:
            path=Path(home).resolve()/'Movies/reels'
            result=d.storage(path,10**30)
            self.assertEqual(result['status'],'insufficient space')
            self.assertTrue(result['estimated_on_parent'])
            self.assertFalse(path.parent.exists())

    def test_symlink(self):
        with tempfile.TemporaryDirectory() as home:
            folder=Path(home).resolve()
            link=folder/'reels'
            try:
                link.symlink_to(folder,target_is_directory=True)
            except OSError:
                self.skipTest('Symlinks unavailable')
            self.assertEqual(d.storage(link,0)['status'],'redirected path')

    def test_no_model(self):
        with tempfile.TemporaryDirectory() as home,patch.object(d.shutil,'which',return_value=d.sys.executable),patch.dict(d.os.environ,STUDIO_WHISPER_MODEL=home):
            self.assertEqual(d.whisper({'system':'Darwin','architecture':'arm64'}),'model files incomplete')

if __name__=='__main__':
    unittest.main()
