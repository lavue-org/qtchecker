"""Use cases of qtchecker as in the lavue tests, with a small fake window.

lavue creates its main window, then one or more QtChecker objects with
``QtChecker(app, dialog, True, sleep=100)``, schedules the first ones with
``executeChecks`` and runs the event loop with ``executeChecksAndClose`` of
the last one. The checks reach widgets through name-mangled private
attributes and indexed lists, click buttons with ``QTest.mouseClick``,
call methods of the test case between the checks and compare the results
with integer masks.
"""

import contextlib
import io
import os
import time
import unittest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PyQt5 import QtCore, QtTest, QtWidgets  # noqa: E402
from qtchecker.qtChecker import (  # noqa: E402
    AttrCheck, CmdCheck, ExtCmdCheck, QtChecker, WrapAttrCheck,
)

#: (:obj:`int`) the timeout of one event loop in ms
TIMEOUT = 5000


class SourceTab(QtWidgets.QWidget):
    """ a source tab with a connect button, as lavue's source tabs """

    def __init__(self, parent=None):
        QtWidgets.QWidget.__init__(self, parent)
        self._ui = type("Ui", (), {})()
        self._ui.pushButton = QtWidgets.QPushButton("Start", self)


class SourceTabWidget(QtWidgets.QTabWidget):
    """ source tabs with a private list, as lavue's SourceTabWidget """

    def __init__(self, parent=None):
        QtWidgets.QTabWidget.__init__(self, parent)
        self.__sourcetabs = []
        self.__connected = False
        self.__tab = None
        for name in ("HTTP", "Tango"):
            tab = SourceTab(self)
            tab._ui.pushButton.clicked.connect(
                lambda _, tb=tab: self._toggle(tb))
            self.__sourcetabs.append(tab)
            self.addTab(tab, name)

    def _toggle(self, tab):
        self.__connected = not self.__connected
        self.__tab = self.__sourcetabs.index(tab)
        tab._ui.pushButton.setText(
            "Stop" if self.__connected else "Start")

    def isConnected(self):
        return self.__connected

    def connectedTab(self):
        return self.__tab


class ImageWidget(QtWidgets.QWidget):
    """ the image widget with raw and current data """

    def __init__(self, parent=None):
        QtWidgets.QWidget.__init__(self, parent)
        self.__rawdata = None

    def setData(self, data):
        self.__rawdata = data

    def rawData(self):
        return self.__rawdata

    def currentData(self):
        if self.__rawdata is None:
            return None
        return [2 * value for value in self.__rawdata]


class LiveViewer(QtWidgets.QWidget):
    """ the viewer with private widgets, as lavue's LiveViewer """

    def __init__(self, parent=None):
        QtWidgets.QWidget.__init__(self, parent)
        layout = QtWidgets.QVBoxLayout(self)
        self.__sourcewg = SourceTabWidget(self)
        self.__imagewg = ImageWidget(self)
        self.__imagename = None
        layout.addWidget(self.__sourcewg)
        layout.addWidget(self.__imagewg)

    def newImage(self, name, data):
        self.__imagename = name
        self.__imagewg.setData(data)


class MainWindow(QtWidgets.QMainWindow):
    """ the main window with a private viewer, as lavue's MainWindow """

    def __init__(self):
        QtWidgets.QMainWindow.__init__(self)
        self.__lavue = LiveViewer(self)
        self.setCentralWidget(self.__lavue)

    def viewer(self):
        return self.__lavue


#: (:obj:`str`) the path of the source widget
SOURCE = "_MainWindow__lavue._LiveViewer__sourcewg"
#: (:obj:`str`) the path of the image widget
IMAGE = "_MainWindow__lavue._LiveViewer__imagewg"


def button(index):
    """ the path of the connect button of a source tab

    :param index: tab index
    :type index: :obj:`int`
    :returns: widget path
    :rtype: :obj:`str`
    """
    return "%s._SourceTabWidget__sourcetabs[],%s._ui.pushButton" % (
        SOURCE, index)


def click(index):
    """ a check which clicks the connect button of a source tab

    :param index: tab index
    :type index: :obj:`int`
    :returns: wrapped check
    :rtype: :class:`qtchecker.qtChecker.WrapAttrCheck`
    """
    return WrapAttrCheck(
        button(index), QtTest.QTest.mouseClick, [QtCore.Qt.LeftButton])


class Recorder(object):
    """ a withitem class, as EnsureOmniThread in lavue, which records
    when the checks run inside it
    """
    entered = 0
    exited = 0
    active = False

    def __enter__(self):
        Recorder.entered += 1
        Recorder.active = True

    def __exit__(self, type, value, traceback):
        Recorder.exited += 1
        Recorder.active = False

    @staticmethod
    def isActive():
        return Recorder.active


class LavueUseCaseTests(unittest.TestCase):

    @classmethod
    def setUpClass(cls):
        cls.app = (QtWidgets.QApplication.instance()
                   or QtWidgets.QApplication([]))

    def setUp(self):
        self.dialog = MainWindow()
        self.dialog.show()
        self.state = {}
        self.timedout = False
        # the event loop stopped with status 1 if the dialog is not closed
        self.guard = QtCore.QTimer()
        self.guard.setSingleShot(True)
        self.guard.timeout.connect(self._timeout)
        self.guard.start(TIMEOUT)

    def tearDown(self):
        self.guard.stop()
        self.dialog.close()
        self.dialog.deleteLater()
        QtCore.QCoreApplication.processEvents()

    def _timeout(self):
        self.timedout = True
        self.app.exit(1)

    # methods of the test case called by ExtCmdCheck, as in lavue
    def takeNewImage(self, name="image (11001)", data=None):
        self.dialog.viewer().newImage(name, data or [1, 2, 3])
        return data or [1, 2, 3]

    def setLavueStatePar(self, state):
        self.state.update(state)

    def getLavueStatePar(self):
        return dict(self.state)

    def assertClosed(self, status):
        self.assertFalse(self.timedout, "the dialog was not closed")
        self.assertEqual(status, 0)
        self.assertFalse(self.dialog.isVisible())

    def test_two_checkers_on_one_window(self):
        qtck1 = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck2 = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck1.setChecks([
            CmdCheck(SOURCE + ".isConnected"),
            CmdCheck(IMAGE + ".rawData"),
            AttrCheck("_MainWindow__lavue._LiveViewer__imagename"),
            ExtCmdCheck(self, "takeNewImage"),
        ])
        qtck2.setChecks([
            CmdCheck(IMAGE + ".rawData"),
            CmdCheck(IMAGE + ".currentData"),
            AttrCheck("_MainWindow__lavue._LiveViewer__imagename"),
            click(0),
            CmdCheck(SOURCE + ".isConnected"),
            click(0),
            CmdCheck(SOURCE + ".isConnected"),
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            qtck1.executeChecks(delay=50)
            status = qtck2.executeChecksAndClose(delay=300)
        self.assertClosed(status)

        # the first checker ran before the second one
        qtck1.compareResults(
            self, [False, None, None, [1, 2, 3]], mask=[0, 0, 0, 0])
        qtck2.compareResults(
            self, [[1, 2, 3], [2, 4, 6], "image (11001)",
                   None, True, None, False])
        name = qtck2.results()[2]
        self.assertEqual(int(name.split("(")[1][:-1]), 11001)

    def test_integer_masks(self):
        qtck = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck.setChecks([
            CmdCheck(SOURCE + ".isConnected"),
            ExtCmdCheck(self, "takeNewImage", ["image (5)", [4, 5]]),
            CmdCheck(IMAGE + ".currentData"),
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            status = qtck.executeChecksAndClose(delay=50)
        self.assertClosed(status)
        # masked results are not compared, a shorter mask compares the rest
        qtck.compareResults(self, [False, "ignored", [8, 10]], mask=[0, 1])
        qtck.compareResults(self, [True, "ignored", None], mask=[1, 1, 1])
        with self.assertRaises(AssertionError):
            qtck.compareResults(self, [False, "ignored", [0]], mask=[0, 1])
        with self.assertRaises(AssertionError):
            qtck.compareResults(self, [False, [4, 5]])

    def test_click_on_indexed_tab(self):
        qtck = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck.setChecks([
            CmdCheck(button(1) + ".text"),
            click(1),
            CmdCheck(SOURCE + ".connectedTab"),
            CmdCheck(button(1) + ".text"),
            CmdCheck(button(0) + ".text"),
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            status = qtck.executeChecksAndClose(delay=50)
        self.assertClosed(status)
        qtck.compareResults(self, ["Start", None, 1, "Stop", "Start"])

    def test_state_set_and_read_by_test_case(self):
        state1 = {"tool": "intensity", "scaling": "log"}
        qtck1 = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck2 = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck3 = QtChecker(self.app, self.dialog, True, sleep=10)
        qtck1.setChecks([
            CmdCheck(SOURCE + ".isConnected"),
            ExtCmdCheck(self, "setLavueStatePar", [state1]),
        ])
        qtck2.setChecks([
            ExtCmdCheck(self, "getLavueStatePar"),
            ExtCmdCheck(self, "setLavueStatePar", [{"scaling": "linear"}]),
        ])
        qtck3.setChecks([
            ExtCmdCheck(self, "getLavueStatePar"),
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            qtck1.executeChecks(delay=50)
            qtck2.executeChecks(delay=150)
            status = qtck3.executeChecksAndClose(delay=300)
        self.assertClosed(status)
        qtck1.compareResults(self, [False, None])
        qtck2.compareResults(self, [state1, None])
        qtck3.compareResults(
            self, [{"tool": "intensity", "scaling": "linear"}])

    def test_withitem_around_checks(self):
        Recorder.entered = Recorder.exited = 0
        qtck1 = QtChecker(self.app, self.dialog, True, sleep=10,
                          withitem=Recorder)
        qtck2 = QtChecker(self.app, self.dialog, True, sleep=10,
                          withitem=Recorder)
        qtck1.setChecks([ExtCmdCheck(Recorder, "isActive")])
        qtck2.setChecks([
            CmdCheck(SOURCE + ".isConnected"),
            ExtCmdCheck(Recorder, "isActive"),
        ])
        with contextlib.redirect_stdout(io.StringIO()):
            qtck1.executeChecks(delay=50)
            status = qtck2.executeChecksAndClose(delay=200)
        self.assertClosed(status)
        qtck1.compareResults(self, [True])
        qtck2.compareResults(self, [False, True])
        # once for each checker, also when the dialog is closed
        self.assertEqual((Recorder.entered, Recorder.exited), (2, 2))
        self.assertFalse(Recorder.active)

    def test_sleep_between_checks(self):
        sleep = 100
        qtck = QtChecker(self.app, self.dialog, True, sleep=sleep)
        qtck.setChecks([ExtCmdCheck(time, "monotonic") for _ in range(3)])
        with contextlib.redirect_stdout(io.StringIO()):
            status = qtck.executeChecksAndClose(delay=50)
        self.assertClosed(status)
        times = qtck.results()
        for before, after in zip(times, times[1:]):
            self.assertGreaterEqual(after - before, 0.8 * sleep / 1000.)

    def test_verbose_output(self):
        qtck = QtChecker(self.app, self.dialog, True)
        qtck.setChecks([
            CmdCheck(SOURCE + ".isConnected"),
            ExtCmdCheck(self, "getLavueStatePar"),
        ])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = qtck.executeChecksAndClose(delay=50)
            qtck.compareResults(self, [False, {}])
        self.assertClosed(status)
        lines = output.getvalue().splitlines()
        self.assertEqual(lines[0], "Set Timer: 50")
        self.assertIn("Execute 0: %s.isConnected" % SOURCE, lines)
        self.assertIn("Execute 1: ", lines)
        self.assertIn("Close Dialog", lines)
        self.assertEqual(lines[-1], "Status 0")

    def test_quiet_checker(self):
        qtck = QtChecker(self.app, self.dialog)
        qtck.setChecks([CmdCheck(SOURCE + ".isConnected")])
        output = io.StringIO()
        with contextlib.redirect_stdout(output):
            status = qtck.executeChecksAndClose(delay=50)
        self.assertClosed(status)
        self.assertEqual(output.getvalue(), "")
        qtck.compareResults(self, [False])


if __name__ == "__main__":
    unittest.main()
