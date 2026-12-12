from __future__ import annotations

from collections.abc import Callable
from contextlib import contextmanager
from typing import Any

from PyQt6.QtCore import QObject, QThread, Qt, pyqtSignal
from PyQt6.QtWidgets import QApplication


@contextmanager
def espera():
    """Cursor de espera durante operações de rede."""
    QApplication.setOverrideCursor(Qt.CursorShape.WaitCursor)
    try:
        yield
    finally:
        QApplication.restoreOverrideCursor()


class RodarTarefa(QThread):
    """Executa uma função em thread secundária emitindo sinais na thread da UI."""

    concluido = pyqtSignal(object)
    falhou = pyqtSignal(object)

    def __init__(self, fn: Callable[[], Any], parent: QObject | None = None):
        super().__init__(parent)
        self._fn = fn

    def run(self) -> None:
        try:
            resultado = self._fn()
        except Exception as exc:
            self.falhou.emit(exc)
        else:
            self.concluido.emit(resultado)
