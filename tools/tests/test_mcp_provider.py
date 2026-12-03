"""The HTTP provider bridge starts a closed desktop provider on demand and leaves it running."""
import copy
import importlib.util
import os
import socket
import sys
import threading
import unittest
from http.server import ThreadingHTTPServer
from pathlib import Path
from unittest import mock

TOOLS_DIR = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS_DIR))
import mcp_provider  # noqa: E402
import mcp_registry  # noqa: E402

spec = importlib.util.spec_from_file_location('test_mcp_registry', Path(__file__).with_name('test_mcp_registry.py'))
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)


def free_port():
    with socket.socket() as s:
        s.bind(('127.0.0.1', 0))
        return s.getsockname()[1]


class OnDemandTests(unittest.TestCase):
    def setUp(self):
        self.port = free_port()
        self.env = {'ARCORE_MCP_URL_SOUND_CORE': f'http://127.0.0.1:{self.port}/mcp', 'ARCORE_MCP_TOKEN_SOUND_CORE': 't0k'}
        self.servers = []

    def tearDown(self):
        for httpd in self.servers:
            httpd.shutdown()
            httpd.server_close()

    def start_fake(self, *_):
        httpd = ThreadingHTTPServer(('127.0.0.1', self.port), fixtures.make_handler(token='t0k'))
        threading.Thread(target=httpd.serve_forever, daemon=True).start()
        self.servers.append(httpd)

    def call(self, start, target=(Path('app.exe'), Path('.'))):
        with mock.patch.dict(os.environ, self.env), \
             mock.patch.object(mcp_provider, 'launch_target', return_value=target), \
             mock.patch.object(mcp_provider, '_running', return_value=False), \
             mock.patch.object(mcp_provider, 'own_settings', return_value={}), \
             mock.patch.object(mcp_provider, '_start', side_effect=start) as started:
            result = mcp_provider.call('sound-core', 'tools/list', {})
        return result, started

    def test_closed_app_is_started_then_called(self):
        result, started = self.call(self.start_fake)
        self.assertEqual(started.call_count, 1)
        self.assertFalse(result['isError'])
        self.assertTrue(self.servers, 'the fake app was not started')

    def test_open_app_is_not_started_again(self):
        self.start_fake()
        result, started = self.call(self.start_fake)
        self.assertEqual(started.call_count, 0)
        self.assertFalse(result['isError'])

    def test_no_launch_block_reports_the_connection_error(self):
        with self.assertRaises(Exception):
            self.call(self.start_fake, target=None)

    def test_app_that_never_answers_times_out_with_a_hint(self):
        sc = copy.deepcopy(next(s for s in fixtures.ECOSYSTEM['mcp']['servers'] if s['id'] == 'sound-core'))
        sc['launch'] = {'executable': 'app.exe', 'ready_seconds': 1}
        registry = copy.deepcopy(fixtures.ECOSYSTEM)
        registry['mcp']['servers'] = [sc]
        with mock.patch.object(mcp_provider, '_registry', return_value=registry):
            with self.assertRaisesRegex(ValueError, 'did not answer within 1 s'):
                self.call(lambda *_: None)


class WhenToStartTests(unittest.TestCase):
    def test_closed_app_counts_as_not_running(self):
        refused = mcp_provider.urllib.error.URLError(ConnectionRefusedError())
        self.assertTrue(mcp_provider._not_running(refused))
        self.assertTrue(mcp_provider._not_running(LookupError('service.json not found: open the app once')))

    def test_turned_off_api_or_bad_token_does_not_start_anything(self):
        self.assertFalse(mcp_provider._not_running(LookupError('Turn on the agent API in ModelForge > Settings.')))
        unauthorized = mcp_provider.urllib.error.HTTPError('http://127.0.0.1/mcp', 401, 'Unauthorized', {}, None)
        self.assertFalse(mcp_provider._not_running(unauthorized))


class LaunchRuleTests(unittest.TestCase):
    def errors(self, launch, transport='streamable-http'):
        eco = copy.deepcopy(fixtures.ECOSYSTEM)
        server = next(s for s in eco['mcp']['servers'] if s['id'] == 'sound-core')
        server['launch'], server['transport'] = launch, transport
        return mcp_registry.check_registry(eco)

    def test_registry_launch_blocks_are_valid(self):
        self.assertEqual(mcp_registry.check_registry(fixtures.ECOSYSTEM), [])

    def test_launch_must_stay_inside_the_component(self):
        self.assertTrue(any('inside the component' in e for e in self.errors({'executable': '../evil.exe'})))
        self.assertTrue(any('inside the component' in e for e in self.errors({'executable': 'C:/Windows/evil.exe'})))

    def test_launch_is_only_for_http_providers(self):
        self.assertTrue(any('desktop HTTP' in e for e in self.errors({'executable': 'a.exe'}, 'stdio')))


class OwnSettingsTests(unittest.TestCase):
    """Choices saved on the GameCore app's App launchers page (launchers.json in the data folder)."""
    def server(self):
        return next(s for s in fixtures.ECOSYSTEM['mcp']['servers'] if s['id'] == 'sound-core')

    def test_turned_off_app_is_not_started(self):
        self.assertIsNone(mcp_provider.launch_target(self.server(), fixtures.ECOSYSTEM, {'enabled': False}))

    def test_chosen_executable_is_used(self):
        exe = Path(sys.executable)
        self.assertEqual(mcp_provider.launch_target(self.server(), fixtures.ECOSYSTEM, {'executable': str(exe)}), (exe, exe.parent))
        self.assertIsNone(mcp_provider.launch_target(self.server(), fixtures.ECOSYSTEM, {'executable': 'C:/no/such.exe'}))

    def test_settings_are_read_from_the_data_folder(self):
        import json, tempfile
        with tempfile.TemporaryDirectory() as d:
            Path(d, 'launchers.json').write_text(json.dumps({'sound-core': {'enabled': False, 'ready_seconds': 9}}))
            with mock.patch.dict(os.environ, {'GAMECORE_DATA_DIR': d}):
                self.assertEqual(mcp_provider.own_settings('sound-core'), {'enabled': False, 'ready_seconds': 9})
                self.assertEqual(mcp_provider.own_settings('model-forge'), {})


if __name__ == '__main__':
    unittest.main()
