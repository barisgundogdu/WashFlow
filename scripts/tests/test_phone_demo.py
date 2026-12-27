import importlib.util
from pathlib import Path
import plistlib
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('phone_demo', Path(__file__).resolve().parents[1] / 'qa/phone_demo.py')
phone = importlib.util.module_from_spec(spec)
spec.loader.exec_module(phone)


class PhoneSafetyTests(unittest.TestCase):
    def test_only_explicit_private_ipv4_interfaces_are_accepted(self):
        for ip in ['0.0.0.0', '127.0.0.1', '8.8.8.8', '::', '169.254.1.1', 'localhost']:
            with self.subTest(ip=ip), self.assertRaises((ValueError, phone.cli.launcher.GuardError)):
                phone.private_address(ip)
        self.assertEqual('192.168.1.3', phone.private_address('192.168.1.3'))

    def test_no_implicit_simulator_or_unsupported_phone_selection(self):
        rows = [{'id': 'sim', 'emulator': True, 'targetPlatform': 'ios', 'isSupported': True}]
        with self.assertRaises(phone.cli.launcher.GuardError): phone.selected_device(rows, 'sim')
        with self.assertRaises(phone.cli.launcher.GuardError): phone.selected_device(rows, 'unknown')
        rows.append({'id': 'phone', 'emulator': False, 'targetPlatform': 'ios', 'isSupported': True})
        self.assertEqual('phone', phone.selected_device(rows, 'phone')['id'])

    def test_invalid_port_or_same_phone_address_never_opens_listener(self):
        with patch.object(phone, 'ThreadingHTTPServer') as server:
            for port, client in [(5080, '192.168.1.4'), (5432, '192.168.1.4'), (5081, '192.168.1.3')]:
                with self.assertRaises(phone.cli.launcher.GuardError): phone.proxy_server('192.168.1.3', client, port)
            server.assert_not_called()

    def test_debug_only_local_network_configuration(self):
        root = Path(__file__).resolve().parents[2]
        release = plistlib.loads((root / 'mobile/ios/Runner/Info.plist').read_bytes())
        debug = plistlib.loads((root / 'mobile/ios/Runner/Info-Debug.plist').read_bytes())
        self.assertNotIn('NSAppTransportSecurity', release)
        self.assertNotIn('NSLocalNetworkUsageDescription', release)
        self.assertTrue(debug['NSAppTransportSecurity']['NSAllowsLocalNetworking'])
        self.assertNotIn('NSAllowsArbitraryLoads', debug['NSAppTransportSecurity'])
        self.assertIn('NSLocalNetworkUsageDescription', debug)
        project = (root / 'mobile/ios/Runner.xcodeproj/project.pbxproj').read_text()
        self.assertEqual(1, project.count('INFOPLIST_FILE = "Runner/Info-Debug.plist";'))
