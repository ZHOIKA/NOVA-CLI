#!/usr/bin/env python3
"""Regression tests for Frida server installation while a server is running."""
import hashlib
import io
import lzma
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import frida_setup


class ServerInstallerTest(unittest.TestCase):
    def test_matching_installed_server_is_not_overwritten(self):
        with tempfile.TemporaryDirectory() as directory:
            server = Path(directory) / 'frida-server'
            server.write_bytes(b'existing server')
            with (patch.object(frida_setup, 'SERVER', server),
                  patch.object(frida_setup, 'local_version', return_value='17.32.3'),
                  patch.object(frida_setup, 'android_arch', return_value='arm64'),
                  patch.object(frida_setup, 'installed_server_version', return_value='17.32.3'),
                  patch.object(frida_setup, 'fetch_json', side_effect=AssertionError('unexpected download'))):
                ok, message = frida_setup.download_server()
            self.assertTrue(ok, message)
            self.assertEqual(server.read_bytes(), b'existing server')

    def test_replacement_is_staged_and_atomic(self):
        with tempfile.TemporaryDirectory() as directory:
            runtime = Path(directory)
            server = runtime / 'frida-server'
            server.write_bytes(b'old version')
            new_binary = b'new version'
            compressed = lzma.compress(new_binary)
            asset = {'name': 'frida-server-17.32.3-android-arm64.xz',
                     'browser_download_url': 'https://example.invalid/server.xz',
                     'digest': 'sha256:' + hashlib.sha256(compressed).hexdigest()}
            release = {'tag_name': '17.32.3', 'assets': [asset]}
            real_replace = os.replace
            with (patch.object(frida_setup, 'RUNTIME', runtime),
                  patch.object(frida_setup, 'SERVER', server),
                  patch.object(frida_setup, 'local_version', return_value='17.32.3'),
                  patch.object(frida_setup, 'android_arch', return_value='arm64'),
                  patch.object(frida_setup, 'installed_server_version', return_value=None),
                  patch.object(frida_setup, 'fetch_json', return_value=[release]),
                  patch.object(frida_setup.urllib.request, 'urlopen',
                               return_value=io.BytesIO(compressed)),
                  patch.object(frida_setup.os, 'replace', wraps=real_replace) as replace):
                ok, message = frida_setup.download_server()
            self.assertTrue(ok, message)
            replace.assert_called_once()
            self.assertEqual(server.read_bytes(), new_binary)
            self.assertEqual(server.stat().st_mode & 0o777, 0o755)
            self.assertEqual(list(runtime.glob('frida-*')), [server])


if __name__ == '__main__':
    unittest.main()
