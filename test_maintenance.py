import unittest
from types import SimpleNamespace
from unittest.mock import patch
import updater
import nova_cli
import frida_backend


def result(code=0, out='', err=''):
    return SimpleNamespace(returncode=code, stdout=out, stderr=err)


class MaintenanceTests(unittest.TestCase):
    def test_status_failure_is_not_clean(self):
        with patch.object(updater, 'run', return_value=result(1, err='permission denied')):
            self.assertIsNone(updater._meaningful_status())

    def test_offline_does_not_stash(self):
        with patch.object(updater, '_security_gate', return_value=(True, 'ok')), \
             patch.object(updater, 'is_git_repo', return_value=True), \
             patch.object(updater, 'run', return_value=result(1)), \
             patch.object(updater, '_stash_local') as stash:
            self.assertTrue(updater.update()[0])
            stash.assert_not_called()

    def test_restore_conflict_is_reported(self):
        with patch.object(updater, '_security_gate', return_value=(True, 'ok')), \
             patch.object(updater, 'is_git_repo', return_value=True), \
             patch.object(updater, 'run', side_effect=[result(), result(), result(out='1'), result()]), \
             patch.object(updater, '_stash_local', return_value=(True, True, 'saved')), \
             patch.object(updater, '_restore_local', return_value=(False, 'stash preservado')):
            ok, message = updater.update()
            self.assertFalse(ok)
            self.assertIn('stash preservado', message)

    def test_missing_debug_module_is_reported(self):
        with patch.object(nova_cli.sys, 'argv', ['nova', 'debug-app']), \
             patch.object(nova_cli, 'BASE', __import__('pathlib').Path('/nonexistent-nova-test')):
            self.assertEqual(nova_cli.main(), 1)

    def test_server_status_requires_listener(self):
        with patch.object(frida_backend.socket, 'create_connection', side_effect=OSError):
            self.assertFalse(frida_backend.server_running())
