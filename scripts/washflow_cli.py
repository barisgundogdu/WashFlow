#!/usr/bin/env python3
"""Short commands around the existing identity-pinned QA launcher.

No credentials are accepted on the command line, no database is created/migrated,
and a stopped database is started only with the explicit --start-qa option.
"""
import argparse
import importlib.util
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location('washflow_launcher', ROOT / 'scripts/demo_launcher.py')
launcher = importlib.util.module_from_spec(spec)
spec.loader.exec_module(launcher)


def environment():
    env = dict(os.environ)
    selected = env.get('WASHFLOW_DOTNET_ROOT')
    if selected:
        binary = Path(selected).expanduser().resolve() / 'dotnet'
        if not binary.is_file():
            raise launcher.GuardError('WASHFLOW_DOTNET_ROOT içinde dotnet bulunamadı.')
        env.update(DOTNET_ROOT=str(binary.parent), PATH=str(binary.parent) + os.pathsep + env.get('PATH', ''))
    return env


def execute(command, cwd=ROOT, env=None):
    subprocess.run(command, cwd=cwd, env=env, check=True)


def check_tools(env):
    required = ['python3', 'flutter', 'dart', 'dotnet', 'docker', 'xcrun']
    missing = [x for x in required if shutil.which(x, path=env.get('PATH')) is None]
    if missing:
        raise launcher.GuardError('Eksik araçlar: ' + ', '.join(missing))
    version = subprocess.run(['dotnet', '--version'], cwd=ROOT / 'backend', env=env, capture_output=True, text=True, check=True).stdout.strip()
    runtimes = subprocess.run(['dotnet', '--list-runtimes'], env=env, capture_output=True, text=True, check=True).stdout
    if version != '10.0.405' or not all(name + ' 10.0.16 [' in runtimes for name in ['Microsoft.NETCore.App', 'Microsoft.AspNetCore.App']):
        raise launcher.GuardError('SDK 10.0.405 ve .NET/ASP.NET 10.0.16 gerekli. İncelenmiş kurulumu WASHFLOW_DOTNET_ROOT ile seçin; otomatik güncelleme yapılmadı.')
    print('Araçlar bulundu; incelenmiş .NET SDK/runtime doğrulandı.')


def config_path(value):
    if not value:
        raise launcher.GuardError('Mevcut özel QA config yolunu WASHFLOW_QA_CONFIG veya --config ile seçin. Otomatik hedef seçilmez.')
    selected = Path(value).expanduser()
    if selected.is_symlink():
        raise launcher.GuardError('QA yapılandırması symlink olamaz.')
    return selected.absolute()


def cold_identity(config):
    """Verify the *stored* identity before an explicitly requested container start."""
    db = launcher.validate(config)
    instance = json.loads(launcher.run(['docker', 'inspect', db['container']]))[0]
    ports = instance['HostConfig']['PortBindings'].get('5432/tcp') or []
    mounts = [m for m in instance['Mounts'] if m['Destination'] == db['dataDirectory']]
    shadows = [m for m in instance['Mounts'] if m['Destination'].startswith(db['dataDirectory'] + '/')]
    volume = json.loads(launcher.run(['docker', 'volume', 'inspect', db['volume']]))[0]
    if (instance['Id'] != db['containerId'] or not ports or
            any(p['HostIp'] != '127.0.0.1' or p['HostPort'] != str(db['port']) for p in ports) or
            len(mounts) != 1 or shadows or mounts[0]['Type'] != 'volume' or
            mounts[0].get('Name') != db['volume'] or not mounts[0].get('RW') or
            volume['Name'] != db['volume'] or volume['Driver'] != 'local' or
            volume['Mountpoint'] != mounts[0]['Source'] or
            any(db['dataDirectory'].startswith(p.rstrip('/') + '/') or p == db['dataDirectory']
                for p in (instance['HostConfig'].get('Tmpfs') or {}))):
        raise launcher.GuardError('Kapalı QA container kimliği/volume/loopback eşleşmiyor; başlatılmadı.')
    return instance['State']['Running']


def start_qa(config):
    if not cold_identity(config):
        launcher.run(['docker', 'start', config['database']['container']])
        print('Yalnız kimliği doğrulanmış mevcut QA container başlatıldı.')
    for _ in range(30):
        try:
            launcher.inspect_database(config)
            return
        except launcher.GuardError:
            time.sleep(1)
    raise launcher.GuardError('QA henüz hazır değil; mevcut kaynaklar korundu. check ile tekrar doğrulayın.')


def launcher_command(name, path, env, api_only=False):
    args = [sys.executable, str(ROOT / 'scripts/demo_launcher.py'), name, '--config', str(path)]
    if api_only:
        args.append('--api-only')
    execute(args, env=env)


def build(env):
    execute(['dotnet', 'restore', 'WashFlow.sln', '-p:NuGetAudit=true', '-p:NuGetAuditMode=all'], ROOT / 'backend', env)
    execute(['dotnet', 'build', 'WashFlow.sln', '--no-restore', '--configuration', 'Release'], ROOT / 'backend', env)
    execute(['flutter', 'pub', 'get', '--enforce-lockfile'], ROOT / 'mobile', env)
    execute(['flutter', 'build', 'ios', '--simulator', '--debug', '--no-pub'], ROOT / 'mobile', env)


def connection(config):
    db = config['database']
    quote = lambda x: '"' + str(x).replace('"', '""') + '"'
    return ';'.join(f'{k}={quote(v)}' for k, v in {
        'Host': db['host'], 'Port': db['port'], 'Database': db['name'],
        'Username': config['postgresUser'], 'Password': config['postgresPassword']}.items())


def tests(config, env):
    launcher.inspect_database(config)
    test_env = dict(env, WASHFLOW_TEST_POSTGRES=connection(config),
                    WASHFLOW_TEST_PSQL_CONTAINER=config['database']['container'])
    execute([sys.executable, '-m', 'unittest', 'discover', '-s', 'scripts/tests', '-v'], env=env)
    execute(['dotnet', 'test', 'WashFlow.sln', '--configuration', 'Release', '--logger', 'trx'], ROOT / 'backend', test_env)
    execute(['flutter', 'analyze', '--no-pub'], ROOT / 'mobile', env)
    execute(['flutter', 'test', '--no-pub', '--reporter', 'expanded'], ROOT / 'mobile', env)


def main(argv=None):
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for name in ['check', 'build', 'start', 'status', 'test', 'stop', 'devices']:
        item = sub.add_parser(name)
        item.add_argument('--config', default=os.environ.get('WASHFLOW_QA_CONFIG'))
        if name == 'start':
            item.add_argument('--api-only', action='store_true')
            item.add_argument('--start-qa', action='store_true', help='Önce mevcut container kimliğini doğrula; yalnız eşleşen kapalı QA container başlatılır. Docker Desktop önceden açık olmalı.')
    sub.add_parser('phone', help='Fiziksel debug kopyası ve geçici özel ağ köprüsü; ./washflow phone --help')
    args = parser.parse_args(argv)
    try:
        env = environment()
        if args.command == 'devices':
            execute(['flutter', 'devices'], ROOT / 'mobile', env)
            return 0
        if args.command in ['build', 'check', 'start', 'test']:
            check_tools(env)
        if args.command == 'build':
            build(env)
            return 0
        if args.command == 'check' and not args.config:
            print('QA config seçilmedi; yalnız araç kontrolü yapıldı. Veritabanı veya cihaz doğrulaması yapılmadı.')
            return 0
        path = config_path(args.config)
        config = launcher.private_json(path)
        launcher.validate(config)
        if args.command == 'test':
            tests(config, env)
        else:
            if args.command == 'start':
                if args.start_qa:
                    start_qa(config)
                launcher.inspect_database(config)
                execute(['dotnet', 'restore', 'WashFlow.sln', '-p:NuGetAudit=true'], ROOT / 'backend', env)
                execute(['flutter', 'pub', 'get', '--enforce-lockfile'], ROOT / 'mobile', env)
            launcher_command(args.command, path, env, getattr(args, 'api_only', False))
        return 0
    except (launcher.GuardError, OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError):
        error = sys.exc_info()[1]
        print(str(error) if isinstance(error, launcher.GuardError)
              else 'Komut tamamlanamadı; mevcut yapılandırma/veriler korunur. Yukarıdaki araç sonucunu kontrol edin.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
