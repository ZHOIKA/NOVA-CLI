import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import updater


class UpdateSafetyTest(unittest.TestCase):
    def test_dirty_checkout_is_preserved(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            remote = root / 'remote.git'
            local = root / 'local'
            writer = root / 'writer'

            def git(cwd, *args):
                return subprocess.run(['git', *args], cwd=cwd, check=True,
                                      capture_output=True, text=True).stdout

            git(root, 'init', '--bare', str(remote))
            git(root, 'clone', str(remote), str(writer))
            git(writer, 'config', 'user.email', 'test@example.invalid')
            git(writer, 'config', 'user.name', 'Test')
            git(writer, 'checkout', '-b', 'main')
            (writer / 'setup.py').write_text('value = 1\n')
            git(writer, 'add', '.')
            git(writer, 'commit', '-m', 'initial')
            git(writer, 'push', '-u', 'origin', 'main')
            git(remote, 'symbolic-ref', 'HEAD', 'refs/heads/main')
            git(root, 'clone', str(remote), str(local))
            (local / 'setup.py').write_text('value = 2\n')
            (writer / 'setup.py').write_text('value = 3\n')
            git(writer, 'commit', '-am', 'update')
            git(writer, 'push')
            with patch.object(updater, 'BASE', local), patch.object(
                updater, '_security_gate', return_value=(True, 'ok')
            ):
                ok, msg = updater.update()
                self.assertFalse(ok)
                self.assertIn('alterações locais', msg)
                self.assertEqual((local / 'setup.py').read_text(), 'value = 2\n')
                self.assertEqual(git(local, 'stash', 'list'), '')
                git(local, 'restore', 'setup.py')
                ok, msg = updater.update()
                self.assertTrue(ok, msg)
                self.assertEqual((local / 'setup.py').read_text(), 'value = 3\n')
