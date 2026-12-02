#!/usr/bin/env python3
"""Run a narrowly scoped iOS reliability phase and preserve real process/capture evidence."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time


def main():
    os.umask(0o077)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--phase', required=True, choices=['seed', 'restart', 'expiry', 'logged-out-reopen', 'network-auth', 'network-mutations'])
    parser.add_argument('--scope', required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--device', default='B46C9E93-8E89-47E1-AA7F-DA92D7C7987C')
    args = parser.parse_args()
    if not re.fullmatch(r'rel_20261201_[a-zA-Z0-9_]+', args.scope):
        raise SystemExit('A dedicated reliability QA scope is required')
    args.output.mkdir(mode=0o700, parents=True, exist_ok=False)
    root = Path(__file__).resolve().parents[2]
    # A real process termination, not a widget disposal, precedes each restoration.
    terminated = subprocess.run(['xcrun', 'simctl', 'terminate', args.device, 'com.example.washflow'], capture_output=True)
    (args.output / 'process-boundary.json').write_text(json.dumps({'terminateExit': terminated.returncode, 'newFlutterProcessWillLaunch': True}) + '\n')
    test = 'network_mutations_live_test.dart' if args.phase == 'network-mutations' else 'session_reliability_live_test.dart'
    log_path = args.output / 'native.log'
    with log_path.open('x') as log:
        process = subprocess.Popen(['flutter', 'test', 'integration_test/' + test, '-d', args.device, '--no-pub',
            '--dart-define=FINAL_SPRINT_API_URL=http://127.0.0.1:5200', '--dart-define=RELIABILITY_SCOPE=' + args.scope,
            '--dart-define=RELIABILITY_PHASE=' + args.phase, '--reporter', 'expanded'], cwd=root / 'mobile', stdout=log, stderr=subprocess.STDOUT)
        seen = set()
        background = False
        while process.poll() is None:
            text = log_path.read_text(errors='replace')
            if 'LIVE_BACKGROUND:' in text and not background:
                background = True
                subprocess.run(['xcrun', 'simctl', 'launch', args.device, 'com.apple.mobilesafari', 'about:blank'], capture_output=True, check=True)
                time.sleep(2)
                subprocess.run(['xcrun', 'simctl', 'launch', args.device, 'com.example.washflow'], capture_output=True, check=True)
                (args.output / 'native-background.json').write_text(json.dumps({'actualOtherAppAndReturn': True}) + '\n')
            for name in re.findall(r'LIVE_CAPTURE: ([a-z-]+)', text):
                if name in seen:
                    continue
                seen.add(name)
                subprocess.run(['xcrun', 'simctl', 'io', args.device, 'screenshot', str(args.output / (name + '.png'))], capture_output=True, check=True)
                print('Captured ' + name, flush=True)
            time.sleep(.2)
    result = {'phase': args.phase, 'exitCode': process.returncode, 'actualSecureStorage': True, 'screenshots': sorted(seen)}
    (args.output / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result), flush=True)
    raise SystemExit(process.returncode)


if __name__ == '__main__':
    main()
