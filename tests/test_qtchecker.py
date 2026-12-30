"""Exercise checks with simple objects and an offscreen Qt dialog."""

import os
import unittest
from types import SimpleNamespace

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5 import QtCore, QtWidgets  # noqa: E402
from qtchecker.qtChecker import (  # noqa: E402
    AttrChange, AttrCheck, CmdCheck, ExtAttrCheck, ExtCmdCheck, QtChecker,
    WrapAttrCheck, WrapCmdCheck,
)


class CheckTests(unittest.TestCase):
    def setUp(self):
        self.row = SimpleNamespace(value=7, format=lambda x, y=1: x + y)
        self.dialog = SimpleNamespace(rows=[self.row], fields={"a": self.row})

    def test_paths_and_change(self):
        check = AttrCheck("rows[],0.value")
        self.assertEqual(check.execute(self.dialog), 7)
        AttrChange("fields[],a.value", 12).execute(self.dialog)
        self.assertEqual(check.execute(self.dialog), 12)

    def test_command_arguments(self):
        for args, result in (([2], 3), ({"x": 3}, 4), (([4], {"y": 5}), 9)):
            with self.subTest(args=args):
                check = CmdCheck("rows[],0.format", args)
                self.assertEqual(check.execute(self.dialog), result)

    def test_external_checks_do_not_use_the_dialog(self):
        self.assertEqual(ExtAttrCheck(self.row, "value").execute(None), 7)
        check = ExtCmdCheck(self.row, "format", [2, 3])
        self.assertEqual(check.execute(None), 5)

    def test_wrapper_position_and_reuse(self):
        args = ["left", "right"]
        check = WrapAttrCheck("fields[],a.value", list_args, args, 1)
        for _ in range(2):
            self.assertEqual(check.execute(self.dialog), ["left", 7, "right"])
        self.assertEqual(args, ["left", "right"])
        cmd = WrapCmdCheck("rows[],0.format", [2], str)
        self.assertEqual(cmd.execute(self.dialog), "3")


def list_args(*values):
    return list(values)


class DialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = (QtWidgets.QApplication.instance()
                   or QtWidgets.QApplication([]))

    def test_timed_checks_close_dialog_and_reset_results(self):
        checker = QtChecker(app=self.app)
        for text in ("one", "two"):
            dialog = QtWidgets.QDialog()
            dialog.field = QtWidgets.QLineEdit(dialog)
            checker.setDialog(dialog)
            checker.setChecks([
                CmdCheck("field.setText", [text]),
                CmdCheck("field.text"),
            ])
            dialog.show()
            # Bound the wait even if a regression prevents the close.
            timeout = QtCore.QTimer(dialog)
            timeout.setSingleShot(True)
            timeout.timeout.connect(self.app.quit)
            timeout.start(3000)
            try:
                self.assertEqual(checker.executeChecksAndClose(delay=1), 0)
                self.assertFalse(dialog.isVisible())
                self.assertEqual(checker.results(), [None, text])
                checker.compareResults(self, [None, "ignored"], [False, True])
                with self.assertRaises(AssertionError):
                    checker.compareResults(self, [None, "wrong"])
            finally:
                timeout.stop()
                dialog.close()
