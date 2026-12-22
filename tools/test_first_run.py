"""Test onboarding transitions in a disposable home without installing software."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch, Mock
import first_run as start
import architect

GOOD = dict(storage={'status': 'available'}, issues=[], passed=True)
BAD = dict(GOOD, issues=['Python library check failed'], passed=False)


class Onboarding(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.home = Path(tmp.name).resolve()
        for context in (patch.object(Path, 'home', return_value=self.home),
                        patch.object(start.setup, 'ENV', self.home / '.venv')):
            context.start()
            self.addCleanup(context.stop)
        report = patch.object(start.diagnostics, 'report', return_value=GOOD)
        self.report = report.start()
        self.addCleanup(report.stop)
        command = patch.object(start.subprocess, 'run', return_value=Mock(returncode=0))
        self.command = command.start()
        self.addCleanup(command.stop)

    def test_blank_and_read_only(self):
        self.report.return_value = BAD
        self.assertEqual(start.run()['setup_steps'], ['install'])
        self.assertEqual(start.run('shop')['interview']['action'], 'start_business')
        self.command.assert_not_called()
        self.assertFalse(list(self.home.iterdir()))

    def test_interview_lifecycle(self):
        architect.update('shop', {'answers': {'name': 'Private shop'}})
        self.assertEqual(start.run()['interview'], {'action': 'select_business'})
        state = start.run('shop')
        self.assertEqual(state['interview']['action'], 'resume')
        self.assertNotIn('Private shop', str(state))
        self.assertNotIn('name', state['interview']['missing'])
        self.assertEqual(start.run('other')['interview']['action'], 'start_business')
        view = architect.update('shop', {'answers': {k:k for k in architect.REQUIRED[1:]}})
        self.assertEqual(start.run('shop')['interview']['action'], 'review')
        self.assertFalse(start.run('shop')['production_ready'])
        architect.confirm('shop', view['review_id'])
        self.assertTrue(start.run('shop', True)['production_ready'])
        self.command.assert_not_called()
        self.report.return_value = BAD
        self.assertFalse(start.run('shop')['production_ready'])
        architect.update('shop', {'answers': {'voice': 'Friendly'}})
        self.assertEqual(start.run('shop')['interview']['action'], 'review')
        self.assertFalse(start.run('shop')['production_ready'])

    def test_install_and_repeat_check(self):
        self.report.side_effect = [BAD, GOOD]
        state = start.run(prepare=True)
        self.assertTrue(state['system_ready'])
        self.assertEqual(self.command.call_args.args[0][-1], 'install')
        self.assertFalse(state['production_ready'])

    def test_unrelated_environment(self):
        start.setup.ENV.mkdir()
        self.report.return_value = BAD
        self.assertEqual(start.run(prepare=True)['setup_steps'], ['unmanaged_environment'])
        self.command.assert_not_called()

    def test_failed_repair_stops(self):
        start.setup.ENV.mkdir()
        (start.setup.ENV / '.studio-environment').write_text(start.setup.MARKER)
        self.report.return_value = BAD
        self.command.return_value.returncode = 1
        state = start.run(prepare=True)
        self.assertEqual(state['attempted'], dict(action='repair', exit_code=1))
        self.assertFalse(state['system_ready'])
        self.command.assert_called_once()

    def test_media_permission(self):
        self.report.return_value = dict(BAD, issues=['ffprobe missing from PATH'])
        start.run(prepare=True)
        self.command.assert_not_called()
        start.run(prepare=True, with_ffmpeg=True)
        self.assertIn('--with-ffmpeg', self.command.call_args.args[0])

    def test_blockers(self):
        self.report.return_value = dict(BAD, storage={'status':'no directory access'})
        start.run(prepare=True)
        self.report.return_value = dict(BAD, issues=['Missing encoders libx264'])
        start.run(prepare=True)
        self.command.assert_not_called()


if __name__ == '__main__':
    unittest.main()
