import io
import struct
import tempfile
import types
import unittest
from pathlib import Path
from unittest.mock import patch

import doctor
import frida_backend as fb


class ProbeTests(unittest.TestCase):
    def test_unreachable(self):
        with patch.object(fb.socket, 'create_connection', side_effect=ConnectionRefusedError('refused')):
            result = fb.api_probe()
        self.assertFalse(result['transport'][0])
        self.assertFalse(result['api'][0])
        self.assertFalse(result['processes'][0])

    def test_active_port_broken_api_art_error(self):
        device = types.SimpleNamespace(query_system_parameters=lambda: {'access': 'full'},
                                       enumerate_processes=lambda: self.fail_art())
        fake = types.SimpleNamespace(get_device_manager=lambda: types.SimpleNamespace(
            add_remote_device=lambda _: device))
        with patch.object(fb.socket, 'create_connection') as connect, patch.dict('sys.modules', {'frida': fake}):
            connect.return_value.__enter__.return_value = None
            result = fb.api_probe()
        self.assertTrue(result['transport'][0])
        self.assertTrue(result['api'][0])
        self.assertFalse(result['processes'][0])
        self.assertIn('libz.so', result['processes'][1])

    @staticmethod
    def fail_art():
        raise RuntimeError('unable to load libart.so: cannot find libz.so')

    def test_process_is_not_port_and_ignores_grep(self):
        ps = types.SimpleNamespace(returncode=0, stdout='USER PID PPID NAME\nroot 26855 1 /data/local/tmp/frida-server\nroot 23 1 grep frida-server\n')
        with patch.object(fb.subprocess, 'run', return_value=ps):
            self.assertEqual(fb.server_processes(), [26855])
        android = types.SimpleNamespace(returncode=0, stdout='PID TTY TIME CMD\n26855 ? 00:02:36 /data/local/tmp/frida-server\n')
        with patch.object(fb.subprocess, 'run', return_value=android):
            self.assertEqual(fb.server_processes(), [26855])

    def test_arch_arm32_arm64(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'binary'
            for elf_class, machine, expected in [(1, 40, 'arm'), (2, 183, 'arm64')]:
                data = bytearray(20)
                data[:4] = b'\x7fELF'
                data[4:6] = bytes([elf_class, 1])
                data[18:20] = struct.pack('<H', machine)
                path.write_bytes(data)
                self.assertEqual(fb.elf_arch(path), expected)
        with patch.object(fb.platform, 'machine', return_value='armv7l'):
            self.assertEqual(fb.android_arch(), 'arm')
        with patch.object(fb.platform, 'machine', return_value='aarch64'):
            self.assertEqual(fb.android_arch(), 'arm64')

    def test_doctor_missing_root_and_version_mismatch(self):
        with patch.object(doctor, 'root_available', return_value=False), \
             patch.object(doctor, 'property_value', return_value='15'), \
             patch.object(fb, 'server_path', return_value=Path('/tmp/frida-server')), \
             patch.object(fb, 'elf_arch', return_value='arm64'), \
             patch.object(fb, 'android_arch', return_value='arm64'), \
             patch.object(fb, 'server_processes', return_value=[26855]), \
             patch.object(fb, 'server_version', return_value=('16.0.0', '16.0.0')), \
             patch.object(fb, 'api_probe', return_value={'transport': (True, 'ok'), 'api': (True, 'ok'), 'processes': (True, '1')}), \
             patch.object(doctor, 'dependencies', return_value={}), \
             patch.dict('sys.modules', {'frida': types.SimpleNamespace(__version__='17.32.3')}):
            report = doctor.collect()
        self.assertFalse(report['checks']['ROOT']['ok'])
        self.assertFalse(report['checks']['VERSÕES']['ok'])

    def test_inherited_termux_loader_path_is_reported(self):
        environment = b'HOME=/data/data/com.termux/files/home\0LD_LIBRARY_PATH=/data/data/com.termux/files/usr/lib\0TOKEN=private\0'
        with patch.object(Path, 'read_bytes', return_value=environment):
            result = doctor.server_loader_environment(26855)
        self.assertFalse(result['ok'])
        self.assertIn('LD_LIBRARY_PATH=', result['detail'])
        self.assertNotIn('TOKEN', result['detail'])

    def test_script_immediate_exit_is_not_success(self):
        import launcher
        proc = types.SimpleNamespace(poll=lambda: 1)
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(launcher, 'LOG_DIR', Path(directory)), \
             patch.object(launcher, 'detect_pid', return_value=(123, [])), \
             patch.object(fb, 'api_probe', return_value={'api': (True, 'ok'), 'processes': (True, '1')}), \
             patch.object(launcher.subprocess, 'Popen', return_value=proc), \
             patch.object(launcher.time, 'sleep'), patch('builtins.input', return_value=''), \
             patch('sys.stdout', new_callable=io.StringIO) as output:
            launcher.run_script('1')
        self.assertIn('terminou imediatamente', output.getvalue())
        self.assertNotIn('SCRIPT: CARREGADO', output.getvalue())

    def test_hook_initialization_is_not_claimed(self):
        import launcher
        proc = types.SimpleNamespace(poll=lambda: None, pid=456)
        with tempfile.TemporaryDirectory() as directory, \
             patch.object(launcher, 'LOG_DIR', Path(directory)), \
             patch.object(launcher, 'detect_pid', return_value=(123, [])), \
             patch.object(fb, 'api_probe', return_value={'api': (True, 'ok'), 'processes': (True, '1')}), \
             patch.object(launcher.subprocess, 'Popen', return_value=proc), \
             patch.object(launcher.time, 'sleep'), patch('builtins.input', return_value=''), \
             patch('sys.stdout', new_callable=io.StringIO) as output:
            launcher.run_script('1')
        self.assertIn('inicialização não confirmados', output.getvalue())

    def test_broken_api_stops_script_dispatch(self):
        import launcher
        with patch.object(launcher, 'detect_pid', return_value=(123, [])), \
             patch.object(fb, 'api_probe', return_value={'api': (False, 'ART indisponível'),
                                                        'processes': (False, 'não testados')}), \
             patch.object(launcher.subprocess, 'Popen') as spawn, \
             patch('builtins.input', return_value=''), \
             patch('sys.stdout', new_callable=io.StringIO) as output:
            launcher.run_script('1')
        spawn.assert_not_called()
        self.assertIn('ART indisponível', output.getvalue())


if __name__ == '__main__':
    unittest.main()
