import base64
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch, MagicMock

spec = importlib.util.spec_from_file_location('demo_launcher', Path(__file__).resolve().parents[1] / 'demo_launcher.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class LauncherSafetyTests(unittest.TestCase):
    def config(self):
        migrations = sorted(p.stem for p in (launcher.ROOT / 'backend/src/WashFlow.Infrastructure/Persistence/Migrations').glob('*.cs') if p.stem[:14].isdigit() and not p.stem.endswith('.Designer'))
        return {'schemaVersion': 2, 'database': {'name': 'washflow_qa_guard', 'host': '127.0.0.1', 'port': 55440,
            'container': 'washflow-fixture-qa', 'containerId': 'a' * 64, 'cluster': '1234567890123456789',
            'volume': 'washflow-fixture-data', 'dataDirectory': '/var/lib/postgresql/data'},
            'jwtSigningKey': base64.b64encode(bytes(48)).decode(), 'sessionScope': 'launcher_0123456789abcdef',
            'device': launcher.DEVICE, 'postgresUser': 'fixture', 'postgresPassword': 'synthetic-only', 'migrations': migrations}

    def server(self):
        c = self.config(); d = c['database']
        instance = {'Id': d['containerId'], 'State': {'Running': True}, 'HostConfig': {'Tmpfs': None},
            'NetworkSettings': {'Ports': {'5432/tcp': [{'HostIp': '127.0.0.1', 'HostPort': str(d['port'])}]}},
            'Mounts': [{'Type': 'volume', 'Name': d['volume'], 'Source': '/docker/qa-data', 'Destination': d['dataDirectory'], 'RW': True}]}
        volume = {'Name': d['volume'], 'Driver': 'local', 'Mountpoint': '/docker/qa-data'}
        actual = {'database': d['name'], 'cluster': d['cluster'], 'port': 5432, 'readOnly': 'on', 'dataDirectory': d['dataDirectory'], 'migrations': c['migrations']}
        return instance, volume, actual

    def test_verified_private_identity_is_accepted_readonly_without_environment_hardcoding(self):
        with patch.object(launcher, 'run', side_effect=[json.dumps([x]) if i < 2 else json.dumps(x) for i, x in enumerate(self.server())]) as run:
            result = launcher.inspect_database(self.config())
            self.assertEqual('washflow_qa_guard', result['database'])
            args = run.call_args
            self.assertEqual('-c default_transaction_read_only=on', args.kwargs['env']['PGOPTIONS'])
            self.assertNotIn('synthetic-only', ' '.join(args.args[0]))
            self.assertEqual('5432', args.args[0][args.args[0].index('-p') + 1])

    def test_original_obsolete_and_unsafe_targets_fail_before_any_docker_call(self):
        for field, value in [('name', 'washflow_phase9e_db'), ('host', 'localhost'), ('host', '0.0.0.0'),
            ('port', 5432), ('port', 55439), ('port', 5080), ('port', True), ('container', 'washflow-postgres'),
            ('container', 'washflow-final-sprint-tests'), ('containerId', 'wrong'), ('cluster', ''), ('volume', 'washflow-postgres-data')]:
            config = self.config(); config['database'][field] = value
            with self.subTest(field=field, value=value), patch.object(launcher, 'run') as run, self.assertRaises(launcher.GuardError):
                launcher.inspect_database(config)
            run.assert_not_called()

    def test_legacy_config_requires_explicit_registration(self):
        config = self.config(); config.pop('schemaVersion')
        with self.assertRaisesRegex(launcher.GuardError, 'v2'): launcher.validate(config)

    def test_missing_or_unavailable_container_is_clear_and_never_created(self):
        with patch.object(launcher, 'run', side_effect=subprocess.CalledProcessError(1, ['docker'], stderr='No such container')) as run:
            with self.assertRaisesRegex(launcher.GuardError, 'container bulunamadı'): launcher.inspect_database(self.config())
            self.assertEqual(1, run.call_count)

    def test_missing_docker_cli_is_clear(self):
        with patch.object(launcher, 'run', side_effect=FileNotFoundError()), self.assertRaisesRegex(launcher.GuardError, 'Docker komutu'): launcher.inspect_database(self.config())

    def test_replaced_stopped_publicly_exposed_or_ephemeral_container_is_rejected(self):
        for mutation in ['id', 'stopped', 'public', 'tmpfs', 'bind', 'wrong-volume', 'shadow']:
            instance, volume, actual = self.server()
            if mutation == 'id': instance['Id'] = 'b' * 64
            if mutation == 'stopped': instance['State']['Running'] = False
            if mutation == 'public': instance['NetworkSettings']['Ports']['5432/tcp'].append({'HostIp': '0.0.0.0', 'HostPort': '55440'})
            if mutation == 'tmpfs': instance['HostConfig']['Tmpfs'] = {'/var/lib/postgresql/data': ''}
            if mutation == 'bind': instance['Mounts'][0]['Type'] = 'bind'
            if mutation == 'wrong-volume': instance['Mounts'][0]['Name'] = 'washflow-other-data'
            if mutation == 'shadow': instance['Mounts'].append({'Destination': '/var/lib/postgresql/data/base'})
            with self.subTest(mutation=mutation), patch.object(launcher, 'run', side_effect=[json.dumps([instance])]) as run, self.assertRaises(launcher.GuardError): launcher.inspect_database(self.config())
            self.assertEqual(1, run.call_count)

    def test_missing_or_changed_volume_fails_before_sql(self):
        instance, volume, actual = self.server()
        for response in [subprocess.CalledProcessError(1, ['docker']), json.dumps([{**volume, 'Mountpoint': '/wrong'}]), json.dumps([{**volume, 'Driver': 'other'}])]:
            with patch.object(launcher, 'run', side_effect=[json.dumps([instance]), response]) as run, self.assertRaises(launcher.GuardError): launcher.inspect_database(self.config())
            self.assertEqual(2, run.call_count)

    def test_missing_database_is_reported_without_provider_details_or_creation(self):
        instance, volume, _ = self.server()
        error = subprocess.CalledProcessError(2, ['psql'], stderr='database "private" does not exist; synthetic-secret')
        with patch.object(launcher, 'run', side_effect=[json.dumps([instance]), json.dumps([volume]), error]), self.assertRaises(launcher.GuardError) as caught: launcher.inspect_database(self.config())
        self.assertIn('veritabanı bulunamadı', str(caught.exception)); self.assertNotIn('synthetic-secret', str(caught.exception))

    def test_database_cluster_history_and_readonly_identity_are_all_required(self):
        for field, value in [('database', 'other'), ('cluster', '123'), ('port', 1234), ('readOnly', 'off'), ('dataDirectory', '/other'), ('migrations', [])]:
            instance, volume, actual = self.server(); actual[field] = value
            with self.subTest(field=field), patch.object(launcher, 'run', side_effect=[json.dumps([x]) if i < 2 else json.dumps(x) for i, x in enumerate([instance, volume, actual])]), self.assertRaises(launcher.GuardError): launcher.inspect_database(self.config())

    def test_private_source_rejects_public_permissions_symlinks_and_repository_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder); path = root / 'config.json'; path.write_text('{}'); path.chmod(0o644)
            with self.assertRaises(launcher.GuardError): launcher.private_json(path)
            path.chmod(0o600); self.assertEqual({}, launcher.private_json(path))
            link = root / 'link.json'; link.symlink_to(path)
            with self.assertRaises(launcher.GuardError): launcher.private_json(link)
            with patch.object(launcher, 'ROOT', root), self.assertRaises(launcher.GuardError): launcher.private_json(path)

    def test_unmanaged_port_is_never_reused_stopped_or_overwritten(self):
        with patch.object(launcher, 'listeners', return_value={1234}), patch.object(launcher.subprocess, 'Popen') as start, patch.object(launcher.os, 'kill') as stop:
            with self.assertRaises(launcher.GuardError): launcher.start_api(self.config(), {}, Path('/not-used/state.json'), 'source')
            start.assert_not_called(); stop.assert_not_called()

    def test_same_owned_healthy_api_is_reused_without_duplicate(self):
        with patch.object(launcher, 'listeners', return_value={1234}), patch.object(launcher, 'owned', return_value=True), patch.object(launcher, 'ready', return_value=True), patch.object(launcher.subprocess, 'Popen') as start:
            with contextlib.redirect_stdout(io.StringIO()): launcher.start_api(self.config(), {'apiPid': 1234, 'source': 'same'}, Path('/not-used/state.json'), 'same')
            start.assert_not_called()

    def test_changed_source_or_unhealthy_api_is_not_silently_reused(self):
        for source, ready in [('new', True), ('old', False)]:
            with patch.object(launcher, 'listeners', return_value={1234}), patch.object(launcher, 'owned', return_value=True), patch.object(launcher, 'ready', return_value=ready), patch.object(launcher.subprocess, 'Popen') as start:
                with self.assertRaises(launcher.GuardError): launcher.start_api(self.config(), {'apiPid': 1234, 'source': 'old'}, Path('/not-used/state.json'), source)
                start.assert_not_called()

    def test_owned_starting_api_is_not_duplicated_before_it_listens(self):
        with patch.object(launcher, 'listeners', return_value=set()), patch.object(launcher, 'owned', return_value=True), patch.object(launcher.subprocess, 'Popen') as start:
            with self.assertRaises(launcher.GuardError): launcher.start_api(self.config(), {}, Path('/not-used/state.json'), 'source')
            start.assert_not_called()

    def test_api_build_failure_does_not_start_a_process(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(launcher, 'listeners', return_value=set()), patch.object(launcher, 'owned', return_value=False), patch.object(launcher.subprocess, 'run', return_value=MagicMock(returncode=1)), patch.object(launcher.subprocess, 'Popen') as start:
            with self.assertRaisesRegex(launcher.GuardError, 'derlenemedi'): launcher.start_api(self.config(), {}, Path(folder) / 'state.json', 'source')
            start.assert_not_called()

    def test_api_startup_exit_preserves_log_and_stops_only_owned_process(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(launcher, 'listeners', return_value=set()), patch.object(launcher, 'owned', return_value=False), patch.object(launcher.subprocess, 'run', return_value=MagicMock(returncode=0)), patch.object(launcher.subprocess, 'Popen') as start, patch.object(launcher, 'process_birth', return_value='birth'), patch.object(launcher, 'stop_process') as stop:
            start.return_value.pid = 123; start.return_value.poll.return_value = 1; state = {}
            with self.assertRaisesRegex(launcher.GuardError, 'hazır olmadı'): launcher.start_api(self.config(), state, Path(folder) / 'state.json', 'source')
            stop.assert_called_once_with(state, 'api'); self.assertTrue(state['apiStartFailed']); self.assertEqual(1, len(list(Path(folder).glob('api-*.log'))))

    def test_pid_birth_match_alone_cannot_authorize_stopping_unrelated_process(self):
        with patch.object(launcher, 'process_birth', return_value='same'), patch.object(launcher, 'run', return_value='/usr/bin/unrelated'):
            self.assertFalse(launcher.owned({'apiPid': 1234, 'apiBirth': 'same'}, 'api'))

    def test_safe_shutdown_waits_and_never_signals_unowned_process(self):
        with patch.object(launcher, 'owned', side_effect=[True, True, False]), patch.object(launcher.os, 'kill') as kill, patch.object(launcher.time, 'sleep'):
            state = {'apiPid': 123}; launcher.stop_process(state, 'api'); kill.assert_called_once_with(123, launcher.signal.SIGTERM); self.assertTrue(state['apiStopped'])
        with patch.object(launcher, 'owned', return_value=False), patch.object(launcher.os, 'kill') as kill: launcher.stop_process({}, 'api'); kill.assert_not_called()

    def test_shutdown_timeout_never_escalates_to_force_kill(self):
        with patch.object(launcher, 'owned', return_value=True), patch.object(launcher.os, 'kill') as kill, patch.object(launcher.time, 'sleep'):
            with self.assertRaisesRegex(launcher.GuardError, 'zorla'): launcher.stop_process({'apiPid': 123}, 'api')
            self.assertEqual(1, kill.call_count)

    def test_database_restart_with_same_persistent_identity_is_accepted_but_replacement_is_not(self):
        responses = [json.dumps([x]) if i < 2 else json.dumps(x) for i, x in enumerate(self.server())]
        with patch.object(launcher, 'run', side_effect=responses + responses):
            self.assertEqual(launcher.inspect_database(self.config()), launcher.inspect_database(self.config()))
        instance, _, _ = self.server(); instance['Id'] = 'c' * 64
        with patch.object(launcher, 'run', return_value=json.dumps([instance])), self.assertRaises(launcher.GuardError): launcher.inspect_database(self.config())

    def test_registration_preserves_key_scope_and_expected_manifest_pins(self):
        from types import SimpleNamespace
        config = self.config(); d = config['database']
        manifest = {key: d[key] for key in ['host', 'port', 'container', 'containerId', 'cluster']}
        manifest.update(database=d['name'], volume=d['volume'])
        with tempfile.TemporaryDirectory() as folder:
            runtime = Path(folder) / 'new-runtime'
            args = SimpleNamespace(manifest=Path('/private/manifest'), secrets=Path('/private/secrets'), runtime=runtime)
            with patch.object(launcher, 'private_json', side_effect=[manifest, config]), patch.object(launcher, 'inspect_database') as inspect, contextlib.redirect_stdout(io.StringIO()) as output:
                launcher.initialize(args)
            registered = json.loads((runtime / 'qa-runtime.json').read_text())
            self.assertEqual(config['jwtSigningKey'], registered['jwtSigningKey'])
            self.assertEqual(config['sessionScope'], registered['sessionScope'])
            self.assertEqual(d, registered['database'])
            self.assertEqual(0o600, (runtime / 'qa-runtime.json').stat().st_mode & 0o777)
            self.assertNotIn(config['jwtSigningKey'], output.getvalue()); self.assertNotIn(config['postgresPassword'], output.getvalue())
            inspect.assert_called_once_with(registered)

    def test_registration_rejects_different_secret_target_before_any_live_enrollment(self):
        from types import SimpleNamespace
        config = self.config(); d = config['database']
        manifest = {key: d[key] for key in ['host', 'port', 'container', 'containerId', 'cluster']}; manifest.update(database='washflow_qa_different', volume=d['volume'])
        with patch.object(launcher, 'private_json', side_effect=[manifest, config]), patch.object(launcher, 'inspect_database') as inspect:
            with self.assertRaises(launcher.GuardError): launcher.initialize(SimpleNamespace(manifest=Path('/manifest'), secrets=Path('/secrets'), runtime=Path('/unused')))
            inspect.assert_not_called()

    def test_flutter_healthy_matching_runner_is_reused_without_duplicate(self):
        with patch.object(launcher, 'owned', return_value=True), patch.object(launcher, 'runner_pid', return_value=456), patch.object(launcher.subprocess, 'Popen') as start, contextlib.redirect_stdout(io.StringIO()):
            launcher.start_flutter(self.config(), {'runnerPid': 456}, Path('/unused'))
            start.assert_not_called()
        with patch.object(launcher, 'owned', return_value=True), patch.object(launcher, 'runner_pid', return_value=999), patch.object(launcher.subprocess, 'Popen') as start, self.assertRaises(launcher.GuardError):
            launcher.start_flutter(self.config(), {'runnerPid': 456}, Path('/unused'))
        start.assert_not_called()

    def test_unmanaged_simulator_app_is_never_terminated_or_erased(self):
        with patch.object(launcher, 'owned', return_value=False), patch.object(launcher, 'runner_pid', return_value=456), patch.object(launcher, 'run') as run, patch.object(launcher.subprocess, 'Popen') as start:
            with self.assertRaises(launcher.GuardError): launcher.start_flutter(self.config(), {}, Path('/unused'))
            run.assert_not_called(); start.assert_not_called()

    def test_state_is_written_atomically_with_private_permissions(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'state.json'; launcher.write_state(path, {'apiPid': 1}); launcher.write_state(path, {'apiPid': 2})
            self.assertEqual({'apiPid': 2}, json.loads(path.read_text())); self.assertEqual(0o600, path.stat().st_mode & 0o777)
            self.assertEqual([path], list(Path(folder).iterdir()))


if __name__ == '__main__': unittest.main()
