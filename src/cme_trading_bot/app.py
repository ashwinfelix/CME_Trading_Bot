"""Wires the GUI widget to the data engine on a QTimer and starts the Qt event loop."""
from __future__ import annotations

import sys

from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication

from . import config
from .gui.widget import BotWidget
from .gui.worker import Engine


def run() -> int:
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)

    widget = BotWidget()
    engine = Engine()

    engine.refreshing.connect(widget.show_refreshing)
    engine.resultReady.connect(widget.show_result)
    engine.errorOccurred.connect(widget.show_error)

    widget.symbolChanged.connect(engine.set_symbol)
    widget.balanceChanged.connect(engine.set_balance)
    widget.riskPctChanged.connect(engine.set_risk_pct)
    widget.quitRequested.connect(app.quit)

    timer = QTimer()
    timer.timeout.connect(engine.refresh)
    timer.start(config.REFRESH_INTERVAL_SECONDS * 1000)

    widget.show()
    QTimer.singleShot(0, engine.refresh)

    return app.exec()
