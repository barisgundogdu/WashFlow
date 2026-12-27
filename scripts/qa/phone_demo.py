#!/usr/bin/env python3
"""Explicit, temporary physical-iPhone QA bridge. Never binds a public/wildcard address.

The API stays loopback-only. A private-interface proxy permits only the explicitly
selected phone address. PostgreSQL remains loopback-only. Traffic is plaintext on
the selected trusted development LAN; use synthetic QA accounts only.
"""
import argparse
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import importlib.util
import ipaddress
import json
import os
from pathlib import Path
import re
import signal
import subprocess
import sys
import urllib.parse

ROOT = Path(__file__).resolve().parents[2]
spec = importlib.util.spec_from_file_location('phone_cli', ROOT / 'scripts/washflow_cli.py')
cli = importlib.util.module_from_spec(spec)
spec.loader.exec_module(cli)


def private_address(raw):
    ip = ipaddress.ip_address(raw)
    ranges = ['10.0.0.0/8', '172.16.0.0/12', '192.168.0.0/16']
    if ip.version != 4 or not any(ip in ipaddress.ip_network(n) for n in ranges):
        raise cli.launcher.GuardError('Yalnız açıkça seçilmiş RFC1918 yerel IPv4 adresi kabul edilir; wildcard/public/loopback yasaktır.')
    return str(ip)


def selected_device(rows, device):
    matches = [d for d in rows if d.get('id') == device and d.get('isSupported') and d.get('targetPlatform') == 'ios' and d.get('emulator') is False]
    if len(matches) != 1:
        raise cli.launcher.GuardError('Açıkça seçilen desteklenen fiziksel iPhone algılanmadı. Simülatör otomatik seçilmez.')
    return matches[0]


def proxy_server(bind, client, port):
    bind, client = private_address(bind), private_address(client)
    if bind == client or not 1024 <= port <= 65535 or port in {5080, 5432, 55439, 55440}:
        raise cli.launcher.GuardError('Telefon/Mac ayrı adresler ve ayrı bir geliştirme proxy portu gerektirir.')
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass  # Never print authorization headers, URLs or bodies.

        def forward(self):
            if self.client_address[0] != client:
                self.send_error(403)
                return
            path = urllib.parse.urlsplit(self.path)
            if path.scheme or path.netloc or path.fragment or not (path.path == '/health/ready' or re.fullmatch(r'/api/v1(?:/[a-zA-Z0-9_-]+)+/?', path.path)):
                self.send_error(400)
                return
            if self.headers.get('Transfer-Encoding'):
                self.send_error(400)
                return
            try:
                length = int(self.headers.get('Content-Length', '0'))
                if not 0 <= length <= 4 * 1024 * 1024:
                    self.send_error(413)
                    return
                body = self.rfile.read(length)
                headers = {k: v for k, v in self.headers.items() if k.lower() not in {'host', 'connection', 'transfer-encoding', 'upgrade', 'proxy-authorization', 'proxy-connection'}}
                connection = http.client.HTTPConnection('127.0.0.1', 5080, timeout=20)
                connection.request(self.command, self.path, body=body, headers=headers)
                response = connection.getresponse()
                data = response.read()
                self.send_response(response.status)
                for key, value in response.getheaders():
                    if key.lower() not in {'connection', 'transfer-encoding', 'content-length', 'server', 'date'}:
                        self.send_header(key, value)
                self.send_header('Content-Length', str(len(data)))
                self.end_headers()
                self.wfile.write(data)
                connection.close()
            except (OSError, ValueError, http.client.HTTPException):
                self.send_error(502, 'QA API unavailable')
        do_GET = do_POST = do_PUT = do_DELETE = do_PATCH = forward
    server = ThreadingHTTPServer((bind, port), Handler)
    server.daemon_threads = True
    return server


def verify_api(path, config):
    cli.launcher.inspect_database(config)
    state = cli.launcher.private_json(path.parent / 'launcher-state.json')
    if (state.get('configPath') != str(path) or state.get('source') != cli.launcher.fingerprint(path)
            or not cli.launcher.owned(state, 'api') or cli.launcher.listeners() != {state.get('apiPid')} or not cli.launcher.ready()):
        raise cli.launcher.GuardError('Bu checkout/config için sahipliği doğrulanmış sağlıklı API gerekli. Önce washflow start --api-only çalıştırın.')


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--config', default=os.environ.get('WASHFLOW_QA_CONFIG'))
    parser.add_argument('--device', required=True)
    parser.add_argument('--bind', required=True, help='Mac’in aynı güvenilir Wi-Fi/LAN üzerindeki RFC1918 IPv4 adresi')
    parser.add_argument('--client', required=True, help='Yalnız bu iPhone IPv4 adresine izin verilir')
    parser.add_argument('--port', type=int, default=5081)
    parser.add_argument('--bundle-id', required=True, help='Yalnız fiziksel debug kopyası için benzersiz uygulama kimliği; simülatör kimliği değiştirilmez')
    parser.add_argument('--team', required=True, help='Xcode Personal Team kimliği; repository ayarlarına yazılmaz')
    args = parser.parse_args()
    try:
        bind, client = private_address(args.bind), private_address(args.client)
        if not re.fullmatch(r'[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+){2,}', args.bundle_id) or args.bundle_id == 'com.example.washflow' or not re.fullmatch(r'[A-Z0-9]{10}', args.team):
            raise cli.launcher.GuardError('Geçerli benzersiz debug bundle ID ve 10 karakterli takım kimliği gerekli.')
        env = cli.environment()
        cli.check_tools(env)
        path = cli.config_path(args.config)
        config = cli.launcher.private_json(path)
        verify_api(path, config)
        rows = json.loads(subprocess.run(['flutter', 'devices', '--machine'], cwd=ROOT / 'mobile', env=env, check=True, capture_output=True, text=True).stdout)
        selected_device(rows, args.device)
        server = proxy_server(bind, client, args.port)
        import threading
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        print('Geçici QA köprüsü açık; yalnız seçilen telefon kabul edilir. Ctrl-C telefon çalıştırıcısını ve köprüyü kapatır; API/DB korunur.', flush=True)
        # Interactive foreground ownership; no detached untracked proxy remains.
        try:
            cli.execute(['flutter', 'build', 'ios', '--debug', '--no-pub', '--no-codesign',
                         '--dart-define=API_BASE_URL=http://' + bind + ':' + str(args.port),
                         '--dart-define=WASHFLOW_QA_SESSION_SCOPE=' + config['sessionScope']], ROOT / 'mobile', env)
            derived = ROOT / 'mobile/build/phone-demo'
            cli.execute(['xcodebuild', '-workspace', 'Runner.xcworkspace', '-scheme', 'Runner', '-configuration', 'Debug',
                         '-destination', 'id=' + args.device, '-derivedDataPath', str(derived),
                         'PRODUCT_BUNDLE_IDENTIFIER=' + args.bundle_id, 'DEVELOPMENT_TEAM=' + args.team,
                         'CODE_SIGN_STYLE=Automatic', '-allowProvisioningUpdates', '-allowProvisioningDeviceRegistration', 'build'], ROOT / 'mobile/ios', env)
            app = derived / 'Build/Products/Debug-iphoneos/Runner.app'
            import plistlib
            if plistlib.loads((app / 'Info.plist').read_bytes())['CFBundleIdentifier'] != args.bundle_id:
                raise cli.launcher.GuardError('Fiziksel uygulama kimliği eşleşmedi; kurulum yapılmadı.')
            # A Flutter debug build needs a debugger on a real iPhone. Let Flutter
            # install and start the verified app through the Xcode/CoreDevice tools.
            return subprocess.call(['flutter', 'run', '--debug', '--no-pub', '-d', args.device,
                                    '--use-application-binary', str(app)], cwd=ROOT / 'mobile', env=env)
        finally:
            server.shutdown()
            server.server_close()
    except KeyboardInterrupt:
        return 130
    except (cli.launcher.GuardError, OSError, ValueError, KeyError, subprocess.SubprocessError):
        error = sys.exc_info()[1]
        print(str(error) if isinstance(error, cli.launcher.GuardError) else 'Telefon demosu başlatılamadı; imzalama, Developer Mode ve yerel ağı kontrol edin. Sırlar yazdırılmadı.', file=sys.stderr)
        return 2


if __name__ == '__main__':
    sys.exit(main())
