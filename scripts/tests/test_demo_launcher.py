import base64
import contextlib
import copy
import importlib.util
import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('demo_launcher', Path(__file__).resolve().parents[1] / 'demo_launcher.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


class LauncherSafetyTests(unittest.TestCase):
    def config(self):
        return {'database': {'name': 'washflow_qa_guard', 'host': '127.0.0.1', 'port': 55439, 'container': 'washflow-final-sprint-tests', 'cluster': 'qa-cluster'},
            'jwtSigningKey': base64.b64encode(bytes(48)).decode(), 'sessionScope': 'launcher_0123456789abcdef',
            'device': launcher.DEVICE, 'postgresUser': 'fixture', 'postgresPassword': 'synthetic-only', 'migrations': []}

    def test_original_or_wrong_server_is_rejected_before_process_start(self):
        for field, value in [('name', 'washflow_phase9e_db'), ('host', 'localhost'), ('port', 5432), ('container', 'washflow-postgres')]:
            config = self.config()
            config['database'][field] = value
            with self.assertRaises(launcher.GuardError):
                launcher.validate(config)

    def test_private_source_rejects_public_permissions_and_symlinks(self):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / 'config.json'
            path.write_text('{}')
            path.chmod(0o644)
            with self.assertRaises(launcher.GuardError):
                launcher.private_json(path)
            path.chmod(0o600)
            self.assertEqual({}, launcher.private_json(path))
            link = root / 'link.json'
            link.symlink_to(path)
            with self.assertRaises(launcher.GuardError):
                launcher.private_json(link)

    def test_repository_secret_file_is_rejected_even_for_relative_paths(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / 'config.json'
            path.write_text('{}')
            path.chmod(0o600)
            with patch.object(launcher, 'ROOT', Path(folder)), self.assertRaises(launcher.GuardError):
                launcher.private_json(path)

    def test_unmanaged_port_is_never_reused_stopped_or_overwritten(self):
        with patch.object(launcher, 'listeners', return_value={1234}), patch.object(launcher.subprocess, 'Popen') as start, patch.object(launcher.os, 'kill') as stop:
            with self.assertRaises(launcher.GuardError):
                launcher.start_api(self.config(), {}, Path('/not-used/state.json'), 'source')
            start.assert_not_called()
            stop.assert_not_called()

    def test_same_owned_healthy_api_is_reused_without_duplicate(self):
        with patch.object(launcher, 'listeners', return_value={1234}), patch.object(launcher, 'owned', return_value=True), patch.object(launcher, 'ready', return_value=True), patch.object(launcher.subprocess, 'Popen') as start:
            with contextlib.redirect_stdout(io.StringIO()):
                launcher.start_api(self.config(), {'apiPid': 1234, 'source': 'same'}, Path('/not-used/state.json'), 'same')
            start.assert_not_called()

    def test_changed_source_is_not_silently_reused(self):
        with patch.object(launcher, 'listeners', return_value={1234}), patch.object(launcher, 'owned', return_value=True), patch.object(launcher.subprocess, 'Popen') as start:
            with self.assertRaises(launcher.GuardError):
                launcher.start_api(self.config(), {'apiPid': 1234, 'source': 'old'}, Path('/not-used/state.json'), 'new')
            start.assert_not_called()

    def test_pid_birth_match_alone_cannot_authorize_stopping_unrelated_process(self):
        with patch.object(launcher, 'process_birth', return_value='same'), patch.object(launcher, 'run', return_value='/usr/bin/unrelated'):
            self.assertFalse(launcher.owned({'apiPid': 1234, 'apiBirth': 'same'}, 'api'))

    def test_cluster_or_migration_mismatch_stops_readonly_check(self):
        instance = [{'State': {'Running': True}, 'NetworkSettings': {'Ports': {'5432/tcp': [{'HostIp': '127.0.0.1', 'HostPort': '55439'}]}}}]
        for actual in [{'database': 'wrong', 'cluster': 'qa-cluster', 'migrations': []}, {'database': 'washflow_qa_guard', 'cluster': 'other', 'migrations': []}]:
            with patch.object(launcher, 'run', side_effect=[json.dumps(instance), json.dumps(actual)]) as run:
                with self.assertRaises(launcher.GuardError):
                    launcher.inspect_database(self.config())
                self.assertEqual('-c default_transaction_read_only=on', run.call_args.kwargs['env']['PGOPTIONS'])
        config = self.config()
        actual = {'database': config['database']['name'], 'cluster': 'qa-cluster', 'migrations': []}
        with patch.object(launcher, 'run', side_effect=[json.dumps(instance), json.dumps(actual)]), self.assertRaises(launcher.GuardError):
            launcher.inspect_database(config)


if __name__ == '__main__':
    unittest.main()
