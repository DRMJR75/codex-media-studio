"""Exercise recovery without installing packages or invoking Homebrew."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
import setup_studio as setup


class Recovery(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.env = self.root / '.venv'

    def managed(self):
        self.env.mkdir()
        (self.env / '.studio-environment').write_text(setup.MARKER)
        (self.env / 'original').write_text('saved')

    def test_healthy_no_install(self):
        self.managed()
        with patch.object(setup, 'verify_environment', return_value='ok'), patch.object(setup, 'install') as install:
            self.assertEqual(setup.repair(self.env), 'ok')
            install.assert_not_called()
        self.assertEqual(list(self.root.iterdir()), [self.env])

    def test_unmanaged_and_symlink(self):
        self.env.mkdir()
        with self.assertRaises(ValueError):
            setup.repair(self.env)
        link = self.root / 'link'
        link.symlink_to(self.env, target_is_directory=True)
        with self.assertRaises(ValueError):
            setup.repair(link)

    def test_new_environment_failure(self):
        with patch.object(setup, 'install', side_effect=OSError), self.assertRaises(OSError):
            setup.repair(self.env)
        self.assertFalse(self.env.exists())
        self.assertTrue(next(self.root.glob('.studio-recovery-*/failed')).is_dir())

    def test_rollback_validation_failure(self):
        self.managed()
        with patch.object(setup, 'verify_environment', side_effect=[FileNotFoundError(), ValueError()]), patch.object(setup, 'install'), self.assertRaises(ValueError):
            setup.repair(self.env)
        self.assertEqual((self.env / 'original').read_text(), 'saved')

    def test_rollback_interrupt(self):
        self.managed()
        with patch.object(setup, 'verify_environment', side_effect=ValueError), patch.object(setup, 'install', side_effect=KeyboardInterrupt), self.assertRaises(KeyboardInterrupt):
            setup.repair(self.env)
        self.assertEqual((self.env / 'original').read_text(), 'saved')

    def test_active_interpreter_and_backup(self):
        self.managed()
        link = self.env / 'python'
        link.symlink_to(sys.executable)
        with patch.object(sys, '_base_executable', str(link), create=True), patch.object(setup, 'verify_environment', side_effect=[ValueError(), 'ok']), patch.object(setup, 'install') as install:
            self.assertEqual(setup.repair(self.env), 'ok')
            install.assert_called_once_with(self.env, Path(sys.executable).resolve())
        self.assertEqual(next(self.root.glob('.studio-recovery-*/previous/original')).read_text(), 'saved')

    def test_missing_media_stops_before_rebuild(self):
        with patch.object(sys, 'argv', ['setup_studio.py', 'repair']), patch.object(setup, 'ENV', self.env), patch.object(setup, 'media', return_value=['ffprobe missing from PATH']), patch.object(setup, 'repair') as repair, patch.object(setup.subprocess, 'run') as run:
            with self.assertRaisesRegex(ValueError, 'ffprobe'):
                setup.main()
            repair.assert_not_called()
            run.assert_not_called()
