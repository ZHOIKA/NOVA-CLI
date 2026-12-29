#!/usr/bin/env python3
"""The menu must stay readable on narrow Android terminals."""
import contextlib
import io
import os
import unittest
from unittest.mock import patch

import launcher
import ui


class TerminalLayoutTest(unittest.TestCase):
    def test_menu_fits_phone_width_without_hiding_options(self):
        for columns in (32, 38, 58):
            with self.subTest(columns=columns), patch.dict(
                os.environ, {'COLUMNS': str(columns), 'NO_COLOR': '1'}
            ), patch.object(launcher, 'detect_pid', return_value=(3701, [])), patch.object(
                launcher, 'backend', return_value='ROOT'
            ), patch.object(ui, 'clear'):
                output = io.StringIO()
                with contextlib.redirect_stdout(output):
                    launcher.screen()
                lines = output.getvalue().splitlines()
                self.assertTrue(lines)
                self.assertTrue(all(len(line) <= columns for line in lines),
                                f'line wider than {columns}: {max(map(len, lines))}')
                for key in ('A', 'B', 'G', 'D', *(str(i) for i in range(12))):
                    self.assertIn(f' {key:>2} ', output.getvalue())
                self.assertIn('com.CrystalDev.', output.getvalue())


if __name__ == '__main__':
    unittest.main()
