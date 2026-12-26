#!/usr/bin/env python3
"""Opt-in iOS rehearsal on the existing, identity-pinned persistent QA only.

Reopen never repeats booking/payment/expense writes. A new full flow requires an
explicit flag, fresh private state and separate synthetic fixtures. No container,
database, account or Keychain reset, automatic migration or fallback is provided.
"""
import argparse
from datetime import datetime
import importlib.util
import json
import os
from pathlib import Path
import re
import secrets
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('supervisor_launcher', ROOT / 'scripts/demo_launcher.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def validate_request(phase, create_new, config, state, output):
    if phase not in {'flow', 'reopen', 'prepare-session', 'screenshots'} or create_new != (phase == 'flow'):
        raise launcher.GuardError('Yeni akış yalnız açık --create-new-fixtures ile; reopen bu bayrağı kabul etmez.')
    if config.is_symlink() or state.is_symlink() or output.is_symlink():
        raise launcher.GuardError('Private yollar symlink olamaz.')
    private = config.resolve().parent
    for path in (state.resolve(), output.resolve()):
        if not path.is_relative_to(private) or path == private or path.is_relative_to(ROOT):
            raise launcher.GuardError('State ve çıktı mevcut private runtime altında, repository dışında olmalıdır.')
    if output.exists() or state.resolve().is_relative_to(output.resolve()) or output.resolve().is_relative_to(state.resolve()):
        raise launcher.GuardError('Yeni, state dosyasından ayrı bir private çıktı klasörü seçin; eski kanıtın üzerine yazılmaz.')
    if (phase == 'flow' and state.exists()) or (phase in {'reopen', 'prepare-session', 'screenshots'} and not state.is_file()):
        raise launcher.GuardError('Flow yeni state, reopen mevcut state gerektirir; oturum üzerine yazılmaz.')


def command(config, scope, phase):
    if phase not in {'flow', 'reopen', 'prepare-session', 'screenshots'} or not re.fullmatch(r'p0_\d{8}_[a-f0-9]{16}', scope):
        raise launcher.GuardError('Geçerli ayrı prova scope ve phase gereklidir.')
    return ['flutter', 'test', 'integration_test/supervisor_rehearsal_live_test.dart',
            '--no-pub', '--no-uninstall', '-d', config['device'],
            '--dart-define=API_BASE_URL=' + launcher.URL,
            '--dart-define=FINAL_SPRINT_API_URL=' + launcher.URL,
            '--dart-define=SUPERVISOR_SAFE_RUN=true',
            '--dart-define=WASHFLOW_QA_SESSION_SCOPE=' + scope,
            '--dart-define=P0_EXISTING_SCOPE=' + config['sessionScope'],
            '--dart-define=P0_PHASE=' + phase, '--reporter', 'expanded']


def verify_api(config_path, config):
    db = launcher.validate(config)
    if db['port'] != 55440:
        raise launcher.GuardError('Supervisor provası yalnız doğrulanmış kalıcı QA55440 hedefini kabul eder.')
    launcher.inspect_database(config)
    state = launcher.private_json(config_path.parent / 'launcher-state.json')
    if (state.get('configPath') != str(config_path.resolve()) or
            state.get('source') != launcher.fingerprint(config_path) or
            not launcher.owned(state, 'api') or
            launcher.listeners() != {state.get('apiPid')} or not launcher.ready()):
        raise launcher.GuardError('Bu checkout/config ile sahipliği doğrulanmış sağlıklı QA API gerekli.')
    if launcher.owned(state, 'flutter') or launcher.runner_pid():
        raise launcher.GuardError('Normal QA uygulamasını launcher ile kapatıp API-only başlatın; otomatik kapatılmadı.')


def runtime_environment(dotnet_root):
    binary = dotnet_root.resolve() / 'dotnet'
    env = dict(os.environ, DOTNET_ROOT=str(dotnet_root.resolve()),
               PATH=str(dotnet_root.resolve()) + os.pathsep + os.environ.get('PATH', ''))
    version = launcher.run([str(binary), '--version'], cwd=ROOT / 'backend', env=env)
    runtimes = launcher.run([str(binary), '--list-runtimes'], env=env)
    if version != '10.0.405' or any(
            not re.search(r'^' + re.escape(name) + r' 10\.0\.16 \[', runtimes, re.MULTILINE)
            for name in ('Microsoft.NETCore.App', 'Microsoft.AspNetCore.App')):
        raise launcher.GuardError('İncelenmiş SDK10.0.405 ve .NET/ASP.NET10.0.16 toolchain gerekli.')
    return env


def app_data(config):
    return Path(launcher.run(['xcrun', 'simctl', 'get_app_container', config['device'],
                              'com.example.washflow', 'data']))


def run(args):
    validate_request(args.phase, args.create_new_fixtures, args.config, args.state, args.output)
    config = launcher.private_json(args.config)
    verify_api(args.config, config)
    env = runtime_environment(args.dotnet_root)
    if args.phase == 'flow':
        scope = 'p0_' + datetime.now().strftime('%Y%m%d') + '_' + secrets.token_hex(8)
    else:
        scope = launcher.private_json(args.state)['scope']
        # Stop before launching if the existing synthetic fixture has gone away.
        fixture = app_data(config) / 'tmp/washflow-p0-rehearsal.json'
        if not fixture.is_file():
            raise launcher.GuardError('Mevcut app-private fixture bulunamadı; yeni veri veya oturum otomatik oluşturulmaz.')
    cmd = command(config, scope, args.phase)
    args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    if args.phase == 'flow':
        # Parent must already be a private0700 directory, just like config/state.
        parent = args.state.parent.stat()
        if parent.st_uid != os.getuid() or parent.st_mode & 0o077:
            raise launcher.GuardError('State üst klasörü mevcut kullanıcıya özel0700 olmalıdır.')
        with args.state.open('x') as target:
            json.dump({'scope': scope}, target)
        args.state.chmod(0o600)
    metadata = {'phase': args.phase, 'noUninstallFlag': True, 'databaseIdentityVerified': True,
                'postgresHostPort': 55440, 'sourceCommit': launcher.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT),
                'processBoundary': 'previous Runner absent; a new Flutter test process launches',
                'newFixtureWritesExplicitlyRequested': args.create_new_fixtures}
    (args.output / 'preflight.json').write_text(json.dumps(metadata, indent=2))
    log_path = args.output / 'native.log'
    captures = set()
    background = False
    with log_path.open('x') as log:
        process = subprocess.Popen(cmd, cwd=ROOT / 'mobile', env=env, stdout=log, stderr=subprocess.STDOUT)
        while process.poll() is None:
            text = log_path.read_text(errors='replace')
            if 'LIVE_BACKGROUND:' in text and not background:
                background = True
                launcher.run(['xcrun', 'simctl', 'launch', config['device'], 'com.apple.mobilesafari', 'about:blank'])
                time.sleep(2)
                launcher.run(['xcrun', 'simctl', 'launch', config['device'], 'com.example.washflow'])
            for name in re.findall(r'LIVE_CAPTURE: ([a-z0-9-]+)', text):
                if name not in captures:
                    captures.add(name)
                    launcher.run(['xcrun', 'simctl', 'io', config['device'], 'screenshot', str(args.output / (name + '.png'))])
            time.sleep(.3)
    installed = False
    try:
        data = app_data(config)
        installed = True
        fixture = data / 'tmp/washflow-p0-rehearsal.json'
        if process.returncode == 0 and args.phase == 'flow' and fixture.is_file():
            with (args.output / 'presentation-accounts.json').open('xb') as target:
                target.write(fixture.read_bytes())
    except subprocess.SubprocessError:
        pass
    result = {**metadata, 'nativeExitCode': process.returncode, 'appStillInstalled': installed,
              'screenshots': sorted(captures), 'realBackgroundAndReturn': background,
              'privateOutputOnly': True}
    (args.output / 'result.json').write_text(json.dumps(result, indent=2))
    print(json.dumps({'phase': args.phase, 'nativeExitCode': process.returncode,
                      'appStillInstalled': installed, 'privateEvidenceWritten': True}))
    return process.returncode if process.returncode else (0 if installed else 2)


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', type=Path, required=True)
    parser.add_argument('--dotnet-root', type=Path, required=True)
    parser.add_argument('--state', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--phase', choices=['reopen', 'flow', 'prepare-session', 'screenshots'], default='reopen')
    parser.add_argument('--create-new-fixtures', action='store_true')
    try:
        return run(parser.parse_args())
    except (launcher.GuardError, OSError, ValueError, KeyError, subprocess.SubprocessError):
        error = sys.exc_info()[1]
        print(str(error) if isinstance(error, launcher.GuardError)
              else 'Prova durdu; private logu inceleyin. Sırlar yazdırılmadı.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
