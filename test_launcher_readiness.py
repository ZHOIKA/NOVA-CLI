#!/usr/bin/env python3
"""Readiness checks before the menu reports a script as started."""
import unittest
from unittest.mock import patch

import launcher


class LauncherReadinessTest(unittest.TestCase):
    @patch('builtins.input', return_value='')
    @patch('launcher.subprocess.Popen')
    @patch('launcher.frida_ready', return_value=(False, 'servidor não respondeu'))
    @patch('launcher.detect_pid', return_value=(123, []))
    def test_unavailable_frida_does_not_start_script(self, _pid, _ready, popen, _input):
        launcher.run_script('1')
        popen.assert_not_called()

    @patch('frida_backend.client_check', return_value=(True, 'API OK'))
    def test_ready_uses_api(self, check):
        self.assertEqual(launcher.frida_ready(), (True, 'API OK'))
        check.assert_called_once_with()


if __name__ == '__main__':
    unittest.main()
