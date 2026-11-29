"""Shared helpers."""
from PySide6.QtCore import QThread, QUrl, Signal
from PySide6.QtGui import QDesktopServices


def num(n):
    return f"{n:,}"


def open_file(path):
    if path:
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(path)))


class Worker(QThread):
    """Runs fn(worker, *args) off the UI thread."""
    progress = Signal(int, int, str)   # current, total (0 = busy), message
    done = Signal(object)
    failed = Signal(object)

    def __init__(self, fn, *args):
        super().__init__()
        self.fn, self.args, self._cancel = fn, args, False

    def cancel(self):
        self._cancel = True

    def cancelled(self):
        return self._cancel

    def report(self, cur, total=0, msg=""):
        self.progress.emit(int(cur), int(total), msg)

    def run(self):
        try:
            self.done.emit(self.fn(self, *self.args))
        except Exception as e:  # noqa: BLE001 - surface every error to the UI
            self.failed.emit(e)
