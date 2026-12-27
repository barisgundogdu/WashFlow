import copy
import importlib.util
from pathlib import Path
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('washflow_cli', Path(__file__).resolve().parents[1] / 'washflow_cli.py')
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


class CommandSafetyTests(unittest.TestCase):
    def fixture(self):
        config = {'database': {'container': 'qa', 'containerId': 'a' * 64, 'volume': 'qa-volume', 'dataDirectory': '/var/lib/postgresql/data', 'port': 55440}}
        instance = {'Id': 'a' * 64, 'State': {'Running': False},
                    'HostConfig': {'PortBindings': {'5432/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '55440'}]}, 'Tmpfs': None},
                    'Mounts': [{'Destination': '/var/lib/postgresql/data', 'Name': 'qa-volume', 'Type': 'volume', 'RW': True, 'Source': '/qa'}]}
        volume = {'Name': 'qa-volume', 'Driver': 'local', 'Mountpoint': '/qa'}
        return config, instance, volume

    def identity(self, config, instance, volume):
        import json
        return patch.object(cli.launcher, 'run', side_effect=[json.dumps([instance]), json.dumps([volume])])

    def test_stopped_identity_is_checked_without_starting(self):
        c, i, v = self.fixture()
        with patch.object(cli.launcher, 'validate', return_value=c['database']), self.identity(c, i, v) as run:
            self.assertFalse(cli.cold_identity(c))
            self.assertFalse(any('start' in call.args[0] for call in run.call_args_list))

    def test_replaced_identity_public_port_or_wrong_volume_rejected_before_start(self):
        for case in ['identity', 'port', 'mount', 'tmpfs', 'shadow', 'volume']:
            c, i, v = self.fixture()
            if case == 'identity': i['Id'] = 'b' * 64
            if case == 'port': i['HostConfig']['PortBindings']['5432/tcp'][0]['HostIp'] = '0.0.0.0'
            if case == 'mount': i['Mounts'][0]['Type'] = 'bind'
            if case == 'tmpfs': i['HostConfig']['Tmpfs'] = {'/var/lib/postgresql': ''}
            if case == 'shadow': i['Mounts'].append({'Destination': '/var/lib/postgresql/data/base'})
            if case == 'volume': v['Mountpoint'] = '/wrong'
            with self.subTest(case=case), patch.object(cli.launcher, 'validate', return_value=c['database']), self.identity(c, i, v) as run:
                with self.assertRaises(cli.launcher.GuardError): cli.cold_identity(c)
                self.assertFalse(any('start' in call.args[0] for call in run.call_args_list))

    def test_only_explicit_start_qa_starts_exact_configured_container(self):
        c, _, _ = self.fixture()
        with patch.object(cli, 'cold_identity', return_value=False), patch.object(cli.launcher, 'run') as run, patch.object(cli.launcher, 'inspect_database') as inspect:
            cli.start_qa(c)
            run.assert_called_once_with(['docker', 'start', 'qa'])
            inspect.assert_called_once_with(c)

    def test_live_qa_is_reused_without_start(self):
        c, _, _ = self.fixture()
        with patch.object(cli, 'cold_identity', return_value=True), patch.object(cli.launcher, 'run') as run, patch.object(cli.launcher, 'inspect_database'):
            cli.start_qa(c)
            run.assert_not_called()

    def test_no_implicit_config_or_database_fallback(self):
        with self.assertRaises(cli.launcher.GuardError): cli.config_path(None)

    def test_build_has_no_install_or_device_mutation(self):
        with patch.object(cli, 'execute') as run:
            cli.build({})
            commands = [c.args[0] for c in run.call_args_list]
            self.assertIn(['flutter', 'build', 'ios', '--simulator', '--debug', '--no-pub'], commands)
            self.assertFalse(any('install' in c or 'uninstall' in c or 'migrate' in c for c in commands))

    def test_stop_always_delegates_owned_shutdown_not_database_lifecycle(self):
        with patch.object(cli, 'execute') as run:
            cli.launcher_command('stop', Path('/private/qa.json'), {})
            command = run.call_args.args[0]
            self.assertIn('stop', command)
            self.assertTrue(command[1].endswith('/scripts/demo_launcher.py'))
            self.assertNotIn('docker', command)

    def test_connection_escapes_semicolon_and_quotes_without_cli_credentials(self):
        c = {'database': {'host': '127.0.0.1', 'port': 55440, 'name': 'qa'}, 'postgresUser': 'qa', 'postgresPassword': 'x;"y'}
        self.assertIn('Password="x;""y"', cli.connection(c))

class ConfigPathSafetyTests(unittest.TestCase):
    def test_symlink_config_cannot_bypass_private_file_checks(self):
        import tempfile
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder)
            (p / 'private.json').write_text('{}')
            (p / 'alias.json').symlink_to(p / 'private.json')
            with self.assertRaises(cli.launcher.GuardError): cli.config_path(str(p / 'alias.json'))
