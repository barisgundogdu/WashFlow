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
    if config.get('schemaVersion') != 2:
        raise GuardError('QA yapılandırması v2 olmalıdır. Doğrulanmış manifest ve mevcut özel secrets kaynağıyla init-qa kullanın.')
    db = config['database']
    if not re.fullmatch(r'washflow_qa_[a-zA-Z0-9_]+', db['name']):
        raise GuardError('Yalnız açıkça izole washflow_qa_* hedefi kabul edilir; orijinal demo yasaktır.')
    if db['host'] != '127.0.0.1' or type(db['port']) is not int or not 1024 <= db['port'] <= 65535 or db['port'] in {5432, 55439, 5080}:
        raise GuardError('QA PostgreSQL loopback ve ayrı port gerektirir; 5432 ve eski 55439 yasaktır.')
    if not re.fullmatch(r'washflow-[a-z0-9-]+', db['container']) or db['container'] in {'washflow-postgres', 'washflow-final-sprint-tests'}:
        raise GuardError('Açıkça seçilmiş kalıcı QA container kimliği gereklidir.')
    if not re.fullmatch(r'[0-9a-f]{64}', db['containerId']) or not re.fullmatch(r'[1-9][0-9]{0,19}', db['cluster']):
        raise GuardError('Doğrulanmış container ID ve PostgreSQL cluster kimliği gereklidir.')
    if not re.fullmatch(r'washflow-[a-z0-9-]+', db['volume']) or db['volume'] == 'washflow-postgres-data':
        raise GuardError('Ayrı, doğrulanmış kalıcı QA volume adı gereklidir.')
    if db['dataDirectory'] != '/var/lib/postgresql/data':
        raise GuardError('Doğrulanmış PostgreSQL veri dizini eşleşmiyor.')
    if len(base64.b64decode(config['jwtSigningKey'], validate=True)) < 32:
        raise GuardError('JWT anahtarı güvenli uzunlukta olmalıdır.')
    if not config['postgresUser'] or not config['postgresPassword']:
        raise GuardError('Mevcut özel QA bağlantı kimlik bilgileri gereklidir.')
    if not re.fullmatch(r'launcher_[a-f0-9]{16}', config['sessionScope']):
        raise GuardError('Ayrı QA session scope gerekli.')
    if config.get('device') != DEVICE:
        raise GuardError('Beklenen mevcut iPhone 18 Pro kimliği gerekli.')
    return db


def inspect_database(config):
    db = validate(config)
    try:
        instance = json.loads(run(['docker', 'inspect', db['container']]))[0]
    except FileNotFoundError:
        raise GuardError('Docker komutu bulunamadı. Docker Desktop kurulumunu kontrol edin.') from None
    except subprocess.CalledProcessError:
        raise GuardError('QA container bulunamadı veya Docker erişilemiyor. Hiçbir kaynak otomatik oluşturulmaz.') from None
    if instance['Id'] != db['containerId']:
        raise GuardError('QA container ID değişmiş; işlem durdu. Aynı ad kimlik kanıtı değildir.')
    if not instance['State']['Running']:
        raise GuardError('QA PostgreSQL çalışmıyor. Container/DB otomatik başlatılmaz veya yeniden oluşturulmaz.')
    bindings = instance['NetworkSettings']['Ports'].get('5432/tcp') or []
    if not bindings or any(x['HostIp'] != '127.0.0.1' or x['HostPort'] != str(db['port']) for x in bindings):
        raise GuardError('Docker PostgreSQL özel loopback port eşlemesi yanlış.')
    mounts = [m for m in instance['Mounts'] if m['Destination'] == db['dataDirectory']]
    shadows = [m for m in instance['Mounts'] if m['Destination'].startswith(db['dataDirectory'] + '/')]
    if len(mounts) != 1 or shadows or mounts[0]['Type'] != 'volume' or mounts[0].get('Name') != db['volume'] or not mounts[0].get('RW'):
        raise GuardError('Doğrulanmış kalıcı PostgreSQL volume eşleşmiyor; tmpfs/bind kabul edilmez.')
    if any(db['dataDirectory'].startswith(path.rstrip('/') + '/') or path == db['dataDirectory'] for path in (instance.get('HostConfig', {}).get('Tmpfs') or {})):
        raise GuardError('PostgreSQL verisi tmpfs üzerinde olamaz.')
    try:
        volume = json.loads(run(['docker', 'volume', 'inspect', db['volume']]))[0]
    except subprocess.CalledProcessError:
        raise GuardError('Doğrulanmış QA volume bulunamadı. Yeni volume oluşturulmadı.') from None
    if volume['Name'] != db['volume'] or volume['Driver'] != 'local' or volume['Mountpoint'] != mounts[0]['Source']:
        raise GuardError('Kalıcı QA volume kaynağı doğrulanamadı; işlem durdu.')
    sql = '''SELECT json_build_object('database',current_database(),'port',inet_server_port(),'readOnly',current_setting('transaction_read_only'),'dataDirectory',current_setting('data_directory'),'cluster',(SELECT system_identifier::text FROM pg_control_system()),'migrations',(SELECT json_agg("MigrationId" ORDER BY "MigrationId") FROM "__EFMigrationsHistory"))'''
    env = dict(os.environ, PGPASSWORD=config['postgresPassword'], PGOPTIONS='-c default_transaction_read_only=on')
    try:
        value = json.loads(run(['docker', 'exec', '-e', 'PGPASSWORD', '-e', 'PGOPTIONS', db['container'], 'psql', '-X', '-qAt', '-v', 'ON_ERROR_STOP=1', '-h', '127.0.0.1', '-p', '5432', '-U', config['postgresUser'], '-d', db['name'], '-c', sql], env=env))
    except subprocess.CalledProcessError as error:
        detail = error.stderr or ''
        if 'database' in detail and 'does not exist' in detail:
            raise GuardError('Seçilen QA veritabanı bulunamadı. Restore/migration otomatik yapılmaz.') from None
        raise GuardError('QA veritabanı bağlantısı veya migration geçmişi doğrulanamadı; özel ayarları kontrol edin.') from None
    migrations = sorted(f.stem for f in (ROOT / 'backend/src/WashFlow.Infrastructure/Persistence/Migrations').glob('*.cs') if re.fullmatch(r'\d{14}_.+', f.stem) and not f.stem.endswith('.Designer'))
    if value['database'] != db['name'] or value['cluster'] != db['cluster'] or value['port'] != 5432 or value['readOnly'] != 'on' or value['dataDirectory'] != db['dataDirectory']:
        raise GuardError('Veritabanı/cluster/veri dizini kimliği doğrulanamadı; işlem durdu.')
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
        return ('flutter_tools' in command and '--dart-define=API_BASE_URL=' + URL in command and DEVICE in command
            and bool(record.get('sessionScope')) and '--dart-define=WASHFLOW_QA_SESSION_SCOPE=' + record['sessionScope'] in command)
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
    pending = path.with_name(path.name + '.' + secrets.token_hex(6) + '.tmp')
    with pending.open('x') as target:
        json.dump(state, target, indent=2)
        target.write('\n')
        target.flush()
        os.fsync(target.fileno())
    pending.chmod(0o600)
    os.replace(pending, path)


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
        env = dict(os.environ, ConnectionStrings__WashFlow=connection, ASPNETCORE_ENVIRONMENT='Development', DOTNET_ENVIRONMENT='Development', ASPNETCORE_URLS=URL,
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
    stop_process(state, 'api')
    state['apiStartFailed'] = True
    write_state(state_path, state)
    raise GuardError('Başlatılan QA API hazır olmadı; yalnız sahipli API kapatıldı. Özel log korundu.')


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
        state.update(flutterPid=process.pid, flutterBirth=process_birth(process.pid), flutterLog=str(log_path), sessionScope=config['sessionScope'])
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
    manifest = private_json(args.manifest)
    previous = private_json(args.secrets)
    # Expected identities come from the reviewed restore manifest, never from
    # automatic discovery/enrollment of whichever server happens to be running.
    db = {key: manifest[key] for key in ['host', 'port', 'container', 'containerId', 'cluster']}
    db.update(name=manifest['database'], volume=manifest['volume'], dataDirectory='/var/lib/postgresql/data')
    if any(previous['database'].get(key) != db[key] for key in ['name', 'host', 'port', 'container', 'cluster']):
        raise GuardError('Özel secrets kaynağı doğrulanmış QA manifest hedefiyle eşleşmiyor.')
    config = {key: previous[key] for key in ['postgresUser', 'postgresPassword', 'jwtSigningKey', 'sessionScope', 'device', 'migrations']}
    config.update(schemaVersion=2, database=db)
    validate(config)
    if args.runtime.resolve().is_relative_to(ROOT.resolve()):
        raise GuardError('Runtime repository dışında olmalıdır.')
    inspect_database(config)
    args.runtime.mkdir(mode=0o700, parents=True, exist_ok=False)
    path = args.runtime / 'qa-runtime.json'
    with path.open('x') as target:
        json.dump(config, target, indent=2)
    path.chmod(0o600)
    print('Doğrulanmış özel QA yapılandırması oluşturuldu; anahtar ve Keychain scope korundu: ' + str(path))


def stop_process(state, kind):
    if not owned(state, kind):
        return
    pid = state[kind + 'Pid']
    os.kill(pid, signal.SIGTERM)
    for _ in range(50):
        if not owned(state, kind):
            state[kind + 'Stopped'] = True
            return
        time.sleep(.1)
    raise GuardError('QA süreci kapanmadı; zorla kapatılmadı. Sahiplik ve özel logu kontrol edin.')


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    init = sub.add_parser('init-qa', help='Yeni özel QA config; var olan dosyaların üzerine yazmaz')
    init.add_argument('--manifest', required=True, type=Path)
    init.add_argument('--secrets', required=True, type=Path, help='Mevcut özel QA secrets kaynağı; değerler yazdırılmaz')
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
            if state and state.get('configPath') != str(args.config.resolve()):
                raise GuardError('Süreç durumu başka bir private yapılandırmaya ait; süreçlere dokunulmadı.')
            state['configPath'] = str(args.config.resolve())
            if args.command == 'stop':
                if owned(state, 'runner') and runner_pid() == state['runnerPid']:
                    run(['xcrun', 'simctl', 'terminate', DEVICE, 'com.example.washflow'])
                for kind in ['flutter', 'api']:
                    if owned(state, kind):
                        stop_process(state, kind)
                write_state(state_path, state)
                print('Yalnız sahipliği doğrulanmış QA süreçleri durduruldu; PostgreSQL ve Keychain korundu.')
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
    except (GuardError, OSError, ValueError, KeyError, TypeError, IndexError, subprocess.SubprocessError, BlockingIOError):
        # Deliberately no raw exception: config/connection/provider errors may contain secrets.
        error = sys.exc_info()[1]
        print(str(error) if isinstance(error, GuardError) else 'Yerel QA ortamı doğrulanamadı; işlem durdu. Sırlar yazdırılmadı.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
