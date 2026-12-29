#!/usr/bin/env python3
"""Regression: the launched Frida process must not inherit Termux linker paths."""
import os
import subprocess
import tempfile
import time
import unittest
from pathlib import Path
from unittest.mock import patch

import frida_backend
from frida_backend import server_start_command
from frida_setup import SERVER as DOWNLOADED_SERVER

LINKER_VARS = ('LD_LIBRARY_PATH', 'LD_PRELOAD', 'LD_AUDIT', 'LD_CONFIG_FILE')


class ServerEnvironmentTest(unittest.TestCase):
    def test_server_discovery_prefers_downloaded_binary(self):
        self.assertEqual(frida_backend.FRIDA_SERVER_CANDIDATES[0], DOWNLOADED_SERVER)
        with patch.object(Path, 'is_file', autospec=True,
                          side_effect=lambda path: path == DOWNLOADED_SERVER):
            self.assertEqual(frida_backend._which_server(), DOWNLOADED_SERVER)

    def test_child_process_has_clean_linker_environment(self):
        shell = '/system/bin/sh' if Path('/system/bin/sh').is_file() else '/bin/sh'
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / 'environment'
            server = Path(directory) / 'fake-frida-server'
            # A stand-in executable records its actual environment after env -u.
            system_env = '/system/bin/env' if shell == '/system/bin/sh' else '/usr/bin/env'
            server.write_text(f'#!{shell}\n{system_env} > "{output}"\n')
            server.chmod(0o755)
            poisoned = os.environ.copy()
            poisoned['LD_LIBRARY_PATH'] = '/data/data/com.termux/files/usr/lib'
            for name in LINKER_VARS[1:]:
                poisoned[name] = ''
            poisoned['NOVA_ENV_PROBE'] = 'present'
            result = subprocess.run([shell, '-c', server_start_command(server)],
                                    env=poisoned, capture_output=True, text=True,
                                    timeout=10)
            self.assertEqual(result.returncode, 0, result.stderr)
            for _ in range(50):
                if output.exists() and 'NOVA_ENV_PROBE=present' in output.read_text():
                    break
                time.sleep(0.1)
            self.assertTrue(output.exists(), 'fake server did not start')
            child_env = dict(line.split('=', 1) for line in output.read_text().splitlines()
                             if '=' in line)
            for name in LINKER_VARS:
                self.assertNotIn(name, child_env)
            self.assertEqual(child_env['NOVA_ENV_PROBE'], 'present')


if __name__ == '__main__':
    unittest.main()
