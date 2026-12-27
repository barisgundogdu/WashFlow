import importlib.util
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('supervisor', Path(__file__).resolve().parents[1] / 'qa/run_supervisor_rehearsal.py')
runner = importlib.util.module_from_spec(spec)
spec.loader.exec_module(runner)


class SupervisorSafetyTests(unittest.TestCase):
    def test_both_phases_always_disable_uninstall(self):
        config = {'device': 'synthetic-device', 'sessionScope': 'launcher_0123456789abcdef'}
        for phase in ('flow', 'reopen'):
            cmd = runner.command(config, 'p0_20261215_0123456789abcdef', phase)
            self.assertEqual(cmd.count('--no-uninstall'), 1)
            self.assertNotIn('--uninstall', cmd)
            self.assertIn('--dart-define=SUPERVISOR_SAFE_RUN=true', cmd)
            self.assertFalse(any('password' in value.lower() for value in cmd))

    def test_invalid_scope_and_recovery_phase_cannot_launch(self):
        for scope, phase in [('launcher_0123456789abcdef', 'flow'), ('p0_20261215_0123456789abcdef', 'recover')]:
            with self.assertRaises(runner.launcher.GuardError):
                runner.command({}, scope, phase)

    def test_new_writes_require_explicit_opt_in_and_reopen_rejects_it(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            for phase, flag in [('flow', False), ('reopen', True), ('recover', False)]:
                with self.assertRaises(runner.launcher.GuardError):
                    runner.validate_request(phase, flag, p / 'config', p / 'state', p / 'output')

    def test_wrong_database_port_stops_before_identity_or_api_calls(self):
        with patch.object(runner.launcher, 'validate', return_value={'port': 55439}), \
                patch.object(runner.launcher, 'inspect_database') as inspect:
            with self.assertRaises(runner.launcher.GuardError):
                runner.verify_api(Path('unused'), {})
            inspect.assert_not_called()

    def test_existing_state_and_evidence_are_never_overwritten(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / 'state').write_text('preserved')
            with self.assertRaises(runner.launcher.GuardError):
                runner.validate_request('flow', True, p / 'config', p / 'state', p / 'output')
            (p / 'output').mkdir()
            with self.assertRaises(runner.launcher.GuardError):
                runner.validate_request('reopen', False, p / 'config', p / 'state', p / 'output')
            self.assertEqual((p / 'state').read_text(), 'preserved')

    def test_public_output_and_symlink_state_are_rejected(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            with self.assertRaises(runner.launcher.GuardError):
                runner.validate_request('flow', True, p / 'config', p / 'state', p.parent / 'public')
            (p / 'real').write_text('preserved')
            (p / 'state').symlink_to(p / 'real')
            with self.assertRaises(runner.launcher.GuardError):
                runner.validate_request('reopen', False, p / 'config', p / 'state', p / 'output')


if __name__ == '__main__':
    unittest.main()

class MissingSessionPreparationTests(unittest.TestCase):
    def test_explicit_missing_session_preparation_keeps_no_uninstall_and_no_credentials(self):
        cmd = runner.command({'device': 'synthetic-device', 'sessionScope': 'launcher_0123456789abcdef'}, 'p0_20261222_0123456789abcdef', 'prepare-session')
        self.assertIn('--no-uninstall', cmd)
        self.assertIn('--dart-define=P0_PHASE=prepare-session', cmd)
        self.assertFalse(any('password' in x.lower() for x in cmd))

    def test_missing_session_preparation_cannot_create_fixtures_or_replace_evidence(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / 'state').write_text('preserved')
            with self.assertRaises(runner.launcher.GuardError):
                runner.validate_request('prepare-session', True, p / 'config', p / 'state', p / 'output')
            (p / 'output').mkdir()
            with self.assertRaises(runner.launcher.GuardError):
                runner.validate_request('prepare-session', False, p / 'config', p / 'state', p / 'output')
            self.assertEqual('preserved', (p / 'state').read_text())
