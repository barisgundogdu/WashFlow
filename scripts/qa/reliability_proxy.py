#!/usr/bin/env python3
"""Loopback-only fault injection for the explicitly isolated QA API, never a demo proxy."""
import argparse
import http.client
import json
import socket
import threading
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', required=True)
    args = parser.parse_args()
    manifest = json.loads(Path(args.manifest).read_text())
    if not (manifest['clone'].startswith('washflow_qa_') and manifest['clonePort'] == 55439):
        raise SystemExit('Refusing non-isolated QA manifest')
    state = {'mode': 'normal', 'path': '', 'method': 'POST', 'hits': 0, 'forwarded': 0}
    lock = threading.Lock()

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass  # No headers, credentials, query strings or bodies are logged.

        def respond(self, status, body):
            data = json.dumps(body).encode()
            self.send_response(status)
            self.send_header('Content-Type', 'application/json')
            self.send_header('Content-Length', str(len(data)))
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            self.handle_request()

        def do_POST(self):
            self.handle_request()

        def do_PUT(self):
            self.handle_request()

        def handle_request(self):
            if self.path == '/__qa/control':
                with lock:
                    if self.command == 'POST':
                        payload = json.loads(self.rfile.read(int(self.headers.get('Content-Length', '0'))))
                        if payload.get('mode') not in ('normal', 'unavailable', 'drop_before', 'drop_after'):
                            return self.respond(400, {'error': 'Invalid mode'})
                        path = payload.get('path', '')
                        if path and not path.startswith('/api/v1/'):
                            return self.respond(400, {'error': 'Only API paths permitted'})
                        state.update(mode=payload['mode'], path=path, method=payload.get('method', 'POST'), hits=0, forwarded=0)
                    return self.respond(200, dict(state))
            data = self.rfile.read(int(self.headers.get('Content-Length', '0')))
            with lock:
                mode = state['mode'] if (not state['path'] or self.path == state['path']) and self.command == state['method'] else 'normal'
                if mode != 'normal':
                    state['hits'] += 1
                    if mode in ('drop_before', 'drop_after'):
                        state['mode'] = 'normal'  # One-shot; never automatically replay.
            if mode == 'unavailable':
                return self.respond(503, {'code': 'unavailable', 'title': 'Hizmet şu anda kullanılamıyor.'})
            if mode == 'drop_before':
                self.connection.shutdown(socket.SHUT_RDWR)
                return self.connection.close()
            upstream = http.client.HTTPConnection('127.0.0.1', 5199, timeout=30)
            try:
                headers = {k: v for k, v in self.headers.items() if k.lower() not in ('host', 'connection', 'content-length')}
                upstream.request(self.command, self.path, body=data, headers=headers)
                response = upstream.getresponse()
                result = response.read()
                if mode == 'drop_after':
                    with lock:
                        state['forwarded'] += 1
                    self.connection.shutdown(socket.SHUT_RDWR)
                    return self.connection.close()
                self.send_response(response.status)
                for key, value in response.getheaders():
                    if key.lower() not in ('connection', 'transfer-encoding', 'content-length'):
                        self.send_header(key, value)
                self.send_header('Content-Length', str(len(result)))
                self.end_headers()
                self.wfile.write(result)
            except (OSError, http.client.HTTPException):
                self.respond(503, {'code': 'unavailable'})
            finally:
                upstream.close()

    print('Isolated QA fault proxy: 127.0.0.1:5200 -> 127.0.0.1:5199', flush=True)
    ThreadingHTTPServer(('127.0.0.1', 5200), Handler).serve_forever()


if __name__ == '__main__':
    main()
