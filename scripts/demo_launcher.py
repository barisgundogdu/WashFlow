#!/usr/bin/env python3
"""Safe local QA launcher. No migration, seed, reset, credential output or demo-DB fallback."""
import argparse
import base64
import fcntl
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import signal
import stat
import subprocess
import sys
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
DEVICE = 'B46C9E93-8E89-47E1-AA7F-DA92D7C7987C'
URL = 'http://127.0.0.1:5080'


class GuardError(Exception):
    pass


def run(args, **kwargs):
    return subprocess.run(args, check=True, capture_output=True, text=True, **kwargs).stdout.strip()


def private_json(path):
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_uid != os.getuid() or info.st_mode & 0o077:
        raise GuardError('Yapılandırma normal dosya, mevcut kullanıcıya ait ve izinleri 0600 olmalıdır.')
    parent = path.parent.stat()
    if parent.st_uid != os.getuid() or parent.st_mode & 0o077:
        raise GuardError('Runtime klasörü yalnız mevcut kullanıcıya açık olmalıdır (0700).')
    if path.resolve().is_relative_to(ROOT.resolve()):
        raise GuardError('Gizli yapılandırma repository dışında saklanmalıdır.')
    return json.loads(path.read_text())


def validate(config):
    db = config['database']
    if db['name'] == 'washflow_phase9e_db' or not re.fullmatch(r'washflow_qa_[a-zA-Z0-9_]+', db['name']):
        raise GuardError('Yalnız açıkça izole washflow_qa_* hedefi kabul edilir; orijinal demo yasaktır.')
    if db['host'] != '127.0.0.1' or db['port'] != 55439 or db['container'] != 'washflow-final-sprint-tests':
        raise GuardError('İzole PostgreSQL host/port/container kimliği eşleşmiyor.')
    if len(base64.b64decode(config['jwtSigningKey'], validate=True)) < 32:
        raise GuardError('JWT anahtarı güvenli uzunlukta olmalıdır.')
    if not re.fullmatch(r'launcher_[a-f0-9]{16}', config['sessionScope']):
        raise GuardError('Ayrı QA session scope gerekli.')
    if config.get('device') != DEVICE:
        raise GuardError('Beklenen mevcut iPhone 18 Pro kimliği gerekli.')
    return db


def inspect_database(config):
    db = validate(config)
    instance = json.loads(run(['docker', 'inspect', db['container']]))[0]
    if not instance['State']['Running']:
        raise GuardError('QA PostgreSQL çalışmıyor. Mevcut veritabanlarını launcher başlatmaz veya yeniden oluşturmaz.')
    bindings = instance['NetworkSettings']['Ports'].get('5432/tcp') or []
    if not any(x['HostIp'] == '127.0.0.1' and x['HostPort'] == str(db['port']) for x in bindings):
        raise GuardError('Docker PostgreSQL loopback port eşlemesi yanlış.')
    sql = '''SELECT json_build_object('database',current_database(),'cluster',(SELECT system_identifier::text FROM pg_control_system()),'migrations',(SELECT json_agg("MigrationId" ORDER BY "MigrationId") FROM "__EFMigrationsHistory"))'''
    env = dict(os.environ, PGPASSWORD=config['postgresPassword'], PGOPTIONS='-c default_transaction_read_only=on')
    value = json.loads(run(['docker', 'exec', '-e', 'PGPASSWORD', '-e', 'PGOPTIONS', db['container'], 'psql', '-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-U', config['postgresUser'], '-d', db['name'], '-c', sql], env=env))
    migrations = sorted(f.stem for f in (ROOT / 'backend/src/WashFlow.Infrastructure/Persistence/Migrations').glob('*.cs') if re.fullmatch(r'\d{14}_.+', f.stem) and not f.stem.endswith('.Designer'))
    if value['database'] != db['name'] or value['cluster'] != db['cluster']:
        raise GuardError('Veritabanı/cluster kimliği doğrulanamadı; işlem durdu.')
    if value['migrations'] != config['migrations'] or value['migrations'] != migrations or len(migrations) != 11:
        raise GuardError('Migration geçmişi test edilen schema 11 ile aynı değil. Otomatik migration yapılmaz.')
    return value


def process_birth(pid):
    try:
        return run(['ps', '-p', str(pid), '-o', 'lstart='])
    except subprocess.CalledProcessError:
        return ''


def listeners():
    result = subprocess.run(['lsof', '-nP', '-t', '-iTCP:5080', '-sTCP:LISTEN'], capture_output=True, text=True)
    return {int(x) for x in result.stdout.split()}


def owned(record, kind):
    pid = record.get(kind + 'Pid')
    if not (pid and record.get(kind + 'Birth') and process_birth(pid) == record[kind + 'Birth']):
        return False
    try:
        command = run(['ps', '-p', str(pid), '-o', 'args='])
    except subprocess.CalledProcessError:
        return False
    if kind == 'api':
        return str(ROOT / 'backend/src/WashFlow.Api/bin/Debug/net10.0/WashFlow.Api.dll') in command
    if kind == 'flutter':
        return 'flutter_tools' in command and '--dart-define=API_BASE_URL=' + URL in command
    return kind == 'runner' and DEVICE in command and '/Runner.app/Runner' in command


def fingerprint(config_path):
    digest = hashlib.sha256(config_path.read_bytes())
    for folder, extensions in [(ROOT / 'backend/src', {'.cs', '.csproj'}), (ROOT / 'mobile/lib', {'.dart'})]:
        for path in sorted(folder.rglob('*')):
            if path.is_file() and path.suffix in extensions and not {'bin', 'obj'}.intersection(path.parts):
                digest.update(str(path.relative_to(ROOT)).encode())
                digest.update(path.read_bytes())
    return digest.hexdigest()


def ready():
    try:
        with urllib.request.urlopen(URL + '/health/ready', timeout=2) as response:
            return response.status == 200 and json.loads(response.read()).get('status') == 'healthy'
    except Exception:
        return False


def write_state(path, state):
    path.write_text(json.dumps(state, indent=2) + '\n')
    path.chmod(0o600)


def start_api(config, state, state_path, source):
    busy = listeners()
    if busy:
        if not owned(state, 'api') or busy != {state['apiPid']} or state.get('source') != source:
            raise GuardError('5080 başka veya farklı sürümlü bir süreçte. Hiçbir süreç durdurulmadı.')
        if not ready():
            raise GuardError('Yönetilen API sağlıklı değil; özel logu inceleyin. Otomatik reset/restart yok.')
        print('Mevcut doğrulanmış QA API yeniden kullanılıyor.', flush=True)
        return
    if owned(state, 'api'):
        raise GuardError('Yönetilen API henüz dinlemiyor; yeni kopya başlatılmadı.')
    log_path = state_path.parent / ('api-' + time.strftime('%Y%m%dT%H%M%S') + '-' + secrets.token_hex(3) + '.log')
    with log_path.open('x') as log:
        built = subprocess.run(['dotnet', 'build', str(ROOT / 'backend/src/WashFlow.Api/WashFlow.Api.csproj'), '--no-restore', '-m:1', '-nr:false'], cwd=ROOT, stdout=log, stderr=subprocess.STDOUT)
        if built.returncode:
            raise GuardError('Backend derlenemedi; özel API logu korundu.')
        quote = lambda x: '"' + str(x).replace('"', '""') + '"'
        db = config['database']
        connection = ';'.join(f'{key}={quote(value)}' for key, value in {'Host': db['host'], 'Port': db['port'], 'Database': db['name'], 'Username': config['postgresUser'], 'Password': config['postgresPassword']}.items())
        env = dict(os.environ, ConnectionStrings__WashFlow=connection, ASPNETCORE_ENVIRONMENT='Development', ASPNETCORE_URLS=URL,
            Jwt__SigningKey=config['jwtSigningKey'], Jwt__Issuer=config['sessionScope'], Jwt__Audience=config['sessionScope'],
            Email__Provider='Memory', Logging__LogLevel__Default='Warning')
        process = subprocess.Popen(['dotnet', str(ROOT / 'backend/src/WashFlow.Api/bin/Debug/net10.0/WashFlow.Api.dll')], cwd=ROOT / 'backend/src/WashFlow.Api', env=env, stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        state.update(apiPid=process.pid, apiBirth=process_birth(process.pid), source=source, apiLog=str(log_path))
        write_state(state_path, state)
    for _ in range(40):
        if listeners() == {state['apiPid']} and ready():
            print('QA API hazır: ' + URL, flush=True)
            return
        if process.poll() is not None:
            break
        time.sleep(.5)
    raise GuardError('Başlatılan QA API hazır olmadı. Özel log korundu; farklı süreçlere dokunulmadı.')


def runner_pid():
    try:
        container = run(['xcrun', 'simctl', 'get_app_container', DEVICE, 'com.example.washflow', 'app'])
    except subprocess.CalledProcessError:
        return None
    for line in run(['ps', '-axo', 'pid,args=']).splitlines():
        parts = line.strip().split(None, 1)
        if len(parts) == 2 and parts[1].startswith(container + '/Runner'):
            return int(parts[0])
    return None


def start_flutter(config, state, state_path):
    if owned(state, 'flutter'):
        if not owned(state, 'runner') or runner_pid() != state.get('runnerPid'):
            raise GuardError('Yönetilen Flutter ile simülatör uygulaması eşleşmiyor; yeni kopya açılmadı.')
        print('Mevcut yönetilen Flutter oturumu yeniden kullanılıyor.', flush=True)
        return
    if runner_pid():
        raise GuardError('iPhone üzerinde yönetilmeyen WashFlow açık. Kapatılmadı; API için --api-only kullanın.')
    devices = json.loads(run(['xcrun', 'simctl', 'list', 'devices', 'available', '--json']))
    matches = [d for group in devices['devices'].values() for d in group if d['udid'] == DEVICE and d['name'] == 'iPhone 18 Pro']
    if len(matches) != 1:
        raise GuardError('Mevcut iPhone 18 Pro bulunamadı. Yeni cihaz oluşturulmaz veya silinmez.')
    if matches[0]['state'] != 'Booted':
        run(['xcrun', 'simctl', 'boot', DEVICE])
    run(['xcrun', 'simctl', 'bootstatus', DEVICE, '-b'], timeout=120)
    log_path = state_path.parent / ('flutter-' + time.strftime('%Y%m%dT%H%M%S') + '-' + secrets.token_hex(3) + '.log')
    with log_path.open('x') as log:
        process = subprocess.Popen(['flutter', 'run', '--no-pub', '-d', DEVICE, '--dart-define=API_BASE_URL=' + URL,
            '--dart-define=WASHFLOW_QA_SESSION_SCOPE=' + config['sessionScope']], cwd=ROOT / 'mobile', stdout=log, stderr=subprocess.STDOUT, start_new_session=True)
        state.update(flutterPid=process.pid, flutterBirth=process_birth(process.pid), flutterLog=str(log_path))
        write_state(state_path, state)
    for _ in range(240):
        if process.poll() is not None:
            raise GuardError('Flutter başlatılamadı; özel logu inceleyin.')
        pid = runner_pid()
        if 'Syncing files to device' in log_path.read_text(errors='replace') and pid:
            state.update(runnerPid=pid, runnerBirth=process_birth(pid))
            write_state(state_path, state)
            print('iPhone 18 Pro üzerinde izole QA uygulaması açık.', flush=True)
            return
        time.sleep(.5)
    raise GuardError('Flutter açılışı tamamlanmadı; tekrar kopya başlatmayın, status/log kontrol edin.')


def initialize(args):
    manifest = json.loads(args.manifest.read_text())
    if not manifest['clone'].startswith('washflow_qa_') or manifest['clonePort'] != 55439:
        raise GuardError('İzole restore manifesti gerekli.')
    if args.runtime.resolve().is_relative_to(ROOT.resolve()):
        raise GuardError('Runtime repository dışında olmalıdır.')
    args.runtime.mkdir(mode=0o700, parents=True, exist_ok=False)
    info = json.loads(run(['docker', 'inspect', manifest['cloneContainer']]))[0]
    values = dict(x.split('=', 1) for x in info['Config']['Env'] if '=' in x)
    config = {'database': {'name': manifest['clone'], 'host': '127.0.0.1', 'port': manifest['clonePort'], 'container': manifest['cloneContainer'], 'cluster': ''},
        'postgresUser': values['POSTGRES_USER'], 'postgresPassword': values['POSTGRES_PASSWORD'],
        'jwtSigningKey': base64.b64encode(secrets.token_bytes(48)).decode(), 'sessionScope': 'launcher_' + secrets.token_hex(8),
        'device': DEVICE, 'migrations': manifest['migrations']}
    validate(config)
    # Trusted local container supplies only its identity; every later connection uses read-only SQL.
    config['database']['cluster'] = run(['docker', 'exec', manifest['cloneContainer'], 'sh', '-c', 'exec psql -X -qAt -U "$POSTGRES_USER" -d "$1" -c "SELECT system_identifier::text FROM pg_control_system()"', 'sh', manifest['clone']])
    inspect_database(config)
    path = args.runtime / 'qa-runtime.json'
    with path.open('x') as target:
        json.dump(config, target, indent=2)
    print('Özel QA yapılandırması oluşturuldu: ' + str(path))


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init-qa', help='Yeni özel QA config; var olan dosyaların üzerine yazmaz')
    init.add_argument('--manifest', required=True, type=Path)
    init.add_argument('--runtime', required=True, type=Path)
    for name in ['check', 'start', 'status', 'stop']:
        item = sub.add_parser(name)
        item.add_argument('--config', required=True, type=Path)
        if name == 'start':
            item.add_argument('--api-only', action='store_true')
    args = parser.parse_args()
    try:
        if args.command == 'init-qa':
            return initialize(args)
        config = private_json(args.config)
        validate(config)
        state_path = args.config.parent / 'launcher-state.json'
        lock_path = args.config.parent / 'launcher.lock'
        if lock_path.is_symlink():
            raise GuardError('Launcher kilit dosyası symlink olamaz.')
        with lock_path.open('a') as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            state = private_json(state_path) if state_path.exists() or state_path.is_symlink() else {}
            if args.command == 'stop':
                if owned(state, 'runner') and runner_pid() == state['runnerPid']:
                    run(['xcrun', 'simctl', 'terminate', DEVICE, 'com.example.washflow'])
                for kind in ['flutter', 'api']:
                    if owned(state, kind):
                        os.kill(state[kind + 'Pid'], signal.SIGTERM)
                        state[kind + 'Stopped'] = True
                write_state(state_path, state)
                print('Yalnız bu launcher tarafından başlatılan QA süreçlerine durdurma gönderildi.')
                return
            identity = inspect_database(config)
            if args.command == 'check':
                print(json.dumps({'database': identity['database'], 'migrationCount': len(identity['migrations']), 'port': 5080, 'writesOrMigrations': False}))
            elif args.command == 'status':
                print(json.dumps({'apiOwned': owned(state, 'api'), 'apiReady': owned(state, 'api') and listeners() == {state['apiPid']} and ready(), 'flutterOwned': owned(state, 'flutter'), 'database': identity['database']}))
            else:
                source = fingerprint(args.config)
                start_api(config, state, state_path, source)
                if not args.api_only:
                    start_flutter(config, state, state_path)
    except (GuardError, OSError, ValueError, KeyError, subprocess.SubprocessError, BlockingIOError):
        # Deliberately no raw exception: config/connection/provider errors may contain secrets.
        error = sys.exc_info()[1]
        print(str(error) if isinstance(error, GuardError) else 'Yerel QA ortamı doğrulanamadı; işlem durdu. Sırlar yazdırılmadı.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
