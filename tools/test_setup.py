"""Dependency checks with no downloads, Homebrew calls or profile changes."""
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import setup_studio as setup

class Setup(unittest.TestCase):
    def test_missing_programs(self):
        with patch('setup_studio.shutil.which',return_value=None), patch('setup_studio.query') as run:
            self.assertEqual(len(setup.media()),2)
            run.assert_not_called()

    def test_missing_features(self):
        with patch('setup_studio.shutil.which',side_effect=lambda n:n), patch('setup_studio.query',return_value=b' .. ebur128 A->N\n'):
            issues=setup.media()
            self.assertIn('freezedetect',issues[0])
            self.assertNotIn('ebur128',issues[0])
            self.assertIn('libx264',issues[1])

    def test_preserves_existing_environment(self):
        with tempfile.TemporaryDirectory() as tmp:
            env=Path(tmp)/'.venv'
            env.mkdir()
            with patch('setup_studio.subprocess.run') as run:
                self.assertRaises(ValueError,setup.install,env)
                run.assert_not_called()
                self.assertEqual(list(env.iterdir()),[])

    def test_default_never_installs(self):
        with patch.object(sys,'argv',['setup_studio.py']),patch('setup_studio.media',return_value=[]),patch('setup_studio.libraries',return_value='mock'),patch('setup_studio.install') as install,patch('setup_studio.subprocess.run') as run:
            self.assertEqual(setup.main(),0)
            install.assert_not_called()
            run.assert_not_called()

    def test_brew_requires_opt_in(self):
        with patch.object(sys,'argv',['setup_studio.py','install']),patch('setup_studio.media',return_value=['ffmpeg missing']),patch('setup_studio.subprocess.run') as run:
            self.assertRaises(ValueError,setup.main)
            run.assert_not_called()

if __name__=='__main__':
    unittest.main()
