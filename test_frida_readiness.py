#!/usr/bin/env python3
"""Regression tests for launcher readiness and bundled Frida diagnostics."""
import unittest
from unittest.mock import patch

import launcher
import nova


class FridaReadinessTests(unittest.TestCase):
    @patch('frida_backend.client_check', return_value=(True, 'cliente OK'))
    @patch('frida_backend.ensure_server', return_value=(True, 'servidor OK'))
    def test_launcher_prepares_server_first(self, ensure, client):
        self.assertEqual(launcher.frida_ready(), (True, 'cliente OK'))
        ensure.assert_called_once_with()
        client.assert_called_once_with()

    @patch('frida_backend.client_check')
    @patch('frida_backend.ensure_server', return_value=(False, 'servidor indisponível'))
    def test_launcher_does_not_check_client_when_server_fails(self, ensure, client):
        self.assertEqual(launcher.frida_ready(), (False, 'servidor indisponível'))
        client.assert_not_called()

    @patch('frida_backend.server_running', return_value=True)
    @patch('frida_backend._which_server', return_value=None)
    def test_doctor_accepts_running_server_without_binary(self, found, running):
        ok, message = nova.frida_server_test()
        self.assertTrue(ok)
        self.assertIn('27042', message)

    @patch('frida_backend.server_running', return_value=False)
    @patch('frida_backend._which_server', return_value=None)
    def test_doctor_reports_missing_server(self, found, running):
        ok, message = nova.frida_server_test()
        self.assertFalse(ok)
        self.assertIn('não encontrado', message)


if __name__ == '__main__':
    unittest.main()
